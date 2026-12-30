#!/usr/bin/env python3
"""Review 25 hard blast-radius guard for the evidence-tie rule.

Runs the named rule in collector/review25_tie.py over all baseline cards and
stored body text, prints merged pairs, wrong pairs against the frozen truth,
unlabelled pairs, largest component and max outlet count in one component,
and fails the run if any threshold trips.  Read-only: no engine merge change.
"""
from __future__ import annotations

import collections
import itertools
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import bodytext_fields as B  # noqa: E402
import event as E  # noqa: E402
import review25_tie as T  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402


def norm_title(r):
    return ' '.join(re.findall(r'[a-z0-9]+', str(r.get('title') or '').lower()))


def main():
    idx, stories, articles = load_fixture()
    rows_bt = B.load_sidecar()
    acts = E.load_actions()
    al = E.load_aliases()
    acts_by = {a['id']: a for a in acts}
    _r, cards = E.build_cards(articles)
    for rec in _r:
        E.event_fields(rec)
    cards, _splits = SPLIT.split_cards(cards)
    trecs = []
    for c in cards:
        recs = [r for r in c.get('records') or [] if r.get('articleLink')]
        if not recs:
            continue
        trecs.append(recs)
    # Attach stored body text and fill only still-empty typed fields.
    all_recs = []
    for ci, recs in enumerate(trecs):
        for rec in recs:
            link = rec.get('articleLink')
            row = rows_bt.get(link)
            if row:
                rec['bodyText'] = row.get('text') or ''
                ex = B.extract_fields(row, al, acts)
                if ex:
                    if not rec.get('subject') and ex.get('subject'):
                        v = ex['subject']['value']
                        rec['subject'] = {'type': v['type'], 'key': v['key'],
                                          'surface': v['surface'], 'source': 'bodytext'}
                    if not rec.get('place') and ex.get('place'):
                        v = ex['place']['value']
                        rec['place'] = {'text': v['surface'], 'key': v['key'],
                                        'type': v.get('type', 'place'), 'source': 'bodytext'}
                    if not rec.get('action') and ex.get('action'):
                        rec['action'] = ex['action']['value']
                rec.pop('_eventFields', None)
                E.event_fields(rec)
            rec['_tiCard'] = ci
            all_recs.append(rec)

    tie_counts = T.candidate_tie_counts(all_recs, al)
    # Inverted index of rare ties, capped by rarity count.
    index = collections.defaultdict(list)
    for ri, rec in enumerate(all_recs):
        seen = set()
        for kind, vals in T._tie_candidates(rec, al).items():
            for val in vals:
                if tie_counts.get((kind, val), 0) > T.RARE_STRING_MAX_RECORDS:
                    continue
                if (kind, val) not in seen:
                    seen.add((kind, val))
                    index[(kind, val)].append(ri)
    candidate_pairs = set()
    for key, idxs in index.items():
        if len(idxs) < 2:
            continue
        for a, b in itertools.combinations(sorted(idxs), 2):
            if all_recs[a]['_tiCard'] != all_recs[b]['_tiCard']:
                candidate_pairs.add((a, b))
    print(f'candidate record pairs from rare ties={len(candidate_pairs)}', flush=True)

    nc = len(trecs)
    parent = list(range(nc))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    links = []
    for ai, (ia, ib) in enumerate(sorted(candidate_pairs)):
        if find(all_recs[ia]['_tiCard']) == find(all_recs[ib]['_tiCard']):
            continue
        dec = T.tie_pair_decision(all_recs[ia], all_recs[ib], tie_counts, al)
        if dec:
            union(all_recs[ia]['_tiCard'], all_recs[ib]['_tiCard'])
            links.append({
                'pair': [all_recs[ia]['articleLink'], all_recs[ib]['articleLink']],
                'titleA': all_recs[ia].get('title'), 'titleB': all_recs[ib].get('title'),
                'conditions': dec['conditions'],
            })
        if ai and ai % 50000 == 0:
            print(f'checked {ai}/{len(candidate_pairs)}', flush=True)

    comps = collections.defaultdict(list)
    for ci in range(nc):
        comps[find(ci)].append(ci)
    # every record by link for truth/outlet lookups
    by_link = {}
    comp_recs = {}
    for root, cis in comps.items():
        recs = []
        for ci in cis:
            recs.extend(trecs[ci])
        comp_recs[root] = recs
        for r in recs:
            by_link[r['articleLink']] = r
    link_root = {r['articleLink']: root for root, recs in comp_recs.items() for r in recs}

    truth_doc = json.loads((ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json').read_text())
    truth = {tuple(sorted((p['linkA'], p['linkB']))): p.get('verdict') for p in truth_doc['pairs']}
    total_pairs = 0
    truth_correct = truth_wrong = unlabelled_truth = 0
    multi_comps = []
    for root, recs in comp_recs.items():
        if len({r['articleLink'] for r in recs}) < 2:
            continue
        outlets = collections.Counter(
            str(r.get('ownerGroup') or r.get('outlet') or '') for r in recs)
        max_out = max(outlets.values() or [0])
        if len(outlets) < 2:
            continue
        n = len({r['articleLink'] for r in recs})
        pairs = n * (n - 1) // 2
        total_pairs += pairs
        multi_comps.append({'records': n, 'pairs': pairs, 'max_outlet': max_out,
                            'outlets': len(outlets)})
    # Count truth-labelled pairs that are now inside one component.
    truth_wrong_pairs = []
    for key, v in truth.items():
        if key[0] in link_root and key[1] in link_root and link_root[key[0]] == link_root[key[1]]:
            if v == 'wrong':
                truth_wrong_pairs.append(key)
                truth_wrong += 1
            else:
                truth_correct += 1
    unlabelled_truth = max(0, total_pairs - truth_wrong - truth_correct)
    largest = max((c['records'] for c in multi_comps), default=0)
    max_out = max((c['max_outlet'] for c in multi_comps), default=0)
    guard = T.guard_verdict(total_pairs, truth_wrong, unlabelled_truth,
                            [{'records': c['records'], 'max_outlet': c['max_outlet']}
                             for c in multi_comps])
    # guard wrong count uses truth wrong (+ any checker wrong named separately)
    guard['wrong_pairs_frozen_truth'] = truth_wrong
    out = {
        'probe': 'review25_evidence_tie global blast-radius guard',
        'cards_baseline': nc,
        'candidate_record_pairs': len(candidate_pairs),
        'union_links': len(links),
        'components_multi_outlet': len(multi_comps),
        'merged_pairs': total_pairs,
        'wrong_pairs_frozen_truth': truth_wrong,
        'truth_wrong_examples': [{'pairId': str(k), 'titleA': by_link[k[0]].get('title'),
                                  'titleB': by_link[k[1]].get('title')}
                                 for k in truth_wrong_pairs[:20]],
        'unlabelled_pairs': unlabelled_truth,
        'correct_pairs_frozen_truth': truth_correct,
        'largest_component_records': largest,
        'max_outlet_in_component': max_out,
        'guard': guard,
        'links': links[:100],
        'top_components': sorted(multi_comps, key=lambda c: c['records'], reverse=True)[:10],
    }
    (ROOT / 'docs' / 'review25-tie-guard.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print(f"baseline_cards={nc} union_links={len(links)} multi_components={len(multi_comps)}")
    print(f"merged_pairs={total_pairs} wrong_frozen_truth={truth_wrong} "
          f"wrong_frozen_examples={len(truth_wrong_pairs[:20])} unlabelled={unlabelled_truth}")
    print(f"largest_component_records={largest} max_outlet_in_component={max_out}")
    print(f"GUARD_VERDICT={guard['verdict']} reasons={guard['reasons']}")
    return 0 if guard['verdict'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
