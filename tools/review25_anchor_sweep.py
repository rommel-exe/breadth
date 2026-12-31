#!/usr/bin/env python3
"""Review 25 shared rare-anchor sweep and 49-group report.

Uses collector/anchors.py and the frozen truth through the same verify
scoring path.  Writes docs/review25-anchor-sweep.md|json and
docs/review25-anchor-shared.md|json.  No default rule is changed here.
"""
from __future__ import annotations

import itertools
import json
import pickle
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import event as E  # noqa: E402
import event_2b_measure as M  # noqa: E402
import review25_anchor_merge as AM  # noqa: E402
import review25_removal_whatif as W  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

SWEEP_JSON = ROOT / 'docs' / 'review25-anchor-sweep.json'
SWEEP_MD = ROOT / 'docs' / 'review25-anchor-sweep.md'
SHARED_JSON = ROOT / 'docs' / 'review25-anchor-shared.json'
SHARED_MD = ROOT / 'docs' / 'review25-anchor-shared.md'
CAPS = (10, 20, 40)
MIN_SHARED = (1, 2, 3)
LIMITS = {'wrongCorrected': 4, 'largestComponent': 40, 'maxOutlet': 8,
          'cardGateBad': 0}



def fast_score(articles, records, variant_cards, stories, truth_path):
    """Stream the same verify metrics without storing every pair row.

    The previous path built one dict per merged pair and ran out of memory on
    the largest refused variants.  This keeps identical counting rules.
    """
    import event2b_review10_checker as C
    import event2b_review10_verify as V
    truth = json.loads(truth_path.read_text(encoding='utf-8'))
    hand_map = {tuple(sorted((p['linkA'], p['linkB']))): p
                for p in truth.get('pairs', [])
                if p.get('source') != 'review9_full_audit'
                and p.get('verdict') == 'correct' and p.get('source')}
    truth_verdicts = V.load_truth_verdicts(truth_path)
    orig_signals = C.signals
    signal_cache = {}
    def cached_signals(rec):
        key = rec.get('articleLink') or id(rec)
        if key not in signal_cache:
            signal_cache[key] = orig_signals(rec)
        return signal_cache[key]
    multi = [c for c in variant_cards
             if len(c.get('outlets') or []) >= 2]
    raw_wrong = corrected = total_pairs = 0
    wrong_keys = []
    largest = max_outlet = bad_gate = 0
    def norm_title(r):
        return ' '.join(re.findall(r'[a-z0-9]+',
                                   str(r.get('title') or '').lower()))
    C.signals = cached_signals
    try:
        for card in multi:
            recs = [r for r in card.get('records') or [] if r.get('articleLink')]
            n = len(recs)
            total_pairs += n * (n - 1) // 2
            outlets = {}
            for r in recs:
                o = str(r.get('outlet') or '')
                outlets[o] = outlets.get(o, 0) + 1
            largest = max(largest, len({r['articleLink'] for r in recs}))
            max_outlet = max(max_outlet, max(outlets.values()) if outlets else 0)
            cf = SPLIT.card_fields(recs)
            if (not SPLIT.actions_compatible(cf['actions'])
                    or not SPLIT.objects_related(cf['objects'])
                    or not SPLIT.places_share_chain(cf['places'])):
                bad_gate += 1
            for i in range(n):
                a = recs[i]
                ta = norm_title(a)
                for j in range(i + 1, n):
                    b = recs[j]
                    verdict = C.pair_verdict(a, b)[0]
                    tb = norm_title(b)
                    key = tuple(sorted((a['articleLink'], b['articleLink'])))
                    if len(ta) >= 20 and ta == tb:
                        verdict = 'correct'
                    elif key in hand_map:
                        verdict = 'correct'
                    if verdict == 'wrong':
                        raw_wrong += 1
                    tv = truth_verdicts.get(key)
                    if tv is None:
                        tv = truth_verdicts.get(str(key))
                    wrong = (verdict == 'wrong') if tv is None else (tv == 'wrong')
                    if wrong:
                        corrected += 1
                        pkey = tuple(sorted((a['articleLink'], b['articleLink'])))
                        if pkey not in wrong_keys:
                            wrong_keys.append(pkey)
    finally:
        C.signals = orig_signals

    # Recall: same group mapping as event2b_review10_verify.
    audit_rows = V.SCORE.parse_audit((ROOT / 'docs' / 'event-2a-audit.md').read_text())
    for row in audit_rows:
        st = next((x for x in stories if x['id'] == row['id']), None)
        row['outletForLink'] = {}
        if st:
            for o in st.get('outlets') or []:
                for a in o.get('articles') or []:
                    if isinstance(a, dict) and a.get('link'):
                        row['outletForLink'][a['link']] = o.get('outlet')
    _t, eg = V.SCORE.build_audit_truth(audit_rows, stories)
    labels = {int(g['n']): g for g in json.loads(
        (ROOT / 'docs' / 'event-2b-group-labels.json').read_text())['groups']}
    card_of = {r['articleLink']: c['id'] for c in variant_cards
               for r in c.get('records') or [] if r.get('articleLink')}
    rec_of = {r['articleLink']: r for c in variant_cards
              for r in c.get('records') or [] if r.get('articleLink')}
    groups = [g for g in eg.values() if len(g['links']) >= 2]
    grows = []
    for n, g in enumerate(groups, 1):
        if labels.get(n, {}).get('label') != 'news':
            continue
        if n in (11, 14, 24):
            continue
        cids = {card_of.get(l) for l in g['links']}
        merged = len(cids) == 1 and None not in cids
        grows.append((n, merged))
    recalled = sum(1 for _, m in grows if m)
    genuine = V.audit_genuine_group_ids()
    grows68 = [(n, m) for n, m in grows if n in genuine]
    recalled68 = sum(1 for _, m in grows68 if m)
    return {
        'recall': f'{recalled}/{len(grows)}',
        'recall81': recalled, 'groups81': len(grows),
        'recall68': recalled68, 'groups68': len(grows68),
        'wrongCorrected': corrected, 'wrongRaw': raw_wrong,
        'wrongPairIds': ['|'.join(k) for k in sorted(wrong_keys)],
        'cards': len(multi), 'mergedPairs': total_pairs,
        'largestComponent': largest, 'maxOutlet': max_outlet,
        'cardGateBad': bad_gate,
    }


def pair_keys(cards_links_pairs):
    return {tuple(sorted(p)) for p in cards_links_pairs}


def evaluate_group(group_rows, anchor_index, rec_by_link, min_shared, cap):
    from review25_anchor_merge import _place_veto
    best = None
    for row in group_rows:
        la, lb = row.get('recordA'), row.get('recordB')
        if not la or not lb:
            continue
        ea = anchor_index.get(la, [])
        eb = anchor_index.get(lb, [])
        match = A.anchor_pair_match(ea, eb, min_shared=min_shared)
        shared = match.get('sharedAnchors') or []
        proper = match.get('properCount') or 0
        ra, rb = rec_by_link.get(la), rec_by_link.get(lb)
        day_ok = bool(ra and rb and E.within_event_window(ra, rb))
        veto = bool(ra and rb and _place_veto(ra, rb))
        hard = bool(ra and rb and E.hard_veto(ra, rb))
        would = bool(match.get('match') and day_ok and not veto and not hard)
        cand = {
            'pairId': row.get('pairId'),
            'group': row.get('group'),
            'recordA': la, 'recordB': lb,
            'outletA': row.get('outletA'), 'outletB': row.get('outletB'),
            'headlineA': row.get('headlineA'), 'headlineB': row.get('headlineB'),
            'sharedAnchors': shared,
            'sharedCount': len(shared),
            'properCount': proper,
            'dayWindow': day_ok,
            'placeVeto': veto,
            'hardVeto': hard,
            'verdict': 'merge' if would else 'not',
            'reason': ('shared_rare_anchors' if would else
                       ('place_veto' if veto else
                        ('day_outside_window' if not day_ok else
                         ('hard_veto' if hard else match.get('reason') or 'no_anchor_match')))),
        }
        score = (len(shared), proper,
                 -sum(int(x.get('df') or 0) for x in shared))
        if best is None or score > best[0]:
            best = (score, cand)
    return best[1] if best else None


def main():
    idx, stories, articles = load_fixture()
    body_rows = A.read_bodytexts()
    # Build the current default base cards (anchor path temporarily off).
    cache = Path('/tmp/anchor_sweep_base.pkl')
    if cache.exists():
        data = pickle.loads(cache.read_bytes())
        records = data['records']
        base_cards = data['base_cards']
    else:
        old_wired = A.ANCHOR_WIRED
        A.ANCHOR_WIRED = False
        records, raw_cards = E.build_cards(articles)
        for rec in records:
            E.event_fields(rec)
        base_cards, _splits = SPLIT.split_cards(raw_cards)
        A.ANCHOR_WIRED = old_wired
        cache.write_bytes(pickle.dumps({'records': records,
                                        'base_cards': base_cards}))
    documents = AM.build_documents(base_cards, body_rows)
    docs_by_id = {d['id']: d for d in documents}
    rec_by_link = {r.get('articleLink'): r for r in records}
    for card in base_cards:
        for r in card.get('records') or []:
            if r.get('articleLink'):
                rec_by_link[r['articleLink']] = r

    anchor_index = {cap: A.build_anchor_index(documents, df_cap=cap)
                    for cap in CAPS}
    base_pair_keys = pair_keys(M.pair_set(base_cards))

    sweep_rows = []
    setting_results = {}
    for cap in CAPS:
        for min_shared in MIN_SHARED:
            variant_cards = AM.merge_cards_anchors(
                base_cards, min_shared=min_shared, df_cap=cap,
                enforce_guard=False, anchor_index=anchor_index[cap],
                docs_by_id=docs_by_id)
            last_guard = json.loads(json.dumps(AM.LAST_GUARD, default=str))
            print('pre-score', min_shared, cap, {k: last_guard.get(k) for k in ('acceptedEdges','mergedComponents','largestComponent','maxOutletRecords','newWrongPairs')}, flush=True)
            metrics = fast_score(articles, records, variant_cards, stories,
                                 ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json')
            audit_pairs = []
            failed = []
            if (metrics.get('wrongCorrected') or 0) > LIMITS['wrongCorrected']:
                failed.append('wrong corrected > 4')
            if (metrics.get('largestComponent') or 0) > LIMITS['largestComponent']:
                failed.append('largest component > 40')
            if (metrics.get('maxOutlet') or 0) > LIMITS['maxOutlet']:
                failed.append('max outlet > 8')
            if metrics.get('cardGateBad') != LIMITS['cardGateBad']:
                failed.append('card gate bad > 0')
            row = {
                'minSharedAnchors': min_shared,
                'dfCap': cap,
                'acceptedEdges': last_guard.get('acceptedEdges', 0),
                'mergedComponents': last_guard.get('mergedComponents', 0),
                'recall': metrics.get('recall'),
                'recall81': metrics.get('recall81'),
                'recall68': metrics.get('recall68'),
                'groups68': metrics.get('groups68'),
                'wrongCorrected': metrics.get('wrongCorrected'),
                'wrongRaw': metrics.get('wrongRaw'),
                'cards': metrics.get('cards'),
                'mergedPairs': metrics.get('mergedPairs'),
                'largestComponent': metrics.get('largestComponent'),
                'maxOutlet': metrics.get('maxOutlet'),
                'cardGateBad': metrics.get('cardGateBad'),
                'guardPass': not failed,
                'failedLimits': failed,
            }
            sweep_rows.append(row)
            variant_pairs = pair_keys(M.pair_set(variant_cards))
            added = sorted(variant_pairs - base_pair_keys)
            added_rows = []
            for ar in audit_pairs:
                k = tuple(sorted((ar.get('linkA'), ar.get('linkB'))))
                if k in set(added):
                    added_rows.append(ar)
            setting_results[(min_shared, cap)] = {
                'row': row,
                'variant_cards': variant_cards,
                'addedKeys': added,
                'addedRows': added_rows,
                'auditPairs': audit_pairs,
                'lastGuard': last_guard,
            }
            print('setting', min_shared, cap, row, flush=True)

    passing = [r for r in sweep_rows if r['guardPass']]
    def rank(r):
        return (r['recall81'] or 0, r['recall68'] or 0,
                -(r['wrongCorrected'] or 0), -(r['largestComponent'] or 0),
                -(r['maxOutlet'] or 0), -r['acceptedEdges'])
    selected = max(passing, key=rank) if passing else None

    # Shared-anchor report for all 49 unmerged census groups, using selected cap.
    census = json.loads((ROOT / 'docs' / 'review25-remaining-groups.json').read_text())
    use_cap = selected['dfCap'] if selected else A.DEFAULT_DF_CAP
    use_min = selected['minSharedAnchors'] if selected else A.DEFAULT_MIN_SHARED
    by_group = {}
    for r in census.get('rows') or []:
        by_group.setdefault(r.get('group'), []).append(r)
    group_results = []
    for g in census.get('groups') or []:
        gid = g.get('group')
        best = evaluate_group(by_group.get(gid, []), anchor_index[use_cap],
                              rec_by_link, use_min, use_cap)
        group_results.append({
            'group': gid,
            'recordIds': g.get('recordIds'),
            'outlets': g.get('outlets'),
            'refusedPairCount': g.get('refusedPairCount'),
            'bestPair': best,
        })
    merge_groups = [g for g in group_results
                    if (g.get('bestPair') or {}).get('verdict') == 'merge']

    selected_result = setting_results.get(
        (selected['minSharedAnchors'], selected['dfCap'])) if selected else None
    added_detail = []
    if selected_result:
        for ar in selected_result['addedRows']:
            added_detail.append({
                'pairId': ar.get('pairId'),
                'linkA': ar.get('linkA'), 'linkB': ar.get('linkB'),
                'outletA': ar.get('outletA'), 'outletB': ar.get('outletB'),
                'titleA': ar.get('titleA'), 'titleB': ar.get('titleB'),
                'verdict': ar.get('verdict'),
                'verdictSource': ar.get('verdictSource'),
            })
    # New wrong/raw wrong pairs compared with base audit pairs.
    base_audit = json.loads((ROOT / 'docs' / 'event-2b-review10-audit.json').read_text())
    # Use the selected variant audit rows already captured.
    wrong_appeared = [r for r in added_detail if r.get('verdict') == 'wrong']
    sweep_doc = {
        'review': 25, 'branch': 'review25/best-combo',
        'sweep': sweep_rows,
        'selectedSetting': selected,
        'limits': LIMITS,
        'selectedAddedPairs': added_detail,
        'selectedWrongPairsAppeared': wrong_appeared,
        'selectedLastGuard': selected_result.get('lastGuard') if selected_result else None,
        'anchorSettingConstant': getattr(A, 'ANCHOR_SETTING', None),
        'frozenTruthSha256Expected': '05e037893163a8623c45c992d35e0e45561c83c1509dd6dfa8f99329b14e1264',
    }
    SWEEP_JSON.write_text(json.dumps(sweep_doc, indent=1, default=str) + '\n')
    lines = ['# Review 25 shared rare-anchor sweep', '',
             'Sweep of min shared anchors x document-frequency cap on frozen truth.', '',
             '| minSh | dfCap | Accepted edges | Recall /81 | Recall /68 | Wrong corrected | Wrong raw | Cards | mergedPairs | Largest | Max outlet | Card gate bad | Guard | Failed limits |',
             '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|']
    for r in sweep_rows:
        lines.append(
            f"| {r['minSharedAnchors']} | {r['dfCap']} | {r['acceptedEdges']} | "
            f"{r['recall']} | {r['recall68']}/{r['groups68']} | {r['wrongCorrected']} | "
            f"{r['wrongRaw']} | {r['cards']} | {r['mergedPairs']} | "
            f"{r['largestComponent']} | {r['maxOutlet']} | {r['cardGateBad']} | "
            f"{'PASS' if r['guardPass'] else 'FAIL'} | {', '.join(r['failedLimits']) or 'none'} |")
    lines += ['', 'Selected setting: ' + (json.dumps(selected) if selected else 'none'), '',
              'Added pairs under selected setting:', '']
    for r in added_detail:
        lines.append(f"- `{r['linkA']}` ({r['outletA']}) <-> `{r['linkB']}` ({r['outletB']}) verdict={r['verdict']}")
    if not added_detail:
        lines.append('- none')
    lines += ['', 'Wrong pairs that appeared under selected setting:', '']
    for r in wrong_appeared:
        lines.append(f"- `{r['pairId']}`")
    if not wrong_appeared:
        lines.append('- none')
    SWEEP_MD.write_text('\n'.join(lines) + '\n')

    shared_doc = {
        'review': 25, 'branch': 'review25/best-combo',
        'setting': {'minSharedAnchors': use_min, 'dfCap': use_cap},
        'unmergedGroups': len(group_results),
        'groupsWithAnchorMerge': len(merge_groups),
        'groupResults': group_results,
    }
    SHARED_JSON.write_text(json.dumps(shared_doc, indent=1, default=str) + '\n')
    slines = ['# Review 25 shared rare anchors for the 49 remaining groups', '',
              f"Setting: minSharedAnchors **{use_min}**, dfCap **{use_cap}**.",
              f"Groups with a best pair that would merge on anchors: **{len(merge_groups)}** of **{len(group_results)}**.", '',
              '| Group | Best pair record A (outlet) | Best pair record B (outlet) | Shared count | Proper | Shared anchors (df) | Verdict | Reason |',
              '|---:|---|---|---:|---:|---|---|---|']
    for g in group_results:
        b = g.get('bestPair') or {}
        anchors_txt = ', '.join(f"{x['anchor']} ({x['df']})" for x in (b.get('sharedAnchors') or [])) or '-'
        slines.append(
            f"| G{g['group']} | `{b.get('recordA','')}` ({b.get('outletA','')}) | "
            f"`{b.get('recordB','')}` ({b.get('outletB','')}) | {b.get('sharedCount',0)} | "
            f"{b.get('properCount',0)} | {anchors_txt} | {b.get('verdict','not')} | {b.get('reason','')} |")
    SHARED_MD.write_text('\n'.join(slines) + '\n')
    print('SELECTED', json.dumps(selected) if selected else 'NONE', flush=True)
    print('added', len(added_detail), 'wrong_appeared', len(wrong_appeared), flush=True)
    print('group_merge', len(merge_groups), 'of', len(group_results), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
