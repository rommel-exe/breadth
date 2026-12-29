#!/usr/bin/env python3
"""Review 23: place extraction from the headline and summary."""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
import event as E

ACTIONS = E.load_actions()
ALIASES = E.load_aliases()


def place_of(title: str, summary: str = ''):
    article = {'title': title, 'summary': summary, 'published': '2026-12-26T00:00:00Z',
               'link': 'https://example.test/' + str(abs(hash(title)))}
    rec = E.extract_record(article, ACTIONS, ALIASES)
    return rec.get('place')


CASES = [
    ('Christmas Day retirement home fire kills 14 in Brazil',
     '', 'brazil', 'place read from headline'),
    ('Dutch court orders Meta to halt sales of smart glasses',
     'A Dutch court has ordered an immediate ban on the sale of Meta glasses in the Netherlands, citing privacy concerns.',
     'netherlands', 'place read from summary with "the"'),
    ('Two killed in jetski crash',
     'A man and a primary school-aged girl have died after they were struck by a jetski at Altona Pier in Melbourne.',
     'altona', 'pier place maps to locality'),
    ('Covid cases double in Tasmania in three weeks as doctors issue health warning',
     '', 'tasmania', 'place read from headline'),
    ('Body found in search for Jarman Impey',
     'The AFL player vanished after a boat crash on the Murray River.',
     'murray_river', 'named waterway read from summary'),
    ('Aussies finally get first breakthrough on Day Two',
     '', None, 'temporal day stays None'),
    ('Jake Paul vows to fight on after ‘embarrassing’ knockout loss to Doumbé',
     'Paul says he is in concussion protocol after defeat American suffered second straight knockout loss.',
     None, 'non-place "in" phrase stays None'),
]


def main():
    failed = 0
    for i, (title, summary, expected, note) in enumerate(CASES, 1):
        place = place_of(title, summary)
        key = (place or {}).get('key') if place else None
        ok = key == expected
        if not ok:
            failed += 1
        print(f"CASE {i} {'PASS' if ok else 'FAIL'} | {note} | title={title} | place={key!r} | expected={expected!r}")
    if failed:
        print(f'REVIEW23_EXTRACTION_FAIL {failed}/{len(CASES)}')
        return 1
    print(f'REVIEW23_EXTRACTION_PASS {len(CASES)}/{len(CASES)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
