#!/usr/bin/env python3
"""Review 24: reporting verbs in the announcement action cannot break blocked headlines."""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
import event as E

ACTIONS = E.load_actions()
ALIASES = E.load_aliases()


def extract(title: str, summary: str = ''):
    article = {'title': title, 'summary': summary, 'published': '2026-12-29T00:00:00Z',
               'link': 'https://example.test/review24/' + str(abs(hash(title)))}
    return E.extract_record(article, ACTIONS, ALIASES)


CASES = [
    ('South Africa apologise after Aiden Markram’s bat hits fan in ‘freakish accident’',
     'Bat flung in frustration strikes England supporter Rabada lauds Atkinson after crucial innings Cricket South Africa has apologised to a member of England’s Barmy Army supporters group who was struck…',
     'announcement', 'aiden_markram', True, 'apologise unblocks a named headline subject'),
    ('Supre issues apology, payment details of up to 32k customers breached',
     'Fashion retailer Supré has apologised to its customers after they detected “unauthorised activity” on their website on Thursday.',
     'announcement', 'supre', True, 'apologised in the summary unblocks a named headline subject'),
    ('Police hunt rider after tunnel escape',
     '', None, None, False, 'headline with no closed action verb must stay blocked'),
    ('Sam Wood’s stepdaughter breaks social media silence, sharing family update',
     '', None, None, False, 'headline with no closed action verb must stay blocked'),
]


def main():
    failed = 0
    for i, (title, summary, action, subject, groupable, note) in enumerate(CASES, 1):
        rec = extract(title, summary)
        got_action = rec.get('action')
        got_subject = (rec.get('subject') or {}).get('key')
        got_groupable = bool(rec.get('groupable'))
        ok = (got_action == action and got_subject == subject and got_groupable == groupable)
        if not ok:
            failed += 1
        print(f"CASE {i} {'PASS' if ok else 'FAIL'} | {note} | title={title[:70]} | "
              f"action={got_action!r} subject={got_subject!r} groupable={got_groupable} | "
              f"expected={action!r}/{subject!r}/{groupable}")
    if failed:
        print(f'REVIEW24_ACTION_VERBS_FAIL {failed}/{len(CASES)}')
        return 1
    print(f'REVIEW24_ACTION_VERBS_PASS {len(CASES)}/{len(CASES)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
