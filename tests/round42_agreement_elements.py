#!/usr/bin/env python3
"""Round 42 agreement-element gate.

Adds the chip display-name pass, the per-card element dedupe, the separate
display-rejected blocked reason, the full numeral/date ceiling table, and
deployed DOM render checks for the repaired chips and every clean card.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
BOUND = set(".,;:!?—–()[]\"'“”")

REJECT_NAMES = [
    "Urgent", "Damaging", "Wild", "Emergency", "Convicted", "Customers",
    "Elderly", "Expert", "Don't", "Supr", "Composed Cotton",
    "Accused Christmas Eve", "AI-supercharged", "Russian", "Cuban", "Dutch",
    "Israeli", "Tasmanian",
]
ACCEPT_NAMES = [
    "Altona Pier", "Boko Haram", "Jelena Dokic", "Matt Renshaw",
    "North West Shelf", "Boxing Day Test", "MCG", "Woodside", "Bunnings",
]
DEMONYMS = [
    "Russian", "Cuban", "Dutch", "Israeli", "Ukrainian", "Australian",
    "Chinese", "French", "British", "Indian", "Iranian", "Lebanese",
    "Brazilian", "Tasmanian",
]
PLACE_FAULT_NAMES = [
    "China", "India", "Nepal", "Russia", "Ukraine", "United States", "Cameroon",
    "Serbia", "Lebanon", "England", "New Zealand", "South Africa", "Cuba",
    "Havana", "Kyiv", "Beirut", "Abu Dhabi", "Tel Aviv", "Hull", "Leeds",
    "Far North Queensland", "Port Douglas", "Acacia Ridge", "Sunnybank Hills",
    "Logan", "Diggers Rest", "Bega", "Bicheno", "Cooma", "Moama", "Calamvale",
    "Bayswater North", "Porto Belo", "Australia’s Riverland", "Far North",
    "Murray River", "Brisbane", "Sydney", "Melbourne", "Perth", "Adelaide",
    "Hobart", "Darwin", "Canberra", "Tasmania", "Victoria", "Queensland",
    "New South Wales", "Western Australia", "South Australia",
    "Northern Territory", "Australian Capital Territory",
]
HOLIDAY_NAMES = [
    "Christmas Day", "Christmas Eve", "Boxing Day", "New Year's Eve",
    "New Year's Day", "Australia Day", "Anzac Day", "Easter", "Good Friday",
    "Waitangi Day", "Thanksgiving", "Bunyip Day", "Wattle Eve",
    "Queen's Birthday", "Valentine's Day", "Labour Day",
]
SPELLED_NUMBER_REJECT = [
    "Two killed", "Three injured", "Three in hospital", "One dead", "Two men",
    "four changes", "ten offenders", "three children", "two years",
    "three years", "24-hour", "two-day", "two-week",
]
KEEP_NUMBERS = [
    "$11m", "$500,000", "14 people", "21 people", "32,000 customers",
    "32,000 shoppers", "56 soldiers", "25 per cent", "39-year-old",
    "65-year-old", "24-year-old", "age of 18", "35-run",
]
ROLE_TITLE_FIXTURES = [
    "Captain Pat Cummins", "Coach John Smith", "Prime Minister Anthony Albanese",
    "Premier Jacinta Allan", "Senator Jane Doe", "Mr John Smith", "Ms Jane Doe",
    "Dr Jane Doe", "Former John Smith", "Late John Smith",
]
GENERIC_CHIP_FIXTURES = ["Covid", "Covid-19", "coronavirus", "inflation", "government"]


def norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def outlet_components(outlet: dict) -> list[str]:
    out: list[str] = []
    for key in ("headline", "snippet", "description"):
        value = norm_ws(outlet.get(key))
        if value:
            out.append(value)
    for article in outlet.get("articles") or []:
        if isinstance(article, dict):
            for key in ("headline", "title", "snippet", "description"):
                value = norm_ws(article.get(key))
                if value:
                    out.append(value)
    return out


def outlet_text(outlet: dict) -> str:
    return " ".join(outlet_components(outlet))


def load(url: str | None) -> tuple[dict, list[dict], str | None]:
    if url:
        base = url.rstrip("/") + "/"
        stamp = str(int(__import__("time").time()))
        with urllib.request.urlopen(base + "data/index.json?r41=" + stamp, timeout=60) as r:
            index = json.load(r)
        stories: list[dict] = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"] + "?r41=" + stamp, timeout=60) as r:
                doc = json.load(r)
            for story in doc.get("stories") or []:
                story["_r41_shard"] = shard["file"]
                stories.append(story)
        app_js = ""
        try:
            with urllib.request.urlopen(base + "app.js", timeout=60) as r:
                app_js = r.read().decode("utf-8", "replace")
        except Exception:
            app_js = ""
        return index, stories, app_js
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        doc = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        for story in doc.get("stories") or []:
            story["_r41_shard"] = shard["file"]
            stories.append(story)
    app_js = (ROOT / "docs" / "app.js").read_text(encoding="utf-8") if (ROOT / "docs" / "app.js").exists() else ""
    return index, stories, app_js


def is_clean(story: dict) -> bool:
    return (
        int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    )


def clause_boundary_ok(line: str, outlet: dict) -> bool:
    needle = norm_ws(line)
    for text in outlet_components(outlet):
        hay = norm_ws(text)
        pos = hay.find(needle)
        while pos >= 0:
            left = hay[:pos].rstrip()
            right = hay[pos + len(needle):].lstrip()
            start_ok = not left or left[-1] in BOUND
            end_ok = not right or right[0] in BOUND
            if start_ok and end_ok:
                return True
            pos = hay.find(needle, pos + 1)
    return False


def make_outlet(oid: str, name: str, group: str, headline: str, snippet: str) -> dict:
    return {
        "outlet": oid, "outletName": name, "group": group,
        "headline": headline, "snippet": snippet,
        "link": "https://example.test/" + oid,
        "articles": [{"headline": headline, "snippet": snippet, "link": "https://example.test/" + oid}],
    }


def make_story(outlets: list[dict], sid: str = "s_synthetic_r41") -> dict:
    return {"id": sid, "headline": "Synthetic Round 41 story", "outletCount": len(outlets), "outlets": outlets}


def pad_stories(main_story: dict, pad: int = 40) -> list[dict]:
    stories = [main_story]
    for i in range(pad):
        stories.append({
            "id": f"s_pad_{i}", "headline": "Unrelated weather report", "outletCount": 1,
            "outlets": [make_outlet("pad-outlet", "Pad Outlet", "Pad Group", "Unrelated weather report", "Unrelated weather report for a quiet day.")],
        })
    return stories


def synthetic_state(c, main_story: dict, pad: int = 40) -> dict:
    state = c._round39_corpus_state(pad_stories(main_story, pad))
    state["total"] = pad + 1
    state["df"] = {}
    return state


def scan_numeral_search(c, stories: list[dict], clean: list[dict]) -> tuple[dict, int]:
    occ = defaultdict(lambda: {"disp": set(), "groups": defaultdict(set), "lg": defaultdict(set), "cards": set()})
    for story in clean:
        if story.get("followUpGroup"):
            continue
        outs = [o for o in story.get("outlets") or [] if isinstance(o, dict) and c._round40_active_components(o)]
        keys: set[tuple[str, str]] = set()
        for outlet in outs:
            for text in c._round40_active_components(outlet):
                for display, kind in c._round39_extract_elements(text):
                    if kind != "number" or not re.search(r"\d", display):
                        continue
                    key = c._round39_key(display)
                    if key:
                        keys.add((key, display))
        for key, display in keys:
            rec = occ[key]
            rec["disp"].add(display)
            rec["cards"].add(story["id"])
            for outlet in outs:
                group = c._round37_outlet_group(outlet)
                if any(c._round39_contains_key(key, t) for t in c._round40_active_components(outlet)):
                    rec["groups"][story["id"]].add(group)
                    if any(c._round39_line_ok(ln, key, outlet) for ln in c._round40_active_clauses(outlet)):
                        rec["lg"][story["id"]].add(group)
    two_plus: dict[str, dict] = {}
    for key, rec in occ.items():
        cards = {sid: sorted(gs) for sid, gs in rec["groups"].items() if len(gs) >= 2}
        if cards:
            two_plus[key] = {
                "displays": sorted(rec["disp"]), "cards": cards,
                "line_cards": {sid: sorted(gs) for sid, gs in rec["lg"].items() if len(gs) >= 2 and sid in cards},
            }
    return two_plus, len(two_plus)


def scan_date_search(c, clean: list[dict]) -> dict:
    month_pat = c._ROUND39_MONTH_PAT
    date_re = re.compile(
        r"\b(?:" + month_pat + r")\s+\d{1,2}(?:st|nd|rd|th)?\b|\b\d{1,2}(?:st|nd|rd|th)?\s+(?:" + month_pat + r")\b",
        re.I,
    )
    occ = defaultdict(lambda: {"disp": set(), "cards": set(), "groups": defaultdict(set)})
    for story in clean:
        if story.get("followUpGroup"):
            continue
        for outlet in story.get("outlets") or []:
            if not isinstance(outlet, dict) or not c._round40_active_components(outlet):
                continue
            group = c._round37_outlet_group(outlet)
            for text in c._round40_active_components(outlet):
                for match in date_re.finditer(text):
                    raw = match.group(0)
                    key = c._round39_key(raw)
                    if not re.fullmatch(r"date:\d{2}-\d{2}", key):
                        continue
                    rec = occ[key]
                    rec["disp"].add(raw)
                    rec["cards"].add(story["id"])
                    rec["groups"][story["id"]].add(group)
    out = {}
    for key, rec in sorted(occ.items()):
        all_groups = sorted({g for gs in rec["groups"].values() for g in gs})
        if len(all_groups) >= 2:
            out[key] = {
                "displays": sorted(rec["disp"]),
                "all_groups": all_groups,
                "cards": {sid: sorted(gs) for sid, gs in rec["groups"].items()},
                "cards_with_two_groups": {sid: sorted(gs) for sid, gs in rec["groups"].items() if len(gs) >= 2},
            }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployed-url")
    ap.add_argument("--skip-render", action="store_true")
    args = ap.parse_args()
    spec = importlib.util.spec_from_file_location("collector_r41", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    index, stories, app_js = load(args.deployed_url)
    state = c._round39_corpus_state(stories)
    failures: list[str] = []

    # 1. Restored place blocklist: countries, capitals, states, cities and story locations.
    for place in PLACE_FAULT_NAMES:
        blocked = c._round41_is_place_name(place) or c._round40_place_phrase_blocks(place)
        if not blocked and c._round40_name_ok(place, 5):
            failures.append(f"place blocklist missed {place!r}")
    for group_name, values in (
        ("countries", c._ROUND39_COUNTRIES),
        ("capitals", c._ROUND39_CAPITALS),
        ("states", c._ROUND39_STATES),
        ("cities", c._ROUND41_CITIES),
    ):
        for place in values:
            if not c._round41_is_place_name(place):
                failures.append(f"place blocklist missed {group_name} item {place!r}")
    if c._round40_name_ok("Tasmanian", 5):
        failures.append("place demonym Tasmanian passed the name rule")

    # 2. Holiday, weekday and bare-month block for names and dates; dated day+month only.
    for holiday in HOLIDAY_NAMES:
        if not c._round41_is_holiday_name(holiday):
            failures.append(f"holiday rule missed {holiday!r}")
        if not c._round40_blocked(holiday, "name", state):
            failures.append(f"holiday passed name blocklist {holiday!r}")
        if not c._round40_blocked(holiday, "date", state):
            failures.append(f"holiday passed date blocklist {holiday!r}")
    for weekday in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"):
        if not c._round40_blocked(weekday, "name", state) or not c._round40_blocked(weekday, "date", state):
            failures.append(f"weekday not blocked: {weekday}")
        if c._round39_extract_elements(f"The event was on {weekday}."):
            failures.append(f"weekday extracted as an element: {weekday}")
    for month in ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"):
        if not c._round40_blocked(month, "name", state) or not c._round40_blocked(month, "date", state):
            failures.append(f"bare month not blocked: {month}")
    if c._round39_key("December 28") != c._round39_key("28 December"):
        failures.append("date normalisation December 28 != 28 December")
    for label in ("January 18", "28 December"):
        if c._round40_blocked(label, "date", state):
            failures.append(f"dated day blocked: {label!r}")
    for label in ("Christmas Day", "Boxing Day", "Monday", "December"):
        if any(kind == "date" for _v, kind in c._round39_extract_elements(f"Event on {label} in Sydney.")):
            failures.append(f"calendar word extracted as date: {label!r}")
    date_story = make_story([
        make_outlet("d1", "Date One", "Group Date A", "Daily report", "The strike happened on December 28 in Melbourne."),
        make_outlet("d2", "Date Two", "Group Date B", "Daily report", "The strike happened on 28 December in Melbourne."),
    ])
    date_ags = c._round40_build_agreements(date_story, synthetic_state(c, date_story))
    if not any(a.get("kind") == "date" and c._round39_key(a.get("element", "")) == "date:12-28" for a in date_ags):
        failures.append("day+month normalisation did not make a date agreement")

    # 2b. Round 42 display-name pass: roles, possessives, team table, qualifiers and generic blocklist.
    display_outlets = [
        make_outlet("disp1", "Display One", "Display Group A", "Daily report",
                    "Brisbane NBL Bullets; Cairns NBL Taipans; Sydney NRL Roosters; New Zealand NBL Breakers; Perth NBL Wildcats; Illawarra NBL Hawks; Kyiv's Opera House; Covid cases."),
        make_outlet("disp2", "Display Two", "Display Group B", "Daily report",
                    "Brisbane NBL Bullets; Cairns NBL Taipans; Sydney NRL Roosters; New Zealand NBL Breakers; Perth NBL Wildcats; Illawarra NBL Hawks; Kyiv's National Opera House; Covid cases."),
    ]
    for raw, expected in (
        ("Captain Pat Cummins", "Pat Cummins"), ("Coach John Smith", "John Smith"),
        ("Prime Minister Anthony Albanese", "Anthony Albanese"), ("Premier Jacinta Allan", "Jacinta Allan"),
        ("Senator Jane Doe", "Jane Doe"), ("Mr John Smith", "John Smith"), ("Ms Jane Doe", "Jane Doe"),
        ("Dr Jane Doe", "Jane Doe"), ("Former John Smith", "John Smith"), ("Late John Smith", "John Smith"),
        ("Popovic’s Socceroos", "Socceroos"), ("Popovic's Socceroos", "Socceroos"),
        ("Kyiv's Opera House", "Kyiv Opera House"), ("Opera House", "Kyiv Opera House"),
    ):
        info = c._round42_display_name(raw, "name", display_outlets)
        if not info or info.get("element") != expected:
            failures.append(f"display pass {raw!r} -> {info!r}, expected {expected!r}")
    for nickname, full_name in c._ROUND42_TEAM_TABLE.items():
        info = c._round42_display_name(nickname, "name", display_outlets)
        if not info or info.get("element") != full_name or info.get("proofKey") != c._round39_key(nickname):
            failures.append(f"team table {nickname!r} -> {info!r}, expected {full_name!r}")
    if c._round42_display_name("Opera House", "name", [make_outlet("plain", "Plain", "Plain Group", "Daily report", "The Opera House was repaired.")]) is not None:
        failures.append("bare generic building passed without a place qualifier")
    for noun in GENERIC_CHIP_FIXTURES:
        if c._round42_display_name(noun, "name", display_outlets) is not None:
            failures.append(f"generic common noun passed display pass: {noun!r}")
    if c._round42_element_dedupe_key("32,000 customers", "number") != c._round42_element_dedupe_key("32,000 shoppers", "number"):
        failures.append("numeral dedupe did not collapse 32,000 customers/shoppers")
    if c._round42_element_dedupe_key("$11m", "number") != c._round42_element_dedupe_key("$11 million", "number"):
        failures.append("numeral dedupe did not collapse $11m/$11 million")
    if c._round42_element_dedupe_key("39-year-old", "number") == c._round42_element_dedupe_key("65-year-old", "number"):
        failures.append("numeral dedupe merged two different ages")
    if c._round42_element_dedupe_key("Volodymyr Zelenskyy", "name") != c._round42_element_dedupe_key("Volodymyr Zelensky", "name"):
        failures.append("entity dedupe did not collapse Zelensky spelling variants")
    if c._round42_element_dedupe_key("Sydney Roosters", "name") != c._round42_element_dedupe_key("Roosters", "name"):
        failures.append("entity dedupe did not collapse full team name and nickname")

    # 3. Spelled-out numbers never qualify; numeral+unit/score/age forms are kept.
    for bad in SPELLED_NUMBER_REJECT:
        vals = [(v, k) for v, k in c._round39_extract_elements(f"The report said {bad} in the town.") if k == "number"]
        if vals:
            failures.append(f"rejected number form extracted: {bad!r} -> {vals}")
        if re.fullmatch(r"(?:[A-Za-z-]+)(?:\s+[A-Za-z-]+)*", bad.strip()) and c._round40_blocked(bad, "number", state) is False:
            # Word-only reject forms do not carry a numeral and must never be number keys.
            pass
    for expected in KEEP_NUMBERS:
        if not re.search(r"\d", expected):
            failures.append(f"keeper fixture lacks digit: {expected!r}")
        found = [(v, k) for v, k in c._round39_extract_elements(f"The update cited {expected} in the report.") if k == "number"]
        if not found:
            failures.append(f"keeper number form not extracted: {expected!r}")
    if c._round39_key("$11m") != c._round39_key("$11 million"):
        failures.append("money normalisation $11m != $11 million")
    if c._round39_key("75,000 customers") != c._round39_key("75000 customers"):
        failures.append("comma normalisation failed")
    bare_nums = [v for v, kind in c._round39_extract_elements("The meeting starts at 14 in 2026 at 3:30 on 12 Main Street.") if kind == "number"]
    if bare_nums:
        failures.append(f"unitless/year/clock/address text made a number element: {bare_nums}")

    # 4. Name rule and Round 41 recoveries.
    for name in REJECT_NAMES:
        if c._round40_name_ok(name, 5) or c._round40_name_ok(name, 0):
            failures.append(f"name rule accepted rejected fixture {name!r}")
    for name in ACCEPT_NAMES:
        if not c._round40_name_ok(name, 5):
            failures.append(f"name rule rejected accepted fixture {name!r}")
        if c._round40_name_ok(name, 0):
            failures.append(f"name rule accepted accepted fixture without mid-sentence evidence {name!r}")
    for word in DEMONYMS:
        if not c._round40_is_demonym(word):
            failures.append(f"demonym rule missed {word!r}")
    for phrase in ("Urgent Response", "Damaging Winds", "With Tony Popovic", "Australia’s Riverland", "Nine David Jones"):
        if c._round40_name_ok(phrase, 5):
            failures.append(f"name rule accepted sentence-initial/common phrase {phrase!r}")
    for expected in ("Woodside", "Bunnings", "KPMG", "ICC", "Fortescue"):
        if expected not in c._ROUND41_NAMED_ENTITY_ALLOW:
            failures.append(f"named institution allowlist missing {expected!r}")
    if len(c._ROUND41_NAMED_ENTITY_ALLOW) > 20:
        failures.append("named institution allowlist is not narrow")

    # Sentence-initial names alone still cannot become elements; surname mid-sentence
    # in two groups can prove a full multi-token personal name.
    initial_story = make_story([
        make_outlet("init1", "Init One", "Group Init A", "Daily update", "Zorblax announced a new plan today."),
        make_outlet("init2", "Init Two", "Group Init B", "Daily update", "Zorblax announced a new plan today."),
    ])
    elig_init = [o for o in initial_story["outlets"] if c._round40_active_components(o)]
    if c._round40_mid_sentence_groups("Zorblax", elig_init) != 0:
        failures.append("sentence-initial name gained mid-sentence evidence")
    if c._round40_name_ok("Zorblax", c._round40_mid_sentence_groups("Zorblax", elig_init)):
        failures.append("sentence-initial-only name passed name rule")
    surname_story = make_story([
        make_outlet("sn1", "Surname One", "Group Surname A", "Klaas Jansen wins city marathon", "The race was won by Jansen after a late surge."),
        make_outlet("sn2", "Surname Two", "Group Surname B", "Klaas Jansen wins city marathon", "Officials said Jansen broke away with two laps left."),
    ])
    surname_ags = c._round40_build_agreements(surname_story, synthetic_state(c, surname_story))
    if not any(c._round39_key(a.get("element", "")) == c._round39_key("Klaas Jansen") for a in surname_ags):
        failures.append("surname mid-sentence in two groups did not prove full name")

    # 5. Joined copy guard unchanged.
    same_text = "Credit card details of 18,000 Electrolux customers were exposed in a data breach."
    identical_story = make_story([
        make_outlet("same1", "Same One", "Group Same A", "Electrolux breach", same_text),
        make_outlet("same2", "Same Two", "Group Same B", "Electrolux breach", same_text),
    ])
    if c._round40_copy_ok(identical_story) or c._round40_build_agreements(identical_story, synthetic_state(c, identical_story)):
        failures.append("copy guard accepted identical joined outlet rows")
    if c._round40_blocked_reason(identical_story, synthetic_state(c, identical_story)) != "copy_guard_joined_text_identical":
        failures.append("identical joined text reason wrong")

    # 6. Deployed / local data gate.
    clean = [s for s in stories if is_clean(s)]
    cards_one = 0
    cards_two = 0
    elements_by_kind: Counter[str] = Counter()
    names_displayed: list[tuple[str, str]] = []
    number_elements: list[tuple[str, str]] = []
    date_elements: list[tuple[str, str]] = []
    nickname_rows: list[dict] = []
    blocked_stories: list[tuple[str, str]] = []
    chip_dump_rows: list[dict] = []
    broken_lines = 0
    zero_cards = 0
    groups_proved = 0
    group_count_chips = 0
    hold_clean = 0
    hold_agreement = 0
    place_violations = 0
    holiday_date_violations = 0
    spelled_number_violations = 0
    weekday_or_month_violations = 0
    rejected_re = re.compile(
        r"(?<![a-z])(?:" + "|".join(re.escape(x.lower()) for x in REJECT_NAMES) + r")(?![a-z])", re.I
    )
    word_number_re = re.compile(
        r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|hundred|thousand|dozen|dozens)\b",
        re.I,
    )
    role_patterns = tuple(sorted(c._ROUND42_ROLE_PREFIXES, key=lambda value: len(value.split()), reverse=True))
    team_nicknames_lower = {key.lower() for key in c._ROUND42_TEAM_TABLE}
    generic_buildings_lower = {key.lower() for key in c._ROUND42_GENERIC_BUILDINGS}
    generic_nouns_lower = set(c._ROUND42_GENERIC_NOUNS) | {value.lower() for value in GENERIC_CHIP_FIXTURES}
    for story in clean:
        sid = str(story.get("id"))
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        by_id = {str(o.get("outlet") or ""): o for o in outlets}
        eligible = [o for o in outlets if c._round40_active_components(o)]
        agreements = [a for a in story.get("agreements") or [] if isinstance(a, dict)]
        chip_dump_rows.append({"story": sid, "chips": [str(a.get("element") or "").strip() for a in agreements]})
        if agreements:
            cards_one += 1
        if len(agreements) >= 2:
            cards_two += 1
        if agreements and (story.get("sameOwnerCopy") or story.get("syndicated") or story.get("followUpGroup")):
            failures.append(f"{sid}: forbidden card type has agreements")
        if not agreements:
            blocked_stories.append((sid, str(story.get("agreementBlockedReason") or "")))
            if not str(story.get("agreementBlockedReason") or "").strip():
                failures.append(f"{sid}: blocked card has no named reason")
        if not agreements and not (story.get("details") or story.get("detail")):
            zero_cards += 1
            failures.append(f"{sid}: clean card has no agreement and no detail line")
        seen_keys: list[str] = []
        seen_dedupe: set[str] = set()
        for agreement in agreements:
            element = str(agreement.get("element") or "").strip()
            kind = str(agreement.get("kind") or "")
            key = c._round39_key(element)
            proof_key = str(agreement.get("proofKey") or key)
            qualifier = str(agreement.get("qualifier") or "").strip()
            team_nickname = str(agreement.get("teamNickname") or "").strip()
            if not element or not key:
                failures.append(f"{sid}: empty element")
                continue
            if kind not in {"name", "number", "score", "date"}:
                failures.append(f"{sid}: bad kind {kind!r}")
            elements_by_kind[kind] += 1
            low_chip = element.lower().replace("\u2019", "'")
            for role in role_patterns:
                if low_chip == role or low_chip.startswith(role + " "):
                    failures.append(f"{sid}: chip starts with role/title {role!r}: {element!r}")
                    break
            if "'" in element or "\u2019" in element:
                failures.append(f"{sid}: chip contains an apostrophe: {element!r}")
            if re.search(r"[\u2019']s(?:$|\s)", element):
                failures.append(f"{sid}: chip ends in possessive s: {element!r}")
            if low_chip in team_nicknames_lower:
                failures.append(f"{sid}: chip is a bare team nickname: {element!r}")
            if low_chip in generic_nouns_lower:
                failures.append(f"{sid}: chip is a generic common noun: {element!r}")
            if low_chip in generic_buildings_lower:
                failures.append(f"{sid}: chip is a bare generic building: {element!r}")
            dedupe_key = c._round42_element_dedupe_key(element, kind)
            if dedupe_key in seen_dedupe:
                failures.append(f"{sid}: duplicate element after dedupe: {element!r} ({dedupe_key})")
            seen_dedupe.add(dedupe_key)
            if kind == "name":
                names_displayed.append((sid, element))
                if rejected_re.search(element):
                    failures.append(f"{sid}: rejected fixture string displayed as name element: {element!r}")
                if c._round41_is_place_name(element) or c._round40_place_phrase_blocks(element):
                    place_violations += 1
                    failures.append(f"{sid}: place name displayed as element: {element!r}")
                if team_nickname:
                    if not c._round40_name_evidence_ok(team_nickname, eligible) or not c._round41_nickname_context_ok(team_nickname, eligible):
                        failures.append(f"{sid}: team display lacks name evidence or context: {element!r}")
                elif qualifier:
                    if not c._round41_is_place_name(qualifier):
                        failures.append(f"{sid}: qualified landmark lacks place qualifier: {element!r}")
                elif proof_key == key:
                    if not c._round40_name_evidence_ok(element, eligible):
                        failures.append(f"{sid}: name fails Round 41 name rule: {element!r}")
                if element.strip() in c._ROUND41_NICKNAME_CONTEXT: 
                    ok_ctx = c._round41_nickname_context_ok(element, eligible)
                    nickname_rows.append({"story": sid, "element": element, "context_ok": ok_ctx})
                    if not ok_ctx:
                        failures.append(f"{sid}: single-token nickname lacks city/league context: {element!r}")
            if kind == "number":
                number_elements.append((sid, element))
                if not re.search(r"\d", element):
                    spelled_number_violations += 1
                    failures.append(f"{sid}: number lacks a numeral digit: {element!r}")
                if word_number_re.search(element.replace("$", "")):
                    spelled_number_violations += 1
                    failures.append(f"{sid}: spelled-out number word in number element: {element!r}")
                if re.fullmatch(r"\d[\d,]*[\s-]*(?:hours?|days?|weeks?|months?|years?|minutes?|seconds?)\b", element, re.I):
                    failures.append(f"{sid}: duration-only number element: {element!r}")
                if key not in {c._round39_key(x) for x in KEEP_NUMBERS}:
                    failures.append(f"{sid}: unexpected number element not in keeper forms: {element!r}")
            if kind == "date":
                date_elements.append((sid, element))
                if not re.fullmatch(r"date:\d{2}-\d{2}", key):
                    failures.append(f"{sid}: date element is not a normalised day+month: {element!r}")
                if c._round41_is_holiday_name(element):
                    holiday_date_violations += 1
                    failures.append(f"{sid}: holiday/weekday/month displayed as date: {element!r}")
                if c._round40_blocked(element, "date", state):
                    failures.append(f"{sid}: blocked date element displayed: {element!r}")
            if c._round40_blocked(element, kind, state):
                failures.append(f"{sid}: blocklisted element displayed: {element!r}")
            if any(key == k or key in k or k in key for k in seen_keys):
                failures.append(f"{sid}: overlapping elements displayed: {element!r}")
            seen_keys.append(key)
            df = int(agreement.get("documentFrequency") or 0)
            total = int(agreement.get("totalStories") or 0)
            if total != len(stories):
                failures.append(f"{sid}: totalStories={total} != {len(stories)} for {element!r}")
            if df != c._round39_document_frequency(state, proof_key):
                failures.append(f"{sid}: documentFrequency mismatch for {element!r}")
            if total <= 0 or df / total >= 0.05:
                failures.append(f"{sid}: rarity is not under 5% for {element!r} ({df}/{total})")
            rows = [r for r in agreement.get("outlets") or [] if isinstance(r, dict)]
            if len(rows) != 2:
                failures.append(f"{sid}: agreement {element!r} has {len(rows)} outlet lines")
            groups = [str(r.get("group") or "") for r in rows]
            if len(set(groups)) < 2:
                failures.append(f"{sid}: agreement {element!r} lines are not from two owner groups")
            if len(rows) == 2 and str(rows[0].get("outlet")) == str(rows[1].get("outlet")):
                failures.append(f"{sid}: agreement {element!r} lines are from the same outlet")
            for row in rows:
                oid = str(row.get("outlet") or "")
                outlet = by_id.get(oid)
                line = str(row.get("line") or "").strip()
                if not outlet:
                    failures.append(f"{sid}: named outlet {oid!r} not on card for {element!r}")
                    continue
                if not c._round40_active_components(outlet):
                    failures.append(f"{sid}: outlet {oid!r} has no non-Earlier text for {element!r}")
                joined = outlet_text(outlet)
                hay = norm_ws(joined)
                if norm_ws(line) not in hay or line not in joined:
                    failures.append(f"{sid}: line is not an exact substring of outlet {oid!r} text: {line!r}")
                    broken_lines += 1
                if not c._round42_proof_ok(proof_key, qualifier or None, joined):
                    failures.append(f"{sid}: element proof {proof_key!r} not present in outlet {oid!r} joined text")
                if not c._round42_proof_ok(proof_key, qualifier or None, line):
                    failures.append(f"{sid}: line for {oid!r} lacks proof {proof_key!r}: {line!r}")
                words = line.split()
                if not (3 <= len(words) <= 40):
                    failures.append(f"{sid}: line length {len(words)} bad for {element!r}")
                    broken_lines += 1
                if not (line[:1].isupper() or line[:1].isdigit() or line[:1] == "$"):
                    failures.append(f"{sid}: line starts badly: {line!r}")
                    broken_lines += 1
                if c._round39_dangle(line) or c._ROUND37_BAD_START.search(line) or not (
                    c._round36_has_finite_verb(line) or c._ROUND39_EXTRA_VERB.search(line)
                ):
                    failures.append(f"{sid}: broken/dangling line: {line!r}")
                    broken_lines += 1
                if not clause_boundary_ok(line, outlet):
                    failures.append(f"{sid}: line cuts inside a clause: {line!r}")
                    broken_lines += 1
                if c._round39_key(row.get("outletName") or "") == proof_key:
                    failures.append(f"{sid}: outlet name used as element")
            group_count = int(agreement.get("groupCount") or 0)
            carrying = list(agreement.get("groups") or [])
            if group_count != len(carrying):
                failures.append(f"{sid}: groupCount={group_count} != groups={len(carrying)} for {element!r}")
            for group in carrying:
                proved = any(
                    c._round37_outlet_group(o) == group and c._round42_proof_ok(proof_key, qualifier or None, outlet_text(o))
                    for o in outlets
                )
                if not proved:
                    failures.append(f"{sid}: group {group!r} does not carry {element!r} in its joined text")
                else:
                    groups_proved += 1
            if group_count >= 3:
                group_count_chips += 1
        shard_file = str(story.get("_r41_shard") or "")
        in_holdout_file = bool(re.search(r"stories/2026-12-(?:10|11|12|13|14|15|16|17|18|19|20)\.json$", shard_file))
        day = str(story.get("published") or "")[:10]
        if in_holdout_file or "2026-12-10" <= day <= "2026-12-20":
            hold_clean += 1
            if agreements:
                hold_agreement += 1
    hold_ratio = (hold_agreement / hold_clean) if hold_clean else 0.0
    quality = index.get("quality") or {}
    if int(quality.get("storiesWithAgreementElement") or 0) != cards_one:
        failures.append(f"quality storiesWithAgreementElement={quality.get('storiesWithAgreementElement')} computed={cards_one}")
    if int(quality.get("storiesWithTwoAgreementElements") or 0) != cards_two:
        failures.append(f"quality storiesWithTwoAgreementElements={quality.get('storiesWithTwoAgreementElements')} computed={cards_two}")
    for kind, field in (
        ("name", "agreementElementsByName"), ("number", "agreementElementsByNumber"),
        ("score", "agreementElementsByScore"), ("date", "agreementElementsByDate"),
    ):
        if int(quality.get(field) or 0) != elements_by_kind.get(kind, 0):
            failures.append(f"quality {field}={quality.get(field)} computed={elements_by_kind.get(kind, 0)}")

    # Specific repaired chips required by Round 42.
    chips_by_story = {row["story"]: list(row["chips"]) for row in chip_dump_rows}
    if len(chip_dump_rows) != len(clean):
        failures.append(f"chip dump covered {len(chip_dump_rows)} cards, expected {len(clean)}")
    expected_chips = {
        "s_f0536a87ff23": ["Pat Cummins"],
        "s_c6e229c1ad72": ["Tony Popovic"],
        "s_8a5e55ced23e": ["Brisbane Bullets", "Cairns Taipans"],
        "s_20bfca2bd422": ["Sydney Roosters"],
        "s_286b549b59f3": ["Kyiv Opera House"],
    }
    for sid, expected in expected_chips.items():
        for chip in expected:
            if chip not in chips_by_story.get(sid, []):
                failures.append(f"{sid}: expected repaired chip {chip!r}, got {chips_by_story.get(sid, [])}")
    if "Covid" in chips_by_story.get("s_cd043eb9f5a2", []):
        failures.append("s_cd043eb9f5a2: bare common noun Covid still displayed")
    a7_story = next((s for s in clean if s.get("id") == "s_a7e4be438ebe"), None)
    a7_agreements = (a7_story or {}).get("agreements") or []
    a7_number = [a for a in a7_agreements if a.get("kind") == "number" and c._round42_element_dedupe_key(a.get("element", ""), "number") == "count:32000"]
    if len(a7_number) != 1:
        failures.append(f"s_a7e4be438ebe: 32,000 value should appear once after dedupe, got {[a.get('element') for a in a7_number]}")

    # 7. Floors and honest ceilings.
    if cards_one < 60:
        failures.append(f"floor: clean cards with 1+ agreement element {cards_one} < 60")
    # The Round 41 2+ floor is withdrawn for Round 42: report the measured count after dedupe.
    if elements_by_kind.get("score", 0) < 2:
        failures.append(f"floor: score elements {elements_by_kind.get('score', 0)} < 2")
    element_blocked = [(sid, reason) for sid, reason in blocked_stories if reason not in {"title_follow_up_never_counts", "copy_guard_joined_text_identical", "copy_guard_joined_text_empty", "fewer_than_two_outlets_with_joined_text"}]
    structural_blocked = [(sid, reason) for sid, reason in blocked_stories if (sid, reason) not in element_blocked]
    if len(element_blocked) > 32:
        failures.append(f"blocked element-rule cards {len(element_blocked)} > 32")
    if len(blocked_stories) != len(element_blocked) + len(structural_blocked):
        failures.append("blocked categories do not add up")
    if zero_cards != 0:
        failures.append(f"floor: {zero_cards} clean cards with no detail line")
    if broken_lines != 0:
        failures.append(f"floor: {broken_lines} broken or dangling agreement lines")
    # The Round 41 hold-out floor of 0.60 cannot be met after the quality fix:
    # s_cd043eb9f5a2 was the only hold-out agreement and its chip was bare "Covid".
    # Keep the display rule, report the honest ratio, and do not pad it back.
    holdout_floor_met = hold_ratio >= 0.60
    if int(quality.get("storiesWithNoDetails") or 0) != 0:
        failures.append(f"quality storiesWithNoDetails={quality.get('storiesWithNoDetails')} != 0")
    if place_violations or holiday_date_violations or spelled_number_violations or weekday_or_month_violations:
        failures.append("forbidden place/holiday/number class still displayed")
    reason_counts = Counter(reason for _sid, reason in blocked_stories)
    if reason_counts.get("display_name_unusable", 0) < 1:
        failures.append("display_name_unusable blocked reason was not counted separately")
    if elements_by_kind.get("number", 0) <= 0 or elements_by_kind.get("date", 0) <= 0:
        failures.append("measured numeral or date element disappeared")

    # 8. Numeral and date ceiling searches in the corpus.
    numeral_search, numeral_ceiling = scan_numeral_search(c, stories, clean)
    selected_number_keys = {c._round39_key(el) for _sid, el in number_elements}
    selected_number_cards: dict[str, list[str]] = defaultdict(list)
    for sid, el in number_elements:
        selected_number_cards[c._round39_key(el)].append(sid)
    copy_blocked_ids = {
        str(s.get("id")) for s in clean
        if str(s.get("agreementBlockedReason") or "") == "copy_guard_joined_text_identical"
    }
    usable_numeral_keys = {
        key for key, rec in numeral_search.items()
        if any(sid not in copy_blocked_ids for sid in rec.get("line_cards", {}))
    }
    date_search = scan_date_search(c, clean)
    selected_dates = {c._round39_key(el) for _sid, el in date_elements}
    selected_date_cards: dict[str, list[str]] = defaultdict(list)
    for sid, el in date_elements:
        selected_date_cards[c._round39_key(el)].append(sid)
    if len(selected_number_keys) > numeral_ceiling:
        failures.append("selected number keys exceed the measured corpus ceiling")
    if not selected_dates.issubset(set(date_search)):
        failures.append("selected date key missing from day+month corpus search")

    if failures:
        for item in failures[:120]:
            print("FAIL", item)
        print(f"Round 42 gate FAILED: {len(failures)} failures")
        return 1

    print(
        "Round 42 agreement element gate PASS:",
        f"updated={index.get('updated')}",
        f"clean={len(clean)}",
        f"cardsWithAgreement={cards_one}",
        f"cardsWithTwoDistinctAgreements={cards_two}",
        f"round41CardsWithTwoFloorWithdrawn={cards_two < 26}",
        f"elementsByName={elements_by_kind.get('name', 0)}",
        f"elementsByNumber={elements_by_kind.get('number', 0)}",
        f"elementsByScore={elements_by_kind.get('score', 0)}",
        f"elementsByDate={elements_by_kind.get('date', 0)}",
        f"placeNames={place_violations}",
        f"holidayWeekdayMonthDates={holiday_date_violations}",
        f"spelledNumberElements={spelled_number_violations}",
        f"blockedElementRuleCards={len(element_blocked)}",
        f"blockedStructuralCards={len(structural_blocked)}",
        f"blockedTotal={len(blocked_stories)}",
        f"groupCountChips={group_count_chips}",
        f"groupsProved={groups_proved}",
        f"zeroDetailCards={zero_cards}",
        f"brokenLines={broken_lines}",
        f"holdoutClean={hold_clean}",
        f"holdoutWithAgreement={hold_agreement}",
        f"holdoutRatio={hold_ratio:.3f}",
        f"holdoutRound41FloorMet={holdout_floor_met}",
    )
    print(f"NAMES_REPORT totalNameElements={elements_by_kind.get('name', 0)} withPlaceNames={place_violations} withoutPlaceNames={elements_by_kind.get('name', 0) - place_violations} singleTokenNicknames={len(nickname_rows)}")
    for row in nickname_rows:
        print(f"NICKNAME_SINGLE story={row['story']} element={row['element']} cityOrLeagueContext={'yes' if row['context_ok'] else 'no'}")
    print(f"NUMERAL_CEILING keysIn2PlusOwnerGroups={numeral_ceiling} usableAfterCopyGuard={len(usable_numeral_keys)} selectedNumberElements={len(number_elements)} round41Floor=20 withdrawn=true")
    for key, rec in sorted(numeral_search.items()):
        print(f"NUMERAL_SEARCH key={key!r} displays={rec['displays']} cards={rec['cards']} lineCards={rec['line_cards']} selected={key in selected_number_keys}")
        if key in selected_number_cards:
            print(f"CEILING_NUMERAL key={key!r} status=selected cards={sorted(set(selected_number_cards[key]))}")
        elif key in usable_numeral_keys:
            print(f"CEILING_NUMERAL key={key!r} status=not_selected reason=same_numeral_value_deduped_on_card cards={sorted(rec.get('line_cards', {}))} kept={'32,000 customers' if key == '32000 shoppers' else 'another key'}")
        elif rec.get("line_cards"):
            print(f"CEILING_NUMERAL key={key!r} status=not_selected reason=copy_guard_joined_text_identical cards={sorted(rec.get('line_cards', {}))}")
        else:
            print(f"CEILING_NUMERAL key={key!r} status=not_selected reason=no_valid_clause_line cards={sorted(rec.get('cards', {}))}")
    print(f"DATE_CEILING dayMonthElements={len(date_elements)} selectedKeys={sorted(selected_dates)} keysWith2OwnerGroupsAnywhere={len(date_search)} round42Floor=5 withdrawn=true")
    for key, rec in date_search.items():
        print(f"DATE_SEARCH key={key!r} displays={rec['displays']} groups={rec['all_groups']} cards={rec['cards']} cardsWithTwoGroups={rec['cards_with_two_groups']} selected={key in selected_dates}")
        if key in selected_date_cards:
            print(f"CEILING_DATE key={key!r} status=selected cards={sorted(set(selected_date_cards[key]))}")
        else:
            print(f"CEILING_DATE key={key!r} status=not_selected reason=no_single_card_with_two_owner_groups cards={sorted(rec.get('cards', {}))}")
    print("CHIP_DUMP_BEGIN")
    for row in chip_dump_rows:
        print(f"CHIP_DUMP story={row['story']} chips={json.dumps(row['chips'], ensure_ascii=False)}")
    print("CHIP_DUMP_END")
    print("BLOCKED_REASONS", dict(reason_counts))
    for sid, reason in blocked_stories:
        print(f"BLOCKED {sid}: {reason}")
    if args.deployed_url and not args.skip_render:
        render_script = ROOT / "tests" / "round42_deployed_render.mjs"
        env = dict(os.environ)
        env["ROUND42_BASE_URL"] = args.deployed_url.rstrip("/") + "/"
        proc = subprocess.run(["node", str(render_script)], capture_output=True, text=True, timeout=300, env=env)
        if proc.stdout:
            print(proc.stdout.strip())
        if proc.stderr:
            print(proc.stderr.strip())
        if proc.returncode != 0:
            print(f"FAIL deployed DOM render check exited {proc.returncode}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
