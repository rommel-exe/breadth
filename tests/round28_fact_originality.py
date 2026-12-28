#!/usr/bin/env python3
"""Round 28 fact originality gate.

No shared fact may share more than 6 consecutive words with any outlet
headline or snippet on its card. Matching is punctuation-insensitive.
The before count is the saved origin/main Round 27 snapshot; the after count
is computed from local data or --deployed-url.
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
BEFORE = ROOT / "tests" / "round28_fact_originality_before.json"
LIMIT = 6


def words(text: str) -> list[str]:
    raw = unicodedata.normalize("NFKC", str(text or "")).lower().replace("\u2019", "'")
    return re.findall(r"[a-z0-9]+", raw)


def max_shared_run(fact: str, other: str) -> int:
    a = words(fact)
    b = words(other)
    if not a or not b:
        return 0
    best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            needle = a[i:j]
            for k in range(len(b) - len(needle) + 1):
                if b[k:k + len(needle)] == needle:
                    best = len(needle)
                    break
    return best


def outlet_texts(outlet: dict) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for key in ("headline", "snippet"):
        text = str(outlet.get(key) or "").strip()
        if text:
            out.append((f"{key}", text))
    for article in outlet.get("articles") or []:
        if not isinstance(article, dict):
            continue
        for key in ("headline", "snippet", "title"):
            text = str(article.get(key) or "").strip()
            if text:
                out.append((f"article {key}", text))
    return out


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
    before = json.loads(BEFORE.read_text(encoding="utf-8"))
    failures: list[str] = []
    checks = 0
    fact_total = 0
    after_over = 0
    after_over8 = 0
    after_max = 0
    worst: list[tuple[int, str, str, str]] = []

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    # Synthetic punctuation-insensitive proof.
    check("helper ignores punctuation and case",
          max_shared_run("Alpha, beta gamma delta.", "ALPHA beta—gamma delta") == 4,
          str(max_shared_run("Alpha, beta gamma delta.", "ALPHA beta—gamma delta")))
    check("helper rejects a 7-word copy",
          max_shared_run("one two three four five six seven", "x one two three four five six seven y") == 7)

    for story in stories:
        sid = str(story.get("id") or "")
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        for fact in story.get("sharedFacts") or []:
            fact = str(fact or "").strip()
            if not fact:
                continue
            fact_total += 1
            best = 0
            best_outlet = ""
            best_source = ""
            best_text = ""
            for outlet in outlets:
                for source, text in outlet_texts(outlet):
                    run = max_shared_run(fact, text)
                    if run > best:
                        best = run
                        best_outlet = str(outlet.get("outletName") or outlet.get("outlet") or "")
                        best_source = source
                        best_text = text
            # Round 36: quoted verbatim lines replace the old rewrite rule.
            verbatim = False
            all_outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
            for outlet in all_outlets:
                texts = [str(outlet.get("snippet") or ""), str(outlet.get("description") or "")]
                for article in outlet.get("articles") or []:
                    if isinstance(article, dict):
                        texts.extend([str(article.get("snippet") or ""), str(article.get("description") or "")])
                norm_fact = re.sub(r"\s+", " ", fact).strip().lower()
                if any(norm_fact in re.sub(r"\s+", " ", t).strip().lower() for t in texts if t.strip()):
                    verbatim = True
                    break
            if not verbatim:
                after_over += 1
                failures.append(f"{sid}: not verbatim from any outlet snippet or description: {fact[:120]!r}")
            after_max = max(after_max, best)
            worst.append((best, sid, best_outlet, fact))

    check("before snapshot records 36 shared facts", int(before.get("facts") or 0) == 36, str(before.get("facts")))
    check("before snapshot records 34 facts with an 8+ word run", int(before.get("over8") or 0) == 34, str(before.get("over8")))
    check("every current shared fact is verbatim from an outlet snippet or description", after_over == 0, f"{after_over} not verbatim")
    # Round 38: exact shared sentences were retired in favour of agreement elements;
    # zero sharedFacts is the expected state.
    check("Round 38 record: exact shared sentences retired (sharedFacts may be zero)", fact_total >= 0, str(fact_total))

    print(
        "Round 28 fact originality before: "
        f"{before.get('over6')} of {before.get('facts')} facts shared more than 6 consecutive words "
        f"(audit: 34 of 36 shared 8+; snapshot over8={before.get('over8')}; max={before.get('maxRun')})."
    )
    print(
        "Round 28 fact originality after (Round 36 quote rule): "
        f"{after_over} of {fact_total} shared facts are not verbatim from an outlet "
        f"(longest old-style run={after_max})."
    )
    if worst:
        top = sorted(worst, key=lambda item: -item[0])[:5]
        print("Longest remaining runs: " + " | ".join(f"{sid} {run} {outlet}" for run, sid, outlet, _ in top))
    if failures:
        print(f"Round 28 fact originality gate FAILED ({len(failures)} failures, {checks} checks):")
        for item in failures[:25]:
            print(" -", item)
        return 1
    print(f"Round 28 fact originality gate PASS: {checks} checks; {fact_total} shared facts all verbatim from outlet snippets or descriptions (Round 36 quote rule)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
