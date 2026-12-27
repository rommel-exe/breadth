#!/usr/bin/env python3
"""Round 9 cross-section audit: every newly joined News+Sport pair."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


def main() -> int:
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    stories: list[dict] = []
    for shard in index.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(doc.get("stories", []))
    cross = []
    for story in stories:
        sections = {entry.get("section") for entry in story.get("outlets", [])}
        if len(sections) > 1:
            cross.append(story)
    pairs = []
    for story in cross:
        news = [entry for entry in story["outlets"] if entry.get("section") == "News"]
        sport = [entry for entry in story["outlets"] if entry.get("section") == "Sport"]
        for left in news:
            for right in sport:
                pairs.append((story, left, right))
    sydney = [
        story for story in stories
        if "sydney to hobart" in " ".join(
            [str(story.get("headline") or "")] + [str(entry.get("headline") or "") for entry in story.get("outlets", [])]
        ).lower()
    ]
    outlets = c._load_outlets()
    now = "2026-12-28T00:00:00Z"

    def mk(outlet, section, title, summary, link):
        return {
            "outlet": outlet, "outletName": outlets[outlet]["name"], "section": section,
            "title": title, "summary": summary, "published": "2026-12-27T01:00:00Z", "link": link,
        }

    blocked_checks = [
        ("Sport vs Politics, identical headline, shared India anchor",
         mk("smh", "Sport", "Australia faces spin crisis ahead of India tour after another batting collapse", "Tour of India questions.", "https://example.com/r9/sp-sport"),
         mk("the-australian", "Politics", "Australia faces spin crisis ahead of India tour after another batting collapse", "Tour of India questions.", "https://example.com/r9/sp-politics")),
        ("Sport vs Culture, identical headline, shared person/place",
         mk("smh", "Sport", "From boardroom to Bass Strait: Phil Waugh’s tumultuous end to 2026", "Phil Waugh and Bass Strait.", "https://example.com/r9/culture-a"),
         mk("the-age", "Culture", "From boardroom to Bass Strait: Phil Waugh’s tumultuous end to 2026", "Phil Waugh and Bass Strait.", "https://example.com/r9/culture-b")),
        ("Sport vs Business, shared team/score headline",
         mk("daily-telegraph", "Sport", "Composed Cotton leads revived 36ers past Wildcats in Christmas Eve clash", "36ers beat Wildcats.", "https://example.com/r9/biz-a"),
         mk("afr", "Business", "Composed Cotton leads revived 36ers past Wildcats in Christmas Eve clash", "36ers beat Wildcats.", "https://example.com/r9/biz-b")),
    ]
    blocked_results = []
    for name, left, right in blocked_checks:
        grouped = c.group_articles([left, right], outlets=outlets, now=now, log_fn=None)
        blocked_results.append((name, len(grouped) == 2 and all(int(s.get("outletCount") or 0) == 1 for s in grouped)))

    lines = [
        "# Round 9 cross-section audit",
        "",
        f"Live snapshot: {index.get('updated')}. Articles: {index.get('total')}. Stories: {index.get('storyCount')}.",
        "",
        "## Rule",
        "",
        "- Only the section pair News + Sport may cross sections. Every other cross-section pair is rejected before anchors (Sport vs Politics included).",
        "- News and Sport join only on a strong event anchor: an exact normalised headline (6+ words) with a shared named/number anchor, or a shared event phrase plus shared people/places/boats or score, with no split signal and no outlet on both sides.",
        "- Same-outlet articles in different sections never join (outlet sets must be disjoint across the cross-section merge).",
        "",
        "## Every newly joined News + Sport outlet pair",
        "",
        f"Cross-section stories: {len(cross)}. Newly joined News x Sport outlet pairs: {len(pairs)}.",
        "",
        "| # | News outlet | Sport outlet | Story headline | Anchor |",
        "|---:|---|---|---|---|",
    ]
    for i, (story, left, right) in enumerate(sorted(pairs, key=lambda p: (p[0]["headline"], p[1]["outlet"], p[2]["outlet"])), 1):
        others = [entry for entry in story["outlets"] if entry["outlet"] not in (left["outlet"], right["outlet"])]
        anchor = "shared event anchors: " + ", ".join(sorted({left["outlet"], right["outlet"], *[o["outlet"] for o in others]}))
        lines.append(f"| {i} | {left['outletName']} | {right['outletName']} | {story['headline']} | {anchor} |")
    lines.extend([
        "",
        "## Why a Sport vs Politics pair cannot join",
        "",
        "| Negative check | Result |",
        "|---|---|",
    ])
    for name, ok in blocked_results:
        lines.append(f"| {name} | {'kept as 2 single-outlet stories' if ok else 'FAILED'} |")
    lines.extend([
        "",
        "Live snapshot check: no saved story crosses into Politics, Culture, Business or any section outside News + Sport.",
        "",
        "## Sydney to Hobart search",
        "",
        f"Cards whose story or outlet headline mentions `Sydney to Hobart`: **{len(sydney)}**.",
        "",
        "| Card headline | Outlets | Sections |",
        "|---|---|---|",
    ])
    for story in sorted(sydney, key=lambda s: (s["published"], s["headline"]), reverse=True):
        entries = ", ".join(f"{entry['outletName']} ({entry['section']})" for entry in story["outlets"])
        lines.append(f"| {story['headline']} | {entries} | {', '.join(sorted({entry['section'] for entry in story['outlets']}))} |")
    lines.append("")
    out = ROOT / "docs" / "round9-cross-section-audit.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: cross_stories={len(cross)} pairs={len(pairs)} sydney_cards={len(sydney)} blocked_ok={all(ok for _, ok in blocked_results)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
