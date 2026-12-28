#!/usr/bin/env python3
"""Round 35 two-run stability: same input gives identical facts and support numbers."""
from __future__ import annotations
import copy, importlib.util, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"

def main() -> int:
    spec = importlib.util.spec_from_file_location("collector_r35_stability", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        stories.extend(json.loads((DATA / shard["file"]).read_text(encoding="utf-8")).get("stories") or [])
    bad = 0; checked = 0
    for story in stories:
        if not (int(story.get("outletCount") or 0) > 1 and not story.get("sameOwnerCopy") and not story.get("syndicated") and not story.get("nonNews")):
            continue
        a = copy.deepcopy(story); b = copy.deepcopy(story)
        af, asup = c._round30_write_story_facts(a)
        bf, bsup = c._round30_write_story_facts(b)
        checked += 1
        if af != bf or asup != bsup:
            bad += 1
    if bad:
        print(f"Round 35 stability FAILED: {bad} of {checked} clean cards differ between two runs")
        return 1
    print(f"Round 35 stability PASS: {checked} clean cards give identical facts and support on two runs")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
