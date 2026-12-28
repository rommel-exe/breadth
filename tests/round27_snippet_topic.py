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
"""Round 27 gate: an outlet snippet must share a distinctive subject word with the card or its own headline."""

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    c = load_collector()
    stories = load_deployed(args.deployed_url) if args.deployed_url else load_local()
    failures = []
    snippets = 0
    for story in stories:
        for outlet in story.get("outlets") or []:
            if not isinstance(outlet, dict):
                continue
            snippet = str(outlet.get("snippet") or "").strip()
            if not snippet:
                if not outlet.get("headlineOnly"):
                    failures.append(f"{story.get('id')} {outlet.get('outlet')} empty snippet row lacks headlineOnly flag")
                continue
            snippets += 1
            if not c._round27_snippet_topic_ok(story, outlet):
                reason = "reporter bio" if c._ROUND27_BIO_RE.search(snippet) else "no shared subject word"
                failures.append(
                    f"{story.get('id')} {outlet.get('outlet')} ({reason}) | card={story.get('headline')!r} "
                    f"| own={outlet.get('headline')!r} | snippet={snippet[:140]!r}"
                )
    if failures:
        print(f"Round 27 snippet topic gate FAILED ({len(failures)} off-topic snippets):")
        for line in failures:
            print("FAIL:", line)
        return 1
    print(f"Round 27 snippet topic gate PASS: {snippets} outlet snippets checked; no bios or off-topic short fragments")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
