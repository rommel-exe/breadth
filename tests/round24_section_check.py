#!/usr/bin/env python3
"""Round 24 → 25 section rule check.

Uses the single Round 25 ordered section table in collector/collect.py and
confirms that every clean card matches its rule section, the Round 24 audited
moves are in place, the Round 25 topic conflicts agree, and the hand check
records a section verdict for every clean card.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
HAND = ROOT / "tests" / "round24_hand_check.json"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r24_section", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def clean_cards() -> list[dict]:
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories: list[dict] = []
    for shard in index.get("shards", []):
        payload = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(payload.get("stories") or [])
    return [
        story for story in stories
        if int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    ]


def main() -> int:
    c = load_collector()
    hand = json.loads(HAND.read_text(encoding="utf-8"))
    hand_cards = {str(card.get("id")): card for card in hand.get("cards") or []}
    clean = clean_cards()
    by_id = {str(story.get("id")): story for story in clean}
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    check("hand check covers all clean cards", len(hand_cards) == len(clean) and all(str(s.get("id")) in hand_cards for s in clean), f"clean={len(clean)} hand={len(hand_cards)}")
    for story in clean:
        sid = str(story.get("id"))
        section = str(story.get("section") or "")
        rule = c.round25_section_for(str(story.get("headline") or ""))
        check("section follows Round 25 ordered table " + sid, section == rule, f"current={section} rule={rule}")
        card = hand_cards.get(sid) or {}
        check("hand records section verdict " + sid, bool(str(card.get("section_verdict") or "").strip()) and bool(str(card.get("section_reason") or "").strip()))

    expected_sections = {
        "s_777f8c5773f4": "Tech",
        "s_b3f0d7b7d193": "News",
        "s_0d5c39a2b30a": "Business",
        "s_ff9ac612860c": "Tech",
        "s_a7e4be438ebe": "Tech",
        "s_003542e5f19c": "World",
        "s_4f2824670eff": "World",
        "s_547f1b46308c": "World",
        "s_827d3facdd46": "World",
        "s_330bcdb419a2": "World",
        "s_866f55b85ae9": "Politics",
        "s_0c9bf0523cde": "Sport",
        "s_e49371a6c877": "Sport",
        "s_f8dbd001b5df": "Sport",
        "s_231c37a377d3": "Sport",
        "s_27011636a132": "Sport",
        "s_3699eba6bffd": "Sport",
        "s_eaec47d61848": "Business",
        "s_e2b8cc875b2d": "News",
        "s_d433ff4b035e": "World",
    }
    for sid, expected in expected_sections.items():
        story = by_id.get(sid) or {}
        check("listed card section " + sid, story.get("section") == expected and c.round25_section_for(str(story.get("headline") or "")) == expected, str(story.get("section")))

    if failures:
        print(f"Round 24 section check FAILED ({len(failures)} of {checks}):")
        for item in failures[:40]:
            print(" -", item)
        return 1
    print(f"Round 24 section check PASS: {checks} checks; all {len(clean)} clean cards follow the ordered Round 25/26 section table")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
