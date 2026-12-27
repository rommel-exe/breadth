#!/usr/bin/env python3
"""Round 13 recall gate: restored merges and same-outlet updates."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVENTS_PATH = ROOT / "tests" / "round13_recall_pairs.json"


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


def nested_links(entry: dict) -> list[str]:
    links: list[str] = []
    if entry.get("link"):
        links.append(str(entry.get("link")))
    for article in entry.get("articles") or []:
        if article.get("link"):
            links.append(str(article.get("link")))
    return links


def main() -> int:
    doc = json.loads(EVENTS_PATH.read_text(encoding="utf-8"))
    events = doc.get("events") if isinstance(doc, dict) else []
    if not isinstance(events, list) or len(events) < 7:
        print("FAIL Round 13 recall gate needs 7 events")
        return 1
    c = load_collector()
    index, articles = load_live_data()
    by_link = {str(article.get("link") or ""): article for article in articles}
    stories = c.group_articles(list(articles), now=str(index.get("updated") or ""), log_fn=None)
    story_by_link: dict[str, dict] = {}
    for story in stories:
        for link in story.get("articleLinks") or []:
            story_by_link[str(link)] = story
    failures: list[str] = []
    for event in events:
        same = event.get("same_story") or []
        links = [str(item.get("link") or "") for item in same]
        missing = [link for link in links if link not in by_link]
        if missing:
            failures.append(f"{event.get('id')}: missing saved article link(s)")
            continue
        story_ids = {str(story_by_link.get(link, {}).get("id") or "") for link in links}
        if len(story_ids) != 1 or "" in story_ids:
            grouped = []
            for link in links:
                article = by_link.get(link) or {}
                grouped.append(
                    f"{article.get('outlet')}: {str(article.get('title') or '')[:55]} -> "
                    f"{str(story_by_link.get(link, {}).get('id') or '')}"
                )
            failures.append(f"{event.get('id')}: split into {len(story_ids)} stories | " + " || ".join(grouped))
            continue
        story_id = next(iter(story_ids))
        story = next(story for story in stories if str(story.get("id")) == story_id)
        if event.get("same_outlet_update"):
            if not any(
                len(nested_links(entry)) >= 2
                and int(entry.get("articleCount") or 0) >= 2
                and set(links) <= set(nested_links(entry))
                for entry in story.get("outlets") or []
            ):
                failures.append(f"{event.get('id')}: same-outlet update article is not nested under one outlet card")
        for item in event.get("separate") or []:
            separate_link = str(item.get("link") or "")
            if separate_link not in by_link:
                failures.append(f"{event.get('id')}: missing separate article link")
            elif str(story_by_link.get(separate_link, {}).get("id") or "") == story_id:
                failures.append(
                    f"{event.get('id')}: separate event {item.get('title')!r} was wrongly merged into {story_id}"
                )
    if failures:
        print(f"FAIL Round 13 recall gate: {len(failures)} event(s) failed")
        for line in failures[:10]:
            print("  " + line)
        return 1
    print(f"PASS Round 13 recall gate: all {len(events)} events merged, same-outlet updates nested, Baldivis separate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
