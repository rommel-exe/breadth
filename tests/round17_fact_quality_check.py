#!/usr/bin/env python3
"""Round 17 compatibility entry point, superseded by the Round 18 gate.

Local mode (no args) runs the Round 18 fact gate against the saved snapshot.
Deployed mode (--deployed-url URL) checks the live deployed data and every
live shared fact and outlet detail with the Round 21 display rules, so it
works when the external collector adds fresh cards.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r17deployed", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def deployed_main(url: str) -> int:
    c = load_collector()
    stamp = str(__import__("time").time())
    base = url.rstrip("/") + "/"
    with urllib.request.urlopen(f"{base}data/index.json?fresh={stamp}", timeout=60) as response:
        index = json.load(response)
    quality = index.get("quality") or {}
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    for old in ("storiesWithTwoRealDetails",):
        check("old combined field remains absent", old not in quality)
    for key in ("storiesWithTwoSharedDetails", "storiesWithOneSharedPlusOutletDetail", "storiesWithNoSharedDetail"):
        check("index has " + key, isinstance(quality.get(key), int), str(quality.get(key)))
    check("deployed clean denominator keeps at least the 81 benchmark cards", int(quality.get("cleanMultiOutletCards") or 0) >= 81, str(quality.get("cleanMultiOutletCards")))

    stories: list[dict] = []
    for shard in index.get("shards", []):
        with urllib.request.urlopen(f"{base}data/{shard['file']}?fresh={stamp}", timeout=60) as response:
            payload = json.load(response)
        stories.extend(payload.get("stories") or [])
    clean = [
        story for story in stories
        if int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    ]
    check("deployed clean stories match index", len(clean) == int(quality.get("cleanMultiOutletCards") or -1), f"{len(clean)} vs {quality.get('cleanMultiOutletCards')}")
    checked_facts = 0
    checked_details = 0
    for story in stories:
        headline = str(story.get("headline") or "")
        facts = [str(f) for f in (story.get("sharedFacts") or []) if str(f).strip()]
        for fact in facts:
            checked_facts += 1
            check("live fact passes strict rules " + str(story.get("id")), c._round20_fact_ok(fact, headline) and c._round21_fact_ok(fact, headline), fact)
        detail = story.get("detail")
        if isinstance(detail, dict) and str(detail.get("text") or "").strip():
            text = str(detail.get("text") or "").strip()
            checked_details += 1
            check("live detail names outlet " + str(story.get("id")), bool(str(detail.get("outletName") or "").strip()), str(detail))
            detail_facts = [] if str(detail.get("source") or "") == "one-outlet fact" else facts
            check("live detail passes display rules " + str(story.get("id")), c._round21_display_ok(text, headline, detail_facts), text)

    if failures:
        print(f"Deployed Round 21 fact check FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:40]:
            print(" -", item)
        return 1
    print(f"Deployed Round 21 fact check PASS: {checks} checks; {len(clean)} clean cards; {checked_facts} shared facts; {checked_details} outlet details; X={quality.get('storiesWithTwoSharedDetails')}, Y={quality.get('storiesWithOneSharedPlusOutletDetail')}, Z={quality.get('storiesWithNoSharedDetail')}")
    return 0


def main() -> int:
    if "--deployed-url" in sys.argv:
        idx = sys.argv.index("--deployed-url")
        url = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else "https://rommel-exe.github.io/breadth/"
        return deployed_main(url)
    spec = importlib.util.spec_from_file_location("round18_gate", ROOT / "tests" / "round18_fact_quality_check.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.main()


if __name__ == "__main__":
    raise SystemExit(main())
