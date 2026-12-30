#!/usr/bin/env python3
"""Offline tests for the stored body-text field extractor.

Uses real sidecar rows from docs/data/bodytext/2026-12-29.jsonl.gz.  The
absence cases are real stored articles where the text genuinely does not
state the field; the extractor must return None.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))

import bodytext_fields as B  # noqa: E402
import event as E  # noqa: E402


def norm(s):
    return ' '.join(str(s or '').split())


def main():
    legacy_path = ROOT / 'docs' / 'data' / 'bodytext' / '2026-12-29.jsonl.gz'
    rows = {k: v for k, v in B.load_sidecar(legacy_path).items() if 'textKind' not in v}
    al = E.load_aliases()
    acts = E.load_actions()
    assert len(rows) == 194, len(rows)
    weak = [r for r in rows.values() if B.is_weak(r)]
    assert len(weak) == 31, len(weak)
    assert all(len(r.get('text') or '') < 250 for r in weak)
    assert all(r.get('status') == 'ok' for r in rows.values())

    def by_title(fragment):
        found = [r for r in rows.values() if fragment.lower() in (r.get('title') or '').lower()]
        assert found, fragment
        return found[0]

    def by_link(fragment):
        found = [r for l, r in rows.items() if fragment.lower() in l.lower()]
        assert found, fragment
        return found[0]

    def by_text(fragment):
        found = [r for r in rows.values() if fragment.lower() in norm(r.get('text')).lower()]
        assert len(found) == 1, (fragment, len(found))
        return found[0]

    def check_quote(row, field):
        val = field['value']
        sentence = field['sentence']
        assert sentence and sentence in norm(row['text']) or sentence.endswith('…'), sentence
        return val

    # 1. Positive extraction with source sentences.
    river = by_text('family-of-three')
    ex = B.extract_fields(river, al, acts)
    assert ex['victim_count']['value'] == 3
    assert 'family-of-three' in ex['victim_count']['sentence']
    assert ex['action']['value'] == 'injury'
    assert ex['place']['value']['key'] == 'riverland'
    assert ex['subject'] is None
    for k, v in ex.items():
        if v:
            check_quote(river, v)

    eve = by_text('Eve Markoski-Wood has broken')
    ex = B.extract_fields(eve, al, acts)
    assert ex['subject']['value']['key'] == 'eve_markoski_wood'
    assert 'Eve Markoski-Wood' in ex['subject']['sentence']
    assert ex['place']['value']['key'] == 'perth'
    assert ex['day']['value'] == '2026-10-03'
    assert 'October 3' in ex['day']['sentence']
    assert ex['action']['value'] == 'sentence'
    assert ex['victim_count'] is None
    assert not B.is_weak(eve)

    paul = by_title('Ex-social media star Paul suffers another brutal defeat')
    ex = B.extract_fields(paul, al, acts)
    assert ex['subject']['value']['key'] == 'jake_paul'
    assert ex['place']['value']['key'] == 'dubai'
    assert 'Dubai' in ex['place']['sentence']
    assert ex['action']['value'] == 'match_result'
    assert ex['victim_count'] is None

    # 2. Standfirst row is weak evidence and still extracts only what it says.
    mother = by_link('mother-killed-as-tree-falls-on-holiday-home-20261228-p61p2n')
    assert B.is_weak(mother)
    ex = B.extract_fields(mother, al, acts)
    assert ex['place']['value']['key'] == 'daylesford'
    assert ex['action']['value'] == 'death'
    assert ex['subject'] is None          # unnamed mother
    assert ex['day'] is None              # no date in the standfirst
    assert ex['victim_count'] is None     # no numeric victim count
    assert not any(w in norm(mother['text']).lower() for w in ('2026', 'one person', 'two people'))

    # textKind=standfirst marks a long row weak; textKind=body overrides short text.
    long_row = dict(river, textKind='standfirst')
    assert B.is_weak(long_row)
    short_body = dict(mother, textKind='body')
    assert not B.is_weak(short_body)

    # 3. Genuine absence cases (at least five fields across real articles).
    # 3a. Review article: no event action, no place, no victim count, no date.
    hbo = by_text('HBO has pulled off')
    ex = B.extract_fields(hbo, al, acts)
    assert ex['action'] is None
    assert ex['place'] is None
    assert ex['victim_count'] is None
    assert ex['day'] is None
    assert ex['subject']['value']['key'] == 'harry_potter'

    # 3b. Accused intruder story: no numeric victim count in the body.
    intruder = by_link('accused-christmas-eve-intruder-rescued-in-diggers-rest')
    ex = B.extract_fields(intruder, al, acts)
    assert ex['victim_count'] is None
    assert ex['action'] is None
    assert ex['subject'] is None

    # 3c. Zelda trailer story: no real-world place stated (only fictional Hyrule).
    neill = by_title("Trailer confirms Sam Neill's posthumous Zelda role")
    ex = B.extract_fields(neill, al, acts)
    assert ex['place'] is None
    assert 'Hyrule' in norm(neill['text'])
    assert ex['victim_count'] is None

    # 3d. Cuba strike story: weekday Monday given, no calendar date; one injured.
    cuba = by_link('us-launches-strikes-on-cuba-in-a-major-escalation')
    ex = B.extract_fields(cuba, al, acts)
    assert ex['day'] is None
    assert ex['victim_count']['value'] == 1
    assert ex['place']['value']['key'] == 'havana'
    assert ex['action']['value'] == 'military_strike'

    # 3e. Jake Paul match report: no victim count in the body.
    ex = B.extract_fields(paul, al, acts)
    assert ex['victim_count'] is None

    # 3f. Rowling casting story: launch day is named as Christmas Day, no ISO date.
    rowling = by_title("JK Rowling backs Harry Potter show's Snape casting")
    ex = B.extract_fields(rowling, al, acts)
    assert ex['day'] is None
    assert ex['victim_count'] is None
    assert 'Christmas Day' in norm(rowling['text'])

    # 4. Place extraction never takes a known team/company/person as place.
    for link, row in rows.items():
        ex = B.extract_fields(row, al, acts)
        if ex['place']:
            key = ex['place']['value']['key']
            assert key not in ('electrolux', 'bunnings', 'socceroos', 'david_jones'), (link, key)

    print('REVIEW25_BODYTEXT_FIELDS_PASS')


if __name__ == '__main__':
    main()
