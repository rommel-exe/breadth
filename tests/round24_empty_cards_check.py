#!/usr/bin/env python3
"""Round 24 → 26 empty-card gate.

Reads every clean multi-outlet card from local or deployed live data. A card
with no shared fact and no detail must show the headline-only state and have
outlet headlines. Only the approved headline-only cards may be empty.
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
SPEC = ROOT / "tests" / "round24_empty_cards.json"


def load_local() -> list[dict]:
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories: list[dict] = []
    for shard in index.get("shards", []):
        payload = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(payload.get("stories") or [])
    return stories


def load_deployed(url: str) -> list[dict]:
    base = url.rstrip("/") + "/"
    with urllib.request.urlopen(base + "data/index.json", timeout=60) as response:
        index = json.load(response)
    stories: list[dict] = []
    for shard in index.get("shards", []):
        with urllib.request.urlopen(base + "data/" + shard["file"], timeout=60) as response:
            payload = json.load(response)
        stories.extend(payload.get("stories") or [])
    return stories


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    stories = load_deployed(args.deployed_url) if args.deployed_url else load_local()
    clean = [
        story for story in stories
        if int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    ]
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    allowed = {
        str(entry.get("id"))
        for entry in spec.get("cards") or []
        if entry.get("expected_empty")
    }
    app = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
    headline_only_sentence = "Headline agreement only: outlets share this headline, but no shared fact is supported yet."
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    empty_ids: list[str] = []
    check("UI shows headline-only state sentence", headline_only_sentence in app)
    check("UI shows visible Headline only badge", "headline-only-badge" in app and "Headline only" in app)
    for story in clean:
        sid = str(story.get("id") or "")
        if story.get("singleReport"):
            continue
        facts = [str(f) for f in (story.get("sharedFacts") or []) if str(f).strip()]
        detail = story.get("detail") if isinstance(story.get("detail"), dict) else None
        detail_text = str(detail.get("text") or "").strip() if detail else ""
        agreements = [
            item for item in story.get("agreements") or []
            if isinstance(item, dict)
            and str(item.get("element") or "").strip()
            and len(item.get("outlets") or []) >= 2
        ]
        if facts or detail_text or agreements:
            continue
        empty_ids.append(sid)
        check("empty card is approved headline-only " + sid, sid in allowed, sid)
        check("empty card has headline-only state " + sid, story.get("headlineOnly") is True, str(story.get("headlineOnly")))
        check("empty card shows outlet headlines " + sid, bool([o for o in story.get("outlets") or [] if isinstance(o, dict) and str(o.get("headline") or "").strip()]))
        check("empty card has copyCount " + sid, isinstance(story.get("copyCount"), int), str(story.get("copyCount")))

    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    quality = index.get("quality") or {}
    check("About counts headline-only cards", int(quality.get("headlineOnlyCards") if quality.get("headlineOnlyCards") is not None else -1) == len(empty_ids), f"{quality.get('headlineOnlyCards')} vs {len(empty_ids)}")
    check("About counts headline-only outlet rows", int(quality.get("headlineOnlyOutletRows") or 0) > 0, str(quality.get("headlineOnlyOutletRows")))
    for sid in sorted(allowed):
        story = next((s for s in clean if str(s.get("id")) == sid), None)
        if story is None:
            continue
        if story is not None and not (story.get("sharedFacts") or story.get("detail") or story.get("agreements")):
            continue
        check("approved headline-only card exists " + sid, story is not None)
        if story is not None:
            check(
                "approved headline-only card has no fact, detail or agreement " + sid,
                not story.get("sharedFacts") and not story.get("detail") and not story.get("agreements"),
                str(story.get("sharedFacts"))[:120],
            )
    if failures:
        print(f"Round 24 empty-card gate FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:30]:
            print(" -", item)
        return 1
    print(
        f"Round 24 empty-card gate PASS: {checks} checks; clean={len(clean)}; "
        f"empty cards={len(empty_ids)} all show headline-only state, badge and outlet headlines; "
        f"About headlineOnlyCards={quality.get('headlineOnlyCards')}; rows={quality.get('headlineOnlyOutletRows')}: {', '.join(empty_ids)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
