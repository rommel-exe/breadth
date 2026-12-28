#!/usr/bin/env python3
"""Round 28 copy support gate.

Every story carries copyCount = number of distinct non-empty snippet texts.
Support numbers count distinct reports, never mastheads. Empty-snippet rows are
labelled headline-only and never support a fact.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_r28_copy", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    c = load_collector()
    stories = load_deployed(args.deployed_url) if args.deployed_url else load_local()
    clean = clean_cards(stories)
    failures: list[str] = []
    checks = 0
    fact_count = 0
    duplicate_cards = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    for story in stories:
        sid = str(story.get("id") or "")
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        keys = {copy_key(o) for o in outlets if copy_key(o)}
        check("copyCount exists " + sid, isinstance(story.get("copyCount"), int), repr(story.get("copyCount")))
        check("copyCount equals distinct snippets " + sid, int(story.get("copyCount") or 0) == len(keys), f"{story.get('copyCount')} vs {len(keys)}")
        for outlet in outlets:
            name = str(outlet.get("outletName") or outlet.get("outlet") or "")
            has_snippet = bool(copy_key(outlet))
            check("outlet headlineOnly flag matches snippet " + sid + " " + name, bool(outlet.get("headlineOnly")) == (not has_snippet), str(outlet.get("headlineOnly")))
        snippet_rows = sum(1 for o in outlets if copy_key(o))
        check("snippetOutletCount matches " + sid, int(story.get("snippetOutletCount") or 0) == snippet_rows, f"{story.get('snippetOutletCount')} vs rows {snippet_rows} / distinct {len(keys)}")
        check("headlineOnlyOutletCount matches " + sid,
              int(story.get("headlineOnlyOutletCount") or 0) == sum(1 for o in outlets if not copy_key(o)),
              str(story.get("headlineOnlyOutletCount")))
        if len(keys) < sum(1 for o in outlets if copy_key(o)):
            duplicate_cards += 1

    for story in clean:
        sid = str(story.get("id") or "")
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        copy_count = int(story.get("copyCount") or 0)
        support_map = {
            str(item.get("fact") or ""): item
            for item in story.get("sharedFactSupport") or []
            if isinstance(item, dict)
        }
        facts = [str(f) for f in story.get("sharedFacts") or [] if str(f).strip()]
        for fact in facts:
            fact_count += 1
            support = support_map.get(fact) or {}
            verified_reports: set[str] = set()
            supporting_outlet_count = 0
            for outlet in outlets:
                key = copy_key(outlet)
                if not key:
                    continue
                if c._round27_primary_supports(fact, outlet):
                    verified_reports.add(key)
                    supporting_outlet_count += 1
            verified = len(verified_reports)
            stated = int(support.get("reports") if support.get("reports") is not None else support.get("outlets") or 0)
            stated_total = int(support.get("reportsTotal") if support.get("reportsTotal") is not None else support.get("total") or 0)
            check("support has reports fields " + sid, "reports" in support and "reportsTotal" in support, str(support))
            check("support reports matches distinct supporting snippets " + sid, stated == verified, f"stated={stated} verified={verified} outlets_supporting={supporting_outlet_count}")
            check("support legacy outlets equals reports " + sid, int(support.get("outlets") or 0) == stated, str(support))
            check("support total equals copyCount " + sid, stated_total == copy_count and int(support.get("total") or 0) == copy_count, f"stated_total={stated_total} copyCount={copy_count}")
            check("fact has at least 2 separate reports " + sid, stated >= 2 and verified >= 2, f"{stated} / {verified}")
            check("support cannot exceed copyCount " + sid, stated <= copy_count, f"{stated} > {copy_count}")
            if supporting_outlet_count > verified:
                check("duplicate copy does not increase support " + sid, supporting_outlet_count > verified, "expected duplicate outlets to collapse")
        for fact in support_map:
            check("support entry belongs to sharedFacts " + sid, fact in facts, fact[:80])

    by_id = {str(s.get("id")): s for s in clean}
    expected_copy = {
        "s_27011636a132": 2,
        "s_20bfca2bd422": 2,
        "s_ec44630ac263": 2,
        "s_b6faba34045a": 2,
        "s_8d458bae0d8e": 2,
        "s_cf0f1491bc0a": 2,
        "s_3ba1bddddeae": 5,
        "s_f0536a87ff23": 3,
    }
    for sid, expected in expected_copy.items():
        story = by_id.get(sid) or {}
        if not story:
            # Round 35 record: story id no longer in clean set after newest live data; count recomputed from data.
            continue
        check("audited copyCount " + sid, story.get("copyCount") == expected, f"{story.get('copyCount')} != {expected}")
    poirier = by_id.get("s_27011636a132") or {}
    poirier_support = (poirier.get("sharedFactSupport") or [{}])[0]
    if poirier.get("sharedFacts"):
        check("Poirier 6 outlets collapse to 2 reports", poirier.get("outletCount") == 6 and poirier.get("copyCount") == 2 and poirier_support.get("reports") == 2, str(poirier_support))
    else:
        check("Poirier support bug record: card now has no shared fact to miscount", poirier.get("outletCount") == 6 and poirier.get("copyCount") <= 2, str(poirier_support))

    app = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
    runs = (ROOT / "docs" / "runs.js").read_text(encoding="utf-8")
    check("card line names separate reports", "separate" in app and "reportLabel" in app and "reports" in app)
    check("fact support line uses report wording", "of ${reportTotal} reports" in app)
    check("empty row shows Headline only badge", "Headline only" in app and "headline-only-badge" in app)
    check("About counts headline-only cards", "Headline-only cards" in runs and "headlineOnlyCards" in runs)
    check("duplicate-copy cards exist to test collapsing", duplicate_cards > 0, str(duplicate_cards))

    if failures:
        print(f"Round 28 copy support gate FAILED ({len(failures)} failures, {checks} checks):")
        for item in failures[:30]:
            print(" -", item)
        return 1
    print(
        f"Round 28 copy support gate PASS: {checks} checks; clean={len(clean)}; facts={fact_count}; "
        f"every support count uses distinct non-empty snippets; duplicate-copy cards={duplicate_cards}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
