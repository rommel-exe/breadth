#!/usr/bin/env python3
"""Build the Review 25 blocking-edge table for the 51 unmerged groups.

Base is review25/conflict commit 197f110 (recall 30/81).  For each unmerged
group, choose the closest cross-card pair of records from different outlets.
"Closest" means fewest blocking fields, then smallest cause severity, then
smallest day gap.  The pair must not already be compatible in the engine.
"""
from __future__ import annotations

import collections
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E
import split_mixed_cards as SPLIT
import event2b_review10_checker as C
import event_2b_audit_score as SCORE
from snapshot_fixture import load_fixture

BASE_REF = '197f110'
ORDER = ['missing subject', 'subject disagree', 'missing action',
         'action pair not in the table', 'day outside the window',
         'place veto', 'missing place', 'other']
SEV = {'missing place': 1, 'day outside the window': 2, 'place veto': 3,
       'action pair not in the table': 4, 'missing action': 5,
       'subject disagree': 6, 'missing subject': 7, 'other': 8}
CAUSE_INFO = {
    'missing subject': ('data', 'Record has no stored subject; the headline usually does not supply one.'),
    'subject disagree': ('data', 'Records store different subjects; one extraction is wrong or too broad.'),
    'missing action': ('data', 'Record has no usable action; needs extraction or data.'),
    'action pair not in the table': ('rule', 'Could add an action compatibility/stage pair; tested one pair at a time.'),
    'day outside the window': ('rule', 'Could widen the window; tested +1 day for exact subject/action/place.'),
    'place veto': ('data', 'Both places are present and conflict; relaxing would merge different places.'),
    'missing place': ('rule', 'Could treat a missing place as unknown; tested with subject/action/day agreement.'),
    'other': ('data/layout', 'Piece type, anchor layout, region-only subject or another non-field gate.'),
}


def valid_action(r):
    a = r.get('action') or ''
    return a not in ('', 'none', 'other')


def subj_key(r):
    s = r.get('subject') or {}
    return (s.get('type') or '', s.get('key') or '')


def place_keys(r):
    try:
        return sorted(set(SPLIT.record_place_keys(r)))
    except Exception:
        return []


def day_iso(r):
    return (r.get('day') or {}).get('iso') or ''


def blockers(a, b):
    out = []
    sa, sb = subj_key(a), subj_key(b)
    if not sa[1] or not sb[1]:
        out.append(('missing subject', sa[1] or '<missing>', sb[1] or '<missing>'))
    elif sa != sb:
        out.append(('subject disagree', f'{sa[0]}:{sa[1]}', f'{sb[0]}:{sb[1]}'))
    aa = a.get('action') if valid_action(a) else ''
    bb = b.get('action') if valid_action(b) else ''
    table = set(E.ACTION_COMPAT_PAIRS) | set(E.STAGE_AFTERMATH_PAIRS)
    if not aa or not bb:
        out.append(('missing action', aa or '<missing>', bb or '<missing>'))
    elif aa != bb and tuple(sorted((aa, bb))) not in table:
        out.append(('action pair not in the table', aa, bb))
    da, db = day_iso(a), day_iso(b)
    if not da or not db:
        out.append(('other', da or '<missing>', db or '<missing>'))
    elif not E.within_event_window(a, b):
        try:
            d = int(E.day_distance(da, db))
        except Exception:
            d = '?'
        out.append(('day outside the window', da, f'{db} ({d} days)'))
    pa, pb = place_keys(a), place_keys(b)
    if pa and pb:
        wv = E.hard_veto(a, b) or {}
        if wv.get('type') in ('place_conflict', 'locality', 'waterway'):
            reason = str(wv.get('reason') or '')
            pair_txt = reason.split(':', 1)[1] if ':' in reason else reason
            vals = pair_txt.split('_vs_', 1)
            v1 = vals[0] if vals else pair_txt
            v2 = vals[1] if len(vals) > 1 else pair_txt
            out.append(('place veto', v1, v2))
        elif pa != pb and not SPLIT.places_share_chain(sorted(set(pa) | set(pb))):
            out.append(('place veto', '/'.join(pa), '/'.join(pb)))
    elif not pa or not pb:
        out.append(('missing place', '/'.join(pa) or '<missing>', '/'.join(pb) or '<missing>'))
    if ((a.get('pieceType') or 'straight_news') != 'straight_news'
            or (b.get('pieceType') or 'straight_news') != 'straight_news'):
        out.append(('other', a.get('pieceType') or 'straight_news',
                    b.get('pieceType') or 'straight_news'))
    hv = E.hard_veto(a, b)
    if hv and hv.get('type') not in ('place_conflict', 'locality', 'waterway'):
        reason = str(hv.get('reason') or hv.get('type'))
        if not any(x[0] == 'other' and reason in str(x[1]) for x in out):
            out.append(('other', reason, 'hard_veto'))
    return out


def gap_tuple(a, b, bs):
    primary = min([ORDER.index(x[0]) for x in bs if x[0] in ORDER] or [9])
    cats = sorted({x[0] for x in bs}, key=lambda x: ORDER.index(x) if x in ORDER else 9)
    sev = min([SEV.get(c, 8) for c in cats] or [0])
    try:
        dd = abs(E.day_distance(day_iso(a), day_iso(b))) if day_iso(a) and day_iso(b) else 99
    except Exception:
        dd = 99
    return (len(bs), sev, dd, primary)


def main():
    idx, stories, articles = load_fixture()
    by_link = {a.get('link'): a for a in articles}
    acts = E.load_actions()
    aliases = E.load_aliases()
    ab = {a['id']: a for a in acts}
    records, cards = E.build_cards(articles)
    for r in records:
        E.event_fields(r)
    cards, _splits = SPLIT.split_cards(cards)
    card_of = {r.get('articleLink'): c for c in cards for r in c.get('records') or [] if r.get('articleLink')}
    rec_of = {r.get('articleLink'): r for c in cards for r in c.get('records') or [] if r.get('articleLink')}

    audit_rows = SCORE.parse_audit((ROOT / 'docs/event-2a-audit.md').read_text())
    for row in audit_rows:
        s = next((x for x in stories if x['id'] == row['id']), None)
        row['outletForLink'] = {}
        if s:
            for o in s.get('outlets') or []:
                for a in o.get('articles') or []:
                    if isinstance(a, dict) and a.get('link'):
                        row['outletForLink'][a['link']] = o.get('outlet')
    _t, eg = SCORE.build_audit_truth(audit_rows, stories)
    labels = {int(g['n']): g for g in json.loads((ROOT / 'docs/event-2b-group-labels.json').read_text())['groups']}
    groups = [g for g in eg.values() if len(g['links']) >= 2]
    gmap = {n: g for n, g in enumerate(groups, 1)
            if labels.get(n, {}).get('label') == 'news' and n not in (11, 14, 24)}
    base_doc = json.loads(subprocess.check_output(
        ['git', 'show', f'{BASE_REF}:docs/event-2b-review10-groups.json'], text=True))
    merged_groups = {r['group'] for r in base_doc['groups'] if r['merged']}
    unmerged = sorted(set(gmap) - merged_groups)

    rows = []
    for n in unmerged:
        links = sorted(gmap[n]['links'])
        recs = []
        for l in links:
            r = rec_of.get(l)
            if not r:
                art = by_link.get(l)
                if art:
                    r = E.extract_record(art, acts, aliases, None)
                    E.apply_empty_field_fallback(r, ab, aliases)
                    E.event_fields(r)
            if r:
                recs.append(r)
        cands = []
        for i in range(len(recs)):
            for j in range(i + 1, len(recs)):
                a, b = recs[i], recs[j]
                if a.get('outlet') == b.get('outlet'):
                    continue
                if card_of.get(a.get('articleLink')) is card_of.get(b.get('articleLink')) and card_of.get(a.get('articleLink')) is not None:
                    continue
                comp = E.compatible(a, b)
                proof = E.pair_identity_proof(a, b)
                if comp:
                    continue
                bs = blockers(a, b)
                if not bs:
                    bs = [('other', 'proof=' + (proof.get('reason') or 'no_match'), 'cards separate')]
                bs_sorted = sorted(bs, key=lambda x: ORDER.index(x[0]) if x[0] in ORDER else 9)
                gap = gap_tuple(a, b, bs)
                cands.append((gap, bs_sorted[0][0], bs_sorted[0][1], bs_sorted[0][2],
                              a.get('outlet'), b.get('outlet'), a, b, bs_sorted, proof))
        if not cands:
            rows.append({'group': n, 'error': 'no incompatible cross-card pair'})
            continue
        cands.sort(key=lambda x: (x[0], x[1], x[4], x[5],
                                  str(x[6].get('title')), str(x[7].get('title'))))
        gap, cause, v1, v2, oa, ob, a, b, bs, proof = cands[0]
        fv, note, fa, fb = C.pair_verdict(a, b)
        rows.append({
            'group': n,
            'gap': {'blockers': gap[0], 'causeSeverity': gap[1], 'dayGap': gap[2],
                    'order': list(gap)},
            'gapText': f"{gap[0]} blocker(s), {cause}, day gap {gap[2]}",
            'cause': cause,
            'fixability': CAUSE_INFO.get(cause, ('data', ''))[0],
            'outlets': [oa, ob],
            'headlines': [a.get('title'), b.get('title')],
            'storedFactsA': fa,
            'storedFactsB': fb,
            'recordFieldsA': {
                'subject': a.get('subject'), 'action': a.get('action'), 'day': a.get('day'),
                'place': a.get('place'), 'places': place_keys(a), 'pieceType': a.get('pieceType'),
            },
            'recordFieldsB': {
                'subject': b.get('subject'), 'action': b.get('action'), 'day': b.get('day'),
                'place': b.get('place'), 'places': place_keys(b), 'pieceType': b.get('pieceType'),
            },
            'blockingField': cause,
            'blockingValues': [v1, v2],
            'allBlockers': [{'field': x[0], 'valueA': x[1], 'valueB': x[2]} for x in bs],
            'proofReason': proof.get('reason') or ('ok:' + str(proof.get('route'))),
            'checkerVerdict': fv,
            'candidatePairsInGroup': len(cands),
            'links': [a.get('articleLink'), b.get('articleLink')],
        })
    rows.sort(key=lambda r: (tuple(r.get('gap', {}).get('order', [99])), r['group']))
    counts = dict(collections.Counter(r.get('cause') for r in rows))
    cause_summary = []
    for cause in ORDER:
        cause_summary.append({
            'cause': cause,
            'groups': counts.get(cause, 0),
            'fixability': CAUSE_INFO[cause][0],
            'note': CAUSE_INFO[cause][1],
        })
    out = {
        'review': 25,
        'baseRef': BASE_REF,
        'baseRecall': '30/81',
        'unmergedGroups': len(rows),
        'ordering': 'Closest first: number of blocking fields, then cause severity (missing place, day window, place veto, action pair, missing action, subject disagree, missing subject, other), then day gap.',
        'causeSummary': cause_summary,
        'rows': rows,
    }
    (ROOT / 'docs/review25-blocking-edge-table.json').write_text(json.dumps(out, indent=1, default=str) + '\n')
    lines = [
        '# Review 25 blocking-edge table (51 unmerged groups)',
        '',
        f'Base: `{BASE_REF}` (recall 30/81, 51 unmerged groups). Closest pair per group: fewest blocking fields first, then cause severity, then day gap.',
        '',
        '| Rank | Group | Gap | Outlets A/B | Headlines A / B | Stored facts A / B | Blocking field and values A / B |',
        '|---:|---:|---|---|---|---|---|',
    ]
    for rank, r in enumerate(rows, 1):
        if 'error' in r:
            lines.append(f"| {rank} | {r['group']} | — | — | — | — | {r['error']} |")
            continue
        facts_a = json.dumps(r['storedFactsA'], sort_keys=True, separators=(',', ':'))
        facts_b = json.dumps(r['storedFactsB'], sort_keys=True, separators=(',', ':'))
        headline_a = str(r['headlines'][0] or '').replace('|', '/')
        headline_b = str(r['headlines'][1] or '').replace('|', '/')
        val_a = str(r['blockingValues'][0]).replace('|', '/')
        val_b = str(r['blockingValues'][1]).replace('|', '/')
        lines.append(
            f"| {rank} | G{r['group']} | {r['gapText']} | {r['outlets'][0]} / {r['outlets'][1]} | "
            f"{headline_a} || {headline_b} | {facts_a} || {facts_b} | "
            f"{r['blockingField']}: `{val_a}` vs `{val_b}` |"
        )
    lines += ['', '## Cause counts', '', '| Cause | Groups | Fixability | Note |', '|---|---:|---|---|']
    for c in cause_summary:
        lines.append(f"| {c['cause']} | {c['groups']} | {c['fixability']} | {c['note']} |")
    (ROOT / 'docs/review25-blocking-edge-table.md').write_text('\n'.join(lines) + '\n')
    print('unmerged', len(rows), 'counts', counts)
    print('wrote docs/review25-blocking-edge-table.*')


if __name__ == '__main__':
    main()
