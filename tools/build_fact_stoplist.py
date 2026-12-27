#!/usr/bin/env python3
"""Build docs/data/fact_stoplist.json from the live snippets.

The stoplist is built from the saved live data: every word that starts a
sentence in a saved snippet is listed, plus the non-name words found by the
Round 7/8 live shared-facts audit (Search, Story, They've, Dodgy, Supr).
"""
from __future__ import annotations

import importlib.util
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

AUDITED_NON_NAMES = {
    "search", "story", "they’ve", "they've", "dodgy", "supr", "supré",
    "sydneysider", "sydneysiders", "melburnian", "melburnians", "brisbanite", "brisbanites",
} | set(c.PLACE_ALIASES)


def main() -> int:
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    snippets: list[str] = []
    for shard in index.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        for article in doc.get("articles", []):
            snippet = c._snippet_value(article)
            if snippet:
                snippets.append(snippet)
    starters: Counter[str] = Counter()
    for snippet in snippets:
        for match in re.finditer(r"(?:^|[.!?][\"'”’)\]]*\s+)([A-Za-z][A-Za-z'’\-]*)", snippet):
            word = match.group(1).lower().replace("’", "'")
            starters[word] += 1
        for word in re.findall(r"\b[A-Z][A-Za-z'’\-]*\b", snippet):
            low = word.lower().replace("’", "'")
            if low in AUDITED_NON_NAMES:
                starters[low] += 1
    words = sorted(set(starters) | AUDITED_NON_NAMES)
    payload = {
        "source": "built from docs/data saved snippets (sentence starters + audited non-name words)",
        "snippetCount": len(snippets),
        "wordCount": len(words),
        "words": words,
    }
    out = ROOT / "docs" / "data" / "fact_stoplist.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: {len(words)} words from {len(snippets)} snippets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
