#!/usr/bin/env python3
"""Review 25: pin the action compatibility merge rule with six pairs."""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
import event as E


def rec(action, subject_type, subject_key, objects, place_key, day_iso, title,
        piece_type='straight_news', document_types=None, published=None):
    return {
        'articleLink': 'https://example.test/review25/' + str(abs(hash((action, title)))),
        'outlet': 'example', 'ownerGroup': 'Example', 'published': published or ((day_iso or '2026-12-24') + 'T01:00:00Z'),
        'title': title, 'summary': '', 'action': action, 'patternId': None,
        'subject': {'surface': subject_key.replace('_', ' ').title(), 'type': subject_type, 'key': subject_key},
        'number': None,
        'place': {'text': place_key.replace('_', ' ').title(), 'key': place_key, 'type': 'place'} if place_key else None,
        'day': {'iso': day_iso, 'source': 'published'} if day_iso else None,
        'proof': None, 'groupable': True, 'reasonCode': None, 'pieceType': piece_type,
        'fullText': {}, 'objects': list(objects), 'object': objects[0] if objects else None,
        'objectStates': [], 'outcomes': [], 'venues': [], 'victimAges': [], 'textHours': [],
        'publishedHour': '', 'documentTypes': list(document_types or []), 'competingOrg': [],
    }


def case(name, a, b, must_merge):
    merged = E.compatible(a, b)
    ok = merged == must_merge
    print(f"CASE {name} {'PASS' if ok else 'FAIL'} | action={a['action']}+{b['action']} | "
          f"compatible={merged} expected={must_merge}")
    return ok


def main():
    cases = [
        ('charge joins arrest on same person, object and place',
         rec('charge', 'person', 'john_smith', ['car'], 'logan', '2026-12-27',
             'John Smith charged over car at Logan'),
         rec('arrest', 'person', 'john_smith', ['car'], 'logan', '2026-12-27',
             'John Smith arrested over car at Logan'),
         True),
        ('announcement joins cyber breach on same company, object and day',
         rec('announcement', 'organisation', 'supre', ['data_breach'], None, '2026-12-24',
             'Supre issues apology over data breach'),
         rec('cyber_breach', 'organisation', 'supre', ['data_breach'], None, '2026-12-24',
             'Supre cyber breach exposes data breach'),
         True),
        ('death joins injury on same person, object and place',
         rec('death', 'person', 'jane_doe', ['fire'], 'logan', '2026-12-27',
             'Jane Doe dies after fire at Logan'),
         rec('injury', 'person', 'jane_doe', ['fire'], 'logan', '2026-12-27',
             'Jane Doe injured in fire at Logan'),
         True),
        ('missing person joins death on same person, boat and place',
         rec('missing_person', 'person', 'jarman_impey', ['boat'], 'murray_river', '2026-12-27',
             'Jarman Impey missing after boat accident on Murray River'),
         rec('death', 'person', 'jarman_impey', ['boat'], 'murray_river', '2026-12-27',
             'Jarman Impey dies after boat accident on Murray River'),
         True),
        ('same person dying and charged must not merge',
         rec('death', 'person', 'john_smith', ['car'], 'logan', '2026-12-27',
             'John Smith dies after car crash at Logan'),
         rec('charge', 'person', 'john_smith', ['car'], 'logan', '2026-12-27',
             'John Smith charged over car at Logan'),
         False),
        ('statement or opinion record must not merge through the table',
         rec('announcement', 'organisation', 'supre', ['data_breach'], None, '2026-12-24',
             'Supre issues apology over data breach'),
         rec('cyber_breach', 'organisation', 'supre', ['data_breach'], None, '2026-12-24',
             'Supre cyber breach exposes data breach', document_types=['statement']),
         False),
    ]
    failed = 0
    for name, a, b, must_merge in cases:
        if not case(name, a, b, must_merge):
            failed += 1
    # The table guard must also reject opinion pieces and missing fields on both sides.
    statement_a = rec('announcement', 'organisation', 'supre', ['data_breach'], None, '2026-12-24',
                      'Supre issues apology over data breach', document_types=['statement'])
    cyber_b = cases[1][2]
    opinion_a = rec('announcement', 'organisation', 'supre', ['data_breach'], None, '2026-12-24',
                    'Supre issues apology over data breach', piece_type='opinion')
    no_object_b = rec('cyber_breach', 'organisation', 'supre', [], None, '2026-12-24',
                      'Supre cyber breach exposes data breach')
    no_object_b['_eventFields'] = {**E.event_fields(no_object_b), 'objects': [], 'object': None}
    no_day_b = rec('cyber_breach', 'organisation', 'supre', ['data_breach'], None, None,
                   'Supre cyber breach exposes data breach')
    extra = [
        ('statement guard', E.action_compat_pair(statement_a, cyber_b), False),
        ('opinion guard', E.action_compat_pair(opinion_a, cyber_b), False),
        ('object missing both sides', E.action_compat_pair(cases[1][1], no_object_b), False),
        ('place and day missing', E.action_compat_pair(rec('announcement', 'organisation', 'supre',
                                                              ['data_breach'], None, None, 'Supre issues apology over data breach'), no_day_b), False),
    ]
    for name, got, expected in extra:
        ok = got == expected
        if not ok:
            failed += 1
        print(f"CHECK {name} {'PASS' if ok else 'FAIL'} | got={got} expected={expected}")
    if failed:
        print(f'REVIEW25_ACTION_COMPAT_FAIL {failed}')
        return 1
    print('REVIEW25_ACTION_COMPAT_PASS 6/6')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
