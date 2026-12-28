#!/usr/bin/env python3
"""Round 27 empty-snippet support gate (Round 28: report counts)."""
from __future__ import annotations

import argparse
import importlib.util
import json
import urllib.request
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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    c = load_collector()
    stories = load_deployed(args.deployed_url) if args.deployed_url else load_local()
    failures = []
    fact_count = 0
    clean_cards = 0
    empty_rows = 0
    for story in stories:
        if (
            int(story.get("outletCount") or 0) <= 1
            or story.get("sameOwnerCopy")
            or story.get("syndicated")
            or story.get("nonNews")
        ):
            continue
        clean_cards += 1
        sid = str(story.get("id") or "")
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        copy_count = len({key for o in outlets if (key := c._round28_copy_key(o))})
        if story.get("copyCount") != copy_count:
            failures.append(f"{sid}: copyCount {story.get('copyCount')} != distinct snippets {copy_count}")
        for outlet in outlets:
            if not c._round28_copy_key(outlet):
                empty_rows += 1
                if not outlet.get("headlineOnly"):
                    failures.append(f"{sid}: empty-snippet row {outlet.get('outlet')} lacks headlineOnly")
        support_by_fact = {
            str(item.get("fact") or ""): item
            for item in story.get("sharedFactSupport") or []
            if isinstance(item, dict)
        }
        for fact in story.get("sharedFacts") or []:
            fact = str(fact)
            fact_count += 1
            verified_reports = set()
            for outlet in outlets:
                key = c._round28_copy_key(outlet)
                if not key:
                    continue
                if c._round27_primary_supports(fact, outlet):
                    verified_reports.add(key)
            verified = len(verified_reports)
            item = support_by_fact.get(fact) or {}
            reported = int(item.get("reports") if item.get("reports") is not None else item.get("outlets") or 0)
            reported_total = int(item.get("reportsTotal") if item.get("reportsTotal") is not None else item.get("total") or 0)
            if reported != verified:
                failures.append(f"{sid}: reported {reported} reports but distinct supporting snippets={verified}: {fact[:140]}")
            if reported_total != copy_count:
                failures.append(f"{sid}: reported total {reported_total} != copyCount {copy_count}: {fact[:140]}")
            if verified < 2 or reported < 2:
                failures.append(f"{sid}: shared fact has fewer than 2 distinct supporting reports: {fact[:140]}")
            for outlet in outlets:
                if not c._round28_copy_key(outlet) and c._round27_primary_supports(fact, outlet):
                    # It can match words, but it must not enter the count.
                    if c._round28_copy_key(outlet) in verified_reports:
                        failures.append(f"{sid}: empty-snippet row counted in support: {outlet.get('outlet')}")
    if failures:
        print(f"Round 27 empty-snippet support gate FAILED ({len(failures)} problems):")
        for line in failures:
            print("FAIL:", line)
        return 1
    print(
        f"Round 27 empty-snippet support gate PASS: clean={clean_cards}; {fact_count} shared facts; "
        f"{empty_rows} empty-snippet rows flagged headlineOnly and excluded; support counts equal distinct reports"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
