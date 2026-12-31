#!/usr/bin/env python3
"""Regression tests for wrong stored facts from real body/headline fixtures.

Each case is a real article from the review sample.  The test fails when an
action label comes from a stray sentence that does not describe that action,
or when a background date becomes the event day.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))

import bodytext_fields as B  # noqa: E402
import event as E  # noqa: E402
import review25_facts as RF  # noqa: E402


def check_handcheck_sample(acts, al):
    """Small hand-checked sample: no invented or wrong-typed fact.

    A stated field may be left blank (when unsure, leave it out), but a
    stored value must equal the hand-read truth.  The records cover a fixed
    market action, a true announcement control, a false match_result removed
    from quiz/recipe items, a false court_ruling removed from an advice column,
    a false match_result on a tribute item, a true appointment, and a true
    military strike control.
    """
    path = ROOT / 'tests' / 'fixtures' / 'review25_fact_handcheck.json'
    doc = json.loads(path.read_text())
    got = {}
    for rec in doc['records']:
        row = {
            'link': rec['link'], 'title': rec['title'], 'text': rec['text'],
            'textKind': rec.get('textKind'), 'status': rec.get('status'),
            'outlet': rec.get('outlet'),
        }
        art = {
            'link': rec['link'], 'title': rec['title'], 'summary': rec.get('summary') or '',
            'published': rec['published'], 'outlet': rec.get('outlet'),
        }
        fields = RF.record_fields(art, row, acts, al)
        got[rec['record_id']] = fields
        for field in RF.FIELDS:
            stored = RF.norm_value(field, fields.get(field))
            truth = RF.norm_value(field, rec['truth'].get(field))
            assert stored in (None, truth), (rec['record_id'], field, stored, truth)
    # Concrete before/after checks from the hand-checked sample.
    assert got[2]['action'] == 'business_result', got[2]['action']
    assert got[6]['action'] == 'announcement', got[6]['action']
    assert got[54]['action'] in (None, 'none'), got[54]['action']
    assert got[89]['action'] in (None, 'none'), got[89]['action']
    assert got[96]['action'] in (None, 'none'), got[96]['action']
    assert got[86]['day'] in (None, 'none'), got[86]['day']
    assert got[86]['action'] == 'death', got[86]['action']
    assert got[91]['action'] == 'resignation_appointment', got[91]['action']
    assert got[60]['action'] == 'military_strike', got[60]['action']
    return len(got)


def row_by_link(fragment):
    rows = B.load_sidecar()
    found = [(link, row) for link, row in rows.items() if fragment in link]
    assert found, fragment
    return found[0][1]


def main():
    al = E.load_aliases()
    acts = E.load_actions()

    # 1. Real cricket headline: "batting collapse" is not a business closure.
    cricket = {
        'link': 'https://www.theaustralian.com.au/sport/cricket/australia-faces-spin-crisis-ahead-of-india-tour-after-another-batting-collapse/news-story/e404613f82b05162e059baf303e5d9c8',
        'title': 'Australia faces spin crisis ahead of India tour after another batting collapse',
        'summary': 'The Aussies are in need of a spin doctor.',
        'published': '2026-12-27T00:00:00Z',
        'outlet': 'the-australian',
    }
    rec = E.extract_record(cricket, acts, al, None)
    assert rec['action'] != 'closure', rec['action']
    body_act = B._extract_action([cricket['title'] + '.', cricket['summary']], acts, False)
    assert body_act is None or body_act['value'] != 'closure', body_act

    # 2. Real Harry Potter TV review: "This is our verdict" is not a court ruling.
    hp_article = {
        'link': 'https://thewest.com.au/entertainment/tv/harry-potter-and-the-philosophers-stone-hbo-tv-series-remake-captures-the-magic-of-wizarding-world-c-23338292',
        'title': 'Does the new Harry Potter TV remake justify its existence?',
        'summary': 'Millions and millions have been spent, the excitement has been building, as has the controversy. Finally, the new Harry Potter series is here. This is our verdict.',
        'published': '2026-12-25T08:01:00Z',
        'outlet': 'the-west-australian',
    }
    rec = E.extract_record(hp_article, acts, al, None)
    assert rec['action'] != 'court_ruling', rec['action']
    hp = row_by_link('c-23338292')
    ex = B.extract_fields(hp, al, acts)
    # The body sentence "confirmed three years ago" is background, not an announcement.
    assert ex['action'] is None, ex['action']
    assert ex['day'] is None, ex['day']

    # 3. Real protest article: 10 December is the government's swearing-in date,
    #    not the protest date (which is Saturday 26 December).
    guardian = row_by_link('protest-eisenkot-government-israel-violent')
    ex = B.extract_fields(guardian, al, acts)
    assert ex['day'] is None or ex['day']['value'] != '2026-12-10', ex['day']
    assert ex['day'] is None or ex['day']['value'] == '2026-12-26', ex['day']
    assert ex['action'] and ex['action']['value'] == 'protest', ex['action']

    west = row_by_link('pro-netanyahu-protesters-in-clashes-with-israeli-police-c-23343473')
    ex = B.extract_fields(west, al, acts)
    assert ex['day'] is None or ex['day']['value'] != '2026-12-10', ex['day']
    assert ex['action'] and ex['action']['value'] == 'protest', ex['action']

    # 4. Guard directly rejects a stray action cue in a body-like sentence.
    m = E.re.search('collapse', 'Another batting collapse left Australia in trouble.', E.re.I)
    assert m and not E.action_cue_valid('closure', m.string, m)
    m = E.re.search('verdict', 'This is our verdict.', E.re.I)
    assert m and not E.action_cue_valid('court_ruling', m.string, m)
    m = E.re.search('confirmed', 'The adaptation was confirmed three years ago.', E.re.I)
    assert m and not E.action_cue_valid('announcement', m.string, m)

    # 5. Small hand-checked sample: stored facts never invent or change a type.
    handcheck_n = check_handcheck_sample(acts, al)

    print(f'REVIEW25_FACT_HANDCHECK_PASS {handcheck_n}/10')
    print('REVIEW25_FACT_TRUTH_TEST_PASS')


if __name__ == '__main__':
    main()
