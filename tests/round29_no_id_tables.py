#!/usr/bin/env python3
"""Round 29 gate: no hand-written story-id fact tables or large story-id dicts."""
from __future__ import annotations

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLLECT = ROOT / "collector" / "collect.py"
STORY_ID = re.compile(r"^s_[0-9a-f]{12}$")
FORBIDDEN = {
    "_ROUND25_FACT_OVERRIDES",
    "_ROUND26_FACT_OVERRIDES",
    "_ROUND27_FACT_OVERRIDES",
    "_ROUND28_FACT_OVERRIDES",
    "_ROUND28_DROPPED_FACT_IDS",
    "_ROUND28_DETAIL_OVERRIDES",
    "_ROUND28_SINGLE_REPORT_DETAILS",
    "_ROUND25_DETAIL_SUPPRESS",
}


def story_id_count(node: ast.Dict) -> int:
    count = 0
    for key in node.keys:
        if isinstance(key, ast.Constant) and isinstance(key.value, str) and STORY_ID.match(key.value):
            count += 1
    return count


def main() -> int:
    source = COLLECT.read_text(encoding="utf-8")
    tree = ast.parse(source)
    failures: list[str] = []
    checks = 0

    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in FORBIDDEN:
            failures.append(f"forbidden hand-written table referenced: {node.id}")
    for name in sorted(FORBIDDEN):
        checks += 1
        if re.search(r"^\s*" + re.escape(name) + r"\s*[:=]", source, re.M):
            failures.append(f"forbidden hand-written table defined: {name}")
    dicts = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            dicts += 1
            keys = story_id_count(node)
            checks += 1
            if keys > 3:
                failures.append(f"dict at line {node.lineno} has {keys} story-id keys (limit 3)")
        if isinstance(node, ast.Call):
            # Catch dict(...) construction that passes many story-id keyword arguments.
            kw = sum(
                1 for keyword in node.keywords
                if keyword.arg and STORY_ID.match(keyword.arg)
            )
            if kw > 3:
                failures.append(f"dict(...) at line {node.lineno} has {kw} story-id keys (limit 3)")
    checks += 1
    if "def _r29_parse_roles" not in source or "def _round29_write_story_facts" not in source:
        failures.append("role-extracting Round 29 fact writer functions are missing from collect.py")
    if failures:
        print(f"Round 29 no story-id tables gate FAILED ({len(failures)} failures, {dicts} dict literals scanned):")
        for failure in failures:
            print(" -", failure)
        return 1
    print(f"Round 29 no story-id tables gate PASS: {checks} checks across {dicts} dict literals; no dict has more than 3 story-id keys")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
