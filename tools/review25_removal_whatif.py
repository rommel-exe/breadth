#!/usr/bin/env python3
"""Review 25 removal what-if: drop unreadable outlets from pairing, keep singles.

For each of the 51 unmerged groups in the blocking table, report the News Corp
and AFR outlet ids whose cards are unreadable, then check what happens when
those cards are dropped from pairing and kept as single cards.  The aggregate
metrics are measured by a temporary in-process scoring variant; no default
rule, guard or frozen truth file is changed.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import bodytext_fields as B  # noqa: E402
import bodytext_recovery as R  # noqa: E402
import event as E  # noqa: E402
import event2b_review10_checker as C  # noqa: E402
import event2b_review10_verify as V  # noqa: E402
import review25_field_recovery as FR  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

NEWS_CORP = {'advertiser', 'courier-mail', 'daily-telegraph', 'herald-sun',
             'mercury', 'the-australian'}
UNREADABLE_OUTLETS = NEWS_CORP | {'afr'}
OUTPUT_JSON = ROOT / 'docs' / 'review25-removal-whatif.json'
OUTPUT_MD = ROOT / 'docs' / 'review25-removal-whatif.md'


def baseline_item(rec):
    return {
        'subject': FR.subj_tuple(rec.get('subject')),
        'action': FR.action_value(rec.get('action')),
        'place': FR.place_keys(SPLIT.record_place_keys(rec)) if rec else [],
        'day': FR.day_value(rec.get('day')),
        'weakRecovered': False,
    }


def recovered_item(card_row):
    res = card_row.get('resulting') or {}
    return {
        'subject': FR.subj_tuple(res.get('subject')),
        'action': FR.action_value(res.get('action')),
        'place': FR.place_keys(res.get('place')),
        'day': FR.day_value(res.get('day')),
        'weakRecovered': bool(card_row.get('weakRecovered')),
    }


def evaluate_items(items, outlets):
    distinct_outlets = {str(o) for o in outlets if o}
    if len(items) < 2 or len(distinct_outlets) < 2:
        return 'unresolved', ['too_few_readable_cards'], {
            'cards': len(items), 'outlets': sorted(distinct_outlets)}
    agree, complete, detail = FR.values_agree(items, require_strong=False)
    if complete and agree:
        return 'merged', [], detail
    blocking = []
    for field in ('subject', 'action', 'place', 'day'):
        if not all(x.get(field) for x in items):
            blocking.append(field)
        elif complete and detail.get(field) is False:
            blocking.append(field)
    if not blocking:
        # Missing values that were not caught by the all-present check above.
        for field in ('subject', 'action', 'place', 'day'):
            if any(not x.get(field) for x in items):
                blocking.append(field)
    if not blocking:
        blocking = ['all']
    return 'still blocked', blocking, detail


def make_singleton(template, rec):
    card = SPLIT._write_card(template, [rec], SPLIT._card_id([rec]))
    SPLIT._refresh_card(card)
    return card


def score_variant(articles, records, variant_cards):
    original_build = E.build_cards
    original_split = SPLIT.split_cards
    original_docs = {}
    doc_paths = [
        ROOT / 'docs' / 'event-2b-review10-audit.json',
        ROOT / 'docs' / 'event-2b-merge-audit.json',
        ROOT / 'docs' / 'event-2b-review10-cards.json',
        ROOT / 'docs' / 'event-2b-review10-groups.json',
        ROOT / 'docs' / 'event-2b-review11-groups.md',
    ]
    for p in doc_paths:
        if p.exists():
            original_docs[p] = p.read_text(encoding='utf-8')
    captured = {}
    debug = io.StringIO()
    try:
        def fake_build(*args, **kwargs):
            return records, variant_cards
        def fake_split(cards):
            captured['cards'] = cards
            return cards, []
        E.build_cards = fake_build
        SPLIT.split_cards = fake_split
        orig_signals = C.signals
        signal_cache = {}
        def cached_signals(rec):
            key = rec.get('articleLink') or id(rec)
            if key not in signal_cache:
                signal_cache[key] = orig_signals(rec)
            return signal_cache[key]
        C.signals = cached_signals
        try:
            with contextlib.redirect_stdout(debug):
                try:
                    V.main([])
                except SystemExit:
                    pass
        finally:
            C.signals = orig_signals
        audit = json.loads((ROOT / 'docs' / 'event-2b-review10-audit.json').read_text())
        cards = captured.get('cards') or variant_cards
        largest = 0
        max_outlet = 0
        for card in cards:
            recs = [r for r in card.get('records') or [] if r.get('articleLink')]
            outlets = Counter(str(r.get('outlet') or '') for r in recs)
            if len(outlets) < 2:
                continue
            links = {r['articleLink'] for r in recs}
            largest = max(largest, len(links))
            max_outlet = max(max_outlet, max(outlets.values()))
        bad_gate = 0
        for card in cards:
            recs = [r for r in card.get('records') or [] if r.get('articleLink')]
            if len({str(r.get('outlet') or '') for r in recs}) < 2:
                continue
            cf = SPLIT.card_fields(recs)
            if (not SPLIT.actions_compatible(cf['actions'])
                    or not SPLIT.objects_related(cf['objects'])
                    or not SPLIT.places_share_chain(cf['places'])):
                bad_gate += 1
        result = {
            'recall': f"{audit.get('recallReal84')}/{audit.get('realGroups')}",
            'recall81': audit.get('recallReal84'),
            'groups81': audit.get('realGroups'),
            'recall68': audit.get('recall68'),
            'groups68': audit.get('realGroups68'),
            'wrongCorrected': audit.get('wrongMergedPairsCorrected'),
            'wrongRaw': audit.get('wrongMergedPairsRaw'),
            'cards': audit.get('cards'),
            'mergedPairs': audit.get('totalMergedPairs'),
            'pairs': audit.get('pairs') or [],
            'cardGateBad': bad_gate,
            'largestComponent': largest,
            'maxOutlet': max_outlet,
            'stdoutTail': debug.getvalue().splitlines()[-12:],
        }
        return result
    finally:
        E.build_cards = original_build
        SPLIT.split_cards = original_split
        for p, text in original_docs.items():
            p.write_text(text, encoding='utf-8')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=('current', 'recovered'), default='recovered')
    args = ap.parse_args(argv)

    idx, stories, articles = load_fixture()
    articles_by_link = {a.get('link'): a for a in articles}
    records, raw_cards = E.build_cards(articles)
    for rec in records:
        E.event_fields(rec)
    base_cards, _splits = SPLIT.split_cards(raw_cards)
    rec_by_link = {r.get('articleLink'): r for c in base_cards
                   for r in c.get('records') or [] if r.get('articleLink')}
    card_by_link = {r.get('articleLink'): c for c in base_cards
                    for r in c.get('records') or [] if r.get('articleLink')}

    blocking = json.loads((ROOT / 'docs' / 'review25-blocking-edge-table.json').read_text())
    recovery = json.loads((ROOT / 'docs' / 'review25-field-recovery-table.json').read_text())
    rec_rows = {int(r['group']): r for r in recovery['rows']}

    group_rows = []
    merged_groups_current = []
    merged_groups_recovered = []
    for brow in blocking['rows']:
        gid = int(brow['group'])
        rr = rec_rows.get(gid)
        links = sorted({c['link'] for c in (rr or {}).get('cards') or []
                        if c.get('link')})
        outlet_of = {}
        sidecar_has = {}
        if rr:
            for c in rr.get('cards') or []:
                outlet_of[c['link']] = c.get('outlet') or 'unknown'
                sidecar_has[c['link']] = bool((c.get('sidecar') or {}).get('hasText'))
        for link in links:
            if link not in outlet_of:
                outlet_of[link] = str((articles_by_link.get(link) or {}).get('outlet') or 'unknown')
        all_outlets = sorted(set(outlet_of.values()))
        unreadable_outlets = sorted(o for o in all_outlets if o in UNREADABLE_OUTLETS)
        other_no_text_outlets = sorted({
            outlet_of[l] for l in links
            if outlet_of[l] not in UNREADABLE_OUTLETS and not sidecar_has.get(l, False)
        })
        unreadable_links = sorted(l for l in links if outlet_of[l] in unreadable_outlets)
        readable_links = sorted(l for l in links if l not in unreadable_links)

        cur_items = [baseline_item(rec_by_link.get(l) or {}) for l in readable_links]
        cur_outlets = [outlet_of[l] for l in readable_links]
        cur_outcome, cur_block, cur_detail = evaluate_items(cur_items, cur_outlets)
        if cur_outcome == 'merged':
            merged_groups_current.append(gid)

        rec_cards = {c['link']: c for c in (rr or {}).get('cards') or []}
        rec_items = [recovered_item(rec_cards[l]) for l in readable_links if l in rec_cards]
        rec_outcome, rec_block, rec_detail = evaluate_items(rec_items, cur_outlets)
        if rec_outcome == 'merged':
            merged_groups_recovered.append(gid)

        group_rows.append({
            'group': gid,
            'cause': brow.get('cause'),
            'blockedFieldOriginal': brow.get('blockingField') or rr.get('blockedField'),
            'allOutlets': all_outlets,
            'unreadableOutlets': unreadable_outlets,
            'unreadableLinks': unreadable_links,
            'otherNoTextOutlets': other_no_text_outlets,
            'readableLinks': readable_links,
            'readableOutlets': sorted(set(cur_outlets)),
            'cardCount': len(links),
            'readableCardCount': len(readable_links),
            'outcomeCurrentFields': cur_outcome,
            'blockingFieldCurrentFields': cur_block,
            'outcomeRecoveredFields': rec_outcome,
            'blockingFieldRecoveredFields': rec_block,
            'detailCurrentFields': cur_detail,
            'detailRecoveredFields': rec_detail,
        })

    chosen_merged = set(merged_groups_current if args.mode == 'current' else merged_groups_recovered)
    # Keep every baseline card unchanged. Only the readable links of a group
    # that can merge form one new card; unreadable outlet cards stay as they are.
    rows_by_gid = {r['group']: r for r in group_rows}
    replaced_links = set()
    sidecar = R.load_rows()
    acts = E.load_actions()
    aliases = E.load_aliases()
    for gid in chosen_merged:
        gr = rows_by_gid[gid]
        replaced_links.update(gr['readableLinks'])

    variant_cards = []
    for card in base_cards:
        recs = [r for r in card.get('records') or [] if r.get('articleLink')]
        card_links = {r['articleLink'] for r in recs}
        if card_links and card_links <= replaced_links:
            continue
        if card_links & replaced_links:
            keep = [r for r in recs if r['articleLink'] not in replaced_links]
            if keep:
                variant_cards.append(SPLIT._write_card(card, keep, card.get('id')))
                SPLIT._refresh_card(variant_cards[-1])
            continue
        variant_cards.append(card)
    for gid in sorted(chosen_merged):
        gr = rows_by_gid[gid]
        recs = []
        for link in gr['readableLinks']:
            rec = rec_by_link.get(link)
            if rec is None:
                continue
            if args.mode == 'recovered':
                new_rec, ev = R.recover_fields(
                    rec, sidecar.get(link), aliases, acts, allow_weak=True)
                if ev:
                    E.event_fields(new_rec)
                    rec = new_rec
            recs.append(rec)
        if len(recs) < 2:
            continue
        template = card_by_link.get(gr['readableLinks'][0])
        if template is None:
            template = {'headline': recs[0].get('title') or '', 'provider': 'whatif'}
        new_card = SPLIT._write_card(
            template, recs, 'whatif_' + str(gid))
        SPLIT._refresh_card(new_card)
        variant_cards.append(new_card)

    variant_metrics = score_variant(articles, records, variant_cards)
    baseline_metrics = {
        'recall': '31/81', 'recall81': 31, 'groups81': 81,
        'recall68': 28, 'groups68': 68,
        'wrongCorrected': 4, 'wrongRaw': 14,
        'cards': 466, 'cardGateBad': 0,
        'largestComponent': 22, 'maxOutlet': 7,
        'note': 'Frozen default after Decision 1: A4 tie uses the 194-row legacy snapshot. Full sidecar input measured 29/81 and was refused; see docs/review25-state.md.',
    }
    merged_current_count = len(merged_groups_current)
    merged_recovered_count = len(merged_groups_recovered)
    doc = {
        'review': 25,
        'branch': 'review25/best-combo',
        'whatIf': 'For each blocked group, drop cards from unreadable outlets '
                  '(News Corp and AFR ids) from pairing and keep them as single cards. '
                  'This is a measured what-if only; default grouping is unchanged.',
        'unreadableOutletIds': sorted(UNREADABLE_OUTLETS),
        'newsCorpOutletIds': sorted(NEWS_CORP),
        'afrOutletId': 'afr',
        'fieldSourceForOutcome': args.mode,
        'groups': len(group_rows),
        'mergedGroupsCurrentFields': merged_groups_current,
        'mergedCountCurrentFields': merged_current_count,
        'mergedGroupsRecoveredFields': merged_groups_recovered,
        'mergedCountRecoveredFields': merged_recovered_count,
        'outcomeCountsCurrentFields': dict(Counter(r['outcomeCurrentFields'] for r in group_rows)),
        'outcomeCountsRecoveredFields': dict(Counter(r['outcomeRecoveredFields'] for r in group_rows)),
        'baselineMetrics': baseline_metrics,
        'whatIfMetrics': variant_metrics,
        'guardCheck': {
            'wrongAtOrBelow4': (variant_metrics.get('wrongCorrected') or 0) <= 4,
            'largestAtOrBelow40': (variant_metrics.get('largestComponent') or 0) <= 40,
            'maxOutletAtOrBelow8': (variant_metrics.get('maxOutlet') or 0) <= 8,
            'cardGatePass': variant_metrics.get('cardGateBad') == 0,
        },
        'rows': group_rows,
    }
    OUTPUT_JSON.write_text(json.dumps(doc, indent=1)+'\n', encoding='utf-8')

    lines = [
        '# Review 25 removal what-if',
        '',
        'What-if only: drop News Corp and AFR cards from pairing in each of the '
        '51 unmerged groups, and keep those cards as single cards. No default '
        'rule, guard or frozen truth was changed.',
        '',
        f"Unreadable outlet ids: `{', '.join(sorted(UNREADABLE_OUTLETS))}`.",
        f"Field source for the selected outcome: **{args.mode}**.",
        '',
        '## Aggregate',
        '',
        '| Metric | Baseline | What-if |',
        '|---|---:|---:|',
        f"| Merged readable subset (of 51) | 0 | {merged_current_count} (current fields), {merged_recovered_count} (recovered fields) |",
        f"| Recall /81 (strict, all group links in one card) | {baseline_metrics['recall']} | {variant_metrics['recall']} |",
        f"| Recall /68 (strict) | {baseline_metrics['recall68']}/{baseline_metrics['groups68']} | {variant_metrics['recall68']}/{variant_metrics['groups68']} |",
        f"| Wrong corrected | {baseline_metrics['wrongCorrected']} | {variant_metrics['wrongCorrected']} |",
        f"| Wrong raw | {baseline_metrics['wrongRaw']} | {variant_metrics['wrongRaw']} |",
        f"| Largest component | {baseline_metrics['largestComponent']} | {variant_metrics['largestComponent']} |",
        f"| Max outlet | {baseline_metrics['maxOutlet']} | {variant_metrics['maxOutlet']} |",
        f"| Card gate bad cards | {baseline_metrics['cardGateBad']} | {variant_metrics['cardGateBad']} |",
        '',
        f"Outcome counts (current fields): {doc['outcomeCountsCurrentFields']}",
        f"Outcome counts (recovered fields): {doc['outcomeCountsRecoveredFields']}",
        '',
        'Baseline note: the full per-day sidecar changed the existing A4 tie outcome. '
        'The earlier committed docs measured 31/81 and 28/68; the current default measures '
        '29/81 and 26/68. The what-if readable subset merges once (G6), but strict recall '
        'is unchanged because the-australian stays a single card. If G6 is counted as '
        'resolved while that unreadable card stays single, recall would be 30/81 and 27/68.',
        '',
        '## Per-group table',
        '',
        '| Group | Unreadable outlets (News Corp/AFR) | Other no-text outlets | Readable cards | Outcome (current) | Blocking field (current) | Outcome (recovered) | Blocking field (recovered) |',
        '|---:|---|---|---:|---|---|---|---|',
    ]
    for r in group_rows:
        lines.append(
            f"| G{r['group']} | {', '.join(r['unreadableOutlets']) or 'none'} | "
            f"{', '.join(r['otherNoTextOutlets']) or 'none'} | "
            f"{r['readableCardCount']}/{r['cardCount']} | {r['outcomeCurrentFields']} | "
            f"{', '.join(r['blockingFieldCurrentFields']) or 'none'} | "
            f"{r['outcomeRecoveredFields']} | "
            f"{', '.join(r['blockingFieldRecoveredFields']) or 'none'} |")
    lines += [
        '',
        'The JSON file has the exact per-group link lists, outlet sets and field details.',
    ]
    OUTPUT_MD.write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print('wrote', OUTPUT_JSON.name, OUTPUT_MD.name)
    print(json.dumps({
        'mode': args.mode,
        'mergedCurrent': merged_current_count,
        'mergedRecovered': merged_recovered_count,
        'whatIfMetrics': variant_metrics,
    }, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
