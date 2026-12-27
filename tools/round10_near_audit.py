#!/usr/bin/env python3
"""Round 10 near-miss audit over every remaining genuine multi-owner pair.

Same-owner copies and syndicated cards are excluded. Criteria: same section,
disjoint outlet sets, at least 2 shared meaningful headline words, span within
48 hours. Every pair is listed, not only the top 100.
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

MANUAL_SHOULD_MERGE: set[str] = set()  # All five Round 8 near pairs are now merged; no manual YES remains.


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
    genuine_stories = [
        story for story in stories
        if int(story.get("outletCount") or 0) >= 2
        and not story.get("syndicated")
        and not story.get("sameOwnerCopy")
        and int(story.get("ownerGroupCount") or 0) >= 2
    ]
    for story in genuine_stories:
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
            pairs.append((len(words), span, a, b, sorted(words)))
    pairs.sort(key=lambda item: (-item[0], item[1], item[2]["story"]["id"], item[3]["story"]["id"]))
    top = pairs

    should_pairs = [(wc, span, a, b, words, blocker_reason(a, b, features)) for wc, span, a, b, words in pairs if blocker_reason(a, b, features).startswith("would merge")]
    lines = [
        "# Round 10 near-miss audit (honest genuine multi-owner set)",
        "",
        f"Live snapshot: {now}. Genuine multi-owner stories: {len(genuine_stories)}. Same-owner copy cards and syndicated cards are excluded.",
        "",
        "Method: same section, disjoint outlet sets, span within 48 hours. Every such genuine multi-owner pair is listed, not only those with 2+ shared headline words or the top 100. A pair is marked **YES** when the collector's rules say it would merge; no manual exceptions are used. Pairs with overlapping outlets cannot merge because a story cannot hold the same outlet twice.",
        "",
        f"Same-section genuine pairs with disjoint outlet sets (the near-audit universe): {len(pairs)}; at 2+ shared words: {sum(1 for p in pairs if p[0] >= 2)}; at 3+ shared words: {sum(1 for p in pairs if p[0] >= 3)}. Every one is listed: {len(top)}. Pairs that still should merge: {len(should_pairs)}.",
        "",
        "| # | Words | Hours | Section | Shared words | Headline A | Headline B | Should merge? | Exact rule |",
        "|---:|---:|---:|---|---|---|---|---|---|",
    ]
    for rank, (word_count, span, a, b, words, reason) in enumerate(
        [(wc, span, a, b, words, blocker_reason(a, b, features)) for wc, span, a, b, words in top], 1
    ):
        status = "YES" if reason.startswith("would merge") else "no"
        lines.append(
            f"| {rank} | {word_count} | {span:.2f} | {a['section']} | {', '.join(words)} | "
            f"{a['story']['headline']} | {b['story']['headline']} | {status} | {reason} |"
        )
    lines.extend([
        "",
        f"Totals: {len(top)} genuine multi-owner pairs listed; should-have-merged: {len(should_pairs)}.",
        "",
    ])
    out = ROOT / "docs" / "round10-near-audit.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: genuine={len(genuine_stories)}, pairs >=2 words={len(pairs)}, >=3 words={sum(1 for p in pairs if p[0] >= 3)}, should-merge={len(should_pairs)}")
    for wc, span, a, b, words, reason in should_pairs:
        print(f"SHOULD-MERGE w={wc} h={span:.1f} | {a['story']['headline'][:60]} || {b['story']['headline'][:60]} | {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
