#!/usr/bin/env python3
"""Review 25: print action-only conflicts in the genuine groups and action distribution."""
from __future__ import annotations
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E
from snapshot_fixture import load_fixture
import event_2b_audit_score as SCORE
from review23_recall_diagnose import genuine_groups
from event2b_review10_verify import diagnosis, uniq


def main():
    _idx, stories, articles = load_fixture()
    _r, cards = E.build_cards(articles)
    audit_rows = SCORE.parse_audit((ROOT / 'docs' / 'event-2a-audit.md').read_text(encoding='utf-8'))
    for row in audit_rows:
        s = next((x for x in stories if x['id'] == row['id']), None)
        row['outletForLink'] = {}
        if s:
            for o in s.get('outlets') or []:
                for a in o.get('articles') or []:
                    if isinstance(a, dict) and a.get('link'):
                        row['outletForLink'][a['link']] = o.get('outlet')
    _t, eg = SCORE.build_audit_truth(audit_rows, stories)
    labels = {int(g['n']): g for g in json.loads((ROOT / 'docs' / 'event-2b-group-labels.json').read_text())['groups']}
    card_of = {r['articleLink']: c['id'] for c in cards for r in c['records'] if r.get('articleLink')}
    rec_of = {r['articleLink']: r for c in cards for r in c['records'] if r.get('articleLink')}
    groups = [g for g in eg.values() if len(g['links']) >= 2]
    genuine = set(genuine_groups())
    rows = []
    for n, g in enumerate(groups, 1):
        if labels.get(n, {}).get('label') != 'news' or n in (11, 14, 24):
            continue
        if n not in genuine:
            continue
        cids = {card_of.get(l) for l in g['links']}
        merged = len(cids) == 1 and None not in cids
        rl = [rec_of[l] for l in g['links'] if l in rec_of]
        if not merged and diagnosis(rl) == 'field_conflict:action':
            rows.append((n, rl))
    print(f'unmerged genuine action-only conflict groups={len(rows)}')
    pair_counts = Counter()
    for n, rl in rows:
        acts = uniq(r.get('action') for r in rl)
        for i in range(len(acts)):
            for j in range(i + 1, len(acts)):
                pair_counts[tuple(sorted((acts[i], acts[j])))] += 1
        print(f'\nGroup {n} | actions={",".join(acts)}')
        for i in range(len(rl)):
            for j in range(i + 1, len(rl)):
                a, b = rl[i], rl[j]
                if a.get('action') != b.get('action'):
                    print(f"  {a.get('action')} | {a.get('title')} || {b.get('action')} | {b.get('title')}")
    print('\n=== ACTION-ONLY CONFLICT ACTION-PAIR DISTRIBUTION ===')
    for pair, count in pair_counts.most_common():
        print(f'{count:3d}  {pair[0]} / {pair[1]}')
    merged_pairs = Counter()
    cross = 0
    for c in cards:
        recs = [r for r in c['records'] if r.get('articleLink')]
        for i in range(len(recs)):
            for j in range(i + 1, len(recs)):
                a, b = recs[i], recs[j]
                if a.get('action') and b.get('action') and a.get('action') != b.get('action'):
                    merged_pairs[tuple(sorted((a['action'], b['action'])))] += 1
                    cross += 1
    print(f'\n=== MERGED CROSS-ACTION PAIR DISTRIBUTION (total={cross}) ===')
    for pair, count in merged_pairs.most_common():
        print(f'{count:3d}  {pair[0]} / {pair[1]}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
