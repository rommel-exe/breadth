#!/usr/bin/env python3
"""Round 11 recall audit over every single-outlet story pair.

For every pair of single-outlet cards from different outlets within 48 hours,
score headline and snippet overlap, shared rare names and shared numbers, then
list the highest scoring pairs for hand review.
"""
from __future__ import annotations

import importlib.util
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


def parse_dt(text: str):
    return datetime.fromisoformat(str(text).replace("Z", "+00:00"))


def load_live():
    index = json.loads((ROOT / "docs" / "data" / "index.json").read_text(encoding="utf-8"))
    articles: list[dict] = []
    stories: list[dict] = []
    for shard in index.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        articles.extend(doc.get("articles", []))
        stories.extend(doc.get("stories", []))
    return index, articles, stories


def article_for_single(story: dict, by_link: dict[str, dict], outlets: dict[str, dict]) -> dict:
    entry = (story.get("outlets") or [{}])[0]
    link = entry.get("link") or (story.get("articleLinks") or [""])[0]
    article = by_link.get(link)
    if article:
        return article
    return {
        "outlet": entry.get("outlet") or "",
        "outletName": entry.get("outletName") or "",
        "title": entry.get("headline") or story.get("headline") or "",
        "summary": entry.get("snippet") or "",
        "link": entry.get("link") or link,
        "published": entry.get("published") or story.get("published") or "",
        "section": entry.get("section") or story.get("section") or "",
    }


def main() -> int:
    index, articles, stories = load_live()
    outlets = c._load_outlets()
    by_link = {c._article_story_link(a): a for a in articles}
    singles = [s for s in stories if int(s.get("outletCount") or 0) == 1 and not s.get("sameOwnerCopy") and not s.get("syndicated")]
    feats = []
    for story in singles:
        article = article_for_single(story, by_link, outlets)
        feat = c._article_feature(article, outlets)
        feat["story_id"] = story.get("id")
        feat["section"] = story.get("section") or feat.get("section") or ""
        feats.append(feat)
    feats.sort(key=lambda f: (f["dt"], f["link"]) if f.get("dt") else (datetime.min.replace(tzinfo=None), f["link"]))
    rows = []
    n = len(feats)
    for i in range(n):
        a = feats[i]
        for j in range(i + 1, n):
            b = feats[j]
            if a.get("dt") is None or b.get("dt") is None:
                continue
            hours = abs((b["dt"] - a["dt"]).total_seconds()) / 3600.0
            if hours > 48.0:
                break
            if a["outlet"] == b["outlet"]:
                continue
            title_shared = a["title_words"] & b["title_words"]
            name_shared = set(a.get("anchor_names") or set()) & set(b.get("anchor_names") or set())
            number_shared = set(a.get("anchor_numbers") or set()) & set(b.get("anchor_numbers") or set())
            story_names = (set(a.get("story_names") or set()) | set(a.get("place_names") or set())) & (
                set(b.get("story_names") or set()) | set(b.get("place_names") or set())
            )
            story_names = {x for x in story_names if not x.endswith("-like")}
            snippet_a = c._meaningful_tokens(a.get("snippet") or "")
            snippet_b = c._meaningful_tokens(b.get("snippet") or "")
            snippet_shared = set(snippet_a) & set(snippet_b)
            title_union = (a["title_words"] | b["title_words"]) or {""}
            title_jacc = len(title_shared) / len(title_union)
            snippet_jacc = len(snippet_shared) / len(set(snippet_a) | set(snippet_b)) if (snippet_a or snippet_b) else 0.0
            exact_title = bool(a.get("title_norm")) and a.get("title_norm") == b.get("title_norm")
            # Score gives weight to shared headline words and rare anchors, then snippet overlap.
            score = (
                4.0 * len(title_shared)
                + 5.0 * len(name_shared)
                + 4.0 * len(number_shared)
                + 3.0 * len(story_names)
                + 8.0 * title_jacc
                + 3.0 * snippet_jacc
            )
            if exact_title:
                score += 15.0
            if score <= 0:
                continue
            rows.append({
                "score": round(score, 2),
                "hours": round(hours, 1),
                "same_section": a["section"] == b["section"],
                "exact_title": exact_title,
                "left_story": a["story_id"], "right_story": b["story_id"],
                "left_outlet": a["outlet"], "left_section": a["section"],
                "right_outlet": b["outlet"], "right_section": b["section"],
                "left_title": a["title"], "right_title": b["title"],
                "left_snippet": a.get("snippet") or "", "right_snippet": b.get("snippet") or "",
                "shared_title": sorted(title_shared),
                "shared_names": sorted(name_shared),
                "shared_numbers": sorted(number_shared),
                "shared_story_names": sorted(story_names),
                "title_jaccard": round(title_jacc, 2),
                "snippet_jaccard": round(snippet_jacc, 2),
                "split_reason": c._split_reason(a, b),
                "snippet_split_reason": c._snippet_split_reason(a, b),
            })
    rows.sort(key=lambda r: (-r["score"], r["hours"], r["left_title"]))
    out = {
        "snapshot": index.get("updated"),
        "singleStories": len(singles),
        "pairsWithin48h": len(rows),
        "top": rows[:250],
    }
    (ROOT / "tools" / "round11_recall_pairs.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"single stories: {len(singles)}; pairs within 48h: {len(rows)}")
    for rank, row in enumerate(rows[:60], 1):
        print(f"{rank:2d} score={row['score']:5.1f} h={row['hours']:4.1f} sec={'same' if row['same_section'] else row['left_section']+'/'+row['right_section']}")
        print(f"   {row['left_outlet']}: {row['left_title'][:95]}")
        print(f"   {row['right_outlet']}: {row['right_title'][:95]}")
        print(f"   title={row['shared_title']} names={row['shared_names']} nums={row['shared_numbers']} story={row['shared_story_names'][:6]} tj={row['title_jaccard']} sj={row['snippet_jaccard']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
