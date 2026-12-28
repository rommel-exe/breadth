#!/usr/bin/env python3
"""Round 40 agreement-element gate.

Checks the Round 39 display rules plus the Round 40 name, number, date and
blocked-card rules on local data or --deployed-url.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
BOUND = set(".,;:!?—–()[]\"'“”")

REJECT_NAMES = [
    "Urgent", "Damaging", "Wild", "Emergency", "Convicted", "Customers",
    "Elderly", "Expert", "Don't", "Supr", "Composed Cotton",
    "Accused Christmas Eve", "AI-supercharged", "Russian", "Cuban", "Dutch",
    "Israeli",
]
ACCEPT_NAMES = [
    "Altona Pier", "Boko Haram", "Jelena Dokic", "Matt Renshaw",
    "North West Shelf", "Boxing Day Test", "MCG", "Woodside", "Bunnings",
]
DEMONYMS = [
    "Russian", "Cuban", "Dutch", "Israeli", "Ukrainian", "Australian",
    "Chinese", "French", "British", "Indian", "Iranian", "Lebanese",
    "Brazilian",
]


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
        with urllib.request.urlopen(base + "data/index.json", timeout=60) as r:
            index = json.load(r)
        stories: list[dict] = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"], timeout=60) as r:
                doc = json.load(r)
            for story in doc.get("stories") or []:
                story["_r40_shard"] = shard["file"]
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
            story["_r40_shard"] = shard["file"]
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


def make_outlet(oid: str, name: str, group: str, headline: str, snippet: str, articles: list[dict] | None = None) -> dict:
    return {
        "outlet": oid,
        "outletName": name,
        "group": group,
        "headline": headline,
        "snippet": snippet,
        "link": "https://example.test/" + oid,
        "articles": articles or [{"headline": headline, "snippet": snippet, "link": "https://example.test/" + oid}],
    }


def make_story(outlets: list[dict], sid: str = "s_synthetic_r40") -> dict:
    return {"id": sid, "headline": "Synthetic Round 40 story", "outletCount": len(outlets), "outlets": outlets}


def pad_stories(main_story: dict, pad: int = 40) -> list[dict]:
    stories = [main_story]
    for i in range(pad):
        text = "Unrelated weather report for a quiet day."
        stories.append(
            {
                "id": f"s_pad_{i}",
                "headline": "Unrelated weather report",
                "outletCount": 1,
                "outlets": [make_outlet("pad-outlet", "Pad Outlet", "Pad Group", "Unrelated weather report", text)],
            }
        )
    return stories


def synthetic_state(c, main_story: dict, pad: int = 40) -> dict:
    state = c._round39_corpus_state(pad_stories(main_story, pad))
    state["total"] = pad + 1
    return state


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployed-url")
    args = ap.parse_args()
    spec = importlib.util.spec_from_file_location("collector_r40", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    index, stories, app_js = load(args.deployed_url)
    state = c._round39_corpus_state(stories)
    failures: list[str] = []

    # 1. Common-word list and name rules.
    if len(c._round40_common_words()) < 2000:
        failures.append(f"common word list too small: {len(c._round40_common_words())}")
    schools = [
        "Nathan Cleary", "Altona Pier", "Boko Haram", "Jelena Dokic",
        "Matt Renshaw", "North West Shelf", "Boxing Day Test", "MCG",
        "Woodside", "Bunnings",
    ]
    for name in REJECT_NAMES:
        if c._round40_name_ok(name, 5):
            failures.append(f"name rule accepted rejected fixture {name!r}")
        if c._round40_name_ok(name, 0):
            failures.append(f"name rule accepted rejected fixture without evidence {name!r}")
    for name in ACCEPT_NAMES:
        if not c._round40_name_ok(name, 5):
            failures.append(f"name rule rejected accepted fixture {name!r}")
        if c._round40_name_ok(name, 0):
            failures.append(f"name rule accepted accepted fixture without mid-sentence evidence {name!r}")
    for word in DEMONYMS:
        if not c._round40_is_demonym(word):
            failures.append(f"demonym rule missed {word!r}")
        if c._round40_name_ok(word, 5):
            failures.append(f"name rule accepted demonym {word!r}")
    for phrase in ("Urgent Response", "Damaging Winds", "With Tony Popovic", "Australia’s Riverland", "Nine David Jones"):
        if c._round40_name_ok(phrase, 5):
            failures.append(f"name rule accepted sentence-initial/common phrase {phrase!r}")
    for word in ("Prime Minister", "December", "Monday", "Christmas", "Boxing Day"):
        if c._round40_name_ok(word, 5):
            failures.append(f"name rule accepted blocked class {word!r}")

    # 2. Sentence-initial names cannot become elements; mid-sentence names can.
    initial_story = make_story([
        make_outlet("init1", "Init One", "Group Init A", "Daily update", "Zorblax announced a new plan today."),
        make_outlet("init2", "Init Two", "Group Init B", "Daily update", "Zorblax announced a new plan today."),
    ])
    elig_init = [o for o in initial_story["outlets"] if c._round40_active_components(o)]
    if c._round40_mid_sentence_groups("Zorblax", elig_init) != 0:
        failures.append("sentence-initial name gained mid-sentence evidence")
    if c._round40_name_ok("Zorblax", c._round40_mid_sentence_groups("Zorblax", elig_init)):
        failures.append("sentence-initial-only name passed name rule")
    mid_story = make_story([
        make_outlet("mid1", "Mid One", "Group Mid A", "Daily update", "The company Zorblax announced a new plan today."),
        make_outlet("mid2", "Mid Two", "Group Mid B", "Daily update", "Analysts said Zorblax announced a new plan today."),
    ])
    elig_mid = [o for o in mid_story["outlets"] if c._round40_active_components(o)]
    if c._round40_mid_sentence_groups("Zorblax", elig_mid) < 2:
        failures.append("mid-sentence name did not gain two-outlet evidence")
    mid_agreements = c._round40_build_agreements(mid_story, synthetic_state(c, mid_story))
    if not any(c._round39_key(a.get("element", "")) == c._round39_key("Zorblax") for a in mid_agreements):
        failures.append("mid-sentence single-token name did not make an agreement")

    # 3. Joined copy guard: identical joined rows stay blocked; different rows qualify.
    same_text = "Credit card details of 18,000 Electrolux customers were exposed in a data breach."
    identical_story = make_story([
        make_outlet("same1", "Same One", "Group Same A", "Electrolux breach", same_text),
        make_outlet("same2", "Same Two", "Group Same B", "Electrolux breach", same_text),
    ])
    if c._round40_copy_ok(identical_story):
        failures.append("copy guard accepted identical joined outlet text rows")
    if c._round40_build_agreements(identical_story, synthetic_state(c, identical_story)):
        failures.append("copy guard let identical joined text make an agreement")
    same_state = synthetic_state(c, identical_story)
    if c._round40_blocked_reason(identical_story, same_state) != "copy_guard_joined_text_identical":
        failures.append(f"identical joined text reason wrong: {c._round40_blocked_reason(identical_story, same_state)!r}")

    article_left = make_outlet(
        "left-outlet", "Left Paper", "Left Group", "Weather update",
        "The club confirmed the move on its website.",
        articles=[{
            "headline": "Coach confirms Nathan Cleary signs new deal with Bulldogs",
            "snippet": "The coach praised the signing.",
            "link": "https://example.test/left-article",
        }],
    )
    article_right = make_outlet(
        "right-outlet", "Right Paper", "Right Group", "League news",
        "The club said Nathan Cleary will join the Bulldogs next season.",
    )
    joined_story = make_story([article_left, article_right])
    if not c._round40_copy_ok(joined_story):
        failures.append("copy guard rejected distinct joined article text rows")
    joined_ags = c._round40_build_agreements(joined_story, synthetic_state(c, joined_story))
    target = [a for a in joined_ags if c._round39_key(a.get("element", "")) == c._round39_key("Nathan Cleary")]
    if not target:
        failures.append("joined-text copy card did not qualify on its joined text")
    else:
        rows = target[0]["outlets"]
        left = next((r for r in rows if r["outlet"] == "left-outlet"), None)
        if not left or "Nathan Cleary signs new deal" not in left["line"]:
            failures.append("joined-text line did not come from the article text")

    # 4. Blocklist preserved for the old generic examples.
    block_words = (
        "Australia", "Police", "Government", "Mr", "Ms", "Prime Minister",
        "New South Wales", "Sydney", "Monday", "December", "Christmas", "Boxing Day",
    )
    for word in block_words:
        if not c._round39_blocked(word, synthetic_state(c, mid_story)):
            failures.append(f"old blocklist did not block {word!r}")
        if not c._round40_blocked(word, "name", synthetic_state(c, mid_story)):
            failures.append(f"Round 40 name blocklist did not block {word!r}")

    # 5. Dates: month-day normalisation, bare month still blocked, dated days allowed.
    if c._round39_key("December 28") != c._round39_key("28 December"):
        failures.append("date normalisation December 28 != 28 December")
    date_state = synthetic_state(c, mid_story)
    if not c._round40_blocked("December", "date", date_state):
        failures.append("bare month was not blocked as a date")
    if c._round40_blocked("28 December", "date", date_state):
        failures.append("dated day 28 December was blocked")
    if c._round40_blocked("Christmas Day", "date", date_state):
        failures.append("dated holiday Christmas Day was blocked")
    if not c._round40_blocked("Christmas", "name", date_state):
        failures.append("holiday was not blocked as a name")
    date_story = make_story([
        make_outlet("d1", "Date One", "Group Date A", "Daily report", "The strike happened on December 28 in Melbourne."),
        make_outlet("d2", "Date Two", "Group Date B", "Daily report", "The strike happened on 28 December in Melbourne."),
    ])
    date_ags = c._round40_build_agreements(date_story, synthetic_state(c, date_story))
    if not any(a.get("kind") == "date" and c._round39_key(a.get("element", "")) == "date:12-28" for a in date_ags):
        failures.append("date normalisation did not make a date agreement")

    # 6. Numbers need a unit; bare numbers, years, clock times and street addresses do not qualify.
    bare = c._round39_extract_elements("The meeting starts at 14 in 2026 at 3:30 on 12 Main Street.")
    if any(kind == "number" for _value, kind in bare):
        failures.append(f"unitless/year/clock/address text made a number element: {bare}")
    unit_text = "The breach hit 75,000 customers after $11m and 21 people, a 24-year-old and 25 per cent."
    unit_nums = [value for value, kind in c._round39_extract_elements(unit_text) if kind == "number"]
    if len(unit_nums) < 5:
        failures.append(f"number extraction too narrow for real units: {unit_nums}")
    if c._round39_key("$11m") != c._round39_key("$11 million") or not c._round39_contains_key(c._round39_key("$11m"), "The debt is now $11 million."):
        failures.append("money normalisation $11m != $11 million")
    if c._round39_key("75,000 customers") != c._round39_key("75000 customers") or not c._round39_contains_key(c._round39_key("75,000 customers"), "The breach hit 75000 customers."):
        failures.append("comma number normalisation failed")
    if any(c._round40_blocked(word, "number", date_state) for word in ("2026", "3:30", "14 Main Street")):
        failures.append("year, clock time or street address was not blocked as a number")

    # 7. Three owner groups prove group count and chip markup.
    syn3 = make_story([
        make_outlet("t1", "T1", "Group One", "Daily update", "Coach said Nathan Cleary will play on Friday in Sydney."),
        make_outlet("t2", "T2", "Group Two", "Daily update", "Coach said Nathan Cleary is ready to play."),
        make_outlet("t3", "T3", "Group Three", "Daily update", "Fans hope Nathan Cleary can lead the team."),
    ])
    ags3 = c._round40_build_agreements(syn3, synthetic_state(c, syn3))
    hit3 = next((a for a in ags3 if c._round39_key(a.get("element", "")) == c._round39_key("Nathan Cleary")), None)
    if not hit3:
        failures.append("group count test: no agreement for three owner groups")
    elif int(hit3.get("groupCount") or 0) != 3:
        failures.append(f"group count test: groupCount={hit3.get('groupCount')} expected 3")
    if "groupCount >= 3" not in app_js or "element-group-count" not in app_js:
        failures.append("chip markup lacks proved group-count display rule")

    # 8. Deployed / local data gate.
    clean = [s for s in stories if is_clean(s)]
    cards_one = 0
    cards_two = 0
    elements_by_kind: Counter[str] = Counter()
    blocked_stories: list[tuple[str, str]] = []
    broken_lines = 0
    zero_cards = 0
    groups_proved = 0
    group_count_chips = 0
    hold_clean = 0
    hold_agreement = 0
    rejected_re = re.compile(
        r"(?<![a-z])(?:" + "|".join(re.escape(x.lower()) for x in REJECT_NAMES) + r")(?![a-z])",
        re.I,
    )
    for story in clean:
        sid = str(story.get("id"))
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        by_id = {str(o.get("outlet") or ""): o for o in outlets}
        eligible = [o for o in outlets if c._round40_active_components(o)]
        agreements = [a for a in story.get("agreements") or [] if isinstance(a, dict)]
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
        for agreement in agreements:
            element = str(agreement.get("element") or "").strip()
            kind = str(agreement.get("kind") or "")
            key = c._round39_key(element)
            if not element or not key:
                failures.append(f"{sid}: empty element")
                continue
            if kind not in {"name", "number", "score", "date"}:
                failures.append(f"{sid}: bad kind {kind!r}")
            elements_by_kind[kind] += 1
            if kind == "name":
                if rejected_re.search(element):
                    failures.append(f"{sid}: rejected fixture string displayed as name element: {element!r}")
                evidence = c._round40_mid_sentence_groups(element, eligible)
                if not c._round40_name_ok(element, evidence):
                    failures.append(f"{sid}: name fails Round 40 name rule: {element!r} (evidence={evidence})")
            if c._round40_blocked(element, kind, state):
                failures.append(f"{sid}: blocklisted element displayed: {element!r}")
            if any(key == k or key in k or k in key for k in seen_keys):
                failures.append(f"{sid}: overlapping elements displayed: {element!r}")
            seen_keys.append(key)
            df = int(agreement.get("documentFrequency") or 0)
            total = int(agreement.get("totalStories") or 0)
            if total != len(stories):
                failures.append(f"{sid}: totalStories={total} != {len(stories)} for {element!r}")
            if df != c._round39_document_frequency(state, element):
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
                earlier_comps = [t for t in outlet_components(outlet) if t.strip().lower().startswith("earlier:")]
                if earlier_comps and all(line in t for t in earlier_comps) and not any(line in t for t in outlet_components(outlet) if not t.strip().lower().startswith("earlier:")):
                    failures.append(f"{sid}: line came only from an Earlier outlet for {element!r}: {line!r}")
                    broken_lines += 1
                if not c._round39_contains_key(key, joined):
                    failures.append(f"{sid}: element {element!r} not present in outlet {oid!r} joined text")
                if not c._round39_contains_key(key, line):
                    failures.append(f"{sid}: line for {oid!r} lacks element {element!r}: {line!r}")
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
                if c._round39_key(row.get("outletName") or "") == key:
                    failures.append(f"{sid}: outlet name used as element")
            group_count = int(agreement.get("groupCount") or 0)
            carrying = list(agreement.get("groups") or [])
            if group_count != len(carrying):
                failures.append(f"{sid}: groupCount={group_count} != groups={len(carrying)} for {element!r}")
            for group in carrying:
                proved = any(
                    c._round37_outlet_group(o) == group and c._round39_contains_key(key, outlet_text(o))
                    for o in outlets
                )
                if not proved:
                    failures.append(f"{sid}: group {group!r} does not carry {element!r} in its joined text")
                else:
                    groups_proved += 1
            if group_count >= 3:
                group_count_chips += 1
        shard_file = str(story.get("_r40_shard") or "")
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
        ("name", "agreementElementsByName"),
        ("number", "agreementElementsByNumber"),
        ("score", "agreementElementsByScore"),
        ("date", "agreementElementsByDate"),
    ):
        if int(quality.get(field) or 0) != elements_by_kind.get(kind, 0):
            failures.append(f"quality {field}={quality.get(field)} computed={elements_by_kind.get(kind, 0)}")
    if cards_one < 60:
        failures.append(f"floor: clean cards with 1+ agreement element {cards_one} < 60")
    if cards_two < 26:
        failures.append(f"floor: clean cards with 2+ agreement elements {cards_two} < 26")
    if elements_by_kind.get("number", 0) < 25:
        failures.append(f"floor: number elements {elements_by_kind.get('number', 0)} < 25")
    if elements_by_kind.get("date", 0) < 5:
        failures.append(f"floor: dated-day elements {elements_by_kind.get('date', 0)} < 5")
    if elements_by_kind.get("score", 0) < 2:
        failures.append(f"floor: score elements {elements_by_kind.get('score', 0)} < 2")
    if len(blocked_stories) > 25:
        failures.append(f"floor: blocked clean cards {len(blocked_stories)} > 25")
    if zero_cards != 0:
        failures.append(f"floor: {zero_cards} clean cards with no detail line")
    if broken_lines != 0:
        failures.append(f"floor: {broken_lines} broken or dangling agreement lines")
    if hold_ratio < 0.60:
        failures.append(f"floor: hold-out agreement ratio {hold_ratio:.3f} < 0.60 ({hold_agreement}/{hold_clean})")
    if int(quality.get("storiesWithNoDetails") or 0) != 0:
        failures.append(f"quality storiesWithNoDetails={quality.get('storiesWithNoDetails')} != 0")

    if failures:
        for item in failures[:100]:
            print("FAIL", item)
        print(f"Round 40 gate FAILED: {len(failures)} failures")
        return 1
    print(
        "Round 40 agreement element gate PASS:",
        f"updated={index.get('updated')}",
        f"clean={len(clean)}",
        f"cardsWithAgreement={cards_one}",
        f"cardsWithTwoAgreements={cards_two}",
        f"elementsByName={elements_by_kind.get('name', 0)}",
        f"elementsByNumber={elements_by_kind.get('number', 0)}",
        f"elementsByScore={elements_by_kind.get('score', 0)}",
        f"elementsByDate={elements_by_kind.get('date', 0)}",
        f"blocked={len(blocked_stories)}",
        f"groupCountChips={group_count_chips}",
        f"groupsProved={groups_proved}",
        f"zeroDetailCards={zero_cards}",
        f"brokenLines={broken_lines}",
        f"holdoutClean={hold_clean}",
        f"holdoutWithAgreement={hold_agreement}",
        f"holdoutRatio={hold_ratio:.3f}",
    )
    reason_counts = Counter(reason for _sid, reason in blocked_stories)
    print("Blocked reasons:", dict(reason_counts))
    for sid, reason in blocked_stories:
        print(f"BLOCKED {sid}: {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
