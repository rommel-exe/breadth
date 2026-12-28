#!/usr/bin/env python3
"""Round 26 duplicate-event gate.

Two clean cards that share 2 or more outlets and the same main subject names
must be merged, or the older card must be dropped. The check reads local data
or live data with --deployed-url.
"""
from __future__ import annotations

import argparse
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"

KNOWN_EVENT_GROUPS = {
    "David Jones": ["s_01833c15849b", "s_c4bda534a137"],
    "Cuba": ["s_6cd6d86b2bb3", "s_f98448de4ff5"],
    "China chips": ["s_c845418a238f", "s_440c89741105"],
    "Sheikh Hasina": ["s_f032449133ae", "s_f2d8d0c00a98"],
    "Sydney to Hobart": ["s_8f515cea3fb5", "s_774de33b7493", "s_f4138280f691", "s_dd559cb40f03"],
    "Beyond the Valley": ["s_7c59c98f41e4", "s_0bd4c491ead6"],
}
STOP = set("""
the a an this that these those new old police us un uk pm mp ceo nsw nt wa sa qld png abc afl nrl bbl nbl
tv christmas boxing day monday tuesday wednesday thursday friday saturday sunday january february march april
may june july august september october november december
""".split())


def subject_names(story: dict) -> set[str]:
    text = str(story.get("headline") or "").replace("Syd-Hob", "Sydney Hobart")
    found: set[str] = set()
    for match in re.finditer(r"[A-Z][A-Za-z’'-]+(?:[ -][A-Z][A-Za-z’'-]+)*", text):
        for word in re.findall(r"[A-Za-z]+", match.group(0)):
            low = word.lower()
            if low in STOP or len(low) < 3:
                continue
            low = re.sub(r"(?:'s|ian|ians|ish)$", "", low)
            found.add(low)
    return found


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
    by_id = {str(story.get("id")): story for story in clean}
    failures: list[str] = []
    findings: list[str] = []

    for label, ids in KNOWN_EVENT_GROUPS.items():
        present = [sid for sid in ids if sid in by_id]
        if len(present) > 1:
            detail = ", ".join(f"{sid} ({by_id[sid].get('headline')})" for sid in present)
            failures.append(f"same-event cards still split for {label}: {detail}")
            findings.append(f"{label}: {', '.join(present)}")

    pairs: list[tuple[str, str]] = []
    for index, left in enumerate(clean):
        left_outlets = {str(o.get("outlet") or "") for o in left.get("outlets") or [] if isinstance(o, dict)}
        left_subjects = subject_names(left)
        for right in clean[index + 1:]:
            right_outlets = {str(o.get("outlet") or "") for o in right.get("outlets") or [] if isinstance(o, dict)}
            shared_outlets = left_outlets & right_outlets
            if len(shared_outlets) < 2:
                continue
            shared_subjects = left_subjects & subject_names(right)
            if len(shared_subjects) < 2:
                continue
            if left.get("followUpGroup") and left.get("followUpGroup") == right.get("followUpGroup"):
                continue
            pair = (str(left.get("id")), str(right.get("id")))
            pairs.append(pair)
            failures.append(
                "duplicate clean pair "
                f"{pair[0]} / {pair[1]} outlets={len(shared_outlets)} subjects={','.join(sorted(shared_subjects))}"
            )

    print(
        f"Round 26 duplicate event scan: clean={len(clean)} known_groups={len(KNOWN_EVENT_GROUPS)} "
        f"split_groups={sum(1 for label, ids in KNOWN_EVENT_GROUPS.items() if len([sid for sid in ids if sid in by_id]) > 1)} "
        f"generic_pairs={len(pairs)}"
    )
    for item in findings:
        print(" found:", item)
    for item in failures[:25]:
        print(" -", item)
    if failures:
        print(f"Round 26 duplicate event gate FAILED ({len(failures)} findings)")
        return 1
    print("Round 26 duplicate event gate PASS: no listed or generic duplicate clean card pair remains")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
