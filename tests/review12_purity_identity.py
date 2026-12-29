#!/usr/bin/env python3
"""Review 12 tests: record purity and same-title same-day identity."""
import json, random, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector')); sys.path.insert(0, str(ROOT / 'tools'))
import event as E
from snapshot_fixture import load_fixture

def norm(t): return ' '.join(re.findall(r'[a-z0-9]+', str(t or '').lower()))

def main():
    idx, stories, articles = load_fixture()
    # a. Purity: same article gives same record in a different article order.
    order1 = list(articles)
    order2 = list(reversed(articles)); random.Random(0).shuffle(order2)
    actions = E.load_actions(); aliases = E.load_aliases()
    rec1 = {a['link']: E.extract_record(a, actions, aliases) for a in order1}
    rec2 = {a['link']: E.extract_record(a, actions, aliases) for a in order2}
    bad = []
    def clean(r):
        return {k: v for k, v in r.items() if not str(k).startswith('_')}
    for link in rec1:
        if json.dumps(clean(rec1[link]), sort_keys=True) != json.dumps(clean(rec2[link]), sort_keys=True):
            bad.append(link)
    print(f'purity checked={len(rec1)} changed={len(bad)}')
    if bad:
        print('purity FAIL', bad[:5]); return 1
    # b. Identity on text for same normalised title and same day.
    by_td = {}
    for a in articles:
        day = str(a.get('published') or '')[:10]
        nt = norm(a.get('title'))
        if len(nt) >= 20 and day:
            by_td.setdefault((nt, day), []).append(a)
    pairs = [(k, v) for k, v in by_td.items() if len(v) >= 2]
    mismatch = []
    merged = 0; total_pairs = 0
    _records, cards = E.build_cards(articles)
    card_of = {r['articleLink']: c['id'] for c in cards for r in c['records'] if r.get('articleLink')}
    rec_of = {r['articleLink']: r for c in cards for r in c['records'] if r.get('articleLink')}
    for (nt, day), bucket in pairs:
        for i in range(len(bucket)):
            for j in range(i + 1, len(bucket)):
                total_pairs += 1
                ra, rb = rec_of[bucket[i]['link']], rec_of[bucket[j]['link']]
                if card_of[bucket[i]['link']] == card_of[bucket[j]['link']]: merged += 1
                fields = lambda r: (json.dumps(r.get('subject'), sort_keys=True), r.get('action'), json.dumps(r.get('objects'), sort_keys=True), json.dumps(r.get('place'), sort_keys=True))
                if fields(ra) != fields(rb):
                    mismatch.append((bucket[i]['title'][:60], day))
    print(f'same_title_day_groups={len(pairs)} pairs={total_pairs} merged={merged} field_mismatch={len(mismatch)}')
    if mismatch:
        print('identity FAIL', mismatch[:5]); return 1
    if merged != total_pairs:
        print('merge FAIL'); return 1
    print('REVIEW12_PURITY_IDENTITY_PASS')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
