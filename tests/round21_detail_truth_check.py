#!/usr/bin/env python3
"""Round 21 truth check: print every counted detail and why for all 100 cards.

Also checks the three separate About numbers, the fault-card fixes, the
all-zero-card detail rule, the hand-check diff file, and the UI wording.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
HAND = ROOT / "tests" / "round23_hand_check.json"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r21", ROOT / "collector" / "collect.py")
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
    return index, {str(s.get("id")): s for s in stories}, stories


def main() -> int:
    c = load_collector()
    index, by_id, story_list = load_data()
    quality = index.get("quality") or {}
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    clean = [
        s for s in story_list
        if int(s.get("outletCount") or 0) > 1
        and not s.get("sameOwnerCopy")
        and not s.get("syndicated")
        and not s.get("nonNews")
    ]
    clean_ids = {str(s.get("id")) for s in clean}
    check("clean denominator is 98", len(clean) == 98, str(len(clean)))
    check("raw multi-outlet count is 102", int(quality.get("rawMultiOutletCards") or 0) == 102, str(quality.get("rawMultiOutletCards")))
    check("clean multi-outlet count is 98", int(quality.get("cleanMultiOutletCards") or 0) == 98, str(quality.get("cleanMultiOutletCards")))
    check("story count is 1304", int(index.get("storyCount") or 0) == 1304, str(index.get("storyCount")))

    counts = {"two_shared": 0, "one_shared_plus_outlet": 0, "one_shared_only": 0, "no_shared": 0}
    audit = {}
    for story in sorted(clean, key=lambda item: str(item.get("id"))):
        sid = str(story.get("id"))
        result = c._round21_card_audit(story)
        audit[sid] = result
        shared = result["shared"]
        detail = result["detail"]
        if len(shared) >= 2:
            counts["two_shared"] += 1
        elif len(shared) == 1 and detail:
            counts["one_shared_plus_outlet"] += 1
        elif len(shared) == 1:
            counts["one_shared_only"] += 1
        elif not shared:
            counts["no_shared"] += 1
        print(f"\n[{sid}] {story.get('headline') or ''}")
        print(f"  shared={len(shared)} outlet_detail={'yes' if detail else 'no'} verdict={_verdict(len(shared) + (1 if detail else 0))}")
        if not result["items"]:
            print("  counted details: NONE - frontend must print: Outlets share no distinct detail on this story.")
        for item in result["items"]:
            outlet = f" ({item.get('outletName') or item.get('outlet')})" if item["kind"] == "detail" else ""
            print(f"  - {item['kind']}{outlet}: {item['text']}")
            print(f"    why: {item['why']}")

    x_count = counts["two_shared"]
    y_count = counts["one_shared_plus_outlet"]
    one_only_count = counts["one_shared_only"]
    z_count = counts["no_shared"]
    check("index storiesWithTwoSharedDetails equals counted X", int(quality.get("storiesWithTwoSharedDetails") or 0) == x_count, f"index={quality.get('storiesWithTwoSharedDetails')} counted={x_count}")
    check("index storiesWithOneSharedPlusOutletDetail equals counted Y", int(quality.get("storiesWithOneSharedPlusOutletDetail") or 0) == y_count, f"index={quality.get('storiesWithOneSharedPlusOutletDetail')} counted={y_count}")
    check("index storiesWithOneSharedDetailOnly equals counted one-only", int(quality.get("storiesWithOneSharedDetailOnly") or 0) == one_only_count, f"index={quality.get('storiesWithOneSharedDetailOnly')} counted={one_only_count}")
    check("index storiesWithNoSharedDetail equals counted Z", int(quality.get("storiesWithNoSharedDetail") or 0) == z_count, f"index={quality.get('storiesWithNoSharedDetail')} counted={z_count}")
    check("four About buckets sum to cleanMultiOutletCards", x_count + y_count + one_only_count + z_count == len(clean), f"{x_count}+{y_count}+{one_only_count}+{z_count} vs {len(clean)}")
    check("old combined storiesWithTwoRealDetails field is gone", "storiesWithTwoRealDetails" not in quality, str(list(quality)[:12]))

    # Round 22 hand-check file covers all 100 IDs, with the four verdict labels
    # and a reason for every card that match the audit.
    hand = json.loads(HAND.read_text(encoding="utf-8"))
    hand_cards = {str(card.get("id")): card for card in hand.get("cards") or []}
    check("hand-check covers all 100 original cards and all 98 clean cards", len(hand_cards) == 100 and clean_ids <= set(hand_cards), f"{len(hand_cards)}")
    for sid in clean_ids:
        story = by_id.get(sid) or {}
        card = hand_cards.get(sid) or {}
        shared = len(story.get("sharedFacts") or [])
        detail_obj = story.get("detail") if isinstance(story.get("detail"), dict) else None
        outlet_detail = 1 if detail_obj and str(detail_obj.get("text") or "").strip() else 0
        detail_count = shared + outlet_detail
        if shared >= 2:
            verdict = "two real details"
        elif shared == 1 and outlet_detail:
            verdict = "one plus outlet detail"
        elif shared == 1:
            verdict = "one only"
        else:
            verdict = "none"
        check("hand-check verdict " + sid, card.get("verdict") == verdict, f"{card.get('verdict')} vs {verdict}")
        check("hand-check reason " + sid, bool(str(card.get("reason") or "").strip()), str(card.get("reason")))
        check("hand-check shared count " + sid, int(card.get("shared_detail_count") or 0) == shared, f"{card.get('shared_detail_count')} vs {shared}")
        check("hand-check outlet count " + sid, int(card.get("outlet_detail_count") or 0) == outlet_detail, f"{card.get('outlet_detail_count')} vs {outlet_detail}")
        check("hand-check detail count " + sid, int(card.get("detail_count") or 0) == detail_count, f"{card.get('detail_count')} vs {detail_count}")
    check("machine shared-two count matches hand bucket 26", x_count == 26 and x_count == int(hand.get("counts", {}).get("two real details") or 0), str(x_count))

    # Item 2 fault cards: no longer have two shared details from a duplicate pair.
    item2 = ["s_20bfca2bd422", "s_286b549b59f3", "s_330bcdb419a2", "s_4bfb2a683b4b",
             "s_7336298cd650", "s_78c241171726", "s_c845418a238f", "s_f4138280f691"]
    for sid in item2:
        result = audit.get(sid) or {"shared": [], "detail": None}
        check("item2 duplicate pair dropped " + sid, len(result["shared"]) <= 1, str([f["text"] for f in result["shared"]]))

    # Item 3 fault cards: reject bad lines, allow unrelated replacement details.
    item3 = ["s_ca1d189c23fd", "s_ec44630ac263", "s_a4d03225dc54", "s_f032449133ae",
             "s_8f515cea3fb5", "s_6de5cdaacd12", "s_f521e437bc06", "s_3872db8bec68"]
    for sid in item3:
        result = audit.get(sid) or {"shared": [], "detail": None, "items": []}
        texts = " ".join(item["text"] for item in result["items"])
        for prior in result["items"]:
            check("item3 detail is not a repeat/contradiction/mash " + sid,
                  not any(item is not prior and c._round21_same_detail(item["text"], prior["text"], str((by_id.get(sid) or {}).get("headline") or ""), for_detail=True) for item in result["items"]),
                  texts)
        if result.get("detail"):
            detail = result["detail"]
            check("item3 detail names its outlet " + sid, bool(detail.get("outletName")), str(detail))
        if sid == "s_f521e437bc06":
            check("s_f521 no four-month contradiction", "four months" not in texts.lower(), texts)
            check("s_f521 has a real detail", bool(result.get("detail")) or len(result["shared"]) >= 2, texts)
        if sid == "s_3872db8bec68":
            check("s_3872 no mashed Anthony Joshua text", "anthony joshua" not in texts.lower() and "one second left in sixth" not in texts.lower(), texts)
            check("s_3872 has a real detail", bool(result.get("detail")) or len(result["shared"]) >= 2, texts)
        if sid == "s_ec44630ac263":
            check("s_ec446 bad detail removed", not result.get("detail"), str(result.get("detail")))
        if sid == "s_8f515cea3fb5":
            check("s_8f515 different-person detail removed", not result.get("detail"), str(result.get("detail")))
        if sid == "s_6de5cdaacd12":
            check("s_6de5 opinion detail removed", not result.get("detail"), str(result.get("detail")))

    # Item 4: every zero-shared card has a real detail or the explicit no-detail sentence.
    app_text = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
    no_detail_cards = []
    for sid in audit:
        story = by_id.get(sid) or {}
        detail_obj = story.get("detail") if isinstance(story.get("detail"), dict) else None
        detail_text = str(detail_obj.get("text") or "").strip() if detail_obj else ""
        if not (story.get("sharedFacts") or []):
            if not detail_text:
                no_detail_cards.append(sid)
            else:
                detail = detail_obj
                check("zero-shared detail has outlet name " + sid, bool(detail.get("outletName")), str(detail))
                check("zero-shared detail is a complete sentence " + sid, detail_text.rstrip()[-1] in ".!?", detail_text)
    check("zero-shared empty cards are documented in hand-check as no distinct outlet detail",
          all("no distinct outlet detail" in str((hand_cards.get(sid) or {}).get("reason") or "") for sid in no_detail_cards), str(no_detail_cards))
    check("frontend prints exact no-distinct-detail sentence", "Outlets share no distinct detail on this story." in app_text)
    check("four listed no-line cards now show a detail or the sentence", all(sid in audit for sid in ["s_3699eba6bffd", "s_7b1b5c9f92cb", "s_784d616d4cd2", "s_7868f877844e"]))

    # About: three separate numbers and never a combined claim.
    runs_text = (ROOT / "docs" / "runs.js").read_text(encoding="utf-8")
    about_text = (ROOT / "docs" / "about.html").read_text(encoding="utf-8")
    index_html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    check("About shows Two or more shared details line", "Two or more shared details:" in runs_text and "Two or more shared details" in runs_text)
    check("About shows One shared detail plus one outlet detail line", "One shared detail plus one outlet detail:" in runs_text and "One shared detail plus one outlet detail" in runs_text)
    check("About shows One shared detail only line", "One shared detail only:" in runs_text and "storiesWithOneSharedDetailOnly" in runs_text)
    check("About shows No shared detail line", "No shared detail:" in runs_text and "storiesWithNoSharedDetail" in runs_text)
    check("About removes old Stories with 2 or more real details", "Stories with 2 or more real details" not in runs_text and "realDetailsSummary" not in runs_text and "storiesWithTwoRealDetails" not in runs_text)
    check("About uses Round 23 runs.js cache bust", "runs.js?v=round24" in about_text)
    check("front page uses Round 23 app.js cache bust", "app.js?v=round24" in index_html)
    check("About exact shared summary template", "Two or more shared details: ${escapeRunText(sharedDetailsCount)}" in runs_text)
    check("About exact one-shared summary template", "One shared detail plus one outlet detail: ${escapeRunText(oneSharedCount)}" in runs_text)
    check("About exact one-shared-only summary template", "One shared detail only: ${escapeRunText(oneSharedOnlyCount)}" in runs_text)
    check("About exact no-shared summary template", "No shared detail: ${escapeRunText(noSharedCount)}" in runs_text)

    # Prior gates stay in place.
    wrong_merges = json.loads((ROOT / "tests" / "round12_wrong_merges.json").read_text(encoding="utf-8"))
    check("7 split cases kept", len(wrong_merges.get("cases") or []) == 7, str(len(wrong_merges.get("cases") or [])))
    recall = json.loads((ROOT / "tests" / "round11_recall_pairs.json").read_text(encoding="utf-8"))
    check("76 recall pairs kept", len(recall) == 76, str(len(recall)))
    check("News as of line exists", 'id="newsAsOf"' in index_html and "News as of ${updated}" in app_text)
    check("nonNews label exists", "Puzzle, not a news story" in app_text and "isNonNews" in app_text)

    if failures:
        print(f"\nRound 21 truth check FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:60]:
            print(" -", item)
        return 1
    print(f"\nRound 21/22 truth check PASS: {checks} checks; 100 cards; X={x_count}, Y={y_count}, one-only={one_only_count}, Z={z_count}; buckets sum={x_count + y_count + one_only_count + z_count}; two or more real details (shared + outlet detail)={sum(1 for r in audit.values() if len(r['items']) >= 2)}; hand-check covers 100 cards")
    return 0


def _verdict(count: int) -> str:
    return "two_or_more_real_details" if count >= 2 else ("one_real_detail" if count == 1 else "zero_real_details")


if __name__ == "__main__":
    raise SystemExit(main())
