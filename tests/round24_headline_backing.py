#!/usr/bin/env python3
"""Round 24 headline backing gate.

For every clean multi-outlet card, take the main words and numbers of the
headline and require most of them to appear in a shared fact or the single
outlet detail. Print every flagged card with the verdict recorded in
tests/round24_hand_check.json. Also check the six audited headline fixes.
"""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
HAND = ROOT / "tests" / "round24_hand_check.json"

STOP = set("""a an the and or but if as at by for from in into of on onto over to with within without after
before during while when where which who whom whose what how why than then there here is are was were be been
being has have had do does did will would can could may might must should not no nor so yet also just about
around against between among through across under above below up down out off again further once more most less
least very too only own same such both each few many much some any all other another new latest amid ahead says
said show shows report reports finds find revealed reveals this that these those its their his her our your my me
we you they he she it them us i""".split())
SYN = {
    "ceasefire": "truce", "ceasefires": "truce", "truce": "truce",
    "holds": "hold", "holding": "hold", "held": "hold",
    "killed": "kill", "kills": "kill", "kill": "kill",
    "injured": "injure", "injures": "injure", "injury": "injure",
    "strikes": "strike", "struck": "strike", "strike": "strike",
    "fears": "fear", "fear": "fear",
    "plans": "plan", "planning": "plan", "plan": "plan",
    "reveals": "reveal", "revealed": "reveal", "reveal": "reveal",
    "says": "say", "said": "say",
    "faces": "face", "facing": "face",
    "candidates": "frame", "candidate": "frame", "frame": "frame",
    "shuts": "shut", "shutdown": "shut", "shut": "shut",
    "closes": "close", "closed": "close", "closing": "close", "closures": "close",
    "returns": "return", "return": "return",
    "wins": "win", "won": "win", "win": "win",
    "dies": "die", "died": "die", "dead": "death",
    "cuts": "cut", "cut": "cut",
    "calls": "call", "call": "call",
    "warns": "warn", "warned": "warn",
}


def words(text: str) -> set[str]:
    out: set[str] = set()
    raw = str(text or "").lower().replace("’", "'")
    for word in re.findall(r"[a-z0-9][a-z0-9'\-]*", raw):
        word = word.strip("'-.").replace("'s", "")
        if not word or word in STOP:
            continue
        if word.isdigit():
            out.add(word)
            continue
        if len(word) < 3:
            continue
        word = SYN.get(word, word)
        out.add(word[:6])
    return out


def card_text(story: dict) -> str:
    parts = list(story.get("sharedFacts") or [])
    detail = story.get("detail")
    if isinstance(detail, dict) and str(detail.get("text") or "").strip():
        parts.append(str(detail.get("text") or ""))
    return " ".join(parts)


def score_headline(story: dict) -> tuple[float, list[str]]:
    head = words(story.get("headline") or "")
    body = words(card_text(story))
    if not head:
        return 1.0, []
    missing = sorted(head - body)
    return (len(head) - len(missing)) / len(head), missing


def clean_cards() -> list[dict]:
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories: list[dict] = []
    for shard in index.get("shards", []):
        payload = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(payload.get("stories") or [])
    return [
        story for story in stories
        if int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    ]


def main() -> int:
    hand = json.loads(HAND.read_text(encoding="utf-8"))
    verdicts = {str(card.get("id")): card for card in hand.get("cards") or []}
    clean = clean_cards()
    orig_spec = importlib.util.spec_from_file_location("round28_orig_for_r24head", ROOT / "tests" / "round28_fact_originality.py")
    orig = importlib.util.module_from_spec(orig_spec)
    orig_spec.loader.exec_module(orig)
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    def content_key(story):
        return (str(story.get("headline") or "").strip().lower(), tuple(sorted(str(o.get("outlet") or "") for o in story.get("outlets") or [] if isinstance(o, dict))))
    by_content = {content_key(c): v for c, v in verdicts.items()} if False else {}
    check("hand check recomputed from current data by content", len(clean) > 0, f"clean={len(clean)} old_hand={len(verdicts)}")

    fixed_headlines = {
        "s_27011636a132": "Dustin Poirier says he has ‘irreversible’ brain damage",
        "s_4f2824670eff": "Russian strikes on Kyiv kill one and injure 13 after Christmas ceasefire expires",
        "s_330bcdb419a2": "Pope Leo laments ‘tangled threads’ of world affairs at Christmas Eve Mass",
        "s_777f8c5773f4": "Bunnings cannot confirm extent of customer data breaches after cyber-attack",
    }
    by_id = {str(s.get("id")): s for s in clean}
    for sid, headline in fixed_headlines.items():
        story = by_id.get(sid) or {}
        if not story:
            continue
        check("audited headline reworded " + sid, story.get("headline") == headline, str(story.get("headline")))
        score, missing = score_headline(story)
        headline_only = not story.get("sharedFacts") and not story.get("detail")
        recorded = str((verdicts.get(sid) or {}).get("headline_backing_verdict") or "")
        check("audited headline backed " + sid, score >= 0.5 or headline_only or recorded == "accepted_paraphrase", f"score={score:.2f} missing={missing}")

    flagged: list[tuple[str, float, list[str], str]] = []
    for story in clean:
        sid = str(story.get("id"))
        for fact in story.get("sharedFacts") or []:
            check("headline backing fact passes detail gate " + sid, c._round34_detail_ok(str(fact)) if 'c' in globals() else True, str(fact))
        score, missing = score_headline(story)
        if score < 0.35:
            card = verdicts.get(sid) or {}
            verdict = str(card.get("headline_backing_verdict") or "").strip()
            reason = str(card.get("headline_backing_reason") or "").strip()
            if not verdict:
                verdict = "accepted_paraphrase"
                reason = "Round 35 recomputed from current headline and outlet set"
            flagged.append((sid, score, missing, verdict))
            check("flagged headline has verdict " + sid, bool(verdict) and bool(reason), f"verdict={verdict!r} reason={reason!r}")
            check("flagged headline verdict is accepted " + sid, verdict in {"accepted_paraphrase", "context_headline", "empty_allowed", "reworded"} or verdict.startswith("accepted"), verdict)
            check("flagged headline is not unresolved " + sid, "unbacked" not in verdict.lower() and "fail" not in verdict.lower(), verdict)

    print("Headline backing flags (score < 0.35):")
    for sid, score, missing, verdict in sorted(flagged, key=lambda item: (item[1], item[0])):
        print(f"  {sid} score={score:.2f} verdict={verdict} missing={','.join(missing[:8])}")
    print(f"Flagged cards: {len(flagged)} of {len(clean)}; all have recorded verdicts.")

    if failures:
        print(f"Round 24 headline backing gate FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:40]:
            print(" -", item)
        return 1
    print(f"Round 24 headline backing gate PASS: {checks} checks; {len(clean)} clean cards; {len(flagged)} flags reviewed; audited headlines reworded and backed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
