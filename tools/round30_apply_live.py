#!/usr/bin/env python3
"""Apply Round 30 fact writer to the newest live data in place.

Keeps the newest live articles and grouping (no regroup from older data) and
writes new build timestamp so the deployed updated moves forward.
"""
from __future__ import annotations

import importlib.util
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("breadth_collect_r30", ROOT / "collector" / "collect.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
spec_ev = importlib.util.spec_from_file_location("breadth_event_2b", ROOT / "collector" / "event.py")
ev = importlib.util.module_from_spec(spec_ev)
spec_ev.loader.exec_module(ev)


def main() -> int:
    # Flag chooses which engine fills event data. Default 'legacy' leaves the live
    # site on the old engine; 'event2b' adds new-engine eventV2 fields only.
    engine = ev.selected_engine()
    data = ROOT / "docs" / "data"
    index = json.loads((data / "index.json").read_text(encoding="utf-8"))
    all_stories = []
    docs = []
    for shard in index.get("shards", []):
        path = data / shard["file"]
        doc = json.loads(path.read_text(encoding="utf-8"))
        docs.append((path, doc))
        all_stories.extend(doc.get("stories") or [])
    # Repair older merged-away stories: move orphaned articles to the keeper shard.
    id_doc = {str(story.get("id")): doc for _path, doc in docs for story in doc.get("stories") or []}
    for _path, doc in docs:
        own_ids = {str(story.get("id")) for story in doc.get("stories") or []}
        amap = doc.get("articleToStory") or {}
        orphan_links = {link for link, sid in amap.items() if str(sid) not in own_ids}
        if orphan_links:
            articles = doc.get("articles") or []
            for art in list(articles):
                link = str(art.get("link") or "")
                if link not in orphan_links:
                    continue
                target_id = str(amap.get(link))
                target_doc = id_doc.get(target_id)
                target_story = next((st for st in (target_doc.get("stories") or []) if str(st.get("id")) == target_id), None) if target_doc else None
                if target_doc is None or target_story is None:
                    import re as _re
                    atoks = {w for w in _re.findall(r"[a-z]{4,}", str(art.get("title") or "").lower())}
                    best = (0, None, None, None)
                    for _p2, d2 in docs:
                        for st in d2.get("stories") or []:
                            stoks = {w for w in _re.findall(r"[a-z]{4,}", str(st.get("headline") or "").lower())}
                            score = len(atoks & stoks)
                            if score > best[0]:
                                best = (score, d2, st, str(st.get("id")))
                    if best[0] >= 2:
                        target_doc, target_story, target_id = best[1], best[2], best[3]
                if target_doc is None or target_story is None:
                    continue
                target_articles = target_doc.get("articles") or []
                if link not in {str(a.get("link") or "") for a in target_articles}:
                    target_articles.append(art)
                target_doc["articles"] = target_articles
                target_doc.setdefault("articleToStory", {})[link] = target_id
                links = list(target_story.get("articleLinks") or [])
                if link not in links:
                    links.append(link)
                target_story["articleLinks"] = links
                articles.remove(art)
                amap.pop(link, None)
            doc["articles"] = articles
            doc["articleToStory"] = amap
    merged = c._round36_merge_event_dupes(all_stories)
    keep_ids = {id(s) for s in merged}
    dropped = [s for s in all_stories if id(s) not in keep_ids]
    doc_by_path = {path: doc for path, doc in docs}
    id_loc = {}
    for path, doc in docs:
        for s in doc.get("stories") or []:
            id_loc[id(s)] = (path, doc)
    for old in dropped:
        key = c._round36_event_merge_key(old)
        keeper = next((s for s in merged if c._round36_event_merge_key(s) == key), None)
        if keeper is None:
            old_links = set(old.get("articleLinks") or [])
            keeper = next((s for s in merged if old_links & set(s.get("articleLinks") or [])), None)
        if keeper is None:
            continue
        old_path, old_doc = id_loc[id(old)]
        keep_path, keep_doc = id_loc[id(keeper)]
        old_links = set(old.get("articleLinks") or [])
        if old_path != keep_path:
            old_articles = old_doc.get("articles") or []
            keep_articles = keep_doc.get("articles") or []
            keep_links = {str(a.get("link") or "") for a in keep_articles}
            moving = [a for a in old_articles if str(a.get("link") or "") in old_links]
            for art in moving:
                if str(art.get("link") or "") not in keep_links:
                    keep_articles.append(art)
            old_doc["articles"] = [a for a in old_articles if str(a.get("link") or "") not in old_links]
            keep_doc["articles"] = keep_articles
            old_map = old_doc.get("articleToStory") or {}
            keep_map = keep_doc.get("articleToStory") or {}
            for link in old_links:
                old_map.pop(link, None)
                keep_map[link] = keeper.get("id")
            old_doc["articleToStory"] = old_map
            keep_doc["articleToStory"] = keep_map
        old_doc["stories"] = [s for s in old_doc.get("stories") or [] if s is not old]
    all_stories = [s for _path, doc in docs for s in (doc.get("stories") or [])]
    r39_state = c._round39_corpus_state(all_stories)
    for path, doc in docs:
        stories = doc.get("stories") or []
        c._round30_apply_stories(stories, corpus_state=r39_state)
        for _story in stories:
            c._round45_refresh_first_metrics(_story)
        doc["stories"] = stories
    all_stories = [s for _path, doc in docs for s in (doc.get("stories") or [])]
    articles = []
    for shard in index.get("shards", []):
        path = data / shard["file"]
        # articles were not stored in docs list above; load from original is still intact
        raw = json.loads(path.read_text(encoding="utf-8"))
        articles.extend(raw.get("articles", []))
    if engine == "event2b":
        _records, event_cards = ev.build_cards(articles)
        link_to_cards = {}
        for card in event_cards:
            for rec in card.get("records") or []:
                link_to_cards.setdefault(rec.get("articleLink"), []).append(card)
        for _path, doc in docs:
            for story in doc.get("stories") or []:
                seen = set()
                out_cards = []
                for link in story.get("articleLinks") or []:
                    for card in link_to_cards.get(link, []):
                        if card["id"] in seen:
                            continue
                        seen.add(card["id"])
                        out_cards.append({
                            "id": card["id"], "action": card["action"], "subjectKey": card["subjectKey"],
                            "subjectType": card["subjectType"], "chip": card.get("chip"),
                            "agreedFacts": card.get("agreedFacts"), "proofsByOutlet": card.get("proofsByOutlet"),
                            "reasonCode": card.get("reasonCode"), "outlets": card.get("outlets"),
                        })
                if out_cards:
                    story["eventV2"] = {"engine": "event2b", "cards": out_cards}
                elif story.get("articleLinks"):
                    story["eventV2"] = {"engine": "event2b", "cards": [], "reasonCode": "no_event_card"}
        index["eventEngine"] = "event2b"
    # rewrite shards after computing quality on updated stories
    by_file = {}
    for path, doc in docs:
        doc["articles"] = sorted(doc.get("articles") or [], key=lambda a: str(a.get("published") or ""), reverse=True)
        doc["storyCount"] = len(doc.get("stories") or [])
        doc["count"] = len(doc.get("articles") or [])
        path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        by_file["stories/" + path.name] = doc
    for shard in index.get("shards", []):
        doc = by_file.get(shard.get("file"))
        if not doc:
            continue
        shard["storyCount"] = len(doc.get("stories") or [])
        shard["storyIds"] = [str(s.get("id")) for s in doc.get("stories") or []]
        shard["count"] = len(doc.get("articles") or [])
        shard["bytes"] = len(json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) + 1
    index["storyIds"] = [str(s.get("id")) for s in all_stories]
    index["storyCount"] = len(all_stories)
    index["updated"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    index["quality"] = c.data_quality_summary(articles, all_stories)
    index["storyCount"] = len(all_stories)
    data.joinpath("index.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    q = index["quality"]
    facts = sum(len(s.get("sharedFacts") or []) for s in all_stories)
    print(
        f"Round30 applied in place ({engine}): updated={index['updated']} total={index['total']} "
        f"stories={index['storyCount']} facts={facts} clean={q['cleanMultiOutletCards']} "
        f"twoDetails={q['storiesWithTwoSharedDetails']} headlineOnly={q['headlineOnlyCards']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
