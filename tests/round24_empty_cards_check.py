#!/usr/bin/env python3
"""Round 24 empty-card gate.

Checks the two fillable cards are non-empty, allows s_7b1b5c9f92cb to stay
empty, and requires the hand check to record that allowed empty card.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
SPEC = ROOT / "tests" / "round24_empty_cards.json"
HAND = ROOT / "tests" / "round24_hand_check.json"


def load_stories() -> dict[str, dict]:
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories: dict[str, dict] = {}
    for shard in index.get("shards", []):
        payload = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        for story in payload.get("stories") or []:
            stories[str(story.get("id"))] = story
    return stories


def main() -> int:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    hand = json.loads(HAND.read_text(encoding="utf-8"))
    hand_cards = {str(card.get("id")): card for card in hand.get("cards") or []}
    stories = load_stories()
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    entries = spec.get("cards") or []
    check("empty-card spec lists 3 cards", len(entries) == 3, str(len(entries)))
    for entry in entries:
        sid = str(entry.get("id"))
        story = stories.get(sid) or {}
        facts = [str(f) for f in (story.get("sharedFacts") or []) if str(f).strip()]
        detail = story.get("detail") if isinstance(story.get("detail"), dict) else None
        detail_text = str(detail.get("text") or "").strip() if detail else ""
        hand_card = hand_cards.get(sid) or {}
        if entry.get("expected_empty"):
            check("allowed empty card stays empty " + sid, not facts and not detail_text, f"facts={facts} detail={detail_text}")
            check("allowed empty card recorded in hand check " + sid, hand_card.get("empty_status") == "empty_allowed" and bool(str(hand_card.get("empty_reason") or "").strip()), str(hand_card.get("empty_status")))
        else:
            check("fillable card is non-empty " + sid, bool(facts) or bool(detail_text), f"facts={facts} detail={detail_text}")
            required = str(entry.get("detail_required") or "")
            if required:
                combined = " ".join(facts + [detail_text])
                check("filled card carries source detail " + sid, required.lower() in combined.lower(), combined[:200])
            check("filled card recorded in hand check " + sid, hand_card.get("empty_status") == "filled" and bool(str(hand_card.get("empty_reason") or "").strip()), str(hand_card.get("empty_status")))

    if failures:
        print(f"Round 24 empty-card gate FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:30]:
            print(" -", item)
        return 1
    print(f"Round 24 empty-card gate PASS: {checks} checks; 2 cards filled; 1 empty card allowed and recorded in hand check")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
