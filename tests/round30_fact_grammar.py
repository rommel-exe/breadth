#!/usr/bin/env python3
"""Round 30 grammar gate: fixture 0/0 and zero broken facts live and hold-out."""
from __future__ import annotations

import copy
import glob
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
FIXTURES = ROOT / "tests" / "fixtures"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_r30_grammar", ROOT / "collector" / "collect.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    c = load_collector()
    bad = [line.strip() for line in (FIXTURES / "bad_facts.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    good = [line.strip() for line in (FIXTURES / "good_facts.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    false_accepts = [line for line in bad if c._round30_fact_grammar_ok(line)]
    false_rejects = [line for line in good if not c._round30_fact_grammar_ok(line)]
    failures: list[str] = []
    if len(bad) != 157:
        failures.append(f"bad fixture must have 157 labeled sentences, got {len(bad)}")
    if len(good) != 22:
        failures.append(f"good fixture must have 22 labeled sentences, got {len(good)}")
    if false_accepts:
        failures.append(f"{len(false_accepts)} false accepts, first: {false_accepts[0]}")
    if false_rejects:
        failures.append(f"{len(false_rejects)} false rejects, first: {false_rejects[0]}")
    live_facts = 0
    live_bad: list[str] = []
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    for shard in index.get("shards", []):
        doc = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        for story in doc.get("stories") or []:
            for fact in story.get("sharedFacts") or []:
                live_facts += 1
                if not c._round30_fact_grammar_ok(fact):
                    live_bad.append(f"{story.get('id')}: {fact}")
    if live_bad:
        failures.append(f"{len(live_bad)} broken live facts, first: {live_bad[0]}")
    holdout_facts = 0
    holdout_bad: list[str] = []
    for part in range(10, 21):
        path = DATA / "stories" / f"2026-12-{part}.json"
        if not path.is_file():
            continue
        shard = json.loads(path.read_text(encoding="utf-8"))
        for story in shard.get("stories") or []:
            if not (int(story.get("outletCount") or 0) > 1 and not story.get("sameOwnerCopy")
                    and not story.get("syndicated") and not story.get("nonNews")
                    and c._round28_copy_count(story) >= 2):
                continue
            facts, supports = c._round30_write_story_facts(copy.deepcopy(story))
            if len(facts) != len(supports):
                failures.append(f"{story.get('id')}: facts and supports differ")
            for fact in facts:
                holdout_facts += 1
                if not c._round30_fact_grammar_ok(fact):
                    holdout_bad.append(f"{story.get('id')}: {fact}")
    if holdout_bad:
        failures.append(f"{len(holdout_bad)} broken hold-out facts, first: {holdout_bad[0]}")
    if failures:
        print(f"Round 30 fact grammar gate FAILED ({len(failures)} failures):")
        for failure in failures:
            print(" -", failure)
        return 1
    print(
        f"Round 30 fact grammar gate PASS: bad 157/157 rejected, good 22/22 accepted, "
        f"false accepts 0, false rejects 0; live facts {live_facts} all pass grammar; "
        f"hold-out facts {holdout_facts} all pass grammar"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
