"""Independent review-10 checker.

Reads only headlines, summaries, published day, and basic record fields.
It does not import collector/event.py and never reads engine reasons, routes,
proof objects, or engine event fields. It labels a pair from the text itself.
"""
from __future__ import annotations

import re

STOP = set("""
the a an and or of to in on for at by with from as after over up new is are was were
this that these those its it he she they his her their after before near outside
live blog updates coverage matchday match report full time final score vs v host
""".split())

STATE_PATTERNS = [
    ("burning", r"\b(?:burning|on fire|caught fire|boat fire|house fire|fire|blaze|flames?)\b"),
    ("capsized", r"\b(?:capsiz(?:e|ed|es|ing)?|overturn(?:ed|s)?|flipped)\b"),
    ("collided", r"\b(?:collid(?:e|ed|es)|crashed|crash|smashed|struck)\b"),
    ("sank", r"\b(?:sank|sunk|sink(?:ing)?|submerged|went under)\b"),
]
OUTCOME_PATTERNS = [
    ("burned", r"\b(?:burns?|burnt|burned|scalded)\b"),
    ("missing", r"\b(?:missing|failed to resurface|not resurfaced|feared)\b"),
    ("body_found", r"\b(?:body|remains)\b[^.]{0,80}\b(?:found|discovered)\b|\bfound\b[^.]{0,60}\b(?:body|remains)\b"),
    ("killed", r"\b(?:died|dies|dead|death|killed|fatal|murdered)\b"),
    ("injured", r"\b(?:injured|injuries|injury|hospitali[sz]ed|hurt)\b"),
    ("charged", r"\b(?:charged|charge|accused)\b"),
]
PLACE_PATTERN = re.compile(r"\b(?:near|at|in|outside|from)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)")


def _text(rec: dict) -> str:
    return f"{rec.get('title') or ''} {rec.get('summary') or ''}".strip()


def signals(rec: dict) -> dict:
    text = _text(rec)
    low = text.lower()
    states = {name for name, pat in STATE_PATTERNS if re.search(pat, low, re.I)}
    outcomes = {name for name, pat in OUTCOME_PATTERNS if re.search(pat, low, re.I)}
    live = bool(re.search(r"\blive\s*$|\bmatchday live\b|\bpremier league\s*[-\u2013]\s*live\b|\blive (?:blog|updates|coverage)\b", low))
    fixtures = len(re.findall(r"\b[A-Z][A-Za-z.]+(?:\s+(?:United|City|Town|Forest))?\s+(?:v|vs|host|face)\s+[A-Z][A-Za-z.]+", rec.get("title") or ""))
    if fixtures >= 2:
        live = True
    places = set()
    for m in PLACE_PATTERN.finditer(rec.get("title") or ""):
        p = re.sub(r"\s+", " ", m.group(1)).strip().lower()
        if p and p not in {"the", "a", "an", "new", "south", "north", "west", "east"} and not p.endswith("river"):
            places.add(p)
    day = str(rec.get("published") or "")[:10]
    tokens = {w for w in re.findall(r"[a-z0-9]+", low) if len(w) > 2 and w not in STOP}
    return {"text": text, "low": low, "states": states, "outcomes": outcomes, "places": places,
            "live": live, "day": day, "tokens": tokens, "outlet": rec.get("outlet") or "",
            "title": str(rec.get("title") or "")}


def pair_verdict(a: dict, b: dict) -> tuple[str, str]:
    """Return ('correct'|'wrong', plain-word note). No engine reason is read."""
    sa, sb = signals(a), signals(b)
    if sa["live"] or sb["live"]:
        return "wrong", "One headline is a live blog or multi-match page; the other is a single report. A round-up of several matches is not one match report."
    sa_states, sb_states = sa["states"], sb["states"]
    shared_all = sa["tokens"] & sb["tokens"]
    if ("burning" in (sa_states | sb_states)) and sa_states and sb_states and not (sa_states & sb_states):
        return "wrong", "The object state differs: " + ", ".join(sorted(sa_states)) + " vs " + ", ".join(sorted(sb_states)) + "."
    if "burned" in (sa["outcomes"] | sb["outcomes"]) and not (sa["outcomes"] & sb["outcomes"]):
        return "wrong", "The outcome differs: " + ", ".join(sorted(sa["outcomes"])) + " vs " + ", ".join(sorted(sb["outcomes"])) + "."
    if sa["places"] and sb["places"] and not (sa["places"] & sb["places"]):
        shared = sa["tokens"] & sb["tokens"]
        if len(shared) < 2:
            return "wrong", "The named places differ: " + ", ".join(sorted(sa["places"])) + " vs " + ", ".join(sorted(sb["places"])) + "."
    shared = sorted((sa["tokens"] & sb["tokens"]) - {"police", "man", "woman", "new", "day"})
    if len(shared) >= 2:
        note = "Both headlines use the same event words: " + ", ".join(shared[:6]) + "."
    elif sa["day"] and sa["day"] == sb["day"] and sa["outcomes"] & sb["outcomes"]:
        note = "Same day and same outcome: " + ", ".join(sorted(sa["outcomes"] & sb["outcomes"])) + "."
    else:
        note = "Same event: no conflicting object state, outcome, live-blog status or named place was found in the two headlines."
    return "correct", note
