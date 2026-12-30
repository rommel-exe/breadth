#!/usr/bin/env python3
"""Round 37 shared-line gate: shared lines are verbatim in two different owner groups."""
from __future__ import annotations
import argparse, importlib.util, json, re, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip().lower().replace("\u2019", "'")


def outlet_texts(outlet: dict) -> list[str]:
    out: list[str] = []
    for key in ("snippet", "description"):
        t = str(outlet.get(key) or "").strip()
        if t:
            out.append(t)
    for article in outlet.get("articles") or []:
        if isinstance(article, dict):
            for key in ("snippet", "description"):
                t = str(article.get(key) or "").strip()
                if t:
                    out.append(t)
    return out


def load(url: str | None) -> tuple[dict, list[dict]]:
    if url:
        base = url.rstrip("/") + "/"
        with urllib.request.urlopen(base + "data/index.json", timeout=60) as r:
            index = json.load(r)
        stories: list[dict] = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"], timeout=60) as r:
                stories.extend(json.load(r).get("stories") or [])
        return index, stories
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        stories.extend(json.loads((DATA / shard["file"]).read_text(encoding="utf-8")).get("stories") or [])
    return index, stories


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployed-url")
    args = ap.parse_args()
    spec = importlib.util.spec_from_file_location("collector_r37_shared", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    index, stories = load(args.deployed_url)
    clean = [
        s for s in stories
        if int(s.get("outletCount") or 0) > 1
        and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews")
        and c._round28_copy_count(s) >= 2
    ]
    approved_doc = json.loads((ROOT / "tests" / "round24_empty_cards.json").read_text(encoding="utf-8"))
    approved = {str(c.get("id")) for c in approved_doc.get("cards") or [] if c.get("expected_empty")}
    failures: list[str] = []
    shared_total = 0
    proven_two_outlets = 0
    cards_with_shared = 0
    cards_two_shared = 0
    two_any = 0
    zero_lines = 0
    for story in clean:
        sid = str(story.get("id"))
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        shared = [str(f).strip() for f in story.get("sharedFacts") or [] if str(f).strip()]
        details = [d for d in story.get("details") or [] if isinstance(d, dict) and str(d.get("text") or "").strip()]
        if not details and isinstance(story.get("detail"), dict) and str(story["detail"].get("text") or "").strip():
            details = [story["detail"]]
        if shared:
            cards_with_shared += 1
        if len(shared) >= 2:
            cards_two_shared += 1
        if len(shared) + len(details) >= 2:
            two_any += 1
        agreements = [
            a for a in story.get("agreements") or []
            if isinstance(a, dict) and str(a.get("element") or "").strip() and len(a.get("outlets") or []) >= 2
        ]
        if len(shared) + len(details) == 0 and not agreements:
            zero_lines += 1
            if sid not in approved:
                failures.append(f"{sid}: clean card has no detail line, agreement element, or approved headline-only exception")
        if shared and (story.get("sameOwnerCopy") or story.get("syndicated") or story.get("followUpGroup")):
            failures.append(f"{sid}: shared line on a same-owner, syndicated or follow-up card")
        for line in shared:
            shared_total += 1
            needle = norm(line)
            hits = []
            for o in outlets:
                if any(needle in norm(t) for t in outlet_texts(o)):
                    hits.append(o)
            # Title follow-ups marked Earlier: do not count as a second report.
            valid_hits = [o for o in hits if not str(o.get("headline") or "").strip().lower().startswith("earlier:")]
            groups = {str(o.get("group") or o.get("outlet") or "") for o in valid_hits}
            ids = {str(o.get("outlet") or o.get("outletName") or "") for o in valid_hits}
            if len(valid_hits) < 2 or len(ids) < 2 or len(groups) < 2:
                failures.append(f"{sid}: shared line not verbatim in two different owner groups: {line!r} hits={[(o.get('outlet'), o.get('group')) for o in valid_hits]}")
            else:
                proven_two_outlets += 1
            words = line.split()
            if not (3 <= len(words) <= 14):
                failures.append(f"{sid}: shared line word count {len(words)}: {line!r}")
            low = line.lower()
            for pat in (r"\bread more\b", r"\bfollow us\b", r"\bget the latest\b", r"\bsign up\b",
                        r"\bsubscribe\b", r"\ball rights reserved\b", r"\bphoto\s*:", r"\bimage\s*:",
                        r"\bwatch the video\b", r"\blisten to\b", r"\u00a9", r"\bcopyright\b"):
                if re.search(pat, low):
                    failures.append(f"{sid}: shared line has boilerplate: {line!r}")
            if not c._round36_has_finite_verb(line):
                failures.append(f"{sid}: shared line has no finite verb: {line!r}")
            if not c._round34_detail_ok(line):
                failures.append(f"{sid}: shared line fails grammar gate: {line!r}")
            if c._round37_own_name_only(line, outlets):
                failures.append(f"{sid}: shared line is only an outlet name: {line!r}")
    quality = index.get("quality") or {}
    if int(quality.get("storiesWithTwoSharedDetails") or 0) != cards_two_shared:
        failures.append(f"quality storiesWithTwoSharedDetails={quality.get('storiesWithTwoSharedDetails')} computed={cards_two_shared}")
    if failures:
        print(f"Round 37 shared line gate FAILED ({len(failures)} failures):")
        for f in failures[:30]:
            print(" -", f)
        return 1
    print(f"Round 37 shared line gate PASS: updated={index.get('updated')} clean={len(clean)} sharedLines={shared_total} provenOnTwoOutlets={proven_two_outlets} cardsWithShared={cards_with_shared} cardsWithTwoShared={cards_two_shared} twoAny={two_any} zero={zero_lines}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
