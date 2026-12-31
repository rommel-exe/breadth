#!/usr/bin/env python3
"""Round 17 tests: any-member proof, headline fallback, body optional, off gate."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import review25_gate_pairwise as G16  # noqa: E402
import review25_recall17 as R  # noqa: E402

REPORT = ROOT / 'docs' / 'review25-evidence-round17.json'


def _base_rec(link, title, *, action=None, subject=None, groupable=True,
              published='2026-12-29T00:00:00Z', summary=''):
    return {
        'articleLink': link, 'outlet': 'smh', 'ownerGroup': 'unknown',
        'published': published, 'title': title, 'summary': summary,
        'action': action, 'subject': subject, 'pieceType': 'straight_news',
        'groupable': groupable, 'reasonCode': None,
        'place': None, 'day': None, 'number': None, 'proof': None,
        'fullText': {}, 'objects': [], 'object': None, 'objectStates': [],
        'outcomes': [], 'venues': [], 'victimAges': [], 'textHours': [],
        'publishedHour': '', 'documentTypes': [], 'competingOrg': [],
    }


def _typed(link, title, summary=''):
    return _base_rec(link, title, action='death',
                     subject={'type': 'person', 'key': 'alice_jones',
                              'surface': 'Alice Jones'},
                     groupable=True, summary=summary)


def test_proof_to_non_earliest_member_keeps_same_group_when_only_proof():
    old_w = E.widened_compatible
    old_env = os.environ.get(R.RECALL_ENV)
    try:
        E.widened_compatible = (
            lambda a, b, enforce_piece_type=True:
            {a.get('articleLink'), b.get('articleLink')}
            in ({'a1', 'b2'}, {'b2', 'c3'}))
        def build(mode):
            recs = [_typed('a1', 'Alice Jones speaks after inquiry'),
                    _typed('b2', 'Alice Jones and Bob Brown respond'),
                    _typed('c3', 'Bob Brown leaves hearing')]
            os.environ[R.RECALL_ENV] = mode
            groups = E.group_records(recs, include_all=True, anchor=True)
            return [[r['articleLink'] for r in g['records']] for g in groups]
        off = build('off')
        any_m = build('any_member')
        assert ['a1', 'b2'] in off and ['c3'] in off, off
        assert len(any_m) == 1 and any_m[0] == ['a1', 'b2', 'c3'], any_m
    finally:
        E.widened_compatible = old_w
        if old_env is None:
            os.environ.pop(R.RECALL_ENV, None)
        else:
            os.environ[R.RECALL_ENV] = old_env


def test_contradictory_place_or_person_still_blocks_headline_fallback():
    aliases = E.load_aliases()
    a = _base_rec('ha', 'Qantas closes stores',
                  summary='Qantas closes stores today.', groupable=False,
                  action=None, subject=None)
    b = _base_rec('hb', 'Qantas closes stores',
                  summary='Qantas closes stores today.', groupable=False,
                  action=None, subject=None)
    assert R.headline_match(a, b, aliases, body_mode=False) is True
    # Contradictory places block.
    a2 = dict(a); b2 = dict(b)
    a2['place'] = {'key': 'sydney'}
    b2['place'] = {'key': 'perth'}
    assert E.places_conflict('sydney', 'perth')
    assert R.headline_match(a2, b2, aliases, body_mode=False) is False
    # Contradictory named persons block.
    a3 = dict(a); b3 = dict(b)
    a3['summary'] = 'Alice Jones said the stores will close.'
    b3['summary'] = 'Bob Brown said the stores will close.'
    assert R.headline_match(a3, b3, aliases, body_mode=False) is False


def test_body_text_is_never_needed_to_reach_a_group():
    aliases = E.load_aliases()
    old_env = os.environ.get(R.RECALL_ENV)
    old_rows, old_props = R._BODY_ROW_CACHE, R._BODY_PROPER
    try:
        R._BODY_ROW_CACHE = {}
        R._BODY_PROPER = {}
        def build(mode):
            t = _base_rec('t1', 'Qantas closes stores in Sydney',
                          summary='Qantas closes stores in Sydney today.',
                          action='closure',
                          subject={'type': 'organisation', 'key': 'qantas',
                                   'surface': 'Qantas'}, groupable=True)
            u = _base_rec('u1', 'Qantas closes more stores in Sydney',
                          summary='Qantas closes more stores in Sydney today.',
                          action=None, subject=None, groupable=False)
            os.environ[R.RECALL_ENV] = mode
            groups = E.group_records([t, u], include_all=True, anchor=True)
            return [sorted(r['articleLink'] for r in g['records'])
                    for g in groups]
        g_head = build('any_headline')
        g_body = build('any_headline_body')
        assert ['t1', 'u1'] in g_head, g_head
        assert ['t1', 'u1'] in g_body, g_body
        assert g_head == g_body, (g_head, g_body)
    finally:
        R._BODY_ROW_CACHE, R._BODY_PROPER = old_rows, old_props
        if old_env is None:
            os.environ.pop(R.RECALL_ENV, None)
        else:
            os.environ[R.RECALL_ENV] = old_env


def test_splitter_default_stays_off_and_gate_numbers_with_it_off_are_unchanged():
    old_split = os.environ.get(G16.FLAG_ENV)
    old_recall = os.environ.get(R.RECALL_ENV)
    try:
        os.environ.pop(G16.FLAG_ENV, None)
        os.environ.pop(R.RECALL_ENV, None)
        assert G16.get_mode() == 'off'
        rep = json.loads(REPORT.read_text(encoding='utf-8'))
        off = rep['runs']['off']['realGate']
        assert off['recall']['recalled'] == 28 and off['recall']['groups'] == 84
        assert off['recall']['value'] == 0.3333
        assert off['pairPrecision']['true'] == 815
        assert off['pairPrecision']['total'] == 876
        assert off['pairPrecision']['value'] == 0.9304
        assert off['wrongPairs'] == 61
        assert off['linkCoverage']['links'] == 203
        assert off['linkCoverage']['expected'] == 678
        assert off['linkCoverage']['value'] == 0.2994
        assert off['gatePassed'] is False
    finally:
        if old_split is None:
            os.environ.pop(G16.FLAG_ENV, None)
        else:
            os.environ[G16.FLAG_ENV] = old_split
        if old_recall is None:
            os.environ.pop(R.RECALL_ENV, None)
        else:
            os.environ[R.RECALL_ENV] = old_recall


def main():
    test_proof_to_non_earliest_member_keeps_same_group_when_only_proof()
    test_contradictory_place_or_person_still_blocks_headline_fallback()
    test_body_text_is_never_needed_to_reach_a_group()
    test_splitter_default_stays_off_and_gate_numbers_with_it_off_are_unchanged()
    print('REVIEW25_ROUND17_RECALL_PASS 4 cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
