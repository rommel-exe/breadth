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
    pairs = [("bad_facts.txt", "good_facts.txt", 165, 24)]
    failures: list[str] = []
    counts: list[str] = []
    for bad_name, good_name, bad_n, good_n in pairs:
        bad = [line.strip() for line in (FIXTURES / bad_name).read_text(encoding="utf-8").splitlines() if line.strip()]
        good = [line.strip() for line in (FIXTURES / good_name).read_text(encoding="utf-8").splitlines() if line.strip()]
        false_accepts = [line for line in bad if c._round30_fact_grammar_ok(line)]
        false_rejects = [line for line in good if not c._round30_fact_grammar_ok(line)]
        if len(bad) != bad_n:
            failures.append(f"{bad_name} must have {bad_n} labeled sentences, got {len(bad)}")
        if len(good) != good_n:
            failures.append(f"{good_name} must have {good_n} labeled sentences, got {len(good)}")
        if false_accepts:
            failures.append(f"{bad_name}: {len(false_accepts)} false accepts, first: {false_accepts[0]}")
        if false_rejects:
            failures.append(f"{good_name}: {len(false_rejects)} false rejects, first: {false_rejects[0]}")
        counts.append(f"{bad_name} rejected {len(bad)-len(false_accepts)}/{len(bad)}, {good_name} accepted {len(good)-len(false_rejects)}/{len(good)}, FA {len(false_accepts)}, FR {len(false_rejects)}")
    dgood = [line.strip() for line in (FIXTURES / "detail_good.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    dbad = [line.strip() for line in (FIXTURES / "detail_bad.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    dfalse_accepts = [line for line in dbad if c._round34_detail_ok(line)]
    dfalse_rejects = [line for line in dgood if not c._round34_detail_ok(line)]
    if len(dgood) != 25 or len(dbad) != 38:
        failures.append(f"detail fixtures must have 25 good and 38 bad lines, got {len(dgood)}/{len(dbad)}")
    if dfalse_accepts:
        failures.append(f"detail_bad.txt: {len(dfalse_accepts)} false accepts, first: {dfalse_accepts[0]}")
    if dfalse_rejects:
        failures.append(f"detail_good.txt: {len(dfalse_rejects)} false rejects, first: {dfalse_rejects[0]}")
    counts.append(f"detail_bad rejected {len(dbad)-len(dfalse_accepts)}/{len(dbad)}, detail_good accepted {len(dgood)-len(dfalse_rejects)}/{len(dgood)}, FA {len(dfalse_accepts)}, FR {len(dfalse_rejects)}")
    live_facts = 0
    live_bad: list[str] = []
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    for shard in index.get("shards", []):
        doc = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        for story in doc.get("stories") or []:
            for fact in story.get("sharedFacts") or []:
                live_facts += 1
                if not c._round34_detail_ok(fact):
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
                if not c._round34_detail_ok(fact):
                    holdout_bad.append(f"{story.get('id')}: {fact}")
    if holdout_bad:
        failures.append(f"{len(holdout_bad)} broken hold-out facts, first: {holdout_bad[0]}")
    if failures:
        print(f"Round 30 fact grammar gate FAILED ({len(failures)} failures):")
        for failure in failures:
            print(" -", failure)
        return 1
    print(
        "Round 30 fact grammar gate PASS: " + "; ".join(counts)
        + f"; live facts {live_facts} all pass grammar; hold-out facts {holdout_facts} all pass grammar"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
