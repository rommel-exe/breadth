#!/usr/bin/env python3
"""Round 26 fact support truth gate (Round 28: distinct reports).

Each fact shows a support count. The count must equal the number of distinct
non-empty snippets that support the fact, never the number of mastheads.
Empty-snippet rows cannot support a fact. Run against local data or with
--deployed-url for live data.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"

STOP = set("""
a an the and or but if as at by for from in into of on onto over to with within without after before
during while when where which who whom whose what how why than then there here is are was were be been
being has have had do does did will would can could may might must should not no nor so yet also just
about around against between among through across under above below up down out off again further once
more most less least very too only own same such both each few many much some any all other another new
latest amid ahead says said show shows report reports finds find revealed reveals this that these those
its their his her our your my me we you they he she it them us i
""".split())

NAME_ALIASES = {
    "chinese": "china", "israeli": "israel", "tasmanian": "tasmania",
    "lebanese": "lebanon", "cuban": "cuba", "american": "america",
    "australian": "australia", "ukrainian": "ukraine", "russian": "russia",
    "serbian": "serbia", "bangladeshi": "bangladesh",
}
LIVE_MARKERS = re.compile(r"\bfollow live\b|\blive blog\b|\blive updates?\b", re.I)


def tokens(text: str) -> list[str]:
    lowered = str(text or "").lower().replace("\u2019", "'")
    return [
        word for word in re.findall(r"[a-z0-9]+", lowered)
        if word not in STOP and len(word) > 1
    ]


def coverage(fact: str, text: str) -> float:
    fact_tokens = set(tokens(fact))
    if not fact_tokens:
        return 0.0
    return len(fact_tokens & set(tokens(text))) / len(fact_tokens)


def numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", str(text or "")))


def proper_names(text: str) -> set[str]:
    found: set[str] = set()
    raw = str(text or "").replace("\u2019", "'")
    skip = {"the", "a", "an", "this", "that", "it", "in", "on", "at", "as", "but", "and", "for", "from", "with", "after", "before", "police", "one", "two", "three"}
    for match in re.finditer(r"[A-Z][A-Za-z'-]+", raw):
        word = match.group(0)
        key = word.lower().strip("'-")
        key = re.sub(r"'s$", "", key)
        if key in skip:
            continue
        key = NAME_ALIASES.get(key, key)
        if len(key) >= 3:
            found.add(key)
    return found


def outlet_text(outlet: dict) -> str:
    return " ".join([str(outlet.get("headline") or ""), str(outlet.get("snippet") or "")])


def outlet_supports(fact: str, outlet: dict) -> bool:
    text = outlet_text(outlet)
    if LIVE_MARKERS.search(text):
        return False
    cov = coverage(fact, text)
    if cov < 0.5:
        return False
    fact_numbers = numbers(fact)
    if fact_numbers and not fact_numbers <= numbers(text):
        return False
    if cov >= 0.68:
        return True
    fact_names = proper_names(fact)
    if fact_names:
        need = max(1, math.ceil(len(fact_names) / 2))
        if len(fact_names & proper_names(text)) < need:
            return False
    return True


def copy_key(outlet: dict) -> str:
    return re.sub(r"\s+", " ", str(outlet.get("snippet") or "")).strip().lower()


def clean_cards(stories: list[dict]) -> list[dict]:
    return [
        story for story in stories
        if int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    ]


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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    stories = load_deployed(args.deployed_url) if args.deployed_url else load_local()
    clean = clean_cards(stories)
    failures: list[str] = []
    fact_count = 0
    duplicate_cards = 0
    for story in clean:
        sid = str(story.get("id") or "")
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        copy_count = len({key for o in outlets if (key := copy_key(o))})
        if len([o for o in outlets if copy_key(o)]) > copy_count:
            duplicate_cards += 1
        if story.get("copyCount") != copy_count:
            failures.append(f"{sid}: copyCount {story.get('copyCount')} != distinct snippets {copy_count}")
        support = {
            str(item.get("fact") or ""): item
            for item in story.get("sharedFactSupport") or []
            if isinstance(item, dict)
        }
        for fact in story.get("sharedFacts") or []:
            fact = str(fact or "")
            if not fact.strip():
                continue
            fact_count += 1
            verified_keys = {
                key for outlet in outlets
                if (key := copy_key(outlet))
                and outlet_supports(fact, outlet)
            }
            verified = len(verified_keys)
            item = support.get(fact) or {}
            stated = int(item.get("reports") if item.get("reports") is not None else item.get("outlets") or 0)
            stated_total = int(item.get("reportsTotal") if item.get("reportsTotal") is not None else item.get("total") or 0)
            if stated != verified:
                failures.append(f"{sid}: stated reports {stated} != verified distinct reports {verified}: {fact[:90]}")
            if stated_total != copy_count:
                failures.append(f"{sid}: stated reportsTotal {stated_total} != copyCount {copy_count}: {fact[:90]}")
            if verified < 2:
                failures.append(f"{sid}: fewer than 2 distinct reports support shared fact ({verified}): {fact[:90]}")
            if int(item.get("outlets") or 0) != stated or int(item.get("total") or 0) != stated_total:
                failures.append(f"{sid}: legacy outlets/total fields disagree with report counts: {item}")
            for outlet in outlets:
                if not copy_key(outlet) and outlet_supports(fact, outlet):
                    # Headline can contain words from the fact, but the empty
                    # snippet row must never be in the count.
                    if copy_key(outlet) in verified_keys:
                        failures.append(f"{sid}: empty-snippet row counted: {outlet.get('outlet')}")
    for sid, needle in (("s_05f4c9819910", "Hometown heroes"), ("s_866f55b85ae9", "Fresh analysis"), ("s_b617c45e9bb0", "Hazlewood wicket")):
        story = next((x for x in clean if str(x.get("id")) == sid), {})
        check_facts = " ".join(str(f) for f in story.get("sharedFacts") or [])
        if needle.lower() in check_facts.lower():
            failures.append(f"{sid}: removed Round 27 fact is still shared: {needle}")
    by_id = {str(s.get("id")): s for s in clean}
    poirier = by_id.get("s_27011636a132") or {}
    if poirier.get("outletCount") != 6 or poirier.get("copyCount") != 2:
        failures.append(f"Poirier card expected 6 outlets and 2 reports, got {poirier.get('outletCount')} / {poirier.get('copyCount')}")
    print(
        f"Round 26 fact support scan (Round 28 distinct-report fix): clean={len(clean)} facts={fact_count} "
        f"duplicate-copy cards={duplicate_cards}"
    )
    if failures:
        print(f"Round 26 fact support truth gate FAILED ({len(failures)} findings across {fact_count} facts):")
        for item in failures[:25]:
            print(" -", item)
        return 1
    print(
        f"Round 26 fact support truth gate PASS: {fact_count} facts across {len(clean)} clean cards; "
        "every stated count equals distinct non-empty supporting snippets and never mastheads"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
