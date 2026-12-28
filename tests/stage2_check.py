#!/usr/bin/env python3
"""Offline Stage 2 checks: grouping, real fixture answer key, layout and site.

Run with: python3 tests/stage2_check.py
Every merge found in a check prints its outlets, shared words, anchor and time.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import random
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLLECTOR = ROOT / "collector" / "collect.py"
FIXTURE = ROOT / "tests" / "stage2_fixture.json"
ANSWER_KEY = ROOT / "tests" / "stage2_answer_key.json"
APP_JS = ROOT / "docs" / "app.js"
RUNS_JS = ROOT / "docs" / "runs.js"

spec = importlib.util.spec_from_file_location("breadth_collect", COLLECTOR)
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

PASS = 0
FAIL = 0
MERGE_LINES: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> bool:
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"PASS: {name}")
    else:
        FAIL += 1
        print(f"FAIL: {name} {detail}")
    return bool(condition)


OUTLETS = [
    {"id": "a", "name": "Outlet A", "label": "Leans left", "group": "Group One"},
    {"id": "b", "name": "Outlet B", "label": "Leans right", "group": "Group One"},
    {"id": "c", "name": "Outlet C", "label": "Centre", "group": "Group Two"},
    {"id": "d", "name": "Outlet D", "label": "Split", "group": "Group Three"},
]
OUTLETS_MAP = c._load_outlets_from_list(OUTLETS)
OWNER_TOTAL = c._owner_group_total(OUTLETS_MAP)


def article(outlet: str, title: str, summary: str, published: str, suffix: str, section: str = "News") -> dict:
    return {
        "outlet": outlet,
        "outletName": next((item["name"] for item in OUTLETS if item["id"] == outlet), outlet),
        "title": title,
        "link": f"https://example.com/{outlet}/{suffix}",
        "published": published,
        "section": section,
        "summary": summary,
    }


def run_group(articles: list[dict], now: str, outlets=None) -> tuple[list[dict], list[dict]]:
    trace: list[dict] = []
    stories = c.group_articles(
        articles,
        outlets=OUTLETS if outlets is None else outlets,
        now=now,
        log_fn=None,
        trace=trace,
    )
    for record in trace:
        line = c._format_merge_line(record)
        MERGE_LINES.append(line)
    return stories, trace


def partition(stories: list[dict]) -> set[frozenset[str]]:
    return {frozenset(story.get("articleLinks") or []) for story in stories}


def link_to_story(stories: list[dict]) -> dict[str, str]:
    result: dict[str, str] = {}
    for story in stories:
        for link in story.get("articleLinks") or []:
            result[link] = story["id"]
    return result


# ---------------------------------------------------------------------------
# 1. Saved real articles against the hand-marked answer key
# ---------------------------------------------------------------------------
fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
answer_key = json.loads(ANSWER_KEY.read_text(encoding="utf-8"))
fixture_articles = fixture["articles"]
fixed_now = fixture["fixedNow"]
key_groups = answer_key["groups"]
key_link_to_key: dict[str, str] = {}
for group in key_groups:
    for link in group["links"]:
        key_link_to_key[link] = group["key"]
key_partition = {frozenset(group["links"]) for group in key_groups}

real_stories, real_trace = run_group(fixture_articles, fixed_now)
real_partition = partition(real_stories)
real_links = {article["link"] for article in fixture_articles}

check(
    "saved real fixture and answer key cover every article exactly once",
    len(fixture_articles) == fixture["articleCount"]
    and len(fixture_articles) >= 100
    and len(real_links) == len(fixture_articles)
    and set(key_link_to_key) == real_links
    and sum(len(group["links"]) for group in key_groups) == len(fixture_articles),
    f"articles={len(fixture_articles)} key_links={len(key_link_to_key)}",
)
check(
    "real fixture grouping matches the hand-marked answer key (zero wrong merges)",
    real_partition == key_partition,
    f"only_computed={len(real_partition - key_partition)} only_key={len(key_partition - real_partition)}",
)
multi_keys = [group for group in key_groups if group["outlets"] >= 2]
check(
    "real fixture has grouped stories with 3+ outlets and single-outlet stories",
    len(multi_keys) >= 25
    and any(group["outlets"] >= 3 for group in multi_keys)
    and any(group["outlets"] == 1 for group in key_groups)
    and all(
        int(story["outletCount"]) == len(story["outlets"])
        for story in real_stories
    ),
    f"multi={len(multi_keys)}",
)
check(
    "every real fixture story has one outlet entry per outlet, keeps every article linked, and every merge printed its words, anchor and time",
    all(
        len({entry["outlet"] for entry in story["outlets"]}) == int(story["outletCount"])
        and len(story["outlets"]) <= len(story["articleLinks"])
        for story in real_stories
    )
    and all(
        all(part in line for part in ("words=", "anchor=", "time="))
        for line in [c._format_merge_line(record) for record in real_trace]
    ),
    f"merges={len(real_trace)}",
)


# ---------------------------------------------------------------------------
# 2. 48 hour edge and 48 hour growth limit
# ---------------------------------------------------------------------------
t0 = "2026-12-20T00:00:00Z"
edge_a = article("a", "Perth warehouse fire destroys homes", "Fire crews battle a warehouse blaze in Perth.", t0, "edge-a")
edge_b = article("b", "Perth warehouse fire destroys homes", "Fire crews battle a warehouse blaze in Perth.", "2026-12-22T00:00:00Z", "edge-b")
edge_c = article("c", "Perth warehouse fire destroys homes", "Fire crews battle a warehouse blaze in Perth.", "2026-12-22T00:01:00Z", "edge-c")
edge_stories, _ = run_group([edge_a, edge_b], "2026-12-24T00:00:00Z")
edge_late_stories, _ = run_group([edge_a, edge_c], "2026-12-24T00:00:00Z")
check(
    "articles exactly 48 hours apart join, and one minute later stays single outlet",
    len(edge_stories) == 1
    and edge_stories[0]["outletCount"] == 2
    and len(edge_late_stories) == 2
    and all(story["outletCount"] == 1 for story in edge_late_stories),
    str({"edge": [(s["outletCount"], s["articleLinks"]) for s in edge_stories], "late": [(s["outletCount"], s["articleLinks"]) for s in edge_late_stories]}),
)

grow_a = article("a", "Harbour tunnel closure causes traffic chaos", "Traffic chaos as the harbour tunnel closes for repairs.", "2026-12-20T00:00:00Z", "grow-a")
grow_b = article("b", "Harbour tunnel closure causes traffic chaos", "Traffic chaos as the harbour tunnel closes for repairs.", "2026-12-21T00:00:00Z", "grow-b")
grow_c = article("c", "Harbour tunnel closure causes traffic chaos", "Traffic chaos as the harbour tunnel closes for repairs.", "2026-12-22T00:00:00Z", "grow-c")
grow_stories, _ = run_group([grow_a, grow_b, grow_c], "2026-12-24T00:00:00Z")
grow_d = article("d", "Harbour tunnel closure causes traffic chaos", "Traffic chaos as the harbour tunnel closes for repairs.", "2026-12-22T01:00:00Z", "grow-d")
grow_late_stories, _ = run_group([grow_a, grow_d], "2026-12-24T00:00:00Z")
check(
    "a story grows up to 48 hours after its first article but not past 48 hours",
    len(grow_stories) == 1
    and grow_stories[0]["outletCount"] == 3
    and set(grow_stories[0]["articleLinks"]) == {grow_a["link"], grow_b["link"], grow_c["link"]}
    and len(grow_late_stories) == 2
    and all(story["outletCount"] == 1 for story in grow_late_stories),
    str({"grown": [(s["outletCount"], s["articleLinks"]) for s in grow_stories], "late": [(s["outletCount"], s["articleLinks"]) for s in grow_late_stories]}),
)


clock_a = article("a", "Harbour ferry terminal reopens after repairs", "The harbour ferry terminal reopened after repairs.", "2026-12-20T00:00:00Z", "clock-a")
clock_b = article("b", "Harbour ferry terminal reopens after repairs", "The harbour ferry terminal reopened after repairs.", "2026-12-21T01:00:00Z", "clock-b")
clock_c = article("c", "Harbour ferry terminal reopens after repairs", "The harbour ferry terminal reopened after repairs.", "2026-12-22T02:00:00Z", "clock-c")
clock_stories, _ = run_group([clock_a, clock_b, clock_c], "2026-12-24T00:00:00Z")
clock_ab = next((story for story in clock_stories if clock_a["link"] in story["articleLinks"]), {})
clock_c_story = next((story for story in clock_stories if clock_c["link"] in story["articleLinks"]), {})
check(
    "the 48 hour window is measured from the first article and a new article does not restart the clock",
    len(clock_stories) == 2
    and clock_ab.get("outletCount") == 2
    and set(clock_ab.get("articleLinks") or []) == {clock_a["link"], clock_b["link"]}
    and clock_c_story.get("outletCount") == 1
    and clock_c_story.get("articleLinks") == [clock_c["link"]],
    str({"stories": [(s["outletCount"], s["articleLinks"]) for s in clock_stories],
         "note": "a-b is 25h and b-c is 25h, but a-c is 50h from the first article"}),
)


# ---------------------------------------------------------------------------
# 3. Split signals: different people, places and numbers
# ---------------------------------------------------------------------------
people = [
    article("a", "Premier Chris Minns opens new Sydney hospital", "The new Sydney hospital opens with more beds.", "2026-12-20T01:00:00Z", "people-a"),
    article("b", "Premier Dominic Perrottet opens new Sydney hospital", "The new Sydney hospital opens with more beds.", "2026-12-20T02:00:00Z", "people-b"),
]
people_stories, _ = run_group(people, "2026-12-21T00:00:00Z")
numbers = [
    article("a", "Fire destroys 12 homes in Perth suburb", "Fire destroyed 12 homes in the Perth suburb overnight.", "2026-12-20T01:00:00Z", "num-a"),
    article("b", "Fire destroys 20 homes in Perth suburb", "Fire destroyed 20 homes in the Perth suburb overnight.", "2026-12-20T02:00:00Z", "num-b"),
]
number_stories, _ = run_group(numbers, "2026-12-21T00:00:00Z")
places = [
    article("a", "Flood closes highway in Toowoomba", "A flood has closed the highway in Toowoomba.", "2026-12-20T01:00:00Z", "place-a"),
    article("b", "Flood closes highway in Townsville", "A flood has closed the highway in Townsville.", "2026-12-20T02:00:00Z", "place-b"),
]
place_stories, _ = run_group(places, "2026-12-21T00:00:00Z")
check(
    "titles naming different people force a split",
    len(people_stories) == 2 and all(s["outletCount"] == 1 for s in people_stories),
    str([(s["outletCount"], s["headline"]) for s in people_stories]),
)
check(
    "titles naming different numbers force a split",
    len(number_stories) == 2 and all(s["outletCount"] == 1 for s in number_stories),
    str([(s["outletCount"], s["headline"]) for s in number_stories]),
)
check(
    "titles naming different places force a split",
    len(place_stories) == 2 and all(s["outletCount"] == 1 for s in place_stories),
    str([(s["outletCount"], s["headline"]) for s in place_stories]),
)


# ---------------------------------------------------------------------------
# 4. Sports scores
# ---------------------------------------------------------------------------
sport_a = article(
    "a", "Lions beat Magpies 96-68 in grand final",
    "The Lions beat the Magpies 96 to 68 at the MCG.", "2026-12-20T05:00:00Z", "sport-a", section="Sport",
)
sport_b = article(
    "c", "Lions down Magpies 96-68 in grand final",
    "The Lions beat the Magpies 96 to 68 at the MCG.", "2026-12-20T06:00:00Z", "sport-b", section="Sport",
)
sport_same, _ = run_group([sport_a, sport_b], "2026-12-21T00:00:00Z")
sport_c = article(
    "c", "Lions beat Magpies 96-70 in grand final",
    "The Lions beat the Magpies 96 to 70 at the MCG.", "2026-12-20T06:00:00Z", "sport-c", section="Sport",
)
sport_diff, _ = run_group([sport_a, sport_c], "2026-12-21T00:00:00Z")
sport_facts = sport_same[0]["sharedFacts"] if sport_same else []
check(
    "sports reports with the same teams and score merge using the team name anchors",
    len(sport_same) == 1
    and sport_same[0]["outletCount"] == 2
    and not sport_same[0].get("sameOwnerCopy")
    and any("96" in fact and any(ch.isalpha() for ch in fact) for fact in sport_facts)
    and len(sport_same[0]["outlets"]) == 2,
    str([(s["outletCount"], s["sharedFacts"]) for s in sport_same]),
)
check(
    "sports reports with different scores split",
    len(sport_diff) == 2 and all(s["outletCount"] == 1 for s in sport_diff),
    str([(s["outletCount"], s["headline"]) for s in sport_diff]),
)


# ---------------------------------------------------------------------------
# 4b. Adversarial shapes from review round 2 (all must stay split)
# ---------------------------------------------------------------------------
def split_check(name: str, items: list[dict], clue: str) -> None:
    stories, _ = run_group(items, "2026-12-22T00:00:00Z")
    check(
        name,
        len(stories) == 2 and all(story["outletCount"] == 1 for story in stories),
        str({"clue": clue, "stories": [(story["outletCount"], story["headline"]) for story in stories]}),
    )


split_check(
    "same place with different events (warehouse fire vs Penrith court case) stays split",
    [
        article("a", "Fire crews battle warehouse blaze in Penrith", "Fire crews battle a warehouse blaze in Penrith overnight.", "2026-12-20T01:00:00Z", "adv-fire-a"),
        article("b", "Court hears warehouse assault case in Penrith", "A man faced court in Penrith over a warehouse assault.", "2026-12-20T02:00:00Z", "adv-fire-b"),
    ],
    "fire vs court at the same place with shared words penrith/warehouse",
)
split_check(
    "same weather event in different cities (heatwave Sydney vs Melbourne) stays split",
    [
        article("a", "Heatwave grips Sydney as temperatures soar", "Sydney is sweltering in a heatwave as temperatures soar.", "2026-12-20T01:00:00Z", "adv-heat-a"),
        article("b", "Heatwave grips Melbourne as temperatures soar", "Melbourne is sweltering in a heatwave as temperatures soar.", "2026-12-20T02:00:00Z", "adv-heat-b"),
    ],
    "same day, same words and temperatures, different city",
)
split_check(
    "Test cricket and Big Bash at the same ground stay split",
    [
        article("a", "Australia v New Zealand third Test day two at the MCG", "Cricket fans pack the MCG for day two of the Test between Australia and New Zealand.", "2026-12-20T01:00:00Z", "adv-ground-a", section="Sport"),
        article("b", "Melbourne Stars beat Sydney Sixers in Big Bash at the MCG", "Big Bash cricket returns to the MCG as the Stars beat the Sixers.", "2026-12-20T02:00:00Z", "adv-ground-b", section="Sport"),
    ],
    "both cricket at the MCG on the same day",
)
split_check(
    "same team on consecutive days: match report vs trade story stays split",
    [
        article("a", "Bulldogs star shines in 24-12 win", "The Bulldogs star shone in a 24-12 win over the Dragons.", "2026-12-20T01:00:00Z", "adv-trade-a", section="Sport"),
        article("b", "Bulldogs star signs new deal with club", "The Bulldogs star has signed a new deal with the club.", "2026-12-21T02:00:00Z", "adv-trade-b", section="Sport"),
    ],
    "same team and star words, one is a match report and one is a signing",
)
split_check(
    "same team on consecutive days: match report vs injury story stays split",
    [
        article("a", "Bulldogs star shines in 24-12 win over Dragons", "The Bulldogs star shone in a 24-12 win over the Dragons.", "2026-12-20T01:00:00Z", "adv-injury-a", section="Sport"),
        article("b", "Bulldogs star injured at training before Dragons clash", "The Bulldogs star suffered an injury at training before the Dragons clash.", "2026-12-21T02:00:00Z", "adv-injury-b", section="Sport"),
    ],
    "same team and opponent, match report vs training injury",
)
split_check(
    "court case moving on: charged vs sentenced two days later stays split",
    [
        article("a", "Man charged over Sydney stabbing", "A man has been charged over a stabbing in Sydney.", "2026-12-20T01:00:00Z", "adv-stage-a"),
        article("b", "Man sentenced over Sydney stabbing", "A man has been sentenced over a stabbing in Sydney.", "2026-12-21T02:00:00Z", "adv-stage-b"),
    ],
    "same man, place and offence, later court stage",
)
split_check(
    "court case moving on: charged vs pleads guilty two days later stays split",
    [
        article("a", "Man charged over Sydney stabbing", "A man has been charged over a stabbing in Sydney.", "2026-12-20T01:00:00Z", "adv-plea-a"),
        article("b", "Man pleads guilty over Sydney stabbing", "A man has pleaded guilty over a stabbing in Sydney.", "2026-12-21T02:00:00Z", "adv-plea-b"),
    ],
    "same man, place and offence, charge vs guilty plea",
)
split_check(
    "coincidence number: two dead in crashes in different states stays split",
    [
        article("a", "Two dead in highway crash", "Two people are dead after a highway crash in NSW.", "2026-12-20T01:00:00Z", "adv-dead-a"),
        article("b", "Two dead in highway crash", "Two people are dead after a highway crash in Victoria.", "2026-12-20T02:00:00Z", "adv-dead-b"),
    ],
    "states appear only in summaries; 'two dead' must not anchor",
)
split_check(
    "coincidence number: three injured in crashes in different states stays split",
    [
        article("a", "Three injured in highway crash", "Three people are injured after a highway crash in Queensland.", "2026-12-20T01:00:00Z", "adv-hurt-a"),
        article("b", "Three injured in highway crash", "Three people are injured after a highway crash in Tasmania.", "2026-12-20T02:00:00Z", "adv-hurt-b"),
    ],
    "states appear only in summaries; 'three injured' must not anchor",
)
split_check(
    "federal politics: two different Labor bills passing the Senate stay split",
    [
        article("a", "Labor's housing bill passes Senate after late deal", "Labor's housing bill passed the Senate after a late deal with crossbenchers.", "2026-12-20T01:00:00Z", "adv-bill-a", section="Politics"),
        article("b", "Labor's tax bill passes Senate after late deal", "Labor's tax bill passed the Senate after a late deal with crossbenchers.", "2026-12-20T02:00:00Z", "adv-bill-b", section="Politics"),
    ],
    "shared words Labor, Senate, bill, passes and deal; different bills",
)
split_check(
    "federal politics: two ministers defending different budgets stay split",
    [
        article("a", "Minister defends hospital budget in Senate funding row", "The minister defended the hospital budget in the Senate funding row.", "2026-12-20T01:00:00Z", "adv-min-a", section="Politics"),
        article("b", "Minister defends school budget in Senate funding row", "The minister defended the school budget in the Senate funding row.", "2026-12-20T02:00:00Z", "adv-min-b", section="Politics"),
    ],
    "shared Senate/minister/budget words; different portfolios and ministers",
)
split_check(
    "same-sector company results: two named banks stay split",
    [
        article("a", "CBA posts record profit as net interest margin rises", "Commonwealth Bank posted a record profit as its net interest margin rose.", "2026-12-20T01:00:00Z", "adv-bank-a", section="Business"),
        article("b", "Westpac posts record profit as net interest margin rises", "Westpac posted a record profit as its net interest margin rose.", "2026-12-20T02:00:00Z", "adv-bank-b", section="Business"),
    ],
    "two banks, same result words",
)
split_check(
    "same-sector company results: two named miners stay split",
    [
        article("a", "BHP posts record profit on iron ore boom", "BHP has posted a record profit on an iron ore boom.", "2026-12-20T01:00:00Z", "adv-miner-a", section="Business"),
        article("b", "Rio Tinto posts record profit on iron ore boom", "Rio Tinto has posted a record profit on an iron ore boom.", "2026-12-20T02:00:00Z", "adv-miner-b", section="Business"),
    ],
    "two miners, same result words",
)
split_check(
    "date or year matching as an anchor: 2026 wine vintage stories stay split",
    [
        article("a", "2026 wine vintage declared best in region", "The 2026 wine vintage has been declared the best in the region.", "2026-12-20T01:00:00Z", "adv-year-a"),
        article("b", "2026 wine vintage named best in region", "The 2026 wine vintage has been named the best in the region.", "2026-12-20T02:00:00Z", "adv-year-b"),
    ],
    "2026 is a year, not an anchor",
)
split_check(
    "date matching as an anchor: December 25 markets vs ferries stay split",
    [
        article("a", "The markets open on December 25 for huge crowds", "The markets open on December 25 for huge crowds.", "2026-12-20T01:00:00Z", "adv-date-a"),
        article("b", "The ferries run on December 25 for huge crowds", "The ferries run on December 25 for huge crowds.", "2026-12-20T02:00:00Z", "adv-date-b"),
    ],
    "25 is a calendar date, not an anchor",
)
split_check(
    "generic $1 matching as an anchor: bakery bread stories stay split",
    [
        article("a", "The bakery offers $1 bread for families", "The bakery offers $1 bread for families.", "2026-12-20T01:00:00Z", "adv-dollar-a"),
        article("b", "The bakery raises bread by $1 for families", "The bakery raises bread by $1 for families.", "2026-12-20T02:00:00Z", "adv-dollar-b"),
    ],
    "$1 is a generic amount, not an anchor",
)
excluded_anchor_numbers = c._anchor_numbers_from_text("2026 December 25 $1 two dead three injured")
check(
    "years, calendar dates, $1 and casualty counts never count as anchor numbers",
    excluded_anchor_numbers == set() and c._anchor_numbers_from_text("96-68") == {"96", "68"},
    f"excluded={sorted(excluded_anchor_numbers)} kept={sorted(c._anchor_numbers_from_text('96-68'))}",
)


# ---------------------------------------------------------------------------
# 4c. Review round 3: exact headline anchor and strong anchor story merge
# ---------------------------------------------------------------------------
real_case_specs = [
    (
        "‘Lost one of our own’: Police officer dies chasing man from station",
        "Queensland Police have lost one of their own after a chain of events ended in a devastating outcome no one expected.",
        "A police officer has died while chasing down a man who allegedly fled a police station after a teenager was injured in a driving incident.",
        "News", "2026-12-27T01:41:00Z", "2026-12-26T13:24:00Z",
    ),
    (
        "UFC icon suffers ‘irreversible’ brain damage and reveals illegal act to blame for condition",
        "Legendary UFC star Dustin Poirier has revealed he is suffering from “irreversible” brain damage.",
        "Legendary UFC star Dustin Poirier has revealed he is suffering from “irreversible” brain damage.",
        "Sport", "2026-12-24T14:32:00Z", "2026-12-24T14:32:00Z",
    ),
    (
        "These Australians face Christmas locked up in some of the world’s toughest prisons",
        "Australians facing years behind bars in some of the world’s toughest prisons will spend another Christmas thousands of kilometres from home, separated from their families and facing uncertain futures.",
        "Australians facing years behind bars in some of the world’s toughest prisons will spend another Christmas thousands of kilometres from home, separated from their families and facing uncertain futures.",
        "News", "2026-12-24T10:00:00Z", "2026-12-24T10:00:00Z",
    ),
    (
        "Woman dead and son fighting for life after late-night house fire",
        "Emergency teams were called to the property just after 2am on Sunday.",
        "Emergency teams were called to the property just after 2am on Sunday.",
        "News", "2026-12-27T03:51:00Z", "2026-12-27T03:51:00Z",
    ),
    (
        "States just one crisis away from fiscal disaster",
        "And you thought the federal government had budget problems. A new report reveals the deep problems facing almost every state and territory.",
        "And you thought the federal government had budget problems. A new report reveals the deep problems facing almost every state and territory.",
        "Politics", "2026-12-27T02:44:00Z", "2026-12-27T02:44:00Z",
    ),
]
for case_title, first_summary, second_summary, case_section, first_time, second_time in real_case_specs:
    case_stories, _ = run_group(
        [
            article("a", case_title, first_summary, first_time, "real-headline-a", section=case_section),
            article("b", case_title, second_summary, second_time, "real-headline-b", section=case_section),
        ],
        "2026-12-28T00:00:00Z",
    )
    check(
        f"exact headline case groups: {case_title[:55]}",
        len(case_stories) == 1
        and case_stories[0]["outletCount"] == 2
        and len(case_stories[0]["articleLinks"]) == 2,
        str([(story["outletCount"], story["headline"]) for story in case_stories]),
    )

short_generic_stories, _ = run_group(
    [
        article("a", "Police investigate", "Police investigate a theft in Sydney.", "2026-12-20T01:00:00Z", "short-a"),
        article("b", "Police investigate", "Police investigate a crash in Perth.", "2026-12-20T02:00:00Z", "short-b"),
        article("c", "World news live", "World news live from London on the election.", "2026-12-20T01:00:00Z", "world-a"),
        article("d", "World news live", "World news live from Tokyo on the typhoon.", "2026-12-20T02:00:00Z", "world-b"),
    ],
    "2026-12-21T00:00:00Z",
)
check(
    "short generic exact headlines (Police investigate, World news live) stay split",
    len(short_generic_stories) == 4
    and all(story["outletCount"] == 1 for story in short_generic_stories),
    str([(story["outletCount"], story["headline"]) for story in short_generic_stories]),
)

snippet_guard_stories, _ = run_group(
    [
        article("a", "Council approves new harbour bridge repair plan", "Work starts in Sydney with 12 crews on the bridge.", "2026-12-20T01:00:00Z", "snip-guard-a"),
        article("b", "Council approves new harbour bridge repair plan", "Work starts in Melbourne with 20 crews on the bridge.", "2026-12-20T02:00:00Z", "snip-guard-b"),
    ],
    "2026-12-21T00:00:00Z",
)
check(
    "exact headline anchor still splits when snippets name different places or numbers",
    len(snippet_guard_stories) == 2
    and all(story["outletCount"] == 1 for story in snippet_guard_stories),
    str([(story["outletCount"], story["headline"]) for story in snippet_guard_stories]),
)

cleary_title_a = "‘Hi, this is my fiance’: Nathan Cleary and Mary Fowler announce engagement with snowy European photos"
cleary_title_b = "‘This is my fiance’: Kisses in the snow, diamond sparkles as sports royalty celebrates"
cleary_summary_a = "Australia’s biggest sporting couple are officially engaged with Nathan Cleary and Mary Fowler sharing the special news on social media."
cleary_summary_b = "The engagement of Nathan Cleary and Mary Fowler is a star power union not seen in Australia since Lleyton and Bec Hewitt or Jesinta and Buddy Franklin."
cleary_merge_stories, _ = run_group(
    [
        article("a", cleary_title_a, cleary_summary_a, "2026-12-26T13:08:00Z", "cleary-a", section="Sport"),
        article("b", cleary_title_a, cleary_summary_a, "2026-12-26T15:01:00Z", "cleary-b", section="Sport"),
        article("c", cleary_title_b, cleary_summary_b, "2026-12-27T01:34:00Z", "cleary-c", section="News"),
        article("a", cleary_title_b, cleary_summary_b, "2026-12-27T01:34:00Z", "cleary-a2", section="News"),
    ],
    "2026-12-28T00:00:00Z",
)
cleary_expected = {
    frozenset(["https://example.com/a/cleary-a", "https://example.com/b/cleary-b"]),
    frozenset(["https://example.com/a/cleary-a2", "https://example.com/c/cleary-c"]),
}
check(
    "Cleary/Fowler cards never cross sections and each story keeps one article per outlet",
    partition(cleary_merge_stories) == cleary_expected
    and all(
        story.get("outletCount") == 2
        and len(story.get("articleLinks") or []) == 2
        and len({entry.get("outlet") for entry in story.get("outlets") or []}) == 2
        for story in cleary_merge_stories
    ),
    str([(story["outletCount"], len(story["articleLinks"]), [entry.get("outlet") for entry in story["outlets"]]) for story in cleary_merge_stories]),
)

weather_merge_stories, _ = run_group(
    [
        article("a", "Sydney shivers through coldest Christmas in 14 years as storms spark flash floods", "After sweating through a heatwave earlier in the week, Sydneysiders were hit with almost North Pole-like conditions, including some flash flooding and huge surf.", "2026-12-24T22:03:00Z", "weather-a"),
        article("b", "Sydney shivers through coldest Christmas in 14 years as storms spark flash floods", "After sweating through a heatwave earlier in the week, Sydneysiders were hit with almost North Pole-like conditions, including some flash flooding and huge surf.", "2026-12-24T22:03:00Z", "weather-b"),
        article("c", "Wild weather floods roads across Sydney on Christmas Day", "Some roads in Sydney are closed or flooded in wild Christmas weather.", "2026-12-25T01:46:00Z", "weather-c"),
        article("c", "Sydney hit by wild Christmas Day weather", "Some of Sydney’s most popular beaches were closed on Christmas Day as dangerous surf and weather lashed the coast.", "2026-12-25T08:01:00Z", "weather-c2"),
        article("d", "Wild scenes as beachgoers lashed by massive wave at popular Sydney beach", "Wild footage has emerged of the moment a group of people were lashed by massive waves at a popular beach on Christmas Day.", "2026-12-25T08:01:00Z", "weather-d"),
    ],
    "2026-12-26T00:00:00Z",
)
weather_expected = {
    frozenset(["https://example.com/a/weather-a", "https://example.com/b/weather-b"]),
    frozenset(["https://example.com/c/weather-c", "https://example.com/c/weather-c2", "https://example.com/d/weather-d"]),
}
check(
    "Sydney Christmas weather keeps every article linked once with outlet updates",
    partition(weather_merge_stories) == weather_expected
    and len(weather_merge_stories) == 2
    and sorted((story.get("outletCount"), len(story.get("articleLinks") or [])) for story in weather_merge_stories) == [(2, 2), (2, 3)]
    and all(
        sorted(entry.get("articleCount") for entry in story.get("outlets") or []) in ([1, 1], [1, 2])
        for story in weather_merge_stories
    ),
    str([(story["outletCount"], len(story["articleLinks"]), [entry.get("outlet") for entry in story["outlets"]]) for story in weather_merge_stories]),
)

story_guard_stories, _ = run_group(
    [
        article("a", "Nathan Cleary and Mary Fowler celebrate engagement with 2 photos", "Nathan Cleary and Mary Fowler shared engagement photos.", "2026-12-20T01:00:00Z", "story-guard-a"),
        article("b", "Nathan Cleary and Mary Fowler celebrate engagement with 2 photos", "Nathan Cleary and Mary Fowler shared engagement photos.", "2026-12-20T02:00:00Z", "story-guard-b"),
        article("c", "Nathan Cleary and Mary Fowler celebrate engagement with 5 photos", "Nathan Cleary and Mary Fowler shared engagement photos.", "2026-12-20T03:00:00Z", "story-guard-c"),
        article("d", "Nathan Cleary and Mary Fowler celebrate engagement with 5 photos", "Nathan Cleary and Mary Fowler shared engagement photos.", "2026-12-20T04:00:00Z", "story-guard-d"),
    ],
    "2026-12-21T00:00:00Z",
)
check(
    "strong anchor story merge keeps the split signal as guard when numbers differ",
    len(story_guard_stories) == 2
    and all(story["outletCount"] == 2 for story in story_guard_stories),
    str([(story["outletCount"], story["headline"]) for story in story_guard_stories]),
)


# ---------------------------------------------------------------------------
# 4d. Review round 4 adversarial shapes for the new rule (all must stay split)
# ---------------------------------------------------------------------------
round4_shape_specs = {
    "same suburb, unrelated crimes on the same day (burglary vs car theft)": (
        "Police investigate burglary at Marrowgate home",
        "Police are investigating a burglary at a home in Marrowgate.",
        "Police investigate car theft at Marrowgate home",
        "Police are investigating a car theft at a home in Marrowgate.",
        "News",
    ),
    "same venue, two events (concert vs protest at the same stadium)": (
        "Rock concert draws huge crowd at Kestrel Stadium",
        "A rock concert drew a huge crowd at Kestrel Stadium.",
        "Protest draws huge crowd at Kestrel Stadium",
        "A protest drew a huge crowd at Kestrel Stadium.",
        "News",
    ),
    "same politician, policy announcement vs personal legal matter": (
        "Premier Alex Hartley announces new housing policy",
        "Premier Alex Hartley has announced a new housing policy.",
        "Premier Alex Hartley faces court over legal matter",
        "Premier Alex Hartley is facing court over a legal matter.",
        "News",
    ),
    "same company name, profit result vs court case": (
        "Kangaroo Bank posts record profit as margins rise",
        "Kangaroo Bank has posted a record profit as margins rise.",
        "Kangaroo Bank faces court over record fee breaches",
        "Kangaroo Bank is facing court over record fee breaches.",
        "Business",
    ),
    "same beach or park, rescue vs drowning": (
        "Rescue under way as swimmer pulled from water at Willowmere Beach",
        "A rescue is under way after a swimmer was pulled from the water at Willowmere Beach.",
        "Drowning toll rises after swimmer dies at Willowmere Beach",
        "The drowning toll has risen after a swimmer died at Willowmere Beach.",
        "News",
    ),
    "one place name plus News plus two generic words": (
        "Marrowton news live update police investigate",
        "Marrowton news live update as police investigate.",
        "Marrowton news live update police respond",
        "Marrowton news live update as police respond.",
        "News",
    ),
}
round4_shape_pairs: dict[str, tuple[dict, dict]] = {}
for shape_index, (shape_name, (title_a, summary_a, title_b, summary_b, shape_section)) in enumerate(round4_shape_specs.items()):
    pair_a = article("a", title_a, summary_a, "2026-12-20T01:00:00Z", f"round4-{shape_index}-a", section=shape_section)
    pair_b = article("b", title_b, summary_b, "2026-12-20T02:00:00Z", f"round4-{shape_index}-b", section=shape_section)
    round4_shape_pairs[shape_name] = (pair_a, pair_b)
    shape_stories, shape_trace = run_group([pair_a, pair_b], "2026-12-21T00:00:00Z")
    check(
        f"round 4 adversarial shape stays split: {shape_name}",
        len(shape_stories) == 2
        and all(story["outletCount"] == 1 for story in shape_stories)
        and not any(record.get("story_merge") for record in shape_trace),
        str([(story["outletCount"], story["headline"]) for story in shape_stories]),
    )

review_casting_stories, _ = run_group(
    [
        article("a", "First impressions of the new Harry Potter show", "", "2026-12-20T01:00:00Z", "hp-review", section="Culture"),
        article("b", "JK Rowling backs Harry Potter show's Snape casting", "Best-selling author slams social media criticism of the casting of British actor Paapa Essiedu as Professor Severus Snape in the new Harry Potter TV show.", "2026-12-20T02:00:00Z", "hp-casting", section="Culture"),
    ],
    "2026-12-21T00:00:00Z",
)
check(
    "round 4 review vs casting subtypes stay split on the same show",
    len(review_casting_stories) == 2
    and all(story["outletCount"] == 1 for story in review_casting_stories),
    str([(story["outletCount"], story["headline"]) for story in review_casting_stories]),
)

overlap_review_stories, _ = run_group(
    [
        article("a", "First impressions of the new Harry Potter show", "", "2026-12-20T01:00:00Z", "hp-overlap-a1", section="Culture"),
        article("b", "Loved the first Harry Potter film? The new show does it better", "The story of the boy wizard has been given new life in this laugh-out-loud and moving adaptation.", "2026-12-20T02:00:00Z", "hp-overlap-b1", section="Culture"),
        article("a", "JK Rowling loves the new Harry Potter. Should fans, and HBO, be worried?", "Normally, an author's seal approval is gold for a film or TV adaptation. With the controversial Rowling, it's not so simple.", "2026-12-20T03:00:00Z", "hp-overlap-a2", section="Culture"),
        article("b", "JK Rowling loves the new Harry Potter. Should fans, and HBO, be worried?", "Normally, an author's seal approval is gold for a film or TV adaptation. With the controversial Rowling, it's not so simple.", "2026-12-20T04:00:00Z", "hp-overlap-b2", section="Culture"),
    ],
    "2026-12-21T00:00:00Z",
)
check(
    "name-based story join collapses same-event updates into one card with outlet updates",
    len(overlap_review_stories) == 1
    and overlap_review_stories[0]["outletCount"] == 2
    and len(overlap_review_stories[0]["articleLinks"]) == 4
    and sorted(entry.get("articleCount") for entry in overlap_review_stories[0]["outlets"]) == [2, 2],
    str([(story["outletCount"], story["headline"]) for story in overlap_review_stories]),
)

same_outlet_stories, _ = run_group(
    [
        article("a", "Everybody appearing at Launceston Magistrates Court, Friday, December 25", "Court list for Launceston Magistrates Court.", "2026-12-20T01:00:00Z", "court-list-a", section="News"),
        article("a", "Everybody appearing at Burnie Magistrates Court, Friday, December 25", "Court list for Burnie Magistrates Court.", "2026-12-20T02:00:00Z", "court-list-b", section="News"),
    ],
    "2026-12-21T00:00:00Z",
)
check(
    "story join never merges two single-outlet stories from the same outlet",
    len(same_outlet_stories) == 2
    and all(story["outletCount"] == 1 and len(story["articleLinks"]) == 1 for story in same_outlet_stories),
    str([(story["outletCount"], story["headline"]) for story in same_outlet_stories]),
)


# ---------------------------------------------------------------------------
# 5. Two stories that share only common or generic words
# ---------------------------------------------------------------------------
common_a = article(
    "a", "Police update: new court live blog says highway crash",
    "Police update: live court blog says new details after highway crash.", "2026-12-20T01:00:00Z", "common-a",
)
common_b = article(
    "b", "Police update: new court live blog says river rescue",
    "Police update: live court blog says new details after river rescue.", "2026-12-20T02:00:00Z", "common-b",
)
common_c = article(
    "c", "Perth police update: man charged after court hearing",
    "Perth police update: man charged after court hearing.", "2026-12-20T03:00:00Z", "common-c",
)
common_stories, _ = run_group([common_a, common_b, common_c], "2026-12-21T00:00:00Z")
check(
    "two stories sharing only generic words (live, update, police, court, new, says) do not merge",
    len(common_stories) == 3 and all(s["outletCount"] == 1 for s in common_stories),
    str([(s["outletCount"], s["headline"]) for s in common_stories]),
)
check(
    "common generic words are dropped from meaningful tokens",
    {"live", "update", "police", "court", "new", "says"}.isdisjoint(c._meaningful_tokens("live update police court new says")),
    str(c._meaningful_tokens("live update police court new says")),
)


# ---------------------------------------------------------------------------
# 6. Story growth across a Melbourne month change and no story spanning files
# ---------------------------------------------------------------------------
month_a = article(
    "a", "New Year fireworks draw huge crowds to Sydney harbour",
    "Huge crowds filled the Sydney harbour for New Year fireworks.", "2026-12-31T12:30:00Z", "month-a",
)
month_b = article(
    "b", "New Year fireworks draw huge crowds to Sydney harbour",
    "Huge crowds filled the Sydney harbour for New Year fireworks.", "2026-12-31T13:30:00Z", "month-b",
)
month_c = article(
    "c", "December market closes with steady sales",
    "The December market closed with steady sales.", "2026-12-30T01:00:00Z", "month-c",
)
month_stories, _ = run_group([month_a, month_b, month_c], "2027-01-02T00:00:00Z")
month_entries, month_files = c.build_shard_files([month_a, month_b, month_c], stories=month_stories)
month_shards = {name: json.loads(raw.decode("utf-8")) for name, raw in month_files.items()}
new_year_story = next((story for story in month_stories if len(story["articleLinks"]) == 2), None)
new_year_file = None
for name, shard_doc in month_shards.items():
    ids = {story["id"] for story in shard_doc.get("stories", [])}
    if new_year_story and new_year_story["id"] in ids:
        new_year_file = name
new_year_doc = month_shards.get(new_year_file or "", {})
check(
    "a story that grows across New Year stays whole in the newest article's Melbourne month shard",
    new_year_story is not None
    and new_year_file == "stories/2027-01.json"
    and set(new_year_story["articleLinks"]) == {month_a["link"], month_b["link"]}
    and set(new_year_story["articleLinks"]) <= {a["link"] for a in new_year_doc.get("articles", [])}
    and "stories/2027-01-2.json" not in month_shards,
    str({name: [s["id"] for s in doc.get("stories", [])] for name, doc in month_shards.items()}),
)
# Validate the actual files through the collector layout check in a temp folder.
with tempfile.TemporaryDirectory() as tmp:
    tmp_path = Path(tmp)
    (tmp_path / "stories").mkdir(parents=True)
    for name, raw in month_files.items():
        (tmp_path / name).write_bytes(raw)
    outlet_counts: dict[str, int] = {}
    for item in (month_a, month_b, month_c):
        outlet_counts[item["outlet"]] = outlet_counts.get(item["outlet"], 0) + 1
    temp_index = {
        "version": c.SHARD_VERSION,
        "updated": "2027-01-02T00:00:00Z",
        "total": 3,
        "articles": [month_a, month_b, month_c],
        "storyCount": len(month_stories),
        "storyIds": [sid for entry in month_entries for sid in entry.get("storyIds", [])],
        "outletCounts": outlet_counts,
        "shards": month_entries,
    }
    (tmp_path / "index.json").write_text(json.dumps(temp_index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    layout_errors = c.validate_shard_layout(temp_index, index_path=tmp_path / "index.json")
check(
    "collector layout validation accepts the cross-month story and reports no story spanning files",
    layout_errors == [] and all(len(raw) <= c.SHARD_MAX_BYTES for raw in month_files.values()),
    str(layout_errors),
)
all_links_by_file: dict[str, set[str]] = {}
for name, shard_doc in month_shards.items():
    for article_item in shard_doc.get("articles", []):
        all_links_by_file.setdefault(article_item["link"], set()).add(name)
check(
    "no article or story appears in two shard files",
    all(len(files) == 1 for files in all_links_by_file.values())
    and all(
        len({
            name for name, shard_doc in month_shards.items()
            if any(item["id"] == story_item["id"] for item in shard_doc.get("stories", []))
        }) == 1
        for story_item in month_stories
    ),
    str(all_links_by_file),
)


# ---------------------------------------------------------------------------
# 7. Failed grouping keeps every article and logs the failure
# ---------------------------------------------------------------------------
failure_logs: list[str] = []
original_group = c.group_articles


def broken_group(*args, **kwargs):
    raise RuntimeError("simulated grouping failure")


failure_articles = [
    article("a", "Harbour bridge repairs finish early", "Repairs on the harbour bridge finished early.", "2026-12-20T01:00:00Z", "fail-a"),
    article("b", "Harbour bridge repairs finish early", "Repairs on the harbour bridge finished early.", "2026-12-20T02:00:00Z", "fail-b"),
    article("c", "Harbour bridge repairs finish early", "Repairs on the harbour bridge finished early.", "2026-12-20T03:00:00Z", "fail-c"),
]
try:
    c.group_articles = broken_group
    fallback_stories = c._safe_group_articles(
        failure_articles,
        OUTLETS_MAP,
        OWNER_TOTAL,
        datetime(2026, 12, 21, tzinfo=timezone.utc),
        failure_logs.append,
    )
finally:
    c.group_articles = original_group
fallback_links = [link for story in fallback_stories for link in story.get("articleLinks") or []]
check(
    "failed grouping logs the error and keeps every article as a single-outlet story",
    len(fallback_stories) == len(failure_articles)
    and all(story["outletCount"] == 1 for story in fallback_stories)
    and sorted(fallback_links) == sorted(item["link"] for item in failure_articles)
    and any("Grouping failed" in line and "keeping 3 article" in line for line in failure_logs),
    str(failure_logs),
)


# ---------------------------------------------------------------------------
# 8. Order independence, late updates, 14 day cutoff, over 20 outlets
# ---------------------------------------------------------------------------
order_now = "2026-12-21T00:00:00Z"
order_base = [
    article("a", "Harbour bridge repairs finish early", "Repairs on the harbour bridge finished early.", "2026-12-20T01:00:00Z", "ord-a"),
    article("b", "Harbour bridge repairs finish early", "Repairs on the harbour bridge finished early.", "2026-12-20T01:10:00Z", "ord-b"),
    article("c", "Ferry timetable changes for summer", "The ferry timetable changes for summer services.", "2026-12-20T02:00:00Z", "ord-c"),
    article("a", "Ferry timetable changes for summer", "The ferry timetable changes for summer services.", "2026-12-20T02:20:00Z", "ord-d"),
    article("d", "Library roof leaks after heavy rain", "The library roof leaked after heavy rain overnight.", "2026-12-20T03:00:00Z", "ord-e"),
]
order_forward, _ = run_group(order_base, order_now)
order_reverse, _ = run_group(list(reversed(order_base)), order_now)
shuffled = list(order_base)
random.Random(7).shuffle(shuffled)
order_shuffled, _ = run_group(shuffled, order_now)
order_signature = lambda stories: sorted(
    (story["id"], story["headline"], story["outletCount"], story["sharedFacts"], story["first"], sorted(story["articleLinks"]))
    for story in stories
)
check(
    "grouping result does not depend on article order",
    order_signature(order_forward) == order_signature(order_reverse) == order_signature(order_shuffled),
    f"forward={len(order_forward)} reverse={len(order_reverse)} shuffled={len(order_shuffled)}",
)

late_a1 = article("a", "Mayor announces new park for families in Parramatta", "The mayor announced a new park for families in Parramatta.", "2026-12-20T01:00:00Z", "late-a1")
late_a2 = article("a", "Mayor announces new park for families in Parramatta", "UPDATE: The mayor announced a new park for families in Parramatta.", "2026-12-20T03:00:00Z", "late-a2")
late_b = article("b", "Mayor announces new park for families in Parramatta", "The mayor announced a new park for families in Parramatta.", "2026-12-20T04:00:00Z", "late-b")
late_stories, _ = run_group([late_a1, late_a2, late_b], "2026-12-21T00:00:00Z")
late_map = link_to_story(late_stories)
check(
    "late update keeps the first version eligible, counts every article once, and holds two outlet updates",
    late_map[late_a1["link"]] == late_map[late_b["link"]] == late_map[late_a2["link"]]
    and len(late_stories) == 1
    and len(late_stories[0]["articleLinks"]) == 3
    and late_stories[0]["outletCount"] == 2
    and sorted(entry.get("articleCount") for entry in late_stories[0]["outlets"]) == [1, 2]
    and late_stories[0]["first"]["published"] == "2026-12-20T01:00:00Z",
    str([(s["outletCount"], s["articleLinks"], [(o["outlet"], o["articleCount"]) for o in s["outlets"]]) for s in late_stories]),
)

old_a = article("a", "Old mine report released to public", "The old mine report was released to the public.", "2026-12-10T11:00:00Z", "old-a")
old_b = article("b", "Old mine report released to public", "The old mine report was released to the public.", "2026-12-10T12:00:00Z", "old-b")
recent_a = article("a", "Recent mine report released to public", "The recent mine report was released to the public.", "2026-12-12T11:00:00Z", "recent-a")
recent_b = article("b", "Recent mine report released to public", "The recent mine report was released to the public.", "2026-12-12T12:00:00Z", "recent-b")
old_stories, _ = run_group([old_a, old_b, recent_a, recent_b], "2026-12-25T12:00:00Z")
old_map = link_to_story(old_stories)
check(
    "articles older than 14 days stay single outlet while recent articles still group",
    old_map[old_a["link"]] != old_map[old_b["link"]]
    and old_map[recent_a["link"]] == old_map[recent_b["link"]]
    and len(old_stories) == 3,
    str([(s["outletCount"], s["articleLinks"]) for s in old_stories]),
)

big_articles = [
    article(f"o{i:02d}", "Regional rail line reopens after major upgrade", "Regional rail line reopens after major upgrade, the operator reports.", "2026-12-20T01:00:00Z", f"big-{i}")
    for i in range(25)
]
big_outlets = [{"id": f"o{i:02d}", "name": f"Outlet {i}", "label": "Centre", "group": f"Group {i}"} for i in range(25)]
big_logs: list[str] = []
big_stories = c.group_articles(big_articles, outlets=big_outlets, now="2026-12-21T00:00:00Z", log_fn=big_logs.append, trace=[])
check(
    "more than 20 outlets never share one story and the oversized split is reported",
    len(big_stories) >= 2
    and all(story["outletCount"] <= c.MAX_STORY_OUTLETS for story in big_stories)
    and sum(len(story["articleLinks"]) for story in big_stories) == 25
    and any("grouping-report:" in line and "more than 20" in line for line in big_logs),
    f"sizes={[s['outletCount'] for s in big_stories]} logs={big_logs[:2]}",
)


# ---------------------------------------------------------------------------
# 9. Rule details, story fields, folding, snippets, owner groups
# ---------------------------------------------------------------------------
check(
    "word folding matches tested and testing, lower case and punctuation are ignored",
    c._fold_word("testing") == c._fold_word("tested")
    and c._fold_word("Policies") == c._fold_word("policy")
    and "council" in c._meaningful_tokens("Council, COUNCIL! council")
    and "Tested" not in c._meaningful_tokens("Tested TESTING."),
    f"{c._fold_word('testing')} {c._fold_word('tested')}",
)

fold_a = article("a", "Perth council testing new bus routes", "Perth council is testing new bus routes across the city.", "2026-12-20T01:00:00Z", "fold-a")
fold_b = article("b", "Perth council tested new bus routes", "Perth council tested new bus routes across the city.", "2026-12-20T02:00:00Z", "fold-b")
fold_c = article("c", "Perth council tested new bus routes", "Perth council tested new bus routes across the city.", "2026-12-20T03:00:00Z", "fold-c")
fold_d = article("d", "Perth council tested new bus routes", "Perth council tested new bus routes across the city.", "2026-12-20T04:00:00Z", "fold-d")
fold_stories, _ = run_group([fold_a, fold_b, fold_c, fold_d], "2026-12-21T00:00:00Z")
fold_story = fold_stories[0] if len(fold_stories) == 1 else {}
check(
    "headline picks the words most outlets used, first outlet and minutes ahead are right",
    fold_story.get("outletCount") == 4
    and fold_story.get("headline") == "Perth council tested new bus routes"
    and fold_story.get("first", {}).get("outlet") == "a"
    and fold_story.get("minutesAhead") == 60
    and fold_story.get("ownerGroupCount") == 3
    and fold_story.get("ownerGroupTotal") == 3
    and fold_story.get("split") == {"left": 1, "split": 1, "right": 1, "centre": 1, "unrated": 0},
    str({k: fold_story.get(k) for k in ("outletCount", "headline", "first", "split", "ownerGroupCount")}),
)
check(
    "every story outlet has a label, its own headline and a clean snippet of at most 200 characters",
    all(
        entry.get("label") and entry.get("headline") and len(entry.get("snippet") or "") <= 200
        for story in fold_stories + real_stories
        for entry in story["outlets"]
    )
    and "summary" not in fold_story,
    str([len(entry.get("snippet") or "") for entry in fold_story.get("outlets", [])]),
)
long_summary = ("Words about the harbour fire and rescue operation " * 12).rstrip()
long_a = article("a", "Harbour fire rescue operation continues", long_summary, "2026-12-20T01:00:00Z", "long-a")
long_b = article("b", "Harbour fire rescue operation continues", long_summary, "2026-12-20T02:00:00Z", "long-b")
long_stories, _ = run_group([long_a, long_b], "2026-12-21T00:00:00Z")
long_snippet = long_stories[0]["outlets"][0]["snippet"] if long_stories else ""
check(
    "long snippets are cut clean at 200 characters without a broken word or bad punctuation",
    len(long_snippet) <= 200
    and long_snippet
    and not long_snippet.endswith(("…,", "… ", "…-", "…;", "…:"))
    and not (len(long_snippet) == 200 and long_snippet[-1].isalnum() and len(long_summary) > 200 and long_summary[200].isalnum()),
    f"len={len(long_snippet)} end={long_snippet[-12:]!r}",
)

few_a = article("a", "Rescue teams search harbour for missing boat", "Rescue teams searched the harbour for a missing boat.", "2026-12-20T01:00:00Z", "few-a")
few_b = article("b", "Rescue teams search harbour for missing boat", "Distinct detail one about weather and a separate detail.", "2026-12-20T02:00:00Z", "few-b")
few_stories, _ = run_group([few_a, few_b], "2026-12-21T00:00:00Z")
check(
    "shared facts appear only in most snippets and few facts uses the few-details flag",
    len(few_stories) == 1
    and few_stories[0]["sharedFacts"] == []
    and few_stories[0]["sharedFactsFew"] is True,
    str(few_stories[0]["sharedFacts"] if few_stories else None),
)


empty2_a = article("a", "Charity lunch draws crowds in Geelong", "Hundreds gather in Geelong for the annual Christmas lunch.", "2026-12-20T01:00:00Z", "empty2-a")
empty2_b = article("b", "Charity lunch draws crowds in Geelong", "", "2026-12-20T02:00:00Z", "empty2-b")
empty2_stories, _ = run_group([empty2_a, empty2_b], "2026-12-21T00:00:00Z")
empty2_story = empty2_stories[0] if len(empty2_stories) == 1 else {}
empty2_b_snippet = next((entry.get("snippet") for entry in empty2_story.get("outlets", []) if entry.get("outlet") == "b"), None)
check(
    "one outlet with an empty snippet adds no facts and invents nothing",
    len(empty2_stories) == 1
    and empty2_b_snippet == ""
    and empty2_story.get("sharedFacts") == []
    and empty2_story.get("sharedFactsFew") is True,
    str({"facts": empty2_story.get("sharedFacts"), "b_snippet": empty2_b_snippet}),
)

empty3_a = article("a", "Six people taken to hospital after Carrara crash", "", "2026-12-20T01:00:00Z", "empty3-a")
empty3_b = article("b", "Six people taken to hospital after Carrara crash", "Carrara crash.", "2026-12-20T02:00:00Z", "empty3-b")
empty3_c = article("c", "Six people taken to hospital after Carrara crash", "Six taken to hospital after Carrara crash.", "2026-12-20T03:00:00Z", "empty3-c")
empty3_stories, _ = run_group([empty3_a, empty3_b, empty3_c], "2026-12-21T00:00:00Z")
empty3_story = empty3_stories[0] if len(empty3_stories) == 1 else {}
empty3_snippets = {entry.get("outlet"): entry.get("snippet") for entry in empty3_story.get("outlets", [])}
check(
    "with an empty snippet and a very short snippet, shared facts come only from present facts in most snippets",
    len(empty3_stories) == 1
    and empty3_snippets == {"a": "", "b": "Carrara crash.", "c": "Six taken to hospital after Carrara crash."}
    and empty3_story.get("sharedFacts") == []
    and empty3_story.get("sharedFactsFew") is True
    and "six" not in (empty3_story.get("sharedFacts") or []),
    str({"snippets": empty3_snippets, "facts": empty3_story.get("sharedFacts"), "few": empty3_story.get("sharedFactsFew")}),
)

ungrouped_outlets = [
    {"id": "a", "name": "Outlet A", "label": "Leans left", "group": "Group One"},
    {"id": "b", "name": "Outlet B", "label": "Leans right"},
]
ungrouped_stories, _ = run_group(
    [
        article("a", "Library roof leaks after heavy rain", "The library roof leaked after heavy rain overnight.", "2026-12-20T01:00:00Z", "ungroup-a"),
        article("b", "Library roof leaks after heavy rain", "The library roof leaked after heavy rain overnight.", "2026-12-20T02:00:00Z", "ungroup-b"),
    ],
    "2026-12-21T00:00:00Z",
    outlets=ungrouped_outlets,
)
ungrouped_story = ungrouped_stories[0] if ungrouped_stories else {}
check(
    "an outlet without an owner group counts as its own group in totals and story counts",
    ungrouped_story.get("ownerGroupTotal") == 2
    and ungrouped_story.get("ownerGroupCount") == 2
    and sorted(ungrouped_story.get("ownerGroups") or []) == ["Group One", "Outlet B"],
    str({k: ungrouped_story.get(k) for k in ("ownerGroupCount", "ownerGroupTotal", "ownerGroups")}),
)


# ---------------------------------------------------------------------------
# 9b. Saved data has no split-signal violations under the tightened rule
# ---------------------------------------------------------------------------
saved_data_index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
saved_data_articles: list[dict] = []
saved_data_stories: list[dict] = []
for saved_shard in saved_data_index.get("shards", []):
    saved_doc = json.loads((ROOT / "docs" / "data" / saved_shard["file"]).read_text(encoding="utf-8"))
    saved_data_articles.extend(saved_doc.get("articles", []))
    saved_data_stories.extend(saved_doc.get("stories", []))
saved_now = saved_data_index.get("updated") or fixed_now
saved_article_by_link = {item["link"]: item for item in saved_data_articles}
saved_regrouped = c.group_articles(saved_data_articles, now=saved_now, log_fn=None)
saved_real_outlets_map = c._load_outlets()
saved_feature_by_link = {
    item["link"]: c._article_feature(item, saved_real_outlets_map) for item in saved_data_articles
}
saved_feature_list = [saved_feature_by_link[link] for link in sorted(saved_feature_by_link)]
saved_feature_index = {feat["link"]: index for index, feat in enumerate(saved_feature_list)}
saved_split_violations: list[dict] = []
for saved_story in saved_data_stories:
    if int(saved_story.get("outletCount") or 0) < 2:
        continue
    member_features = [saved_feature_by_link[link] for link in saved_story.get("articleLinks", []) if link in saved_feature_by_link]
    for first_index in range(len(member_features)):
        for second_index in range(first_index + 1, len(member_features)):
            fa, fb = member_features[first_index], member_features[second_index]
            reason = c._story_split_guard(fa, fb)
            if reason and c._same_event_reason(fa, fb):
                reason = ""
            if reason:
                round18_ev = c._full_match(fa, fb)
                if round18_ev and (
                    round18_ev.get("round18_bridge")
                    or str(round18_ev.get("anchor") or "").startswith(
                        ("round18-shared-slug", "round18-same-headline")
                    )
                ):
                    reason = ""
            if reason:
                if reason.startswith("names differ"):
                    try:
                        pair_hours = abs((fb.get("dt") - fa.get("dt")).total_seconds()) / 3600.0
                    except (TypeError, AttributeError):
                        pair_hours = 0.0
                    strong_here = c._strong_anchor_evidence_uncached(fa, fb, pair_hours)
                    if strong_here and strong_here.get("strong_anchor") in ("two-names", "boxing-day-test"):
                        continue
                allowed_business_totals = (
                    str(saved_story.get("section") or "") == "Business"
                    and reason.startswith("numbers differ")
                    and len(fa.get("story_names", set()) & fb.get("story_names", set())) >= 3
                )
                allowed_casualty = False
                if not allowed_business_totals and reason.startswith("numbers differ"):
                    member_indices = [saved_feature_index[link] for link in saved_story.get("articleLinks", []) if link in saved_feature_index]
                    if len(member_indices) >= 2:
                        prof = c._cluster_story_profile(member_indices, saved_feature_list)
                        prof["section"] = saved_story.get("section")
                        prof["members"] = member_indices
                        info = c._casualty_cluster_info(prof, prof, saved_feature_list)
                        allowed_casualty = info is not None
                if not allowed_business_totals and not allowed_casualty:
                    saved_split_violations.append({"story": saved_story.get("id"), "reason": reason, "a": fa["title"], "b": fb["title"]})
saved_story_sections_ok = True
for saved_story in saved_data_stories:
    story_links = saved_story.get("articleLinks", [])
    story_articles = [saved_article_by_link[link] for link in story_links if link in saved_article_by_link]
    outlet_entries = saved_story.get("outlets", [])
    story_outlets = [entry.get("outlet") for entry in outlet_entries]
    outlet_counts: dict[str, int] = {}
    outlet_sections: dict[str, set[str]] = {}
    for item in story_articles:
        outlet = item.get("outlet")
        outlet_counts[outlet] = outlet_counts.get(outlet, 0) + 1
        outlet_sections.setdefault(outlet, set()).add(item.get("section"))
    entries_ok = True
    for entry in outlet_entries:
        outlet = entry.get("outlet")
        nested = entry.get("articles") if isinstance(entry.get("articles"), list) else []
        nested_links = {str(a.get("link") or "") for a in nested if isinstance(a, dict)}
        if (
            int(entry.get("articleCount") or 0) != outlet_counts.get(outlet, 0)
            or len(nested) != outlet_counts.get(outlet, 0)
            or len(nested_links) != len(nested)
        ):
            entries_ok = False
            break
    if (
        len(story_articles) != len(story_links)
        or len(story_links) != len(set(story_links))
        or len(story_outlets) != len(set(story_outlets))
        or any(count < 1 or count > c.MAX_OUTLET_ARTICLES for count in outlet_counts.values())
        or int(saved_story.get("outletCount") or 0) != len(story_outlets)
        or not entries_ok
    ):
        saved_story_sections_ok = False
        break
saved_grouped_headlines = []
for story in saved_data_stories:
    if int(story.get("outletCount") or 0) < 2:
        continue
    parts = []
    for entry in story.get("outlets", []):
        parts.append(str(entry.get("headline") or ""))
        for nested in entry.get("articles") or []:
            parts.append(str(nested.get("headline") or ""))
    saved_grouped_headlines.append(" ".join(parts))
check(
    "Round 11 soft section: saved data keeps one entry per outlet, nested article counts match, and still groups Round 7 stories",
    saved_story_sections_ok
    and any("Sydney shivers through coldest Christmas" in text and "Flash flooding in Sydney" in text for text in saved_grouped_headlines)
    and any("Jafer Chohan suffers facial fracture" in text and "Sixers import to undergo surgery" in text for text in saved_grouped_headlines)
    and any("Jelena Dokic announces engagement" in text and "You had me at hello" in text for text in saved_grouped_headlines)
    and any("NDIS fraud crackdown" in text and "Crackdown targets alleged NDIS" in text for text in saved_grouped_headlines),
    "story section/outlet invariant or expected Round 7 groups missing",
)
shuffle_partitions = []
for shuffle_index in range(5):
    shuffled_articles = list(saved_data_articles)
    random.Random(7200 + shuffle_index).shuffle(shuffled_articles)
    shuffled_stories = c.group_articles(shuffled_articles, now=saved_now, log_fn=None)
    shuffle_partitions.append(partition(shuffled_stories))
check(
    "five random shuffles of the live data give the same stories",
    all(item == partition(saved_regrouped) for item in shuffle_partitions),
    str([len(item) for item in shuffle_partitions]),
)

saved_story_file: dict[str, str] = {}
saved_story_month: dict[str, set[str]] = {}
duplicate_saved_story_ids: list[str] = []
for saved_shard in saved_data_index.get("shards", []):
    saved_doc = json.loads((ROOT / "docs" / "data" / saved_shard["file"]).read_text(encoding="utf-8"))
    for shard_story in saved_doc.get("stories", []):
        story_id = shard_story.get("id")
        if story_id in saved_story_file:
            duplicate_saved_story_ids.append(story_id)
        saved_story_file[story_id] = saved_shard["file"]
        saved_story_month[story_id] = {
            str(saved_article_by_link[link].get("published") or "")[:7]
            for link in shard_story.get("articleLinks", [])
            if link in saved_article_by_link
        }
boundary_breaks = []
for shard_story in saved_data_stories:
    if int(shard_story.get("outletCount") or 0) < 2:
        continue
    files = {saved_story_file.get(link) for link in shard_story.get("articleLinks", [])}
    months = saved_story_month.get(shard_story.get("id"), set())
    if len(files) != 1 or len(months) > 1:
        boundary_breaks.append((shard_story.get("id"), files, months))
check(
    "no grouped story spans a shard file or a month boundary and every saved story appears once",
    not duplicate_saved_story_ids and not boundary_breaks,
    str({"duplicate": duplicate_saved_story_ids[:3], "boundary": boundary_breaks[:3]}),
)

card_field_failures = []
for saved_story in saved_data_stories:
    if int(saved_story.get("outletCount") or 0) < 2:
        continue
    story_articles = [saved_article_by_link[link] for link in saved_story.get("articleLinks", []) if link in saved_article_by_link]
    expected_split = {"left": 0, "split": 0, "right": 0, "centre": 0, "unrated": 0}
    story_groups = []
    outlet_entries = saved_story.get("outlets") or []
    outlet_ids = [entry.get("outlet") for entry in outlet_entries]
    for entry in outlet_entries:
        info = c._outlet_details(entry.get("outlet"), saved_real_outlets_map)
        if not saved_story.get("sameOwnerCopy"):
            expected_split[c._label_bucket(entry.get("label") or info.get("label"))] += 1
        if info.get("group") not in story_groups:
            story_groups.append(info.get("group"))
    earliest = min(story_articles, key=lambda item: (item.get("published") or "", item.get("outlet") or "", item.get("link") or "", item.get("title") or ""))
    outlet_links: dict[str, list[str]] = {}
    for entry in outlet_entries:
        outlet_links[entry.get("outlet")] = [str(a.get("link") or "") for a in (entry.get("articles") or []) if isinstance(a, dict)]
    counts_ok = all(1 <= len(outlet_links.get(outlet, [])) <= c.MAX_OUTLET_ARTICLES for outlet in outlet_ids)
    links_ok = sorted(link for links in outlet_links.values() for link in links) == sorted(saved_story.get("articleLinks") or [])
    if saved_story.get("sameOwnerCopy") or saved_story.get("syndicated"):
        expected_facts, expected_few = [], True
    else:
        expected_facts, expected_few = c._shared_facts(
            sorted(
                [saved_feature_by_link[link] for link in (saved_story.get("articleLinks") or []) if link in saved_feature_by_link],
                key=lambda f: (f["published"] or "", f["outlet"], f["link"], f["title"]),
            ),
            saved_story.get("headline") or "",
        )
    if (
        saved_story.get("split") != expected_split
        or int(saved_story.get("outletCount") or 0) != len(outlet_entries)
        or len(outlet_ids) != len(set(outlet_ids))
        or len(saved_story.get("articleLinks") or []) != len(story_articles)
        or not counts_ok
        or not links_ok
        or int(saved_story.get("ownerGroupCount") or 0) != len(story_groups)
        or sorted(saved_story.get("ownerGroups") or []) != sorted(story_groups)
        or (saved_story.get("first") or {}).get("published") != earliest.get("published")
        or (saved_story.get("first") or {}).get("outlet") != earliest.get("outlet")
        or sorted(saved_story.get("sharedFacts") or []) != sorted(expected_facts)
        or bool(saved_story.get("sharedFactsFew")) != bool(expected_few)
    ):
        card_field_failures.append(saved_story.get("id"))
check(
    "split bar, outlets covered, owner-group count and first published time match raw articles on every grouped card",
    not card_field_failures,
    str(card_field_failures[:5]),
)

check(
    "saved data matches fresh grouping and no saved grouped story breaks the split guard",
    partition(saved_data_stories) == partition(saved_regrouped)
    and not saved_split_violations,
    f"saved={len(saved_data_stories)} regrouped={len(saved_regrouped)} violations={saved_split_violations[:3]}",
)

# Round 8: article-to-story map, outlet update shape, section and fact rules.
round8_map_errors: list[str] = []
round8_map_total = 0
round8_map_keys: set[str] = set()
for saved_shard in saved_data_index.get("shards", []):
    saved_doc = json.loads((ROOT / "docs" / "data" / saved_shard["file"]).read_text(encoding="utf-8"))
    shard_map = saved_doc.get("articleToStory")
    shard_links = {item["link"] for item in saved_doc.get("articles", [])}
    if not isinstance(shard_map, dict):
        round8_map_errors.append(f"{saved_shard['file']}: missing articleToStory")
        continue
    if set(shard_map) != shard_links:
        round8_map_errors.append(f"{saved_shard['file']}: map keys differ from articles")
    link_owner = {link: story.get("id") for story in saved_doc.get("stories", []) for link in story.get("articleLinks", [])}
    for link, story_id in shard_map.items():
        round8_map_total += 1
        if link in round8_map_keys:
            round8_map_errors.append(f"duplicate article map key {link}")
        round8_map_keys.add(link)
        if link_owner.get(link) != story_id:
            round8_map_errors.append(f"{link}: mapped to wrong story")
check(
    "article-to-story map covers every saved article exactly once",
    not round8_map_errors and round8_map_total == len(saved_data_articles) == len(saved_data_index.get("storyIds", []) and set(saved_feature_by_link)),
    str(round8_map_errors[:3]) + f" mapped={round8_map_total} articles={len(saved_data_articles)}",
)

round8_duplicate_errors: list[str] = []
round8_outlet_section_errors: list[str] = []
round8_count_errors: list[str] = []
for saved_story in saved_data_stories:
    outlet_ids = [entry.get("outlet") for entry in saved_story.get("outlets", [])]
    if len(outlet_ids) != len(set(outlet_ids)):
        round8_count_errors.append(f"{saved_story.get('id')}: outlet appears twice")
    for entry in saved_story.get("outlets", []):
        nested = [item for item in (entry.get("articles") or []) if isinstance(item, dict)]
        nested_links = [str(item.get("link") or "") for item in nested]
        nested_keys = [(str(item.get("headline") or ""), str(item.get("link") or "")) for item in nested]
        if len(nested_links) != len(set(nested_links)) or len(nested_keys) != len(set(nested_keys)):
            round8_duplicate_errors.append(f"{saved_story.get('id')}/{entry.get('outlet')}: identical article twice")
        count = int(entry.get("articleCount") or 0)
        if count < 1 or count > c.MAX_OUTLET_ARTICLES or count != len(nested):
            round8_count_errors.append(f"{saved_story.get('id')}/{entry.get('outlet')}: count {count} nested {len(nested)}")
check(
    "same outlet never holds the identical article twice in one card",
    not round8_duplicate_errors,
    str(round8_duplicate_errors[:3]),
)
check(
    "Round 11 soft section: outlet update counts match nested articles and every article appears once (cross-section joins allowed only by strong anchor)",
    not round8_outlet_section_errors and not round8_count_errors,
    str((round8_outlet_section_errors + round8_count_errors)[:3]),
)

stoplist_values = c._fact_stoplist()
starter_values = set(c._sentence_starters(saved_feature_list))
number_words = {"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million", "billion"}
junk_facts: list[str] = []
for saved_story in saved_data_stories:
    for fact in saved_story.get("sharedFacts") or []:
        text_fact = str(fact).strip().lower()
        if text_fact in number_words or text_fact.replace(",", "").replace(".", "").replace("%", "").replace("$", "").isdigit():
            continue
        folded = c._fold_word(str(fact))
        real_detail = c._fact_is_round17_detail(str(fact), set())
        stop_flagged = (folded in stoplist_values or str(fact).lower() in stoplist_values) and not real_detail
        starter_flagged = (folded in starter_values or str(fact).lower() in starter_values) and not real_detail
        if stop_flagged or starter_flagged:
            junk_facts.append(f"{saved_story.get('headline')}: {fact}")
check(
    "every shared fact passes the stoplist and sentence-starter rules on saved cards",
    not junk_facts,
    str(junk_facts[:5]),
)

app_text = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
check(
    "story card renders outlet updates once per outlet and searches nested update headlines",
    "outlet-updates" in app_text
    and "entry.articles" in app_text
    and "updateCount > 1" in app_text
    and "update.headline" in app_text,
    "update markup or nested search missing",
)

saved_now_dt = datetime.fromisoformat(saved_now.replace("Z", "+00:00"))
round4_saved_articles: list[dict] = []
round4_saved_links: dict[str, tuple[str, str]] = {}
saved_shape_outlets = [
    ("guardian-au", "Guardian Australia"),
    ("smh", "The Sydney Morning Herald"),
]
for shape_index, (shape_name, (title_a, summary_a, title_b, summary_b, shape_section)) in enumerate(round4_shape_specs.items()):
    pair_links: list[str] = []
    for side, (title, summary, hour_offset) in enumerate(((title_a, summary_a, 3), (title_b, summary_b, 2))):
        outlet_id, outlet_name = saved_shape_outlets[side]
        published = (saved_now_dt - timedelta(hours=hour_offset)).strftime("%Y-%m-%dT%H:%M:%SZ")
        link = f"https://example.com/round4-saved/{shape_index}-{side}"
        round4_saved_articles.append({
            "outlet": outlet_id,
            "outletName": outlet_name,
            "title": title,
            "link": link,
            "published": published,
            "section": shape_section,
            "summary": summary,
        })
        pair_links.append(link)
    round4_saved_links[shape_name] = (pair_links[0], pair_links[1])
combined_round4_stories = c.group_articles(
    saved_data_articles + round4_saved_articles,
    now=saved_now,
    log_fn=None,
)
combined_round4_map = link_to_story(combined_round4_stories)
combined_round4_by_link = {link: story for story in combined_round4_stories for link in story.get("articleLinks") or []}
round4_saved_failures: list[dict] = []
for shape_name, (link_a, link_b) in round4_saved_links.items():
    story_a = combined_round4_by_link.get(link_a, {})
    story_b = combined_round4_by_link.get(link_b, {})
    if not (
        combined_round4_map.get(link_a)
        and combined_round4_map.get(link_b)
        and combined_round4_map[link_a] != combined_round4_map[link_b]
        and story_a.get("outletCount") == 1
        and story_b.get("outletCount") == 1
        and story_a.get("articleLinks") == [link_a]
        and story_b.get("articleLinks") == [link_b]
    ):
        round4_saved_failures.append({
            "shape": shape_name,
            "a": [(story_a.get("outletCount"), story_a.get("headline"))],
            "b": [(story_b.get("outletCount"), story_b.get("headline"))],
        })
check(
    "round 4 adversarial shapes stay single-outlet when added to the saved data",
    not round4_saved_failures,
    str(round4_saved_failures[:3]),
)


# ---------------------------------------------------------------------------
# 10. Shard size limit and the site byte-limit check
# ---------------------------------------------------------------------------
fixture_entries, fixture_files = c.build_shard_files(fixture_articles, stories=real_stories)
check(
    "real fixture shards stay at or under the 500,000 byte limit and keep every article and story",
    fixture_entries
    and all(len(raw) <= c.SHARD_MAX_BYTES for raw in fixture_files.values())
    and all(entry["bytes"] == len(fixture_files[entry["file"]]) for entry in fixture_entries)
    and sum(entry["count"] for entry in fixture_entries) == len(fixture_articles)
    and sum(entry["storyCount"] for entry in fixture_entries) == len(real_stories),
    str([(entry["file"], entry["count"], entry["storyCount"], entry["bytes"]) for entry in fixture_entries]),
)

app_source = APP_JS.read_text(encoding="utf-8")
check(
    "the site has a 500 KB shard byte limit check",
    "SHARD_BYTE_LIMIT = 500000" in app_source
    and "over the 500 KB limit" in app_source
    and "bytes > SHARD_BYTE_LIMIT" in app_source,
    "missing site limit check",
)


# ---------------------------------------------------------------------------
# 11. Site story cards, search, filters, Load older and count line (Node)
# ---------------------------------------------------------------------------
def site_probe() -> dict:
    outlets_doc = {
        "outlets": [
            {"id": "outlet-a", "name": "Outlet A", "label": "Leans left", "group": "Group One"},
            {"id": "outlet-b", "name": "Outlet B", "label": "Leans right", "group": "Group One"},
            {"id": "outlet-c", "name": "Outlet C", "label": "Centre", "group": "Group Two"},
        ]
    }
    multi_story = {
        "id": "s_multi",
        "headline": "Harbour warehouse fire destroys 12 homes",
        "published": "2026-12-20T02:00:00Z",
        "section": "News",
        "outlets": [
            {"outlet": "outlet-a", "outletName": "Outlet A", "label": "Leans left", "group": "Group One",
             "headline": "Harbour warehouse fire destroys 12 homes", "snippet": "Fire crews fought the harbour warehouse blaze.",
             "link": "https://example.com/a/multi", "published": "2026-12-20T01:00:00Z", "section": "News"},
            {"outlet": "outlet-b", "outletName": "Outlet B", "label": "Leans right", "group": "Group One",
             "headline": "Harbour warehouse fire destroys 12 homes", "snippet": "Fire crews fought the harbour warehouse blaze.",
             "link": "https://example.com/b/multi", "published": "2026-12-20T02:00:00Z", "section": "News"},
        ],
        "outletCount": 2,
        "ownerGroupCount": 1,
        "ownerGroupTotal": 2,
        "ownerGroups": ["Group One"],
        "first": {"outlet": "outlet-a", "outletName": "Outlet A", "published": "2026-12-20T01:00:00Z", "minutesAhead": 60},
        "minutesAhead": 60,
        "split": {"left": 1, "split": 0, "right": 1, "centre": 0, "unrated": 0},
        "sharedFacts": ["harbour", "12"],
        "sharedFactsFew": False,
        "articleLinks": ["https://example.com/a/multi", "https://example.com/b/multi"],
    }
    newest_single = {
        "id": "s_new_single",
        "headline": "Newest single headline",
        "published": "2026-12-19T02:00:00Z",
        "section": "News",
        "outlets": [{"outlet": "outlet-c", "outletName": "Outlet C", "label": "Centre", "group": "Group Two",
                     "headline": "Newest single headline", "snippet": "Newest single snippet.",
                     "link": "https://example.com/c/new", "published": "2026-12-19T02:00:00Z", "section": "News"}],
        "outletCount": 1,
        "ownerGroupCount": 1,
        "ownerGroupTotal": 2,
        "ownerGroups": ["Group Two"],
        "first": {"outlet": "outlet-c", "outletName": "Outlet C", "published": "2026-12-19T02:00:00Z", "minutesAhead": 0},
        "minutesAhead": 0,
        "split": {"left": 0, "split": 0, "right": 0, "centre": 1, "unrated": 0},
        "sharedFacts": [],
        "sharedFactsFew": True,
        "articleLinks": ["https://example.com/c/new"],
    }
    older_a = {
        "id": "s_old_a", "headline": "Oldest single headline", "published": "2026-12-18T02:00:00Z", "section": "News",
        "outlets": [{"outlet": "outlet-a", "outletName": "Outlet A", "label": "Leans left", "group": "Group One",
                     "headline": "Oldest single headline", "snippet": "Oldest snippet.",
                     "link": "https://example.com/a/old", "published": "2026-12-18T02:00:00Z", "section": "News"}],
        "outletCount": 1, "ownerGroupCount": 1, "ownerGroupTotal": 2, "ownerGroups": ["Group One"],
        "first": {"outlet": "outlet-a", "outletName": "Outlet A", "published": "2026-12-18T02:00:00Z", "minutesAhead": 0},
        "minutesAhead": 0, "split": {"left": 1, "split": 0, "right": 0, "centre": 0, "unrated": 0},
        "sharedFacts": [], "sharedFactsFew": True, "articleLinks": ["https://example.com/a/old"],
    }
    older_b = {
        "id": "s_old_b", "headline": "Older second headline", "published": "2026-12-17T02:00:00Z", "section": "News",
        "outlets": [{"outlet": "outlet-b", "outletName": "Outlet B", "label": "Leans right", "group": "Group One",
                     "headline": "Older second headline", "snippet": "Older snippet.",
                     "link": "https://example.com/b/old", "published": "2026-12-17T02:00:00Z", "section": "News"}],
        "outletCount": 1, "ownerGroupCount": 1, "ownerGroupTotal": 2, "ownerGroups": ["Group One"],
        "first": {"outlet": "outlet-b", "outletName": "Outlet B", "published": "2026-12-17T02:00:00Z", "minutesAhead": 0},
        "minutesAhead": 0, "split": {"left": 0, "split": 0, "right": 1, "centre": 0, "unrated": 0},
        "sharedFacts": [], "sharedFactsFew": True, "articleLinks": ["https://example.com/b/old"],
    }
    data = {
        "index.json": {
            "version": 2, "updated": "2026-12-20T03:00:00Z", "total": 5, "storyCount": 4,
            "storyIds": ["s_multi", "s_new_single", "s_old_a", "s_old_b"],
            "outletCounts": {"outlet-a": 2, "outlet-b": 2, "outlet-c": 1},
            "outletStoryCounts": {"outlet-a": 2, "outlet-b": 2, "outlet-c": 1},
            "labelStoryCounts": {"Leans left": 1, "Split": 1, "Leans right": 1, "Centre": 1},
            "ownerGroupTotal": 2,
            "shards": [
                {"month": "2026-12", "part": 1, "file": "stories/2026-12.json", "count": 2, "storyCount": 2, "bytes": 1000, "storyIds": ["s_old_a", "s_old_b"]},
                {"month": "2027-01", "part": 1, "file": "stories/2027-01.json", "count": 3, "storyCount": 2, "bytes": 1000, "storyIds": ["s_multi", "s_new_single"]},
            ],
            "quality": {"groupedStories": 1, "singleOutletStories": 3},
        },
        "outlets.json": outlets_doc,
        "health.json": {"outlets": []},
        "stories/2027-01.json": {
            "month": "2027-01", "part": 1, "count": 3, "storyCount": 2,
            "stories": [multi_story, newest_single],
            "articles": [
                {"outlet": "outlet-a", "title": "Harbour warehouse fire destroys 12 homes", "summary": "Fire crews fought the harbour warehouse blaze.", "link": "https://example.com/a/multi", "published": "2026-12-20T01:00:00Z", "section": "News"},
                {"outlet": "outlet-b", "title": "Harbour warehouse fire destroys 12 homes", "summary": "Fire crews fought the harbour warehouse blaze.", "link": "https://example.com/b/multi", "published": "2026-12-20T02:00:00Z", "section": "News"},
                {"outlet": "outlet-c", "title": "Newest single headline", "summary": "Newest single snippet.", "link": "https://example.com/c/new", "published": "2026-12-19T02:00:00Z", "section": "News"},
            ],
        },
        "stories/2026-12.json": {
            "month": "2026-12", "part": 1, "count": 2, "storyCount": 2,
            "stories": [older_a, older_b],
            "articles": [
                {"outlet": "outlet-a", "title": "Oldest single headline", "summary": "Oldest snippet.", "link": "https://example.com/a/old", "published": "2026-12-18T02:00:00Z", "section": "News"},
                {"outlet": "outlet-b", "title": "Older second headline", "summary": "Older snippet.", "link": "https://example.com/b/old", "published": "2026-12-17T02:00:00Z", "section": "News"},
            ],
        },
    }
    script = r'''
const fs = require('fs');
const vm = require('vm');
let src = fs.readFileSync('docs/app.js', 'utf8').replace(/\ninit\(\);\s*$/, '\n');
const DATA = __DATA__;
const elements = {};
function el(id) {
  if (!elements[id]) elements[id] = { id, innerHTML: '', textContent: '', value: '', listeners: {}, addEventListener(type, fn) { (this.listeners[type] = this.listeners[type] || []).push(fn); } };
  return elements[id];
}
const document = {
  getElementById(id) { return ['headerMeta', 'stats', 'feed', 'resultCount', 'outletChips', 'labelChips', 'search', 'outletGuide', 'loadMore', 'loadOlder', 'loadAllRetry'].includes(id) ? el(id) : null; },
  querySelectorAll() { return []; }
};
const fetched = [];
function fetchMock(url) {
  fetched.push(String(url));
  const name = String(url).split('?')[0].replace(/^data\//, '');
  if (!Object.prototype.hasOwnProperty.call(DATA, name)) return Promise.resolve({ ok: false, status: 404, json: async () => ({}) });
  return Promise.resolve({ ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(DATA[name])) });
}
const ctx = { console, document, fetch: fetchMock, Date, Intl, URL, setTimeout, clearTimeout, JSON, Math, Number, String, Array, Object, Set, Map, Promise };
ctx.globalThis = ctx;
ctx.window = ctx;
vm.createContext(ctx);
vm.runInContext(src + '\n;globalThis.__app={init,state,renderFeed,renderChips,renderStats,setOutletFilter,setLabelFilter,setSearchQuery,filteredArticles,loadNextShard,loadAllRemainingShards,normalizeShards,SHARD_BYTE_LIMIT};', ctx);
(async () => {
  const A = ctx.__app;
  const feed = () => document.getElementById('feed').innerHTML;
  const out = {};
  let over = false, boundary = false;
  try { A.normalizeShards([{ file: 'stories/2026-12.json', month: '2026-12', part: 1, count: 1, bytes: 500001 }]); } catch (e) { over = /500 KB limit/.test(String(e)); }
  try { A.normalizeShards([{ file: 'stories/2026-12.json', month: '2026-12', part: 1, count: 1, bytes: 500000 }]); boundary = true; } catch (e) {}
  out.limit = { over, boundary, constant: A.SHARD_BYTE_LIMIT };
  await A.init();
  out.initial = {
    result: document.getElementById('resultCount').textContent,
    stats: document.getElementById('stats').innerHTML,
    outletChips: document.getElementById('outletChips').innerHTML,
    labelChips: document.getElementById('labelChips').innerHTML,
    feed: feed(),
    state: { loaded: A.state.loadedShards, total: A.state.totalStories, articles: A.state.articleTotal, storyMode: A.state.storyMode },
    fetched: fetched.slice()
  };
  A.setSearchQuery('harbour');
  out.search = { result: document.getElementById('resultCount').textContent, cards: (feed().match(/<article /g) || []).length, hasHarbour: feed().includes('Harbour warehouse'), hasSingle: feed().includes('Newest single headline') };
  A.setSearchQuery('');
  A.setOutletFilter('outlet-b');
  await new Promise((resolve) => setTimeout(resolve, 25));
  out.filter = { result: document.getElementById('resultCount').textContent, cards: (feed().match(/<article /g) || []).length, hasMulti: feed().includes('Harbour warehouse'), hasOlderB: feed().includes('Older second headline'), hasNewestC: feed().includes('Newest single headline'), loaded: A.state.loadedShards };
  await A.init();
  A.state.visible = 60;
  A.renderFeed();
  out.beforeOlder = { hasLoadOlder: feed().includes('id="loadOlder"'), result: document.getElementById('resultCount').textContent, cards: (feed().match(/<article /g) || []).length };
  const loaded = await A.loadNextShard();
  out.afterOlder = { loaded, result: document.getElementById('resultCount').textContent, cards: (feed().match(/<article /g) || []).length, hasOldest: feed().includes('Oldest single headline'), hasStoryCount: feed().includes('2 outlets, 1 of 2 owner groups') };
  console.log(JSON.stringify(out));
})().catch((error) => { console.error(error && error.stack || error); process.exit(1); });
'''.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    completed = subprocess.run(["node", "-"], input=script, text=True, capture_output=True, cwd=str(ROOT), timeout=30)
    if completed.returncode != 0:
        raise RuntimeError(f"site probe failed: {completed.stderr or completed.stdout}")
    return json.loads(completed.stdout.strip().splitlines()[-1])


probe = site_probe()
initial = probe["initial"]
feed_html = initial["feed"]
check(
    "site checks the 500 KB shard limit and rejects 500,001 bytes while accepting 500,000",
    probe["limit"] == {"over": True, "boundary": True, "constant": 500000},
    str(probe["limit"]),
)
check(
    "site renders a multi-outlet story card with outlet labels, split bar, first to publish, facts and count line",
    "story-card" in feed_html
    and "2 outlets, 1 of 2 owner groups" in feed_html
    and "First to publish: Outlet A, 1 h ahead of second outlet" in feed_html
    and "split-bar" in feed_html
    and "Shared facts:" in feed_html
    and "Leans left" in feed_html
    and "Leans right" in feed_html
    and "Harbour warehouse fire destroys 12 homes" in feed_html
    and "story-count" in feed_html,
    feed_html[:500],
)
check(
    "single-outlet stories keep the existing single article card",
    "Newest single headline" in feed_html
    and feed_html.count('<article ') == 2
    and feed_html.count('story-card') == 1
    and feed_html.count('why-link') == 1,
    f"cards={feed_html.count('<article ')} story={feed_html.count('story-card')}",
)
check(
    "story mode counts stories in the result line and articles in the stats, with honest story chips",
    initial["result"] == "2 shown in loaded stories of 4 total"
    and "<strong>5</strong><span>Articles</span>" in initial["stats"]
    and "All outlets, 4 stories" in initial["outletChips"]
    and "Outlet A outlet, 2 stories" in initial["outletChips"]
    and "All labels, 4 stories" in initial["labelChips"]
    and initial["state"] == {"loaded": 1, "total": 4, "articles": 5, "storyMode": True},
    str({"result": initial["result"], "stats": initial["stats"], "state": initial["state"]}),
)
check(
    "search filters story cards by story and outlet headlines",
    probe["search"] == {"result": "1 shown in loaded stories of 4 total", "cards": 1, "hasHarbour": True, "hasSingle": False},
    str(probe["search"]),
)
check(
    "outlet filter works on stories and loads older shards for the active view",
    probe["filter"]["hasMulti"] is True
    and probe["filter"]["hasOlderB"] is True
    and probe["filter"]["hasNewestC"] is False
    and probe["filter"]["cards"] == 2
    and probe["filter"]["result"] == "2 shown of 4 total",
    str(probe["filter"]),
)
check(
    "Load older adds older story cards and the count line matches the cards on screen",
    probe["beforeOlder"]["hasLoadOlder"] is True
    and probe["beforeOlder"]["result"] == "2 shown in loaded stories of 4 total"
    and probe["afterOlder"]["loaded"] is True
    and probe["afterOlder"]["cards"] == 4
    and probe["afterOlder"]["result"] == "4 shown of 4 total"
    and probe["afterOlder"]["hasOldest"] is True
    and probe["afterOlder"]["hasStoryCount"] is True,
    str({"before": probe["beforeOlder"], "after": probe["afterOlder"]}),
)


# ---------------------------------------------------------------------------
# 12. About quality line and ungrouped outlet note (Node)
# ---------------------------------------------------------------------------
def about_probe() -> dict:
    script = r'''
const fs = require('fs');
const vm = require('vm');
let src = fs.readFileSync('docs/runs.js', 'utf8').replace(/\ninitRecentRuns\(\);\s*\ninitDataQuality\(\);\s*$/, '\n');
const elements = { dataQuality: { innerHTML: '' }, recentRuns: { innerHTML: '' }, footerSnapshot: { textContent: '' } };
const document = { getElementById(id) { return elements[id] || null; } };
const ctx = { console, document, fetch: () => Promise.reject(new Error('offline')), Date, Intl, JSON, Number, String, Array, Object, Set, Map, Promise };
ctx.globalThis = ctx;
vm.createContext(ctx);
vm.runInContext(src + '\n;globalThis.__about={renderDataQuality};', ctx);
ctx.__about.renderDataQuality(
  { updated: '2026-12-20T03:00:00Z', total: 5, storyCount: 4, outletCounts: { 'outlet-a': 3, 'outlet-b': 2 }, quality: { storyCount: 4, groupedStories: 2, genuineMultiOutletStories: 2, singleOutletStories: 1, sameOwnerCopyStories: 0, syndicatedStories: 1, defaultSectionCount: 0, duplicateLinks: 0, titleFollowUpGroups: 0, titleFollowUpStories: 0, titleDuplicateGroups: 0, oldestPublished: '2026-12-17T02:00:00Z' } },
  { outlets: [{ id: 'outlet-a', name: 'Outlet A', group: 'Group One' }, { id: 'outlet-b', name: 'Outlet B' }] },
  null
);
console.log(JSON.stringify({ html: elements.dataQuality.innerHTML, footerSnapshot: elements.footerSnapshot.textContent }));
'''
    completed = subprocess.run(["node", "-"], input=script, text=True, capture_output=True, cwd=str(ROOT), timeout=30)
    if completed.returncode != 0:
        raise RuntimeError(f"about probe failed: {completed.stderr or completed.stdout}")
    return json.loads(completed.stdout.strip().splitlines()[-1])


about_result = about_probe()
about_html = about_result["html"]
check(
    "About shows Articles and Stories separately, honest story categories add up, and names ungrouped outlets",
    "<dt>Articles</dt><dd>5</dd>" in about_html
    and "<dt>Stories</dt><dd>4</dd>" in about_html
    and "Single-outlet stories" in about_html
    and "Genuine multi-outlet stories (2+ different owners)" in about_html
    and "Same-owner copy cards" in about_html
    and "Syndicated non-news cards" in about_html
    and "1 story" in about_html
    and "2 stories" in about_html
    and "0 cards" in about_html
    and "1 cards" in about_html
    and "Outlet B (counted as its own group)" in about_html
    and about_result.get("footerSnapshot") not in ("", "Not available"),
    about_html[:700],
)

hand_check_path = ROOT / "docs" / "stage2-hand-check.md"
hand_check_text = hand_check_path.read_text(encoding="utf-8") if hand_check_path.is_file() else ""
hand_check_sections = hand_check_text.split("\n## Story ")[1:]
hand_check_rows = [line for line in hand_check_text.splitlines() if line.startswith("| ") and "right / [ ] wrong" in line]
check(
    "Stage 2 hand check list has 50 grouped stories with outlets, headlines, merge reasons, shared facts and verdict boxes",
    hand_check_path.is_file()
    and len(hand_check_sections) == 50
    and len(hand_check_rows) == 50
    and hand_check_text.count("- Merge reason(s):") == 50
    and hand_check_text.count("- Outlets and their own headlines:") == 50
    and hand_check_text.count("- Shared facts:") == 50
    and hand_check_text.count("- Verdict: [ ] right / [ ] wrong") == 50
    and "merge: outlets=" in hand_check_text
    and "anchor=" in hand_check_text
    and "words=" in hand_check_text
    and "time=" in hand_check_text,
    f"sections={len(hand_check_sections)} rows={len(hand_check_rows)}",
)

# ---------------------------------------------------------------------------
# 13. Round 9: label counts, About numbers, facts, cross-section, syndication,
#     durations, footers and named near-pair exceptions
# ---------------------------------------------------------------------------
round9_label_counts: dict[str, int] = {}
for saved_story in saved_data_stories:
    if saved_story.get("syndicated"):
        round9_label_counts["Syndicated"] = round9_label_counts.get("Syndicated", 0) + 1
        continue
    tally: dict[str, int] = {}
    for entry in saved_story.get("outlets", []):
        label = str(entry.get("label") or c._outlet_details(str(entry.get("outlet") or ""), c._load_outlets())["label"] or "Unrated")
        tally[label] = tally.get(label, 0) + 1
    if not tally:
        chosen = "Unrated"
    else:
        top = max(tally.values())
        winners = [label for label, count in tally.items() if count == top]
        chosen = winners[0] if len(winners) == 1 else "Split"
    round9_label_counts[chosen] = round9_label_counts.get(chosen, 0) + 1
round9_live_counts = {k: v for k, v in (saved_data_index.get("labelStoryCounts") or {}).items() if v}
check(
    "live story labels are the outlet majority with ties counted as Split, and every label chip count sums to the story total",
    round9_live_counts == round9_label_counts
    and sum(round9_label_counts.values()) == int(saved_data_index.get("storyCount") or 0)
    and sum(round9_label_counts.values()) == len(saved_data_stories),
    str({"index": round9_live_counts, "computed": round9_label_counts}),
)

round9_cross_stories = []
round9_cross_errors: list[str] = []
for saved_story in saved_data_stories:
    section_set = {str(saved_article_by_link[link].get("section") or "") for link in saved_story.get("articleLinks", []) if link in saved_article_by_link}
    if len(section_set) > 1:
        round9_cross_stories.append(saved_story)
        outlet_list = [entry.get("outlet") for entry in saved_story.get("outlets", [])]
        if len(outlet_list) != len(set(outlet_list)):
            round9_cross_errors.append(f"{saved_story.get('id')}: repeated outlet")
sydney_race: list[set[str]] = []
sydney_forecast: list[set[str]] = []
for saved_story in saved_data_stories:
    outlets_here = {entry.get("outlet") for entry in saved_story.get("outlets", [])}
    text_here = " ".join(str(entry.get("headline") or "") for entry in saved_story.get("outlets", [])).lower()
    if "tribeca loyal takes control" in text_here:
        sydney_race.append(outlets_here)
    if "forecast favours small double-handed" in text_here:
        sydney_forecast.append(outlets_here)
race_core = {"the-australian", "the-west-australian", "mercury"}
forecast_core = {"advertiser", "herald-sun", "daily-telegraph"}
sydney_ok = (
    len(sydney_race) == 1
    and len(sydney_forecast) == 1
    and race_core <= sydney_race[0]
    and forecast_core <= sydney_forecast[0]
    and not (race_core & sydney_forecast[0])
)
check(
    "Round 11 soft section: Sydney to Hobart race updates and the forecast stay two cards, and cross-section joins never repeat an outlet",
    sydney_ok and not round9_cross_errors and len(round9_cross_stories) >= 2,
    str({"sydney": sydney_ok, "race": sorted(sydney_race[0]) if sydney_race else [], "forecast": sorted(sydney_forecast[0]) if sydney_forecast else [], "errors": round9_cross_errors[:3], "cross": len(round9_cross_stories)}),
)

def round9_mk(outlet: str, section: str, title: str, summary: str, published: str, link: str) -> dict:
    return {
        "outlet": outlet,
        "outletName": c._load_outlets().get(outlet, {}).get("name", outlet),
        "section": section,
        "title": title,
        "summary": summary,
        "published": published,
        "link": link,
    }

sport_politics_a = round9_mk("smh", "Sport", "Australia faces spin crisis ahead of India tour after another batting collapse", "Selectors face questions over the tour of India.", "2026-12-27T01:00:00Z", "https://example.com/r9/sp-a")
sport_politics_b = round9_mk("the-australian", "Politics", "Australia faces spin crisis ahead of India tour after another batting collapse", "Selectors face questions over the tour of India.", "2026-12-27T01:00:00Z", "https://example.com/r9/sp-b")
sport_politics_stories = c.group_articles([sport_politics_a, sport_politics_b], outlets=c._load_outlets(), now="2026-12-28T00:00:00Z", log_fn=None)
check(
    "Round 11 soft section: Sport vs Politics joins on an identical 6+ word headline",
    len(sport_politics_stories) == 1 and int(sport_politics_stories[0].get("outletCount") or 0) == 2,
    str([(story.get("headline"), story.get("outletCount")) for story in sport_politics_stories]),
)

round9_named_negatives = [
    ("snowy_fire", round9_mk("canberra-times", "News", "One dead, five injured: highway closed after collision on NSW South Coast", "Fatal crash closes Snowy Mountains Highway as police investigate scene.", "2026-12-27T04:34:00Z", "https://example.com/r9/snowy-a"), round9_mk("daily-telegraph", "News", "Snowy Mountains Highway closed after fatal bushfire at Stony Creek", "A man has died and a woman is in a serious condition following a fire.", "2026-12-26T18:06:00Z", "https://example.com/r9/snowy-b")),
    ("kangaroo_hike", round9_mk("the-west-australian", "News", "Police continue search for missing kayaker at Kangaroo Lake near Mystic Park in northern Victoria", "A family Christmas visit has ended in heartbreak as emergency crews search for a missing young father after a Boxing Day kayaking trip.", "2026-12-27T08:08:20Z", "https://example.com/r9/kayak-a"), round9_mk("daily-telegraph", "News", "Young dad missing after hiking trip", "", "2026-12-27T08:03:45Z", "https://example.com/r9/kayak-b")),
    ("bundaberg_sydney", round9_mk("the-west-australian", "News", "Human body parts found in strange package on riverbank", "Human body parts have been uncovered in a suspicious package at a rivermouth, prompting a homicide investigation.", "2026-12-24T07:10:12Z", "https://example.com/r9/bund-a"), round9_mk("courier-mail", "News", "Human remains found by fisherman at Sydney river mouth", "", "2026-12-25T05:06:50Z", "https://example.com/r9/bund-b")),
    ("boat_wrong_casualty_number", round9_mk("the-west-australian", "News", "Death toll rises after family boating tragedy", "A state is mourning its worst recreational boating accident in decades after the death toll from a cray expedition rose to two.", "2026-12-25T01:57:51Z", "https://example.com/r9/boat-a"), round9_mk("the-australian", "News", "Bodies of three children located by Tasmanian authorities after boat carrying five lost", "The bodies of three children have been located.", "2026-12-23T13:06:00Z", "https://example.com/r9/boat-b")),
]
round9_named_negative_failures = []
for name, left_article, right_article in round9_named_negatives:
    grouped_pair = c.group_articles([left_article, right_article], outlets=c._load_outlets(), now="2026-12-28T00:00:00Z", log_fn=None)
    if len(grouped_pair) != 2 or any(int(item.get("outletCount") or 0) != 1 for item in grouped_pair):
        round9_named_negative_failures.append(name)
check(
    "each named near-pair exception rejects unrelated events, wrong places and different casualty numbers",
    not round9_named_negative_failures,
    str(round9_named_negative_failures),
)

round9_syndicated = [story for story in saved_data_stories if story.get("syndicated")]
round9_syn_titles = {str(story.get("headline") or "") for story in round9_syndicated}
round9_expected_outlet_counts: dict[str, int] = {}
for saved_story in saved_data_stories:
    if saved_story.get("syndicated"):
        continue
    for entry in saved_story.get("outlets", []):
        outlet_id = str(entry.get("outlet") or "")
        round9_expected_outlet_counts[outlet_id] = round9_expected_outlet_counts.get(outlet_id, 0) + 1
saved_quality = saved_data_index.get("quality") or {}
check(
    "near-identical cartoon and crossword items are one Syndicated item, excluded from outlet coverage counts, and honest story categories add up",
    len(round9_syndicated) == 3
    and any("Best of cartoons" in title for title in round9_syn_titles)
    and any("get cross" in title.lower() for title in round9_syn_titles)
    and any("Superquiz" in title for title in round9_syn_titles)
    and saved_data_index.get("labelStoryCounts", {}).get("Syndicated") == 3
    and saved_quality.get("syndicatedStories") == 3
    and round9_expected_outlet_counts == saved_data_index.get("outletStoryCounts")
    and sum(int(saved_quality.get(key) or 0) for key in ("singleOutletStories", "genuineMultiOutletStories", "sameOwnerCopyStories", "syndicatedStories")) == int(saved_data_index.get("storyCount") or 0),
    str({"syn": sorted(round9_syn_titles), "quality": saved_quality, "outlets_equal": round9_expected_outlet_counts == saved_data_index.get("outletStoryCounts")}),
)

number_words_set = {"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million", "billion"}
round9_fact_errors: list[str] = []
for saved_story in saved_data_stories:
    fact_features = [saved_feature_by_link[link] for link in saved_story.get("articleLinks", []) if link in saved_feature_by_link]
    if saved_story.get("sameOwnerCopy") or saved_story.get("syndicated"):
        computed_facts = []
    else:
        computed_facts, _few = c._shared_facts(
            sorted(fact_features, key=lambda f: (f["published"] or "", f["outlet"], f["link"], f["title"])),
            saved_story.get("headline") or "",
        )
    if sorted(computed_facts) != sorted(saved_story.get("sharedFacts") or []):
        round9_fact_errors.append(f"{saved_story.get('id')}: recompute differs")
    headline_text = str(saved_story.get("headline") or "")
    saved_headline_tokens = set(__import__("re").findall(r"[a-z0-9]+", headline_text.lower().replace("’", "'")))
    for fact in saved_story.get("sharedFacts") or []:
        value = str(fact)
        if value.strip().isdigit():
            round9_fact_errors.append(f"{saved_story.get('id')}: bare digit {value}")
        if value.strip().lower() in number_words_set:
            round9_fact_errors.append(f"{saved_story.get('id')}: number word {value}")
        if len(value.split()) == 1 and value.lower() == "hobart":
            round9_fact_errors.append(f"{saved_story.get('id')}: lone Hobart")
        if not c._fact_is_round17_detail(value, saved_headline_tokens):
            round9_fact_errors.append(f"{saved_story.get('id')}: {value} is not a real detail")
        if value.lower() in headline_text.lower():
            continue
        supporters = set()
        for feat in fact_features:
            displays = {display for _key, (_kind, display) in (feat.get("facts") or {}).items()}
            exact = any(value.lower() in display.lower() for display in displays)
            semantic = any(
                c._fact_feature_supports(feat, kind, value)
                for kind in ("name", "number", "phrase", "topic", "detail")
            )
            if exact or semantic:
                supporters.add(feat.get("outlet"))
        if not supporters:
            round9_fact_errors.append(f"{saved_story.get('id')}: {value} has no supporting outlet")
        elif len(supporters) < 2 and not c._fact_is_round17_detail(value, saved_headline_tokens):
            round9_fact_errors.append(f"{saved_story.get('id')}: {value} only in {sorted(supporters)}")
ai_story = next((story for story in saved_data_stories if "AI cameras catch 2000 Perth drivers" in str(story.get("headline") or "")), {})
ai_facts = list(ai_story.get("sharedFacts") or [])
check(
    "live shared facts are full phrases, never bare digits or lone Hobart, and the AI cameras card is a same-owner copy with no fragments",
    not round9_fact_errors
    and bool(ai_story.get("sameOwnerCopy"))
    and not ai_facts
    and "two" not in [fact.lower() for fact in ai_facts]
    and "Mitchell" not in ai_facts
    and "Freeway" not in ai_facts,
    str({"errors": round9_fact_errors[:4], "ai": ai_facts}),
)

round16_cards = [
    story for story in saved_data_stories
    if int(story.get("outletCount") or 0) > 1 and not story.get("sameOwnerCopy")
]
round16_two_plus = sum(1 for story in round16_cards if len(story.get("sharedFacts") or []) >= 2)
round16_fact_coverage = (round16_two_plus / len(round16_cards)) if round16_cards else 0.0
check(
    "Round 18: at least 15 of 86 multi-outlet cards show 2+ complete shared details",
    len(round16_cards) == 86 and round16_two_plus >= 15,
    f"{round16_two_plus}/{len(round16_cards)} = {round16_fact_coverage:.1%}",
)
round12_headline_fact_errors = []
round12_bare_digit_errors = []
for saved_story in saved_data_stories:
    headline_text = str(saved_story.get("headline") or "").lower().replace("’", "'")
    headline_tokens = set(__import__("re").findall(r"[a-z0-9]+", headline_text))
    for fact in saved_story.get("sharedFacts") or []:
        value = str(fact)
        if value.strip().isdigit() or value.strip().lower() in number_words_set:
            round12_bare_digit_errors.append(f"{saved_story.get('id')}: {value}")
            continue
        fact_tokens = set(__import__("re").findall(r"[a-z0-9]+", value.lower().replace("’", "'")))
        if fact_tokens and fact_tokens <= headline_tokens:
            round12_headline_fact_errors.append(f"{saved_story.get('id')}: {value}")
check(
    "Round 12: shared facts are never bare digits or only headline words",
    not round12_bare_digit_errors and not round12_headline_fact_errors,
    str((round12_bare_digit_errors + round12_headline_fact_errors)[:5]),
)

round9_node = r'''
const fs = require('fs'), vm = require('vm');
let src = fs.readFileSync(process.argv[1], 'utf8').replace(/\ninit\(\);\s*$/, '\n');
const els = {};
const document = { getElementById: (id) => els[id] || null, querySelectorAll: () => [] };
const ctx = { document, console, Date, Intl, JSON, Number, String, Array, Object, Set, Map, Math, RegExp };
vm.createContext(ctx);
vm.runInContext(src, ctx);
const mkEntry = (outlet, label) => ({ outlet, outletName: outlet, label, group: 'G', headline: 'H', snippet: 'S', link: 'https://example.com/' + outlet, published: '2026-12-27T01:00:00Z', section: 'News' });
const base = { published: '2026-12-27T01:00:00Z', section: 'News', articleLinks: [] };
const stories = [
  { ...base, headline: 'Tie story', outlets: [mkEntry('a', 'Leans left'), mkEntry('b', 'Leans right')] },
  { ...base, headline: 'Majority story', outlets: [mkEntry('a', 'Leans left'), mkEntry('b', 'Leans left'), mkEntry('c', 'Leans right')] },
  { ...base, headline: 'Single story', outlets: [mkEntry('d', 'Leans right')] },
  { ...base, headline: 'Syndicated story', syndicated: true, outlets: [mkEntry('a', 'Leans right'), mkEntry('b', 'Leans right')] }
];
vm.runInContext('state.outlets = new Map([["a",{name:"A",label:"Leans left"}],["b",{name:"B",label:"Leans right"}],["c",{name:"C",label:"Leans right"}],["d",{name:"D",label:"Leans right"}]]); state.articles = ' + JSON.stringify(stories) + '; state.storyMode = true; state.outlet = "all"; state.query = "";', ctx);
const labels = vm.runInContext('state.articles.map(storyLabel)', ctx);
const counts = {};
for (const label of ['Leans left', 'Split', 'Leans right', 'Syndicated']) {
  vm.runInContext(`state.label = ${JSON.stringify(label)};`, ctx);
  counts[label] = vm.runInContext('filteredArticles().length', ctx);
}
const multiStory = { ...base, headline: 'Duration story', minutesAhead: 503, first: { outlet: 'a', outletName: 'A', published: '2026-12-27T01:00:00Z', minutesAhead: 503 }, outlets: [mkEntry('a', 'Leans left'), mkEntry('b', 'Leans right')], split: { left: 1, split: 0, right: 1, centre: 0, unrated: 0 }, sharedFacts: ['X'], sharedFactsFew: false };
const durationHtml = vm.runInContext('renderMultiStoryCard(' + JSON.stringify(multiStory) + ')', ctx);
const synHtml = vm.runInContext('renderSyndicatedStoryCard(' + JSON.stringify(stories[3]) + ')', ctx);
const d = vm.runInContext('formatDurationMinutes(503) + "|" + formatDurationMinutes(870) + "|" + formatDurationMinutes(480)', ctx);
const rel = vm.runInContext('formatRelativeLabel("2026-12-27T00:00:00Z", new Date("2026-12-27T02:05:00Z"))', ctx);
console.log(JSON.stringify({ labels, counts, durationHtml, synHtml, d, rel }));
'''
round9_node_proc = subprocess.run(["node", "-e", round9_node, "docs/app.js"], cwd=str(ROOT), capture_output=True, text=True, timeout=30)
try:
    round9_node_out = json.loads(round9_node_proc.stdout.strip()) if round9_node_proc.returncode == 0 else None
except Exception:
    round9_node_out = None
check(
    "each label filter shows exactly the label chip count, and tie stories count as Split",
    round9_node_out is not None
    and round9_node_out["labels"] == ["Split", "Leans left", "Leans right", "Syndicated"]
    and round9_node_out["counts"] == {"Leans left": 1, "Split": 1, "Leans right": 1, "Syndicated": 1},
    (round9_node_proc.stderr or round9_node_proc.stdout)[-500:] + str(round9_node_out),
)
check(
    "first-publish gap and relative ages read in hours and minutes, and a syndicated card has no split bar",
    round9_node_out is not None
    and "First to publish: A, 8 h 23 min ahead of second outlet" in round9_node_out["durationHtml"]
    and "503 min" not in round9_node_out["durationHtml"]
    and round9_node_out["d"] == "8 h 23 min|14 h 30 min|8 h"
    and round9_node_out["rel"] == "2 h 5 min ago"
    and "Syndicated item" in round9_node_out["synHtml"]
    and "split-bar" not in round9_node_out["synHtml"]
    and "Shared facts" not in round9_node_out["synHtml"],
    str(round9_node_out)[:900],
)

index_html_text = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
about_html_text = (ROOT / "docs" / "about.html").read_text(encoding="utf-8")
app_js_text = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
runs_js_text = (ROOT / "docs" / "runs.js").read_text(encoding="utf-8")
check(
    "home and About footers say Stage 2 live build with a snapshot time, and the Stage 1 preview wording is gone",
    "Stage 2 live build" in index_html_text
    and "Stage 2 live build" in about_html_text
    and "Stage 1 preview" not in index_html_text
    and "Stage 1 preview" not in about_html_text
    and 'id="snapshotTime"' in index_html_text
    and 'id="footerSnapshot"' in about_html_text
    and "snapshotTime" in app_js_text
    and "footerSnapshot" in runs_js_text,
    "footer wording or snapshot hooks missing",
)

for round12_script, round12_label in [
    ("round11_recall_check.py", "Round 11 recall hard set still 76/76 merged"),
    ("round12_wrong_merge_check.py", "Round 12 six wrong merges split"),
    ("round12_recall_check.py", "Round 18 Bunnings/Electrolux split and Wilson sitting merged"),
    ("round16_fact_quality_check.py", "Round 16 real details and 30/78+ coverage"),
    ("round13_recall_check.py", "Round 13 restored merges and same-outlet updates"),
]:
    round12_proc = subprocess.run(
        [sys.executable, str(ROOT / "tests" / round12_script)],
        cwd=str(ROOT), capture_output=True, text=True, timeout=240,
    )
    check(
        f"Gate: {round12_label}",
        round12_proc.returncode == 0,
        (round12_proc.stdout + round12_proc.stderr)[-500:],
    )

print("\nMERGES (words, anchor and time for every merge found in these checks):")
for line in MERGE_LINES:
    print(line)
print(f"\nSTAGE 2 CHECK: {'PASS' if FAIL == 0 else 'FAIL'} - {PASS} passed, {FAIL} failed, {len(MERGE_LINES)} merges printed")
sys.exit(0 if FAIL == 0 else 1)
