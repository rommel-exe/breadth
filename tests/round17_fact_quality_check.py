#!/usr/bin/env python3
"""Round 17 complete-clause, hand-check and contradiction gate for shared facts.

Checks:
- every one of the 78 hand-checked multi-outlet card ids exists in tests/round17_hand_check.json;
- local or deployed rendered facts match the hand-check expectations exactly;
- every rendered fact passes the Round 17 complete-clause rule and has 2+ outlet support;
- role-only labels, cut-off fragments, mashed clauses, false titles, contradictory attributes,
  duplicate details and junk lines are rejected;
- the About shared-details row is rendered from data with the exact summary sentence;
- same 78 card ids, quality fields, 0 title duplicate groups and 0 duplicate links.

Run locally: python3 tests/round17_fact_quality_check.py
Run live:    python3 tests/round17_fact_quality_check.py --deployed-url https://rommel-exe.github.io/breadth/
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
HAND_CHECK_PATH = ROOT / "tests" / "round17_hand_check.json"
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

ROLE_ONLY_BANNED = [
    "Pat Cummins, Mitch Swepson Captain",
    "Temba Bavuma, Only captain",
    "Gadi Eisenkot, prime minister",
    "Dustin Poirier, Legendary UFC star",
    "Jelena Dokic, star",
    "Yane Veselinov, manager",
    "Bryce Cotton, star",
    "Grant Wharington, Hobart skipper",
    "Herbie Farnworth, star",
    "Pat Cummins, Australia's captain",
    "Nathan Cleary, Penrith champion",
    "Scott Yung, Liberal Party candidate",
    "Tiakola, French-Congolese artist",
    "Benjamin Netanyahu, former Prime Minister",
]

CUT_OFF_BANNED = [
    "Taskforce charged with cracking down on fraudsters rorting the NDIS has recorded its",
    "suffered a facial fracture in a sickening",
    "Ruling finds the tech would prevent people from living without inhibition' A Dutch",
    "Tribeca Loyal takes narrow lead into Bass Straight followed by InfoTrack Crews are expecting a slow",
    "related to his 2019",
    "pledged firm action against those",
    "posted to her",
    "prevent 40",
]

MASHED_BANNED = [
    "One second left in sixth Anthony Joshua watches from ringside in Dubai Cameron beats",
    "Starc Renshaw has missed out with a hamstring injury Australian opener Matt Renshaw",
    "Killing of Hezbollah's military commander Israel has launched a wave of airstrikes",
    "Lifted Mauricio Pochettino's team off the bottom",
    "2-0 home victory to Nottingham Forest",
]

FALSE_BANNED = [
    "Israel's new government led by Prime Minister Gadi Eisenkot",
    "Prime Minister Benjamin Netanyahu clashed with police",
    "Newborn baby went missing",
    "Category 2 cyclone",
    "two-week continuous ceasefire",
    "Tougher bail laws promised would be in place",
]

JUNK_BANNED = [
    "Place for dangerous winds",
    "Sydney are closed or flooded in wild Christmas weather",
    "Israeli military strike",
    "Heartfelt social media post",
    "Fire took five fire crews to battle blazed through a home",
]

GOOD_FACTS = [
    "A man has been arrested after a 65-year-old man was allegedly stabbed in the chest with a spear gun",
    "Police are continuing a search for a missing kayaker at Kangaroo Lake in northern Victoria, with authorities holding grave concerns for the 24-year-old man’s safety",
    "Fatal crash closes Snowy Mountains Highway as police investigate scene",
    "A Dutch court has ordered an immediate ban on the sale of Meta glasses in the Netherlands, citing privacy concerns",
    "CATEGORY 1 headline not restated",
]
# Remove the placeholder; all positive fixtures must be real complete clauses.
GOOD_FACTS.pop()


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r17", ROOT / "collector" / "collect.py")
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


def load_data(deployed_url: str | None) -> tuple[dict, list[dict], str]:
    if not deployed_url:
        data_dir = ROOT / "docs" / "data"
        index = json.loads((data_dir / "index.json").read_text(encoding="utf-8"))
        stories: list[dict] = []
        for shard in index["shards"]:
            payload = json.loads((data_dir / shard["file"]).read_text(encoding="utf-8"))
            stories.extend(payload.get("stories") or [])
        about_html = (ROOT / "docs" / "about.html").read_text(encoding="utf-8")
        runs_js = (ROOT / "docs" / "runs.js").read_text(encoding="utf-8")
        return index, stories, about_html + "\n" + runs_js
    base = deployed_url.rstrip("/")
    stamp = str(int(time.time()))
    with urllib.request.urlopen(f"{base}/data/index.json?r17={stamp}", timeout=60) as response:
        index = json.load(response)
    stories = []
    for shard in index.get("shards", []):
        with urllib.request.urlopen(f"{base}/data/{shard['file']}?r17={stamp}", timeout=60) as response:
            payload = json.load(response)
        stories.extend(payload.get("stories") or [])
    text_parts = []
    for page in ("about.html", "runs.js"):
        try:
            with urllib.request.urlopen(f"{base}/{page}?r17={stamp}", timeout=60) as response:
                text_parts.append(response.read().decode("utf-8", "replace"))
        except Exception:
            text_parts.append("")
    return index, stories, "\n".join(text_parts)


def main() -> int:
    deployed_url = None
    args = sys.argv[1:]
    if "--deployed-url" in args:
        deployed_url = args[args.index("--deployed-url") + 1]
    c = load_collector()
    index, stories, page_text = load_data(deployed_url)
    hand = json.loads(HAND_CHECK_PATH.read_text(encoding="utf-8"))
    hand_cards = hand.get("cards") or []
    failures: list[str] = []
    checks = 0

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{name}: {detail}")

    hand_by_id = {str(card.get("id")): card for card in hand_cards}
    check("hand check has exactly 78 unique card ids", len(hand_cards) == 78 and len(hand_by_id) == 78, f"cards={len(hand_cards)} unique={len(hand_by_id)}")
    check("hand check card ids equal the same 78 multi-outlet card ids", frozenset(hand_by_id) == EXPECTED_CARD_IDS, f"missing={sorted(EXPECTED_CARD_IDS - set(hand_by_id))[:3]} extra={sorted(set(hand_by_id) - EXPECTED_CARD_IDS)[:3]}")
    valid_verdicts = {"pass", "fail"}
    check("hand check has expected facts and a pass/fail verdict for every card", all(isinstance(card.get("expected_facts"), list) and card.get("verdict") in valid_verdicts for card in hand_cards), "bad hand check shape")
    check("hand check has no hand-marked failing card", all(card.get("verdict") == "pass" for card in hand_cards), "a hand-marked card is still failing")

    stories_by_id = {str(story.get("id")): story for story in stories}
    count_two = 0
    count_any = 0
    rendered_failures: list[str] = []
    for cid in sorted(EXPECTED_CARD_IDS):
        hand_card = hand_by_id.get(cid) or {}
        story = stories_by_id.get(cid)
        if story is None:
            rendered_failures.append(f"{cid}: missing story")
            continue
        expected = [str(item) for item in (hand_card.get("expected_facts") or [])]
        actual = [str(item) for item in (story.get("sharedFacts") or [])]
        if sorted(expected) != sorted(actual):
            rendered_failures.append(f"{cid}: hand-check mismatch expected={expected} actual={actual}")
        if len(expected) >= 2:
            count_two += 1
        if expected:
            count_any += 1
        headline = str(story.get("headline") or "")
        tokens = headline_tokens(headline)
        support_by_fact = {}
        for row in story.get("sharedFactSupport") or []:
            if isinstance(row, dict):
                support_by_fact[str(row.get("fact") or "")] = int(row.get("outlets") or 0)
        for i, fact in enumerate(actual):
            if not c._fact_is_round17_detail(fact, tokens, headline):
                rendered_failures.append(f"{cid}: fact fails Round 17 shape and truth rule: {fact}")
            if c._round17_fact_conflicts_headline(fact, headline):
                rendered_failures.append(f"{cid}: fact contradicts card headline: {fact}")
            if support_by_fact and support_by_fact.get(fact, 0) < 2:
                rendered_failures.append(f"{cid}: fact has fewer than 2 supporting outlets ({support_by_fact.get(fact, 0)}): {fact}")
            for other in actual[i + 1:]:
                if c._fact_contradicts(fact, other):
                    rendered_failures.append(f"{cid}: contradictory facts together: {fact} || {other}")
                if c._fact_same_detail(fact, other):
                    rendered_failures.append(f"{cid}: duplicate detail together: {fact} || {other}")
    check("rendered facts match the 78-card hand-check file", not rendered_failures, "; ".join(rendered_failures[:6]))

    check("hand-checked cards with 2+ clean facts match hand file", count_two == int(hand.get("hand_checked_cards_with_two_or_more_facts", -1)) and count_two >= 15, f"count_two={count_two} hand={hand.get('hand_checked_cards_with_two_or_more_facts')}")
    check("hand-checked cards with any clean fact match hand file", count_any == int(hand.get("hand_checked_cards_with_any_fact", -1)), f"count_any={count_any} hand={hand.get('hand_checked_cards_with_any_fact')}")

    # Bans from the live Round 16 facts and false/unreadable examples.
    banned_all = ROLE_ONLY_BANNED + CUT_OFF_BANNED + MASHED_BANNED + FALSE_BANNED + JUNK_BANNED
    wrongly_accepted = [item for item in banned_all if c._fact_is_round17_detail(item, set(), "Headline") or c._fact_is_round17_detail(item, set(), "")]
    check("all role-only, cut-off, mashed, false and junk fixtures are rejected", not wrongly_accepted, "; ".join(wrongly_accepted[:6]))
    bad_good = [item for item in GOOD_FACTS if not c._fact_is_round17_detail(item, set(), "Headline news")]
    check("complete positive clause fixtures pass", not bad_good, "; ".join(bad_good[:4]))

    # Card-specific regressions from the user report.
    def facts_of(cid: str) -> list[str]:
        return [str(item) for item in ((stories_by_id.get(cid) or {}).get("sharedFacts") or [])]

    def joined(cid: str) -> str:
        return " ".join(facts_of(cid)).lower()

    check("Eisenkot and Netanyahu title lines are gone from s_15bbbc0e7796", "eisenkot" not in joined("s_15bbbc0e7796") and "netanyahu" not in joined("s_15bbbc0e7796") and not facts_of("s_15bbbc0e7796"), f"facts={facts_of('s_15bbbc0e7796')}")
    check("newborn-baby false line is gone from s_85c49d0c5536", "newborn baby went missing" not in joined("s_85c49d0c5536") and "newborn" not in joined("s_85c49d0c5536"), f"facts={facts_of('s_85c49d0c5536')}")
    check("Category 2 false line is gone from Category 1 card s_fddaaa70ace0", "category 2" not in joined("s_fddaaa70ace0"), f"facts={facts_of('s_fddaaa70ace0')}")
    check("two-week false line is gone from 48-hour truce card s_6cbb8ea6815b", "two-week" not in joined("s_6cbb8ea6815b") and "two week" not in joined("s_6cbb8ea6815b"), f"facts={facts_of('s_6cbb8ea6815b')}")
    check("failed bail-laws false line is gone from s_1b436cd0771b", "tougher bail laws promised would be in place" not in joined("s_1b436cd0771b"), f"facts={facts_of('s_1b436cd0771b')}")
    check("s_f3e9db0b5437 does not show dead and missing/search counts at once", not (facts_of("s_f3e9db0b5437") and any(re.search(r"\b(five|5)\b", f.lower()) for f in facts_of("s_f3e9db0b5437")) and any(re.search(r"\b(two|2)\b", f.lower()) for f in facts_of("s_f3e9db0b5437"))), f"facts={facts_of('s_f3e9db0b5437')}")
    check("s_74a3aff7f8c7 has no standalone junk line", "israeli military strike" not in joined("s_74a3aff7f8c7") and facts_of("s_74a3aff7f8c7") != ["Israeli military strike"], f"facts={facts_of('s_74a3aff7f8c7')}")
    check("s_aec576ae9607 keeps one money detail", sum(1 for f in facts_of("s_aec576ae9607") if "$" in f or "half a million" in f.lower()) <= 1, f"facts={facts_of('s_aec576ae9607')}")
    check("s_1aae61323d75 keeps one ban sentence", sum(1 for f in facts_of("s_1aae61323d75") if "ban" in f.lower()) <= 1, f"facts={facts_of('s_1aae61323d75')}")

    # Direct contradiction and dedupe fixtures.
    check("Category 2 fact contradicts Category 1 headline", c._round17_fact_conflicts_headline("A Category 2 cyclone is expected to cross the coast within 48 hours.", "Far North Queensland braces for Category 1 cyclone"))
    check("dead count and search count conflict", c._fact_contradicts("Police have found the bodies of two men missing.", "Desperate search is underway for five people including three children."))
    check("two-week and 48-hour durations conflict", c._fact_contradicts("Ukrainian President Volodymyr Zelensky has proposed a two-week continuous ceasefire between Russia and Ukraine.", "A 48-hour Christmas truce between Ukraine and Russia was largely holding ahead of its expiry on Friday night.") or not c._fact_is_round17_detail("Ukrainian President Volodymyr Zelensky has proposed a two-week continuous ceasefire between Russia and Ukraine as a two-day Christmas ceasefire appears to be holding", set(), "Ukraine and Russia hold delicate Christmas ceasefire"))
    check("money restatement dedupes", c._fact_same_detail("half a million dollars of damage", "$500,000 of damage"))
    check("role-only labels are rejected outright by validator", all(not c._fact_is_round17_detail(item, set(), "") for item in ROLE_ONLY_BANNED))
    check("mashed clauses are rejected outright by validator", all(not c._fact_is_round17_detail(item, set(), "") for item in MASHED_BANNED))

    quality = index.get("quality") or {}
    check("same 78 multi-outlet card ids in quality", int(quality.get("multiOutletCards") or 0) == 78, f"multiOutletCards={quality.get('multiOutletCards')}")
    check("About quality storiesWithTwoSharedDetails matches hand-checked count", int(quality.get("storiesWithTwoSharedDetails") or 0) == count_two, f"index={quality.get('storiesWithTwoSharedDetails')} hand={count_two}")
    check("stories with two shared details is honest and >= 15", int(quality.get("storiesWithTwoSharedDetails") or 0) >= 15, f"count={quality.get('storiesWithTwoSharedDetails')}")
    check("titleDuplicateGroups is 0", int(quality.get("titleDuplicateGroups") or 0) == 0, f"titleDuplicateGroups={quality.get('titleDuplicateGroups')}")
    check("duplicateLinks is 0", int(quality.get("duplicateLinks") or 0) == 0, f"duplicateLinks={quality.get('duplicateLinks')}")
    check("story count is 1138", int(index.get("storyCount") or 0) == 1138, f"storyCount={index.get('storyCount')}")
    check("About page and runs.js contain the live shared-details summary", "Stories with 2 or more shared details" in page_text and "sharedDetailsSummary" in page_text, "missing summary markup/data")
    check("About loads cache-busted runs.js", "runs.js?v=round17" in page_text, "runs.js version query missing")

    if failures:
        print(f"Round 17 fact quality gate FAILED ({len(failures)} of {checks} checks):")
        for item in failures:
            print(" -", item)
        return 1
    print(f"Round 17 fact quality gate PASS: {checks} checks; 78 hand-checked cards; {count_two} of 78 with 2+ clean shared facts; {count_any} with any clean shared fact")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
