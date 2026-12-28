#!/usr/bin/env python3
"""Round 23 wrong-merge gate: s_20d and s_a4dc outliers stay split."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"


def main() -> int:
    doc = json.loads((ROOT / "tests" / "round23_wrong_merge.json").read_text(encoding="utf-8"))
    cases = doc.get("cases") or []
    failures: list[str] = []
    if len(cases) < 4:
        failures.append(f"expected at least 4 wrong-merge cases, got {len(cases)}")
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        stories.extend(json.loads((DATA / shard["file"]).read_text(encoding="utf-8")).get("stories") or [])
    by_id = {str(s.get("id")): s for s in stories}

    for case in cases:
        if case.get("kind") != "wrong_merge":
            continue
        core = by_id.get(case["id"])
        if not core:
            failures.append(f"{case['id']} missing from live data")
            continue
        core_links = [str(x).lower() for x in core.get("articleLinks") or []]
        for outlet in case.get("core_outlets") or []:
            if not any(outlet.lower() in link for link in core_links):
                failures.append(f"{case['id']} core outlet {outlet} missing")
        for outlet in case.get("outlier_outlets") or []:
            if any(outlet.lower() in link for link in core_links):
                failures.append(f"{case['id']} still includes outlier outlet {outlet}")
            matches = []
            wanted = str(case.get("outlier_headline") or "").lower()
            for story in stories:
                if str(story.get("id")) == case["id"]:
                    continue
                links = [str(x).lower() for x in story.get("articleLinks") or []]
                if any(outlet.lower() in link for link in links) and wanted and wanted[:35] in str(story.get("headline") or "").lower():
                    matches.append(str(story.get("id")))
            if not matches:
                failures.append(f"{case['id']} outlier outlet {outlet} did not move to a separate story")
    if failures:
        print(f"FAIL Round 23 wrong-merge gate: {len(failures)} failure(s)")
        for line in failures:
            print("  " + line)
        return 1
    print(f"PASS Round 23 wrong-merge gate: {len(cases)} cases checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
