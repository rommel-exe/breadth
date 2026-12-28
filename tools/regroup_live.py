#!/usr/bin/env python3
"""Regroup the saved live articles with the current collector rules.

Reads the existing docs/data shards, runs group_articles through the normal
write path (validating every shard, story and articleToStory map), and keeps
the original fetch timestamp so the data snapshot is unchanged.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


def main() -> int:
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    articles: list[dict] = []
    old_stories: list[dict] = []
    for shard in index.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        articles.extend(doc.get("articles", []))
        old_stories.extend(doc.get("stories", []))
    articles, duplicate_drops = c.drop_same_day_same_title(articles, log_fn=print)
    outlet_counts: dict[str, int] = {}
    for article in articles:
        outlet = article.get("outlet", "unknown")
        outlet_counts[outlet] = outlet_counts.get(outlet, 0) + 1
    feeds_doc = json.loads(Path(c.FEEDS_PATH).read_text(encoding="utf-8"))
    output = {
        "updated": index.get("updated"),
        "articles": articles,
        "outletCounts": outlet_counts,
    }
    if not c.write_articles_output(output, feeds_doc.get("feeds", []), allow_prune=True):
        print("Regroup failed; old data kept.")
        return 1
    new_index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    print(
        f"Regrouped {len(articles)} articles ({len(duplicate_drops)} duplicate copies dropped): "
        f"{len(old_stories)} -> {new_index['storyCount']} stories "
        f"({len(old_stories) - new_index['storyCount']} overlapping cards collapsed); "
        f"updated={new_index.get('updated')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
