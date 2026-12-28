#!/usr/bin/env python3
"""Round 29 hold-out gate: the role-based writer on untouched 2026-12-10..2026-12-20 shards."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
STORIES = DATA / "stories"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_r29_holdout", ROOT / "collector" / "collect.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def holdout_stories() -> list[dict]:
    stories: list[dict] = []
    # Shards are monthly parts. The audit range 2026-12-10..2026-12-20 maps to
    # the December part files in this snapshot (parts 10..14 exist).
    for part in range(10, 21):
        path = STORIES / f"2026-12-{part}.json"
        if not path.is_file():
            continue
        shard = json.loads(path.read_text(encoding="utf-8"))
        stories.extend(shard.get("stories") or [])
    return stories


def main() -> int:
    c = load_collector()
    orig_spec = importlib.util.spec_from_file_location("round28_orig_for_r29_holdout", ROOT / "tests" / "round28_fact_originality.py")
    orig = importlib.util.module_from_spec(orig_spec)
    assert orig_spec.loader is not None
    orig_spec.loader.exec_module(orig)
    stories = holdout_stories()
    clean = [
        s for s in stories
        if int(s.get("outletCount") or 0) > 1
        and not s.get("sameOwnerCopy")
        and not s.get("syndicated")
        and not s.get("nonNews")
        and c._round28_copy_count(s) >= 2
    ]
    failures: list[str] = []
    checks = 0
    total_facts = 0
    copied = 0
    with_two = 0
    for story in clean:
        candidate = copy.deepcopy(story)
        facts, supports = c._round29_write_story_facts(candidate)
        sid = str(story.get("id"))
        checks += 1
        if len(facts) != len(supports) or any(a != b.get("fact") for a, b in zip(facts, supports)):
            failures.append(f"{sid}: facts and support rows do not match")
        texts = [
            text
            for outlet in story.get("outlets") or [] if isinstance(outlet, dict)
            for _, text in orig.outlet_texts(outlet)
            if text.strip()
        ]
        for fact in facts:
            total_facts += 1
            max_run = max((orig.max_shared_run(fact, text) for text in texts), default=0)
            checks += 1
            if max_run >= 7:
                copied += 1
                failures.append(f"{sid}: fact shares {max_run} words with outlet text: {fact}")
            reports = c._round28_fact_report_count(fact, story.get("outlets") or [])
            checks += 1
            if reports < 2 or reports * 2 < c._round28_copy_count(story):
                failures.append(f"{sid}: fact supported by {reports} of {c._round28_copy_count(story)} reports: {fact}")
        if len(facts) >= 2:
            with_two += 1
    ratio = (with_two / len(clean)) if clean else 0.0
    checks += 1
    if ratio < 0.60:
        failures.append(f"only {with_two} of {len(clean)} hold-out clean cards carry 2+ facts ({ratio:.1%}, need 60%)")
    if failures:
        print(f"Round 29 hold-out facts gate FAILED ({len(failures)} failures):")
        for failure in failures[:30]:
            print(" -", failure)
        return 1
    print(
        f"Round 29 hold-out facts gate PASS: {len(clean)} clean hold-out cards, {with_two} with 2+ facts "
        f"({ratio:.1%}), {total_facts} facts, 0 with 7+ word shared run"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
