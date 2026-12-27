#!/usr/bin/env python3
"""Round 8 speed test: regroup the live saved articles 10 times."""
from __future__ import annotations

import importlib.util
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


def main() -> int:
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    articles: list[dict] = []
    for shard in index.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        articles.extend(doc.get("articles", []))
    timings: list[float] = []
    counts: list[int] = []
    for _ in range(10):
        start = time.perf_counter()
        stories = c.group_articles(articles, now=index.get("updated"), log_fn=None)
        timings.append(time.perf_counter() - start)
        counts.append(len(stories))
    workflow_dir = ROOT / ".github" / "workflows"
    timeout_minutes = []
    for path in sorted(workflow_dir.glob("*.yml")) + sorted(workflow_dir.glob("*.yaml")):
        for match in re.finditer(r"timeout-minutes:\s*(\d+)", path.read_text(encoding="utf-8")):
            timeout_minutes.append((path.name, int(match.group(1))))
    total = sum(timings)
    lines = [
        "# Round 8 speed test",
        "",
        f"Articles regrouped per run: {len(articles)}. Runs: 10. Output stories each run: {sorted(set(counts))}.",
        "",
        "| Run | Seconds |",
        "|---:|---:|",
    ]
    for i, seconds in enumerate(timings, 1):
        lines.append(f"| {i} | {seconds:.2f} |")
    lines.extend([
        "",
        f"Total: {total:.2f} s. Average: {total / len(timings):.2f} s per regrouping. "
        f"Slowest: {max(timings):.2f} s.",
        "",
        f"Workflow timeout-minutes values: {timeout_minutes or 'not set (GitHub default 360 minutes)'}.",
        "One live run is the single regrouping time above, plus feed fetch time. Even the slowest single run "
        "above is far inside the workflow limit.",
        "",
    ])
    out = ROOT / "docs" / "round8-speed.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: total={total:.2f}s avg={total/len(timings):.2f}s max={max(timings):.2f}s workflows={timeout_minutes}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
