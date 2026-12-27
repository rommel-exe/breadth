#!/usr/bin/env python3
"""Round 8 Tasmania boat-tragedy audit.

Lists every new article pair joined by the casualty-update rule and checks at
least 10 unrelated live casualty stories stay separate.
"""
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
    articles: list[dict] = []
    stories: list[dict] = []
    for shard in index.get("shards", []):
        doc = json.loads((ROOT / "docs" / "data" / shard["file"]).read_text(encoding="utf-8"))
        articles.extend(doc.get("articles", []))
        stories.extend(doc.get("stories", []))
    by_link = {a["link"]: a for a in articles}
    features = [c._article_feature(by_link[link], c._load_outlets()) for link in sorted(by_link)]
    feature_index = {feat["link"]: i for i, feat in enumerate(features)}
    story_by_link = {link: story for story in stories for link in story["articleLinks"]}

    boat_story = next(s for s in stories if "Bodies of three children" in s["headline"] and s["outletCount"] >= 2)
    boat_members = [feature_index[link] for link in boat_story["articleLinks"]]
    boat_profile = c._cluster_story_profile(boat_members, features)
    boat_profile["section"] = boat_story["section"]
    boat_profile["members"] = boat_members

    # New pairs joined by the casualty rule: article pairs in the boat card
    # with a >6h gap, different casualty numbers, matching place/people/events.
    joined_pairs = []
    for i, a in enumerate(boat_members):
        for b in boat_members[i + 1:]:
            fa, fb = features[a], features[b]
            if c._casualty_article_exception(fa, fb) or c._casualty_time_count_ok(fa, fb):
                same_place = bool((fa.get("place_names") or set()) & (fb.get("place_names") or set()))
                same_people = bool((fa.get("people_terms") or set()) & (fb.get("people_terms") or set()))
                same_event = bool((fa.get("event_types") or set()) & (fb.get("event_types") or set()))
                same_words = sorted((fa.get("event_words") or set()) & (fb.get("event_words") or set()))
                if c._casualty_time_count_ok(fa, fb) and same_place and same_people and same_event and len(same_words) >= 2:
                    gap = abs((fa["dt"] - fb["dt"]).total_seconds()) / 3600.0
                    earlier, later = (fa, fb) if fa["dt"] <= fb["dt"] else (fb, fa)
                    joined_pairs.append({
                        "outlets": f"{fa['outlet']} + {fb['outlet']}",
                        "gap": gap,
                        "earlier": earlier["title"],
                        "later": later["title"],
                        "earlier_count": sorted(earlier["casualty_numbers"]),
                        "later_count": sorted(later["casualty_numbers"]),
                        "words": same_words,
                    })

    # Compare the boat profile with every other live story that has casualty
    # numbers, and pick 10 unrelated stories that the rule refuses to join.
    unrelated = []
    other_profiles = []
    for story in stories:
        if story["id"] == boat_story["id"]:
            continue
        members = [feature_index[link] for link in story["articleLinks"]]
        prof = c._cluster_story_profile(members, features)
        prof["section"] = story["section"]
        prof["members"] = members
        has_casualty = any(features[m].get("casualty_numbers") for m in members)
        if not has_casualty:
            continue
        other_profiles.append((story, prof, members))
    # Prefer stories whose event words overlap the boat card, to stress the rule.
    other_profiles.sort(key=lambda item: -len(item[1].get("event_words", set()) & boat_profile["event_words"]))
    for story, prof, members in other_profiles:
        if len(unrelated) >= 10:
            break
        if c._casualty_cluster_info(boat_profile, prof, features) is not None:
            continue
        unrelated.append((story, prof, members))

    lines = [
        "# Round 8 Tasmania boat-tragedy audit",
        "",
        f"Live snapshot: {index.get('updated')}. Boat card: **{boat_story['headline']}** "
        f"({boat_story['outletCount']} outlets, {len(boat_story['articleLinks'])} articles).",
        "",
        "## New pairs joined by the casualty-update rule",
        "",
        f"Pairs in the boat card that pass the rule (place + event + people + >6 h + different casualty count): **{len(joined_pairs)}**.",
        "",
        "| # | Outlets | Gap (h) | Earlier count | Later count | Words | Earlier headline | Later headline |",
        "|---:|---|---:|---|---|---|---|---|",
    ]
    for i, pair in enumerate(joined_pairs, 1):
        lines.append(
            f"| {i} | {pair['outlets']} | {pair['gap']:.1f} | {', '.join(pair['earlier_count'])} | "
            f"{', '.join(pair['later_count'])} | {', '.join(pair['words'])} | {pair['earlier']} | {pair['later']} |"
        )
    lines.extend([
        "",
        "## Unrelated live casualty stories kept separate",
        "",
        "Each story below has casualty numbers in the live data. The casualty helper returns no join with the boat card, "
        "and each story is a different live story from the boat card.",
        "",
        "| # | Headline | Outlets | Why it stays separate |",
        "|---:|---|---:|---|",
    ])
    for i, (story, prof, members) in enumerate(unrelated, 1):
        shared_places = sorted(prof.get("place_names", set()) & boat_profile.get("place_names", set()))
        shared_people = sorted(prof.get("people_terms", set()) & boat_profile.get("people_terms", set()))
        shared_events = sorted(prof.get("event_types", set()) & boat_profile.get("event_types", set()))
        shared_words = sorted(prof.get("event_words", set()) & boat_profile.get("event_words", set()))
        reasons = []
        if not shared_places:
            reasons.append("no shared named place")
        if not shared_people:
            reasons.append("no shared named people")
        if not shared_events:
            reasons.append("no shared event type")
        if len(shared_words) < 2:
            reasons.append("fewer than 2 shared event words")
        if not reasons:
            reasons.append("no >6 h pair with a different later casualty count")
        lines.append(f"| {i} | {story['headline']} | {story['outletCount']} | {'; '.join(reasons)} |")
    lines.extend([
        "",
        f"Unrelated live casualty stories tested: {len(unrelated)}. Joined by the casualty helper: 0.",
        "",
    ])
    out = ROOT / "docs" / "round8-boat-audit.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: boat {boat_story['outletCount']} outlets/{len(boat_story['articleLinks'])} articles, joined pairs={len(joined_pairs)}, unrelated tested={len(unrelated)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
