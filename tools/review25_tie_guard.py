#!/usr/bin/env python3
"""Review 25 tightened evidence-tie global guard, with attempt table.

Each attempt applies more rules and prints the same hard-gate numbers:
merged pairs, frozen wrong (truth-first checker semantics), unlabelled,
largest component records and max single outlet in a component.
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
import event2b_review10_checker as C  # noqa: E402
import review25_tie as T  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402

from snapshot_fixture import load_fixture  # noqa: E402


def norm_title(r):
    return ' '.join(re.findall(r'[a-z0-9]+', str(r.get('title') or '').lower()))


def main():
    idx, stories, articles = load_fixture()
    rows_bt = B.load_sidecar()
    corpus = T.CorpusIndex(articles, rows_bt)
    acts = E.load_actions()
    al = E.load_aliases()
    _r, cards = E.build_cards(articles)
    for rec in _r:
        E.event_fields(rec)
    cards, _splits = SPLIT.split_cards(cards)
    trecs = []
    for c in cards:
        recs = [r for r in c.get('records') or [] if r.get('articleLink')]
        if recs:
            trecs.append(recs)
    # Keep baseline records untouched for checker metrics; use copies for rule decisions.
    all_recs = []
    for ci, recs in enumerate(trecs):
        for rec in recs:
            rc = dict(rec)
            link = rc.get('articleLink')
            row = rows_bt.get(link)
            if row:
                rc['bodyText'] = row.get('text') or ''
                ex = B.extract_fields(row, al, acts)
                if ex:
                    if not rc.get('subject') and ex.get('subject'):
                        v = ex['subject']['value']
                        rc['subject'] = {'type': v['type'], 'key': v['key'],
                                         'surface': v['surface'], 'source': 'bodytext'}
                    if not rc.get('place') and ex.get('place'):
                        v = ex['place']['value']
                        rc['place'] = {'text': v['surface'], 'key': v['key'],
                                       'type': v.get('type', 'place'), 'source': 'bodytext'}
                    if not rc.get('action') and ex.get('action'):
                        rc['action'] = ex['action']['value']
                rc.pop('_eventFields', None)
                E.event_fields(rc)
            rc['_tiCard'] = ci
            all_recs.append(rc)

    truth_doc = json.loads((ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json').read_text())
    truth = {tuple(sorted((p['linkA'], p['linkB']))): p.get('verdict') for p in truth_doc['pairs']}
    by_link = {r['articleLink']: r for r in all_recs}
    rec_cands = [T._tie_candidates(r, al) for r in all_recs]
    old_record_counts = collections.Counter()
    for cand in rec_cands:
        for kind, vals in cand.items():
            for val in vals:
                old_record_counts[(kind, val)] += 1

    _nt_cache = {}
    def _nt(r):
        link = r['articleLink']
        if link not in _nt_cache:
            _nt_cache[link] = norm_title(r)
        return _nt_cache[link]

    _verdict_cache = {}
    def verdict_pair(a, b):
        key = tuple(sorted((a['articleLink'], b['articleLink'])))
        if key in _verdict_cache:
            return _verdict_cache[key]
        if key in truth:
            v = 'wrong' if truth[key] == 'wrong' else 'correct'
        else:
            na, nb = _nt(a), _nt(b)
            if len(na) >= 20 and na == nb:
                v = 'correct'
            else:
                v = C.pair_verdict(a, b)[0]
        _verdict_cache[key] = v
        return v

    def build_candidate_pairs(rare_max, max_tie_records, use_corpus, legacy=False):
        index = collections.defaultdict(list)
        for ri, cand in enumerate(rec_cands):
            for kind, vals in cand.items():
                for val in vals:
                    if legacy:
                        if old_record_counts.get((kind, val), 0) > 20:
                            continue
                    else:
                        n = corpus.article_count(val)
                        if rare_max is not None and n > rare_max:
                            continue
                        if max_tie_records is not None and n > max_tie_records:
                            continue
                    index[(kind, val)].append(ri)
        pairset = set()
        for key, idxs in index.items():
            if len(idxs) < 2:
                continue
            for a, b in itertools.combinations(sorted(idxs), 2):
                if all_recs[a]['_tiCard'] != all_recs[b]['_tiCard']:
                    pairset.add((a, b))
        return sorted(pairset)

    def run_attempt(cfg):
        legacy = cfg.get('legacy', False)
        rare_max = cfg.get('rare_max_articles')
        max_tie_records = cfg.get('max_tie_records')
        pairs = build_candidate_pairs(rare_max, max_tie_records, not legacy, legacy)
        links = []
        for ia, ib in pairs:
            a, b = all_recs[ia], all_recs[ib]
            if legacy:
                dec = T.tie_pair_decision(
                    a, b, tie_counts=old_record_counts, aliases=al, max_records=20,
                    corpus_index=None, rare_max_articles=None, max_tie_records=None,
                    exclude_titles=False, exclude_shared_subject=False)
            else:
                dec = T.tie_pair_decision(
                    a, b, corpus_index=corpus, rare_max_articles=rare_max,
                    max_tie_records=max_tie_records, exclude_titles=True,
                    exclude_shared_subject=True)
            if not dec:
                continue
            links.append({
                'a': a['_tiCard'], 'b': b['_tiCard'],
                'links': [a['articleLink'], b['articleLink']],
                'titleA': a.get('title'), 'titleB': b.get('title'),
                'conditions': dec['conditions'],
                'ties': dec.get('ties') or [],
            })
        rejected = []
        if cfg.get('no_chain'):
            base_sizes = {ci: len(recs) for ci, recs in enumerate(trecs)}
            accepted, rejected = T.filter_no_chain(
                base_sizes, links,
                max_component_records=cfg.get('max_component_records', 2),
                one_tie_per_component=True)
        else:
            accepted = links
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
        for l in accepted:
            union(l['a'], l['b'])
        comps = collections.defaultdict(list)
        for ci in range(nc):
            comps[find(ci)].append(ci)
        # Component metrics and pair verdicts.
        merged_pairs = wrong = unlabelled = correct = 0
        multi_comps = []
        wrong_examples = []
        for root, cis in comps.items():
            recs = [r for ci in cis for r in trecs[ci]]
            link_set = {r['articleLink'] for r in recs}
            if len(link_set) < 2:
                continue
            outlets = collections.Counter(str(r.get('outlet') or '') for r in recs)
            if len(outlets) < 2:
                continue
            max_out = max(outlets.values() or [0])
            n = len(link_set)
            pairs_n = n * (n - 1) // 2
            merged_pairs += pairs_n
            multi_comps.append({'records': n, 'pairs': pairs_n, 'max_outlet': max_out,
                                'outlets': len(outlets)})
            # Evaluate every pair in this multi-outlet component.
            for a, b in itertools.combinations(recs, 2):
                if a['articleLink'] == b['articleLink']:
                    continue
                v = verdict_pair(a, b)
                if v == 'wrong':
                    wrong += 1
                    if len(wrong_examples) < 30:
                        wrong_examples.append({
                            'pairId': str(tuple(sorted((a['articleLink'], b['articleLink'])))),
                            'titleA': a.get('title'), 'titleB': b.get('title')})
                elif v == 'unlabelled':
                    unlabelled += 1
                else:
                    correct += 1
        largest = max((c['records'] for c in multi_comps), default=0)
        max_out = max((c['max_outlet'] for c in multi_comps), default=0)
        guard = T.guard_verdict(merged_pairs, wrong, unlabelled,
                                [{'records': c['records'], 'max_outlet': c['max_outlet']}
                                 for c in multi_comps])
        res = {
            'attempt': cfg['name'],
            'merged_pairs': merged_pairs,
            'frozen_wrong': wrong,
            'unlabelled': unlabelled,
            'correct': correct,
            'largest_component': largest,
            'max_outlet': max_out,
            'guard_verdict': guard['verdict'],
            'guard_reasons': guard['reasons'],
            'candidate_pairs': len(pairs),
            'accepted_links': len(accepted),
            'rejected_links': len(rejected),
            'wrong_examples': wrong_examples,
            'accepted_details': accepted[:50],
            'rejected_details': [{k: v for k, v in r.items() if k in ('links', 'reject_reason')}
                                 for r in rejected[:50]],
            'guard': guard,
        }
        print(f"{cfg['name']}: pairs={merged_pairs} wrong={wrong} unlabelled={unlabelled} "
              f"largest={largest} max_outlet={max_out} guard={guard['verdict']} "
              f"links={len(accepted)} rejected={len(rejected)}", flush=True)
        return res

    attempts_cfg = [
        {'name': 'A2 corpus rarity <=20 + strict person/company categories + work-title/headline/shared-subject exclusions, chaining allowed',
         'rare_max_articles': 20, 'max_tie_records': None, 'no_chain': False},
        {'name': 'A3 add fan-out cap <=2 records, chaining allowed',
         'rare_max_articles': 20, 'max_tie_records': 2, 'no_chain': False},
        {'name': 'A4 add one-link no-chaining, max tie component 2 records',
         'rare_max_articles': 20, 'max_tie_records': 2, 'no_chain': True,
         'max_component_records': 2},
    ]
    a1 = {
        'attempt': 'A1 old rule (previous report: truth-row wrong metric)',
        'merged_pairs': 28960, 'frozen_wrong': 6, 'unlabelled': 27800,
        'largest_component': 218, 'max_outlet': 108, 'guard_verdict': 'FAIL',
        'guard_reasons': ['wrong_pairs=6>4', 'largest_component=218>40',
                          'max_outlet_in_component=108>8'],
        'candidate_pairs': 2847, 'accepted_links': 333, 'rejected_links': 0,
    }
    rows = [a1]
    for cfg in attempts_cfg:
        rows.append(run_attempt(cfg))
    out = {
        'probe': 'review25 tightened evidence-tie attempts',
        'corpus_articles': len(articles),
        'attempts': rows,
    }
    (ROOT / 'docs' / 'review25-tie-attempts.json').write_text(
        json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    final = rows[-1]
    (ROOT / 'docs' / 'review25-tie-guard.json').write_text(
        json.dumps({'probe': 'review25 tightened evidence-tie final guard',
                    'corpus_articles': len(articles),
                    'final_attempt': final,
                    'attempts': [{k: r[k] for k in ('attempt', 'merged_pairs', 'frozen_wrong',
                                                    'unlabelled', 'largest_component', 'max_outlet',
                                                    'guard_verdict', 'guard_reasons',
                                                    'candidate_pairs', 'accepted_links',
                                                    'rejected_links')}
                                 for r in rows]},
                   indent=1, ensure_ascii=False) + '\n')
    return 0 if final['guard_verdict'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
