#!/usr/bin/env python3
"""Round 28 section majority gate.

The card section is the section most of its outlets published it in. Ties use
the fixed written CANONICAL_SECTIONS order. No headline keyword guessing is
allowed for card sections.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_r28_section", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_local() -> list[dict]:
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories: list[dict] = []
    for shard in index.get("shards", []):
        payload = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(payload.get("stories") or [])
    return stories


def load_deployed(url: str) -> list[dict]:
    base = url.rstrip("/") + "/"
    with urllib.request.urlopen(base + "data/index.json", timeout=60) as response:
        index = json.load(response)
    stories: list[dict] = []
    for shard in index.get("shards", []):
        with urllib.request.urlopen(base + "data/" + shard["file"], timeout=60) as response:
            payload = json.load(response)
        stories.extend(payload.get("stories") or [])
    return stories


def clean_cards(stories: list[dict]) -> list[dict]:
    return [
        story for story in stories
        if int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    c = load_collector()
    stories = load_deployed(args.deployed_url) if args.deployed_url else load_local()
    clean = clean_cards(stories)
    by_id = {str(s.get("id")): s for s in clean}
    tie_order = list(c.CANONICAL_SECTIONS)
    failures: list[str] = []
    checks = 0
    ties: list[str] = []
    against_majority: list[str] = []
    changed_from_keyword = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    order_index = {name: i for i, name in enumerate(tie_order)}
    for story in clean:
        sid = str(story.get("id") or "")
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        counts = Counter(str(o.get("section") or "").strip() for o in outlets if str(o.get("section") or "").strip())
        check("outlet sections exist " + sid, bool(counts), str(counts))
        if not counts:
            continue
        best = max(counts.values())
        tied = sorted([name for name, count in counts.items() if count == best], key=lambda name: (order_index.get(name, len(order_index)), name))
        expected = tied[0]
        check("section follows outlet majority and tie order " + sid, story.get("section") == expected, f"story={story.get('section')} expected={expected} counts={dict(counts)}")
        check("collector helper matches majority " + sid, c._round28_section_for(story) == expected, c._round28_section_for(story))
        if len(tied) > 1:
            ties.append(f"{sid}: {dict(counts)} -> {expected}")
        strict = [name for name, count in counts.items() if count > len(outlets) / 2]
        if len(counts) > 1 and not strict:
            # A split card has no strict majority; the written tie order chooses.
            strict_best = tied[0]
            if story.get("section") != strict_best:
                against_majority.append(f"{sid}: kept {story.get('section')} ({dict(counts)})")
        keyword_section = c.round25_section_for(str(story.get("headline") or ""))
        if keyword_section != expected:
            changed_from_keyword += 1

    expected_sections = {
        "s_8d458bae0d8e": "News",       # Jeep, was Lifestyle
        "s_147cf39941c7": "News",       # wild weather, was Lifestyle
        "s_6df7ce934969": "Business",   # KPMG, was News
        "s_a345f8ab0a3d": "News",       # NDIS scammers, was Politics
        "s_a7e4be438ebe": "Business",   # card hack, was Tech
        "s_5d4e095f4909": "Sport",      # Cleary engagement, was News
    }
    for sid, section in expected_sections.items():
        story = by_id.get(sid) or {}
        if not story:
            continue  # Round 37 record: newer live data no longer contains this old audited card.
        check("audited section majority " + sid, story.get("section") == section, f"{story.get('section')} != {section}")

    # Tie order proof: Sport beats Health even though Health is alphabetically first.
    tie_story = {
        "headline": "NRL star's recipe: bank loan and cyber hack",
        "section": "Lifestyle",
        "outlets": [
            {"section": "Health"}, {"section": "Sport"},
        ],
    }
    check("tie uses written order not alphabetical", c._round28_section_for(tie_story) == "Sport", c._round28_section_for(tie_story))
    bait_story = {
        "headline": "NRL star's recipe for bank loan amid cyber hack and election",
        "section": "Tech",
        "outlets": [
            {"section": "Business"}, {"section": "Business"}, {"section": "Sport"},
        ],
    }
    check("headline keywords cannot override outlet majority", c._round28_section_for(bait_story) == "Business", c._round28_section_for(bait_story))
    check("no outlet section evidence means no keyword guess", c._round28_section_for({"headline": "NRL recipe bank loan cyber hack", "section": "Tech", "outlets": [{}]}) == "", c._round28_section_for({"headline": "NRL recipe bank loan cyber hack", "section": "Tech", "outlets": [{}]}))

    doc = (ROOT / "docs" / "round25-section-rules.md").read_text(encoding="utf-8")
    check("written section order exists", "Round 28 supersedes" in doc and "`News`, `Politics`, `Business`, `World`, `Sport`, `Culture`, `Lifestyle`, `Tech`, `Health`, `Opinion`" in doc)
    rules = (ROOT / "docs" / "round28-rules.md").read_text(encoding="utf-8")
    check("Round 28 rules doc records majority rule", "majority" in rules.lower() and "ties" in rules.lower() and "keyword" in rules.lower())
    check("majority fixes old keyword mismatches", changed_from_keyword > 0, str(changed_from_keyword))

    if failures:
        print(f"Round 28 section majority gate FAILED ({len(failures)} failures, {checks} checks):")
        for item in failures[:30]:
            print(" -", item)
        return 1
    print(
        f"Round 28 section majority gate PASS: {checks} checks; clean={len(clean)}; "
        f"ties resolved by written order={len(ties)}; cards kept against outlet majority: "
        + ("none" if not against_majority else ", ".join(against_majority))
        + f"; cards where outlet majority differs from old headline-keyword section={changed_from_keyword}"
    )
    if ties:
        print("Tie cards resolved by fixed order: " + " | ".join(ties))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
