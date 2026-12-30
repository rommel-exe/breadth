#!/usr/bin/env python3
"""Review 23 extraction checks: place from headline/summary or stay None."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
import event as E

CASES = [
    ('At least 21 die in Cameroon stadium crush before show by French rapper Tiakola', '', 'cameroon'),
    ('Deadly Christmas fire razes Brazil retirement home', '', 'brazil'),
    ('Search for survivors after German building collapse', '', 'germany'),
    ('Bodies of 14 found after fire at retirement home in Brazil', '', 'brazil'),
    ('Putin admits Russian missile crossed into NATO country',
     'Russian President Vladimir Putin has confirmed a Russian missile crossed into Finland last week.',
     'finland'),
    ('Deadly stampede ahead of French rapper’s concert', '', None),
]


def main() -> int:
    actions = E.load_actions()
    aliases = E.load_aliases()
    failures = []
    for i, (title, summary, want) in enumerate(CASES, 1):
        article = {
            'title': title, 'summary': summary, 'outlet': 'smh',
            'link': f'https://example.test/review23/{i}', 'published': '2026-12-27T00:00:00Z',
        }
        rec = E.extract_record(article, actions, aliases)
        place = rec.get('place') or {}
        got = place.get('key') if isinstance(place, dict) else None
        ok = got == want
        if not ok:
            failures.append(f'case {i}: want {want!r}, got {got!r} title={title!r}')
        print(f'PASS={ok} case={i} want={want!r} got={got!r} title={title[:70]!r}')
    if failures:
        for line in failures:
            print('FAIL', line)
        print(f'REVIEW23_EXTRACTION_FAILED failures={len(failures)}')
        return 1
    print(f'REVIEW23_EXTRACTION_PASS cases={len(CASES)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
