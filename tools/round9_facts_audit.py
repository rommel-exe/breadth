#!/usr/bin/env python3
"""Round 9 shared-facts audit: rule validation plus 20 random grouped cards."""
from __future__ import annotations

import importlib.util
import json
import random
import re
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


def main() -> int:
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    stories: list[dict] = []
    articles: list[dict] = []
    for shard in index.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(doc.get("stories", []))
        articles.extend(doc.get("articles", []))
    by_link = {a["link"]: a for a in articles}
    outlets = c._load_outlets()
    feature_by_link = {link: c._article_feature(by_link[link], outlets) for link in sorted(by_link)}
    stoplist = c._fact_stoplist()
    starters = set(c._sentence_starters(feature_by_link.values()))
    all_facts = [(story, fact) for story in stories for fact in (story.get("sharedFacts") or [])]
    junk = []
    for story, fact in all_facts:
        value = str(fact)
        low = value.lower().replace("’", "'")
        folded = c._fold_word(value)
        words = [w.lower().replace("’", "'") for w in re.findall(r"[A-Za-z][A-Za-z'’\-]*", value)]
        forms = {low, folded}
        for word in words:
            forms |= {word, c._fold_word(word)}
        if low in NUMBER_WORDS or low in stoplist or folded in stoplist or forms & stoplist:
            junk.append((story["headline"], value, "stoplist/number word"))
            continue
        if low in starters or folded in starters or (words and (words[0] in starters or c._fold_word(words[0]) in starters)):
            junk.append((story["headline"], value, "sentence starter"))
            continue
        supporters = set()
        for link in story.get("articleLinks", []):
            feat = feature_by_link.get(link)
            if not feat:
                continue
            displays = {display for _key, (_kind, display) in (feat.get("facts") or {}).items()}
            if value in displays:
                supporters.add(feat.get("outlet"))
        if len(supporters) < 2:
            junk.append((story["headline"], value, f"only {sorted(supporters)}"))
    with_facts = [s for s in stories if s.get("sharedFacts") and int(s.get("outletCount") or 0) >= 2 and not s.get("syndicated")]
    rng = random.Random(92026)
    sample = rng.sample(with_facts, min(20, len(with_facts)))
    sample.sort(key=lambda story: story["published"], reverse=True)
    lines = [
        "# Round 9 shared-facts audit",
        "",
        f"Live snapshot: {index.get('updated')}. Articles: {len(articles)}. Stories: {len(stories)}. "
        f"Grouped cards with shared facts: {len(with_facts)}. Total shared facts: {len(all_facts)}.",
        "",
        "Rule checked on the deployed snapshot: a shared fact is a whole proper-name phrase or a digit number "
        "written the exact same way in snippets from at least two different outlets; it is not a sentence starter, "
        "not a bare number word, and it survives docs/data/fact_stoplist.json. Proper-name phrases are extracted "
        "whole, so 'Mitchell Freeway' never breaks into 'Mitchell' and 'Freeway'.",
        "",
        f"Stoplist: docs/data/fact_stoplist.json with {len(stoplist)} words.",
        "",
        f"Junk facts across all cards after the fix: **{len(junk)}**.",
        "",
        "## First 20 facts from 20 random grouped cards",
        "",
        "| # | Card (outlets) | First fact | All facts on the card |",
        "|---:|---|---|---|",
    ]
    first_twenty = []
    for i, story in enumerate(sample, 1):
        facts = story.get("sharedFacts") or []
        first = facts[0] if facts else ""
        first_twenty.append(first)
        lines.append(f"| {i} | {story['headline']} ({story['outletCount']} outlets) | {first} | {', '.join(facts)} |")
    lines.extend([
        "",
        f"First 20 facts (one from each of 20 random grouped cards): {', '.join(first_twenty)}",
        "",
        f"Junk facts in these 20 cards: {sum(1 for story in sample for fact in story.get('sharedFacts') or [] if any(j[0] == story['headline'] and j[1] == str(fact) for j in junk))}.",
        "",
    ])
    out = ROOT / "docs" / "round9-facts-audit.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: stories={len(stories)} with_facts={len(with_facts)} facts={len(all_facts)} junk={len(junk)} stoplist={len(stoplist)}")
    print("First 20:", ", ".join(first_twenty))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
