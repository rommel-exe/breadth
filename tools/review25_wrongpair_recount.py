#!/usr/bin/env python3
"""Recount merged wrong pairs from the fixed pair truth file and verify output.

Policy: the pair truth file is authoritative where it has a row.  If truth says
wrong, the merged pair is wrong.  If truth says correct, it is not wrong even
when the independent checker says wrong.  If truth has no row, the verify
checker verdict is used.  Only pairs present in the verify output can be wrong
merged pairs.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TRUTH = ROOT / 'docs' / 'event-2b-pair-truth.json'
DEFAULT_VERIFY = ROOT / 'docs' / 'event-2b-review10-audit.json'


def recount(truth_doc: dict, verify_doc: dict) -> dict:
    truth = {p['pairId']: p for p in truth_doc.get('pairs') or []}
    verify_wrong = []
    corrected_wrong = []
    truth_wrong = []
    missing_truth = []
    overridden = []
    for pair in verify_doc.get('pairs') or []:
        pid = pair.get('pairId')
        raw_wrong = pair.get('verdict') == 'wrong'
        if raw_wrong:
            verify_wrong.append(pid)
        row = truth.get(pid)
        if row is not None:
            if row.get('verdict') == 'wrong':
                truth_wrong.append(pid)
                corrected_wrong.append(pid)
            elif raw_wrong:
                overridden.append(pid)
        elif raw_wrong:
            missing_truth.append(pid)
            corrected_wrong.append(pid)
    return {
        'corrected_wrong': len(corrected_wrong),
        'truth_wrong': len(truth_wrong),
        'verify_wrong_not_in_truth': len(missing_truth),
        'verify_wrong_overridden_by_truth_correct': len(overridden),
        'verify_wrong_raw': len(verify_wrong),
        'merged_pairs': len(verify_doc.get('pairs') or []),
        'ids': sorted(corrected_wrong),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--truth', default=str(DEFAULT_TRUTH))
    ap.add_argument('--verify', default=str(DEFAULT_VERIFY))
    args = ap.parse_args(argv)
    truth_doc = json.loads(Path(args.truth).read_text(encoding='utf-8'))
    verify_doc = json.loads(Path(args.verify).read_text(encoding='utf-8'))
    r = recount(truth_doc, verify_doc)
    print(
        'wrong_pairs={corrected_wrong} truth_wrong={truth_wrong} '
        'verify_wrong_not_in_truth={verify_wrong_not_in_truth} '
        'verify_wrong_overridden_by_truth_correct={verify_wrong_overridden_by_truth_correct} '
        'verify_wrong_raw={verify_wrong_raw} merged_pairs={merged_pairs}'.format(**r)
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
