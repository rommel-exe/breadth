#!/usr/bin/env python3
"""Round 28 section gate: every clean card uses its outlet section majority, ties use the written order, and headline keywords do not decide sections."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_r25_section", ROOT / "collector" / "collect.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    c = load_collector()
    idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    st = []
    for sh in idx["shards"]:
        st += json.loads((DATA / sh["file"]).read_text(encoding="utf-8")).get("stories") or []
    clean = [s for s in st if int(s.get("outletCount") or 0) > 1 and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews")]
    by = {s["id"]: s for s in clean}
    failures = []
    checks = 0

    def check(label, ok, detail=""):
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    doc = (ROOT / "docs" / "round25-section-rules.md").read_text(encoding="utf-8")
    check("written majority/tie rule exists", "Round 28 supersedes" in doc and "fixed written order" in doc and "no card section may be guessed from headline words" in doc)
    check("code fixed order matches docs", list(c._ROUND28_TIE_ORDER) == ["News", "Politics", "Business", "World", "Sport", "Culture", "Lifestyle", "Tech", "Health", "Opinion"])
    for story in clean:
        sid = str(story["id"])
        expected = c._round28_section_for(story)
        check("section follows outlet majority " + sid, story.get("section") == expected, f"story={story.get('section')} majority={expected}")
    audited = {
        "s_8d458bae0d8e": "News", "s_147cf39941c7": "News",
        "s_6df7ce934969": "Business", "s_a345f8ab0a3d": "News",
        "s_a7e4be438ebe": "Business", "s_5d4e095f4909": "Sport",
    }
    for sid, section in audited.items():
        if sid not in by:
            continue  # Round 37 record: newer live data no longer contains this old audited card.
        check("audited outlet majority section " + sid, (by.get(sid) or {}).get("section") == section, str((by.get(sid) or {}).get("section")))
    tie = {"headline": "NRL recipe bank loan cyber hack", "outlets": [{"section": "Health"}, {"section": "Sport"}]}
    check("tie breaks by written order not keyword or alphabet", c._round28_section_for(tie) == "Sport", c._round28_section_for(tie))
    bait = {"headline": "NRL star's recipe for bank loan amid cyber hack", "outlets": [{"section": "Business"}, {"section": "Business"}, {"section": "Sport"}]}
    check("headline keywords cannot decide section", c._round28_section_for(bait) == "Business", c._round28_section_for(bait))
    if failures:
        print(f"Round 25 section rule gate FAILED ({len(failures)} of {checks}):")
        for f in failures[:30]:
            print(" -", f)
        return 1
    print(f"Round 25 section rule gate PASS: {checks} checks across {len(clean)} clean cards; outlet majority and fixed tie order applied; no keyword guessing")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
