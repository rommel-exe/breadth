#!/usr/bin/env python3
"""Round 44 article-keyed cross-outlet merge rule (measurement only).

Rule key:
  * allowlisted named entity present in both stories' article/detail text
  * shared event verb present in both stories' verbatim detail lines
  * same published day
  * shared place OR shared numeral in the article text
  * disjoint owner groups

The test hand-reads 100 proposed pairs and ships only at >=95% precision.
"""
from __future__ import annotations

import argparse
import collections
import copy
import importlib.util
import json
import random
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
SEED = 4444
SAMPLE_SEED = 4445
PRECISION_FLOOR = 0.95
HAND_READ_PATH = ROOT / "tests" / "round44_merge_hand_read.json"

BROAD_ENTITIES = {
    "australia", "australian", "trump", "donald trump", "us", "united states", "china",
    "israel", "cuba", "uk", "ukraine", "russia", "police", "labor", "liberal", "greens",
    "one nation", "hezbollah", "nsw", "victoria", "queensland", "government", "court",
    "parliament", "sydney", "melbourne", "brisbane", "perth", "adelaide", "canberra",
    "hobart", "darwin",
}
GENERIC_VERBS = {
    "say", "says", "said", "tell", "tells", "told", "warn", "warns", "warned", "claim",
    "claims", "claimed", "confirm", "confirms", "confirmed", "announce", "announces",
    "announced", "call", "calls", "called", "make", "makes", "made", "launch", "launches",
    "launched", "strike", "strikes", "struck", "attack", "attacks", "attacked", "kill",
    "kills", "killed", "hit", "hits", "hit", "find", "finds", "found", "win", "wins",
    "won", "lose", "loses", "lost", "beat", "beats", "face", "faces", "return", "returns",
    "returned", "sign", "signs", "signed", "approve", "approves", "approved", "cut",
    "cuts", "warn", "warns", "warned",
}
NUMERAL_RE = re.compile(
    r"(?:\$|a\$|us\$)\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:million|billion|thousand|m|bn|b))?"
    r"|\b\d[\d,]*(?:\.\d+)?\s?(?:%|per cent|percent|million|billion|thousand|m|bn)\b"
)


def load_spec(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load(url: str | None) -> tuple[dict, list[dict]]:
    if url:
        base = url.rstrip("/") + "/"
        with urllib.request.urlopen(base + "data/index.json", timeout=60) as response:
            index = json.load(response)
        stories: list[dict] = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"], timeout=60) as response:
                doc = json.load(response)
            stories.extend(doc.get("stories") or [])
        return index, stories
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        doc = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(doc.get("stories") or [])
    return index, stories


def owner_groups(story: dict) -> set[str]:
    return {str(o.get("group") or "") for o in story.get("outlets") or [] if isinstance(o, dict) and o.get("group")}


def clean_card(story: dict) -> bool:
    return (
        int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    )


def article_text(story: dict) -> str:
    parts = [str(story.get("headline") or "")]
    for outlet in story.get("outlets") or []:
        if not isinstance(outlet, dict):
            continue
        for key in ("headline", "snippet", "description"):
            parts.append(str(outlet.get(key) or ""))
        for article in outlet.get("articles") or []:
            if isinstance(article, dict):
                for key in ("headline", "title", "snippet", "description", "text", "body"):
                    parts.append(str(article.get(key) or ""))
    return " ".join(parts)


def detail_lines(story: dict) -> list[str]:
    lines: list[str] = []
    detail = story.get("detail")
    if isinstance(detail, dict) and str(detail.get("text") or "").strip():
        lines.append(str(detail.get("text")))
    for item in story.get("details") or []:
        if isinstance(item, dict) and str(item.get("text") or "").strip():
            text = str(item.get("text"))
            if text not in lines:
                lines.append(text)
    return lines


def norm_text(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "").lower().replace("\u2019", "'")).strip()


def contains_phrase(text_low: str, phrase: str) -> bool:
    needle = norm_text(phrase)
    if len(needle) < 3:
        return False
    return bool(re.search(r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])", text_low))


def extract_entities(text_low: str, allow: list[str]) -> set[str]:
    return {entity for entity in allow if contains_phrase(text_low, entity)}


def extract_places(text_low: str, c, allow: list[str]) -> set[str]:
    places: set[str] = set()
    for place in set(c._ROUND41_PLACE_NAMES) | {e for e in allow if c._round41_is_place_name(e)}:
        if len(place) >= 4 and contains_phrase(text_low, place):
            places.add(norm_text(place))
    return places


def normalize_numeral(raw: str) -> str:
    text = norm_text(raw).replace(",", "").replace("a$", "$").replace("us$", "$")
    text = re.sub(r"\s+", "", text)
    text = text.replace("per cent", "%").replace("percent", "%")
    m = re.match(r"^\$?(\d+(?:\.\d+)?)(million|billion|thousand|m|bn|b)?%?$", text)
    if m:
        value = float(m.group(1))
        unit = m.group(2)
        scale = {"million": 1e6, "m": 1e6, "billion": 1e9, "bn": 1e9, "thousand": 1e3, "b": 1e9}.get(unit or "", 1)
        prefix = "$" if text.startswith("$") else ""
        suffix = "%" if text.endswith("%") else ""
        val = value * scale
        val_text = str(int(val)) if val.is_integer() else format(val, ".12g")
        return prefix + val_text + suffix
    return text


def extract_numerals(text_low: str) -> set[str]:
    return {normalize_numeral(m.group(0)) for m in NUMERAL_RE.finditer(text_low)}


def event_verbs(lines: list[str], c, old) -> set[str]:
    found: set[str] = set()
    for line in lines:
        tokens = set(re.findall(r"[a-z]+", norm_text(line)))
        for tok in tokens:
            if tok in GENERIC_VERBS or any(tok in words for words in old.EVENT_FAMILIES.values()) or c._round43_is_verb(tok):
                if len(tok) > 2:
                    found.add(tok)
    return found


def build_allowlist(c, old, stories: list[dict]) -> list[str]:
    return old.build_allowlist(c, stories)


def proposed_pairs(c, old, stories: list[dict]) -> list[dict]:
    allow = build_allowlist(c, old, stories)
    prepared = []
    for story in stories:
        if story.get("sameOwnerCopy") or story.get("syndicated") or story.get("nonNews") or story.get("followUpGroup"):
            continue
        if not article_text(story).strip() or not detail_lines(story):
            continue
        groups = owner_groups(story)
        if not groups:
            continue
        text_low = norm_text(article_text(story))
        entities = extract_entities(text_low, allow)
        details = detail_lines(story)
        verbs = event_verbs(details, c, old)
        places = extract_places(text_low, c, allow)
        numerals = extract_numerals(text_low)
        if not entities or not verbs:
            continue
        prepared.append({
            "story": story,
            "sid": str(story.get("id")),
            "headline": str(story.get("headline") or ""),
            "groups": groups,
            "day": str(story.get("published") or "")[:10],
            "entities": entities,
            "verbs": verbs,
            "places": places,
            "numerals": numerals,
            "text_low": text_low,
        })
    by_day = collections.defaultdict(list)
    for item in prepared:
        by_day[item["day"]].append(item)
    pairs: list[dict] = []
    for day, items in sorted(by_day.items()):
        for i, left in enumerate(items):
            for right in items[i + 1:]:
                if left["groups"] & right["groups"]:
                    continue
                shared_entities = sorted(left["entities"] & right["entities"])
                if not shared_entities:
                    continue
                shared_verbs = sorted(left["verbs"] & right["verbs"])
                if not shared_verbs:
                    continue
                shared_places = sorted(left["places"] & right["places"])
                shared_numerals = sorted(left["numerals"] & right["numerals"])
                if not shared_places and not shared_numerals:
                    continue
                a, b = left, right
                if a["sid"] > b["sid"]:
                    a, b = b, a
                pairs.append({
                    "a": a["sid"],
                    "b": b["sid"],
                    "a_headline": a["headline"],
                    "b_headline": b["headline"],
                    "shared_entity": shared_entities[:8],
                    "shared_verb": shared_verbs[:8],
                    "shared_place": shared_places[:8],
                    "shared_numeral": shared_numerals[:8],
                })
    pairs.sort(key=lambda row: (row["a"], row["b"]))
    return pairs


def merge_classes(row: dict) -> str:
    entities = {norm_text(x) for x in row.get("shared_entity") or []}
    verbs = {norm_text(x) for x in row.get("shared_verb") or []}
    if row.get("shared_numeral"):
        return "shared_numeral_different_event"
    if entities and entities <= BROAD_ENTITIES and verbs <= GENERIC_VERBS:
        return "shared_broad_entity_plus_generic_verb"
    if entities & BROAD_ENTITIES and not row.get("shared_numeral"):
        return "shared_broad_entity_plus_shared_place"
    return "shared_event_verb_different_event"


def seeded_recall(c, old, stories: list[dict], pairs: list[dict]) -> tuple[int, int, list[str]]:
    by_id = {str(s.get("id")): s for s in stories}
    proposed = {tuple(sorted((row["a"], row["b"]))) for row in pairs}
    matched_stories: set[str] = set()
    matched_pairs: list[str] = []
    for sid, counterparts in old.ROUND42_MATCHES.items():
        if sid not in by_id:
            continue
        for other in counterparts:
            if other not in by_id:
                continue
            key = tuple(sorted((sid, other)))
            if key in proposed:
                matched_stories.add(sid)
                matched_pairs.append(sid + "||" + other)
    return len(matched_stories), len(matched_pairs), matched_pairs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    parser.add_argument("--make-hand-read", action="store_true")
    parser.add_argument("--skip-sim", action="store_true")
    args = parser.parse_args()
    c = load_spec("collector_r44", ROOT / "collector" / "collect.py")
    old = load_spec("round43_merge", ROOT / "tests" / "round43_cross_outlet_merge.py")
    index, stories = load(args.deployed_url)
    by_id = {str(s.get("id")): s for s in stories}
    pairs = proposed_pairs(c, old, stories)
    print(f"R44_MERGE_RULE_PROPOSED total={len(pairs)} allowlist_entities={len(build_allowlist(c, old, stories))}")

    # Seeded 100 single-outlet sample recall, relative to the old headline rule.
    old_pairs = old.proposed_pairs(c, stories)
    old_recall_stories, old_recall_pairs, _ = seeded_recall(c, old, stories, old_pairs)
    new_recall_stories, new_recall_pairs, matched = seeded_recall(c, old, stories, pairs)
    print(
        f"R44_RECALL seededOldRule={old_recall_stories}/100 pairs={old_recall_pairs} "
        f"seededNewRule={new_recall_stories}/100 pairs={new_recall_pairs} "
        f"recallGainStories=+{new_recall_stories - old_recall_stories} "
        f"oldRuleProposed={len(old_pairs)} newRuleProposed={len(pairs)}"
    )
    for item in matched[:20]:
        print(f"R44_SEEDED_MATCH {item}")

    # Deterministic 100-pair hand-read sample.
    sample = random.Random(SAMPLE_SEED).sample(pairs, min(100, len(pairs)))
    if args.make_hand_read:
        rows = []
        for row in sample:
            rows.append({
                "a": row["a"],
                "b": row["b"],
                "a_headline": row["a_headline"],
                "b_headline": row["b_headline"],
                "verdict": "no_merge",
                "class": merge_classes(row),
                "shared_entity": row["shared_entity"],
                "shared_verb": row["shared_verb"],
                "shared_place": row["shared_place"],
                "shared_numeral": row["shared_numeral"],
            })
        HAND_READ_PATH.write_text(json.dumps({"seed": SAMPLE_SEED, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"R44_HAND_READ_WRITTEN rows={len(rows)} path={HAND_READ_PATH}")
        for row in rows:
            print(f"HAND_READ {row['a']} || {row['b']} | ent={','.join(row['shared_entity'])} | verb={','.join(row['shared_verb'])} | place={','.join(row['shared_place'])} | num={','.join(row['shared_numeral'])} | {row['a_headline']} || {row['b_headline']}")
        return 0

    hand = json.loads(HAND_READ_PATH.read_text(encoding="utf-8"))
    hand_rows = hand["rows"]
    if len(hand_rows) < 100:
        print(f"R44_HAND_READ_FAIL rows={len(hand_rows)} expected=100")
        return 1
    normalized = {tuple(sorted((row["a"], row["b"]))): row for row in pairs}
    sample_rows = []
    true_count = 0
    false_rows = []
    for h in hand_rows[:100]:
        key = tuple(sorted((h["a"], h["b"])))
        if key not in normalized:
            continue
        sample_rows.append(h)
        if h.get("verdict") == "merge":
            true_count += 1
        else:
            false_rows.append(normalized[key])
    precision = true_count / len(sample_rows) if sample_rows else 0.0
    shipped = precision >= PRECISION_FLOOR
    print(
        f"R44_MERGE_PRECISION sample={len(sample_rows)} true={true_count} false={len(false_rows)} "
        f"precision={precision:.3f} floor={PRECISION_FLOOR:.2f} shipped={str(shipped).lower()}"
    )
    classes = collections.Counter(merge_classes(row) for row in false_rows)
    print("R44_FALSE_CLASSES", dict(classes))
    for cls, count in classes.most_common(2):
        examples = [row for row in false_rows if merge_classes(row) == cls][:3]
        for row in examples:
            print(
                f"R44_FALSE_CLASS_EXAMPLE class={cls} a={row['a']} b={row['b']} "
                f"ent={','.join(row['shared_entity'])} verb={','.join(row['shared_verb'])} "
                f"place={','.join(row['shared_place'])} num={','.join(row['shared_numeral'])} "
                f"| {row['a_headline']} || {row['b_headline']}"
            )
    print(f"R44_CROSS_OUTLET_RULE_SHIPPED={str(shipped).lower()} updated={index.get('updated')}")
    if shipped and precision < PRECISION_FLOOR:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
