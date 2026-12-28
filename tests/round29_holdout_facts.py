#!/usr/bin/env python3
"""Round 36 hold-out gate: clean cards have 2+ details (>=60%) and zero broken lines."""
from __future__ import annotations
import copy, importlib.util, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"

def main() -> int:
    spec = importlib.util.spec_from_file_location("collector_r36_holdout", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
    stories = []
    for part in range(10, 21):
        path = DATA / "stories" / f"2026-12-{part}.json"
        if path.is_file():
            stories.extend(json.loads(path.read_text(encoding="utf-8")).get("stories") or [])
    clean = [s for s in stories if int(s.get("outletCount") or 0) > 1 and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews") and c._round28_copy_count(s) >= 2]
    failures: list[str] = []
    facts_total = 0; detail_total = 0; with_two = 0; with_zero = 0
    for story in clean:
        candidate = copy.deepcopy(story)
        c._round30_apply_stories([candidate])
        shared = [str(f).strip() for f in candidate.get("sharedFacts") or [] if str(f).strip()]
        details = [d for d in candidate.get("details") or [] if isinstance(d, dict) and str(d.get("text") or "").strip()]
        total = len(shared) + len(details)
        if total >= 2: with_two += 1
        if total == 0: with_zero += 1; failures.append(f"{story.get('id')}: clean hold-out card has no detail line")
        for line in shared + [str(d.get("text") or "").strip() for d in details]:
            if len(line.split()) < 3:
                failures.append(f"{story.get('id')}: short line {line!r}")
            if not c._round36_verbatim_in_story(candidate, line):
                failures.append(f"{story.get('id')}: not verbatim {line!r}")
            if not c._round36_has_finite_verb(line):
                failures.append(f"{story.get('id')}: no finite verb {line!r}")
            if not c._round34_detail_ok(line):
                failures.append(f"{story.get('id')}: fails detail gate {line!r}")
        facts_total += len(shared); detail_total += len(details)
    ratio = with_two / len(clean) if clean else 0.0
    if ratio < 0.6:
        failures.append(f"hold-out two-detail ratio {ratio:.1%} below 60%")
    if failures:
        print(f"Round 29 hold-out facts gate FAILED ({len(failures)} failures):")
        for f in failures[:25]: print(" -", f)
        return 1
    print(f"Round 29 hold-out facts gate PASS: {len(clean)} clean hold-out cards, {with_two} with 2+ details ({ratio:.1%}), shared={facts_total} detail={detail_total}, zero={with_zero}, 0 broken lines")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
