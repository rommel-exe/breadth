#!/usr/bin/env python3
"""Compatibility wrapper for the one truth-first counter in the verify tool."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from event2b_review10_verify import count_wrong_pairs, load_truth_verdicts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--truth', default=str(ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'))
    ap.add_argument('--verify', default=str(ROOT / 'docs' / 'event-2b-review10-audit.json'))
    args = ap.parse_args(argv)
    truth = load_truth_verdicts(args.truth)
    verify = json.loads(Path(args.verify).read_text(encoding='utf-8'))
    rows = verify.get('pairs') or []
    raw, corrected = count_wrong_pairs(rows, truth)
    print(f'wrong_pairs_raw={raw} wrong_pairs_corrected={corrected} '
          f'verify_wrong_not_in_truth={sum(1 for r in rows if r.get("verdict") == "wrong" and r.get("pairId") not in truth)} '
          f'merged_pairs={len(rows)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
