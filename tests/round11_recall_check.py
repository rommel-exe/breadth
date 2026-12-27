#!/usr/bin/env python3
"""Round 11 recall hard set: real live pairs that must merge into one story.

Each pair was taken from the saved live data and checked by hand to be the same
event shown by two different outlets. The check runs the collector grouping over
the saved articles and requires every pair to land in the same story.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS_PATH = ROOT / "tests" / "round11_recall_pairs.json"
MIN_PAIRS = 40
REQUIRED_EVENTS = {
    "wet-christmas",
    "dutch-meta-glasses",
    "pro-netanyahu-clash",
    "trump-chip-bill",
    "boyden-george-crash",
    "cyber-shutdown",
    "us-lamb-tariffs",
    "boxing-day-test",
    "christmas-supermoon",
    "england-sa-test",
    "israel-protest-violence",
    "covid-surge",
}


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
    pairs = json.loads(PAIRS_PATH.read_text(encoding="utf-8"))
    if not isinstance(pairs, list) or len(pairs) < MIN_PAIRS:
        print(f"FAIL recall hard set needs at least {MIN_PAIRS} pairs, got {len(pairs) if isinstance(pairs, list) else 0}")
        return 1

    events = {str(pair.get("event") or "") for pair in pairs}
    missing_events = sorted(REQUIRED_EVENTS - events)
    if missing_events:
        print(f"FAIL recall hard set missing required user events: {missing_events}")
        return 1

    c = load_collector()
    index, articles = load_live_data()
    if not articles:
        print("FAIL no saved live articles found in docs/data")
        return 1
    by_link = {str(article.get("link") or ""): article for article in articles}
    now = str(index.get("updated") or "")
    stories = c.group_articles(list(articles), now=now, log_fn=None)
    story_by_link: dict[str, str] = {}
    for story in stories:
        story_id = str(story.get("id") or "")
        for link in story.get("articleLinks") or []:
            story_by_link[str(link)] = story_id

    merged = 0
    failures: list[str] = []
    event_totals: Counter[str] = Counter()
    event_hits: Counter[str] = Counter()
    for pair in pairs:
        event = str(pair.get("event") or "")
        event_totals[event] += 1
        left_link = str(pair.get("left_link") or "")
        right_link = str(pair.get("right_link") or "")
        left = by_link.get(left_link)
        right = by_link.get(right_link)
        if not left or not right:
            failures.append(f"{pair.get('id')} ({event}): missing article link")
            continue
        if left.get("outlet") == right.get("outlet"):
            failures.append(f"{pair.get('id')} ({event}): same outlet {left.get('outlet')}")
            continue
        try:
            from datetime import datetime

            def parse_dt(value):
                return datetime.fromisoformat(str(value).replace("Z", "+00:00"))

            hours = abs((parse_dt(right.get("published")) - parse_dt(left.get("published"))).total_seconds()) / 3600.0
        except Exception:
            hours = 0.0
        if hours > 48.0:
            failures.append(f"{pair.get('id')} ({event}): {hours:.1f}h apart, over 48h")
            continue
        if story_by_link.get(left_link) and story_by_link.get(left_link) == story_by_link.get(right_link):
            merged += 1
            event_hits[event] += 1
        else:
            failures.append(
                f"{pair.get('id')} ({event}): split | {left.get('outlet')}: {left.get('headline')} || "
                f"{right.get('outlet')}: {right.get('headline')}"
            )

    total = len(pairs)
    recall = merged / total if total else 0.0
    print(f"Round 11 recall hard set: {merged}/{total} pairs merged ({recall:.1%}), {len(events)} events")
    for event in sorted(event_totals):
        print(f"  {event}: {event_hits[event]}/{event_totals[event]}")
    if failures:
        print(f"FAIL recall hard set: {len(failures)} pairs left split")
        for failure in failures[:12]:
            print("  " + failure)
        return 1
    print("PASS recall hard set: all real pairs merged, including all 11 user examples")
    return 0


if __name__ == "__main__":
    sys.exit(main())
