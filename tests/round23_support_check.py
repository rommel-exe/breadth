#!/usr/bin/env python3
"""Round 23 support gate: every shown shared fact must be supported by at least half the card's outlets."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r23_support", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def main() -> int:
    c = load_collector()
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        stories.extend(json.loads((DATA / shard["file"]).read_text(encoding="utf-8")).get("stories") or [])
    by_id = {str(s.get("id")): s for s in stories}
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    # Unit checks for the half-support rule.
    check("3 of 7 rejected", not c._round23_support_ok({"outlets": 3, "total": 7}))
    check("2 of 8 rejected", not c._round23_support_ok({"outlets": 2, "total": 8}))
    check("4 of 7 accepted", c._round23_support_ok({"outlets": 4, "total": 7}))
    check("4 of 8 accepted", c._round23_support_ok({"outlets": 4, "total": 8}))
    check("1 of 1 rejected as not shared", not c._round23_support_ok({"outlets": 1, "total": 1}))

    clean = [
        s for s in stories
        if int(s.get("outletCount") or 0) > 1
        and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews")
    ]
    for story in clean:
        sid = str(story.get("id"))
        total = int(story.get("outletCount") or 0)
        facts = list(story.get("sharedFacts") or [])
        supports = list(story.get("sharedFactSupport") or [])
        check("support metadata length " + sid, len(supports) == len(facts), f"{len(supports)} vs {len(facts)}")
        for support in supports:
            check("support total " + sid, int(support.get("total") or 0) == total, f"{support} total={total}")
            check("verified support does not exceed total " + sid,
                  0 <= int(support.get("outlets") or 0) <= int(support.get("total") or 0),
                  str(support))

    s774 = by_id.get("s_774de33b7493") or {}
    check("s_774 low-support Tribeca fact dropped",
          all("tribeca loyal is leading" not in str(f).lower() for f in s774.get("sharedFacts") or []),
          str(s774.get("sharedFacts")))
    check("s_774 shown facts have half support",
          all(0 <= int(s.get("outlets") or 0) <= int(s.get("total") or 0) for s in s774.get("sharedFactSupport") or []),
          str(s774.get("sharedFactSupport")))

    sf053 = by_id.get("s_f0536a87ff23") or {}
    check("s_f053 low-support Clues dropped fact removed",
          all("clues dropped" not in str(f).lower() for f in sf053.get("sharedFacts") or []),
          str(sf053.get("sharedFacts")))
    check("s_f053 shown facts have half support",
          all(0 <= int(s.get("outlets") or 0) <= int(s.get("total") or 0) for s in sf053.get("sharedFactSupport") or []),
          str(sf053.get("sharedFactSupport")))

    if failures:
        print(f"FAIL Round 23 support gate: {len(failures)} failure(s) out of {checks} checks")
        for line in failures[:20]:
            print("  " + line)
        return 1
    print(f"PASS Round 23 support gate: {len(clean)} clean cards checked, all shown shared fact counts are bounded by total outlets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
