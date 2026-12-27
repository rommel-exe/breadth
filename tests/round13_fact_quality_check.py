#!/usr/bin/env python3
"""Round 13 fact quality gate: real details only, junk rejects, 80%+ coverage."""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REJECT_CASES = [
    ("few things", ""),
    ("loved ones", ""),
    ("beginning", ""),
    ("relaxing", ""),
    ("hitting", ""),
    ("signal", ""),
    ("spin doctor", ""),
    ("Jack Draper", "British ace to skip Australian Open to protect comeback | Jack Draper skips Australian Open to protect injury comeback"),
    ("Kate says need", ""),
    ("Bullets down", ""),
    ("been pulled", ""),
    ("two pulled", ""),
    ("chasing down", ""),
    ("allegedly fled", ""),
    ("down online", ""),
    ("attacks amid", ""),
    ("new tariffs", ""),
    ("new tariff", ""),
    ("budget carrier", ""),
    ("lands first plane", ""),
]

GOOD_CASES = [
    "Milton Carranza",
    "Newcastle",
    "Central Coast",
    "December 26",
    "five fire crews",
    "18,000 online customers",
    "$500,000 damage",
    "NSW Police",
    "7-year-old daughter",
    "16-point victory",
    "96 to 68 at the MCG",
    "Australian Signals Directorate",
    "CBA and NAB",
    "Meghan and Harry",
    "Sandringham",
]


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", str(text or "").lower().replace("’", "'")))


def load_live_data():
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index["shards"]:
        payload = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(payload.get("stories") or [])
    return index, stories


def story_headline_tokens(story: dict) -> set[str]:
    result = tokens(story.get("headline") or "")
    for entry in story.get("outlets") or []:
        result |= tokens(entry.get("headline") or "")
        for article in entry.get("articles") or []:
            if isinstance(article, dict):
                result |= tokens(article.get("headline") or article.get("title") or "")
    return result


def main() -> int:
    c = load_collector()
    failures: list[str] = []
    for display, headline in REJECT_CASES:
        if c._fact_is_real_detail(display, tokens(headline)):
            failures.append(f"junk fact accepted: {display!r}")
    for display in GOOD_CASES:
        if not c._fact_is_real_detail(display, set()):
            failures.append(f"good fact rejected: {display!r}")

    index, stories = load_live_data()
    genuine = [
        story for story in stories
        if int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
    ]
    two_plus = 0
    for story in stories:
        facts = [str(fact) for fact in (story.get("sharedFacts") or []) if str(fact).strip()]
        if bool(story.get("sharedFactsFew")) != (len(facts) < 2):
            failures.append(f"{story.get('id')}: sharedFactsFew={story.get('sharedFactsFew')} with {len(facts)} facts")
        headline_tokens = story_headline_tokens(story)
        for fact in facts:
            if not c._fact_is_real_detail(fact, headline_tokens):
                failures.append(f"{story.get('id')}: rendered fact is not a real detail: {fact!r}")
            if fact.strip().isdigit() or fact.strip().lower() in {
                "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                "beginning", "relaxing", "hitting", "signal",
            }:
                failures.append(f"{story.get('id')}: rendered fragment or bare number: {fact!r}")
        if (
            int(story.get("outletCount") or 0) > 1
            and not story.get("sameOwnerCopy")
            and not story.get("syndicated")
            and len(facts) >= 2
        ):
            two_plus += 1
    coverage = (two_plus / len(genuine)) if genuine else 0.0
    if not genuine or coverage < 0.80:
        failures.append(f"genuine coverage below 80%: {two_plus}/{len(genuine)} = {coverage:.1%}")
    shark = next((story for story in stories if "Don’t wear yellow or shiny jewellery" in str(story.get("headline") or "")), None)
    if shark is None:
        failures.append("shark attack card not found in live data")
    else:
        for bad in ("few things", "loved ones", "beginning", "relaxing", "hitting", "signal"):
            if bad in [str(f).lower() for f in (shark.get("sharedFacts") or [])]:
                failures.append(f"shark card still shows junk fact {bad!r}")
        if len(shark.get("sharedFacts") or []) < 2 and not shark.get("sharedFactsFew"):
            failures.append("shark card has fewer than 2 facts but sharedFactsFew is not true")

    if failures:
        print(f"FAIL Round 13 fact quality gate: {len(failures)} failure(s)")
        for line in failures[:15]:
            print("  " + line)
        return 1
    print(
        f"PASS Round 13 fact quality gate: {len(REJECT_CASES)} junk rejects, {len(GOOD_CASES)} good accepts, "
        f"{two_plus}/{len(genuine)} genuine cards ({coverage:.1%}) with 2+ real details"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
