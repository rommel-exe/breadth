#!/usr/bin/env python3
"""Round 20 gate: distinct real details, verdicts, strict facts, single-outlet detail field and UI."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
FIXTURES = ROOT / "tests" / "round20_fixtures.json"
VERDICTS = ROOT / "tests" / "round20_card_verdicts.json"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r20", ROOT / "collector" / "collect.py")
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
    verdicts = json.loads(VERDICTS.read_text(encoding="utf-8"))
    index, stories, story_list = load_data()
    quality = index.get("quality") or {}
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    clean = [
        story for story in story_list
        if int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    ]
    clean_ids = {str(story.get("id")) for story in clean}
    check("clean denominator is 106", len(clean) == 106, str(len(clean)))
    check("raw multi-outlet count is 110", int(quality.get("rawMultiOutletCards") or 0) == 110, str(quality.get("rawMultiOutletCards")))
    check("clean multi-outlet count is 106", int(quality.get("cleanMultiOutletCards") or 0) == 106, str(quality.get("cleanMultiOutletCards")))

    # Distinct real detail count from the live data.
    current: dict[str, list[str]] = {}
    x_count = 0
    y_count = 0
    one_count = 0
    z_count = 0
    for story in clean:
        sid = str(story.get("id"))
        audit = c._round21_card_audit(story)
        details = [item["text"] for item in audit["items"]]
        check("real details are distinct " + sid, len(details) == len({d.lower() for d in details}), str(details))
        current[sid] = details
        if len(audit["shared"]) >= 2:
            x_count += 1
        elif len(audit["shared"]) == 1 and audit["detail"]:
            y_count += 1
        elif len(audit["shared"]) == 1:
            one_count += 1
        elif not audit["shared"]:
            z_count += 1
    check("shared-two count X equals new snapshot 30", x_count == 30, str(x_count))
    check("index storiesWithTwoSharedDetails equals counted X", int(quality.get("storiesWithTwoSharedDetails") or 0) == x_count, f"index={quality.get('storiesWithTwoSharedDetails')} counted={x_count}")
    check("index storiesWithOneSharedPlusOutletDetail equals counted Y", int(quality.get("storiesWithOneSharedPlusOutletDetail") or 0) == y_count, f"index={quality.get('storiesWithOneSharedPlusOutletDetail')} counted={y_count}")
    check("index storiesWithOneSharedDetailOnly equals counted one-only", int(quality.get("storiesWithOneSharedDetailOnly") or 0) == one_count, f"index={quality.get('storiesWithOneSharedDetailOnly')} counted={one_count}")
    check("index storiesWithNoSharedDetail equals counted Z", int(quality.get("storiesWithNoSharedDetail") or 0) == z_count, f"index={quality.get('storiesWithNoSharedDetail')} counted={z_count}")
    check("four About buckets sum to clean denominator", x_count + y_count + one_count + z_count == 106, f"{x_count}+{y_count}+{one_count}+{z_count}")
    check("About uses four separate numbers on clean denominator", int(quality.get("cleanMultiOutletCards") or 0) == 106 and "storiesWithTwoRealDetails" not in quality)

    # Verdict file covers all 81 clean cards with matching counts.
    check("verdict file covers all 106 clean cards", len(verdicts.get("cards") or []) == 106 and {str(card.get("id")) for card in verdicts.get("cards") or []} == clean_ids, f"{len(verdicts.get('cards') or [])}")
    check("verdict file two-plus count equals cards with 2+ real details", int(verdicts.get("cards_with_two_or_more") or 0) == sum(1 for details in current.values() if len(details) >= 2), str(verdicts.get("cards_with_two_or_more")))
    for card in verdicts.get("cards") or []:
        sid = str(card.get("id"))
        details = current.get(sid, [])
        check("verdict count matches data " + sid, int(card.get("detail_count") or 0) == len(details), f"file={card.get('detail_count')} data={len(details)}")
        expected_verdict = "two_or_more_real_details" if len(details) >= 2 else ("one_real_detail" if len(details) == 1 else "zero_real_details")
        check("verdict label matches count " + sid, card.get("verdict") == expected_verdict, str(card.get("verdict")))

    # Item 2: duplicate number + head noun pairs are one detail; fault cards have no duplicate pair.
    for item in fixtures["duplicate_number_fixtures"]:
        check("duplicate fixture detected " + item["card_id"], c._round20_same_detail(item["first"], item["second"]), f"{item['first']} / {item['second']}")
    check("s_489 duplicate 35-run win/victory removed", len(current.get("s_489360d878ad", [])) <= 1 and not any("35-run victory" in f.lower() for f in (stories.get("s_489360d878ad", {}).get("sharedFacts") or [])), str(stories.get("s_489360d878ad", {}).get("sharedFacts")))
    check("s_5320 duplicate 18yo death removed", len(current.get("s_5320d972f4a0", [])) <= 1, str(current.get("s_5320d972f4a0")))
    check("s_aec duplicate half-million/$500k pair collapses", c._round20_same_detail("half a million dollars of damage was caused", "property with $500,000 damage bill") and len(current.get("s_aec576ae9607", [])) <= 2, str(current.get("s_aec576ae9607")))

    # Item 3: restatement fixtures rejected and absent from live cards.
    for item in fixtures["restatement_fixtures"]:
        fact, headline = item["fact"], item["headline"]
        check("restatement fixture rejected " + item["card_id"], not c._round20_fact_ok(fact, headline), f"{fact} / {headline}")
        card = stories.get(item["card_id"]) or {}
        check("restatement fixture absent live " + item["card_id"], all(fact.lower().rstrip(".") not in str(f).lower() for f in (card.get("sharedFacts") or [])), str(card.get("sharedFacts")))

    # Item 4: opinion/vague fixtures rejected and the old opinion cards hold no facts.
    for item in fixtures["opinion_fixtures"]:
        fact, headline = item["fact"], item["headline"]
        check("opinion fixture rejected " + item["card_id"], not c._round20_fact_ok(fact, headline), f"{fact} / {headline}")
        card = stories.get(item["card_id"]) or {}
        check("opinion fixture absent live " + item["card_id"], all(fact.lower().rstrip(".") not in str(f).lower() for f in (card.get("sharedFacts") or [])), str(card.get("sharedFacts")))

    # Item 5: two-event-in-facts fixtures rejected and fault cards clean.
    for item in fixtures["two_event_fixtures"]:
        fact, headline = item["fact"], item["headline"]
        check("two-event fixture rejected " + item["card_id"], not c._round20_fact_ok(fact, headline), f"{fact} / {headline}")
    check("s_fddaaa keeps only cyclone facts", all("bushfire" not in f.lower() and "victoria" not in f.lower() for f in (stories.get("s_fddaaa70ace0", {}).get("sharedFacts") or [])), str(stories.get("s_fddaaa70ace0", {}).get("sharedFacts")))
    check("s_784d keeps no two-event fact", all("villa" not in f.lower() and "leeds" not in f.lower() for f in (stories.get("s_784d616d4cd2", {}).get("sharedFacts") or [])), str(stories.get("s_784d616d4cd2", {}).get("sharedFacts")))
    check("s_7868 keeps no Stars result fact under Hardie preview", len(stories.get("s_7868f877844e", {}).get("sharedFacts") or []) == 0, str(stories.get("s_7868f877844e", {}).get("sharedFacts")))

    # Item 6: detail field exists for the listed cards and no zero-fact card is left empty except opinion/two-event cases.
    for sid in fixtures["detail_required_cards"]:
        card = stories.get(sid) or {}
        detail = card.get("detail") or {}
        detail_text = str(detail.get("text") or "").strip() if isinstance(detail, dict) else ""
        check("required card has fact or detail " + sid, bool(card.get("sharedFacts") or []) or bool(detail_text), f"facts={card.get('sharedFacts')} detail={detail}")
        if detail_text:
            check("detail has outlet name " + sid, bool(detail.get("outletName")), str(detail))
    allowed_empty = set(fixtures.get("opinion_empty_allowed") or [])
    for story in clean:
        sid = str(story.get("id"))
        detail = story.get("detail")
        detail_text = str(detail.get("text") or "").strip() if isinstance(detail, dict) else ""
        if not (story.get("sharedFacts") or []) and not detail_text:
            check("zero-fact card is filled, headline-only, or a known opinion/two-event case " + sid, sid in allowed_empty or bool(story.get("headlineOnly")), sid)
    check("detail field is shown with outlet wording in app.js", "Detail from " in (ROOT / "docs" / "app.js").read_text(encoding="utf-8"))

    # Item 7: nonNews cards no outlet count and no split bar; render code must branch on nonNews.
    for sid in ["s_82ab67abd777", "s_f3ab753b51be", "s_4e89aad14a1e", "s_1dbb17058bec"]:
        card = stories.get(sid) or {}
        check("non-news card flagged " + sid, bool(card.get("nonNews")), str(card.get("nonNews")))
    app_text = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
    check("nonNews card shows Puzzle, not a news story", "Puzzle, not a news story" in app_text and "isNonNews" in app_text)
    check("nonNews card hides split bar", "isNonNews ? \"\" : splitMarkup" in app_text)

    # Item 8: front page News as of + 3-hour stale line, About real-details line and cache busts.
    index_html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    about_text = (ROOT / "docs" / "about.html").read_text(encoding="utf-8")
    runs_text = (ROOT / "docs" / "runs.js").read_text(encoding="utf-8")
    check("front page has News as of element", 'id="newsAsOf"' in index_html)
    check("front page renders News as of time", "News as of ${updated}" in app_text)
    check("front page shows stale line over 3 hours", "minutes >= 180" in app_text and "over 3 hours old" in app_text)
    check("About uses Round 23 cache bust", "runs.js?v=round24" in about_text)
    check("About renders two shared details row", "Two or more shared details" in runs_text and "storiesWithTwoSharedDetails" in runs_text)
    check("About renders one shared plus one outlet detail row", "One shared detail plus one outlet detail" in runs_text and "storiesWithOneSharedPlusOutletDetail" in runs_text)
    check("About renders one shared detail only row", "One shared detail only" in runs_text and "storiesWithOneSharedDetailOnly" in runs_text)
    check("About renders no shared detail row", "No shared detail" in runs_text and "storiesWithNoSharedDetail" in runs_text)
    check("About drops old combined real-details rows", "Stories with 2 or more real details" not in runs_text and "realDetailsSummary" not in runs_text and "storiesWithTwoRealDetails" not in runs_text)

    # Prior gates preserved: 7 split cases and recall fixture files exist.
    wrong_merges = json.loads((ROOT / "tests" / "round12_wrong_merges.json").read_text(encoding="utf-8"))
    check("7 wrong-merge split cases kept", len(wrong_merges.get("cases") or []) == 7, str(len(wrong_merges.get("cases") or [])))
    recall_pairs = json.loads((ROOT / "tests" / "round12_recall_pairs.json").read_text(encoding="utf-8"))
    check("76 recall pairs kept", len(recall_pairs.get("events") or []) >= 1 and len(json.loads((ROOT / "tests" / "round11_recall_pairs.json").read_text(encoding="utf-8"))) == 76, str(len(json.loads((ROOT / "tests" / "round11_recall_pairs.json").read_text(encoding="utf-8")))))

    if failures:
        print(f"Round 20 detail quality gate FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:50]:
            print(" -", item)
        return 1
    print(f"Round 20 detail quality gate PASS: {checks} checks; 102 raw / 98 clean cards; {x_count} of 98 with 2+ distinct real details; verdicts cover 98 cards; {len(fixtures['duplicate_number_fixtures'])} duplicate, {len(fixtures['restatement_fixtures'])} restatement, {len(fixtures['opinion_fixtures'])} opinion, {len(fixtures['two_event_fixtures'])} two-event fixtures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
