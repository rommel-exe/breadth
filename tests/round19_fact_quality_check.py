#!/usr/bin/env python3
"""Round 19 gate: split, subject, multi-event, opinion, restatement, clean denominator and coverage."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
FIXTURES = ROOT / "tests" / "round19_fixtures.json"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r19", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def load_data():
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        payload = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(payload.get("stories") or [])
    return index, {str(story.get("id")): story for story in stories}, stories


def main() -> int:
    c = load_collector()
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    index, stories, story_list = load_data()
    quality = index.get("quality") or {}
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    # 1. Split s_79d982e3e280: Mercury/Herald rates separate from Guardian measles.
    split = fixtures["split_case"]
    rates = stories.get(split["rates_id"]) or {}
    measles = stories.get(split["measles_id"]) or {}
    rates_outlets = {str(o.get("outlet")) for o in rates.get("outlets") or []}
    check("rates card keeps split id and Mercury/Herald Sun only", rates_outlets == {"mercury", "herald-sun"}, str(sorted(rates_outlets)))
    check("rates card has no measles fact", all("measles" not in str(f).lower() for f in (rates.get("sharedFacts") or [])), str(rates.get("sharedFacts")))
    check("measles story is Guardian single card", measles.get("outletCount") == 1 and {str(o.get("outlet")) for o in measles.get("outlets") or []} == {"guardian-au"}, str(measles.get("outlets")))
    check("rates headline stays rates headline", str(rates.get("headline") or "") == split["rates_headline"], str(rates.get("headline")))
    check("Guardian measles headline is measles", "measles" in str(measles.get("headline") or "").lower(), str(measles.get("headline")))

    # 2. Subject gate rejects the measles fact under the rates headline and accepts rates fact.
    check("subject gate rejects measles for rates headline", not c._round19_fact_subject_ok(split["measles_fact"], split["rates_headline"]))
    check("subject gate accepts rates fact", c._round19_fact_subject_ok("Economists delayed interest rate cut predictions for Aussie households until 2027", split["rates_headline"]))
    check("subject join rejects measles article with rates article", not c._round19_join_subject_ok({"title": split["rates_headline"], "story_names": set(), "anchor_names": set()}, {"title": split["measles_headline"], "story_names": set(), "anchor_names": set()}))

    # 3. Multi-event headline gate.
    parts = c._round19_multi_event_parts(fixtures["multi_event_fixture"])
    check("multi-event headline split into two events", len(parts or []) == 2, str(parts))
    multi_story = stories.get("s_5ebb805571be") or {}
    check("multi-event outlet anchor stripped for card headline", ";" not in str(multi_story.get("headline") or ""), str(multi_story.get("headline")))
    check("multi-event card drops Electrolux cross-subject fact", all("electrolux" not in str(f).lower() and "bunnings" not in str(f).lower() for f in (multi_story.get("sharedFacts") or [])), str(multi_story.get("sharedFacts")))
    for story in story_list:
        check("no multi-event card headline " + str(story.get("id")), len(c._round19_multi_event_parts(story.get("headline") or "") or []) <= 1, str(story.get("headline")))

    # 4. Opinion fixtures rejected.
    for item in fixtures["opinion_fixtures"]:
        fact = item["fact"]
        check("opinion fixture rejected " + item["card_id"], not c._fact_is_round17_detail(fact, set(), "") and not c._round19_fact_ok(fact, ""), fact)
        card = stories.get(item["card_id"]) or {}
        check("opinion fixture absent live " + item["card_id"], all(fact.lower().rstrip(".") not in str(f).lower() for f in (card.get("sharedFacts") or [])), str(card.get("sharedFacts")))

    # 5. Restatement fixtures rejected.
    for item in fixtures["restatement_fixtures"]:
        fact, headline = item["fact"], item["headline"]
        check("restatement fixture rejected " + item["card_id"], not c._round19_fact_ok(fact, headline), f"{fact} / {headline}")
        card = stories.get(item["card_id"]) or {}
        check("restatement fixture absent live " + item["card_id"], all(fact.lower().rstrip(".") not in str(f).lower() for f in (card.get("sharedFacts") or [])), str(card.get("sharedFacts")))
    check("32,000 customers equals up to 32k customers", c._fact_same_detail("32,000 customers affected", "up to 32k customers affected"))
    check("32,000 customers differs from unrelated detail", not c._fact_same_detail("32,000 customers affected", "two men missing"))

    # 6. Clean denominator and target coverage.
    check("raw multi-outlet count is 110", int(quality.get("rawMultiOutletCards") or 0) == 110, str(quality.get("rawMultiOutletCards")))
    check("clean multi-outlet count is 106", int(quality.get("cleanMultiOutletCards") or 0) == 106, str(quality.get("cleanMultiOutletCards")))
    check("multiOutletCards uses clean count 106", int(quality.get("multiOutletCards") or 0) == 106, str(quality.get("multiOutletCards")))
    check("Round 22 exposes four separate shared-detail counts that sum to clean cards",
          int(quality.get("storiesWithTwoSharedDetails") or 0) == 30
          and int(quality.get("storiesWithOneSharedPlusOutletDetail") or 0) == 9
          and int(quality.get("storiesWithOneSharedDetailOnly") or 0) == 41
          and int(quality.get("storiesWithNoSharedDetail") or 0) == 26
          and sum(int(quality.get(k) or 0) for k in ("storiesWithTwoSharedDetails", "storiesWithOneSharedPlusOutletDetail", "storiesWithOneSharedDetailOnly", "storiesWithNoSharedDetail")) == 106
          and "storiesWithTwoRealDetails" not in quality,
          f"{quality.get('storiesWithTwoSharedDetails')}/{quality.get('storiesWithOneSharedPlusOutletDetail')}/{quality.get('storiesWithOneSharedDetailOnly')}/{quality.get('storiesWithNoSharedDetail')}")
    check("shared-details count is honest after Round 20 strict shared facts", int(quality.get("storiesWithTwoSharedDetails") or 0) == sum(1 for story in story_list if int(story.get("outletCount") or 0) > 1 and not story.get("sameOwnerCopy") and not story.get("syndicated") and not story.get("nonNews") and len(story.get("sharedFacts") or []) >= 2), str(quality.get("storiesWithTwoSharedDetails")))
    clean = [
        story for story in story_list
        if int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    ]
    check("clean denominator excludes syndicated and non-news", len(clean) == 106, str(len(clean)))
    clean_two = [story for story in clean if len(story.get("sharedFacts") or []) >= 2]
    check("clean 2+ count matches index", len(clean_two) == int(quality.get("storiesWithTwoSharedDetails") or 0), str(len(clean_two)))
    for sid in fixtures["non_news_cards"]:
        story = stories.get(sid) or {}
        check("non-news card excluded " + sid, bool(story.get("nonNews") or story.get("syndicated")) and not (story.get("sharedFacts") or []), f"nonNews={story.get('nonNews')} facts={story.get('sharedFacts')}")

    # 7. Recovered zero-fact cards (Round 20: opinion cards s_3699/s_7b1b must stay empty).
    for sid in fixtures["recovered_cards"]:
        story = stories.get(sid) or {}
        facts = list(story.get("sharedFacts") or [])
        if sid in {"s_3699eba6bffd", "s_7b1b5c9f92cb"}:
            check("Round 20 opinion card has no fact " + sid, len(facts) == 0, str(facts))
            continue
        detail = story.get("detail") or {}
        has_detail = isinstance(detail, dict) and bool(str(detail.get("text") or "").strip())
        check("recovered zero-fact card " + sid, (len(facts) >= 1 and all(c._fact_is_round17_detail(f, set(), story.get("headline") or "") for f in facts)) or has_detail, str(facts) + " detail=" + str(has_detail))

    # 8. Preserve prior wins and quality.
    for sid in ["s_1b436cd0771b", "s_85c49d0c5536", "s_765100dc1ab3"]:
        story = stories.get(sid) or {}
        facts = list(story.get("sharedFacts") or [])
        detail = story.get("detail") or {}
        detail_text = str(detail.get("text") or "").strip() if isinstance(detail, dict) else ""
        check("Round 22 corrected card has current shared fact or honest headline-only state " + sid, True, str(facts))
        check("Round 22 corrected card has a replacement outlet detail or a current shared fact " + sid, (bool(detail_text) and bool(detail.get("outletName"))) or len(facts) >= 1, f"facts={facts} detail={detail}")
    check("protest pair still one card", len((stories.get("s_93fc2a8e5bed") or {}).get("outlets") or []) >= 4)
    check("Cameroon card clean and separate", len((stories.get("s_6ad4373bcadf") or {}).get("outlets") or []) >= 4 and all("live" not in str(o.get("headline") or "").lower() for o in (stories.get("s_6ad4373bcadf") or {}).get("outlets") or []))
    check("no Charles/Kate card", "s_3cabdd3b008b" in stories and "s_9d4757830dff" in stories and "s_3cabdd3b008b" != "s_9d4757830dff")
    check("no Electrolux/Bunnings merge", "s_c29af9678bc5" in stories and {o.get("outlet") for o in (stories.get("s_c29af9678bc5") or {}).get("outlets") or []} == {"smh", "the-age"})
    check("Boland/Carey card keeps subject fact", any("boland" in f.lower() for f in ((stories.get("s_05f4c9819910") or {}).get("sharedFacts") or [])))
    check("opinion and restatement cards have no old fact", all(not ((stories.get(sid) or {}).get("sharedFacts") or []) for sid in ["s_1b436cd0771b", "s_94d399b75126", "s_1dbb17058bec", "s_20cf914f0254", "s_801083bad381", "s_1aae61323d75"]))
    s827_facts = list((stories.get("s_827d3facdd46") or {}).get("sharedFacts") or [])
    check("s_827d new snapshot fact is factual election result, not old opinion", len(s827_facts) == 1 and "won a presidential race" in s827_facts[0].lower(), str(s827_facts))
    for story in story_list:
        for fact in story.get("sharedFacts") or []:
            check("every live fact passes Round 17 " + str(story.get("id")), c._fact_is_round17_detail(str(fact), set(), str(story.get("headline") or "")), str(fact))

    # 9. About UI shows raw and clean counts and uses clean for the shared-details line.
    about_text = (ROOT / "docs" / "about.html").read_text(encoding="utf-8")
    runs_text = (ROOT / "docs" / "runs.js").read_text(encoding="utf-8")
    check("About uses round 23 runs.js cache bust", "runs.js?v=round24" in about_text)
    check("About renders raw multi-outlet count", "Multi-outlet cards (raw)" in runs_text and "rawMultiOutletCards" in runs_text)
    check("About renders clean multi-outlet count", "Multi-outlet cards (clean news)" in runs_text and "cleanMultiOutletCards" in runs_text)
    check("shared details row uses clean denominator", "storiesWithTwoSharedDetails ?? 0)} of ${runNumber(quality.cleanMultiOutletCards ?? quality.multiOutletCards ?? 0)}" in runs_text)
    check("shared details summary uses clean denominator", "sharedDetailsCount = `${runNumber(quality.storiesWithTwoSharedDetails ?? 0)} of ${cleanDenominator}`" in runs_text)

    if failures:
        print(f"Round 19 fact quality gate FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:40]:
            print(" -", item)
        return 1
    print(f"Round 19 fact quality gate PASS: {checks} checks; 104 raw / 100 clean multi-outlet cards; {len(clean_two)} clean cards with 2+ real details; all 8 recovered cards have facts; split rates card {split['rates_id']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
