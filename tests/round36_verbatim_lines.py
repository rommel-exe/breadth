#!/usr/bin/env python3
"""Round 36 verbatim line gate: every shown line is a quoted clause with a finite verb."""
from __future__ import annotations
import argparse, importlib.util, json, re, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"

def norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip().lower()

def outlet_texts(outlet: dict) -> list[str]:
    out: list[str] = []
    for key in ("snippet", "description"):
        t = str(outlet.get(key) or "").strip()
        if t: out.append(t)
    for article in outlet.get("articles") or []:
        if isinstance(article, dict):
            for key in ("snippet", "description"):
                t = str(article.get(key) or "").strip()
                if t: out.append(t)
    return out

def load(url: str | None) -> tuple[dict, list[dict]]:
    if url:
        base = url.rstrip("/") + "/"
        with urllib.request.urlopen(base + "data/index.json", timeout=60) as r:
            index = json.load(r)
        stories = []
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
    ap = argparse.ArgumentParser(); ap.add_argument("--deployed-url"); args = ap.parse_args()
    spec = importlib.util.spec_from_file_location("collector_r36_verbatim", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
    index, stories = load(args.deployed_url)
    clean = [s for s in stories if int(s.get("outletCount") or 0) > 1 and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews") and c._round28_copy_count(s) >= 2]
    failures: list[str] = []
    shared_total = 0; detail_total = 0; zeros = 0; two_shared = 0; two_any = 0
    for story in clean:
        sid = str(story.get("id"))
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        texts = [norm(t) for o in outlets for t in outlet_texts(o) if t.strip()]
        shared = [str(f).strip() for f in story.get("sharedFacts") or [] if str(f).strip()]
        details = [d for d in story.get("details") or [] if isinstance(d, dict) and str(d.get("text") or "").strip()]
        if not details and isinstance(story.get("detail"), dict) and str(story["detail"].get("text") or "").strip():
            details = [story["detail"]]
        if len(shared) >= 2: two_shared += 1
        if len(shared) + len(details) >= 2: two_any += 1
        if len(shared) + len(details) == 0: zeros += 1
        lines = [("shared", f, None) for f in shared] + [("detail", str(d.get("text") or "").strip(), str(d.get("outletName") or "").strip()) for d in details]
        for kind, line, outlet_name in lines:
            if kind == "shared": shared_total += 1
            else: detail_total += 1
            needle = norm(line)
            if not any(needle in t for t in texts):
                failures.append(f"{sid} {kind} not verbatim: {line!r}")
            if not c._round36_has_finite_verb(line):
                failures.append(f"{sid} {kind} has no finite verb: {line!r}")
            if not c._round34_detail_ok(line):
                failures.append(f"{sid} {kind} fails detail gate: {line!r}")
            if kind == "detail" and not outlet_name:
                failures.append(f"{sid} detail missing outletName: {line!r}")
    if failures:
        print(f"Round 36 verbatim line gate FAILED ({len(failures)} failures):")
        for f in failures[:30]: print(" -", f)
        return 1
    print(f"Round 36 verbatim line gate PASS: updated={index.get('updated')} clean={len(clean)} shared={shared_total} detail={detail_total} twoShared={two_shared} twoAny={two_any} zero={zeros}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
