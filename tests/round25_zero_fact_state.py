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
    approved_doc = json.loads((ROOT / "tests" / "round24_empty_cards.json").read_text(encoding="utf-8"))
    approved = {str(c.get("id")) for c in approved_doc.get("cards") or [] if c.get("expected_empty")}
    # A card with an agreement element renders that element instead of a detail line.
    empty_both = [
        s for s in zero
        if not isinstance(s.get("detail"), dict)
        and not s.get("details")
        and not s.get("agreements")
    ]
    check("zero-shared clean multi-outlet cards show a detail line or agreement element", all(isinstance(s.get("detail"), dict) or bool(s.get("agreements")) for s in zero if not s.get("singleReport") and str(s.get("id")) not in approved), str([s["id"] for s in zero if not s.get("singleReport") and not isinstance(s.get("detail"), dict) and not s.get("agreements") and str(s.get("id")) not in approved]))
    check("Round 36: every clean multi-outlet card has a detail line, agreement element, or approved headline-only exception", all(s.get("singleReport") or str(s.get("id")) in approved for s in empty_both), str([s["id"] for s in empty_both if not s.get("singleReport") and str(s.get("id")) not in approved]))
    for s in clean:
        expected_headline_only = not bool(s.get("sharedFacts")) and not bool(s.get("details")) and not bool(s.get("detail")) and not bool(s.get("agreements"))
        check("headlineOnly flag matches facts, detail and agreements " + s["id"], bool(s.get("headlineOnly")) == expected_headline_only, str(s.get("headlineOnly")))
    check("kayaker card keeps death stage in headline or detail", "dies" in str((by.get("s_85c49d0c5536") or {}).get("headline") or "").lower() or bool((by.get("s_85c49d0c5536") or {}).get("detail")), str((by.get("s_85c49d0c5536") or {}).get("headline")))
    elderly = by.get("s_765100dc1ab3") or {}
    check("elderly woman card is filled in Round 29", bool(elderly.get("sharedFacts")) or isinstance(elderly.get("detail"), dict), str(elderly)[:160])
    kpmg = by.get("s_6df7ce934969") or {}
    check("Round 35 record: KPMG card shows a shared detail or one-outlet detail", bool(kpmg.get("sharedFacts")) or isinstance(kpmg.get("detail"), dict), str(kpmg.get("sharedFacts")))
    harry = by.get("s_b6e6412fbc57") or {}
    check("Harry Potter card is filled in Round 29", bool(harry.get("sharedFacts")) or isinstance(harry.get("detail"), dict), str(harry)[:200])
    app = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
    runs = (ROOT / "docs" / "runs.js").read_text(encoding="utf-8")
    check("UI shows headline-only state sentence", "Headline agreement only: outlets share this headline, but no shared fact is supported yet." in app)
    check("UI shows visible Headline only badge", "headline-only-badge" in app and "Headline only" in app)
    quality = idx.get("quality") or {}
    check("About counts the empty cards as headline-only", int(quality.get("headlineOnlyCards") if quality.get("headlineOnlyCards") is not None else -1) == len([s for s in empty_both if not s.get("singleReport")]), f"{quality.get('headlineOnlyCards')} vs {len(empty_both)}")
    check("About renders headline-only cards row", "Headline-only cards" in runs and "headlineOnlyCards" in runs)
    check("About counts headline-only outlet rows", int(quality.get("headlineOnlyOutletRows") or 0) > 0, str(quality.get("headlineOnlyOutletRows")))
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
