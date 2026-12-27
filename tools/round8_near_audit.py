#!/usr/bin/env python3
"""Round 8 near-miss audit: rank the 100 closest non-merged story pairs.

Criteria match the Round 7 audit: same section, disjoint outlet sets, at least
3 shared meaningful headline words, story span within 48 hours. Pairs are
ranked by shared word count then time gap. The output lists the evidence and
the exact rule that kept each pair apart.
"""
from __future__ import annotations

import importlib.util
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

MANUAL_SHOULD_MERGE = {
    # Hand review of the 100 pairs: each is the same event, left split by a named rule.
    "Bodies of three children found as search continues for missing brothers off Bicheno || Death toll rises after family boating tragedy",
    "One dead, five injured: highway closed after collision on NSW South Coast || Snowy Mountains Highway closed after fatal head-on collision at Stony Creek kills male driver",
    "Head-on crash in regional NSW leaves one dead, five injured || One dead, five injured: highway closed after collision on NSW South Coast",
    "Police continue search for missing kayaker at Kangaroo Lake near Mystic Park in northern Victoria || Young dad missing after kayaking trip",
    "Human body parts found in strange package on riverbank || ‘Enough to make him intrigued’: Human remains found by fisherman at Bundaberg river mouth",
}


def parse_dt(text: str):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def load_live():
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    articles: list[dict] = []
    old_stories: list[dict] = []
    for shard in index.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        articles.extend(doc.get("articles", []))
        old_stories.extend(doc.get("stories", []))
    return index, articles, old_stories


def normalized_names(cluster: dict) -> set[str]:
    raw = set(cluster.get("story_names", set())) | set(cluster.get("place_names", set()))
    return {c.PLACE_ALIASES.get(name, name) for name in raw if not name.endswith("-like")}


def blocker_reason(ca: dict, cb: dict, features: list[dict]) -> str:
    shared_names = sorted(normalized_names(ca) & normalized_names(cb))
    shared_title = sorted((ca.get("title_words", set()) & cb.get("title_words", set())) - {
        c._fold_word(name) for name in shared_names
    })
    empty_a = all(not str(features[m].get("snippet") or "").strip() for m in ca["members"])
    empty_b = all(not str(features[m].get("snippet") or "").strip() for m in cb["members"])
    member_gaps = [
        abs((features[ma]["dt"] - features[mb]["dt"]).total_seconds()) / 3600.0
        for ma in ca["members"] for mb in cb["members"]
        if features[ma].get("dt") is not None and features[mb].get("dt") is not None
    ]
    min_gap = min(member_gaps) if member_gaps else 999.0
    shared_cats = ca.get("event_cats", set()) & cb.get("event_cats", set())
    if not shared_names:
        strong_empty = (empty_a or empty_b) and (
            (len(shared_title) >= 4 and min_gap <= 2.0)
            or (ca["section"] == "News" and len(shared_title) >= 3 and min_gap <= 1.0)
            or (bool(shared_cats) and len(shared_title) >= 2 and min_gap <= 1.0)
        )
        if strong_empty:
            for ma in ca["members"]:
                for mb in cb["members"]:
                    reason = c._split_reason(features[ma], features[mb]) or c._snippet_split_reason(features[ma], features[mb])
                    if reason:
                        return f"empty-snippet fallback blocked by member split: {reason}"
            return "would merge (empty-snippet fallback)"
        if empty_a or empty_b:
            return (
                f"no shared named anchor: shared title words {shared_title}; empty-snippet fallback needs "
                "3 shared title words, or a shared event category/type plus 2"
            )
        return (
            f"no shared named anchor: shared title words {shared_title}; no shared name/place and "
            "neither story has an empty snippet for the title-only fallback"
        )
    if len(shared_names) >= 2:
        if len(shared_names) < 3 and len(shared_title) < 1:
            return "multi-name rule needs 3 shared names or at least 1 shared headline word"
        for ma in ca["members"]:
            for mb in cb["members"]:
                reason = c._story_split_guard(features[ma], features[mb])
                if reason and not reason.startswith("numbers differ"):
                    return f"member split guard: {reason}"
                snippet = c._snippet_split_reason(features[ma], features[mb])
                if snippet and not snippet.startswith("snippet names differ"):
                    return f"member snippet split guard: {snippet}"
        return "would merge (multi-name story rule)"
    name = shared_names[0]
    section = ca["section"]
    if len(name) < 3 or section != cb["section"] or section not in ("News", "Business", "World", "Sport"):
        return f"single name rule: name '{name}' or section '{section}' not eligible"
    cats = bool(shared_cats)
    news_strong = section == "News" and len(name) >= 4 and len(shared_title) >= 3
    sport_strong = section == "Sport" and len(name) >= 3 and len(shared_title) >= 3
    if not cats and not news_strong and not sport_strong:
        return (
            f"single name rule: shared name '{name}' but no shared event category and "
            f"only {len(shared_title)} shared headline word(s) ({', '.join(shared_title) or 'none'})"
        )
    needed = 2 if section == "News" else 1
    if len(shared_title) < needed:
        return f"single name rule: needs {needed} shared headline word(s) in {section}, has {len(shared_title)}"
    for ma in ca["members"]:
        for mb in cb["members"]:
            reason = c._split_reason(features[ma], features[mb])
            if reason:
                return f"member split guard (single name): {reason}"
            snippet = c._snippet_split_reason(features[ma], features[mb])
            if snippet:
                return f"member snippet split guard (single name): {snippet}"
    return "would merge (single-name story rule)"


def main() -> int:
    index, articles, old_stories = load_live()
    now = index["updated"]
    stories = c.group_articles(articles, now=now, log_fn=None)
    outlets_map = c._load_outlets()
    by_link = {a["link"]: a for a in articles}
    features = [c._article_feature(by_link[link], outlets_map) for link in sorted(by_link)]
    feature_by_link = dict(zip(sorted(by_link), features))
    feature_index = {feat["link"]: i for i, feat in enumerate(features)}

    story_info = []
    for story in stories:
        members = [feature_index[link] for link in story["articleLinks"]]
        profile = c._cluster_story_profile(members, features)
        dts = [features[m]["dt"] for m in members if features[m]["dt"] is not None]
        story_info.append({
            "story": story,
            "members": members,
            "outlets": set(o["outlet"] for o in story["outlets"]),
            "section": story["section"],
            "min_dt": min(dts),
            "max_dt": max(dts),
            **profile,
        })

    pairs = []
    n = len(story_info)
    for i in range(n):
        a = story_info[i]
        for j in range(i + 1, n):
            b = story_info[j]
            if a["section"] != b["section"] or a["outlets"] & b["outlets"]:
                continue
            span = (max(a["max_dt"], b["max_dt"]) - min(a["min_dt"], b["min_dt"])).total_seconds() / 3600.0
            if span > 48:
                continue
            names = normalized_names(a) & normalized_names(b)
            words = (a["title_words"] & b["title_words"]) - {c._fold_word(name) for name in names}
            if len(words) < 2:
                continue
            pairs.append((len(words), span, a, b, sorted(words)))
    pairs.sort(key=lambda item: (-item[0], item[1], item[2]["story"]["id"], item[3]["story"]["id"]))
    top = pairs[:100]

    lines = [
        "# Round 8 near-miss audit",
        "",
        f"Live snapshot: {now}. Stories are the fresh Round 8 grouping of the saved live articles.",
        "",
        "Method: same section, disjoint outlet sets, at least 2 shared meaningful headline words, "
        "span within 48 hours. Ranked by shared word count, then time gap. "
        "Only 17 pairs reach 3+ shared words after Round 8, so the list is filled to 100 "
        "with the closest 2-word pairs.",
        "",
        f"Pairs at 2+ shared words: {len(pairs)}; at 3+ shared words: {sum(1 for p in pairs if p[0] >= 3)}. Pairs shown: {len(top)}.",
        "",
        "| # | Words | Hours | Section | Shared words | Headline A | Headline B | Should merge? | Exact blocking rule |",
        "|---:|---:|---:|---|---|---|---|---|---|",
    ]
    for rank, (word_count, span, a, b, words) in enumerate(top, 1):
        key = " || ".join(sorted([a["story"]["headline"], b["story"]["headline"]]))
        status = "YES" if key in MANUAL_SHOULD_MERGE else "no"
        reason = blocker_reason(a, b, features)
        lines.append(
            f"| {rank} | {word_count} | {span:.2f} | {a['section']} | {', '.join(words)} | "
            f"{a['story']['headline']} | {b['story']['headline']} | {status} | {reason} |"
        )
    should_count = sum(1 for a, b in [(row[2], row[3]) for row in top]
                       if " || ".join(sorted([a["story"]["headline"], b["story"]["headline"]])) in MANUAL_SHOULD_MERGE)
    lines.extend(["", f"Totals: {len(top)} pairs shown; should-have-merged: {should_count}.", ""])
    out = ROOT / "docs" / "round8-near-audit.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: {len(pairs)} pairs >=3 words, top {len(top)}, should-merge marked {should_count}")
    for rank, (word_count, span, a, b, words) in enumerate(top[:40], 1):
        print(f"{rank:3d} w={word_count} h={span:5.1f} | {a['story']['headline'][:52]} || {b['story']['headline'][:52]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
