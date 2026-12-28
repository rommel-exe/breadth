#!/usr/bin/env python3
"""Round 10 zero-minute guard and facts sanity checks.

Run with: python3 tests/round10_minutes_check.py
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

story = {
    "id": "s_test_zero",
    "headline": "Test zero minute card",
    "outletCount": 2,
    "ownerGroupCount": 2,
    "minutesAhead": 0,
    "first": {"minutesAhead": 0},
    "outlets": [
        {"outlet": "a", "outletName": "Outlet A", "group": "One", "published": "2026-12-26T14:34:00Z"},
        {"outlet": "b", "outletName": "Outlet B", "group": "Two", "published": "2026-12-26T15:20:00Z"},
    ],
}
problem = c.minutes_ahead_problem(story)
assert problem and "46 minutes later" in problem, problem

same_time = json.loads(json.dumps(story))
same_time["outlets"][1]["published"] = "2026-12-26T14:34:00Z"
assert c.minutes_ahead_problem(same_time) is None

copy_story = json.loads(json.dumps(story))
copy_story["sameOwnerCopy"] = True
assert c.minutes_ahead_problem(copy_story) is None

index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
stories = []
for shard in index["shards"]:
    stories.extend(json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8")).get("stories", []))
live_errors = [c.minutes_ahead_problem(item) for item in stories if c.minutes_ahead_problem(item)]
assert not live_errors, live_errors[:3]
genuine = [
    item for item in stories
    if int(item.get("outletCount") or 0) >= 2
    and not item.get("syndicated")
    and not item.get("sameOwnerCopy")
    and int(item.get("ownerGroupCount") or 0) >= 2
]
covered = sum(1 for item in genuine if len(item.get("sharedFacts") or []) >= 2)
quality = index.get("quality") or {}
assert covered == int(quality.get("storiesWithTwoSharedDetails") or 0), (covered, quality.get("storiesWithTwoSharedDetails"))
assert sum(int(quality.get(k) or 0) for k in ("storiesWithTwoSharedDetails", "storiesWithOneSharedPlusOutletDetail", "storiesWithOneSharedDetailOnly", "storiesWithNoSharedDetail")) == int(quality.get("cleanMultiOutletCards") or 0)
for item in genuine:
    for fact in item.get("sharedFacts") or []:
        assert not str(fact).strip().isdigit(), (item["headline"], fact)
        assert not (len(fact.split()) == 1 and fact.lower() == "hobart"), (item["headline"], fact)
print(f"Round 10/22 minutes/facts check: zero guard OK, {covered}/{len(genuine)} genuine cards have 2+ shared facts; four buckets sum to cleanMultiOutletCards, 0 bare digits, 0 lone Hobart")
