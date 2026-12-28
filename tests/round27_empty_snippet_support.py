#!/usr/bin/env python3
from __future__ import annotations
import argparse, importlib.util, json, sys, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def load_collector():
    spec = importlib.util.spec_from_file_location("collector_r27", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    return c

def load_local():
    idx = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in idx.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(doc.get("stories", []))
    return stories

def fetch_json(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))

def load_deployed(base_url):
    base = base_url.rstrip("/")
    idx = fetch_json(base + "/data/index.json")
    stories = []
    for shard in idx.get("shards", []):
        doc = fetch_json(base + "/data/" + shard["file"])
        stories.extend(doc.get("stories", []))
    return stories
"""Round 27 gate: support counts may only use an outlet's own primary headline or snippet text.

An outlet with no headline and no snippet cannot support a shared fact, and a
fact support count may not exceed the outlets whose displayed headline/snippet
actually shares the fact's distinctive words.
"""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    c = load_collector()
    stories = load_deployed(args.deployed_url) if args.deployed_url else load_local()
    failures = []
    fact_count = 0
    clean_cards = 0
    for story in stories:
        if (
            int(story.get("outletCount") or 0) <= 1
            or story.get("sameOwnerCopy")
            or story.get("syndicated")
            or story.get("nonNews")
        ):
            continue
        clean_cards += 1
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        support_by_fact = {
            str(item.get("fact") or ""): int(item.get("outlets") or 0)
            for item in story.get("sharedFactSupport") or []
            if isinstance(item, dict)
        }
        for fact in story.get("sharedFacts") or []:
            fact = str(fact)
            fact_count += 1
            verified = sum(1 for outlet in outlets if c._round27_primary_supports(fact, outlet))
            reported = support_by_fact.get(fact, 0)
            empty_text = [
                o.get("outlet") for o in outlets
                if not str(o.get("headline") or "").strip() and not str(o.get("snippet") or "").strip()
            ]
            if reported > verified or (reported > 0 and not verified):
                failures.append(
                    f"{story.get('id')} reported {reported} but primary text supports {verified}; "
                    f"empty-text outlets={empty_text}: {fact[:140]}"
                )
            for outlet in outlets:
                if c._round27_primary_supports(fact, outlet) and not c._round27_primary_text(outlet).strip():
                    failures.append(f"{story.get('id')} counted empty outlet {outlet.get('outlet')}: {fact[:120]}")
    if failures:
        print(f"Round 27 empty-snippet support gate FAILED ({len(failures)} problems):")
        for line in failures:
            print("FAIL:", line)
        return 1
    print(
        f"Round 27 empty-snippet support gate PASS: clean={clean_cards}; {fact_count} shared facts; "
        "support counts match outlet primary headline/snippet text only"
    )
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
