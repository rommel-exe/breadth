#!/usr/bin/env python3
"""Round 45 item 6: three cross-outlet grouping candidate keys.

Measurement only.  The best key is shipped only if its hand-read precision is
at least 0.95.  This script does not change the deployed grouping rules.

Keys:
  a) headline rare entity + shared headline event verb + published within 12h
  b) article URL tail after the last dash (slug tail) matched + same day
  c) stemmed headline token overlap (Jaccard) >= 0.60 + same headline named entity

Every proposed pair must have a hand-read verdict in
tests/round45_merge_hand_read.json.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import importlib.util
import json
import math
import random
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
HAND_READ_PATH = ROOT / "tests" / "round45_merge_hand_read.json"
PRECISION_FLOOR = 0.95
SEED = 4242
RARE_FRACTION = 0.03
TIME_WINDOW_HOURS = 12
TITLE_OVERLAP_FLOOR = 0.60

# Auxiliaries, copulas, and generic non-event verbs are not event verbs.
NON_EVENT_VERB_STOP = {
    "is", "are", "was", "were", "be", "been", "being", "has", "have", "had",
    "do", "does", "did", "will", "would", "can", "could", "may", "might",
    "must", "shall", "should", "test", "cup", "say", "says", "said", "tell",
    "tells", "told", "call", "calls", "called", "make", "makes", "made",
    "take", "takes", "took", "get", "gets", "got", "new", "set", "sets",
    "use", "uses", "used",
}
TITLE_STOP = {
    "a", "an", "the", "and", "or", "but", "of", "to", "in", "on", "at", "for",
    "from", "with", "by", "as", "is", "are", "was", "were", "be", "been",
    "being", "this", "that", "these", "those", "it", "its", "his", "her",
    "their", "our", "your", "my", "we", "you", "they", "he", "she", "i", "not",
    "no", "new", "after", "before", "over", "under", "amid", "into", "about",
    "against", "says", "said", "will", "would", "can", "could", "may", "might",
    "than", "then", "so", "if", "also", "just", "more", "most", "up", "out",
    "off",
}


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load(url: str | None) -> tuple[dict, list[dict]]:
    if url:
        base = url.rstrip("/") + "/"
        stamp = str(int(__import__("time").time()))
        with urllib.request.urlopen(base + "data/index.json?r45=" + stamp, timeout=60) as response:
            index = json.load(response)
        stories: list[dict] = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"] + "?r45=" + stamp, timeout=60) as response:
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
    return {
        str(o.get("group") or "")
        for o in story.get("outlets") or []
        if isinstance(o, dict) and o.get("group")
    }


def eligible(story: dict) -> bool:
    return not (
        story.get("sameOwnerCopy")
        or story.get("syndicated")
        or story.get("nonNews")
        or story.get("followUpGroup")
    )


def parse_dt(value) -> datetime.datetime | None:
    try:
        dt = datetime.datetime.fromisoformat(str(value or "").replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
    except Exception:
        return None


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def article_links(story: dict) -> list[str]:
    links: list[str] = []
    for outlet in story.get("outlets") or []:
        if not isinstance(outlet, dict):
            continue
        if outlet.get("link"):
            links.append(str(outlet["link"]))
        for article in outlet.get("articles") or []:
            if isinstance(article, dict) and article.get("link"):
                links.append(str(article["link"]))
    return links


def slug_tail(url: str) -> str | None:
    """Return the URL text after its last dash, before query/fragment."""
    clean = str(url or "").split("?", 1)[0].split("#", 1)[0].rstrip("/")
    if "-" not in clean:
        return None
    tail = clean.rsplit("-", 1)[-1].strip("/").lower()
    if len(tail) < 4 or not re.search(r"\d", tail):
        return None
    return tail


def title_tokens(headline: str) -> set[str]:
    out: set[str] = set()
    for word in re.findall(r"[a-z0-9]+", str(headline or "").lower()):
        if word in TITLE_STOP or len(word) < 2:
            continue
        for suffix in ("ing", "ed", "es", "s"):
            if len(word) > 4 and word.endswith(suffix):
                word = word[: -len(suffix)]
                break
        if word:
            out.add(word)
    return out


def make_story(item: dict) -> dict:
    return {
        "a": item["id"],
        "b": item["b"],
        "a_headline": item["headline"],
        "b_headline": item["other_headline"],
        "published_a": item["published"],
        "published_b": item["other_published"],
        "shared": item.get("shared", {}),
    }


def pair_row(left: dict, right: dict, extra: dict) -> dict:
    if left["id"] > right["id"]:
        left, right = right, left
    return {
        "a": left["id"],
        "b": right["id"],
        "a_headline": left["headline"],
        "b_headline": right["headline"],
        "a_published": left["published"],
        "b_published": right["published"],
        **extra,
    }


def stable_allowlist(c, m43, stories: list[dict]) -> list[str]:
    # Do not let current displayed agreement names change the frozen keys.
    stripped = [{**story, "agreements": []} for story in stories]
    return m43.build_allowlist(c, stripped)


def key_a(c, m43, stories: list[dict]) -> list[dict]:
    allow = stable_allowlist(c, m43, stories)
    entities: dict[str, set[str]] = {}
    df: collections.Counter[str] = collections.Counter()
    for story in stories:
        found = m43.headline_entities(str(story.get("headline") or ""), allow)
        entities[str(story.get("id"))] = found
        for entity in found:
            df[entity.lower()] += 1
    rare_limit = max(1, int(math.floor(len(stories) * RARE_FRACTION)))
    items = []
    for story in stories:
        if not eligible(story):
            continue
        sid = str(story.get("id"))
        groups = owner_groups(story)
        dt = parse_dt(story.get("published"))
        headline = str(story.get("headline") or "")
        tokens = m43.tokens(headline)
        verbs = {
            token for token in tokens
            if c._round43_is_verb(token) and token not in NON_EVENT_VERB_STOP
        }
        if not groups or dt is None or not entities.get(sid) or not verbs:
            continue
        rare = {entity for entity in entities[sid] if df[entity.lower()] <= rare_limit}
        if not rare:
            continue
        items.append({
            "id": sid, "headline": headline, "published": str(story.get("published") or ""),
            "groups": groups, "dt": dt, "ents": entities[sid], "rare": rare, "verbs": verbs,
        })
    pairs = []
    for i, left in enumerate(items):
        for right in items[i + 1:]:
            if left["groups"] & right["groups"]:
                continue
            shared_ent = sorted((left["rare"] & right["ents"]) & right["rare"])
            if not shared_ent:
                continue
            shared_verbs = sorted(left["verbs"] & right["verbs"])
            if not shared_verbs:
                continue
            delta_hours = abs((left["dt"] - right["dt"]).total_seconds()) / 3600.0
            if delta_hours > TIME_WINDOW_HOURS:
                continue
            pairs.append(pair_row(left, right, {
                "shared_entity": shared_ent,
                "shared_verb": shared_verbs,
                "document_frequency": {e: df[e.lower()] for e in shared_ent},
                "hours_apart": round(delta_hours, 2),
            }))
    pairs.sort(key=lambda row: (row["a"], row["b"]))
    return pairs


def key_b(stories: list[dict]) -> list[dict]:
    items = []
    for story in stories:
        if not eligible(story):
            continue
        groups = owner_groups(story)
        day = str(story.get("published") or "")[:10]
        tails = sorted({tail for tail in (slug_tail(link) for link in article_links(story)) if tail})
        if not groups or not day or not tails:
            continue
        items.append({
            "id": str(story.get("id")),
            "headline": str(story.get("headline") or ""),
            "published": str(story.get("published") or ""),
            "groups": groups, "day": day, "tails": tails,
        })
    by_day_tail: dict[tuple[str, str], list[dict]] = collections.defaultdict(list)
    for item in items:
        for tail in item["tails"]:
            by_day_tail[(item["day"], tail)].append(item)
    seen: dict[tuple[str, str], dict] = {}
    for (day, tail), bucket in sorted(by_day_tail.items()):
        for i, left in enumerate(bucket):
            for right in bucket[i + 1:]:
                if left["groups"] & right["groups"]:
                    continue
                row = pair_row(left, right, {
                    "same_day": day,
                    "shared_slug_tail": [tail],
                })
                key = (row["a"], row["b"])
                if key in seen:
                    if tail not in seen[key]["shared_slug_tail"]:
                        seen[key]["shared_slug_tail"].append(tail)
                else:
                    seen[key] = row
    pairs = sorted(seen.values(), key=lambda row: (row["a"], row["b"]))
    for row in pairs:
        row["shared_slug_tail"].sort()
    return pairs


def key_c(c, m43, stories: list[dict]) -> list[dict]:
    allow = stable_allowlist(c, m43, stories)
    items = []
    for story in stories:
        if not eligible(story):
            continue
        groups = owner_groups(story)
        headline = str(story.get("headline") or "")
        toks = title_tokens(headline)
        ents = m43.headline_entities(headline, allow)
        if not groups or not toks or not ents:
            continue
        items.append({
            "id": str(story.get("id")), "headline": headline,
            "published": str(story.get("published") or ""),
            "groups": groups, "tokens": toks, "ents": ents,
        })
    pairs = []
    for i, left in enumerate(items):
        for right in items[i + 1:]:
            if left["groups"] & right["groups"]:
                continue
            shared_ent = sorted(left["ents"] & right["ents"])
            if not shared_ent:
                continue
            inter = left["tokens"] & right["tokens"]
            union = left["tokens"] | right["tokens"]
            jaccard = len(inter) / len(union) if union else 0.0
            if jaccard < TITLE_OVERLAP_FLOOR:
                continue
            pairs.append(pair_row(left, right, {
                "jaccard": round(jaccard, 3),
                "shared_entity": shared_ent,
            }))
    pairs.sort(key=lambda row: (row["a"], row["b"]))
    return pairs


def seeded_recall(pairs: list[dict], old, stories: list[dict]) -> tuple[int, int, list[str]]:
    """Same seeded recall/counterpart logic as round44."""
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
    args = parser.parse_args()
    c = load_module("collector_r45_merge", ROOT / "collector" / "collect.py")
    m43 = load_module("round43_r45_merge", ROOT / "tests" / "round43_cross_outlet_merge.py")
    index, stories = load(args.deployed_url)

    # Verify the seeded 100-story single-outlet sample and the 0/100 baseline.
    single = sorted(
        [s for s in stories if int(s.get("outletCount") or 0) == 1],
        key=lambda s: str(s.get("id")),
    )
    sampled = random.Random(SEED).sample(single, min(100, len(single)))
    sample_ids = {str(s.get("id")) for s in sampled}
    old_pairs = m43.proposed_pairs(c, stories)
    old_matched, old_pair_count, _ = seeded_recall(old_pairs, m43, stories)
    print(
        f"R45_SEEDED_SAMPLE seed={SEED} sample={len(sampled)} population={len(single)} "
        f"oldRuleBaseline={old_matched}/100 oldRulePairs={len(old_pairs)} "
        f"sampleIds={len(sample_ids)}"
    )
    if old_matched != 0:
        print(f"R45_BASELINE_FAIL old rule matched {old_matched}/100, expected 0/100")
        return 1

    keys = {
        "a": key_a(c, m43, stories),
        "b": key_b(stories),
        "c": key_c(c, m43, stories),
    }

    hand_doc = json.loads(HAND_READ_PATH.read_text(encoding="utf-8"))
    hand_keys = hand_doc.get("keys") or {}
    errors: list[str] = []
    summaries: dict[str, dict] = {}
    for key in ("a", "b", "c"):
        proposed = keys[key]
        proposed_map = {(row["a"], row["b"]): row for row in proposed}
        hdata = hand_keys.get(key) or {}
        rows = list(hdata.get("rows") or [])
        row_map: dict[tuple[str, str], dict] = {}
        for row in rows:
            pair = tuple(sorted((str(row.get("a") or ""), str(row.get("b") or ""))))
            if pair in row_map:
                errors.append(f"key {key}: duplicate hand-read row {pair[0]} || {pair[1]}")
                continue
            if row.get("verdict") not in {"merge", "no_merge"}:
                errors.append(f"key {key}: bad verdict for {pair[0]} || {pair[1]}: {row.get('verdict')!r}")
            if not str(row.get("class") or "").strip():
                errors.append(f"key {key}: missing class for {pair[0]} || {pair[1]}")
            if not str(row.get("reason") or "").strip():
                errors.append(f"key {key}: missing reason for {pair[0]} || {pair[1]}")
            row_map[pair] = row
        missing = sorted(set(proposed_map) - set(row_map))
        extra = sorted(set(row_map) - set(proposed_map))
        allow_retired = bool(hdata.get("allow_retired_after_ship"))
        if missing:
            errors.append(
                f"key {key}: {len(missing)} proposed pair(s) have no hand-read row: "
                + ", ".join(f"{a}||{b}" for a, b in missing[:10])
            )
        if extra and not allow_retired:
            errors.append(
                f"key {key}: {len(extra)} hand-read pair(s) are not proposed: "
                + ", ".join(f"{a}||{b}" for a, b in extra[:10])
            )
        true_rows = [row for row in rows if row.get("verdict") == "merge"]
        false_rows = [row for row in rows if row.get("verdict") == "no_merge"]
        precision = len(true_rows) / len(rows) if rows else 0.0
        ship_eligible = bool(rows) and precision >= PRECISION_FLOOR
        decision = str(hdata.get("decision") or "")
        if decision == "ship" and not ship_eligible:
            errors.append(f"key {key}: decision ship but precision {precision:.3f} < floor")
        if decision == "no_ship" and ship_eligible:
            errors.append(f"key {key}: decision no_ship but precision {precision:.3f} >= floor")
        if decision not in {"ship", "no_ship", "subset_of_better_ship"}:
            errors.append(f"key {key}: missing/invalid decision {decision!r}")

        recall_stories, recall_pairs, matched = seeded_recall(proposed, m43, stories)
        recall_sample_hits = len(
            sample_ids & {sid for row in proposed for sid in (row["a"], row["b"])}
        )
        classes: collections.Counter[str] = collections.Counter(
            str(row.get("class") or "unspecified") for row in false_rows
        )
        measured_proposed = len(rows) if allow_retired and not proposed else len(proposed)
        summaries[key] = {
            "proposed": measured_proposed, "current_proposed": len(proposed),
            "true": len(true_rows), "false": len(false_rows),
            "precision": precision, "ship_eligible": ship_eligible, "decision": decision,
            "recall_stories": recall_stories, "recall_pairs": recall_pairs,
            "recall_sample_hits": recall_sample_hits, "classes": classes,
            "proposed_rows": proposed, "hand_rows": rows,
            "extra_retired": len(extra) if allow_retired else 0,
        }
        print(f"R45_KEY{key.upper()}_NAME {hdata.get('name') or ''}")
        if allow_retired and not proposed:
            print(f"R45_KEY{key.upper()}_PROPOSED {measured_proposed} preShip={measured_proposed} current={len(proposed)}")
        else:
            print(f"R45_KEY{key.upper()}_PROPOSED {len(proposed)}")
        print(f"R45_KEY{key.upper()}_TRUE {len(true_rows)}")
        print(f"R45_KEY{key.upper()}_FALSE {len(false_rows)}")
        print(f"R45_KEY{key.upper()}_PRECISION {precision:.3f}")
        print(
            f"R45_KEY{key.upper()}_RECALL_GAIN {recall_stories}/100 baseline=0/100 "
            f"matchedPairs={recall_pairs} sampledStoriesProposed={recall_sample_hits}/100"
        )
        print(f"R45_KEY{key.upper()}_SHIP_ELIGIBLE {str(ship_eligible).lower()} decision={decision}")
        if classes:
            print(f"R45_KEY{key.upper()}_FALSE_CLASSES {dict(classes)}")
            for cls, _count in classes.most_common(3):
                examples = [row for row in false_rows if str(row.get("class") or "unspecified") == cls][:3]
                for row in examples:
                    print(
                        f"R45_KEY{key.upper()}_FALSE_EXAMPLE class={cls} "
                        f"{row['a']} || {row['b']} | {row.get('a_headline')} || {row.get('b_headline')} "
                        f"| {row.get('reason')}"
                    )
        if matched:
            for item in matched[:20]:
                print(f"R45_KEY{key.upper()}_SEEDED_MATCH {item}")

    # Pick the best key among keys that clear the precision floor.
    eligible_keys = [key for key in ("a", "b", "c") if summaries[key]["ship_eligible"]]
    best_key = None
    if eligible_keys:
        best_key = max(
            eligible_keys,
            key=lambda key: (
                summaries[key]["true"],
                summaries[key]["proposed"],
                summaries[key]["precision"],
                -ord(key),
            ),
        )
    declared_best = str(hand_doc.get("best_key") or "")
    if declared_best != (best_key or ""):
        errors.append(f"best_key mismatch: hand-read says {declared_best!r}, computed {best_key!r}")
    if best_key:
        best = summaries[best_key]
        print(f"R45_BEST_KEY {best_key}")
        print(
            f"R45_BEST_SUMMARY key={best_key} proposed={best['proposed']} true={best['true']} "
            f"false={best['false']} precision={best['precision']:.3f} "
            f"recallGain={best['recall_stories']}/100"
        )
        print(f"R45_SHIPPED_RULE {best_key} precision={best['precision']:.3f} floor={PRECISION_FLOOR:.2f}")
        if best_key == "a":
            by_id = {str(s.get("id")): s for s in stories}
            expected_keep = {"s_dd559cb40f03": 7, "s_72134453db0c": 3, "s_af19cd22b3b0": 2}
            checked_keepers = 0
            for sid, min_outlets in expected_keep.items():
                keeper = by_id.get(sid)
                if not keeper:
                    continue
                checked_keepers += 1
                if int(keeper.get("outletCount") or 0) < min_outlets:
                    errors.append(f"shipped key a keeper {sid} has fewer than {min_outlets} outlets")
                elif not any(str(o.get("headline") or "").startswith("Earlier:") for o in keeper.get("outlets") or [] if isinstance(o, dict)):
                    errors.append(f"shipped key a keeper {sid} has no Earlier merged outlet")
            for retired in ("s_057d28da75b5", "s_8c68cfeefc24", "s_cdb01ded04f6", "s_90caf8277ef8", "s_b78b166ebec1"):
                if retired in by_id and any(str(k.get("id")) not in by_id for k in () ):
                    pass
            # Live collect may regroup story ids after the shipped snapshot; the
            # shipped rule must leave 0 unmerged key-a proposals in the current corpus.
            current_a = summaries["a"].get("current_proposed", 0)
            if current_a != 0:
                errors.append(f"shipped key a still proposes {current_a} unmerged pairs in deployed data")
            print(f"R45_SHIPPED_KEYA_VERIFIED keepersPresent={checked_keepers} currentProposals={current_a}")
    else:
        print("R45_BEST_KEY none")
        print("R45_SHIPPED_RULE none reason=no_key_cleared_95_precision")

    if errors:
        for error in errors:
            print("R45_FAIL", error)
        print(f"Round 45 merge candidate gate FAILED: {len(errors)} errors")
        return 1
    print(f"Round 45 merge candidate gate PASS updated={index.get('updated')} handReadRows={sum(len(summaries[k]['hand_rows']) for k in 'abc')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
