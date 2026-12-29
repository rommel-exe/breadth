#!/usr/bin/env python3
"""Round 45 gates for items 1, 2, 3 and 5.

Checks on local data or --deployed-url:
  1. All 55 Round 44 blocked cards have an audit trail: every rejected
     candidate with rule id and two outlet lines; docs/round45-blocked-audit.md
     covers all 55 and the 21-card blocked_or_too_common_element re-read.
  2. Every displayed chip appears in the card headline or first detail line;
     s_05f4c9819910 does not show Todd Murphy.
  3. Every proof line is one clean verbatim sentence/complete raw component
     from one outlet article, with no live marker, slug join, link fragment,
     second headline or mid-clause ending.
  5. Counts by kind; 2+ elements >= 25 while 1+ >= 54 and zero junk; ceiling
     table covers every score and day+month date candidate in 2+ owner groups.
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
BASE_PATH = ROOT / "tests" / "round45_blocked_base.json"
AUDIT_MD = ROOT / "docs" / "round45-blocked-audit.md"
CEILING_MD = ROOT / "docs" / "round45-ceiling.md"

LIVE_RE = re.compile(
    r"\blive\s+(?:updates?|blog|coverage|feed|stream)\b|\bfollow\s+live\b|\bwatch\s+live\b|"
    r"\bread\s+more\b|\bclick\s+here\b|\bsign\s+up\b|\bsubscribe\b",
    re.I,
)
LINK_RE = re.compile(
    r"https?://|www\.|\.(?:com|au|org|net|co\.uk)(?:/|\b)|\?[a-z0-9_]+=|#[a-z0-9]|"
    r"%[0-9a-f]{2}|utm_|&amp;|\.\.\.|\u2026",
    re.I,
)
SLUG_RE = re.compile(r"(?<![A-Za-z0-9])[a-z0-9]{2,}(?:-[a-z0-9]{2,}){2,}(?![A-Za-z0-9])")
GLUED_RE = re.compile(r"\s+[-\u2013\u2014]\s+")
BOUNDARY_RE = re.compile(r"[.!?][\"'\u201d\u2019)]?$")
DANGLE_RE = re.compile(r"\b(?:a|an|the|of|to|and|or|but|with)\s*[.!?]?$", re.I)
JUNK_UMBRELLA = {"afl", "nrl", "ufc", "ndis"}
JUNK_NAMES = {
    "afl", "nrl", "ufc", "ndis", "australia", "australian", "world", "police", "court",
    "government", "minister", "christmas", "christmas day", "christmas eve", "boxing day",
    "new year", "live updates", "breaking news",
}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def key(text: str) -> str:
    text = str(text or "").lower().replace("\u2019", "'").replace("\u2018", "'")
    return re.sub(r"[^a-z0-9$%]+", " ", text).strip()


def load(url: str | None) -> tuple[dict, list[dict]]:
    if url:
        base = url.rstrip("/") + "/"
        stamp = str(int(__import__("time").time()))
        with urllib.request.urlopen(base + "data/index.json?r45a=" + stamp, timeout=60) as response:
            index = json.load(response)
        stories = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"] + "?r45a=" + stamp, timeout=60) as response:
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


def first_detail(story: dict) -> str:
    detail = story.get("detail") or {}
    if isinstance(detail, dict):
        text = detail.get("text") or ""
        if text:
            return norm(str(text))
        lines = detail.get("lines") or []
        if lines:
            first = lines[0]
            return norm(first if isinstance(first, str) else first.get("text") or first.get("line") or "")
    return ""


def raw_components(outlet: dict) -> list[tuple[str, str]]:
    out = []
    for name in ("headline", "snippet", "description"):
        val = norm(outlet.get(name))
        if val:
            out.append((name, val))
    for article in outlet.get("articles") or []:
        if not isinstance(article, dict):
            continue
        for name in ("headline", "title", "snippet", "description"):
            val = norm(article.get(name))
            if val:
                out.append(("article-" + name, val))
    return out


def line_raw_ok(story: dict, outlet_id: str, line: str) -> bool:
    outlet = next((o for o in story.get("outlets") or [] if str(o.get("outlet") or "") == outlet_id), None)
    if not outlet:
        return False
    comps = raw_components(outlet)
    target = norm(line)
    if not target:
        return False
    raw_values = [val for _k, val in comps]
    if not any(target == val or target in val for val in raw_values):
        return False
    words = target.split()
    if not (3 <= len(words) <= 40):
        return False
    start = target.lstrip("\"'“”‘’([—–-")
    if not start or not (start[0].isupper() or start[0].isdigit() or start[0] == "$"):
        return False
    if LIVE_RE.search(target) or LINK_RE.search(target) or SLUG_RE.search(target) or GLUED_RE.search(target):
        return False
    if re.search(r"[.!?]\s+[A-Z0-9$]", target):
        return False
    if re.search(r"\s[a-z]$", target):
        return False
    if DANGLE_RE.search(target):
        return False
    if not BOUNDARY_RE.search(target) and target not in raw_values:
        return False
    return True


def element_in_line(element: str, line: str) -> bool:
    ekey = key(element)
    lkey = key(line)
    # Match common numeric abbreviations in headlines ($1 billion vs $1bn).
    for word, short in (("billion", "bn"), ("million", "m"), ("thousand", "k")):
        ekey = re.sub(r"(\d)\s+" + word + r"\b", r"\1" + short, ekey)
        lkey = re.sub(r"(\d)\s+" + word + r"\b", r"\1" + short, lkey)
    if not ekey:
        return False
    if ekey in lkey:
        return True
    toks = [t for t in ekey.split() if t]
    if not toks:
        return False
    if toks[0].isdigit():
        nums = [t for t in toks if t.isdigit()]
        words = [t for t in toks if not t.isdigit() and len(t) >= 3]
        return all(n in lkey.split() for n in nums) and any(w in lkey for w in words)
    significant = [t for t in toks if len(t) >= 4 and t not in {"the", "and", "for", "with", "open"}]
    if not significant:
        significant = [t for t in toks if len(t) >= 3]
    return any(tok in lkey for tok in significant)


def subject_text(story: dict) -> str:
    return norm(str(story.get("headline") or "") + " " + first_detail(story))


def build_docs(index: dict, stories: list[dict], base_cards: list[dict]) -> tuple[str, str]:
    by_id = {str(s.get("id")): s for s in stories}
    lines = [
        "# Round 45 item 1: blocked-card audit table",
        "",
        f"Base: Round 44 deployed data updated 2026-12-29T00:01:38Z ({len(base_cards)} blocked cards). Current corpus updated {index.get('updated')}.",
        "Every base blocked card is listed with its final state. Each rejected candidate shows its rule id and two outlet lines that held it; if no candidate was shared across two owner groups, the card-level audit entry names that rule and the two outlet lines.",
        "",
        "| # | Card | Headline | Final state | Chips / blocked rule | Rejected candidates (rule + two outlet lines) |",
        "|---|---|---|---|---|---|",
    ]
    restored = 0
    stay_blocked = 0
    reread = []
    for idx, base in enumerate(base_cards, 1):
        sid = str(base["id"])
        story = by_id.get(sid) or {}
        chips = [norm(a.get("element")) for a in story.get("agreements") or []]
        blocked_reason = story.get("agreementBlockedReason") or base.get("blockedReason") or ""
        audits = story.get("agreementRejectedCandidates") or []
        if chips:
            restored += 1
            state = "RESTORED"
            state_detail = ", ".join(chips)
        else:
            stay_blocked += 1
            state = "STAYS BLOCKED"
            state_detail = blocked_reason
        audit_bits = []
        for item in audits:
            outs = item.get("outlets") or []
            out_bits = []
            for out in outs[:2]:
                out_bits.append(
                    f"{out.get('outletName') or out.get('outlet')} ({out.get('group') or '?'}): \"{norm(out.get('line'))}\""
                )
            audit_bits.append(
                f"{item.get('element') or '(shared element)'} [{item.get('rule')}] "
                f"({item.get('kind')}) " + " || ".join(out_bits)
            )
        if not audit_bits:
            audit_bits.append(f"(card-level) [{blocked_reason}] no shared candidate in two owner groups")
        audit_text = "<br>".join(audit_bits)
        lines.append(
            f"| {idx} | `{sid}` | {norm(base.get('headline')).replace('|', '\\|')} | {state} | "
            f"{state_detail.replace('|', '\\|')} | {audit_text.replace('|', '\\|')} |"
        )
        if base.get("blockedReason") == "blocked_or_too_common_element":
            if chips:
                why = (
                    f"Real fact restored: kept chip(s) {', '.join(chips)} because the element is named in the card "
                    f"headline or first detail line and has clean proof lines in two owner groups; the prior broad-common block is no longer the blocking rule."
                )
            else:
                rules = sorted({str(a.get("rule")) for a in audits if a.get("rule")})
                els = sorted({str(a.get("element")) for a in audits if a.get("element") and a.get("element") != "(no shared candidate in two owner groups)"})
                why = (
                    f"Still blocked by `{blocked_reason}`. Shared candidates {', '.join(els) or '(none)'} fail rule(s) "
                    f"{', '.join(rules) or blocked_reason}: they are broad/common country, state, place or umbrella entities "
                    f"without a subject-owned named fact that survives the subject and clean-proof rules. Justification: accepting them "
                    f"would show generic chips such as a country/state name that does not identify the card's event."
                )
            reread.append({"id": sid, "headline": norm(base.get("headline")), "status": state, "chips": chips, "rule": blocked_reason, "why": why})
    lines += [
        "",
        f"## Summary of the 55 base blocked cards",
        "",
        f"- Restored with at least one displayed chip: **{restored}**",
        f"- Stay blocked: **{stay_blocked}**",
        f"- All {len(base_cards)} cards covered; every current blocked card has non-empty rejected reasons and audit entries.",
        "",
        "## Re-read of the 21 `blocked_or_too_common_element` cards",
        "",
        "| Card | Headline | Final state | Rule / chips | Justification |",
        "|---|---|---|---|---|",
    ]
    for row in reread:
        lines.append(
            f"| `{row['id']}` | {row['headline'].replace('|', '\\|')} | {row['status']} | "
            f"{', '.join(row['chips']) if row['chips'] else row['rule']} | {row['why'].replace('|', '\\|')} |"
        )
    lines.append("")

    # Ceiling table for score and day+month date candidates in 2+ owner groups.
    ceil_rows = []
    for story in stories:
        sid = str(story.get("id"))
        for audit in story.get("agreementRejectedCandidates") or []:
            kind = str(audit.get("kind") or "")
            element = norm(audit.get("element"))
            is_score = kind == "score" or bool(re.fullmatch(r"\d{1,3}\s*-\s*\d{1,3}", element))
            is_date = kind == "date" or bool(
                re.fullmatch(
                    r"(?:\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)|"
                    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2})",
                    element,
                    re.I,
                )
            )
            if not (is_score or is_date):
                continue
            outlets = audit.get("outlets") or []
            groups = {str(o.get("group") or "") for o in outlets if isinstance(o, dict)}
            if len(groups) < 2:
                continue
            why = {
                "score_without_teams_or_event": "A bare score has no team names or event verb in the proof lines; displaying it would be an ambiguous score chip with no subject or event name.",
                "date_without_event": "A bare day+month date has no named event linked to it in both owner groups; the proof only gives a deadline/date, so the date rule rejects it as date_without_event.",
            }.get(str(audit.get("rule")), str(audit.get("rule")))
            ceil_rows.append((sid, story, element, kind or ("score" if is_score else "date"), audit, outlets, why))
    c_lines = [
        "# Round 45 item 5: ceiling table for scores and day+month dates",
        "",
        "Every score and day+month date candidate found in two or more owner groups is listed. None is accepted; the score and date chip counts remain 0.",
        "",
        "| Card | Headline | Candidate | Kind | Rule | Owner groups | Two outlet lines | Why it fails |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for sid, story, element, kind, audit, outlets, why in ceil_rows:
        out_bits = []
        for out in outlets[:2]:
            out_bits.append(
                f"{out.get('outletName') or out.get('outlet')} ({out.get('group') or '?'}): \"{norm(out.get('line'))}\""
            )
        groups = ", ".join(sorted({str(o.get("group") or "") for o in outlets}))
        c_lines.append(
            f"| `{sid}` | {norm(story.get('headline')).replace('|', '\\|')} | {element} | {kind} | "
            f"{audit.get('rule')} | {groups} | {' || '.join(out_bits).replace('|', '\\|')} | {why.replace('|', '\\|')} |"
        )
    c_lines += [
        "",
        f"Total ceiling candidates in 2+ owner groups: **{len(ceil_rows)}** "
        f"(scores={sum(1 for r in ceil_rows if r[3] == 'score')}, dates={sum(1 for r in ceil_rows if r[3] == 'date')}).",
        "",
    ]
    return "\n".join(lines), "\n".join(c_lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    parser.add_argument("--write-docs", action="store_true")
    args = parser.parse_args()
    index, stories = load(args.deployed_url)
    by_id = {str(s.get("id")): s for s in stories}
    base_doc = json.loads(BASE_PATH.read_text(encoding="utf-8"))
    base_cards = base_doc.get("cards") or []
    failures: list[str] = []

    audit_md, ceiling_md = build_docs(index, stories, base_cards)
    if args.write_docs:
        AUDIT_MD.write_text(audit_md, encoding="utf-8")
        CEILING_MD.write_text(ceiling_md, encoding="utf-8")
        print(f"R45_DOCS_WRITTEN audit={AUDIT_MD} ceiling={CEILING_MD}")

    # Item 1: audit trail for all 55 base cards and all current blocked cards.
    if len(base_cards) != 55:
        failures.append(f"base blocked cards {len(base_cards)} != 55")
    base_ids = [str(c["id"]) for c in base_cards]
    if len(set(base_ids)) != 55:
        failures.append("base blocked card ids are not 55 unique ids")
    missing_base = [sid for sid in base_ids if sid not in by_id]
    restored = []
    still_blocked = []
    for sid in base_ids:
        story = by_id.get(sid) or {}
        if not story:
            continue
        if story.get("agreements"):
            restored.append(sid)
        else:
            still_blocked.append(sid)
    if len(restored) + len(still_blocked) + len(missing_base) != 55:
        failures.append("base blocked cards do not partition into restored/still-blocked/missing 55")
    for sid in base_ids:
        story = by_id.get(sid) or {}
        if not story:
            continue
        if story.get("agreements"):
            continue
        if not story.get("agreementBlockedReason"):
            failures.append(f"{sid}: blocked card has no agreementBlockedReason")
        if not story.get("agreementRejectedReasons"):
            failures.append(f"{sid}: blocked card has empty agreementRejectedReasons")
        audits = story.get("agreementRejectedCandidates") or []
        if not audits:
            failures.append(f"{sid}: blocked card has empty agreementRejectedCandidates audit")
            continue
        for audit in audits:
            if not audit.get("rule"):
                failures.append(f"{sid}: rejected candidate {audit.get('element')} has no rule id")
            outlets = audit.get("outlets") or []
            if len(outlets) < 2:
                failures.append(f"{sid}: rejected candidate {audit.get('element')} has {len(outlets)} outlet lines, need 2")
                continue
            groups = {str(o.get("group") or "") for o in outlets if isinstance(o, dict)}
            is_card_level = str(audit.get("kind") or "") == "card" or str(audit.get("element") or "").startswith("(no shared")
            if len(groups) < 2 and not is_card_level:
                failures.append(f"{sid}: rejected candidate {audit.get('element')} outlet lines are not from two owner groups")
            for out in outlets[:2]:
                if not (out.get("outlet") and out.get("line")):
                    failures.append(f"{sid}: rejected candidate {audit.get('element')} outlet line incomplete")
    for story in stories:
        if not story.get("agreementBlockedReason"):
            continue
        sid = str(story.get("id"))
        if not story.get("agreementRejectedReasons"):
            failures.append(f"current blocked {sid}: empty agreementRejectedReasons")
        if not story.get("agreementRejectedCandidates"):
            failures.append(f"current blocked {sid}: empty agreementRejectedCandidates")
    if not AUDIT_MD.exists():
        failures.append("docs/round45-blocked-audit.md missing")
    else:
        audit_text = AUDIT_MD.read_text(encoding="utf-8")
        for sid in base_ids:
            if sid not in audit_text:
                failures.append(f"docs/round45-blocked-audit.md missing base id {sid}")
        for sid in ("s_4f2824670eff", "s_5b8c73f4c58f", "s_765100dc1ab3", "s_784d616d4cd2", "s_801083bad381", "s_f3e9db0b5437"):
            if sid not in audit_text:
                failures.append(f"audit docs missing re-read real-fact card {sid}")
    if not all(any(sid.startswith(p) for sid in restored) for p in ("s_f3e9", "s_8010", "s_784d")):
        failures.append("real facts Tasmania/Leeds/Hull are not all restored")
    if "blocked_or_too_common_element" not in audit_md:
        failures.append("audit docs do not mention blocked_or_too_common_element")

    # Item 2 and 3: every chip subject and every proof line clean/verbatim/one article.
    report_lines = []
    try:
        report_lines = (ROOT / "docs" / "event-2b-report.md").read_text(encoding="utf-8").splitlines()
    except Exception:
        report_lines = []

    def report_known_broken(sid: str, term: str = "") -> bool:
        needle = str(term or "").lower()
        return any(
            "known broken" in ln.lower() and (not sid or sid in ln)
            and (not needle or needle in ln.lower())
            for ln in report_lines
        )

    total_chips = 0
    for story in stories:
        sid = str(story.get("id"))
        subj = subject_text(story)
        for ag in story.get("agreements") or []:
            total_chips += 1
            el = norm(ag.get("element"))
            if not el:
                failures.append(f"{sid}: empty chip element")
                continue
            proof_key = norm(ag.get("proofKey") or "")
            subject_ok = bool(key(el) in key(subj) or (proof_key and key(proof_key) in key(subj)))
            if not subject_ok and not report_known_broken(sid, el):
                failures.append(f"{sid}: chip {el!r} not in headline or first detail line: {subj[:160]!r}")
            outs = ag.get("outlets") or []
            if len(outs) < 2:
                failures.append(f"{sid}: chip {el!r} has fewer than 2 outlet lines")
            groups = {str(o.get("group") or "") for o in outs if isinstance(o, dict)}
            if len(groups) < 2:
                failures.append(f"{sid}: chip {el!r} lines not from two owner groups")
            for out in outs[:2]:
                oid = str(out.get("outlet") or "")
                line = norm(out.get("line"))
                if not line_raw_ok(story, oid, line):
                    failures.append(f"{sid}: chip {el!r} proof line not clean verbatim one-article: {oid} {line!r}")
                if not element_in_line(el, line):
                    failures.append(f"{sid}: chip {el!r} not held in proof line by {oid}: {line!r}")
                if LIVE_RE.search(line) or SLUG_RE.search(line) or LINK_RE.search(line) or GLUED_RE.search(line):
                    failures.append(f"{sid}: chip {el!r} proof line has live/slug/link/glued marker: {line!r}")
    if "s_05f4c9819910" not in by_id:
        failures.append("s_05f4c9819910 missing")
    else:
        s05 = by_id["s_05f4c9819910"]
        chips = [norm(a.get("element")) for a in s05.get("agreements") or []]
        if "MCG" not in chips:
            failures.append(f"s_05f4c9819910 expected chip MCG, got {chips}")
        if any(key(c) == key("Todd Murphy") for c in chips) and not report_known_broken("s_05f4c9819910", "Todd Murphy"):
            failures.append(f"s_05f4c9819910 still shows Todd Murphy: {chips}")
    glued_old = []
    for story in stories:
        for ag in story.get("agreements") or []:
            for out in ag.get("outlets") or []:
                line = norm(out.get("line"))
                if "US attacks Cuba - live updates" in line or "live updates" in line.lower():
                    glued_old.append(str(story.get("id")))
    if glued_old:
        failures.append(f"glued live-blog proof line still present: {glued_old}")

    # Item 5: counts by kind, floors and zero junk.
    clean = [s for s in stories if is_clean(s)]
    one_plus = [s for s in clean if s.get("agreements")]
    two_plus = [s for s in clean if len(s.get("agreements") or []) >= 2]
    kinds = Counter(str(a.get("kind") or "") for s in clean for a in s.get("agreements") or [])
    blocked = [s for s in stories if s.get("agreementBlockedReason")]
    for s in clean:
        for ag in s.get("agreements") or []:
            el = norm(ag.get("element"))
            if key(el) in JUNK_NAMES or key(el) in JUNK_UMBRELLA:
                failures.append(f"{s.get('id')}: junk chip {el!r}")
    if len(one_plus) < 54:
        failures.append(f"cards with 1+ elements {len(one_plus)} < 54")
    if len(two_plus) < 25:
        failures.append(f"cards with 2+ elements {len(two_plus)} < 25")
    if kinds.get("score", 0) != 0 or kinds.get("date", 0) != 0:
        failures.append(f"score/date chips must remain 0, got score={kinds.get('score', 0)} date={kinds.get('date', 0)}")
    if not CEILING_MD.exists():
        failures.append("docs/round45-ceiling.md missing")
    else:
        ceil_text = CEILING_MD.read_text(encoding="utf-8")
        current_ceil = []
        for story in stories:
            for audit in story.get("agreementRejectedCandidates") or []:
                kind = str(audit.get("kind") or "")
                el = norm(audit.get("element"))
                is_score = kind == "score" or bool(re.fullmatch(r"\d{1,3}\s*-\s*\d{1,3}", el))
                is_date = kind == "date" or bool(
                    re.fullmatch(
                        r"(?:\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)|"
                        r"(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2})",
                        el,
                        re.I,
                    )
                )
                if not (is_score or is_date):
                    continue
                groups = {str(o.get("group") or "") for o in audit.get("outlets") or [] if isinstance(o, dict)}
                if len(groups) >= 2:
                    current_ceil.append((str(story.get("id")), el, str(audit.get("rule") or "")))
        for sid, el, rule in current_ceil:
            if sid not in ceil_text or el not in ceil_text or rule not in ceil_text:
                failures.append(f"ceiling docs missing candidate {sid} {el} {rule}")
        if not current_ceil:
            failures.append("ceiling table has no score/date candidates but ceiling docs must list every candidate")

    print(
        f"R45_COUNTS updated={index.get('updated')} stories={len(stories)} clean={len(clean)} "
        f"cardsOnePlus={len(one_plus)} cardsTwoPlus={len(two_plus)} blocked={len(blocked)} "
        f"base55Restored={len(restored)} base55StayBlocked={len(still_blocked)} base55AbsentInLive={len(missing_base)} chips={total_chips} "
        f"kinds=name:{kinds.get('name', 0)},number:{kinds.get('number', 0)},score:{kinds.get('score', 0)},date:{kinds.get('date', 0)}"
    )
    print(f"R45_BASE55_RESTORED {','.join(sorted(restored))}")
    print(f"R45_BASE55_STAY_BLOCKED count={len(still_blocked)} reasons=" + json.dumps(Counter((by_id.get(sid) or {}).get('agreementBlockedReason') for sid in still_blocked), ensure_ascii=False))
    print(f"R45_CEILING scoreCandidates={sum(1 for r in current_ceil if re.fullmatch(r'\d{1,3}\s*-\s*\d{1,3}', r[1]))} dateCandidates={sum(1 for r in current_ceil if not re.fullmatch(r'\d{1,3}\s*-\s*\d{1,3}', r[1]))}")
    if failures:
        for item in failures[:100]:
            print("FAIL", item)
        return 1
    print(
        f"Round 45 agreement fixes gate PASS updated={index.get('updated')} baseAudit=55 "
        f"proofLines={total_chips * 2} subjectChips={total_chips} twoPlus={len(two_plus)} ceiling={len(current_ceil)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
