#!/usr/bin/env python3
"""Round 16 real-detail gate for shared facts.

Checks:
- topic-only labels from the live Round 15 page are rejected;
- positive quantity, named-person, place-act and decision/ruling examples pass;
- near-duplicate and incompatible-duration fixtures collapse to one side;
- the same 78 multi-outlet card ids as Round 15;
- every rendered fact passes the Round 16 definition and has 2+ outlet support;
- at least 30 of the 78 multi-outlet cards show 2 or more real details;
- About quality fields (storiesWithTwoSharedDetails / multiOutletCards) match;
- titleDuplicateGroups 0, duplicateLinks 0.

Run locally: python3 tests/round16_fact_quality_check.py
Run live:    python3 tests/round16_fact_quality_check.py --deployed-url https://rommel-exe.github.io/breadth/
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_CARD_IDS = frozenset({
    "s_4a4aeb799941", "s_94d399b75126", "s_489360d878ad", "s_74a3aff7f8c7", "s_b0bad4617e98",
    "s_30f9a93584cd", "s_aa029d74d57a", "s_5ffa885aa9ab", "s_7877df5cbf42", "s_fddaaa70ace0",
    "s_8a5e55ced23e", "s_82ab67abd777", "s_cc57483d506e", "s_b291cd082b70", "s_85c49d0c5536",
    "s_f3ab753b51be", "s_4e89aad14a1e", "s_ca1d189c23fd", "s_ec44630ac263", "s_facd6953ea18",
    "s_765100dc1ab3", "s_a345f8ab0a3d", "s_d9909dbdf715", "s_4bfb2a683b4b", "s_23da33110f41",
    "s_d81d0ba2af2f", "s_b3f0d7b7d193", "s_78c241171726", "s_f4138280f691", "s_64e8cbf9ab1f",
    "s_d433ff4b035e", "s_1f6c5e4135a2", "s_c0c8a00c2e33", "s_15bbbc0e7796", "s_e6df9a9ddd8e",
    "s_101228c0e481", "s_6d0d22a4fc96", "s_7b1b5c9f92cb", "s_779e1e48402d", "s_801083bad381",
    "s_7868f877844e", "s_f521e437bc06", "s_2f05eef6f55b", "s_3872db8bec68", "s_b6e6412fbc57",
    "s_7336298cd650", "s_6cbb8ea6815b", "s_ea1e503f8115", "s_6df7ce934969", "s_5e158844732e",
    "s_b57a694da169", "s_aec576ae9607", "s_330bcdb419a2", "s_286b549b59f3", "s_a7e4be438ebe",
    "s_51656d7cceec", "s_b3060907d8d7", "s_c6d042620744", "s_20bfca2bd422", "s_b6faba34045a",
    "s_f3e9db0b5437", "s_2357975317a9", "s_20cf914f0254", "s_1b436cd0771b", "s_6ba08a87c029",
    "s_e2b8cc875b2d", "s_6cd23a57b7d3", "s_231c37a377d3", "s_972a7072576c", "s_8f515cea3fb5",
    "s_0c9bf0523cde", "s_d4ce4a8d74b8", "s_1aae61323d75", "s_c16ad690b98e", "s_27011636a132",
    "s_123b65f9f839", "s_cd043eb9f5a2", "s_34ed595d863a",
})

BAD_FACT_FIXTURES = [
    "Cameroon concert", "Tiakola", "African tour",
    "Australian sporting power", "Penrith Panthers", "Instagram", "Kisses",
    "Israel protests", "Gadi Eisenkot", "Story Bridge", "South Coast residents",
    "two men missing", "two adult men",
    "Ukraine exchange strikes", "Russian missile strikes",
]

GOOD_FACT_FIXTURES = [
    "21 airstrikes",
    "eight fighter jets",
    "48-hour Christmas truce",
    "103-96 victory",
    "65 year-old man was stabbed in the chest with a spear gun",
    "thousands of fans",
    "Tiakola, French-Congolese artist",
    "Gadi Eisenkot, prime minister",
    "Nathan Cleary, Penrith champion",
    "Benjamin Netanyahu, former Prime Minister",
    "Clashes with police in Tel Aviv on Saturday night local time",
    "Hackers stole their card details",
    "Dutch court has ordered an immediate ban on the sale of Meta glasses in the Netherlands",
    "Story Bridge will be closed for three weeks",
    "three weeks of roadworks on Story Bridge",
    "Hackers stole their card details",
]

SAME_DETAIL_FIXTURES = [
    ("32,000 customers", "32,000 shoppers", True),
    ("Ukraine exchange strikes", "Russian missile strikes", True),
    ("two-week continuous ceasefire", "two-day Christmas ceasefire", True),
    ("21 airstrikes", "eight fighter jets", False),
]

CONTRADICTION_FIXTURES = [
    ("two-week continuous ceasefire", "two-day Christmas ceasefire", True),
    ("two men missing", "Two men found dead", True),
    ("two men missing", "three men missing", True),
    ("21 airstrikes", "eight fighter jets", False),
]

FIXTURE_CARDS = {
    "s_b0bad4617e98": ["Cameroon concert", "Tiakola", "African tour"],
    "s_ca1d189c23fd": ["Australian sporting power", "Penrith Panthers", "Instagram", "Kisses"],
    "s_e6df9a9ddd8e": ["Israel protests", "Gadi Eisenkot"],
    "s_779e1e48402d": ["Story Bridge"],
    "s_f3e9db0b5437": ["two men missing", "two adult men"],
    "s_a7e4be438ebe": ["32,000 customers", "32,000 shoppers"],
    "s_5ffa885aa9ab": ["Ukraine exchange strikes", "Russian missile strikes"],
    "s_6cbb8ea6815b": ["two-week continuous ceasefire", "two-day Christmas ceasefire"],
}


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def headline_tokens(text: str) -> set[str]:
    result: set[str] = set()
    for token in re.findall(r"[^\W_]+", str(text or "").lower().replace("’", "'")):
        cleaned = token.strip("'-")
        if cleaned:
            result.add(cleaned)
    return result


def load_data(deployed_url: str | None) -> tuple[dict, list[dict]]:
    if not deployed_url:
        data_dir = ROOT / "docs" / "data"
        index = json.loads((data_dir / "index.json").read_text(encoding="utf-8"))
        stories: list[dict] = []
        for shard in index["shards"]:
            payload = json.loads((data_dir / shard["file"]).read_text(encoding="utf-8"))
            stories.extend(payload.get("stories") or [])
        return index, stories
    base = deployed_url.rstrip("/")
    stamp = str(int(time.time()))
    with urllib.request.urlopen(f"{base}/data/index.json?r16={stamp}", timeout=60) as response:
        index = json.load(response)
    stories = []
    for shard in index["shards"]:
        with urllib.request.urlopen(f"{base}/data/{shard['file']}?r16={stamp}", timeout=60) as response:
            payload = json.load(response)
        stories.extend(payload.get("stories") or [])
    return index, stories


def card_result(c, story: dict) -> tuple[bool, list[str], list[str]]:
    facts = [str(fact) for fact in (story.get("sharedFacts") or []) if str(fact).strip()]
    tokens = headline_tokens(story.get("headline") or "")
    valid = [fact for fact in facts if c._fact_is_round16_detail(fact, tokens)]
    invalid = [fact for fact in facts if fact not in valid]
    reasons: list[str] = []
    if invalid:
        reasons.append("invalid Round 16 fact(s): " + ", ".join(invalid))
    for left in range(len(facts)):
        for right in range(left + 1, len(facts)):
            if c._fact_same_detail(facts[left], facts[right]):
                reasons.append(f"near-duplicate: {facts[left]!r} / {facts[right]!r}")
            if c._fact_contradicts(facts[left], facts[right]):
                reasons.append(f"contradictory: {facts[left]!r} / {facts[right]!r}")
    if len(valid) < 2:
        reasons.append("0 real details" if not facts else "only 1 real detail")
    return len(valid) >= 2 and not invalid and not reasons, reasons, facts


def main(argv: list[str]) -> int:
    deployed_url = None
    if "--deployed-url" in argv:
        pos = argv.index("--deployed-url")
        deployed_url = argv[pos + 1] if pos + 1 < len(argv) else None
    c = load_collector()
    failures: list[str] = []
    fixture_count = 0

    for fact in BAD_FACT_FIXTURES:
        fixture_count += 1
        if c._fact_is_round16_detail(fact, set()):
            failures.append(f"bad topic fixture accepted: {fact!r}")
    for fact in GOOD_FACT_FIXTURES:
        fixture_count += 1
        if not c._fact_is_round16_detail(fact, set()):
            failures.append(f"good detail fixture rejected: {fact!r}")
    for first, second, expected in SAME_DETAIL_FIXTURES:
        fixture_count += 1
        actual = bool(c._fact_same_detail(first, second))
        if actual != expected:
            failures.append(f"same-detail fixture {first!r}|{second!r}: expected {expected}, got {actual}")
    for first, second, expected in CONTRADICTION_FIXTURES:
        fixture_count += 1
        actual = bool(c._fact_contradicts(first, second))
        if actual != expected:
            failures.append(f"contradiction fixture {first!r}|{second!r}: expected {expected}, got {actual}")

    index, stories = load_data(deployed_url)
    by_id = {str(story.get("id")): story for story in stories}
    source = deployed_url or "docs/data"
    print(f"Data source: {source} (stories={len(stories)}, updated={index.get('updated')})")

    cards = [
        story for story in stories
        if int(story.get("outletCount") or 0) > 1 and not story.get("sameOwnerCopy")
    ]
    card_ids = {str(story.get("id")) for story in cards}
    if card_ids != EXPECTED_CARD_IDS:
        missing = sorted(EXPECTED_CARD_IDS - card_ids)
        extra = sorted(card_ids - EXPECTED_CARD_IDS)
        failures.append(f"78 multi-outlet card ids changed: missing={missing[:5]} extra={extra[:5]}")
    print(f"Multi-outlet cards (syndicated included; sameOwnerCopy excluded): {len(cards)} (expected 78)")

    passing = 0
    print(f"\nPer-card Round 16 real-detail check ({len(cards)} cards):")
    for number, story in enumerate(cards, 1):
        ok, reasons, facts = card_result(c, story)
        if ok:
            passing += 1
            print(f"PASS {number:02d}/{len(cards)} {story.get('id')} | {'; '.join(facts)}")
        else:
            print(f"FAIL {number:02d}/{len(cards)} {story.get('id')} | {story.get('headline', '')[:62]} | {'; '.join(reasons)}")
    coverage = passing / len(cards) if cards else 0.0
    print(f"\nCoverage under docs/round16-fact-definition.md: {passing}/{len(cards)} = {coverage * 100:.1f}%")
    print("Before: Round 15 live gate reported 29/78 = 37.2%; under the Round 16 definition only 4/78 carried 2+ real details.")
    if len(cards) != 78:
        failures.append(f"expected 78 multi-outlet cards, got {len(cards)}")
    if passing < 30:
        failures.append(f"Round 16 coverage {passing}/{len(cards)} is below 30/78")

    # Named live fixture cards: bad labels must not show, every shown fact must pass.
    for card_id, banned in FIXTURE_CARDS.items():
        story = by_id.get(card_id)
        if story is None:
            failures.append(f"fixture card missing: {card_id}")
            continue
        facts = [str(fact) for fact in (story.get("sharedFacts") or [])]
        lowered = [fact.lower() for fact in facts]
        for bad in banned:
            if bad.lower() in lowered:
                failures.append(f"{card_id} still shows banned fact {bad!r}")
        if card_id != "s_6cbb8ea6815b":
            if len(facts) < 1:
                failures.append(f"{card_id} has no real detail after Round 16")
        else:
            if len(facts) < 1:
                failures.append("s_6cbb8ea6815b lost its single surviving ceasefire fact")
        tokens = headline_tokens(story.get("headline") or "")
        for fact in facts:
            if not c._fact_is_round16_detail(fact, tokens):
                failures.append(f"{card_id} rendered fact fails Round 16 definition: {fact!r}")
        for left in range(len(facts)):
            for right in range(left + 1, len(facts)):
                if c._fact_same_detail(facts[left], facts[right]) or c._fact_contradicts(facts[left], facts[right]):
                    failures.append(f"{card_id} shows duplicate/contradictory pair: {facts[left]!r} / {facts[right]!r}")
    # Explicit near-duplicate fixtures must never show both lines.
    for card_id, pair in [
        ("s_a7e4be438ebe", ("32,000 customers", "32,000 shoppers")),
        ("s_5ffa885aa9ab", ("Ukraine exchange strikes", "Russian missile strikes")),
        ("s_6cbb8ea6815b", ("two-week continuous ceasefire", "two-day Christmas ceasefire")),
    ]:
        story = by_id.get(card_id) or {}
        rendered = [str(fact).lower() for fact in (story.get("sharedFacts") or [])]
        if pair[0].lower() in rendered and pair[1].lower() in rendered:
            failures.append(f"{card_id} still shows both near-duplicate lines {pair}")

    # Provenance and headline-only checks on every rendered fact.
    provenance_count = 0
    for story in stories:
        facts = [str(fact) for fact in (story.get("sharedFacts") or []) if str(fact).strip()]
        if not facts:
            continue
        support = story.get("sharedFactSupport")
        if not isinstance(support, list) or len(support) != len(facts):
            failures.append(f"{story.get('id')}: sharedFactSupport missing or length mismatch")
            continue
        total_outlets = int(story.get("outletCount") or 0)
        for item, fact in zip(support, facts):
            provenance_count += 1
            if str(item.get("fact")) != fact:
                failures.append(f"{story.get('id')}: provenance fact mismatch")
            outlets = int(item.get("outlets") or 0)
            total = int(item.get("total") or 0)
            if not (2 <= outlets <= total) or total != total_outlets:
                failures.append(f"{story.get('id')}: bad provenance {outlets} of {total} for {fact!r}")
    support1 = sum(
        1 for story in stories for item in (story.get("sharedFactSupport") or [])
        if int(item.get("outlets") or 0) < 2
    )
    if support1:
        failures.append(f"{support1} rendered facts still have support below 2")

    quality = index.get("quality") or {}
    if int(quality.get("multiOutletCards") or 0) != len(cards):
        failures.append(f"quality.multiOutletCards {quality.get('multiOutletCards')} != {len(cards)}")
    if int(quality.get("storiesWithTwoSharedDetails") or 0) != passing:
        failures.append(
            f"quality.storiesWithTwoSharedDetails {quality.get('storiesWithTwoSharedDetails')} != gate coverage {passing}"
        )
    for key in ("titleDuplicateGroups", "titleDuplicateStories", "duplicateLinks", "duplicateLinkGroups"):
        if int(quality.get(key) or 0) != 0:
            failures.append(f"quality.{key} is {quality.get(key)}, expected 0")
    runs_js = (ROOT / "docs" / "runs.js").read_text(encoding="utf-8")
    if "Stories with 2 or more shared details" not in runs_js:
        failures.append("About quality panel row 'Stories with 2 or more shared details' is missing")

    if failures:
        print(f"\nFAIL Round 16 fact quality gate: {len(failures)} failure(s)")
        for line in failures:
            print("  " + line)
        return 1
    print(
        f"\nPASS Round 16 fact gate: {fixture_count} fixtures exact; {passing}/{len(cards)} = {coverage * 100:.1f}% "
        f"cards with 2+ real details (target 30/78); {provenance_count} facts with 2+ outlet provenance; "
        f"same 78 card ids; titleDuplicateGroups=0; duplicateLinks=0; "
        f"About row={quality.get('storiesWithTwoSharedDetails')} of {quality.get('multiOutletCards')}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
