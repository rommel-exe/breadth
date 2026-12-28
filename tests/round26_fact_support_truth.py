#!/usr/bin/env python3
"""Round 26 fact support truth gate.

Each fact shows a support count. The count must not be higher than the number
of outlets whose own text (headline, snippet and article text on that outlet)
contains the fact. Run against local data or with --deployed-url for live data.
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
    lowered = str(text or "").lower().replace("’", "'")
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
    raw = str(text or "").replace("’", "'")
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
    # Round 27: only the outlet's own displayed headline and snippet support a fact.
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
    over_count = 0
    over_two = 0
    examples: list[str] = []
    for story in clean:
        sid = str(story.get("id") or "")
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
            verified = sum(
                1 for outlet in story.get("outlets") or []
                if isinstance(outlet, dict) and outlet_supports(fact, outlet)
            )
            stated = int((support.get(fact) or {}).get("outlets") or 0)
            if stated > verified:
                failures.append(f"{sid}: stated {stated} > verified {verified}: {fact[:90]}")
                over_count += 1
                if stated >= verified + 2:
                    over_two += 1
                    if len(examples) < 8:
                        examples.append(f"{sid}: stated {stated}, verified {verified}")
            if stated != verified:
                failures.append(f"{sid}: stated {stated} != verified {verified}: {fact[:90]}")
            if verified < 2:
                failures.append(f"{sid}: one-outlet fact left in shared facts ({verified} primary outlet): {fact[:90]}")
            if not outlet_text(next((o for o in story.get("outlets") or [] if isinstance(o, dict)), {})).strip() and stated:
                failures.append(f"{sid}: empty outlet text counted: {fact[:90]}")
    for sid, needle in (("s_05f4c9819910", "Hometown heroes"), ("s_866f55b85ae9", "Fresh analysis"), ("s_b617c45e9bb0", "Hazlewood wicket")):
        story = next((x for x in clean if str(x.get("id")) == sid), {})
        check_facts = " ".join(str(f) for f in story.get("sharedFacts") or [])
        if needle.lower() in check_facts.lower():
            failures.append(f"{sid}: removed Round 27 fact is still shared: {needle}")
    print(
        f"Round 26 fact support scan: clean={len(clean)} facts={fact_count} "
        f"overstated={over_count} overstated_by_2_or_more={over_two}"
    )
    for line in examples:
        print(" example:", line)
    if failures:
        print(f"Round 26 fact support truth gate FAILED ({len(failures)} of {fact_count} facts):")
        for item in failures[:25]:
            print(" -", item)
        return 1
    print(
        f"Round 26 fact support truth gate PASS: {fact_count} checks across "
        f"{len(clean)} clean cards; every stated count is at or below verified outlet support"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
