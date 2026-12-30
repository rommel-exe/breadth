#!/usr/bin/env python3
"""Review 25: place hierarchy containment and the limited empty-field builder."""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
import event as E
import place_hierarchy as H


def rec(action, subject_key, place_key, day_iso, title, *, subject_type='person', published=None):
    return {
        'articleLink': 'https://example.test/place/' + str(abs(hash((action, title, place_key, day_iso)))),
        'outlet': 'example', 'ownerGroup': 'Example',
        'published': published or ((day_iso or '2026-12-24') + 'T01:00:00Z'),
        'title': title, 'summary': '', 'action': action,
        'subject': {'surface': subject_key.replace('_', ' ').title(), 'type': subject_type, 'key': subject_key},
        'place': {'text': place_key.replace('_', ' ').title(), 'key': place_key, 'type': 'place'} if place_key else None,
        'day': {'iso': day_iso, 'source': 'published'} if day_iso else None,
        'groupable': True, 'reasonCode': None, 'pieceType': 'straight_news',
        'fullText': {}, 'objects': ['strike'], 'object': 'strike',
        'objectStates': [], 'outcomes': [], 'venues': [], 'victimAges': [], 'textHours': [],
        'publishedHour': '', 'documentTypes': [], 'competingOrg': [],
        '_victimProfile': {'types': [], 'count': None},
    }


def check(name, got, expected):
    ok = got == expected
    print(f"CASE {name} {'PASS' if ok else 'FAIL'} | got={got!r} expected={expected!r}")
    return ok


def main():
    ok = True
    # Place hierarchy: nested places do not conflict; genuinely different places do.
    ok &= check('brisbane inside australia', H.places_conflict('brisbane', 'australia'), False)
    ok &= check('scg venue inside sydney', H.places_conflict('scg', 'sydney'), False)
    ok &= check('mcg venue inside australia', H.places_conflict('mcg', 'australia'), False)
    ok &= check('centurion inside south africa', H.places_conflict('centurion', 'south_africa'), False)
    ok &= check('sydney and melbourne conflict', H.places_conflict('sydney', 'melbourne'), True)
    ok &= check('russia and finland conflict', H.places_conflict('russia', 'finland'), True)
    ok &= check('russia and ukraine conflict', H.places_conflict('russia', 'ukraine'), True)
    ok &= check('england and scg conflict', H.places_conflict('england', 'scg'), True)
    ok &= check('logan and brisbane conflict', H.places_conflict('logan', 'brisbane'), True)
    ok &= check('electrolux is not a place', H.place_known('electrolux'), False)
    ok &= check('brisbane is a known place', H.place_known('brisbane'), True)

    # Engine child guards: containment is allowed; different places and waterways veto.
    a = rec('strike', 'alice', 'brisbane', '2026-12-28', 'Alice strike in Brisbane')
    b = rec('strike', 'alice', 'australia', '2026-12-28', 'Alice strike in Australia')
    ok &= check('engine allows nested place', E.hard_veto(a, b), None)
    c = rec('strike', 'alice', 'sydney', '2026-12-28', 'Alice strike in Sydney')
    hv = E.hard_veto(a, c) or {}
    ok &= check('engine vetoes different place', hv.get('type'), 'place_conflict')
    wa = rec('strike', 'alice', 'murray_river', '2026-12-28', 'Alice strike at Murray River')
    wb = rec('strike', 'alice', 'altona', '2026-12-28', 'Alice strike at Altona')
    hv = E.hard_veto(wa, wb) or {}
    ok &= check('waterway veto stays first', hv.get('type'), 'waterway_conflict')

    # Stage aftermath: containment allowed; different places refused.
    a2 = rec('assault_attack', 'john_smith', 'brisbane', '2026-12-28', 'John Smith stabbed in Brisbane')
    b2 = rec('arrest', 'john_smith', 'australia', '2026-12-28', 'John Smith arrested over Australia stabbing')
    ok &= check('stage allows nested place', E.stage_aftermath_pair(a2, b2), True)
    c2 = rec('arrest', 'john_smith', 'sydney', '2026-12-28', 'John Smith arrested over Sydney stabbing')
    ok &= check('stage refuses different place', E.stage_aftermath_pair(a2, c2), False)

    # Builder: fill only empty fields, keep source tags, reject unplaceable places.
    al = E.load_aliases()
    acts = {x['id']: x for x in E.load_actions()}
    r = {'title': 'Bunnings warns of suspected cyberattack; Melbourne to Hobart yacht race cancelled',
         'summary': '', 'published': '2026-12-25T03:00:00Z', 'action': 'cyber_breach',
         'subject': None, 'place': None, 'day': None, 'groupable': False}
    E.apply_empty_field_fallback(r, acts, al)
    ok &= check('builder subject source', (r.get('subject') or {}).get('source'), 'headline')
    ok &= check('builder place known and tagged', ((r.get('place') or {}).get('key'), (r.get('place') or {}).get('source')), ('melbourne', 'headline'))
    ok &= check('builder day source', (r.get('day') or {}).get('source'), 'publish_day')
    ok &= check('builder source map', r.get('fieldSources'), {'subject': 'headline', 'place': 'headline', 'day': 'publish_day'})

    r2 = {'title': 'Credit card details leaked in Electrolux hack, Bunnings buyers warned',
          'summary': '', 'published': '2026-12-27T03:00:00Z', 'action': 'cyber_breach',
          'subject': None, 'place': None, 'day': None, 'groupable': False}
    E.apply_empty_field_fallback(r2, acts, al)
    ok &= check('builder rejects unplaceable Electrolux', r2.get('place'), None)

    existing_subj = {'surface': 'Alice', 'type': 'person', 'key': 'alice'}
    existing_place = {'text': 'Sydney', 'key': 'sydney', 'type': 'place'}
    existing_day = {'iso': '2026-12-20', 'source': 'text'}
    r3 = {'title': 'Alice strike at Melbourne', 'summary': '', 'published': '2026-12-25T03:00:00Z',
          'action': 'strike', 'subject': existing_subj, 'place': existing_place, 'day': existing_day,
          'groupable': True}
    E.apply_empty_field_fallback(r3, acts, al)
    ok &= check('builder keeps existing subject', r3.get('subject'), existing_subj)
    ok &= check('builder keeps existing place', r3.get('place'), existing_place)
    ok &= check('builder keeps existing day', r3.get('day'), existing_day)

    if not ok:
        print('REVIEW25_PLACE_FALLBACK_FAIL')
        return 1
    print('REVIEW25_PLACE_FALLBACK_PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
