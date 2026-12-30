#!/usr/bin/env python3
"""Review 25 read-only probe: fill empty base fields from stored body text.

Reads docs/review25-target-groups.json and the stored sidecar, extracts typed
fields with collector/bodytext_fields.py, fills only fields empty after
headline extraction, then applies the same bucket-scoped anchor agreement
probe used for docs/review25-asymmetry-probe.md.  No engine merge rule is
changed and no network request is made.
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
from snapshot_fixture import load_fixture  # noqa: E402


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


def agree(fa, fb):
    shared = False
    for k in ('subject', 'place', 'day', 'action', 'victim_count'):
        va, vb = fa[k], fb[k]
        if not filled(va) or not filled(vb):
            continue
        ok = (not H.places_conflict(va, vb)) if k == 'place' else (va == vb)
        if not ok:
            return False
        shared = True
    return shared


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
    truth_doc = json.loads((ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json').read_text())
    truth = {tuple(sorted((p['linkA'], p['linkB']))): p.get('verdict') for p in truth_doc['pairs']}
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
            ff = norm_rec(rec)
            if ex and ex.get('victim_count'):
                ff['victim_count'] = ff['victim_count'] or ex['victim_count']['value']
            final = copy.deepcopy(rec)
            E.apply_empty_field_fallback(final, acts_by, al)
            E.event_fields(final)
            data[link] = {'filled': ff, 'final': final, 'hastext': bool(row)}
        ordered = sorted(links, key=lambda l: (str(data[l]['final'].get('published') or ''), l))
        anchor = ordered[0]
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

        elig = 0
        for b in ordered[1:]:
            fa, fb = data[anchor]['final'], data[b]['final']
            if fa.get('pieceType') != fb.get('pieceType'):
                continue
            if not agree(data[anchor]['filled'], data[b]['filled']):
                continue
            if E.hard_veto(fa, fb):
                continue
            elig += 1
            union(anchor, b)
        newpairs = []
        for a, b in itertools.combinations(links, 2):
            if find(a) != find(b):
                continue
            ra = next(r for r in recs if r['link'] == a)
            rb = next(r for r in recs if r['link'] == b)
            if ra['cardId'] != rb['cardId']:
                newpairs.append((a, b))
        all_connected = len({find(l) for l in links}) == 1
        nonblank = all(any(filled(v) for v in data[l]['filled'].values()) for l in links)
        won = all_connected and nonblank
        wnew = []
        unew = []
        for a, b in newpairs:
            v = verdict(data[a]['final'], data[b]['final'])
            if v == 'wrong':
                wnew.append((a, b, data[a]['final']['title'], data[b]['final']['title']))
            elif v == 'unlabelled':
                unew.append((a, b, data[a]['final']['title'], data[b]['final']['title']))
        tot_new += len(newpairs)
        tot_wrong += len(wnew)
        tot_unlab += len(unew)
        res[gs] = {
            'bucket': bucket[gs], 'won': won, 'all_connected': all_connected,
            'nonblank': nonblank, 'links': len(links),
            'with_text': sum(1 for l in links if data[l]['hastext']),
            'cards_before': len({next(r['cardId'] for r in recs if r['link'] == l) for l in links}),
            'cards_after': len({find(l) for l in links}),
            'eligible_pairs': elig, 'new_pairs': len(newpairs),
            'new_wrong': len(wnew), 'new_unlabelled': len(unew),
            'added_wrong': [{'pairId': str(tuple(sorted((x[0], x[1])))), 'titleA': x[2], 'titleB': x[3]} for x in wnew],
        }
        print(f"G{gs} {bucket[gs]} won={won} text={res[gs]['with_text']}/{len(links)} "
              f"cards {res[gs]['cards_before']}->{res[gs]['cards_after']} "
              f"newpairs={len(newpairs)} newwrong={len(wnew)} newunlab={len(unew)}")
    out = {
        'probe': 'text_fill_anchor (bucket-scoped, read-only)',
        'sidecar': 'docs/data/bodytext/2026-12-29.jsonl.gz',
        'truth': 'docs/event-2b-pair-truth-frozen-2026-12-31.json',
        'groups': res,
        'groups_with_text': sum(1 for r in res.values() if r['with_text']),
        'records_with_text': sum(r['with_text'] for r in res.values()),
        'records_total': sum(r['links'] for r in res.values()),
        'won': [int(g) for g, r in res.items() if r['won']],
        'won_count': sum(1 for r in res.values() if r['won']),
        'new_pairs': tot_new,
        'new_wrong': tot_wrong,
        'new_unlabelled': tot_unlab,
    }
    (ROOT / 'docs' / 'review25-text-fill-probe.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print(f"TOTAL won={out['won_count']}/18 won_groups={out['won']} newpairs={tot_new} newwrong={tot_wrong} newunlab={tot_unlab}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
