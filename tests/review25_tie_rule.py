#!/usr/bin/env python3
"""Review 25: pin the named evidence-tie rule and hard blast-radius guard."""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
import event as E
import review25_tie as T


def rec(action, subject_type, subject_key, title, day_iso, body='', place_key=None,
        piece_type='straight_news', published=None):
    return {
        'articleLink': 'https://example.test/tie/' + str(abs(hash((action, subject_key, title, day_iso)))),
        'outlet': 'example', 'ownerGroup': 'Example',
        'published': published or ((day_iso or '2026-12-24') + 'T01:00:00Z'),
        'title': title, 'summary': '', 'bodyText': body,
        'action': action, 'patternId': None,
        'subject': ({'surface': subject_key.replace('_', ' ').title(), 'type': subject_type,
                     'key': subject_key} if subject_key else None),
        'number': None,
        'place': ({'text': place_key.replace('_', ' ').title(), 'key': place_key,
                   'type': 'place'} if place_key else None),
        'day': ({'iso': day_iso, 'source': 'headline'} if day_iso else None),
        'proof': None, 'groupable': True, 'reasonCode': None, 'pieceType': piece_type,
        'fullText': {}, 'objects': [], 'object': None, 'objectStates': [],
        'outcomes': [], 'venues': [], 'victimAges': [], 'textHours': [],
        'publishedHour': '', 'documentTypes': [], 'competingOrg': [],
    }


def check(name, ok, detail=''):
    print(f"CASE {name} {'PASS' if ok else 'FAIL'} | {detail}")
    return ok


def main():
    failed = 0
    # 1. Shared full person name ties a subject conflict and action-table pair.
    a = rec('announcement', 'person', 'paapa_essiedu',
            'JK Rowling backs Harry Potter show Snape casting', '2026-12-26',
            'JK Rowling said Paapa Essiedu will play Snape.')
    b = rec('approval_licence', 'person', 'jk_rowling',
            'JK Rowling loves the new Harry Potter series', '2026-12-27',
            'JK Rowling approved the new Harry Potter series.')
    d = T.tie_pair_decision(a, b)
    ok = bool(d and any('tie_shared_full_person_name:jk rowling' in c for c in d['conditions'])
              and any('action:tested_table' in c for c in d['conditions']))
    failed += not check('shared full name + action table', ok,
                        str(d['conditions'] if d else None))

    # 2. No tie means no merge, even on the same action-table pair.
    a2 = rec('announcement', 'person', 'alice_smith', 'Casting update for fantasy show', '2026-12-26')
    b2 = rec('approval_licence', 'person', 'bob_jones', 'Series gets approval', '2026-12-27')
    failed += not check('no tie rejects', T.tie_pair_decision(a2, b2) is None, 'expected None')

    # 3. Text alias: one stored sentence names full name and short surname form.
    a3 = rec('match_result', 'person', 'paul', 'Paul suffers another bruising loss', '2026-12-25',
             'YouTuber Jake Paul was knocked out in Dubai.')
    b3 = rec('match_result', 'person', 'jake_paul', 'Jake Paul vows to fight on', '2026-12-24',
             'Jake Paul said he would return.')
    d3 = T.tie_pair_decision(a3, b3)
    ok = bool(d3 and any('tie_text_subject_alias_sentence' in c for c in d3['conditions']))
    failed += not check('text subject alias sentence', ok,
                        str(d3['conditions'] if d3 else None))

    # 4. Day outside the two-day window is still rejected with a tie.
    a4 = rec('announcement', 'person', 'paapa_essiedu',
             'JK Rowling backs Harry Potter show Snape casting', '2026-12-01',
             'JK Rowling backs the casting.')
    b4 = rec('announcement', 'person', 'jk_rowling',
             'JK Rowling loves the new Harry Potter series', '2026-12-05',
             'JK Rowling speaks about Harry Potter.')
    failed += not check('day outside window rejects', T.tie_pair_decision(a4, b4) is None,
                        'expected None')

    # 5. Stage action pair with day difference inside the stage window is named.
    a5 = rec('charge', 'person', 'john_smith', 'John Smith charged, court date set', '2026-12-27')
    b5 = rec('court_ruling', 'person', 'john_smith', 'John Smith faces court ruling', '2026-12-29')
    d5 = T.tie_pair_decision(a5, b5)
    # They agree on subject/action pair is stage table; check the day condition is allowed.
    ok = bool(d5 and any(c.startswith('day:') and ('stage_window' in c or 'same_or_missing' in c)
                         for c in d5['conditions']) and
              any('stop' not in c for c in d5['conditions']))
    failed += not check('stage day window', ok, str(d5['conditions'] if d5 else None))

    # 6. Rarity gate: a string carried by >20 records is not rare.
    counts = {('full_person_name', 'harry potter'): 21}
    a6 = rec('announcement', 'person', 'harry_potter', 'Harry Potter update', '2026-12-24')
    b6 = rec('announcement', 'person', 'harry_potter', 'Harry Potter update two', '2026-12-24')
    failed += not check('rarity gate rejects common string',
                        T.tie_pair_decision(a6, b6, counts) is None, 'expected None')

    # 7. Hard guard thresholds.
    gpass = T.guard_verdict(100, 4, 20, [{'records': 40, 'max_outlet': 8}])
    failed += not check('guard passes at limits', gpass['verdict'] == 'PASS', str(gpass))
    for name, args in [
        ('guard wrong > 4', (100, 5, 20, [{'records': 10, 'max_outlet': 2}])),
        ('guard component > 40', (100, 0, 20, [{'records': 41, 'max_outlet': 2}])),
        ('guard outlet > 8', (100, 0, 20, [{'records': 10, 'max_outlet': 9}])),
    ]:
        g = T.guard_verdict(*args)
        failed += not check(name, g['verdict'] == 'FAIL', str(g['reasons']))

    if failed:
        print(f'REVIEW25_TIE_RULE_FAIL {failed}')
        return 1
    print('REVIEW25_TIE_RULE_PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
