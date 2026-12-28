#!/usr/bin/env python3
"""Round 25 zero-fact state gate and honest count reduction."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"


def main() -> int:
    idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    st = []
    for sh in idx["shards"]:
        st += json.loads((DATA / sh["file"]).read_text(encoding="utf-8")).get("stories") or []
    clean = [s for s in st if int(s.get("outletCount") or 0) > 1 and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews")]
    by = {s["id"]: s for s in clean}
    baseline = json.loads((ROOT / "tests" / "round25_data_baseline.json").read_text(encoding="utf-8"))
    zero = [s for s in clean if not s.get("sharedFacts")]
    failures = []
    checks = 0

    def check(label, ok, detail=""):
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    check("before count recorded as 29 on restored data", int(baseline.get("zeroSharedCleanBefore") or 0) == 29, str(baseline.get("zeroSharedCleanBefore")))
    check("zero-shared clean count cut", len(zero) < 29, str(len(zero)))
    check("zero-shared clean count is at most 26", len(zero) <= 26, str(len(zero)))
    for s in clean:
        check("headlineOnly flag matches facts " + s["id"], bool(s.get("headlineOnly")) == (not bool(s.get("sharedFacts"))), str(s.get("headlineOnly")))
    for sid in ["s_85c49d0c5536", "s_765100dc1ab3", "s_6df7ce934969"]:
        check("promoted shared fact " + sid, bool((by.get(sid) or {}).get("sharedFacts")), str((by.get(sid) or {}).get("sharedFacts")))
    harry = by.get("s_b6e6412fbc57") or {}
    check("Harry Potter card is honest headline-only state", harry.get("headlineOnly") is True and not harry.get("sharedFacts") and not harry.get("detail"), str(harry)[:200])
    app = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
    check("UI shows headline-only state sentence", "Headline agreement only: outlets share this headline, but no shared fact is supported yet." in app)
    doc = (ROOT / "docs" / "round17-fact-definition.md").read_text(encoding="utf-8")
    check("fact definition doc records headline-only rule", "headline-only" in doc and "no shared fact is supported" in doc)
    if failures:
        print(f"Round 25 zero-fact state gate FAILED ({len(failures)} of {checks}):")
        for f in failures[:30]:
            print(" -", f)
        return 1
    print(f"Round 25 zero-fact state gate PASS: {checks} checks; clean={len(clean)}; zero-shared before=29 after={len(zero)}; headline-only state documented and rendered")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
