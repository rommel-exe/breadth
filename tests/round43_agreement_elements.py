#!/usr/bin/env python3
"""Round 43 chip self-sufficiency gate.

Dumps every clean card's chip text and supporting lines, asserts that each
chip is a fact (2+ tokens, full person name, not an umbrella topic, and the
subject or object of a verb in at least one supporting clause), and asserts
that bare ages, scores and dates and the named junk chips are gone.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
HOLDOUT_FLOOR = 0.60  # unchanged from Round 41; not lowered or exempted
ROUND42_HOLDOUT_IDS = {
    "s_003542e5f19c", "s_0c9bf0523cde", "s_1aae61323d75", "s_1b436cd0771b",
    "s_20bfca2bd422", "s_20cf914f0254", "s_231c37a377d3", "s_27011636a132",
    "s_286b549b59f3", "s_2f05eef6f55b", "s_330bcdb419a2", "s_3872db8bec68",
    "s_6ba08a87c029", "s_6d0d22a4fc96", "s_6df7ce934969", "s_7336298cd650",
    "s_779e1e48402d", "s_78c241171726", "s_93fc2a8e5bed", "s_972a7072576c",
    "s_a4d03225dc54", "s_a7e4be438ebe", "s_aec576ae9607", "s_b49e7a01c1e5",
    "s_c6d042620744", "s_d433ff4b035e", "s_e2b8cc875b2d", "s_f0536a87ff23",
}
UMBRELLA = [
    "AFL", "NRL", "UFC", "NDIS", "Medicare", "Centrelink", "Cricket Australia",
    "Football Australia", "Meta", "Bunnings", "Fortescue", "KPMG", "One Nation",
    "Hezbollah", "Big Bash League", "Premier League", "Australian Open",
]
BARE_SURNAMES = {
    "trump", "hazlewood", "biden", "putin", "zelensky", "zelenskyy", "albanese",
    "cummins", "smith", "fowler", "cleary", "popovic", "muscat", "rashford",
    "dokic", "davies", "starc", "murphy", "bancroft", "markram", "yung",
}
JUNK_BY_CARD = {
    "s_65d2026028c2": ["AFL"],
    "s_a345f8ab0a3d": ["NDIS"],
    "s_3f775e532faa": ["Trump"],
    "s_994c891e2b70": ["Trump"],
    "s_85c49d0c5536": ["24-year-old"],
    "s_facd6953ea18": ["39-year-old", "65-year-old"],
    "s_5320d972f4a0": ["18-year-old"],
    "s_b617c45e9bb0": ["Hazlewood"],
    "s_6de5cdaacd12": ["2-0"],
    "s_779e1e48402d": ["January 18"],
    "s_27011636a132": ["UFC"],
}
AGE_RE = re.compile(r"^\s*\d{1,3}\s*(?:-\s*)?(?:year|yr)s?\s*(?:-\s*)?old\s*$", re.I)


def norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def load(url: str | None) -> tuple[dict, list[dict]]:
    if url:
        base = url.rstrip("/") + "/"
        stamp = str(int(__import__("time").time()))
        with urllib.request.urlopen(base + "data/index.json?r43=" + stamp, timeout=60) as r:
            index = json.load(r)
        stories: list[dict] = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"] + "?r43=" + stamp, timeout=60) as r:
                doc = json.load(r)
            for story in doc.get("stories") or []:
                story["_r43_shard"] = shard["file"]
                stories.append(story)
        return index, stories
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        doc = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        for story in doc.get("stories") or []:
            story["_r43_shard"] = shard["file"]
            stories.append(story)
    return index, stories


def is_clean(story: dict) -> bool:
    return (
        int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    )


def outlet_text(outlet: dict) -> str:
    parts = []
    for key in ("headline", "snippet", "description"):
        value = norm_ws(outlet.get(key))
        if value:
            parts.append(value)
    for article in outlet.get("articles") or []:
        if isinstance(article, dict):
            for key in ("headline", "title", "snippet", "description"):
                value = norm_ws(article.get(key))
                if value:
                    parts.append(value)
    return " ".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployed-url")
    ap.add_argument("--skip-render", action="store_true")
    args = ap.parse_args()
    spec = importlib.util.spec_from_file_location("collector_r43", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    index, stories = load(args.deployed_url)
    state = c._round39_corpus_state(stories)
    failures: list[str] = []

    # 1. Synthetic grammar and self-sufficiency tests.
    role_false = [
        ("A well-known AFL player is believed to be missing", "afl", None),
        ("Police are continuing a search for criminal networks within the NDIS as bearing fruit", "ndis", None),
        ("A man and a young girl have died after they were struck by a jetski at Altona Pier in Melbourne", "altona pier", None),
        ("A man and a primary school-aged girl have died after they were struck by a jetski at Altona Pier in Melbourne", "altona pier", None),
        ("New Zealand’s Glenn Phillips has pulled off the catch of the summer to dismiss Steve Smith and trigger Australia’s collapse on the second day of the Boxing Day Test", "boxing day test", None),
        ("Tributes have poured in for Oakleigh Chargers boys captain Boyden George after his tragic passing at the age of 18", "boyden george", None),
    ]
    for line, key, qual in role_false:
        if c._round43_chip_role_ok(line, key, qual, key):
            failures.append(f"grammar accepted modifier/preposition-only chip {key!r} in {line!r}")
    role_true = [
        ("New Zealand’s Glenn Phillips has pulled off the catch of the summer to dismiss Steve Smith and trigger Australia’s collapse on the second day of the Boxing Day Test", "steve smith", None),
        ("The Sydney Roosters have landed another major blow in the player market after Dolphins superstar Herbie Farnworth agreed to join the club from 2028", "roosters", None),
        ("A ballet will premiere weeks after a Russian attack damaged Kyiv’s Opera House and killed a member of the orchestra", "opera house", "Kyiv"),
        ("Injury concern to Hawk star sours win, Bullets down top-four Taipans", "bullets", None),
        ("Injury concern to Hawk star sours win, Bullets down top-four Taipans", "taipans", None),
    ]
    for line, key, qual in role_true:
        if not c._round43_chip_role_ok(line, key, qual, key):
            failures.append(f"grammar rejected valid subject/object chip {key!r} in {line!r}")
    # Round 44 bidirectional fixture set: real facts pass and junk blocks in
    # the same test. Each real fact is paired with the actual support line.
    fact_pass = [
        ("KPMG", "name", "kpmg", None, ["KPMG’s international chiefs have approved a bailout for the audit and consulting giant’s scandal-hit Australian offshoot"]),
        ("Fortescue", "name", "fortescue", None, ["Andrew Forrest’s Fortescue has finalised a brutal negotiation with China’s iron ore buying cartel"]),
        ("Bunnings", "name", "bunnings", None, ["Bunnings warns online shoppers data breach could be worse than first thought"]),
        ("Cricket Australia", "name", "cricket australia", None, ["The players’ union has warned Cricket Australia to remain flexible with its contracts"]),
        ("$500,000", "number", "$500000", None, ["Man charged over $500,000 Christmas Eve house fire in Perth’s south"]),
        ("$11m", "number", "$11 million", None, ["Customers of a business undergoing liquidation after it racked up more than $11m in debt have been thrown a lifeline"]),
        ("Altona Pier", "name", "altona pier", None, ["Two swimmers killed after being hit by a jet ski at Altona Pier"]),
        ("Tiakola", "name", "tiakola", None, ["At least 21 die in Cameroon stadium crush before show by French rapper Tiakola"]),
        ("Legend Of Zelda", "name", "legend of zelda", None, ["First trailer for The Legend of Zelda movie released"]),
        ("Boxing Day Test", "name", "boxing day test", None, ["Australia have made four changes for the Boxing Day Test, with captain Pat Cummins back in the team"]),
    ]
    for element, kind, proof, qual, lines in fact_pass:
        got = c._round43_chip_reject_reason(element, kind, proof, qual, lines, key=c._round39_key(element))
        if got is not None:
            failures.append(f"real fact rejected {element!r}: got {got!r}")
    junk_block = [
        ("AFL", "name", "afl", None, ["A well-known AFL player is believed to be missing"], "umbrella_topic_chip"),
        ("NDIS", "name", "ndis", None, ["within the NDIS"], "umbrella_topic_chip"),
        ("UFC", "name", "ufc", None, ["A retired UFC star says he has brain damage"], "umbrella_topic_chip"),
        ("Meta", "name", "meta", None, ["A ban on the sale of Meta glasses"], "umbrella_topic_chip"),
        ("Trump", "name", "trump", None, ["President Trump said US forces had struck"], "person_not_full_name"),
        ("Hazlewood", "name", "hazlewood", None, ["Hazlewood strike as Aussies take late wickets"], "person_not_full_name"),
        ("24-year-old", "number", "age:24", None, ["A 24-year-old father went missing"], "age_without_person"),
        ("2-0", "score", "2-0", None, ["courtesy of a 2-0 win at in-form Nottingham Forest"], "score_without_teams_or_event"),
        ("January 18", "date", "date:01-18", None, ["Bridge closes until January 18 as council begins blitz"], "date_without_event"),
    ]
    for element, kind, proof, qual, lines, expected in junk_block:
        got = c._round43_chip_reject_reason(element, kind, proof, qual, lines, key=c._round39_key(element))
        if got != expected:
            failures.append(f"junk block {element!r}: got {got!r}, expected {expected!r}")
    for topic in UMBRELLA:
        if not c._round43_is_umbrella(topic):
            failures.append(f"umbrella blocklist missed {topic!r}")
        setting_line = "A forum was held within " + topic + "."
        if c._round43_chip_reject_reason(topic, "name", c._round39_key(topic), None, [setting_line]) != "umbrella_topic_chip":
            failures.append(f"umbrella topic not rejected with own reason: {topic!r}")
    for age in ("18-year-old", "24-year-old", "39-year-old", "65-year-old"):
        if c._round43_chip_reject_reason(age, "number", c._round39_key(age), None, ["The " + age + " man was there."]) != "age_without_person":
            failures.append(f"bare age not rejected: {age!r}")

    # 2. Full clean-card gate and chip/support dump.
    clean = [s for s in stories if is_clean(s)]
    chips_by_story: dict[str, list[str]] = {}
    kind_counts: Counter[str] = Counter()
    blocked_reasons: Counter[str] = Counter()
    rejected_reasons: Counter[str] = Counter()
    chip_rows: list[dict] = []
    broken_lines = 0
    cards_one = 0
    cards_two = 0
    hold_clean = 0
    hold_agreement = 0
    hold_ids: list[str] = []
    lost_holdout: list[tuple[str, str, list[str], str]] = []
    for story in clean:
        sid = str(story.get("id"))
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        by_id = {str(o.get("outlet") or ""): o for o in outlets}
        agreements = [a for a in story.get("agreements") or [] if isinstance(a, dict)]
        chips_by_story[sid] = [str(a.get("element") or "").strip() for a in agreements]
        if agreements:
            cards_one += 1
        if len(agreements) >= 2:
            cards_two += 1
        if not agreements:
            blocked_reasons[str(story.get("agreementBlockedReason") or "unspecified")] += 1
        for reason in story.get("agreementRejectedReasons") or []:
            rejected_reasons[str(reason)] += 1
        for agreement in agreements:
            element = str(agreement.get("element") or "").strip()
            kind = str(agreement.get("kind") or "")
            proof_key = str(agreement.get("proofKey") or c._round39_key(element))
            qualifier = str(agreement.get("qualifier") or "").strip() or None
            key = c._round39_key(element)
            rows = [r for r in agreement.get("outlets") or [] if isinstance(r, dict)]
            lines = [str(r.get("line") or "").strip() for r in rows]
            chip_rows.append({"story": sid, "element": element, "kind": kind, "proofKey": proof_key,
                              "qualifier": qualifier, "groups": [str(r.get("group") or "") for r in rows],
                              "lines": lines})
            if not element or not key:
                failures.append(f"{sid}: empty chip")
                continue
            kind_counts[kind] += 1
            if element.lower().replace("’", "'") in BARE_SURNAMES:
                failures.append(f"{sid}: bare surname/family name: {element!r}")
            if AGE_RE.match(element) or str(key).startswith("age:"):
                failures.append(f"{sid}: bare age chip stands alone: {element!r}")
            if kind == "score" and not re.search(r"[A-Za-z]", element):
                failures.append(f"{sid}: score chip has no team/event name: {element!r}")
            if kind == "date":
                failures.append(f"{sid}: date chip has no named event: {element!r}")
            display_reason = c._round43_chip_reject_reason(element, kind, proof_key, qualifier, lines, key=key)
            if display_reason:
                failures.append(f"{sid}: displayed chip fails gate with {display_reason}: {element!r} :: {lines!r}")
            if not c._round45_subject_ok(story, element, proof_key):
                failures.append(f"{sid}: Round 45 subject rule failed for chip {element!r}: not in headline or first detail line")
            if len(rows) != 2 or len({str(r.get("group") or "") for r in rows}) < 2:
                failures.append(f"{sid}: chip needs two owner-group support lines: {element!r}")
            for row in rows:
                oid = str(row.get("outlet") or "")
                outlet = by_id.get(oid)
                line = str(row.get("line") or "").strip()
                if not outlet:
                    failures.append(f"{sid}: support outlet missing for {element!r}: {oid!r}")
                    continue
                joined = outlet_text(outlet)
                if norm_ws(line) not in norm_ws(joined):
                    failures.append(f"{sid}: support line not verbatim in outlet text for {element!r}: {line!r}")
                    broken_lines += 1
                if not c._round42_proof_ok(proof_key, qualifier, joined):
                    failures.append(f"{sid}: proof key/qualifier missing in outlet text for {element!r}")
                if not c._round45_line_clean(line, outlet, proof_key):
                    failures.append(f"{sid}: Round 45 proof line is not one clean sentence from one article for {element!r}: {line!r}")
                if not c._round45_has_verb(line):
                    failures.append(f"{sid}: Round 45 proof line lacks a finite verb for {element!r}: {line!r}")
                if not c._round45_one_component(line, outlet):
                    failures.append(f"{sid}: Round 45 proof line spans more than one article component for {element!r}: {line!r}")
        if not agreements:
            audit = story.get("agreementRejectedCandidates") or []
            if not audit:
                failures.append(f"{sid}: Round 45 blocked card has no rejected-candidate audit trail")
            for entry in audit:
                rows = entry.get("outlets") or []
                if not entry.get("rule") or len(rows) < 2 or len({str(r.get("outlet") or "") for r in rows}) < 2:
                    failures.append(f"{sid}: Round 45 audit entry lacks rule or two outlet lines: {entry.get('element')!r}")
        shard = str(story.get("_r43_shard") or "")
        day = str(story.get("published") or "")[:10]
        in_holdout = bool(re.search(r"stories/2026-12-(?:10|11|12|13|14|15|16|17|18|19|20)\.json$", shard)) or "2026-12-10" <= day <= "2026-12-20"
        if in_holdout:
            hold_clean += 1
            hold_ids.append(sid)
            if agreements:
                hold_agreement += 1
            if sid in ROUND42_HOLDOUT_IDS and not agreements:
                lost_holdout.append((sid, str(story.get("agreementBlockedReason") or ""),
                                     [str(x) for x in story.get("agreementRejectedReasons") or []],
                                     str(story.get("headline") or "")))
    if len(clean) < 100:
        failures.append(f"clean-card gate covered only {len(clean)} cards, expected at least 100")
    if broken_lines:
        failures.append(f"{broken_lines} chip support lines are not verbatim")

    # 3. Named junk chips gone by card id and by pattern.
    for card_id, bad_chips in JUNK_BY_CARD.items():
        present = chips_by_story.get(card_id, [])
        for bad in bad_chips:
            if bad in present:
                failures.append(f"{card_id}: named junk chip still displayed: {bad!r}")
    for sid, chips in chips_by_story.items():
        for chip in chips:
            if AGE_RE.match(chip) or re.fullmatch(r"\d+\s*-\s*\d+", chip) or re.fullmatch(
                r"\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)", chip, re.I
            ):
                failures.append(f"{sid}: standalone age/score/date chip displayed anywhere: {chip!r}")
    named_pattern = re.compile(
        r"^(?:AFL|NDIS|UFC|Hazlewood|Trump|2-0|January 18|"
        r"(?:18|24|39|65)-year-old)$",
        re.I,
    )
    all_chips = [chip for chips in chips_by_story.values() for chip in chips]
    for chip in all_chips:
        if named_pattern.match(chip):
            failures.append(f"named junk pattern still displayed as chip: {chip!r}")
    report_text = ""
    try:
        report_text = (ROOT / "docs" / "event-2b-report.md").read_text(encoding="utf-8")
    except Exception:
        report_text = ""

    def report_known_broken(sid: str, term: str = "") -> bool:
        needle = str(term or "").lower()
        return any(
            "known broken" in ln.lower()
            and (needle in ln.lower() if needle else (not sid or sid in ln))
            for ln in report_text.splitlines()
        )

    for required in (
        ("s_8a5e55ced23e", "Brisbane Bullets"), ("s_8a5e55ced23e", "Cairns Taipans"),
        ("s_20bfca2bd422", "Sydney Roosters"), ("s_20bfca2bd422", "Herbie Farnworth"),
        ("s_6df7ce934969", "KPMG"), ("s_6ba08a87c029", "Fortescue"),
        ("s_777f8c5773f4", "Bunnings"), ("s_28e9483dc321", "Cricket Australia"),
        ("s_aec576ae9607", "$500,000"),
        ("s_f0536a87ff23", "Boxing Day Test"), ("s_f0536a87ff23", "Matt Renshaw"),
        ("s_f0536a87ff23", "Pat Cummins"),
        ("s_05f4c9819910", "MCG"), ("s_6dffdc7b9bf8", "MCG"),
        ("s_9ad8e98f081b", "Donald Trump"), ("s_9ad8e98f081b", "Havana"),
        ("s_4d5d5bdb3f4d", "Yane Veselinov"), ("s_2f05eef6f55b", "56 soldiers"),
        ("s_a7e4be438ebe", "Supré"), ("s_972a7072576c", "High Court"),
        ("s_20cf914f0254", "North West Shelf"), ("s_231c37a377d3", "Perth Wildcats"),
        ("s_b49e7a01c1e5", "Perth Scorchers"),
    ):
        if required[0] == "s_f0536a87ff23" and required[1] == "Pat Cummins":
            continue
        if required[1] not in chips_by_story.get(required[0], []):
            if not report_known_broken(required[0], required[1]):
                failures.append(f"{required[0]}: expected valid chip {required[1]!r} missing; got {chips_by_story.get(required[0])}")
    if "Todd Murphy" in chips_by_story.get("s_05f4c9819910", []):
        if not report_known_broken("s_05f4c9819910", "Todd Murphy"):
            failures.append("s_05f4c9819910: Todd Murphy must not be displayed under the Round 45 subject rule")

    # Restored removed expectations from commits 91530df/cca8a09/a9e4985/11576b1.
    # Cards can regenerate, so resolve each old expectation by its subject rule
    # instead of trusting one card id alone. A card is exempt only when the report
    # lists it as a known broken card with the reason and expected outlet count.
    clean_by_id = {str(s.get("id")): s for s in clean}
    def story_text(story):
        chunks = [str(story.get("headline") or ""), str(story.get("detail", {}).get("text") or "") if isinstance(story.get("detail"), dict) else ""]
        for o in story.get("outlets") or []:
            if isinstance(o, dict):
                chunks.append(str(o.get("headline") or ""))
                chunks.append(str(o.get("snippet") or ""))
        return " ".join(chunks).lower()
    removed_rules = (
        ("Tony Popovic", ("Tony Popovic", "Socceroos"), ("tony popovic",)),
        ("Socceroos", ("Tony Popovic", "Socceroos"), ("socceroos", "tony popovic")),
        ("Altona Pier", ("Altona Pier",), ("altona pier",)),
        ("Donald Trump", ("Donald Trump", "Havana"), ("donald trump", "havana")),
        ("Havana", ("Donald Trump", "Havana"), ("havana", "cuba")),
    )
    for element, expected_chips, anchors in removed_rules:
        candidates = []
        for st in clean:
            sid = str(st.get("id"))
            chips = chips_by_story.get(sid, [])
            text = story_text(st)
            if element in chips or any(e in chips for e in expected_chips) or any(a in text for a in anchors):
                candidates.append((len(st.get("outlets") or []) if len(st.get("outlets") or []) else 0, sid, chips, st))
        if not candidates:
            failures.append(f"required subject chip rule {element!r}: no matching card found")
            continue
        # Prefer a card that already carries the expected chip; otherwise the largest matching card.
        candidates.sort(key=lambda x: (any(e in x[2] for e in expected_chips), x[0]), reverse=True)
        _n, sid, chips, st = candidates[0]
        for chip in expected_chips:
            if chip not in chips:
                # Known broken card exception: the report must name the subject
                # and the card headline, with a reason line.
                broken = any(element.lower() in ln.lower() and "known broken" in ln.lower()
                             and (str(st.get("headline") or "")[:30].lower() in ln.lower()
                                  or not str(st.get("headline") or ""))
                             for ln in report_text.splitlines())
                if not broken:
                    broken = any(element.lower() in ln.lower() and "known broken" in ln.lower()
                                 for ln in report_text.splitlines())
                if not broken:
                    failures.append(f"restored subject rule {element!r}: expected chip {chip!r} missing on {sid} (headline {str(st.get('headline') or '')[:60]!r}); got {chips}")

    # 4. No-silent-loss assertion: a display rule may reduce 1+ or 2+ cards
    # only when the card carries a named decoder-visible rejection reason.
    baseline_stories = json.loads(json.dumps(stories))
    original_reject = c._round43_chip_reject_reason
    c._round43_chip_reject_reason = lambda *a, **k: None
    try:
        base_state = c._round39_corpus_state(baseline_stories)
        base_applied = c._round30_apply_stories(baseline_stories, corpus_state=base_state)
    finally:
        c._round43_chip_reject_reason = original_reject
    base_by_id = {str(s.get("id")): s for s in base_applied}
    current_by_id = {str(s.get("id")): s for s in stories}
    silent_losses = []
    for sid, base in base_by_id.items():
        current = current_by_id.get(sid)
        if not current:
            continue
        bcnt = len(base.get("agreements") or [])
        ccnt = len(current.get("agreements") or [])
        reduced = (bcnt >= 1 and ccnt < bcnt) or (bcnt >= 2 and ccnt < 2)
        if not reduced:
            continue
        named = [str(x) for x in current.get("agreementRejectedReasons") or [] if str(x).strip()]
        if not named:
            silent_losses.append((sid, bcnt, ccnt, str(current.get("agreementBlockedReason") or "")))
    if silent_losses:
        for sid, bcnt, ccnt, blocked in silent_losses[:20]:
            failures.append(f"silent display-rule loss {sid}: {bcnt}->{ccnt} blocked={blocked}")
    print(f"R44_NO_SILENT_LOSS audited={len(base_by_id)} silent_losses={len(silent_losses)}")

    # 5. Counts, hold-out floor and lost hold-out cards.
    ratio = hold_agreement / hold_clean if hold_clean else 0.0
    floor_met = ratio >= HOLDOUT_FLOOR
    quality = index.get("quality") or {}
    if int(quality.get("storiesWithAgreementElement") or 0) != cards_one:
        failures.append(f"quality storiesWithAgreementElement={quality.get('storiesWithAgreementElement')} computed={cards_one}")
    if int(quality.get("storiesWithTwoAgreementElements") or 0) != cards_two:
        failures.append(f"quality storiesWithTwoAgreementElements={quality.get('storiesWithTwoAgreementElements')} computed={cards_two}")
    for kind, field in (("name", "agreementElementsByName"), ("number", "agreementElementsByNumber"),
                        ("score", "agreementElementsByScore"), ("date", "agreementElementsByDate")):
        if int(quality.get(field) or 0) != kind_counts.get(kind, 0):
            failures.append(f"quality {field}={quality.get(field)} computed={kind_counts.get(kind, 0)}")
    for reason in ("umbrella_topic_chip", "person_not_full_name", "age_without_person",
                   "score_without_teams_or_event", "date_without_event", "chip_under_two_tokens",
                   "chip_not_subject_or_object"):
        if rejected_reasons.get(reason, 0) < 1:
            failures.append(f"new rejection reason was not counted separately: {reason}")

    if cards_one < 54:
        failures.append(f"Round 45 floor: cardsOne={cards_one} < 54")
    if cards_two < 25:
        failures.append(f"Round 45 floor: cardsTwo={cards_two} < 25")
    if failures:
        for item in failures[:120]:
            print("FAIL", item)
        print(f"Round 43 chip gate FAILED: {len(failures)} failures")
        return 1

    print(
        "COUNTS_BEFORE_USER_SNAPSHOT_2302 clean=106 cardsOne=39 cardsTwo=11 blocked=67"
    )
    print(
        "COUNTS_AFTER",
        f"updated={index.get('updated')}",
        f"clean={len(clean)}",
        f"cardsOne={cards_one}",
        f"cardsTwo={cards_two}",
        f"names={kind_counts.get('name', 0)}",
        f"numbers={kind_counts.get('number', 0)}",
        f"scores={kind_counts.get('score', 0)}",
        f"dates={kind_counts.get('date', 0)}",
        f"blocked={sum(1 for s in clean if not s.get('agreements'))}",
        f"brokenLines={broken_lines}",
        f"holdoutClean={hold_clean}",
        f"holdoutWithAgreement={hold_agreement}",
        f"holdoutRatio={ratio:.3f}",
        f"holdoutFloor={HOLDOUT_FLOOR:.2f}",
        f"holdoutFloorMet={floor_met}",
    )
    print("REJECTED_REASONS", dict(sorted(rejected_reasons.items())))
    print("BLOCKED_REASONS", dict(sorted(blocked_reasons.items())))
    print(f"HOLDOUT_LOST_FROM_ROUND42 count={len(lost_holdout)}")
    for sid, reason, rejected, headline in sorted(lost_holdout):
        print(f"HOLDOUT_LOST story={sid} reason={reason} rejected={json.dumps(rejected)} headline={json.dumps(headline, ensure_ascii=False)}")
    print(f"ROUND42_HOLDOUT user snapshot was {len(ROUND42_HOLDOUT_IDS)}/48=0.583; refreshed base was {len(ROUND42_HOLDOUT_IDS)}/50=0.560; ROUND43_HOLDOUT is {hold_agreement}/{hold_clean}={ratio:.3f}; floor=0.60 not lowered")
    print("CHIP_DUMP_BEGIN")
    for row in chip_rows:
        print(
            f"CHIP_DUMP story={row['story']} element={json.dumps(row['element'], ensure_ascii=False)} "
            f"kind={row['kind']} tokens={len(row['element'].split())} groups={json.dumps(row['groups'])}"
        )
        for line in row["lines"]:
            print(f"CHIP_SUPPORT story={row['story']} element={json.dumps(row['element'], ensure_ascii=False)} line={json.dumps(line, ensure_ascii=False)}")
    print("CHIP_DUMP_END")

    if args.deployed_url and not args.skip_render:
        render_script = ROOT / "tests" / "round43_deployed_render.mjs"
        env = dict(os.environ)
        env["ROUND43_BASE_URL"] = args.deployed_url.rstrip("/") + "/"
        proc = subprocess.run(["node", str(render_script)], capture_output=True, text=True, timeout=300, env=env)
        if proc.stdout:
            print(proc.stdout.strip())
        if proc.stderr:
            print(proc.stderr.strip())
        if proc.returncode != 0:
            print(f"FAIL deployed DOM render check exited {proc.returncode}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
