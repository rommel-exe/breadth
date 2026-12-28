#!/usr/bin/env python3
"""Round 17 compatibility entry point, superseded by the Round 18 gate.

Round 18 keeps the Round 17 complete-clause readability rule and adds the
new grouping, opinion, stale-state, headline-match and hand-check rules.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    spec = importlib.util.spec_from_file_location("round18_gate", ROOT / "tests" / "round18_fact_quality_check.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.main()


if __name__ == "__main__":
    raise SystemExit(main())
