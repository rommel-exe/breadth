#!/usr/bin/env python3
"""Review 25: explicit two-way stage-aftermath action pairs and strict guards."""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
import event as E


def rec(action, subject_key, place_key, day_iso, title, *, subject_type='person',
        victim_count=None, piece_type='straight_news', document_types=None, published=None,
        object_key='boat'):
    return {
        'articleLink': 'https://example.test/stage/' + str(abs(hash((action, title, place_key, day_iso)))),
        'outlet': 'example', 'ownerGroup': 'Example',
        'published': published or ((day_iso or '2026-12-24') + 'T01:00:00Z'),
        'title': title, 'summary': '', 'action': action, 'patternId': None,
        'subject': {'surface': subject_key.replace('_', ' ').title(), 'type': subject_type, 'key': subject_key},
        'number': None,
        'place': {'text': place_key.replace('_', ' ').title(), 'key': place_key, 'type': 'place'} if place_key else None,
        'day': {'iso': day_iso, 'source': 'published'} if day_iso else None,
        'proof': None, 'groupable': True, 'reasonCode': None, 'pieceType': piece_type,
        'fullText': {}, 'objects': [object_key], 'object': object_key,
        'objectStates': [], 'outcomes': [], 'venues': [], 'victimAges': [], 'textHours': [],
        'publishedHour': '', 'documentTypes': list(document_types or []), 'competingOrg': [],
        '_victimProfile': {'types': [], 'count': victim_count},
    }


def check(name, a, b, expected):
    got = E.stage_aftermath_pair(a, b)
    proof = E.pair_identity_proof(a, b)
    ok = got == expected
    if expected:
        ok = ok and proof.get('ok') is True and proof.get('route') == 'action_stage_aftermath'
    else:
        ok = ok and proof.get('route') != 'action_stage_aftermath'
    print(f"CASE {name} {'PASS' if ok else 'FAIL'} | stage={got} expected={expected} | route={proof.get('route') or proof.get('reason')}")
    return ok


def main():
    base_day = '2026-12-28'
    cases = [
        ('assault_attack -> arrest',
         rec('assault_attack', 'john_smith', 'logan', base_day, 'John Smith stabbed at Logan'),
         rec('arrest', 'john_smith', 'logan', base_day, 'John Smith arrested over Logan stabbing'),
         True),
        ('arrest -> assault_attack same pair two-way',
         rec('arrest', 'john_smith', 'logan', base_day, 'John Smith arrested over Logan stabbing'),
         rec('assault_attack', 'john_smith', 'logan', base_day, 'John Smith stabbed at Logan'),
         True),
        ('fire -> rescue',
         rec('fire', 'jane_doe', 'logan', base_day, 'Jane Doe in house fire at Logan'),
         rec('rescue', 'jane_doe', 'logan', base_day, 'Jane Doe rescued from Logan house fire'),
         True),
        ('injury -> death',
         rec('injury', 'jane_doe', 'logan', base_day, 'Jane Doe injured in Logan fire'),
         rec('death', 'jane_doe', 'logan', base_day, 'Jane Doe dies after Logan fire'),
         True),
        ('charge -> court_ruling',
         rec('charge', 'john_smith', 'logan', base_day, 'John Smith charged over Logan stabbing'),
         rec('court_ruling', 'john_smith', 'logan', base_day, 'John Smith sentenced over Logan stabbing'),
         True),
        ('cyber_breach -> announcement both no place',
         rec('cyber_breach', 'supre', None, base_day, 'Supre cyber breach exposed data', subject_type='organisation'),
         rec('announcement', 'supre', None, base_day, 'Supre issues apology over data breach', subject_type='organisation'),
         True),
        ('missing_person -> announcement',
         rec('missing_person', 'jarman_impey', 'murray_river', base_day, 'Jarman Impey missing after boat accident'),
         rec('announcement', 'jarman_impey', 'murray_river', base_day, 'Tributes flow for Jarman Impey after boat accident'),
         True),
        ('unlisted pair death -> transfer refused',
         rec('death', 'john_smith', 'logan', base_day, 'John Smith dies at Logan'),
         rec('transfer', 'john_smith', 'logan', base_day, 'John Smith joins new club at Logan'),
         False),
        ('different subject refused',
         rec('assault_attack', 'john_smith', 'logan', base_day, 'John Smith stabbed at Logan'),
         rec('arrest', 'jane_doe', 'logan', base_day, 'Jane Doe arrested over Logan stabbing'),
         False),
        ('different place refused',
         rec('fire', 'jane_doe', 'logan', base_day, 'Jane Doe in house fire at Logan'),
         rec('rescue', 'jane_doe', 'brisbane', base_day, 'Jane Doe rescued from house fire'),
         False),
        ('adjacent day accepted for stage pair',
         rec('injury', 'jane_doe', 'logan', base_day, 'Jane Doe injured in house fire'),
         rec('death', 'jane_doe', 'logan', '2026-12-30', 'Jane Doe dies after house fire'),
         True),
        ('day gap over two days refused',
         rec('injury', 'jane_doe', 'logan', base_day, 'Jane Doe injured in house fire'),
         rec('death', 'jane_doe', 'logan', '2026-12-31', 'Jane Doe dies after house fire'),
         False),
        ('different victim count refused',
         rec('fire', 'jane_doe', 'logan', base_day, 'Jane Doe in house fire at Logan'),
         rec('rescue', 'jane_doe', 'logan', base_day, 'Jane Doe rescued from house fire', victim_count=1),
         False),
        ('both no place different victim count refused',
         rec('cyber_breach', 'supre', None, base_day, 'Supre cyber breach exposed data', subject_type='organisation'),
         rec('announcement', 'supre', None, base_day, 'Supre issues apology over data breach', subject_type='organisation', victim_count=1),
         False),
        ('both no place different subject refused',
         rec('cyber_breach', 'supre', None, base_day, 'Supre cyber breach exposed data', subject_type='organisation'),
         rec('announcement', 'other_co', None, base_day, 'Other Co issues apology over data breach', subject_type='organisation'),
         False),
        ('statement or opinion record refused',
         rec('missing_person', 'jarman_impey', 'murray_river', base_day, 'Jarman Impey missing after boat accident'),
         rec('announcement', 'jarman_impey', 'murray_river', base_day, 'Tributes flow for Jarman Impey after boat accident',
             piece_type='opinion'),
         False),
    ]
    # Set matching victim counts on the fire/rescue base pair used by mismatch test.
    cases[11][1]['_victimProfile'] = {'types': [], 'count': 2}
    failed = 0
    for name, a, b, expected in cases:
        if not check(name, a, b, expected):
            failed += 1
    if failed:
        print(f'REVIEW25_CONFLICT_STAGES_FAIL {failed}/{len(cases)}')
        return 1
    print(f'REVIEW25_CONFLICT_STAGES_PASS {len(cases)}/{len(cases)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
