#!/usr/bin/env python3
"""Build docs/stage2-hand-check.md from the saved grouped data.

Selection: every grouped story with 4 or more outlets, plus a fixed-seed random
sample of the remaining grouped stories, to make 50 stories total.
"""
from __future__ import annotations

import importlib.util
import json
import random
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

HAND_CHECK = ROOT / "docs" / "stage2-hand-check.md"
SAMPLE_SIZE = 50
SEED = 20261225


def main() -> int:
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    articles: list[dict] = []
    stories: list[dict] = []
    for shard in index.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        articles.extend(doc.get("articles", []))
        stories.extend(doc.get("stories", []))
    if not stories:
        print("No stories in saved data; run collector/collect.py first.")
        return 1
    now = index.get("updated") or datetime.now().astimezone().isoformat()
    trace: list[dict] = []
    regrouped = c.group_articles(articles, now=now, log_fn=None, trace=trace)
    saved_partition = {frozenset(story["articleLinks"]) for story in stories}
    rerun_partition = {frozenset(story["articleLinks"]) for story in regrouped}
    if saved_partition != rerun_partition:
        print("Saved stories do not match a fresh grouping run with the saved update time.")
        return 1
    trace_by_story: dict[str, list[dict]] = {}
    for story in stories:
        links = set(story["articleLinks"])
        trace_by_story[story["id"]] = [record for record in trace if set(record["links"]) <= links]

    grouped = sorted(
        (story for story in stories
         if int(story.get("outletCount") or 0) >= 2
         and not story.get("syndicated")
         and not story.get("sameOwnerCopy")
         and int(story.get("ownerGroupCount") or 0) >= 2),
        key=lambda story: (-int(story["outletCount"]), story["headline"], story["id"]),
    )
    all_four_plus = [story for story in grouped if int(story["outletCount"]) >= 4]
    rest = [story for story in grouped if int(story["outletCount"]) < 4]
    need = max(0, SAMPLE_SIZE - len(all_four_plus))
    sample = random.Random(SEED).sample(rest, min(need, len(rest)))
    chosen = sorted(
        all_four_plus + sample,
        key=lambda story: (-int(story["outletCount"]), story["headline"], story["id"]),
    )
    if len(chosen) != SAMPLE_SIZE:
        print(f"Only {len(chosen)} grouped stories available; need {SAMPLE_SIZE}.")
        return 1

    lines: list[str] = []
    lines.append("# Breadth Stage 2 hand check: 50 genuine multi-outlet stories")
    lines.append("")
    lines.append(f"Generated from saved data: `docs/data/index.json` updated `{index.get('updated')}`. "
                 f"{len(articles)} articles, {len(stories)} stories, {len(grouped)} genuine multi-outlet stories "
                 f"(2+ different owners; same-owner copies and syndicated cards excluded; "
                 f"{sum(1 for s in grouped if s['outletCount'] >= 4)} with 4 or more outlets).")
    lines.append("")
    lines.append(f"Selection: all {len(all_four_plus)} stories with 4 or more outlets, plus "
                 f"{len(sample)} random stories from the other {len(rest)} genuine multi-outlet stories "
                 f"(fixed seed {SEED}). Every list below has 2 or more different owners.")
    lines.append("")
    lines.append("How to use this list: read each story's outlets, headlines, shared facts and merge reason. "
                 "Mark **right** or **wrong** for each story in the table below. A wrong mark means the "
                 "rule needs a fix; the hard gate is 0 wrong merges in these 50. Merge reason lines show "
                 "the outlets joined, shared words, anchor (name or number) and hours apart at the merge.")
    lines.append("")
    lines.append("| # | Outlets | Headline | Verdict |")
    lines.append("|---:|---:|---|---|")
    for number, story in enumerate(chosen, 1):
        headline = str(story.get("headline") or "").replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {number} | {story.get('outletCount')} | {headline} | [ ] right / [ ] wrong |")
    lines.append("")
    lines.append("---")
    lines.append("")
    for number, story in enumerate(chosen, 1):
        lines.append(f"## Story {number}: {story.get('headline')}")
        lines.append("")
        lines.append(f"- Story id: `{story.get('id')}`")
        lines.append(f"- Outlets: {story.get('outletCount')}; owner groups: "
                     f"{story.get('ownerGroupCount')} of {story.get('ownerGroupTotal')} "
                     f"({', '.join(story.get('ownerGroups') or [])})")
        first = story.get("first") or {}
        minutes = int(first.get("minutesAhead") or story.get("minutesAhead") or 0)
        first_name = first.get("outletName") or first.get("outlet") or "unknown"
        if minutes > 0:
            hours, rest = divmod(minutes, 60)
            duration = f"{hours} h {rest} min" if rest else f"{hours} h"
            lines.append(f"- First to publish: {first_name}, {duration} ahead of the second outlet")
        else:
            lines.append(f"- First to publish: {first_name}, level with the second outlet")
        facts = story.get("sharedFacts") or []
        if facts:
            lines.append("- Shared facts: " + ", ".join(str(fact) for fact in facts))
        else:
            lines.append("- Shared facts: Outlets share few details on this story.")
        lines.append("- Merge reason(s):")
        records = trace_by_story.get(story["id"], [])
        if records:
            for record in records:
                lines.append(f"  - `{c._format_merge_line(record)}` — \"{record.get('title_a', '')}\" / \"{record.get('title_b', '')}\"")
        else:
            lines.append("  - No merge record (single outlet story).")
        lines.append("- Outlets and their own headlines:")
        for outlet in story.get("outlets", []):
            name = outlet.get("outletName") or outlet.get("outlet")
            link = outlet.get("link") or ""
            headline = outlet.get("headline") or ""
            lines.append(f"  - **{name}** ({outlet.get('label')}, {outlet.get('group')}): [{headline}]({link})")
            snippet = str(outlet.get("snippet") or "").strip()
            if snippet:
                lines.append(f"    - {snippet}")
            update_articles = [a for a in (outlet.get("articles") or []) if isinstance(a, dict)]
            if len(update_articles) > 1:
                lines.append(f"    - Updates on this card: {len(update_articles)}")
                for update in update_articles[1:]:
                    lines.append(f"      - [{update.get('headline') or update.get('title') or ''}]({update.get('link') or ''})")
        lines.append("- Verdict: [ ] right / [ ] wrong")
        lines.append("- Notes: ")
        lines.append("")
    HAND_CHECK.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {HAND_CHECK.relative_to(ROOT)}: {len(chosen)} stories "
          f"({len(all_four_plus)} with 4+ outlets, {len(sample)} random sample of the rest).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
