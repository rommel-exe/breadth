#!/usr/bin/env python3
"""Review 25 field recovery table from the stored body-text sidecar.

For each blocked group in docs/review25-blocking-edge-table.json, compare the
stored record fields with fields extracted from the body-text sidecar row.
Report what text gave, from which outlet and sidecar field, and whether all
four fields now agree across the group's cards.  This tool does not change
pair rules or the frozen truth.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import bodytext_fields as B  # noqa: E402
import bodytext_recovery as R  # noqa: E402
import event as E  # noqa: E402
import event_2b_audit_score as SCORE  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

DATA_CAUSES = ('missing subject', 'subject disagree', 'missing action', 'place veto')
NEWS_CORP = {'advertiser', 'courier-mail', 'daily-telegraph', 'herald-sun',
             'mercury', 'the-australian'}
CAUSE_FIELD = {
    'missing subject': 'subject', 'subject disagree': 'subject',
    'missing action': 'action', 'action pair not in the table': 'action',
    'place veto': 'place', 'missing place': 'place',
    'day outside the window': 'day', 'other': 'all',
}
OUTLET_BLOCK_NOTE = {
    **{o: 'blocked_bot on every free route' for o in NEWS_CORP},
    'afr': 'paywall',
    'smh': 'empty in body-text fetch probe',
    'the-age': 'empty in body-text fetch probe',
}


def subj_tuple(value):
    if not value:
        return None
    if isinstance(value, dict):
        typ = value.get('type')
        key = value.get('key') or value.get('canonical')
        if not key or key in E.GENERIC_SUBJECTS or typ not in E.SUBJECT_TYPES:
            return None
        return (typ, key)
    if isinstance(value, (list, tuple)) and len(value) >= 2:
        return (value[0], value[1])
    return None


def action_value(value):
    if value in (None, '', 'none', 'other'):
        return None
    return value


def place_keys(value):
    if not value:
        return []
    if isinstance(value, (list, tuple)):
        return sorted({str(x) for x in value if x})
    if isinstance(value, dict):
        return sorted({str(value.get('key') or value.get('text'))
                       for value in [value] if value.get('key') or value.get('text')})
    return sorted({str(value)})


def day_value(value):
    if isinstance(value, dict):
        return value.get('iso') or value.get('day')
    return value or None


def values_agree(items, require_strong=False):
    """items: list of dicts {subject, action, place, day, weakRecovered}."""
    complete = all(all(x.get(k) for k in ('subject', 'action', 'place', 'day'))
                   for x in items)
    if not complete:
        return False, False, {'complete': False}
    if require_strong and any(x.get('weakRecovered') for x in items):
        return False, True, {'complete': True, 'strong': False}
    subject_ok = len({x['subject'] for x in items}) == 1
    acts = {x['action'] for x in items}
    table = set(E.ACTION_COMPAT_PAIRS) | set(E.STAGE_AFTERMATH_PAIRS)
    action_ok = True
    for a in acts:
        for b in acts:
            if a != b and tuple(sorted((a, b))) not in table:
                action_ok = False
    all_places = sorted(set().union(*[set(x['place']) for x in items]))
    try:
        place_ok = SPLIT.places_share_chain(all_places)
    except Exception:
        place_ok = False
    recs = [{'day': {'iso': x['day']}} for x in items]
    day_ok = all(E.within_event_window(recs[i], recs[j])
                 for i in range(len(recs)) for j in range(i + 1, len(recs)))
    return (subject_ok and action_ok and place_ok and day_ok), True, {
        'complete': True, 'strong': True, 'subject': subject_ok,
        'action': action_ok, 'place': place_ok, 'day': day_ok,
    }


def main():
    idx, stories, articles = load_fixture()
    acts = E.load_actions()
    aliases = E.load_aliases()
    ab = {a['id']: a for a in acts}
    by_link = {a.get('link'): a for a in articles}

    audit_rows = SCORE.parse_audit((ROOT / 'docs/event-2a-audit.md').read_text())
    for row in audit_rows:
        story = next((s for s in stories if s['id'] == row['id']), None)
        row['outletForLink'] = {}
        if story:
            for outlet in story.get('outlets') or []:
                for art in outlet.get('articles') or []:
                    if isinstance(art, dict) and art.get('link'):
                        row['outletForLink'][art['link']] = outlet.get('outlet')
    _truth, event_groups = SCORE.build_audit_truth(audit_rows, stories)
    labels = {int(g['n']): g for g in json.loads(
        (ROOT / 'docs/event-2b-group-labels.json').read_text())['groups']}
    multi = [g for g in event_groups.values() if len(g['links']) >= 2]
    gmap = {n: g for n, g in enumerate(multi, 1)
            if labels.get(n, {}).get('label') == 'news' and n not in (11, 14, 24)}

    records, cards = E.build_cards(articles)
    for rec in records:
        E.event_fields(rec)
    cards, _splits = SPLIT.split_cards(cards)
    rec_of = {r.get('articleLink'): r for c in cards
              for r in c.get('records') or [] if r.get('articleLink')}

    def record_for(link):
        rec = rec_of.get(link)
        if rec is None:
            art = by_link.get(link)
            if art:
                rec = E.extract_record(art, acts, aliases, None)
                E.apply_empty_field_fallback(rec, ab, aliases)
                E.event_fields(rec)
        return rec

    sidecar = R.load_rows()
    blocking = json.loads(
        (ROOT / 'docs/review25-blocking-edge-table.json').read_text())
    result_rows = []

    for brow in blocking['rows']:
        gid = brow['group']
        cause = brow['cause']
        target_field = CAUSE_FIELD.get(cause, 'all')
        links = sorted(gmap[gid]['links'])
        pair_links = set(brow.get('links') or [])
        card_rows = []
        for link in links:
            rec = record_for(link) or {}
            art = by_link.get(link) or {}
            row = sidecar.get(link)
            ex = R.extract_row_fields(row, aliases, acts, allow_weak=True)
            meta = R.sidecar_meta(row)
            current_places = place_keys(SPLIT.record_place_keys(rec)) if rec else []
            current = {
                'subject': subj_tuple(rec.get('subject')),
                'action': action_value(rec.get('action')),
                'place': current_places,
                'day': day_value(rec.get('day')),
            }
            recovered = {}
            resulting = {}
            weak_recovered = False
            # Re-run the same recovery helper used by the fixture test, but
            # allow weak rows here and mark them as weak evidence.
            for field in R.FIELDS:
                cur = current.get(field)
                item = ex.get(field) if ex else None
                if not cur and item:
                    v = R.field_value(field, item.get('value'))
                    if v not in (None, '', []):
                        recovered[field] = {
                            'value': v,
                            'sourceOutlet': row.get('outlet') or art.get('outlet'),
                            'sidecarField': 'text',
                            'extractor': f'bodytext_fields.{field}',
                            'sentence': item.get('sentence'),
                            'weak': bool(item.get('weak')),
                        }
                        if field == 'place':
                            resulting[field] = sorted(set(current_places) | set(place_keys(v)))
                        else:
                            resulting[field] = v
                        weak_recovered = weak_recovered or bool(item.get('weak'))
                        continue
                resulting[field] = cur
            observed = None
            if ex and target_field in ('subject', 'action', 'place', 'day'):
                item = ex.get(target_field)
                if item:
                    observed = {
                        'field': target_field,
                        'value': R.field_value(target_field, item.get('value')),
                        'sourceOutlet': row.get('outlet') or art.get('outlet'),
                        'sidecarField': 'text',
                        'extractor': f'bodytext_fields.{target_field}',
                        'sentence': item.get('sentence'),
                        'weak': bool(item.get('weak')),
                        'used': target_field in recovered,
                    }
            card_rows.append({
                'link': link,
                'outlet': art.get('outlet') or (row or {}).get('outlet'),
                'headline': art.get('title'),
                'inBlockingPair': link in pair_links,
                'sidecar': {**meta, 'hasText': bool(
                    row and row.get('status') == 'ok' and str(row.get('text') or '').strip())},
                'current': current,
                'observedBlockingField': observed,
                'recovered': recovered,
                'resulting': resulting,
                'weakRecovered': weak_recovered,
            })

        items = []
        for c in card_rows:
            items.append({
                'subject': subj_tuple(c['resulting'].get('subject')),
                'action': c['resulting'].get('action'),
                'place': place_keys(c['resulting'].get('place')),
                'day': c['resulting'].get('day'),
                'weakRecovered': c['weakRecovered'],
            })
        full_agree, full_complete, full_detail = values_agree(items)
        pair_items = [it for it, c in zip(items, card_rows) if c['inBlockingPair']]
        pair_agree, pair_complete, pair_detail = values_agree(pair_items)
        pair_agree_strong, pair_complete_strong, pair_detail_strong = values_agree(
            pair_items, require_strong=True)

        # Compact evidence for the markdown row: recovered fields plus observed
        # values of the blocking field.  Duplicate values are collapsed.
        summary = collections.defaultdict(list)
        for c in card_rows:
            for field, ev in c['recovered'].items():
                key = (field, json.dumps(ev['value'], sort_keys=True, default=str),
                       ev['sourceOutlet'], ev['sidecarField'], ev['extractor'], ev['weak'])
                summary[key].append(c['link'])
            obs = c.get('observedBlockingField')
            if obs and not obs.get('used'):
                key = ('observed:' + obs['field'],
                       json.dumps(obs['value'], sort_keys=True, default=str),
                       obs['sourceOutlet'], obs['sidecarField'], obs['extractor'], obs['weak'])
                summary[key].append(c['link'])
        recovery_summary = [{
            'field': k[0], 'value': json.loads(k[1]), 'sourceOutlet': k[2],
            'sidecarField': k[3], 'extractor': k[4], 'weak': k[5],
            'cards': len(v), 'links': v,
        } for k, v in sorted(summary.items())]

        missing_cards = [c for c in card_rows if not c['sidecar'].get('hasText')]
        no_row_cards = [c for c in card_rows if not c['sidecar']['present']]
        missing_outlets = sorted({str(c['outlet'] or 'unknown') for c in missing_cards})
        missing_notes = {}
        for c in missing_cards:
            outlet = str(c['outlet'] or 'unknown')
            if c['sidecar']['present']:
                missing_notes[outlet] = 'sidecar row has no readable text (' + str(
                    c['sidecar'].get('reason') or c['sidecar'].get('status') or 'no text') + ')'
            else:
                missing_notes[outlet] = OUTLET_BLOCK_NOTE.get(
                    outlet, 'no sidecar row (not read or not stored)')
        result_rows.append({
            'group': gid,
            'cause': cause,
            'fixability': brow.get('fixability'),
            'dataBlocked': cause in DATA_CAUSES,
            'blockedField': target_field,
            'blockingValues': brow.get('blockingValues'),
            'cardCount': len(card_rows),
            'sidecarCardCount': sum(1 for c in card_rows if c['sidecar']['present']),
            'readableCardCount': sum(1 for c in card_rows if c['sidecar'].get('hasText')),
            'missingSidecarCount': len(no_row_cards),
            'missingTextCount': len(missing_cards),
            'missingSidecarOutlets': missing_outlets,
            'missingSidecarNotes': missing_notes,
            'fullGroupComplete': full_complete,
            'fullGroupAgree': full_agree,
            'fullGroupAgreeDetail': full_detail,
            'blockingPairComplete': pair_complete,
            'blockingPairAgree': pair_agree,
            'blockingPairAgreeStrongOnly': pair_agree_strong,
            'blockingPairAgreeDetail': pair_detail,
            'recoverySummary': recovery_summary,
            'cards': card_rows,
        })

    def summarize(predicate):
        rows = [r for r in result_rows if predicate(r)]
        return {
            'groups': len(rows),
            'cards': sum(r['cardCount'] for r in rows),
            'cardsWithSidecar': sum(r['sidecarCardCount'] for r in rows),
            'cardsWithReadableText': sum(r['readableCardCount'] for r in rows),
            'cardsWithoutSidecar': sum(r['missingSidecarCount'] for r in rows),
            'cardsWithoutReadableText': sum(r['missingTextCount'] for r in rows),
            'fullGroupComplete': sum(1 for r in rows if r['fullGroupComplete']),
            'fullGroupAgree': sum(1 for r in rows if r['fullGroupAgree']),
            'blockingPairComplete': sum(1 for r in rows if r['blockingPairComplete']),
            'blockingPairAgree': sum(1 for r in rows if r['blockingPairAgree']),
            'blockingPairAgreeStrongOnly': sum(1 for r in rows if r['blockingPairAgreeStrongOnly']),
            'pairAgreeGroups': sorted(r['group'] for r in rows if r['blockingPairAgree']),
            'strongPairAgreeGroups': sorted(r['group'] for r in rows if r['blockingPairAgreeStrongOnly']),
            'fullAgreeGroups': sorted(r['group'] for r in rows if r['fullGroupAgree']),
        }

    sidecar_note = (
        f"Backfill now writes {len(doc_sidecar_files := [p.name for p in sorted(R.B.sidecar_files())])} "
        f"per-day sidecar files with {len(sidecar)} rows: "
        f"{sum(1 for r in sidecar.values() if str(r.get('status') or 'ok') == 'ok' and str(r.get('text') or '').strip())} "
        f"ok with text and "
        f"{sum(1 for r in sidecar.values() if not (str(r.get('status') or 'ok') == 'ok' and str(r.get('text') or '').strip()))} "
        f"empty/no text. Links with no sidecar row or an empty row have no text; "
        f"retry with another fetch route or parser, or use a new source.")

    data40 = summarize(lambda r: r['dataBlocked'])
    missing_place7 = summarize(lambda r: r['cause'] == 'missing place')
    field47 = summarize(lambda r: r['fixability'] != 'rule' or r['cause'] == 'missing place')
    all51 = summarize(lambda r: True)

    doc = {
        'review': 25,
        'branch': 'review25/best-combo',
        'baseCommit': 'b6e93ba',
        'sidecarFile': 'docs/data/bodytext/*.jsonl.gz',
        'sidecarFiles': doc_sidecar_files,
        'sidecarRows': len(sidecar),
        'sidecarStatusCounts': dict(collections.Counter(
            str(r.get('status')) for r in sidecar.values())),
        'sidecarReasonCounts': dict(collections.Counter(
            str(r.get('reason')) for r in sidecar.values())),
        'sidecarTextKindCounts': dict(collections.Counter(
            str(r.get('textKind')) for r in sidecar.values())),
        'sidecarWeakRows': sum(1 for r in sidecar.values() if B.is_weak(r)),
        'dataBlockedScope': {
            'note': 'The prior table has 40 data-blocked groups: 27 missing subject, '
                    '5 subject disagree, 3 missing action, 5 place veto. '
                    'The 7 missing-place groups are rule-fixable; they are also '
                    'listed here because body text can supply place.',
            'causes': list(DATA_CAUSES),
        },
        'agreeRule': 'All cards in the group have subject, action, place and day; '
                     'one typed subject key; actions are equal or in the existing action-compatibility table; '
                     'places share one place chain; days are inside one event window.',
        'counts': {
            'dataBlocked40': data40,
            'missingPlace7': missing_place7,
            'fieldBlocked47': field47,
            'allBlocked51': all51,
        },
        'blockedOutletsKnown': OUTLET_BLOCK_NOTE,
        'whatNeedsToChange': [
            'News Corp outlets (advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian) returned 403 blocked_bot on normal, AMP and host-toggle routes in the body-text fetch. Need a new readable source or licensed feed/API; no free fetch route worked.',
            'AFR bodies were paywalled. Need a subscription/API source or another outlet copy.',
            'Some SMH and The Age pages returned empty HTML to the fetcher. Need a different fetch route or parser/layout change for those page templates.',
            sidecar_note,
            'The extractor reads subject from the lead sentence, action from the first three sentences, place from the earliest specific place, and day from explicit date patterns matching a headline token. A field not stated in those spans needs a layout change or a new source; it must not be invented.',
        ],
        'rows': result_rows,
    }
    (ROOT / 'docs/review25-field-recovery-table.json').write_text(
        json.dumps(doc, indent=1, ensure_ascii=False, default=str) + '\n')

    lines = [
        '# Review 25 field recovery table',
        '',
        f"Branch `review25/best-combo`. Sidecar files: `{doc['sidecarFile']}` "
        f"({len(doc.get('sidecarFiles') or [])} files, {doc['sidecarRows']} rows). "
        f"Status counts: {doc['sidecarStatusCounts']}. Weak standfirst rows: {doc['sidecarWeakRows']}.",
        '',
        'The prior blocking table has **40 data-blocked groups**: 27 missing subject, '
        '5 subject disagree, 3 missing action and 5 place veto. The 7 missing-place '
        'groups are rule-fixable, but body text can supply place, so all 51 blocked '
        'groups are listed below.',
        '',
        'Recovery rule: fill only a field that the record lacks from the sidecar `text` '
        'field through `collector/bodytext_fields.py`. Evidence shows the value, source '
        'outlet, sidecar field and extractor field. No pair rule is added.',
        '',
        '## Counts after body-text recovery',
        '',
        '| Set | Groups | Cards with readable text | Cards without readable text | All 4 fields complete on all cards | All 4 agree across all cards | Blocking pair complete | Blocking pair agrees | Blocking pair agrees (no weak text) |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|',
    ]
    for label, key in [
        ('40 data-blocked groups', 'dataBlocked40'),
        ('7 missing-place groups', 'missingPlace7'),
        ('47 field-related groups', 'fieldBlocked47'),
        ('All 51 blocked groups', 'allBlocked51'),
    ]:
        s = doc['counts'][key]
        lines.append(
            f"| {label} | {s['groups']} | {s['cardsWithReadableText']} | {s['cardsWithoutReadableText']} | "
            f"{s['fullGroupComplete']} | {s['fullGroupAgree']} | {s['blockingPairComplete']} | "
            f"{s['blockingPairAgree']} | {s['blockingPairAgreeStrongOnly']} |")
    lines += [
        '',
        f"**40 data-blocked groups:** {data40['fullGroupAgree']} have all four fields agreeing "
        f"across all their cards. {data40['fullGroupComplete']} have all four fields present on "
        f"all cards, but values still disagree. At the closest blocking-pair level, "
        f"{data40['blockingPairAgree']} groups now agree (G{', G'.join(map(str, data40['pairAgreeGroups'])) or 'none'}); "
        f"this includes {data40['blockingPairAgreeStrongOnly']} with no weak text "
        f"(G{', G'.join(map(str, data40['strongPairAgreeGroups'])) or 'none'}).",
        '',
        f"**7 missing-place groups:** {missing_place7['fullGroupAgree']} agree across all cards; "
        f"{missing_place7['blockingPairAgree']} blocking pairs agree "
        f"(G{', G'.join(map(str, missing_place7['pairAgreeGroups'])) or 'none'}), "
        f"{missing_place7['blockingPairAgreeStrongOnly']} without weak text "
        f"(G{', G'.join(map(str, missing_place7['strongPairAgreeGroups'])) or 'none'}).",
        '',
        '## Where body text is missing or blocked',
        '',
        f"- Sidecar rows: {doc['sidecarRows']}. Status counts: {doc['sidecarStatusCounts']}. "
        f"Reason counts: {doc['sidecarReasonCounts']}. `textKind` counts: {doc['sidecarTextKindCounts']}.",
        '- Sidecar rows with status empty/http_404 store no text; cards with no readable text are marked below.',
        '- News Corp outlets (`advertiser`, `courier-mail`, `daily-telegraph`, `herald-sun`, '
        '`mercury`, `the-australian`) were `blocked_bot` (HTTP 403) on normal, AMP and '
        'host-toggle routes in the earlier fetch. No free route worked.',
        '- `afr` pages were `paywall`; some `smh` and `the-age` pages returned `empty` HTML.',
        '',
        '## What would need to change',
        '',
    ]
    for item in doc['whatNeedsToChange']:
        lines.append(f'- {item}')
    lines += [
        '',
        '## One row per blocked group',
        '',
        '| Group | Cause / blocking field | Body text gave (value; source outlet; sidecar field -> extractor; weak) | All 4 agree across all cards? | Blocking pair agrees? | Cards with readable text | Cards without readable text (known reason) |',
        '|---:|---|---|---|---|---:|---|',
    ]
    for r in result_rows:
        ev_parts = []
        for ev in r['recoverySummary']:
            val = ev['value']
            if isinstance(val, dict):
                val = val.get('surface') or val.get('key') or val.get('type')
            tag = 'weak ' if ev['weak'] else ''
            ev_parts.append(
                f"{ev['field']}={val} [{ev['sourceOutlet']}; {ev['sidecarField']} -> "
                f"{ev['extractor']}; {tag}x{ev['cards']}]")
        gave = '; '.join(ev_parts) if ev_parts else 'none'
        gave = gave.replace('|', '/')
        missing_parts = [f"{o} ({r['missingSidecarNotes'].get(o, 'missing')})"
                         for o in r['missingSidecarOutlets']]
        missing = '; '.join(missing_parts) if missing_parts else 'none'
        missing = missing.replace('|', '/')
        full_msg = 'Yes' if r['fullGroupAgree'] else (
            'No (complete, values disagree)' if r['fullGroupComplete'] else 'No')
        pair_msg = ('Yes' if r['blockingPairAgreeStrongOnly'] else 'Yes (weak)') if r['blockingPairAgree'] else 'No'
        lines.append(
            f"| G{r['group']} | {r['cause']} / {r['blockedField']} | {gave} | {full_msg} | "
            f"{pair_msg} | {r['readableCardCount']}/{r['cardCount']} | {missing} |")
    lines += [
        '',
        'The JSON file has the full per-card evidence: headline, current fields, '
        'observed blocking field, recovered fields, sidecar status/reason/textKind, '
        'and resulting fields for every card.',
    ]
    (ROOT / 'docs/review25-field-recovery-table.md').write_text(
        '\n'.join(lines) + '\n')
    print('wrote docs/review25-field-recovery-table.*')
    print(json.dumps(doc['counts'], indent=1))


if __name__ == '__main__':
    main()
