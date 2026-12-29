#!/usr/bin/env python3
"""Measure the Stage 2B event engine on the frozen 06:04:36Z audit snapshot.

All numbers in the report and gate come from fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz,
offline. The old engine stays active in production; the flag stays legacy.
"""
from __future__ import annotations
import argparse
import collections
import itertools
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E
import event_2b_audit_score as SCORE
from snapshot_fixture import load_fixture

LIVE_URL = 'https://rommel-exe.github.io/breadth/data/'
GENERIC_KEYS = {'none', 'other', 'unknown'}


def load_live(cache_dir=None, fetch=False):
    """Load the frozen fixture by default; a cache directory remains supported for older tools."""
    if not cache_dir:
        return load_fixture()
    cache = Path(cache_dir)
    idx = json.loads((cache / 'index.json').read_text(encoding='utf-8'))
    stories, articles = [], []
    for shard in idx['shards']:
        p = cache / 'shards' / shard['file'].replace('/', '__')
        if not p.exists():
            p = cache / shard['file']
        d = json.loads(p.read_text(encoding='utf-8'))
        stories.extend(d.get('stories') or [])
        articles.extend(d.get('articles') or [])
    return idx, stories, articles


def is_bad_key(rec_or_pair, subject_type=None, key=None):
    if isinstance(rec_or_pair, dict) and 'subject' in rec_or_pair:
        subj = rec_or_pair.get('subject') or {}
        key = subj.get('key') or ''
        subject_type = subj.get('type') or ''
    return (not key or key in GENERIC_KEYS or key in E.GENERIC_SUBJECTS
            or key in E.TEMPORAL_NON_ENTITIES or subject_type not in E.SUBJECT_TYPES)


def legacy_metrics(stories, idx):
    def distinct_outlets(story):
        return {str(o.get('outlet') or o.get('outletName') or '') for o in (story.get('outlets') or []) if isinstance(o, dict)}
    multi = [s for s in stories if len(distinct_outlets(s)) >= 2]
    with_fact = [s for s in stories if len(s.get('agreements') or []) >= 1]
    with_two = [s for s in stories if len(s.get('agreements') or []) >= 2]
    return {
        'cards': len(stories),
        'cardsWithTwoOutlets': len(multi),
        'cardsWithOneAgreedFact': len(with_fact),
        'cardsWithTwoAgreedFacts': len(with_two),
        'articlesOnTwoOutletCards': sum(len(s.get('articleLinks') or []) for s in multi),
    }


def clean_counts(cards):
    multi = [c for c in cards if len(c.get('outlets') or []) >= 2]
    return {
        'cards': len(cards),
        'cardsWithTwoOutlets': len(multi),
        'cardsWithOneAgreedFact': sum(1 for c in cards if c.get('agreedFacts')),
        'cardsWithTwoAgreedFacts': sum(1 for c in cards if len(c.get('agreedFacts') or []) >= 2),
        'articlesOnTwoOutletCards': sum(len(c.get('records') or []) for c in multi),
    }


def legacy_score_cards(stories, articles):
    art_by_link = {a.get('link'): a for a in articles}
    cards = []
    for st in stories:
        recs = []
        for l in st.get('articleLinks') or []:
            a = art_by_link.get(l) or {}
            outlet = a.get('outlet')
            if not outlet:
                for o in st.get('outlets') or []:
                    if any((x.get('link') == l) for x in (o.get('articles') or []) if isinstance(x, dict)):
                        outlet = o.get('outlet'); break
            recs.append({'articleLink': l, 'outlet': outlet, 'title': a.get('title') or '',
                         'pieceType': E.classify_piece_type(a.get('title') or '', a.get('summary') or '')})
        cards.append({'id': st['id'], 'records': recs})
    return cards


def split_cards_table(stories, articles, cards, audit_rows):
    art_by_link = {a.get('link'): a for a in articles}
    link_to_card = {}
    for c in cards:
        for r in c['records']:
            link_to_card[r.get('articleLink')] = c
    audit_by_id = {r['id']: r for r in audit_rows}
    rows = []
    for st in stories:
        outlets = {o.get('outlet') for o in st.get('outlets') or [] if isinstance(o, dict)}
        if len(outlets) < 2:
            continue
        links = [l for l in st.get('articleLinks') or [] if l in link_to_card]
        card_ids = []
        for l in links:
            cid = link_to_card[l]['id']
            if cid not in card_ids:
                card_ids.append(cid)
        if len(card_ids) <= 1:
            continue
        pieces = {link_to_card[l]['records'][0].get('pieceType') if link_to_card[l]['records'] else 'straight_news' for l in links}
        ar = audit_by_id.get(st['id'])
        if ar:
            if ar['same'] == 'no' and ar['wrongOutlets']:
                who = 'event2b right: audit marks legacy outlet row wrong (' + ', '.join(ar['wrongOutlets']) + ')'
            elif ar['same'] == 'yes':
                who = 'legacy right: audit marks legacy card pure; event2b split a true group'
            else:
                who = 'legacy right: audit says every outlet is right; event2b split the card'
        elif len(pieces) > 1 and ('opinion' in pieces or 'analysis' in pieces or 'live_blog' in pieces):
            who = 'event2b right: mixed piece types in legacy card'
        elif st.get('sameOwnerCopy') or st.get('syndicated'):
            who = 'legacy right: same-owner/syndicated copies of one story'
        else:
            toks = [E._piece_tokens(art_by_link.get(l, {}).get('title') or '') for l in links]
            best = 0.0
            for i in range(len(toks)):
                for j in range(i + 1, len(toks)):
                    if toks[i] and toks[j]:
                        best = max(best, len(toks[i] & toks[j]) / max(1, len(toks[i] | toks[j])))
            who = ('legacy right: split headlines share wording (Jaccard %.2f)' % best if best >= 0.25
                   else 'event2b right: split headlines describe different events')
        rows.append({
            'legacyCard': st['id'],
            'headline': st.get('headline') or '',
            'outlets': sorted(outlets),
            'event2bCards': card_ids[:6] + (['+' + str(len(card_ids) - 6) + ' more'] if len(card_ids) > 6 else []),
            'whoIsRight': who,
        })
    rows.sort(key=lambda r: r['legacyCard'])
    rng = random.Random(20261229)
    return rng.sample(rows, min(40, len(rows)))


def pair_set(cards):
    out = set()
    for c in cards:
        links = sorted(r.get('articleLink') for r in c.get('records') or [] if r.get('articleLink'))
        for a, b in itertools.combinations(links, 2):
            out.add((a, b))
    return out



def main():
    from event_2b_review3 import main as _main
    return _main()


if __name__ == '__main__':
    raise SystemExit(main())
