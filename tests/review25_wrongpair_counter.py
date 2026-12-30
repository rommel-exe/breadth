#!/usr/bin/env python3
"""Review 25: truth-first wrong-pair counter in the verify tool."""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import event2b_review10_verify as V


def check(name, got, expected):
    ok = got == expected
    print(f"CASE {name} {'PASS' if ok else 'FAIL'} | got={got!r} expected={expected!r}")
    return ok


def main():
    ok = True
    # Truth correct beats a checker-wrong verdict.
    rows = [{'pairId': 'p1', 'verdict': 'wrong'}]
    truth = {'p1': 'correct'}
    ok &= check('truth correct beats checker wrong', V.count_wrong_pairs(rows, truth), (1, 0))

    # Truth wrong beats a checker-correct verdict.
    rows = [{'pairId': 'p2', 'verdict': 'correct'}]
    truth = {'p2': 'wrong'}
    ok &= check('truth wrong beats checker correct', V.count_wrong_pairs(rows, truth), (0, 1))

    # No truth row falls back to the checker verdict.
    rows = [{'pairId': 'p3', 'verdict': 'wrong'}, {'pairId': 'p4', 'verdict': 'correct'}]
    truth = {}
    ok &= check('no truth row uses checker verdict', V.count_wrong_pairs(rows, truth), (1, 1))

    if not ok:
        print('REVIEW25_WRONDPAIR_COUNTER_FAIL')
        return 1
    print('REVIEW25_WRONDPAIR_COUNTER_PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
