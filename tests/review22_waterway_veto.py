#!/usr/bin/env python3
"""Review 22: one waterway conflict, one shared Altona locality."""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E
from snapshot_fixture import load_fixture


def main():
    _idx, _stories, articles = load_fixture()
    records, _cards = E.build_cards(articles)
    blanksby = next(r for r in records
                    if 'Heartbreak of losing you' in (r.get('title') or '')
                    and 'Adrian Blanksby' in (r.get('title') or ''))
    altona_beach = next(r for r in records
                        if (r.get('title') or '') == 'Two swimmers killed after being hit by a jet ski next to Altona Pier')
    altona_pier = next(r for r in records
                       if (r.get('title') or '') == 'Two swimmers killed after being hit by a jet ski at Altona Pier')

    assert E.record_waterways(blanksby) == {'murray_river'}, E.record_waterways(blanksby)
    assert 'murray_river' not in E.named_localities(blanksby), E.named_localities(blanksby)
    assert E.record_waterways(altona_beach) == set(), E.record_waterways(altona_beach)
    assert 'altona' in E.named_localities(altona_beach), E.named_localities(altona_beach)

    veto_case = E.merge_predicate(blanksby, altona_beach)
    print('Blanksby vs Altona:', veto_case)
    assert veto_case.get('decision') == 'no_merge', veto_case
    assert veto_case.get('veto') == 'waterway_conflict:murray_river_vs_altona', veto_case
    assert E.compatible(blanksby, altona_beach) is False

    merge_case = E.merge_predicate(altona_beach, altona_pier)
    print('Altona vs Altona:', merge_case)
    assert merge_case.get('decision') == 'merge', merge_case
    assert merge_case.get('reason') == 'same_locality', merge_case
    assert E.compatible(altona_beach, altona_pier) is True

    print('REVIEW22_WATERWAY_VETO_PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
