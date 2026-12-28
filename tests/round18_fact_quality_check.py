#!/usr/bin/env python3
"""Round 18 grouping, fact-quality, backfill and UI gate.

Checks the shipped live data in docs/data against the Round 18 rules:
- live pages never anchor or join a multi-outlet card (Rule A);
- event-conflict splits cover companies, speeches and matches (Rule B);
- same-outlet shared slug backfill cards are joined (Rule C);
- all wrong merges are split and all missed merges are joined;
- opinion/commentary is rejected, one fact per detail, latest state, headline match;
- zero-fact cards recovered facts without relaxing the Round 17 clause rule;
- single-fact UI text and honest About numbers.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
HAND = ROOT / "tests" / "round18_hand_check.json"

OPINION_BANNED = [
    "The Harry Potter adaptation is actually GREAT",
    "The Aussies are in need of a spin doctor",
    "Normally, an author's seal approval is gold for a film or TV adaptation",
    "There are a few things that signal the beginning of summer for Australians",
    "While they appear like regular glasses at first glance",
    "Waves of new and exciting technology has flooded the market this year",
    "The engagement is only the next step of the pair's love journey",
    "captain Pat Cummins is not having the influence he primarily needs to have",
    "Labor's popularity has hit rock bottom",
]
MASHED_BANNED = [
    "One second left in sixth Anthony Joshua watches from ringside in Dubai Cameron beats",
    "Starc Renshaw has missed out with a hamstring injury Australian opener Matt Renshaw",
    "Killing of Hezbollah's military commander Israel has launched a wave of airstrikes",
    "Lifted Mauricio Pochettino's team off the bottom",
    "2-0 home victory to Nottingham Forest",
]
ROLE_BANNED = [
    "Pat Cummins, Mitch Swepson Captain",
    "Temba Bavuma, Only captain",
    "Gadi Eisenkot, prime minister",
    "Dustin Poirier, Legendary UFC star",
    "Nathan Cleary, Penrith champion",
    "Benjamin Netanyahu, former Prime Minister",
]
JUNK_BANNED = [
    "Place for dangerous winds",
    "Sydney are closed or flooded in wild Christmas weather",
    "Israeli military strike",
    "Heartfelt social media post",
    "Fire took five fire crews to battle blazed through a home",
    "related to his 2019",
    "pledged firm action against those",
    "prevent 40",
]
GOOD_FACTS = [
    "A man has been arrested after a 65-year-old man was allegedly stabbed in the chest with a spear gun",
    "Police are continuing a search for a missing kayaker at Kangaroo Lake in northern Victoria, with authorities holding grave concerns for the 24-year-old man’s safety",
    "The bodies of three children have been located in the search for a boat overdue from waters near Bicheno, with police continuing its major air and sea search for two adult men",
]

# Round 18: the 9 cards that gained the missing outlet via a shared News Corp/Nine slug.
BACKFILL_CARDS = {
    "s_5320d972f4a0": {"herald-sun", "mercury", "the-west-australian", "advertiser"},
    "s_cfcaf3402220": {"advertiser", "herald-sun", "mercury"},
    "s_43aafcf8ae7d": {"herald-sun", "courier-mail"},
    "s_79d982e3e280": {"mercury", "herald-sun"},
    "s_5d5c52229d57": {"the-australian", "daily-telegraph", "advertiser"},
    "s_cb7d3a6bae09": {"advertiser", "mercury", "courier-mail"},
    "s_3699eba6bffd": {"herald-sun", "the-australian", "the-west-australian", "advertiser", "courier-mail"},
    "s_774de33b7493": {"mercury", "the-australian", "the-west-australian", "courier-mail", "advertiser", "daily-telegraph", "herald-sun"},
}


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r18", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_data():
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        payload = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(payload.get("stories") or [])
    return index, {str(story.get("id")): story for story in stories}


def main() -> int:
    c = load_collector()
    index, stories = load_data()
    quality = index.get("quality") or {}
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    # Shape / readability rule is not loosened.
    for item in MASHED_BANNED + ROLE_BANNED + JUNK_BANNED:
        check("Round 17 readability rejects " + item[:42], not c._fact_is_round17_detail(item, set(), ""), item)
    for item in OPINION_BANNED:
        check("opinion rejected " + item[:38], not c._fact_is_round17_detail(item, set(), ""), item)
    for item in GOOD_FACTS:
        check("clean factual sentence accepted " + item[:38], c._fact_is_round17_detail(item, set(), ""), item)

    # Hand-check and About numbers.
    hand = json.loads(HAND.read_text(encoding="utf-8"))
    hand_ids = {card["id"] for card in hand["cards"]}
    current_cards = {
        sid for sid, story in stories.items()
        if int(story.get("outletCount") or 0) > 1 and not story.get("sameOwnerCopy")
    }
    check("hand-check covers all 110 raw multi-outlet cards", hand_ids == current_cards and len(hand_ids) == 110, f"hand={len(hand_ids)} current={len(current_cards)}")
    check("index rawMultiOutletCards is 110", int(quality.get("rawMultiOutletCards") or 0) == 110, str(quality.get("rawMultiOutletCards")))
    check("index multiOutletCards is clean count 106", int(quality.get("cleanMultiOutletCards") or 0) == 106 and int(quality.get("multiOutletCards") or 0) == 106, f"{quality.get('cleanMultiOutletCards')}/{quality.get('multiOutletCards')}")
    check("index storiesWithTwoSharedDetails matches live hand-check for Round 20 strict facts", int(quality.get("storiesWithTwoSharedDetails") or 0) == sum(1 for story in stories.values() if int(story.get("outletCount") or 0) > 1 and not story.get("sameOwnerCopy") and not story.get("nonNews") and len(story.get("sharedFacts") or []) >= 2), str(quality.get("storiesWithTwoSharedDetails")))
    check("index keeps four separate Round 22 shared-detail numbers that sum to 106",
          int(quality.get("storiesWithTwoSharedDetails") or 0) == 30
          and int(quality.get("storiesWithOneSharedPlusOutletDetail") or 0) == 9
          and int(quality.get("storiesWithOneSharedDetailOnly") or 0) == 41
          and int(quality.get("storiesWithNoSharedDetail") or 0) == 26
          and sum(int(quality.get(k) or 0) for k in ("storiesWithTwoSharedDetails", "storiesWithOneSharedPlusOutletDetail", "storiesWithOneSharedDetailOnly", "storiesWithNoSharedDetail")) == 106
          and "storiesWithTwoRealDetails" not in quality,
          f"{quality.get('storiesWithTwoSharedDetails')}/{quality.get('storiesWithOneSharedPlusOutletDetail')}/{quality.get('storiesWithOneSharedDetailOnly')}/{quality.get('storiesWithNoSharedDetail')}")
    check("About row count matches round20 shared-detail hand-check", int(quality.get("storiesWithTwoSharedDetails") or 0) == sum(1 for card in hand.get("cards") or [] if len(card.get("expected_facts") or []) >= 2))
    check("titleDuplicateGroups stays within known snapshot allowance 1", int(quality.get("titleDuplicateGroups") or 0) <= 1)
    check("duplicateLinks is 0", int(quality.get("duplicateLinks") or 0) == 0)
    check("story count is 1378", int(index.get("storyCount") or 0) == 1378, str(index.get("storyCount")))
    for card in hand["cards"]:
        story = stories.get(card["id"])
        check("hand card exists " + card["id"], story is not None)
        if story:
            check("hand facts match " + card["id"], list(story.get("sharedFacts") or []) == list(card.get("expected_facts") or []), f"data={story.get('sharedFacts')} hand={card.get('expected_facts')}")

    # Rule A / live pages.
    for title in [
        "World news live blog: truce under threat",
        "Cyber attacks live: PM's shutdown",
        "Finance, cybersecurity live: Iran fury",
        "Manchester United v Nottingham Forest buildup, Palace host Arsenal – matchday live",
        "Video highlights: match action",
    ]:
        check("live-page rule catches " + title[:38], c._round18_is_live_page({"title": title, "section": "News", "link": "https://example.com/x"}))
    live_titles = ("live blog", "live coverage", "rolling coverage", "buildup", "matchday live", "video highlights")
    for story in stories.values():
        titles = [str(story.get("headline") or "")] + [str(o.get("headline") or "") for o in story.get("outlets", [])]
        has_live = any(any(marker in t.lower() for marker in live_titles) for t in titles)
        if has_live and len(story.get("outlets", [])) > 1 and not story.get("sameOwnerCopy"):
            check("no live page joins multi-outlet card " + str(story.get("id")), False, titles[0])
        nonsport_live = any((" live:" in t.lower()) for t in titles) and str(story.get("section") or "").lower() != "sport"
        if nonsport_live and len(story.get("outlets", [])) > 1 and not story.get("sameOwnerCopy"):
            check("no news live blog joins multi-outlet card " + str(story.get("id")), False, titles[0])
    live_story = stories.get("s_697c354649a5") or {}
    cameroon = stories.get("s_6ad4373bcadf") or {}
    check("world live blog is same-owner copy", bool(live_story.get("sameOwnerCopy")) and "live blog" in str(live_story.get("headline") or "").lower())
    check("Cameroon stories are their own card without live blog", len(cameroon.get("outlets") or []) >= 4 and all("live" not in str(o.get("headline") or "").lower() for o in cameroon.get("outlets") or []))
    cyber_live = stories.get("s_ec645a4ee5c2") or {}
    check("cyber live blog is same-owner copy and split from non-live", bool(cyber_live.get("sameOwnerCopy")) and "live" in str(cyber_live.get("headline") or "").lower())
    check("cyber non-live event card is separate", "s_5d55d431628a" in stories and "\n" not in str((stories.get("s_5d55d431628a") or {}).get("headline") or "") and not (stories.get("s_5d55d431628a") or {}).get("sameOwnerCopy"))

    # Rule B / five wrong-merge cases and synthetic conflicts.
    by_id = stories
    check("Charles and Kate speeches split", "s_3cabdd3b008b" in by_id and "s_9d4757830dff" in by_id and by_id["s_3cabdd3b008b"]["id"] != by_id["s_9d4757830dff"]["id"])
    combined_bunnings = [sid for sid, story in by_id.items() if "bunnings" in str(story.get("headline") or "").lower() and "electrolux" in str(story.get("headline") or "").lower() and not story.get("sameOwnerCopy")]
    bunnings_cyber = by_id.get("s_777f8c5773f4") or {}
    check("Bunnings and Electrolux split",
          not combined_bunnings
          and "guardian-au" in {o["outlet"] for o in bunnings_cyber.get("outlets") or []}
          and "the-australian" in {o["outlet"] for o in bunnings_cyber.get("outlets") or []}
          and "electrolux" not in str(bunnings_cyber.get("headline") or "").lower())
    rash = by_id.get("s_6de5cdaacd12") or {}
    check("Rashford card excludes buildup/matchday live page", "s_9611ec9e3662" in by_id and "s_31a0af5c27b3" in by_id and all("buildup" not in str(o.get("headline") or "").lower() and "palace host arsenal" not in str(o.get("headline") or "").lower() for o in rash.get("outlets") or []))
    check("missing-merge pair escaped via exact title is joined", "s_eaec47d61848" in by_id and len(by_id["s_eaec47d61848"]["outlets"]) == 2)
    check("Rule B company conflict fires", bool(c._round18_event_conflict({"title": "Bunnings warns customers"}, {"title": "Electrolux hack leaks cards"})))
    check("Rule B speech conflict fires", bool(c._round18_event_conflict({"title": "King Charles records Christmas broadcast", "section": "Culture"}, {"title": "Kate says connection in Christmas message", "section": "Culture"})))
    check("Rule B match conflict fires", bool(c._round18_event_conflict({"title": "Liverpool beat Hull", "section": "Sport"}, {"title": "Arsenal beat Leeds", "section": "Sport"})))

    # Missed merges (s_dc644 follows Rule A and stays single).
    merged_ids = [
        "s_c845418a238f", "s_a4d03225dc54", "s_eaec47d61848", "s_725d5de6249c",
        "s_43aafcf8ae7d", "s_784d616d4cd2", "s_003542e5f19c", "s_f032449133ae",
        "s_1dbb17058bec", "s_547f1b46308c", "s_827d3facdd46", "s_93fc2a8e5bed",
    ]
    for sid in merged_ids:
        check("missed merge is one card " + sid, sid in by_id and len(by_id[sid].get("outlets") or []) >= 2)
    check("finance live not merged (Rule A)", "s_dc644d6604f7" in by_id and "s_1035e73495de" in by_id and by_id["s_dc644d6604f7"]["id"] != by_id["s_1035e73495de"]["id"] and len(by_id["s_dc644d6604f7"]["outlets"]) == 1)
    # Rule C backfill list.
    for sid, expected in BACKFILL_CARDS.items():
        story = by_id.get(sid) or {}
        outlets = {o.get("outlet") for o in story.get("outlets") or []}
        check("backfill card has missing outlet " + sid, expected <= outlets, f"{sorted(outlets)} expected {sorted(expected)}")
    check("shared slug rule finds News Corp slug", c._round18_shared_slug({"link": "https://x.com.au/news-story/abcdef1234567890"}, {"link": "https://y.com.au/news-story/abcdef1234567890"}) == "news:abcdef1234567890")
    check("shared slug rule finds Nine slug", c._round18_shared_slug({"link": "https://www.smh.com.au/x-20261227-p61ouu.html"}, {"link": "https://www.theage.com.au/y-20261227-p61ouu.html"}) == "nine:61ouu")

    # Fact faults.
    banned_substrings = [
        "actually great", "spin doctor", "seal approval", "there are a few things", "at first glance",
        "waves of new and exciting", "only the next step", "not having the influence", "hit rock bottom",
    ]
    for sid, story in stories.items():
        facts = list(story.get("sharedFacts") or [])
        for fact in facts:
            low = str(fact).lower()
            check("no opinion fact " + sid, not any(x in low for x in banned_substrings), str(fact))
            check("every fact passes Round 17 rule " + sid, c._fact_is_round17_detail(str(fact), set(), ""), str(fact))
    old_engagement = [sid for sid, story in by_id.items() if any("only the next step of the pair" in str(f).lower() for f in (story.get("sharedFacts") or []))]
    check("old engagement opinion fact is gone", not old_engagement, str(old_engagement))
    kayaker = by_id.get("s_85c49d0c5536") or {}
    kayaker_facts = list(kayaker.get("sharedFacts") or [])
    kayaker_detail = str((kayaker.get("detail") or {}).get("text") or "")
    check("kayaker card drops feared-dead stage and uses current death fact/detail", all("feared dead" not in f.lower() and "search" not in f.lower() for f in kayaker_facts) and any("died" in f.lower() or "dead" in f.lower() for f in kayaker_facts) and ("dead" in kayaker_detail.lower() or "loses life" in kayaker_detail.lower() or "died" in kayaker_detail.lower()), f"facts={kayaker_facts} detail={kayaker_detail}")
    fire = by_id.get("s_765100dc1ab3") or {}
    fire_facts = list(fire.get("sharedFacts") or [])
    fire_detail = str((fire.get("detail") or {}).get("text") or "")
    check("fire card drops they-were-pulled fact and keeps current woman-dead fact", all("they were pulled" not in f.lower() for f in fire_facts) and any("woman has died" in f.lower() or "elderly woman has died" in f.lower() for f in fire_facts), f"facts={fire_facts} detail={fire_detail}")
    boland_facts = list((by_id.get("s_05f4c9819910") or {}).get("sharedFacts") or [])
    check("Boland/Carey card has fact with headline subject and action", any("boland" in f.lower() and re.search(r"\b(?:breathed|strikes|brings?|bring|catch|catches|praised)\b", f, re.I) for f in boland_facts), str(boland_facts))
    for sid in ["s_f3e9db0b5437", "s_003542e5f19c", "s_93fc2a8e5bed", "s_c6d042620744"]:
        check("recovered facts " + sid, len((by_id.get(sid) or {}).get("sharedFacts") or []) >= 1, str((by_id.get(sid) or {}).get("sharedFacts")))
    for sid in ["s_7868f877844e"]:
        check("Round 20 fault card keeps no rejected two-event/opinion fact " + sid, len((by_id.get(sid) or {}).get("sharedFacts") or []) == 0, str((by_id.get(sid) or {}).get("sharedFacts")))
    check("Round 19 restatement card has no facts s_801083bad381", not ((by_id.get("s_801083bad381") or {}).get("sharedFacts") or []), str((by_id.get("s_801083bad381") or {}).get("sharedFacts")))

    # UI / About hooks.
    app_text = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
    about_text = (ROOT / "docs" / "about.html").read_text(encoding="utf-8")
    check("single-fact UI says One detail in common and renders the fact", "One detail in common" in app_text and "facts.length === 1" in app_text and "facts.map" in app_text)
    check("About loads cache-busted runs.js round 23", "runs.js?v=round24" in about_text)

    if failures:
        print(f"Round 18 fact quality gate FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:40]:
            print(" -", item)
        return 1
    print(f"Round 18/19 fact quality gate PASS: {checks} checks; 110 raw hand-checked cards; {hand.get('hand_checked_cards_with_two_or_more_facts')} of 81 clean cards with 2+ clean shared facts; {hand.get('hand_checked_cards_with_any_fact')} with any clean shared fact")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
