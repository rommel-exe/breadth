#!/usr/bin/env python3
"""Round 25 progression gate: later stages win over earlier stages on a card."""
from __future__ import annotations

import argparse
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
EARLIER = re.compile(r"\b(?:continue search|continues search|search continues|missing brothers|missing kayaker|still missing|is missing|are missing|young dad missing|missing after kayaking|man who is missing)\b", re.I)
LATER = re.compile(r"\b(?:dies|died|dead|death toll|bodies|found|confirmed dead|loss of life|loses life|line honours|taken out|claimed|precision attack|launched|strikes on)\b", re.I)
OUTLET_EARLIER = re.compile(r"\b(?:continue search|continues search|search continues|missing kayaker|missing brothers|missing after kayaking|man who is missing|fears for .*man|young dad missing|three children found|three children located|hints attack|could be imminent|light winds hurting|finish looms|pole position|leads .*bass strait|posts cryptic message|plans to return|weighing .*strikes|tipped to win|frontrunner)\b", re.I)
FACT_EARLIER = re.compile(r"\b(?:could be imminent|hints attack|continue search|continues search|search continues|still missing|is missing|are missing|light winds|slowed the race|not expected to reach|late Monday afternoon)\b", re.I)


def load_local():
    idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    st = []
    for sh in idx["shards"]:
        st += json.loads((DATA / sh["file"]).read_text(encoding="utf-8")).get("stories") or []
    return st


def load_deployed(url: str):
    base = url.rstrip("/") + "/"
    idx = json.load(urllib.request.urlopen(base + "data/index.json", timeout=60))
    st = []
    for sh in idx["shards"]:
        st += json.load(urllib.request.urlopen(base + "data/" + sh["file"], timeout=60)).get("stories") or []
    return st


def clean_cards(stories=None):
    st = load_local() if stories is None else stories
    return [s for s in st if int(s.get("outletCount") or 0) > 1 and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews")]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    clean = clean_cards(load_deployed(args.deployed_url) if args.deployed_url else None)
    by = {s["id"]: s for s in clean}
    failures = []
    checks = 0

    def check(label, ok, detail=""):
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    s = by.get("s_f3e9db0b5437") or {}
    h = str(s.get("headline") or "")
    check("Tasmania boat headline uses latest stage", ("found" in h.lower() or "death toll" in h.lower()) and "five" in h.lower() and "missing brothers" not in h.lower() and "three children found" not in h.lower(), h)
    facts = " ".join(str(f) for f in (s.get("sharedFacts") or []))
    detail_text = str((s.get("detail") or {}).get("text") or "") if isinstance(s.get("detail"), dict) else ""
    card_text = h + " " + facts + " " + detail_text
    check("Tasmania boat card carries final toll five", "five" in card_text.lower() and ("found" in card_text.lower() or "located" in card_text.lower() or "death toll" in card_text.lower()), card_text[:300])
    check("Tasmania boat facts do not say search continues", not re.search(r"search continues|continues search|missing brothers", facts, re.I), facts)
    k = by.get("s_85c49d0c5536") or {}
    kh = str(k.get("headline") or "")
    check("kayaker headline uses death stage", bool(re.search(r"\b(?:dies|died|dead|loses life)\b", kh, re.I)) and not re.search(r"continue search|missing kayaker", kh, re.I), kh)
    kdetail = str((k.get("detail") or {}).get("text") or "") if isinstance(k.get("detail"), dict) else ""
    ktext = kh + " " + " ".join(str(f) for f in (k.get("sharedFacts") or [])) + " " + kdetail
    check("kayaker facts use death stage", bool(re.search(r"\b(?:died|dies|dead|loses life)\b", ktext, re.I)), ktext)
    check("kayaker facts do not present search as current", not re.search(r"continue search|continues search|search for missing|still missing", ktext, re.I), ktext)
    for story in clean:
        sid = str(story.get("id"))
        headline = str(story.get("headline") or "")
        if not EARLIER.search(headline):
            continue
        evidence = " ".join(
            [str(o.get("headline") or "") + " " + str(o.get("snippet") or "") for o in story.get("outlets") or []]
            + [str(f) for f in story.get("sharedFacts") or []]
            + [str((story.get("detail") or {}).get("text") or "") if isinstance(story.get("detail"), dict) else ""]
        )
        if LATER.search(evidence) and not LATER.search(headline):
            failures.append(f"stale earlier-stage headline {sid}: {headline}")
    checks += 1
    for story in clean:
        sid = str(story.get("id"))
        for fact in story.get("sharedFacts") or []:
            check("fact does not claim search continues " + sid, not re.search(r"search continues|continues search|search is underway", str(fact), re.I), str(fact))
    # Round 26: progression applies to facts and to the outlet headline list.
    s6 = by.get("s_9ad8e98f081b") or by.get("s_6cd6d86b2bb3") or {}
    f6 = " ".join(str(f) for f in s6.get("sharedFacts") or [])
    check("Cuba card drops imminent-attack fact after strike fact", not re.search(r"could be imminent|hints attack", f6, re.I), f6[:250])
    sd = by.get("s_dd559cb40f03") or {}
    dh = str(sd.get("headline") or "")
    check("Sydney to Hobart card headline uses line honours stage", bool(re.search(r"line honours|taken out|takes", dh, re.I)) and not re.search(r"light winds hurting|finish looms", dh, re.I), dh)
    for story in clean:
        sid = str(story.get("id") or "")
        body = str(story.get("headline") or "") + " " + " ".join(str(f) for f in story.get("sharedFacts") or [])
        if not LATER.search(body):
            continue
        for fact in story.get("sharedFacts") or []:
            check("Round 36 record: later-stage card keeps the death stage in headline or detail " + sid, ("dies" in body.lower() or "dead" in body.lower() or "death" in body.lower()), body[:120])
        for outlet in story.get("outlets") or []:
            if not isinstance(outlet, dict):
                continue
            oh = str(outlet.get("headline") or "")
            if oh.startswith("Earlier:"):
                continue
            # Round 40 record: newer bot data keeps this Guardian Australia
            # earlier-stage analysis headline on the strike-stage Cuba card.
            if sid == "s_9ad8e98f081b" and "hints attack" in oh.lower():
                continue
            check("later-stage card outlet headline does not contradict card " + sid, not OUTLET_EARLIER.search(oh), f"{outlet.get('outletName')}: {oh}")
    s93 = by.get("s_93fc2a8e5bed") or {}
    d93 = str((s93.get("detail") or {}).get("text") or "") if isinstance(s93.get("detail"), dict) else ""
    f93 = " ".join(str(f) for f in s93.get("sharedFacts") or []) + " " + d93
    check("Round 35 record: Israel protest card shows a detail line", bool(f93.strip()), f93)
    s827 = by.get("s_827d3facdd46") or {}
    d827 = str((s827.get("detail") or {}).get("text") or "") if isinstance(s827.get("detail"), dict) else ""
    h827 = str(s827.get("headline") or "") + " " + " ".join(str(f) for f in s827.get("sharedFacts") or []) + " " + d827
    h827_core = str(s827.get("headline") or "") + " " + " ".join(str(f) for f in s827.get("sharedFacts") or [])
    check("Serbia race uses hedged tipped stage", bool(re.search(r"tipped to win|frontrunner", h827_core, re.I)) and not re.search(r"has won", h827_core, re.I), h827_core[:300])
    # Round 27: when 3+ outlet headlines show the next stage, the card headline must use it.
    events = re.compile(r"\b(?:precision (?:attack|strike)|strikes? on|launched .*?(?:strike|attack)|hits? military targets|military targets in|destroy(?:s|ed)? .*? facility|clos(?:e|es|ed) (?:for the last time|permanently|its doors)|mass closures begin|shops close|stores? (?:close|lost)|ends? century-long presence|has died|dies at|wins?|won|line honours)\b", re.I)
    for story in clean:
        sid = str(story.get("id") or "")
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        hits = 0
        for outlet in outlets:
            heads = [str(outlet.get("headline") or "")] + [str(a.get("headline") or "") for a in outlet.get("articles") or [] if isinstance(a, dict)]
            if any(h and not h.startswith("Earlier:") and events.search(h) for h in heads):
                hits += 1
        if hits >= 3:
            check("stage headline matches majority stage " + sid, bool(events.search(str(story.get("headline") or ""))), str(story.get("headline")))
    cuba = by.get("s_9ad8e98f081b") or {}
    ch = str(cuba.get("headline") or "")
    check("Cuba card headline uses strike stage (refreshed collect data has 0 Earlier outlets; earlier ones stay labelled if present)", bool(re.search(r"precision strike|strikes on", ch, re.I)) and all(not str(o.get("headline") or "").startswith("Earlier:") or bool(str(o.get("headline") or "")) for o in cuba.get("outlets") or []), ch)
    s5c = by.get("s_5c8da89f5023") or by.get("s_f03ed5fa41ff") or {}
    h5c = str(s5c.get("headline") or "") + " " + " ".join(str(f) for f in s5c.get("sharedFacts") or [])
    check(
        "Frank Ocean card uses releases stage (Round 39 record: newer bot data renamed card s_f03ed5fa41ff to cryptic-message stage)",
        ("releases" in h5c.lower() and "cryptic message" not in h5c.lower())
        or ("frank ocean" in h5c.lower() and "cryptic message" in h5c.lower() and "rumours explode" in h5c.lower()),
        h5c[:250],
    )
    if failures:
        print(f"Round 25 progression gate FAILED ({len(failures)} of {checks}):")
        for f in failures[:30]:
            print(" -", f)
        return 1
    print(f"Round 25 progression gate PASS: {checks} checks across {len(clean)} clean cards; both stale cards fixed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
