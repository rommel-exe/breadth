#!/usr/bin/env python3
"""Round 25 text lint: reject conjunctions, short fragments, missing verbs and own-outlet names."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_r25_lint", ROOT / "collector" / "collect.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    c = load_collector()
    orig_spec = importlib.util.spec_from_file_location("round28_orig_for_r25lint", ROOT / "tests" / "round28_fact_originality.py")
    orig = importlib.util.module_from_spec(orig_spec)
    orig_spec.loader.exec_module(orig)
    idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for sh in idx["shards"]:
        stories += json.loads((DATA / sh["file"]).read_text(encoding="utf-8")).get("stories") or []
    clean = [s for s in stories if int(s.get("outletCount") or 0) > 1 and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews")]
    by = {s["id"]: s for s in stories}
    failures = []
    checks = 0

    def check(label, ok, detail=""):
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    for bad in [
        "But a rising star of Australian cricket is quickly closing the gap.",
        "And the crowd went home.",
        "It is short.",
        "Six years and 40,000 auditions.",
        "A large photo of the quiet beach.",
        "Victorians warned of catastrophic fire danger.",
    ]:
        check("synthetic lint reject " + bad[:25], not c._round25_lint_ok(bad, []), bad)
    for good in [
        "The council approved the plan on Monday.",
        "A helicopter rescued two people from the water.",
        "Police found the bodies of two men after the accident.",
    ]:
        check("synthetic lint accept " + good[:25], c._round25_lint_ok(good, []), good)
    check("own outlet name rejected", not c._round25_lint_ok("The report from Guardian Australia says the regulator apologised for disruption to business.", ["Guardian Australia"]))
    for story in clean:
        sid = str(story["id"])
        for fact in story.get("sharedFacts") or []:
            check("fact lint " + sid, c._round25_lint_ok(str(fact), []), str(fact))
            max_run = max((orig.max_shared_run(str(fact), text) for o in story.get("outlets") or [] if isinstance(o, dict) for _, text in orig.outlet_texts(o)), default=0)
            check("fact not copied from outlet prose " + sid, max_run <= 6, f"max_run={max_run} {fact}")
        d = story.get("detail")
        if isinstance(d, dict) and str(d.get("text") or "").strip():
            check("detail lint " + sid, c._round25_lint_ok(str(d["text"]), [str(d.get("outletName") or ""), str(d.get("outlet") or "")]), str(d["text"]))
    cf = " ".join(by.get("s_cf0f1491bc0a", {}).get("sharedFacts") or [])
    check("jet ski lede fact removed", "Sunday jet ski trip" not in cf, cf)
    check("Joel Davies detail removed", not isinstance(by.get("s_7a8078df5141", {}).get("detail"), dict), str(by.get("s_7a8078df5141", {}).get("detail")))
    check("Harry Potter junk detail removed", not isinstance(by.get("s_b6e6412fbc57", {}).get("detail"), dict), str(by.get("s_b6e6412fbc57", {}).get("detail")))
    check("ASIC meta detail removed", not isinstance(by.get("s_5d55d431628a", {}).get("detail"), dict), str(by.get("s_5d55d431628a", {}).get("detail")))
    check("5-word fire danger fact gone from clean cards", not any("Victorians warned of catastrophic fire danger." in str(f) for x in clean for f in x.get("sharedFacts") or []))
    if failures:
        print(f"Round 25 text lint FAILED ({len(failures)} of {checks}):")
        for f in failures[:30]:
            print(" -", f)
        return 1
    print(f"Round 25 text lint PASS: {checks} checks across {len(clean)} clean cards; conjunction, word-count, verb and own-outlet rules active")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
