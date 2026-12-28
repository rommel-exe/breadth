#!/usr/bin/env python3
"""Round 25 gate: a rebuild must not lower updated, total or storyCount."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_r25_rewind", ROOT / "collector" / "collect.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    c = load_collector()
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    baseline = json.loads((ROOT / "tests" / "round25_data_baseline.json").read_text(encoding="utf-8"))
    runs = json.loads((ROOT / "docs" / "data" / "runs.json").read_text(encoding="utf-8")).get("runs") or []
    newest_run = max((str(r.get("time") or "") for r in runs), default="")
    failures = []
    checks = 0

    def check(label, ok, detail=""):
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    cur_updated = str(index.get("updated") or "")
    check("updated is not older than newest collected baseline", cur_updated >= str(baseline["updated"]), f"{cur_updated} < {baseline['updated']}")
    check("total is not lower than newest collected baseline", int(index.get("total") or 0) >= int(baseline["total"]), f"{index.get('total')} < {baseline['total']}")
    check("storyCount is not lower than newest collected baseline", int(index.get("storyCount") or 0) >= int(baseline["storyCount"]), f"{index.get('storyCount')} < {baseline['storyCount']}")
    check("updated is at least newest collector run", cur_updated >= newest_run, f"{cur_updated} < {newest_run}")
    old = {"updated": "2026-12-28T08:33:41Z", "total": 2120, "storyCount": 1357}
    check("guard rejects older updated", c._round25_would_rewind(old, {"updated": "2026-12-28T06:31:55Z", "total": 2120, "storyCount": 1357}))
    check("guard rejects lower total", c._round25_would_rewind(old, {"updated": "2026-12-28T08:33:41Z", "total": 2004, "storyCount": 1357}))
    check("guard rejects lower storyCount", c._round25_would_rewind(old, {"updated": "2026-12-28T08:33:41Z", "total": 2120, "storyCount": 1304}))
    check("guard accepts equal or newer data", not c._round25_would_rewind(old, {"updated": "2026-12-28T08:33:41Z", "total": 2120, "storyCount": 1358}))
    if failures:
        print(f"Round 25 no-data-rewind gate FAILED ({len(failures)} of {checks}):")
        for f in failures:
            print(" -", f)
        return 1
    print(f"Round 25 no-data-rewind gate PASS: {checks} checks; updated={cur_updated}; total={index.get('total')}; storyCount={index.get('storyCount')}; newest run={newest_run}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
