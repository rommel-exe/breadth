#!/usr/bin/env python3
"""Round 12 recall hard set: Bunnings/Electrolux and Wilson sitting cards join."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS_PATH = ROOT / "tests" / "round12_recall_pairs.json"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_live_data():
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    articles = []
    for shard in index["shards"]:
        payload = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        articles.extend(payload.get("articles") or [])
    return index, articles


def main() -> int:
    doc = json.loads(PAIRS_PATH.read_text(encoding="utf-8"))
    events = doc.get("events") if isinstance(doc, dict) else []
    if not isinstance(events, list) or len(events) < 2:
        print("FAIL Round 12 recall gate needs 2 events")
        return 1
    c = load_collector()
    index, articles = load_live_data()
    by_link = {str(article.get("link") or ""): article for article in articles}
    trace: list[dict] = []
    stories = c.group_articles(list(articles), now=str(index.get("updated") or ""), log_fn=None, trace=trace)
    story_by_link: dict[str, str] = {}
    for story in stories:
        for link in story.get("articleLinks") or []:
            story_by_link[str(link)] = str(story.get("id") or "")
    failures: list[str] = []
    for event in events:
        links = [str(item.get("link") or "") for item in event.get("articles") or []]
        missing = [link for link in links if link not in by_link]
        if missing:
            failures.append(f"{event.get('id')}: missing saved article link(s)")
            continue
        groups = event.get("groups")
        if groups:
            group_ids = [{story_by_link.get(links[i]) for i in group if i < len(links)} for group in groups]
            all_ids = set().union(*group_ids) if group_ids else set()
            if None in all_ids or any(len(ids) != 1 for ids in group_ids) or len(all_ids) != len(groups):
                grouped = []
                for link in links:
                    article = by_link.get(link) or {}
                    grouped.append(f"{article.get('outlet')}: {str(article.get('title') or '')[:55]} -> {story_by_link.get(link)}")
                failures.append(f"{event.get('id')}: expected {len(groups)} distinct cards | " + " || ".join(grouped))
        else:
            ids = {story_by_link.get(link) for link in links}
            if len(ids) != 1 or None in ids:
                grouped = []
                for link in links:
                    article = by_link.get(link) or {}
                    grouped.append(f"{article.get('outlet')}: {str(article.get('title') or '')[:55]} -> {story_by_link.get(link)}")
                failures.append(f"{event.get('id')}: split into {len(ids)} stories | " + " || ".join(grouped))
    if failures:
        print(f"FAIL Round 12 recall gate: {len(failures)} event(s) left split")
        for line in failures[:8]:
            print("  " + line)
        return 1
    print(f"PASS Round 12 recall gate: {len(events)}/{len(events)} events correct (Bunnings and Electrolux split, Wilson sitting merged)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
