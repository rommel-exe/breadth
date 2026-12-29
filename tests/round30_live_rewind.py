#!/usr/bin/env python3
"""Round 30 rewind gate: local build may never be older than the committed fixture."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL_INDEX = ROOT / "docs" / "data" / "index.json"
FIXTURE = ROOT / "fixtures" / "event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz"


def parse_updated(value: str) -> datetime:
    text = str(value or "").strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", text):
        raise ValueError(f"unexpected updated timestamp: {value!r}")
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    local = json.loads(LOCAL_INDEX.read_text(encoding="utf-8"))
    local_updated = parse_updated(str(local.get("updated") or ""))
    import gzip
    try:
        with gzip.open(FIXTURE, "rt", encoding="utf-8") as fh:
            live = json.load(fh)
    except Exception as exc:
        print(f"Round 30 rewind gate FAILED: cannot read committed fixture: {exc}")
        return 1
    live_updated = parse_updated(str(live.get("updated") or ""))
    if local_updated < live_updated:
        print(
            f"Round 30 rewind gate FAILED: local build {local_updated.isoformat()}Z "
            f"is older than live {live_updated.isoformat()}Z"
        )
        return 1
    if int(local.get("total") or 0) < int(live.get("total") or 0):
        print(f"Round 30 rewind gate FAILED: local total {local.get('total')} < live {live.get('total')}")
        return 1
    print(
        f"Round 30 rewind gate PASS: local updated {local_updated.isoformat()}Z "
        f">= live updated {live_updated.isoformat()}Z; local total {local.get('total')} >= fixture {live.get('total')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
