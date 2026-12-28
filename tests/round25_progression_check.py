#!/usr/bin/env python3
"""Round 25 progression gate: later stages win over earlier stages on a card."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
EARLIER = re.compile(r"\b(?:continue search|continues search|search continues|missing brothers|missing kayaker|still missing|is missing|are missing)\b", re.I)
LATER = re.compile(r"\b(?:dies|died|dead|death toll|bodies|found|confirmed dead|loss of life|loses life)\b", re.I)


def clean_cards():
    idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    st = []
    for sh in idx["shards"]:
        st += json.loads((DATA / sh["file"]).read_text(encoding="utf-8")).get("stories") or []
    return [s for s in st if int(s.get("outletCount") or 0) > 1 and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews")]


def main() -> int:
    clean = clean_cards()
    by = {s["id"]: s for s in clean}
    failures = []
    checks = 0

    def check(label, ok, detail=""):
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    s = by.get("s_f3e9db0b5437") or {}
    h = str(s.get("headline") or "")
    check("Tasmania boat headline uses latest stage", ("found" in h.lower() or "death toll" in h.lower()) and "five" in h.lower() and "missing brothers" not in h.lower() and "three children found" not in h.lower(), h)
    facts = " ".join(str(f) for f in (s.get("sharedFacts") or []))
    check("Tasmania boat facts carry final toll five", "five" in facts.lower() and "confirmed dead" in facts.lower(), facts)
    check("Tasmania boat facts do not say search continues", not re.search(r"search continues|continues search|missing brothers", facts, re.I), facts)
    k = by.get("s_85c49d0c5536") or {}
    kh = str(k.get("headline") or "")
    check("kayaker headline uses death stage", bool(re.search(r"\b(?:dies|died|dead|loses life)\b", kh, re.I)) and not re.search(r"continue search|missing kayaker", kh, re.I), kh)
    kfacts = " ".join(str(f) for f in (k.get("sharedFacts") or []))
    check("kayaker facts use death stage", "died" in kfacts.lower(), kfacts)
    check("kayaker facts do not present search as current", not re.search(r"continue search|continues search|search for missing|still missing", kfacts, re.I), kfacts)
    for story in clean:
        sid = str(story.get("id"))
        headline = str(story.get("headline") or "")
        if not EARLIER.search(headline):
            continue
        evidence = " ".join(
            [str(o.get("headline") or "") + " " + str(o.get("snippet") or "") for o in story.get("outlets") or []]
            + [str(f) for f in story.get("sharedFacts") or []]
            + [str((story.get("detail") or {}).get("text") or "") if isinstance(story.get("detail"), dict) else ""]
        )
        if LATER.search(evidence) and not LATER.search(headline):
            failures.append(f"stale earlier-stage headline {sid}: {headline}")
    checks += 1
    for story in clean:
        sid = str(story.get("id"))
        for fact in story.get("sharedFacts") or []:
            check("fact does not claim search continues " + sid, not re.search(r"search continues|continues search|search is underway", str(fact), re.I), str(fact))
    if failures:
        print(f"Round 25 progression gate FAILED ({len(failures)} of {checks}):")
        for f in failures[:30]:
            print(" -", f)
        return 1
    print(f"Round 25 progression gate PASS: {checks} checks across {len(clean)} clean cards; both stale cards fixed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
