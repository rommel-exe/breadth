#!/usr/bin/env python3
"""Round 12 wrong-merge gate: six live wrong merges must stay split."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = ROOT / "tests" / "round12_wrong_merges.json"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def main() -> int:
    doc = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    cases = doc.get("cases") if isinstance(doc, dict) else []
    if not isinstance(cases, list) or len(cases) != 6:
        print(f"FAIL wrong-merge gate needs 6 cases, got {len(cases) if isinstance(cases, list) else 0}")
        return 1
    c = load_collector()
    failures: list[str] = []
    for case in cases:
        articles = []
        for index, row in enumerate(case.get("articles") or []):
            outlet = str(row.get("outlet") or "")
            headline = str(row.get("headline") or "")
            articles.append({
                "outlet": outlet,
                "title": headline,
                "link": f"https://example.com/r12/{case['id']}/{outlet}/{index}",
                "published": str(row.get("published") or ""),
                "section": str(row.get("section") or ""),
            })
        trace: list[dict] = []
        stories = c.group_articles(articles, now="2026-12-28T00:00:00Z", log_fn=None, trace=trace)
        story_by_link = {link: story["id"] for story in stories for link in story.get("articleLinks", [])}
        for pair in case.get("forbidden_pairs") or []:
            a, b = int(pair[0]), int(pair[1])
            left = articles[a]["link"]
            right = articles[b]["link"]
            if story_by_link.get(left) == story_by_link.get(right):
                failures.append(
                    f"{case['id']}: still merged | {articles[a]['title'][:55]} || {articles[b]['title'][:55]}"
                )
        for record in trace:
            if not str(record.get("same_event") or "").strip():
                failures.append(f"{case['id']}: merge without same-event reason: {record.get('anchor', '')[:80]}")
    if failures:
        print(f"FAIL Round 12 wrong-merge gate: {len(failures)} wrong merge(s)")
        for line in failures[:12]:
            print("  " + line)
        return 1
    print(f"PASS Round 12 wrong-merge gate: all 6 wrong merges split ({len(cases)} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
