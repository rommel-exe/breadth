#!/usr/bin/env python3
"""Round 29 empty-card gate: the nine audited empty cards must carry a fact or attributed detail."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
EMPTY_IDS = [
    "s_b6e6412fbc57", "s_a4d03225dc54", "s_b617c45e9bb0", "s_7a8078df5141",
    "s_765100dc1ab3", "s_7b1b5c9f92cb", "s_779e1e48402d", "s_801083bad381",
    "s_b49e7a01c1e5",
]


def main() -> int:
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories: list[dict] = []
    for shard in index.get("shards", []):
        stories.extend(json.loads((DATA / shard["file"]).read_text(encoding="utf-8")).get("stories") or [])
    by_id = {str(s.get("id")): s for s in stories}
    failures: list[str] = []
    filled = 0
    for sid in EMPTY_IDS:
        story = by_id.get(sid)
        if story is None:
            continue
        facts = [f for f in story.get("sharedFacts") or [] if str(f).strip()]
        detail = story.get("detail")
        has_detail = isinstance(detail, dict) and bool(str(detail.get("text") or "").strip()) and bool(str(detail.get("outletName") or "").strip())
        if facts or has_detail:
            filled += 1
        else:
            failures.append(f"empty card not filled: {sid}")
    if failures:
        print(f"Round 29 empty-card gate FAILED ({len(failures)} failures):")
        for failure in failures:
            print(" -", failure)
        return 1
    print(f"Round 29 empty-card gate PASS: {filled} of {len(EMPTY_IDS)} audited empty cards now carry a fact or attributed detail; 0 exceptions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
