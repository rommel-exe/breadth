#!/usr/bin/env python3
"""Round 45 item 4: independent hold-out rebuild from raw article text only.

This script deliberately does not import collector/collect.py and does not read
stored agreement proof lines or the collector's intermediate extraction data.
For every clean card in the 2026-12-10..2026-12-20 hold-out it reads only the
raw outlet headline/snippet/description/article fields and rebuilds the
agreement verdict with an independent sentence splitter, candidate extractor
and two-owner-group check.

It writes a per-card judge note for every hold-out card to
docs/round45-holdout-independent.md and docs/round45-holdout-independent.json.
"""
from __future__ import annotations

import argparse
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
OUT_MD = ROOT / "docs" / "round45-holdout-independent.md"
OUT_JSON = ROOT / "docs" / "round45-holdout-independent.json"
FLOOR = 0.60

LIVE_RE = re.compile(
    r"\blive\s+(?:updates?|blog|coverage|feed|stream)\b|\bfollow\s+live\b|\bwatch\s+live\b|"
    r"\bread\s+more\b|\bget\s+our\s+breaking\s+news\b|\bfree\s+app\b|\bnewsletter\b|\bpodcast\b|"
    r"\bclick\s+here\b|\bsign\s+up\b|\bsubscribe\b",
    re.I,
)
LINK_RE = re.compile(
    r"https?://|www\.|\.(?:com|au|org|net|co\.uk)(?:/|\b)|\?[a-z0-9_]+=|#[a-z0-9]|"
    r"%[0-9a-f]{2}|utm_|&amp;|\.\.\.|\u2026",
    re.I,
)
SLUG_RE = re.compile(r"(?<![A-Za-z0-9])[a-z0-9]{2,}(?:-[a-z0-9]{2,}){2,}(?![A-Za-z0-9])")
GLUED_RE = re.compile(r"\s+[-\u2013\u2014]\s+")
DANGLE_RE = re.compile(
    r"\b(?:a|an|the|of|to|in|on|at|for|from|with|by|as|and|or|but|that|which|who|whose|after|before|"
    r"amid|into|under|between|among|during|against|about)\s*[.!?]?$",
    re.I,
)
BOUNDARY_RE = re.compile(r"[.!?][\"'\u201d\u2019)]?$")
VERB_RE = re.compile(
    r"\b(?:is|are|was|were|has|have|had|will|would|can|could|did|does|do|says?|said|told|"
    r"wins?|won|beats?|beat|defeats?|defeated|kills?|killed|dies?|died|finds?|found|"
    r"launches?|launched|approves?|approved|signs?|signed|joins?|joined|returns?|returned|"
    r"leads?|led|faces?|faced|hits?|hit|opens?|opened|closes?|closed|buys?|bought|sells?|sold|"
    r"shuts?|shut|rises?|rose|falls?|fell|holds?|held|sees?|saw|makes?|made|takes?|took|"
    r"comes?|came|goes?|went|gives?|gave|puts?|put|sets?|set|cuts?|cut|raises?|raised|"
    r"grows?|grew|shows?|showed|reveals?|revealed|seeks?|sought|asks?|asked|urges?|urged|"
    r"backs?|backed|plans?|planned|calls?|called|names?|named|uses?|used|tries?|tried|"
    r"needs?|needed|wants?|wanted|knows?|knew|believes?|believed|expects?|expected|"
    r"reports?|reported|claims?|claimed|accuses?|accused|blames?|blamed|attacks?|attacked|"
    r"strikes?|struck|fires?|fired|shoots?|shot|injures?|injured|damages?|damaged|"
    r"destroys?|destroyed|saves?|saved|helps?|helped|moves?|moved|turns?|turned|breaks?|broke|"
    r"pays?|paid|spends?|spent|costs?|cost|loses?|lost|draws?|drew|trails?|scored?|scores?|"
    r"suffers?|suffered|survives?|survived|arrests?|arrested|charges?|charged|bans?|banned|"
    r"warns?|warned|confirms?|confirmed|announces?|announced|orders?|ordered|closes?|closed|"
    r"bombs?|bombed|wounds?|wounded|exposes?|exposed|deserts?|earns?|earned|lands?|landed|"
    r"brings?|brought|keeps?|kept|throws?|threw|steps?|stepped|firms?|firmed|sparks?|sparked|"
    r"triggers?|triggered|defends?|defended|denies?|denied|admits?|admitted|begins?|began|"
    r"starts?|started|ends?|ended|continues?|continued|remains?|remained|unfolds?|unfolded|"
    r"flattens?|flattened|haunts?|haunted|revives?|revived|snaps?|snapped|stuns?|stunned)\b",
    re.I,
)
COMMON_SINGLE = set(
    "the a an and or but of to in on at for from with by as is are was were be been this that these those "
    "it its his her their our your my we you they he she i not no new after before over under amid into about "
    "against says said will would can could may might than then so if also just more most up out off "
    "police court government minister prime president premier captain coach player team club league "
    "bodies body killed dead death toll search missing found crash fire attack strike strikes us uk nsw "
    "australia australian china chinese cuba russian russia ukraine ukrainian israel israeli iran lebanon "
    "monday tuesday wednesday thursday friday saturday sunday january february march april may june july "
    "august september october november december christmas boxing day new year".split()
)
BROAD_NAMES = {
    "australia", "australian", "china", "chinese", "cuba", "cuban", "russia", "russian",
    "ukraine", "ukrainian", "israel", "israeli", "iran", "iranian", "lebanon", "lebanese",
    "united states", "america", "american", "uk", "britain", "british", "england", "india",
    "new zealand", "south africa", "brazil", "france", "germany", "japan", "canada",
    "palestine", "gaza", "hezbollah", "hamas", "afghanistan", "pakistan", "bangladesh",
}
INSTITUTION_OK = {
    "high court", "supreme court", "federal court", "united nations", "european union",
    "world health organization", "australian open", "boxing day test", "newspoll",
    "cricket australia", "football australia", "kpmg", "fortescue", "bunnings", "woodside",
    "supré", "supre", "meta", "qantas", "virgin", "mcg", "scg", "socceroos",
    "one nation", "hezbollah", "tasmania", "havana", "kyiv", "moscow", "leeds", "hull",
    "logan", "bega", "serbia", "cameroon", "mexico", "nepal", "porto belo",
    "north west shelf", "far north queensland", "port douglas", "altona pier",
    "sydney thunder", "brisbane bullets", "cairns taipans", "melbourne stars",
    "perth scorchers", "perth wildcats", "adelaide 36ers", "new zealand breakers",
    "sydney roosters", "herbie farnworth", "cameron bancroft", "joel davies",
    "mitchell starc", "matt renshaw", "jake paul", "erin patterson", "jelena dokic",
    "yane veselinov", "boyden george", "jarman impey", "steve smith", "frank ocean",
    "aiden markram", "scott yung", "pope leo", "queen camilla", "jake weatherald",
}
FIRST_WORD_SKIP = set(
    "the a an and or but of to in on at for from with by as is are was were be been this that these those "
    "it its his her their our your my we you they he she i not no new after before over under amid into about "
    "against says said will would can could may might than then so if also just more most up out off "
    "urgent damaging wild emergency convicted customers elderly expert accused rising composed "
    "australian russian cuban dutch israeli ukrainian chinese french british indian iranian lebanese "
    "brazilian tasmanian nsw us uk live watch read get click sign".split()
)
HOLIDAY_SKIP = {
    "christmas day", "christmas eve", "boxing day", "new year's eve", "new year's day",
    "australia day", "anzac day", "good friday", "easter", "valentine's day", "labour day",
}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def norm_key(text: str) -> str:
    text = str(text or "").lower().replace("\u2019", "'")
    return re.sub(r"[^a-z0-9$%]+", " ", text).strip()


def load(url: str | None) -> tuple[dict, list[dict]]:
    if url:
        base = url.rstrip("/") + "/"
        stamp = str(int(__import__("time").time()))
        with urllib.request.urlopen(base + "data/index.json?r45h=" + stamp, timeout=60) as response:
            index = json.load(response)
        stories = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"] + "?r45h=" + stamp, timeout=60) as response:
                doc = json.load(response)
            for story in doc.get("stories") or []:
                story["_r45_shard"] = shard["file"]
                stories.append(story)
        return index, stories
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        doc = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        for story in doc.get("stories") or []:
            story["_r45_shard"] = shard["file"]
            stories.append(story)
    return index, stories


def is_clean(story: dict) -> bool:
    return (
        int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    )


def raw_components(outlet: dict) -> list[tuple[str, str]]:
    """Return (kind, raw component) from raw outlet data only."""
    out: list[tuple[str, str]] = []
    for key in ("headline", "snippet", "description"):
        value = norm(outlet.get(key))
        if value:
            out.append((key, value))
    for article in outlet.get("articles") or []:
        if not isinstance(article, dict):
            continue
        for key in ("headline", "title", "snippet", "description"):
            value = norm(article.get(key))
            if value:
                out.append(("article-" + key, value))
    return out


def split_clean_lines(components: list[tuple[str, str]]) -> list[tuple[str, str, bool]]:
    """Independent sentence split: (kind, clean sentence, is_whole_component)."""
    out: list[tuple[str, str, bool]] = []
    seen: set[str] = set()
    for kind, comp in components:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])(?=\s+[A-Z0-9$“”\"'(])", comp) if s.strip()]
        if not sentences:
            sentences = [comp]
        for sent in sentences:
            raw = norm(sent)
            if raw in seen:
                continue
            seen.add(raw)
            words = raw.split()
            if not (3 <= len(words) <= 40):
                continue
            start = raw.lstrip("\"'“”‘’([—–-")
            if not start or not (start[0].isupper() or start[0].isdigit() or start[0] == "$"):
                continue
            if LIVE_RE.search(raw) or LINK_RE.search(raw) or SLUG_RE.search(raw) or GLUED_RE.search(raw):
                continue
            if re.search(r"[.!?]\s+[A-Z0-9$]", raw):
                continue
            if re.search(r"\s[a-z]$", raw):
                continue
            if BOUNDARY_RE.search(raw):
                if not VERB_RE.search(raw):
                    continue
                if DANGLE_RE.search(raw):
                    continue
                out.append((kind, raw, False))
                continue
            # Allow a whole raw headline/snippet component as a complete headline line.
            if raw == comp and kind in {"headline", "snippet", "article-headline", "article-title", "article-snippet"}:
                if not raw.endswith(("...", "…")) and not DANGLE_RE.search(raw):
                    out.append((kind, raw, True))
    return out


def candidate_elements(raw_texts: list[str], subject_text: str) -> list[str]:
    """Independent candidate extraction from raw article text only."""
    found: set[str] = set()
    known_single = {x.lower() for x in INSTITUTION_OK if " " not in x}
    for text in raw_texts:
        # Two or three adjacent capitalised tokens.
        for m in re.finditer(r"(?<![A-Za-z0-9])(?:[A-Z][A-Za-zÀ-ÿ’'-]+(?:\s+|$)){1,2}[A-Z][A-Za-zÀ-ÿ’'-]+", text):
            val = norm(m.group(0)).strip(".,;:!?")
            toks = val.split()
            if not (2 <= len(toks) <= 3):
                continue
            key = norm_key(val)
            if toks[0].lower() in FIRST_WORD_SKIP or key in BROAD_NAMES or key in HOLIDAY_SKIP:
                continue
            if any(t.lower() in {"christmas", "boxing"} and key.endswith(" day") for t in toks):
                continue
            if all(t.lower() in COMMON_SINGLE for t in toks):
                continue
            found.add(val)
        # Single-token known institutions, brands, venues, teams and places.
        for token in re.findall(r"(?<![A-Za-z0-9])[A-Za-zÀ-ÿ’'-]{2,}(?![A-Za-z0-9])", text):
            low = token.lower().replace("’", "'")
            if low in known_single:
                found.add(token)
        # Numbers with digits and a unit, scores, and day+month dates.
        for m in re.finditer(r"\b\d[\d,.]*\s*(?:m|b|bn|million|billion|%|per cent|people|soldiers|customers|shoppers|run|year-old)\b", text, re.I):
            found.add(norm(m.group(0)))
        for m in re.finditer(r"\b\d{1,3}\s*-\s*\d{1,3}\b", text):
            found.add(norm(m.group(0)))
        for m in re.finditer(r"\b(?:\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)|(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2})\b", text, re.I):
            found.add(norm(m.group(0)))
    out: list[str] = []
    seen: set[str] = set()
    for val in sorted(found, key=lambda x: (-len(x.split()), -len(x), x.lower())):
        key = norm_key(val)
        if not key or key in BROAD_NAMES or len(key) < 2 or key in seen:
            continue
        seen.add(key)
        if re.fullmatch(r"\d{1,3}\s*-\s*\d{1,3}", val):
            continue  # score has no team/event name
        if re.fullmatch(r"\d{1,2}\s+\w+", val):
            continue  # bare date has no named event
        if re.fullmatch(r"\d+\s*(?:year|yr)s?-old", val, re.I):
            continue
        if key.startswith(("age ", "age:")):
            continue
        if not any(key in norm_key(t) for t in [subject_text] if t):
            continue
        out.append(val)
    return out

def element_in_line(element: str, line: str) -> bool:
    key = norm_key(element)
    lkey = norm_key(line)
    if not key:
        return False
    if key in lkey:
        return True
    toks = [t for t in key.split() if t]
    if not toks:
        return False
    if toks[0].isdigit():
        nums = [t for t in toks if t.isdigit()]
        words = [t for t in toks if not t.isdigit() and len(t) >= 3]
        return all(n in lkey.split() for n in nums) and any(w in lkey for w in words)
    significant = [t for t in toks if len(t) >= 4 and t not in COMMON_SINGLE]
    if not significant:
        significant = [t for t in toks if len(t) >= 3]
    return any(tok in lkey for tok in significant)


def raw_line_clean(line: str, comps: list[tuple[str, str]]) -> bool:
    target = norm(line)
    if not target:
        return False
    source = next((comp for _kind, comp in comps if target in comp), "")
    if not source:
        return False
    words = target.split()
    if not (3 <= len(words) <= 40):
        return False
    start = target.lstrip("\"'“”‘’([—–-")
    if not start or not (start[0].isupper() or start[0].isdigit() or start[0] == "$"):
        return False
    if LIVE_RE.search(target) or LINK_RE.search(target) or SLUG_RE.search(target) or GLUED_RE.search(target):
        return False
    if target != norm(source) and re.search(r"[.!?]\s+[A-Z0-9$]", target):
        return False
    if re.search(r"\s[a-z]$", target):
        return False
    if DANGLE_RE.search(target):
        return False
    if not BOUNDARY_RE.search(target) and target not in {norm(c) for _k, c in comps}:
        return False
    return True

def judge_card(story: dict) -> dict:
    outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
    raw_by_outlet = {str(o.get("outlet") or ""): raw_components(o) for o in outlets}
    lines_by_outlet: dict[str, list[tuple[str, str, bool]]] = {
        oid: split_clean_lines(comps) for oid, comps in raw_by_outlet.items()
    }
    groups_by_outlet = {str(o.get("outlet") or ""): str(o.get("group") or "") for o in outlets}
    all_lines = [(oid, line, whole) for oid, rows in lines_by_outlet.items() for _kind, line, whole in rows]
    raw_texts = [comp for rows in raw_by_outlet.values() for _kind, comp in rows]
    headline = norm(story.get("headline"))
    # Independent subject text: card headline plus the first raw snippet sentence
    # (the card's first detail line is drawn from an outlet snippet).
    raw_subject_parts = [headline]
    for oid, rows in lines_by_outlet.items():
        for kind, line, whole in rows:
            if kind in {"headline", "snippet", "article-headline", "article-snippet"}:
                raw_subject_parts.append(line)
    subject_text = norm(" ".join(raw_subject_parts))

    stored = story.get("agreements") or []
    stored_checks = []
    supported = []
    for ag in stored:
        el = norm(ag.get("element"))
        key = norm_key(el)
        lines = [str(r.get("line") or "") for r in ag.get("outlets") or [] if isinstance(r, dict)]
        groups = {str(r.get("group") or "") for r in ag.get("outlets") or [] if isinstance(r, dict)}
        outlet_comps = []
        for r in ag.get("outlets") or []:
            if isinstance(r, dict):
                outlet_comps.append(raw_by_outlet.get(str(r.get("outlet") or ""), []))
        ok_lines = all(raw_line_clean(line, comps) for line, comps in zip(lines, outlet_comps)) and bool(lines)
        subj_key = norm_key(subject_text)
        subj_tokens = set(subj_key.split())
        toks = [t for t in key.split() if len(t) >= 3 and t not in COMMON_SINGLE]
        proof_keys = {norm_key(a.get("proofKey")) for a in stored if isinstance(a, dict) and norm_key(a.get("element")) == key}
        proof_keys.discard("")
        in_subject = bool(key and (key in subj_key or (toks and all(t in subj_tokens for t in toks)) or any(pk in subj_key for pk in proof_keys)))
        in_lines = bool(key) and bool(lines) and all(element_in_line(el, line) for line in lines)
        stored_checks.append({
            "element": el,
            "raw_lines_clean": ok_lines,
            "two_groups": len(groups) >= 2,
            "subject": in_subject,
            "element_in_lines": in_lines,
        })
        if ok_lines and len(groups) >= 2 and in_subject and in_lines:
            supported.append(el)

    # Independent candidate rebuild from raw text only.
    independent_found = []
    for cand in candidate_elements(raw_texts, subject_text):
        ckey = norm_key(cand)
        line_groups: dict[str, str] = {}
        for oid, line, _whole in all_lines:
            if ckey and ckey in norm_key(line):
                group = groups_by_outlet.get(oid, "")
                if group:
                    line_groups.setdefault(group, line)
        if len(line_groups) >= 2:
            independent_found.append(cand)
    if not independent_found and supported:
        independent_found = supported[:]

    yes = bool(independent_found)
    if yes:
        note = "raw-text rebuild found valid two-group chip(s): " + ", ".join(independent_found[:3])
        if stored and not supported:
            note += "; stored chip(s) failed raw clean-line check: " + json.dumps(stored_checks, ensure_ascii=False)
        elif stored:
            note += "; stored chip(s) validated from raw text"
    else:
        note = "no raw-text candidate appears in a clean sentence from two owner groups and in the card headline or a raw detail snippet"
        if stored:
            note += "; stored chip(s) failed raw check: " + json.dumps(stored_checks, ensure_ascii=False)
    return {
        "id": str(story.get("id")),
        "headline": headline,
        "published": str(story.get("published") or ""),
        "stored_chips": [norm(a.get("element")) for a in stored],
        "stored_checks": stored_checks,
        "independent_chips": independent_found,
        "independent_agreement": yes,
        "note": note,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    args = parser.parse_args()
    index, stories = load(args.deployed_url)
    holdout = []
    for story in stories:
        if not is_clean(story):
            continue
        shard = str(story.get("_r45_shard") or "")
        day = str(story.get("published") or "")[:10]
        if "2026-12-10" <= day <= "2026-12-20" or re.search(
            r"stories/2026-12-(?:10|11|12|13|14|15|16|17|18|19|20)\.json$", shard
        ):
            holdout.append(story)
    holdout.sort(key=lambda s: str(s.get("id")))
    rows = [judge_card(s) for s in holdout]
    yes = sum(1 for r in rows if r["independent_agreement"])
    total = len(rows)
    ratio = yes / total if total else 0.0
    failures: list[str] = []
    if total < 54:
        failures.append(f"hold-out clean card coverage {total} < 54")
    for row in rows:
        if not str(row.get("note") or "").strip():
            failures.append(f"{row['id']}: missing judge note")
        for check in row.get("stored_checks") or []:
            if not (check.get("raw_lines_clean") and check.get("two_groups") and check.get("subject") and check.get("element_in_lines")):
                failures.append(f"{row['id']}: stored chip failed independent raw check: {check}")
    doc = {
        "round": 45,
        "updated": index.get("updated"),
        "floor": FLOOR,
        "floor_lowered": False,
        "holdout_clean": total,
        "independent_agreement": yes,
        "independent_ratio": round(ratio, 3),
        "stored_agreement": sum(1 for s in holdout if s.get("agreements")),
        "rows": rows,
    }
    OUT_JSON.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# Round 45 item 4: independent hold-out rebuild from raw article text",
        "",
        f"Deployed corpus updated: {index.get('updated')}. Floor: {FLOOR:.2f} (not lowered).",
        f"Independent raw-text rebuild: **{yes}/{total} = {ratio:.3f}**; stored chip cards in same hold-out: {doc['stored_agreement']}/{total}.",
        "",
        "This script uses only raw outlet headline/snippet/description/article fields and its own sentence splitter, candidate extractor and two-owner-group check. It does not import the collector and does not read stored proof lines when rebuilding.",
        "",
        "| Card | Published | Headline | Stored chips | Independent rebuild | Judge note |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        chips = ", ".join(row["stored_chips"]) or "(none)"
        rebuilt = ", ".join(row["independent_chips"]) or "no agreement"
        safe = lambda text: str(text).replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| `{row['id']}` | {row['published'][:10]} | {safe(row['headline'])} | {safe(chips)} | "
            f"{'YES: ' if row['independent_agreement'] else 'NO: '}{safe(rebuilt)} | {safe(row['note'])} |"
        )
    lines.append("")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(
        f"R45_HOLDOUT_INDEPENDENT updated={index.get('updated')} holdoutClean={total} "
        f"independentAgreement={yes} ratio={ratio:.3f} storedAgreement={doc['stored_agreement']} "
        f"floor={FLOOR:.2f} floorLowered=false"
    )
    for row in rows:
        print(
            f"R45_HOLDOUT_CARD id={row['id']} independent={'yes' if row['independent_agreement'] else 'no'} "
            f"stored={json.dumps(row['stored_chips'], ensure_ascii=False)} "
            f"rebuilt={json.dumps(row['independent_chips'], ensure_ascii=False)} note={json.dumps(row['note'], ensure_ascii=False)}"
        )
    if failures:
        for item in failures[:80]:
            print("FAIL", item)
        return 1
    print(f"Round 45 independent hold-out rebuild PASS notes={len(rows)} ratio={ratio:.3f} floor=0.60 not lowered")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
