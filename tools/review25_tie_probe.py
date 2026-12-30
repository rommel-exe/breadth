#!/usr/bin/env python3
"""Review 25 tightened evidence-tie probe over the 18 blocked groups.

Every tie candidate prints its corpus article count (out of 3,115), fan-out
record-pair count, and drop reason.  No-chaining is applied per group: a tie
may join two records only and cannot chain a third record into a component.
Read-only; no engine merge rule is changed.
"""
from __future__ import annotations

import copy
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
import place_hierarchy as H  # noqa: E402
import review25_tie as T  # noqa: E402
from event2b_review10_verify import count_wrong_pairs  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

RARE_MAX_ARTICLES = 20
MAX_TIE_RECORDS = 2


def norm_rec(rec):
    subj = rec.get('subject') or {}
    pl = rec.get('place') or {}
    day = rec.get('day') or {}
    return {
        'subject': (subj.get('type'), subj.get('key')) if subj.get('key') else None,
        'place': H.normalize_place_key(pl.get('key') or pl.get('text')) or None,
        'day': str(day.get('iso') or '')[:10] or None,
        'action': rec.get('action') or None,
        'victim_count': E.victim_profile(rec).get('count'),
    }


def filled(x):
    return x is not None and x != '' and x != 0 and x != ()


def nt(r):
    return ' '.join(re.findall(r'[a-z0-9]+', str(r.get('title') or '').lower()))


def main():
    idx, stories, articles = load_fixture()
    by = {a.get('link'): a for a in articles}
    acts = E.load_actions()
    al = E.load_aliases()
    acts_by = {a['id']: a for a in acts}
    target = json.loads((ROOT / 'docs' / 'review25-target-groups.json').read_text())
    rows_bt = B.load_sidecar()
    corpus = T.CorpusIndex(articles, rows_bt)
    truth_doc = json.loads((ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json').read_text())
    truth = {tuple(sorted((p['linkA'], p['linkB']))): p.get('verdict') for p in truth_doc['pairs']}
    head_audit = json.loads((ROOT / 'docs' / 'event-2b-review10-audit.json').read_text())
    _raw, baseline_wrong = count_wrong_pairs(head_audit.get('pairs') or [], truth)
    gl = json.loads((ROOT / 'docs' / 'event-2b-review10-groups.json').read_text())
    bucket = {str(x['group']): x['diagnosis'] for x in gl['groups']}

    def verdict(a, b):
        k = tuple(sorted((a['articleLink'], b['articleLink'])))
        if k in truth:
            return 'wrong' if truth[k] == 'wrong' else 'correct'
        na, nb = nt(a), nt(b)
        if len(na) >= 20 and na == nb:
            return 'correct'
        return C.pair_verdict(a, b)[0]

    res = {}
    tot_new = tot_wrong = tot_unlab = 0
    max_comp_any = 0
    max_outlet_any = 0
    for gs in sorted(target, key=int):
        recs = target[gs]['records']
        links = [r['link'] for r in recs]
        data = {}
        for link in links:
            rec = E.extract_record(by[link], acts, al, None)
            row = rows_bt.get(link)
            ex = B.extract_fields(row, al, acts) if row else None
            if ex:
                if not rec.get('subject') and ex.get('subject'):
                    v = ex['subject']['value']
                    rec['subject'] = {'type': v['type'], 'key': v['key'], 'surface': v['surface'], 'source': 'bodytext'}
                if not rec.get('place') and ex.get('place'):
                    v = ex['place']['value']
                    rec['place'] = {'text': v['surface'], 'key': v['key'], 'type': v.get('type', 'place'), 'source': 'bodytext'}
                if not rec.get('day') and ex.get('day'):
                    rec['day'] = {'iso': ex['day']['value'], 'source': 'bodytext'}
                if not rec.get('action') and ex.get('action'):
                    rec['action'] = ex['action']['value']
            textfilled = copy.deepcopy(rec)
            if row and row.get('text'):
                textfilled['bodyText'] = row.get('text')
            ff = norm_rec(rec)
            if ex and ex.get('victim_count'):
                ff['victim_count'] = ff['victim_count'] or ex['victim_count']['value']
            final = copy.deepcopy(rec)
            E.apply_empty_field_fallback(final, acts_by, al)
            E.event_fields(final)
            rule_rec = copy.deepcopy(final)
            for k in ('subject', 'place', 'day', 'action'):
                rule_rec[k] = copy.deepcopy(textfilled.get(k))
            rule_rec['bodyText'] = textfilled.get('bodyText')
            rule_rec.pop('_eventFields', None)
            E.event_fields(rule_rec)
            if ex and ex.get('victim_count') and not E.victim_profile(final).get('count'):
                rule_rec['_textVictimCount'] = ex['victim_count']['value']
            data[link] = {'filled': ff, 'final': final, 'rule': rule_rec,
                          'hastext': bool(row), 'weak': bool(row and B.is_weak(row))}
        card_of = {l: next(r['cardId'] for r in recs if r['link'] == l) for l in links}
        card_size = {}
        for l in links:
            card_size[card_of[l]] = card_size.get(card_of[l], 0) + 1
        parent = {l: l for l in links}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        for a, b in itertools.combinations(links, 2):
            if card_of[a] == card_of[b]:
                union(a, b)

        raw_links = []
        dropped_by_key = {}
        fired_by_key = {}
        for a, b in itertools.combinations(links, 2):
            if card_of[a] == card_of[b]:
                continue
            audit = []
            dec = T.tie_pair_decision(
                data[a]['rule'], data[b]['rule'], corpus_index=corpus,
                rare_max_articles=RARE_MAX_ARTICLES, max_tie_records=MAX_TIE_RECORDS,
                exclude_titles=True, exclude_shared_subject=True, tie_audit=audit)
            for row in audit:
                if row.get('dropped_reason'):
                    key = (row.get('condition'), row.get('value'), row.get('dropped_reason'))
                    dropped_by_key.setdefault(key, {
                        'condition': row.get('condition'), 'value': row.get('value'),
                        'corpus_articles': row.get('corpus_articles'),
                        'tie_records': row.get('tie_records'),
                        'fanout_pairs': row.get('fanout_pairs'),
                        'dropped_reason': row.get('dropped_reason'),
                        'source': row.get('source'),
                        'pairs_seen': 0,
                    })
                    dropped_by_key[key]['pairs_seen'] += 1
            if not dec:
                continue
            for tie in dec.get('ties') or []:
                key = (tie.get('condition'), tie.get('value') or tie.get('full'))
                fired_by_key.setdefault(key, {
                    'condition': tie.get('condition'),
                    'value': tie.get('value') or tie.get('full'),
                    'corpus_articles': tie.get('corpus_articles'),
                    'tie_records': tie.get('tie_records'),
                    'fanout_pairs': tie.get('fanout_pairs'),
                    'sentence': tie.get('sentence'),
                })
            raw_links.append({
                'a': card_of[a], 'b': card_of[b],
                'pair': [a, b],
                'titleA': data[a]['final'].get('title'),
                'titleB': data[b]['final'].get('title'),
                'conditions': dec['conditions'],
            })
        accepted, rejected = T.filter_no_chain(
            card_size, raw_links, max_component_records=2, one_tie_per_component=True)
        for link in accepted:
            union(link['pair'][0], link['pair'][1])
        link_conditions = [{
            'pair': link['pair'], 'titleA': link['titleA'], 'titleB': link['titleB'],
            'conditions': link['conditions'], 'result_records': link.get('result_records'),
        } for link in accepted]
        chain_rejected = [{
            'pair': link['pair'], 'titleA': link['titleA'], 'titleB': link['titleB'],
            'conditions': link['conditions'], 'reject_reason': link['reject_reason'],
        } for link in rejected]

        all_connected = len({find(l) for l in links}) == 1
        nonblank = all(any(filled(v) for v in data[l]['filled'].values()) for l in links)
        won = all_connected
        won_with_fields = all_connected and nonblank
        newpairs = []
        for a, b in itertools.combinations(links, 2):
            if find(a) != find(b):
                continue
            if card_of[a] != card_of[b]:
                newpairs.append((a, b))
        wnew, unew = [], []
        for a, b in newpairs:
            v = verdict(data[a]['final'], data[b]['final'])
            if v == 'wrong':
                wnew.append((a, b, data[a]['final']['title'], data[b]['final']['title']))
            elif v == 'unlabelled':
                unew.append((a, b, data[a]['final']['title'], data[b]['final']['title']))
        tot_new += len(newpairs)
        tot_wrong += len(wnew)
        tot_unlab += len(unew)
        comps = {}
        for l in links:
            comps.setdefault(find(l), []).append(l)
        max_outlet = 0
        for members in comps.values():
            outlets = {}
            for l in members:
                out = str(data[l]['final'].get('outlet') or '')
                outlets[out] = outlets.get(out, 0) + 1
            max_outlet = max(max_outlet, max(outlets.values() or [0]))
        comp_sizes = [len(m) for m in comps.values()]
        max_comp_any = max(max_comp_any, max(comp_sizes or [0]))
        max_outlet_any = max(max_outlet_any, max_outlet)
        guard = T.guard_verdict(
            merged_pairs=sum(len(list(itertools.combinations(m, 2))) for m in comps.values()),
            wrong_pairs=baseline_wrong + len(wnew), unlabelled_pairs=len(unew),
            components=[{'records': len(m), 'max_outlet': max_outlet} for m in comps.values()])
        res[gs] = {
            'bucket': bucket[gs], 'won': won, 'won_with_fields': won_with_fields,
            'all_connected': all_connected, 'nonblank': nonblank, 'links': len(links),
            'with_text': sum(1 for l in links if data[l]['hastext']),
            'cards_before': len(set(card_of.values())), 'cards_after': len(comps),
            'new_pairs': len(newpairs), 'new_wrong': len(wnew), 'new_unlabelled': len(unew),
            'max_outlet_in_component': max_outlet,
            'guard': guard,
            'conditions': link_conditions,
            'chain_rejected': chain_rejected,
            'ties_fired': list(fired_by_key.values()),
            'ties_dropped': list(dropped_by_key.values()),
            'added_wrong': [{'pairId': str(tuple(sorted((x[0], x[1])))),
                             'titleA': x[2], 'titleB': x[3]} for x in wnew],
        }
        print(f"G{gs} {bucket[gs]} won={won} text={res[gs]['with_text']}/{len(links)} "
              f"cards {res[gs]['cards_before']}->{res[gs]['cards_after']} "
              f"newpairs={len(newpairs)} newwrong={len(wnew)} newunlab={len(unew)} "
              f"guard={guard['verdict']}")
        for tie in fired_by_key.values():
            print(f"  FIRED {tie['condition']}:{tie['value']} corpus_articles={tie['corpus_articles']} "
                  f"tie_records={tie['tie_records']} fanout_pairs={tie['fanout_pairs']}")
        for tie in dropped_by_key.values():
            print(f"  DROPPED {tie['condition']}:{tie['value']} corpus_articles={tie['corpus_articles']} "
                  f"tie_records={tie['tie_records']} fanout_pairs={tie['fanout_pairs']} "
                  f"reason={tie['dropped_reason']}")
        for c in chain_rejected:
            print(f"  CHAIN_REJECT {c['reject_reason']} | {c['conditions']}")
        for w in res[gs]['added_wrong']:
            print('  WRONG', w['titleA'], '||', w['titleB'])
    run_guard = T.guard_verdict(
        merged_pairs=tot_new,
        wrong_pairs=baseline_wrong + tot_wrong, unlabelled_pairs=tot_unlab,
        components=[{'records': max_comp_any, 'max_outlet': max_outlet_any}])
    out = {
        'probe': 'review25 tightened evidence-tie (bucket-scoped, read-only)',
        'sidecar': 'docs/data/bodytext/2026-12-29.jsonl.gz',
        'truth': 'docs/event-2b-pair-truth-frozen-2026-12-31.json',
        'rule': 'collector/review25_tie.py',
        'corpus_articles': len(articles),
        'baseline_wrong_at_head': baseline_wrong,
        'groups': res,
        'won': [int(g) for g, r in res.items() if r['won']],
        'won_count': sum(1 for r in res.values() if r['won']),
        'new_pairs': tot_new, 'new_wrong': tot_wrong, 'new_unlabelled': tot_unlab,
        'run_guard': run_guard,
    }
    (ROOT / 'docs' / 'review25-tie-probe.json').write_text(
        json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print(f"TOTAL won={out['won_count']}/18 won_groups={out['won']} "
          f"newpairs={tot_new} newwrong={tot_wrong} newunlab={tot_unlab} "
          f"run_guard={run_guard['verdict']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
