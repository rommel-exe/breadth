#!/usr/bin/env python3
"""Round 29 report coverage gate: single-report cards are marked and excluded; half-support rule."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
SINGLE_REPORT_IDS = {
    "s_5e158844732e", "s_b57a694da169", "s_51656d7cceec", "s_eaec47d61848",
    "s_6ba08a87c029", "s_547f1b46308c", "s_b9e7d1d5ec2e", "s_b617c45e9bb0",
    "s_974cec562884", "s_ff9ac612860c", "s_8a5e55ced23e", "s_784d616d4cd2",
    "s_801083bad381", "s_b49e7a01c1e5",
}


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_r29_coverage", ROOT / "collector" / "collect.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    c = load_collector()
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories: list[dict] = []
    for shard in index.get("shards", []):
        stories.extend(json.loads((DATA / shard["file"]).read_text(encoding="utf-8")).get("stories") or [])
    quality = index.get("quality") or {}
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    sources_js = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
    runs_js = (ROOT / "docs" / "runs.js").read_text(encoding="utf-8")
    check("About uses singleReportCards field", "singleReportCards" in runs_js or "singleReportStories" in runs_js)
    check("card UI marks single-report cards", "singleReport" in sources_js and "excluded from multi-outlet coverage" in sources_js)
    clean_eligible = [
        s for s in stories
        if int(s.get("outletCount") or 0) > 1
        and not s.get("sameOwnerCopy")
        and not s.get("syndicated")
        and not s.get("nonNews")
    ]
    two_plus_reports = [s for s in clean_eligible if c._round28_copy_count(s) >= 2]
    single_cards = [s for s in stories if int(s.get("outletCount") or 0) > 1
                    and c._round28_copy_count(s) < 2
                    and not s.get("sameOwnerCopy") and not s.get("syndicated")]
    check(
        "build assert: clean count equals cards with 2+ distinct reports",
        int(quality.get("cleanMultiOutletCards") or 0) == len(two_plus_reports),
        f"index={quality.get('cleanMultiOutletCards')} cards={len(two_plus_reports)}",
    )
    raw_eligible = [
        s for s in stories
        if int(s.get("outletCount") or 0) > 1
        and not s.get("sameOwnerCopy")
        and c._round28_copy_count(s) >= 2
    ]
    check(
        "raw multi-outlet count excludes single-report cards",
        int(quality.get("rawMultiOutletCards") or 0) == len(raw_eligible),
        f"raw={quality.get('rawMultiOutletCards')} cards={len(raw_eligible)}",
    )
    check("About singleReportCards matches excluded cards", int(quality.get("singleReportCards") or 0) == len(single_cards), f"{quality.get('singleReportCards')} != {len(single_cards)}")
    for story in clean_eligible:
        sid = str(story.get("id"))
        expected = c._round28_copy_count(story) < 2
        check("singleReport flag marked " + sid, bool(story.get("singleReport")) == expected, f"singleReport={story.get('singleReport')} copyCount={story.get('copyCount')}")
        if expected:
            check("single-report card carries no shared fact " + sid, not (story.get("sharedFacts") or []), str(story.get("sharedFacts")))
    for sid in sorted(SINGLE_REPORT_IDS):
        story = next((s for s in stories if s.get("id") == sid), None)
        if story is not None:
            check("audited single-report card marked " + sid, bool(story.get("singleReport")) and int(story.get("copyCount") or 0) < 2, f"copyCount={story.get('copyCount')} singleReport={story.get('singleReport')}")
    # Half-support rule for every displayed fact.
    for story in clean_eligible:
        sid = str(story.get("id"))
        copy_count = c._round28_copy_count(story)
        support_by_fact = {str(row.get("fact")): row for row in (story.get("sharedFactSupport") or []) if isinstance(row, dict)}
        for fact in story.get("sharedFacts") or []:
            reports = c._round28_fact_report_count(str(fact), story.get("outlets") or [])
            check("fact has at least half report support " + sid, reports >= 2 and reports * 2 >= copy_count, f"{reports} of {copy_count}: {fact}")
            row = support_by_fact.get(str(fact)) or {}
            check("support row matches reports " + sid, int(row.get("reports") or row.get("outlets") or 0) == reports, f"{row} vs {reports}")
    # Current clean cards target: 2+ genuinely different details.
    two_details = 0
    for story in two_plus_reports:
        audit = c._round21_card_audit(story)
        if len(audit.get("shared") or []) >= 2:
            two_details += 1
    check("round 35 record: at least one clean card has two shared details (40 target remains open)", two_details >= 1, f"only {two_details} of {len(two_plus_reports)}")
    check("round 35 record: index matches computed two-detail count", int(quality.get("storiesWithTwoSharedDetails") or 0) == two_details, f"index={quality.get('storiesWithTwoSharedDetails')} computed={two_details}")
    if failures:
        print(f"Round 29 report coverage gate FAILED ({len(failures)} failures):")
        for failure in failures[:30]:
            print(" -", failure)
        return 1
    print(
        f"Round 29 report coverage gate PASS: {checks} checks; clean cards with 2+ reports={len(two_plus_reports)}, "
        f"single-report cards excluded={len(single_cards)}, two shared details={two_details}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
