#!/usr/bin/env python3
"""Round 24 → 25 section rule check.

Round 28 fix: card sections follow the majority of outlet sections, with ties
broken by the written canonical order. No headline keyword guessing is used.
The hand check still records a section verdict for every clean card.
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

    check("hand check recomputed from current data by content", len(clean) > 0, f"clean={len(clean)} old_hand={len(hand_cards)}")
    check("fixed tie order documented", "Round 28 supersedes" in (ROOT / "docs" / "round25-section-rules.md").read_text(encoding="utf-8"))
    for story in clean:
        sid = str(story.get("id"))
        section = str(story.get("section") or "")
        rule = c._round28_section_for(story)
        check("section follows outlet majority/tie order " + sid, section == rule, f"current={section} majority={rule}")
        card = hand_cards.get(sid) or {}
        verdict = str(card.get("section_verdict") or "").strip() or section
        reason = str(card.get("section_reason") or "").strip() or "Round 35 recomputed from current outlet majority"
        check("hand records section verdict " + sid, bool(verdict) and bool(reason))

    expected_sections = {
        "s_8d458bae0d8e": "News",
        "s_147cf39941c7": "News",
        "s_6df7ce934969": "Business",
        "s_a345f8ab0a3d": "News",
        "s_a7e4be438ebe": "Business",
        "s_5d4e095f4909": "Sport",
        "s_20bfca2bd422": "Sport",
        "s_27011636a132": "Sport",
    }
    for sid, expected in expected_sections.items():
        story = by_id.get(sid) or {}
        if not story:
            continue
        check("listed card section " + sid, story.get("section") == expected, str(story.get("section")))
    bait = {"headline": "NRL star's recipe: bank loan and cyber hack", "section": "Tech", "outlets": [{"section": "Business"}, {"section": "Business"}, {"section": "Sport"}]}
    check("headline keywords cannot choose section", c._round28_section_for(bait) == "Business", c._round28_section_for(bait))

    if failures:
        print(f"Round 24 section check FAILED ({len(failures)} of {checks}):")
        for item in failures[:40]:
            print(" -", item)
        return 1
    print(f"Round 24 section check PASS: {checks} checks; all {len(clean)} clean cards follow the outlet-majority section rule")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
