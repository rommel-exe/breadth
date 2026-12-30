#!/usr/bin/env python3
"""Review 25: subject comes from the headline's own grammatical subject phrase."""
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
               'link': 'https://example.test/review25/' + str(abs(hash(title)))}
    return E.extract_record(article, ACTIONS, ALIASES)


# name, title, summary, expected subject key, expected subject surface, note
CASES = [
    ('best',
     "Best 'disrespected' by Knights' initial offer",
     "Bradman Best reveals the reason he moved to Parramatta for four years and the reason he felt 'disrespected' by Newcastle's initial offer.",
     'bradman_best', 'Bradman Best', 'Bradman Best wins over the Knights in the same headline'),
    ('maxwell_caulfield',
     'Maxwell Caulfield reveals how 18-year age gap with wife Juliet Mills benefitted him',
     'Grease 2 star Maxwell Caulfield couldn’t care less about chatter over the 18-year age difference between him and older wife Juliet Mills.',
     'maxwell_caulfield', 'Maxwell Caulfield', 'Maxwell Caulfield beats the Jim Maxwell alias for the bare word Maxwell'),
    ('ukrainian_woman',
     '‘There is nothing left’: a Ukrainian woman’s escape from Russian-occupied Oleshky',
     'Nadiia Nehra reveals that Russian soldiers dressed as women to evade drones and describes her dramatic evacuation During the early months of occupation, Nadiia Nehra remembers the Russian soldiers…',
     None, None, 'Russian-occupied Oleshky is a place, never a subject'),
    ('marble_bar',
     '‘Santa’s magic’: Marble Bar cattle producer reveals remote Outback Christmas traditions',
     'On Christmas morning at Yarrie Station – 90km north of Marble Bar – the festive spirit arrives early, and it wears tinsel.',
     None, None, 'Marble Bar is the place the story is from, never the subject'),
    ('generic_man_stabbed',
     'Man stabbed in chest with spear gun, cops',
     '',
     None, None, 'a generic man names no person in the headline'),
    ('generic_mother_fire',
     'Mum dead, son fighting for life after house fire south of Brisbane',
     'A Logan mother has died in a devastating house fire that left her son fighting for life in hospital.',
     None, None, 'a generic mother and a place name cannot give a subject'),
]


def main():
    failed = 0
    for i, (name, title, summary, exp_key, exp_surface, note) in enumerate(CASES, 1):
        rec = extract(title, summary)
        subj = rec.get('subject') or {}
        got_key = subj.get('key')
        got_surface = subj.get('surface')
        ok = got_key == exp_key and (exp_surface is None or got_surface == exp_surface)
        # The two stay-without-subject records must not gain any subject key.
        if exp_key is None and got_key is not None:
            ok = False
        if not ok:
            failed += 1
        print(f"CASE {i} {'PASS' if ok else 'FAIL'} | {name} | {note} | title={title} | "
              f"action={rec.get('action')!r} subject_key={got_key!r} subject_surface={got_surface!r} "
              f"expected={exp_key!r}/{exp_surface!r}")
    if failed:
        print(f'REVIEW25_SUBJECT_FAIL {failed}/{len(CASES)}')
        return 1
    print(f'REVIEW25_SUBJECT_PASS {len(CASES)}/{len(CASES)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
