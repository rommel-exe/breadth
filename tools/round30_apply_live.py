#!/usr/bin/env python3
"""Apply Round 30 fact writer to the newest live data in place.

Keeps the newest live articles and grouping (no regroup from older data) and
writes new build timestamp so the deployed updated moves forward.
"""
from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect_r30", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


def main() -> int:
    data = ROOT / "docs" / "data"
    index = json.loads((data / "index.json").read_text(encoding="utf-8"))
    all_stories = []
    docs = []
    for shard in index.get("shards", []):
        path = data / shard["file"]
        doc = json.loads(path.read_text(encoding="utf-8"))
        stories = doc.get("stories") or []
        c._round30_apply_stories(stories)
        doc["stories"] = stories
        docs.append((path, doc))
        all_stories.extend(stories)
    articles = []
    for shard in index.get("shards", []):
        path = data / shard["file"]
        # articles were not stored in docs list above; load from original is still intact
        raw = json.loads(path.read_text(encoding="utf-8"))
        articles.extend(raw.get("articles", []))
    # rewrite shards after computing quality on updated stories
    for path, doc in docs:
        path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    index["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    index["quality"] = c.data_quality_summary(articles, all_stories)
    index["storyCount"] = len(all_stories)
    data.joinpath("index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    q = index["quality"]
    facts = sum(len(s.get("sharedFacts") or []) for s in all_stories)
    print(
        f"Round30 applied in place: updated={index['updated']} total={index['total']} "
        f"stories={index['storyCount']} facts={facts} clean={q['cleanMultiOutletCards']} "
        f"twoDetails={q['storiesWithTwoSharedDetails']} headlineOnly={q['headlineOnlyCards']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
