#!/usr/bin/env python3
"""Review 25 census of the 55 baseline unmerged groups.

Baseline is the last commit before the A4 tie rule was wired into the engine
(4a2f2c1), where recall was 26/81 and 55 groups did not merge.
One line per group: group, records, first stopping condition.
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
import bodytext_fields as B
from snapshot_fixture import load_fixture
import event_2b_audit_score as SCORE

BASE_REF = '4a2f2c1'
CONDITIONS = [
    'only one record',
    'no action at all',
    'record missing the field',
    'subject disagree',
    'day outside window',
    'action pair not in the table',
    'place conflict',
]


def _valid_action(rec):
    return (rec.get('action') or '') not in ('', 'none', 'other')


def _has_place(rec):
    return bool((rec.get('place') or {}).get('key') or E.event_fields(rec).get('placeLocality')
                or E.event_fields(rec).get('placeRegion')
                or (rec.get('subject') or {}).get('type') == 'place')


def _has_full_text(link, rows_bt):
    row = rows_bt.get(link)
    return bool(row and (row.get('text') or '').strip() and not B.is_weak(row))


def main():
    idx, stories, articles = load_fixture()
    by_link = {a.get('link'): a for a in articles}
    rows_bt = B.load_sidecar()
    acts = E.load_actions()
    aliases = E.load_aliases()
    ab = {a['id']: a for a in acts}
    base_groups = json.loads(subprocess.check_output(
        ['git', 'show', f'{BASE_REF}:docs/event-2b-review10-groups.json'], text=True))['groups']
    base_unmerged = {int(g['group']): g for g in base_groups if not g['merged']}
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
    table = set(E.ACTION_COMPAT_PAIRS) | set(E.STAGE_AFTERMATH_PAIRS)
    lines = []
    for gnum in sorted(base_unmerged):
        g = gmap[gnum]
        links = sorted(g['links'])
        recs = []
        for l in links:
            art = by_link.get(l)
            if not art:
                continue
            r = E.extract_record(art, acts, aliases, None)
            E.apply_empty_field_fallback(r, ab, aliases)
            E.event_fields(r)
            recs.append((l, r))
        missing = []
        for l, r in recs:
            ms = []
            if not _valid_action(r):
                ms.append('action')
            if not (r.get('subject') or {}).get('key'):
                ms.append('subject')
            if not _has_place(r):
                ms.append('place')
            if not (r.get('day') or {}).get('iso'):
                ms.append('day')
            if ms:
                missing.append((l, r, ms))
        subkeys = {((r.get('subject') or {}).get('type'), (r.get('subject') or {}).get('key'))
                   for _, r in recs if (r.get('subject') or {}).get('key')}
        actsv = [r.get('action') for _, r in recs if _valid_action(r)]
        act_bad = False
        if len(set(actsv)) > 1:
            for i in range(len(recs)):
                for j in range(i + 1, len(recs)):
                    a, b = recs[i][1], recs[j][1]
                    aa, bb = a.get('action') or '', b.get('action') or ''
                    if (_valid_action(a) and _valid_action(b) and aa != bb
                            and tuple(sorted((aa, bb))) not in table):
                        act_bad = True
        day_bad = any(not E.within_event_window(recs[i][1], recs[j][1])
                      for i in range(len(recs)) for j in range(i + 1, len(recs)))
        place_bad = any((hv := E.hard_veto(recs[i][1], recs[j][1]))
                        and hv.get('type') in ('place_conflict', 'locality', 'waterway')
                        for i in range(len(recs)) for j in range(i + 1, len(recs)))
        if len(recs) <= 1:
            cond = 'only one record'
        elif not actsv:
            cond = 'no action at all'
        elif missing:
            cond = 'record missing the field'
        elif len(subkeys) > 1:
            cond = 'subject disagree'
        elif day_bad:
            cond = 'day outside window'
        elif act_bad:
            cond = 'action pair not in the table'
        elif place_bad:
            cond = 'place conflict'
        else:
            cond = 'no shared identity/tie'
        lines.append({
            'group': gnum,
            'records': len(recs),
            'condition': cond,
            'missingFields': dict(collections.Counter(m for _, _, ms in missing for m in ms)),
            'fullBodyTextAnyRecord': any(_has_full_text(l, rows_bt) for l in links),
            'fullBodyTextAllRecords': all(_has_full_text(l, rows_bt) for l in links),
            'fullBodyTextMissingRecords': bool(missing) and all(_has_full_text(l, rows_bt) for l, _, _ in missing),
        })
    summary = []
    for cond in CONDITIONS:
        rows = [x for x in lines if x['condition'] == cond]
        if not rows and cond not in {x['condition'] for x in lines}:
            summary.append({'condition': cond, 'groups': 0,
                            'fullBodyTextAnyRecord': 0, 'fullBodyTextAllRecords': 0,
                            'fullBodyTextMissingRecords': 0})
            continue
        summary.append({
            'condition': cond,
            'groups': len(rows),
            'fullBodyTextAnyRecord': sum(1 for x in rows if x['fullBodyTextAnyRecord']),
            'fullBodyTextAllRecords': sum(1 for x in rows if x['fullBodyTextAllRecords']),
            'fullBodyTextMissingRecords': sum(1 for x in rows if x['fullBodyTextMissingRecords']),
        })
    # Any residual fallback rows, kept explicit if present.
    other = [x for x in lines if x['condition'] not in CONDITIONS]
    if other:
        conds = sorted({x['condition'] for x in other})
        for cond in conds:
            rows = [x for x in other if x['condition'] == cond]
            summary.append({'condition': cond, 'groups': len(rows),
                            'fullBodyTextAnyRecord': sum(1 for x in rows if x['fullBodyTextAnyRecord']),
                            'fullBodyTextAllRecords': sum(1 for x in rows if x['fullBodyTextAllRecords']),
                            'fullBodyTextMissingRecords': sum(1 for x in rows if x['fullBodyTextMissingRecords'])})
    out = {
        'baselineRef': BASE_REF,
        'baselineRecall': '26/81',
        'unmergedGroups': len(lines),
        'definition': 'First stopping condition in this order: only one record; no action at all; record missing the field (action, subject, place or day); subject disagree; day outside window; action pair not in the table; place conflict. Full body text means a non-weak sidecar row with text.',
        'lines': lines,
        'summary': summary,
    }
    (ROOT / 'docs/review25-unmerged-census.json').write_text(json.dumps(out, indent=1) + '\n')
    print(f'# Review 25 unmerged census (baseline {BASE_REF}, recall 26/81)')
    print('')
    for x in lines:
        print(f"G{x['group']} | records {x['records']} | {x['condition']}")
    print('')
    print('| Condition | Groups stopped | Full body stored (any record) | Full body stored (all records) |')
    print('|---|---:|---:|---:|')
    for s in summary:
        print(f"| {s['condition']} | {s['groups']} | {s['fullBodyTextAnyRecord']} | {s['fullBodyTextAllRecords']} |")
    print('')
    print(f"Total unmerged groups: {len(lines)}")


if __name__ == '__main__':
    main()
