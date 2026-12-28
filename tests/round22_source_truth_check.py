#!/usr/bin/env python3
"""Round 22 source-truth gate: body-agreement state words and six audit cases."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
CASES = ROOT / "tests" / "round22_source_truth.json"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r22_truth", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def main() -> int:
    c = load_collector()
    cases = json.loads(CASES.read_text(encoding="utf-8")).get("cases") or []
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        stories.extend(json.loads((DATA / shard["file"]).read_text(encoding="utf-8")).get("stories") or [])
    by_id = {str(s.get("id")): s for s in stories}
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    check("source-truth file has the six audit cases", len(cases) == 6, str(len(cases)))
    for case in cases:
        cid = case["card_id"]
        story = by_id.get(cid) or {}
        pattern = case["must_not_contain"]
        lines = []
        if case["line_type"] == "shared_fact":
            lines = [str(f) for f in (story.get("sharedFacts") or []) if str(f).strip()]
        else:
            detail = story.get("detail")
            if isinstance(detail, dict) and str(detail.get("text") or "").strip():
                lines = [str(detail["text"])]
        if cid == "s_ccdcf9524509" and not story:
            # Round 25 split this weak merge into two single-outlet stories.
            check("split NDIS case is no longer one card", "s_ccdcf9524509" not in by_id)
            continue
        check("case card exists " + cid, bool(story))
        check("no forbidden source-truth pattern " + cid,
              all(not re.search(pattern, line, re.I) for line in lines),
              f"pattern={pattern!r} lines={lines}")
        # The state rule must reject the audited bad wording and accept the shipped
        # replacement lines on the live card.
        evidence = c._round22_evidence_text(story.get("outlets") or [], str(story.get("headline") or ""))
        pub = str(story.get("published") or "")
        bad_synthetic = {
            "s_a7e4be438ebe": "A separate breach after hackers stole credit card details from shoppers.",
            "s_85c49d0c5536": "A father is missing, feared dead after a kayaking trip.",
            "s_765100dc1ab3": "An elderly woman and a man died after they were pulled from a burning home.",
            "s_286b549b59f3": "Ukraine’s Christmas ballet will premiere in Kyiv this week.",
            "s_1b436cd0771b": "One Nation sinks Jess Wilson’s bail bill on Christmas Eve.",
            "s_ccdcf9524509": "Mum’s fear as NDIS halves her daughter’s care hours.",
        }[cid]
        headline = str(story.get("headline") or "")
        bad_rejected = (not c._round22_source_truth_ok(bad_synthetic, evidence, pub, headline, case["line_type"])) or (not c._round22_detail_topic_ok(bad_synthetic, headline))
        check("source/topic gate rejects audited bad wording " + cid, bad_rejected, bad_synthetic)
        check("state gate accepts shipped live lines " + cid,
              all(c._round22_source_truth_ok(line, evidence, pub, str(story.get("headline") or ""), case["line_type"]) for line in lines),
              str(lines))

    weak_cases = [
        ("s_3699eba6bffd", "The frightening weakness that threatens to detonate."),
        ("s_7868f877844e", "Aaron Hardie says Perth Scorchers are ready to unleash against Melbourne Stars."),
        ("s_784d616d4cd2", "Liverpool became the latest to depart East Yorkshire without a Premier League victory."),
        ("s_ccdcf9524509", "Mum’s fear as NDIS halves her daughter’s care hours."),
    ]
    for cid, bad in weak_cases:
        story = by_id.get(cid) or {}
        headline = str(story.get("headline") or "")
        check("weak detail rejected " + cid,
              (not c._round21_display_ok(bad, headline, [])) or (not c._round22_detail_topic_ok(bad, headline)), bad)
    check("Supré rewritten with may have stolen",
          any("may have stolen" in f.lower() for f in ((by_id.get("s_a7e4be438ebe") or {}).get("sharedFacts") or [])),
          str((by_id.get("s_a7e4be438ebe") or {}).get("sharedFacts")))
    # Body-agreement unit checks for the listed state words.
    synthetics = [
        ("A father is missing, feared dead after kayaking.", "Police: the man has died; divers located a body.", "missing vs dead"),
        ("Hackers stole credit card details.", "Retailer says hackers may have stolen card details.", "stole vs may have stolen"),
        ("The ballet will premiere next week.", "The performance went on as planned.", "will vs past event"),
        ("The event ran on Sunday.", "The event will run on Sunday.", "ran vs will run"),
        ("The woman died after they were pulled from the home.", "The woman died in the home; only the man was pulled out.", "both pulled vs one"),
        ("One Nation sinks the bail bill.", "Debate on the bill delayed until February.", "sinks vs delayed"),
    ]
    for fact, evidence, label in synthetics:
        check("body agreement rejects " + label,
              not c._round22_source_truth_ok(fact, evidence, "2026-12-27T00:00:00Z", "", "fact"), fact)

    quality = index.get("quality") or {}
    bucket_keys = ["storiesWithTwoSharedDetails", "storiesWithOneSharedPlusOutletDetail", "storiesWithOneSharedDetailOnly", "storiesWithNoSharedDetail"]
    check("quality exposes the fourth one-shared-only bucket", isinstance(quality.get("storiesWithOneSharedDetailOnly"), int), str(quality.get("storiesWithOneSharedDetailOnly")))
    check("four quality buckets sum to cleanMultiOutletCards", sum(int(quality.get(k) or 0) for k in bucket_keys) == int(quality.get("cleanMultiOutletCards") or 0), str({k: quality.get(k) for k in bucket_keys}))
    collector_src = (ROOT / "collector" / "collect.py").read_text(encoding="utf-8")
    check("build asserts buckets sum to cleanMultiOutletCards", "assert bucket_total == len(multi_outlet_cards)" in collector_src)
    hand = json.loads((ROOT / "tests" / "round22_hand_check.json").read_text(encoding="utf-8"))
    hand_cards = hand.get("cards") or []
    allowed_verdicts = {"two real details", "one plus outlet detail", "one only", "none"}
    check("round22 hand-check has all 100 cards", len(hand_cards) == 100 and len({str(c.get("id")) for c in hand_cards}) == 100, str(len(hand_cards)))
    check("round22 hand-check has verdict and reason for every card",
          all(c.get("verdict") in allowed_verdicts and str(c.get("reason") or "").strip() for c in hand_cards),
          str([c.get("id") for c in hand_cards if c.get("verdict") not in allowed_verdicts or not str(c.get("reason") or "").strip()][:5]))
    if failures:
        print(f"Round 22 source-truth gate FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:40]:
            print(" -", item)
        return 1
    print(f"Round 22 source-truth gate PASS: {checks} checks; {len(cases)} audit cases; body-agreement state rules active; four buckets sum to {quality.get('cleanMultiOutletCards')}; hand-check 100 cards")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
