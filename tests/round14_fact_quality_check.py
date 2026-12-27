#!/usr/bin/env python3
"""Round 14 fact quality and duplicate gate.

Checks:
- strict fact deny-list/shape rules on the 11 live fixture cards (7 bad-fact
  cards and 4 duplicate cards) with exact expected accept/reject results;
- per-card PASS/FAIL printout on deployed data, honest 80% coverage measured
  over multi-outlet cards excluding sameOwnerCopy (syndicated cards count);
- per-fact outlet provenance (sharedFactSupport) on every rendered fact;
- titleDuplicateGroups == 0 and collapsed same-headline/same-time duplicate
  pairs (Superquiz, My first job).

Run locally:  python3 tests/round14_fact_quality_check.py
Run live:     python3 tests/round14_fact_quality_check.py --deployed-url https://rommel-exe.github.io/breadth/
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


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
    index_url = f"{base}/data/index.json?r14={stamp}"
    with urllib.request.urlopen(index_url, timeout=60) as response:
        index = json.load(response)
    stories = []
    for shard in index["shards"]:
        shard_url = f"{base}/data/{shard['file']}?r14={stamp}"
        with urllib.request.urlopen(shard_url, timeout=60) as response:
            payload = json.load(response)
        stories.extend(payload.get("stories") or [])
    return index, stories


# The 7 live bad-fact cards from the Round 14 audit, plus their changed cards.
# Each fixture is (card id, fact text, expected_accept).
FACT_FIXTURES: list[tuple[str, str, bool]] = [
    ("s_b0bad4617e98", "African", False),
    ("s_b0bad4617e98", "Yaound", False),
    ("s_b0bad4617e98", "Cameroon concert", True),
    ("s_b0bad4617e98", "Tiakola", True),
    ("s_b0bad4617e98", "African tour", True),
    ("s_ea1e503f8115", "North", False),
    ("s_ea1e503f8115", "Tasmania", False),
    ("s_ea1e503f8115", "Sydneysiders", False),
    ("s_ea1e503f8115", "Boxing Day", False),
    ("s_ea1e503f8115", "South", False),
    ("s_ea1e503f8115", "South Coast residents", True),
    ("s_ea1e503f8115", "14 years", True),
    ("s_b6e6412fbc57", "six years", True),
    ("s_b6e6412fbc57", "GREAT", False),
    ("s_b6e6412fbc57", "Harry Potter series", True),
    ("s_b6e6412fbc57", "Harry Potter TV", True),
    ("s_f3e9db0b5437", "15 years old", True),
    ("s_f3e9db0b5437", "five people", True),
    ("s_f3e9db0b5437", "two adult", False),
    ("s_f3e9db0b5437", "two adult men", True),
    ("s_f3e9db0b5437", "two men missing", True),
    ("s_f3e9db0b5437", "Two men found dead", True),
    ("s_8a5e55ced23e", "Queensland", False),
    ("s_8a5e55ced23e", "16-point", False),
    ("s_8a5e55ced23e", "16-point victory", True),
    ("s_8a5e55ced23e", "Queensland derby", True),
    ("s_2f05eef6f55b", "Lake Chad", True),
    ("s_2f05eef6f55b", "African", False),
    ("s_2f05eef6f55b", "145 wounded", True),
    ("s_2357975317a9", "Christmas Day", False),
    ("s_2357975317a9", "Australia", False),
]

# The 4 duplicate cards from the live page: two Superquiz cards and two
# My first job cards. Expected result: one collapsed/syndicated card per title.
DUPLICATE_CARD_FIXTURES: list[dict] = [
    {
        "title": "Superquiz, Monday, December 28",
        "original_ids": ["s_792d10702b47", "s_178f058e149a"],
        "outlets": {"smh", "the-age"},
        "expected": "collapsed to one card (syndicated or multi-outlet)",
    },
    {
        "title": "My first job",
        "original_ids": ["s_566f7a087847", "s_2e2c982a5fc8"],
        "outlets": {"smh", "the-age"},
        "expected": "collapsed to one card (same-owner copy or syndicated)",
    },
]

BAD_FACT_CARD_IDS = {
    card_id for card_id, _fact, _expected in FACT_FIXTURES
}


def card_result(c, story: dict) -> tuple[bool, list[str], list[str]]:
    facts = [str(fact) for fact in (story.get("sharedFacts") or []) if str(fact).strip()]
    tokens = headline_tokens(story.get("headline") or "")
    valid: list[str] = []
    invalid: list[str] = []
    for fact in facts:
        if c._fact_is_real_detail(fact, tokens):
            valid.append(fact)
        else:
            invalid.append(fact)
    reasons: list[str] = []
    if invalid:
        reasons.append("invalid fact(s): " + ", ".join(invalid))
    if len(valid) < 2:
        if not facts:
            reasons.append("no shared facts (0 real details)")
        elif len(valid) == 1:
            reasons.append(f"only 1 real detail: {valid[0]}")
        else:
            reasons.append("fewer than 2 real details")
    return len(valid) >= 2 and not invalid, reasons, facts


def main(argv: list[str]) -> int:
    deployed_url = None
    if "--deployed-url" in argv:
        pos = argv.index("--deployed-url")
        deployed_url = argv[pos + 1] if pos + 1 < len(argv) else None
    c = load_collector()
    failures: list[str] = []
    fixture_count = 0

    # 1. Exact fixture accept/reject checks.
    for card_id, fact, expected in FACT_FIXTURES:
        fixture_count += 1
        actual = bool(c._fact_is_real_detail(fact, set()))
        if actual != expected:
            failures.append(f"fixture {card_id}: {fact!r} expected {'accept' if expected else 'reject'}, got {'accept' if actual else 'reject'}")

    index, stories = load_data(deployed_url)
    by_id = {str(story.get("id")): story for story in stories}
    source = deployed_url or "docs/data"
    print(f"Data source: {source} (stories={len(stories)}, updated={index.get('updated')})")

    # 2. Per-card PASS/FAIL printout, honest denominator includes syndicated cards.
    cards = [
        story for story in stories
        if int(story.get("outletCount") or 0) > 1 and not story.get("sameOwnerCopy")
    ]
    passing = 0
    print(f"\nPer-card real-detail check ({len(cards)} multi-outlet non-sameOwner cards):")
    for number, story in enumerate(cards, 1):
        ok, reasons, facts = card_result(c, story)
        if ok:
            passing += 1
            print(f"PASS {number:02d}/{len(cards)} {story.get('id')} | {'; '.join(facts)}")
        else:
            print(f"FAIL {number:02d}/{len(cards)} {story.get('id')} | {story.get('headline', '')[:70]} | {'; '.join(reasons)}")
    coverage = passing / len(cards) if cards else 0.0
    print(f"\nHonest coverage: {passing}/{len(cards)} = {coverage * 100:.1f}% (syndicated cards included; sameOwnerCopy excluded)")
    if coverage < 0.80:
        failures.append(f"coverage below 80%: {passing}/{len(cards)} = {coverage * 100:.1f}%")

    # 3. Fixture cards in deployed data: no rejected bad fact may remain.
    for card_id in sorted(BAD_FACT_CARD_IDS):
        story = by_id.get(card_id)
        if story is None:
            failures.append(f"fixture card missing from data: {card_id}")
            continue
        rejected = {
            fact for fid, fact, expected in FACT_FIXTURES
            if fid == card_id and not expected
        }
        rendered = {str(fact) for fact in (story.get("sharedFacts") or [])}
        leaked = sorted(rejected & rendered)
        if leaked:
            failures.append(f"{card_id} still shows rejected fixture fact(s): {', '.join(leaked)}")

    # 4. Provenance: every fact carries outlet support; check exact examples.
    provenance_count = 0
    for story in stories:
        facts = [str(fact) for fact in (story.get("sharedFacts") or []) if str(fact).strip()]
        support = story.get("sharedFactSupport")
        if not facts:
            continue
        if not isinstance(support, list) or len(support) != len(facts):
            failures.append(f"{story.get('id')}: sharedFactSupport missing or does not match {len(facts)} facts")
            continue
        total_outlets = int(story.get("outletCount") or 0)
        for item, fact in zip(support, facts):
            provenance_count += 1
            if str(item.get("fact")) != fact:
                failures.append(f"{story.get('id')}: provenance fact mismatch {item.get('fact')!r} vs {fact!r}")
            outlets = int(item.get("outlets") or 0)
            total = int(item.get("total") or 0)
            if not (1 <= outlets <= total):
                failures.append(f"{story.get('id')}: bad provenance {outlets} of {total} for {fact!r}")
            if total != total_outlets:
                failures.append(f"{story.get('id')}: provenance total {total} != outletCount {total_outlets} for {fact!r}")
    b0 = by_id.get("s_b0bad4617e98")
    if b0:
        support = {str(item.get("fact")): (int(item.get("outlets") or 0), int(item.get("total") or 0)) for item in (b0.get("sharedFactSupport") or [])}
        if support.get("Tiakola") != (4, 8):
            failures.append(f"s_b0bad4617e98 Tiakola provenance expected 4 of 8, got {support.get('Tiakola')}")
    lake = by_id.get("s_2f05eef6f55b")
    if lake:
        support = {str(item.get("fact")): (int(item.get("outlets") or 0), int(item.get("total") or 0)) for item in (lake.get("sharedFactSupport") or [])}
        if support.get("Lake Chad") != (1, 2):
            failures.append(f"s_2f05eef6f55b Lake Chad provenance expected 1 of 2, got {support.get('Lake Chad')}")
    print(f"Provenance checked on {provenance_count} rendered facts; Tiakola 4 of 8; Lake Chad 1 of 2")

    # 5. Duplicate gate: titleDuplicateGroups 0, pair cards collapsed.
    quality = index.get("quality") or {}
    if int(quality.get("titleDuplicateGroups") or 0) != 0:
        failures.append(f"titleDuplicateGroups is {quality.get('titleDuplicateGroups')}, expected 0")
    if int(quality.get("titleDuplicateStories") or 0) != 0:
        failures.append(f"titleDuplicateStories is {quality.get('titleDuplicateStories')}, expected 0")
    duplicate_fixture_cards = 0
    for fixture in DUPLICATE_CARD_FIXTURES:
        title = fixture["title"]
        matches = [story for story in stories if str(story.get("headline") or "").strip().lower() == title.lower()]
        duplicate_fixture_cards += len(fixture["original_ids"])
        if len(matches) != 1:
            failures.append(f"duplicate fixture {title!r}: expected 1 card, found {len(matches)}")
            print(f"DUPLICATE FAIL {title!r}: found {len(matches)} cards")
            continue
        story = matches[0]
        outlets = {str(item.get("outlet")) for item in (story.get("outlets") or [])}
        if not fixture["outlets"] <= outlets:
            failures.append(f"duplicate fixture {title!r}: missing outlets {sorted(fixture['outlets'] - outlets)}")
        if not (story.get("syndicated") or story.get("sameOwnerCopy") or int(story.get("outletCount") or 0) >= 2):
            failures.append(f"duplicate fixture {title!r}: is not collapsed/syndicated")
        present_original = [sid for sid in fixture["original_ids"] if sid in by_id]
        if len(present_original) > 1:
            failures.append(f"duplicate fixture {title!r}: both original cards still present: {present_original}")
        print(f"DUPLICATE PASS {title!r} -> {story.get('id')} outlets={sorted(outlets)} collapsed_or_syndicated={bool(story.get('syndicated') or story.get('sameOwnerCopy'))}")
    # No cross-outlet same-headline same-time pair may remain as two stories.
    title_time_groups: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for story in stories:
        normalized = re.sub(r"[^a-z0-9]+", " ", str(story.get("headline") or "").lower()).strip()
        if normalized:
            title_time_groups[(normalized, str(story.get("published") or ""))].append(story)
    cross_dupes = []
    for (normalized, published), group in title_time_groups.items():
        if len(group) < 2:
            continue
        union_outlets = {
            str(entry.get("outlet"))
            for story in group
            for entry in (story.get("outlets") or [])
            if entry.get("outlet")
        }
        if len(union_outlets) >= 2:
            cross_dupes.append((normalized, published, [story.get("id") for story in group]))
    if cross_dupes:
        failures.append(f"cross-outlet same-headline same-time duplicate groups remain: {cross_dupes[:3]}")
    print(f"Duplicate gate: fixture cards={duplicate_fixture_cards} (7 bad-fact + 4 duplicate = 11 live cards; {fixture_count} fact fixtures); titleDuplicateGroups={quality.get('titleDuplicateGroups')}; cross_outlet_pairs={len(cross_dupes)}")

    # 6. Shark card: no junk and honest few-details flag.
    shark = next((story for story in stories if "Don’t wear yellow or shiny jewellery" in str(story.get("headline") or "")), None)
    if shark is None:
        failures.append("shark attack card not found in data")
    else:
        for bad in ("few things", "loved ones", "beginning", "relaxing", "hitting", "signal"):
            if bad in [str(fact).lower() for fact in (shark.get("sharedFacts") or [])]:
                failures.append(f"shark card still shows junk fact {bad!r}")
        if len(shark.get("sharedFacts") or []) < 2 and not shark.get("sharedFactsFew"):
            failures.append("shark card has fewer than 2 facts but sharedFactsFew is not true")

    if failures:
        print(f"\nFAIL Round 14 fact quality gate: {len(failures)} failure(s)")
        for line in failures:
            print("  " + line)
        return 1
    print(
        f"\nPASS Round 14 fact quality gate: {fixture_count} fact fixtures exact; "
        f"{passing}/{len(cards)} = {coverage * 100:.1f}% honest coverage; "
        f"{provenance_count} facts with provenance; titleDuplicateGroups=0; 4 duplicate cards collapsed"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
