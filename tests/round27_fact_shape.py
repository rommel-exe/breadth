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
"""Round 27 gate: every shared fact needs a named subject and a finite verb."""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    c = load_collector()
    orig_spec = importlib.util.spec_from_file_location("round28_orig_for_r27shape", ROOT / "tests" / "round28_fact_originality.py")
    orig = importlib.util.module_from_spec(orig_spec)
    orig_spec.loader.exec_module(orig)
    stories = load_deployed(args.deployed_url) if args.deployed_url else load_local()
    failures = []
    fact_count = 0
    for story in stories:
        for fact in story.get("sharedFacts") or []:
            fact = str(fact)
            fact_count += 1
            max_run = max((orig.max_shared_run(fact, text) for o in story.get("outlets") or [] if isinstance(o, dict) for _, text in orig.outlet_texts(o)), default=0)
            if max_run > 6:
                failures.append(f"{story.get('id')} copied run={max_run} | {fact[:160]}")
            if not c._round27_fact_shape_ok(fact):
                failures.append(
                    f"{story.get('id')} names={sorted(c._round26_proper_names(fact))} "
                    f"finite_verb={c._round27_has_finite_verb(fact)} | {fact[:160]}"
                )
    if failures:
        print(f"Round 27 fact shape gate FAILED ({len(failures)} of {fact_count} facts):")
        for line in failures:
            print("FAIL:", line)
        return 1
    print(f"Round 27 fact shape gate PASS: {fact_count} shared facts have a named subject and a finite verb")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
