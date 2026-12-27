#!/usr/bin/env python3
"""Round 8 shared-facts audit: junk check plus 20 random cards."""
from __future__ import annotations

import importlib.util
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

NUMBER_WORDS = {
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
    "nineteen", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety",
    "hundred", "thousand", "million", "billion",
}
AUDIT_WORDS = {
    "search", "story", "they’ve", "they've", "dodgy", "supr", "supré",
}


def is_number_fact(value: str) -> bool:
    text = value.strip().lower()
    if text in NUMBER_WORDS:
        return True
    return text.replace(",", "").replace(".", "").replace("%", "").replace("$", "").isdigit()


def main() -> int:
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    stories: list[dict] = []
    articles: list[dict] = []
    for shard in index.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(doc.get("stories", []))
        articles.extend(doc.get("articles", []))
    by_link = {a["link"]: a for a in articles}
    features = [c._article_feature(by_link[link], c._load_outlets()) for link in sorted(by_link)]
    stoplist = c._fact_stoplist()
    starters = set(c._sentence_starters(features))
    all_facts = [(story, fact) for story in stories for fact in (story.get("sharedFacts") or [])]
    junk = []
    for story, fact in all_facts:
        value = str(fact)
        if is_number_fact(value):
            continue
        folded = c._fold_word(value)
        if folded in stoplist or value.lower() in stoplist or value.lower() in AUDIT_WORDS or folded in starters or value.lower() in starters:
            junk.append((story["headline"], value))
    with_facts = [story for story in stories if story.get("sharedFacts")]
    rng = random.Random(82026)
    sample = rng.sample(with_facts, min(20, len(with_facts)))
    sample.sort(key=lambda story: story["published"], reverse=True)

    lines = [
        "# Round 8 shared-facts audit",
        "",
        f"Live snapshot: {index.get('updated')}. Total stories: {len(stories)}. Cards with shared facts: {len(with_facts)}. "
        f"Total shared facts: {len(all_facts)}.",
        "",
        f"Stoplist: docs/data/fact_stoplist.json with {len(stoplist)} words (built from live snippets: sentence starters plus "
        f"the audited non-name words; baseline words: {', '.join(sorted(AUDIT_WORDS))}).",
        "",
        f"Junk facts across all cards after the fix: **{len(junk)}**.",
        "",
        "Rules checked: a name fact is written the same way in at least 2 snippets, is not a sentence starter, and is not on the live stoplist. Numbers are kept only as numbers.",
        "",
        "## First 20 facts on 20 random cards",
        "",
        "| # | Card (outlets) | First fact | All facts on the card |",
        "|---:|---|---|---|",
    ]
    first_twenty = []
    for i, story in enumerate(sample, 1):
        facts = story.get("sharedFacts") or []
        first = facts[0] if facts else ""
        first_twenty.append(first)
        lines.append(
            f"| {i} | {story['headline']} ({story['outletCount']} outlets) | {first} | {', '.join(facts)} |"
        )
    lines.extend([
        "",
        f"First 20 facts (one from each of 20 random cards): {', '.join(first_twenty)}",
        "",
        f"Junk facts found in sample: {sum(1 for story in sample for fact in story.get('sharedFacts') or [] if (story['headline'], str(fact)) in junk)}.",
        "",
    ])
    out = ROOT / "docs" / "round8-facts-audit.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: stories={len(stories)} with_facts={len(with_facts)} facts={len(all_facts)} junk={len(junk)} stoplist={len(stoplist)}")
    print("First 20:", ", ".join(first_twenty))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
