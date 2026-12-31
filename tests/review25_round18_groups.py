#!/usr/bin/env python3
"""Round 18 tests: group-level component formation and coherence."""
from __future__ import annotations

import copy
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import review25_gate_pairwise as G16  # noqa: E402
import review25_group18 as G18  # noqa: E402
import review25_recall17 as R17  # noqa: E402


def _rec(link, title, outlet='smh', action='death', subject=None,
         place=None, published='2026-12-29T00:00:00Z', groupable=True,
         piece='straight_news', summary=''):
    return {
        'articleLink': link, 'outlet': outlet, 'ownerGroup': 'unknown',
        'published': published, 'title': title, 'summary': summary,
        'action': action, 'subject': subject, 'pieceType': piece,
        'groupable': groupable, 'reasonCode': None, 'place': place,
        'day': None, 'number': None, 'proof': None, 'fullText': {},
        'objects': [], 'object': None, 'objectStates': [], 'outcomes': [],
        'venues': [], 'victimAges': [], 'textHours': [],
        'publishedHour': '', 'documentTypes': [], 'competingOrg': [],
    }


def _typed(link, title, outlet='smh', action='death', key='alice_jones',
           place=None, published='2026-12-29T00:00:00Z'):
    return _rec(link, title, outlet=outlet, action=action,
                subject={'type': 'person', 'key': key, 'surface': key.replace('_', ' ').title()},
                place=place, published=published)


def _with_envs(envs):
    keys = [G18.GROUP_ENV, G16.FLAG_ENV, R17.RECALL_ENV]
    old = {k: os.environ.get(k) for k in keys}
    for k in keys:
        os.environ.pop(k, None)
    for k, v in envs.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    return old


def _restore(old):
    for k, v in old.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


def test_group_never_keeps_one_outlet():
    old = _with_envs({G18.GROUP_ENV: 'on'})
    try:
        a = _typed('a1', 'Alice Jones dies in Sydney', outlet='smh')
        b = _typed('b1', 'Alice Jones dies after Sydney accident', outlet='smh',
                   published='2026-12-29T01:00:00Z')
        groups = E.group_records([a, b], include_all=True, anchor=True)
        links = [sorted(r['articleLink'] for r in g['records']) for g in groups]
        assert links == [['a1'], ['b1']], links
        assert G18.LAST_STATS.get('reject_one_outlet', 0) >= 1, G18.LAST_STATS
    finally:
        _restore(old)


def test_place_contradiction_splits_a_group():
    old = _with_envs({G18.GROUP_ENV: 'on'})
    try:
        a = _typed('a1', 'Alice Jones dies in Sydney', outlet='smh',
                   place={'key': 'sydney', 'text': 'Sydney'})
        b = _typed('b1', 'Alice Jones dies in Perth', outlet='the-age',
                   place={'key': 'perth', 'text': 'Perth'})
        assert E.places_conflict('sydney', 'perth')
        groups = E.group_records([a, b], include_all=True, anchor=True)
        links = [sorted(r['articleLink'] for r in g['records']) for g in groups]
        assert links == [['a1'], ['b1']], links
        assert G18.LAST_STATS.get('reject_place_contradiction', 0) >= 1, G18.LAST_STATS
    finally:
        _restore(old)


def test_clique_split_still_runs_inside_group_mode():
    old = _with_envs({G18.GROUP_ENV: 'on'})
    old_direct = G16._direct_pair
    calls = []
    try:
        # Component forms from a shared headline entity, passes the set-level
        # checks, then the internal clique split rejects the direct pair.
        def direct(a, b, articles=None, records=None, mode=None):
            calls.append((a.get('articleLink'), b.get('articleLink'), mode))
            return False
        G16._direct_pair = direct
        a = _typed('a1', 'Alice Jones dies in Sydney', outlet='smh',
                   key='alice_jones')
        b = _typed('b1', 'Alice Jones remembered in Sydney', outlet='the-age',
                   key='bob_brown', published='2026-12-29T01:00:00Z')
        assert G16.get_mode() == 'off'
        groups = E.group_records([a, b], include_all=True, anchor=True)
        links = [sorted(r['articleLink'] for r in g['records']) for g in groups]
        assert links == [['a1'], ['b1']], links
        assert calls and calls[0][2] == 'clique', calls
        assert G18.LAST_STATS.get('splitComponents', 0) >= 1, G18.LAST_STATS
    finally:
        G16._direct_pair = old_direct
        _restore(old)


def test_group_mode_off_equals_today_output_on_fixture():
    fixture = [
        _typed('a1', 'Alice Jones dies in Sydney', outlet='smh'),
        _typed('b1', 'Alice Jones dies in Sydney', outlet='the-age',
               published='2026-12-29T01:00:00Z'),
        _rec('u1', 'Unrelated weather report', outlet='herald-sun',
             action=None, subject=None, groupable=False),
    ]
    old = _with_envs({})
    try:
        base = E.group_records(copy.deepcopy(fixture), include_all=True,
                               anchor=True)
        os.environ[G18.GROUP_ENV] = 'off'
        off = E.group_records(copy.deepcopy(fixture), include_all=True,
                              anchor=True)
        def shape(gs):
            return sorted([sorted(r['articleLink'] for r in g['records'])
                           for g in gs])
        assert shape(base) == shape(off) == [['a1', 'b1'], ['u1']], (
            shape(base), shape(off))
        assert base == off
    finally:
        _restore(old)


def main():
    test_group_never_keeps_one_outlet()
    test_place_contradiction_splits_a_group()
    test_clique_split_still_runs_inside_group_mode()
    test_group_mode_off_equals_today_output_on_fixture()
    print('REVIEW25_ROUND18_GROUPS_PASS 4 cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
