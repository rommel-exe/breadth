#!/usr/bin/env python3
"""Round 10 same-owner copy split: 40 real copy pairs and 40 real genuine pairs.

Run with: python3 tests/round10_copy_check.py
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAIRS = ROOT / "tests" / "round10_copy_pairs.json"
spec = importlib.util.spec_from_file_location("breadth_collect", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

outlets_map = c._load_outlets()
owner_total = c._owner_group_total(outlets_map)
data = json.loads(PAIRS.read_text(encoding="utf-8"))
pairs = data["pairs"]
copy_passes = copy_fails = genuine_passes = genuine_fails = 0

for index, pair in enumerate(pairs):
    features = [c._article_feature(pair["a"], outlets_map), c._article_feature(pair["b"], outlets_map)]
    story = c._build_story(features, outlets_map, owner_total)
    flagged = bool(story.get("sameOwnerCopy"))
    expected = bool(pair["expected"])
    if expected:
        ok = flagged and len(story.get("ownerGroups") or []) == 1 and bool(story.get("copyOwner")) and story.get("split") == {"left": 0, "split": 0, "right": 0, "centre": 0, "unrated": 0}
        if ok:
            copy_passes += 1
        else:
            copy_fails += 1
            print(f"FAIL copy pair {index}: {pair['story_headline']} -> {story.get('sameOwnerCopy')}, {story.get('ownerGroups')}")
    else:
        ok = not flagged and len(story.get("ownerGroups") or []) >= 2
        if ok:
            genuine_passes += 1
        else:
            genuine_fails += 1
            print(f"FAIL genuine pair {index}: {pair['story_headline']} -> sameOwnerCopy={story.get('sameOwnerCopy')}, owners={story.get('ownerGroups')}")

print(
    f"Round 10 copy check: same-owner copy {copy_passes}/{copy_passes + copy_fails}, "
    f"genuine multi-owner {genuine_passes}/{genuine_passes + genuine_fails}"
)
raise SystemExit(0 if copy_fails == 0 and genuine_fails == 0 and copy_passes >= 30 and genuine_passes >= 30 else 1)
