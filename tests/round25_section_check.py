#!/usr/bin/env python3
"""Round 25 section rule gate: one ordered table, every clean card matches, no topic split."""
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
    check("written section table exists", "Round 25 section rule table" in doc and "Precedence matters" in doc)
    check("code table matches doc order", [name for name, _ in c._ROUND25_SECTION_RULES] == ["Sport", "Tech", "Business", "World", "Politics", "Culture", "Health", "Lifestyle"])
    for story in clean:
        sid = str(story["id"])
        expected = c.round25_section_for(story.get("headline") or "")
        check("section follows table " + sid, story.get("section") == expected, f"story={story.get('section')} rule={expected}")
    groups = {
        "ukraine war": (["s_003542e5f19c", "s_4f2824670eff"], "World"),
        "data breaches": (["s_ff9ac612860c", "s_a7e4be438ebe", "s_777f8c5773f4"], "Tech"),
        "ASIC business loans": (["s_5d55d431628a"], "Business"),
        "UN / Serbia / Pope": (["s_547f1b46308c", "s_827d3facdd46", "s_330bcdb419a2"], "World"),
        "Newspoll": (["s_866f55b85ae9"], "Politics"),
    }
    for label, (ids, section) in groups.items():
        sections = {str((by.get(i) or {}).get("section") or "MISSING") for i in ids}
        check("same-topic group shares section: " + label, sections == {section}, f"{sections} != {{{section}}}")
    topics = {
        "ukraine": ("World", r"\b(?:ukrain(?:e|ian)|russia(?:n)?|kyiv|ceasefire)\b"),
        "data breach": ("Tech", r"\b(?:cyber|data breach|hack|card details)\b"),
        "newspoll": ("Politics", r"\bnewspoll\b"),
        "pope": ("World", r"\bpope\b"),
    }
    for label, (section, pattern) in topics.items():
        for story in clean:
            if re.search(pattern, str(story.get("headline") or ""), re.I):
                check(f"topic {label} uses {section} " + story["id"], story.get("section") == section, str(story.get("section")))
    if failures:
        print(f"Round 25 section rule gate FAILED ({len(failures)} of {checks}):")
        for f in failures[:30]:
            print(" -", f)
        return 1
    print(f"Round 25 section rule gate PASS: {checks} checks across {len(clean)} clean cards; ordered table applied; listed topic conflicts resolved")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
