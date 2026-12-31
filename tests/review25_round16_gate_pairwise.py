#!/usr/bin/env python3
"""Round 16 tests: real gate pairwise splitter, flag, truth and card gate."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import review25_anchor_merge as AM  # noqa: E402
import review25_gate_pairwise as G  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

TRUTH = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.json'
TRUTH_CSV = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.csv'
TRUTH_SHA = 'a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b'
REPORT = ROOT / 'docs' / 'review25-evidence-round16.json'


def _report():
    return json.loads(REPORT.read_text(encoding='utf-8'))


def test_flag_off_reproduces_today_real_gate_numbers_exactly():
    rep = _report()
    off = rep['runs']['off']['realGate']
    assert off['recall']['value'] == 0.3333, off
    assert off['recall']['recalled'] == 28 and off['recall']['groups'] == 84
    assert off['pairPrecision']['value'] == 0.9304, off
    assert off['pairPrecision']['true'] == 815
    assert off['pairPrecision']['total'] == 876
    assert off['wrongPairs'] == 61
    assert off['linkCoverage']['value'] == 0.2994, off
    assert off['linkCoverage']['links'] == 203
    assert off['linkCoverage']['expected'] == 678
    assert off['gatePassed'] is False
    # Also prove flag off returns the exact same cards on a fixture subset.
    _idx, _stories, articles = load_fixture()
    subset = articles[:120]
    old = os.environ.get(G.FLAG_ENV)
    try:
        os.environ[G.FLAG_ENV] = 'off'
        r0, c0 = E.build_cards(subset)
        os.environ.pop(G.FLAG_ENV, None)
        r1, c1 = E.build_cards(subset)
    finally:
        if old is None:
            os.environ.pop(G.FLAG_ENV, None)
        else:
            os.environ[G.FLAG_ENV] = old
    assert r0 == r1 and c0 == c1


def test_splitter_cannot_join_two_base_cards_through_middle_article():
    def rec(link, outlet):
        return {'articleLink': link, 'outlet': outlet,
                'published': '2026-12-29T00:00:00Z', 'groupable': True,
                'subject': {'key': 'x', 'type': 'organisation'},
                'action': 'business', 'title': link, 'summary': link}
    a, b, c = rec('a', 'smh'), rec('b', 'theage'), rec('c', 'herald')
    # A and C are not compatible directly, B is compatible with both.
    def fake_direct(x, y, articles=None, records=None, mode='clique'):
        pair = {x['articleLink'], y['articleLink']}
        return pair != {'a', 'c'}
    old_direct, old_clean, old_make = G._direct_pair, G._gate_clean, G._make_card
    old_cache = G._CACHE
    try:
        G._direct_pair = fake_direct
        G._gate_clean = lambda recs: True
        G._make_card = lambda recs, template, name: {
            'id': 'new_' + '_'.join(r['articleLink'] for r in recs),
            'records': list(recs), 'articleCount': len(recs)}
        G._CACHE = {'direct': {}, 'bodySplit': {}}
        card = {'id': 'card1', 'records': [a, b, c]}
        out, stats = G.split_cards([card], mode='clique')
        assert stats['cardsSplit'] == 1 and stats['membersSplit'] == 1
        link_sets = [{r['articleLink'] for r in x['records']} for x in out]
        assert not any({'a', 'c'} <= s for s in link_sets), link_sets
        # Separate base cards are never joined; middle b cannot join a and c.
        base = [{'id': 'ba', 'records': [a]}, {'id': 'bb', 'records': [b]},
                {'id': 'bc', 'records': [c]}]
        out2, stats2 = G.split_cards(base, mode='clique')
        assert stats2['cardsSplit'] == 0
        assert [{r['articleLink'] for r in x['records']} for x in out2] == \
            [{'a'}, {'b'}, {'c'}]
    finally:
        G._direct_pair, G._gate_clean, G._make_card = old_direct, old_clean, old_make
        G._CACHE = old_cache


def test_frozen_truth_file_unchanged_by_all_three_runs():
    assert hashlib.sha256(TRUTH_CSV.read_bytes()).hexdigest() == TRUTH_SHA
    raw = TRUTH.read_bytes()
    truth = json.loads(raw)
    pairs = truth.get('pairs') or truth.get('rows') or []
    counts = {}
    for p in pairs:
        key = p.get('verdict') or p.get('label')
        counts[key] = counts.get(key, 0) + 1
    assert counts.get('same_event') == 119, counts
    assert counts.get('wrong') == 30, counts
    assert counts.get('unclear') == 14, counts
    rep = _report()
    assert rep['truth']['sha256'] == TRUTH_SHA
    for tag in ('off', 'clique', 'clique_body_split'):
        run = rep['runs'][tag]
        assert run['frozenTruthSha256'] == TRUTH_SHA
        assert run['frozenTruthUnchanged'] is True


def test_flag_on_writes_same_card_fields_and_passes_card_gate():
    _idx, _stories, articles = load_fixture()
    subset = articles[:180]
    old = os.environ.get(G.FLAG_ENV)
    try:
        os.environ[G.FLAG_ENV] = 'off'
        _r0, base_cards = E.build_cards(subset)
        base_keys = set(base_cards[0].keys())
        for mode in ('clique', 'clique_body_split'):
            os.environ[G.FLAG_ENV] = mode
            _r1, cards = E.build_cards(subset)
            assert cards, mode
            for card in cards:
                assert set(card.keys()) == base_keys, (mode, card.keys())
            assert AM._card_gate_bad(cards) == 0, mode
            assert sorted(r['articleLink'] for c in cards
                          for r in c['records']) == \
                sorted(r['articleLink'] for c in base_cards
                       for r in c['records'])
    finally:
        if old is None:
            os.environ.pop(G.FLAG_ENV, None)
        else:
            os.environ[G.FLAG_ENV] = old


def main():
    test_flag_off_reproduces_today_real_gate_numbers_exactly()
    test_splitter_cannot_join_two_base_cards_through_middle_article()
    test_frozen_truth_file_unchanged_by_all_three_runs()
    test_flag_on_writes_same_card_fields_and_passes_card_gate()
    print('REVIEW25_ROUND16_GATE_PAIRWISE_PASS 4 cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
