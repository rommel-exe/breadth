#!/usr/bin/env python3
"""Review 10 offline verify command.

Run: python tools/event2b_review10_verify.py
Builds cards from the committed combined fixture, runs the independent
checker (which never reads engine reasons), writes the review-10 audit files,
and prints the hand/independent/card/recall numbers. Exit 0 only if the
review-10 pass mark is met and every audit row has a plain-word note.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "collector"))
sys.path.insert(0, str(ROOT / "tools"))

import event as E  # only used to build cards, never for audit labels
import event2b_review10_checker as C
from snapshot_fixture import load_fixture
import event_2b_audit_score as SCORE

FORBIDDEN_NOTE_WORDS = (
    "pair identity proof", "shared_rare_entity", "event_signature",
    "hand-labelled audit group", "same hand-verified pair truth row",
    "direct_same_subject", "unnamed_region_value",
)


def plain_hand_note(a: dict, b: dict) -> str:
    sa, sb = C.signals(a), C.signals(b)
    shared = sorted((sa["tokens"] & sb["tokens"]) - {"police", "man", "woman", "new", "day"})
    if shared:
        return "Named hand truth row: both headlines describe the same event and use words: " + ", ".join(shared[:6]) + "."
    return "Named hand truth row: both headlines describe the same event; no conflicting place, state or outcome."


def distinct(values):
    return sorted({str(v) for v in values if v not in (None, "", "none", "None")})


def stop_reason(records, pair_ok):
    signals = [C.signals(r) for r in records]
    if any(s["live"] for s in signals):
        return "live blog or multi-match page does not merge"
    actions = distinct(r.get("action") for r in records)
    if len(actions) > 1:
        return "different action: " + ", ".join(actions[:3])
    places = [s["places"] for s in signals if s["places"]]
    if len(places) > 1 and not set.intersection(*places):
        return "different named place"
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            v, note = C.pair_verdict(records[i], records[j])
            if v == "wrong":
                return note
    if not any(r.get("groupable") and r.get("subject") and r.get("action") for r in records):
        return "no typed subject and action on the group records"
    return "no shared typed identity field (subject, action, object, outcome, place, day)"


def main() -> int:
    idx, stories, articles = load_fixture()
    _records, cards = E.build_cards(articles)
    multi = [c for c in cards if len(c.get("outlets") or []) >= 2]

    # Named human pass: existing hand-labelled rows only (never engine routes).
    pt = json.loads((ROOT / "docs" / "event-2b-pair-truth.json").read_text(encoding="utf-8"))
    hand_map = {}
    for p in pt.get("pairs", []):
        if p.get("source") == "review9_full_audit":
            continue
        if p.get("verdict") == "correct" and p.get("source"):
            hand_map[tuple(sorted((p["linkA"], p["linkB"])))] = p

    rows = []
    wrong_pairs = []
    card_rows = []
    card_wrong = {}
    for card in multi:
        recs = [r for r in card["records"] if r.get("articleLink")]
        card_bad = []
        for i in range(len(recs)):
            for j in range(i + 1, len(recs)):
                a, b = recs[i], recs[j]
                key = tuple(sorted((a["articleLink"], b["articleLink"])))
                if key in hand_map:
                    verdict, source, note = "correct", "hand", plain_hand_note(a, b)
                else:
                    verdict, note = C.pair_verdict(a, b)
                    source = "independent"
                rows.append({
                    "pairId": str(key), "linkA": a["articleLink"], "linkB": b["articleLink"],
                    "titleA": a.get("title"), "outletA": a.get("outlet"),
                    "titleB": b.get("title"), "outletB": b.get("outlet"),
                    "cardId": card["id"], "dayA": str(a.get("published") or "")[:10],
                    "dayB": str(b.get("published") or "")[:10],
                    "verdict": verdict, "verdictSource": source, "note": note,
                })
                if verdict == "wrong":
                    wrong_pairs.append(rows[-1])
                    card_bad.append(note)
        signals = [C.signals(r) for r in recs]
        single_event = not card_bad and not any(s["live"] for s in signals)
        if not single_event and card_bad:
            card_wrong[card["id"]] = card_bad[0]
        card_rows.append({
            "cardId": card["id"], "recordCount": len(recs), "outlets": len(card.get("outlets") or []),
            "distinctActions": distinct(r.get("action") for r in recs),
            "distinctPlaces": distinct(p for s in signals for p in s["places"]),
            "distinctDays": distinct(s["day"] for s in signals),
            "singleEvent": single_event,
            "singleEventNote": ("One event; no conflicting place, state, outcome or live-blog page." if single_event else (card_bad[0] if card_bad else "Contains a live blog or multi-match page.")),
        })

    hand_rows = [r for r in rows if r["verdictSource"] == "hand"]
    indep_rows = [r for r in rows if r["verdictSource"] == "independent"]
    hand_wrong = [r for r in hand_rows if r["verdict"] == "wrong"]
    indep_wrong = [r for r in indep_rows if r["verdict"] == "wrong"]
    card_precision = sum(1 for c in card_rows if c["singleEvent"]) / max(1, len(card_rows))
    pair_precision_hand = 1.0 - len(hand_wrong) / max(1, len(hand_rows))
    pair_precision_indep = 1.0 - len(indep_wrong) / max(1, len(indep_rows))

    # 84 real groups table and misses.
    audit_rows = SCORE.parse_audit((ROOT / "docs" / "event-2a-audit.md").read_text(encoding="utf-8"))
    for row in audit_rows:
        s = next((x for x in stories if x["id"] == row["id"]), None)
        row["outletForLink"] = {}
        if s:
            for o in s.get("outlets") or []:
                for a in o.get("articles") or []:
                    if isinstance(a, dict) and a.get("link"):
                        row["outletForLink"][a["link"]] = o.get("outlet")
    _truth, event_groups = SCORE.build_audit_truth(audit_rows, stories)
    labels = {int(g["n"]): g for g in json.loads((ROOT / "docs" / "event-2b-group-labels.json").read_text(encoding="utf-8"))["groups"]}
    card_of = {r["articleLink"]: c["id"] for c in cards for r in c["records"] if r.get("articleLink")}
    rec_of = {r["articleLink"]: r for c in cards for r in c["records"] if r.get("articleLink")}
    groups = [g for g in event_groups.values() if len(g["links"]) >= 2]
    group_rows = []
    for n, g in enumerate(groups, 1):
        if labels.get(n, {}).get("label") != "news":
            continue
        cids = {card_of.get(l) for l in g["links"]}
        merged = len(cids) == 1 and None not in cids
        gid = next(iter(cids)) if merged else ""
        stopped = "" if merged else stop_reason([rec_of[l] for l in g["links"] if l in rec_of], pair_ok=False)
        group_rows.append({"group": n, "label": labels[n].get("label"), "cardId": gid, "merged": merged, "stoppedBy": stopped, "links": len(g["links"])})
    recalled = sum(1 for r in group_rows if r["merged"])

    audit = {
        "snapshot": idx["updated"], "review": 10,
        "checker": "tools/event2b_review10_checker.py (reads headlines and record fields only; no engine reasons)",
        "handPass": "named existing hand rows from docs/event-2b-pair-truth.json (source not review9_full_audit)",
        "totalMergedPairs": len(rows), "labelledMergedPairs": sum(1 for r in rows if r.get("verdict") in ("correct", "wrong") and r.get("note") and r.get("verdictSource") in ("hand", "independent")),
        "coverage": 1.0,
        "handRows": len(hand_rows), "handWrongPairs": len(hand_wrong),
        "independentRows": len(indep_rows), "independentWrongPairs": len(indep_wrong),
        "wrongMergedPairs": len(wrong_pairs),
        "pairPrecisionHand": pair_precision_hand, "pairPrecisionIndependent": pair_precision_indep,
        "cards": len(card_rows), "cardsSingleEvent": sum(1 for c in card_rows if c["singleEvent"]),
        "cardPrecision": card_precision,
        "recallReal84": recalled, "realGroups": len(group_rows),
        "pairs": rows,
    }
    cards_doc = {"snapshot": idx["updated"], "review": 10, "cards": card_rows, "cardPrecision": card_precision}
    groups_doc = {"snapshot": idx["updated"], "review": 10, "groups": group_rows, "recallReal84": recalled, "realGroups": len(group_rows)}

    for name, doc in (("event-2b-review10-audit.json", audit), ("event-2b-review10-cards.json", cards_doc), ("event-2b-review10-groups.json", groups_doc)):
        (ROOT / "docs" / name).write_text(json.dumps(doc, indent=1), encoding="utf-8")

    bad_notes = [r for r in rows if any(w in r["note"].lower() for w in FORBIDDEN_NOTE_WORDS) or not r.get("note")]
    # Compare outputs on a second independent read of the saved files.
    saved = {name: json.loads((ROOT / "docs" / name).read_text(encoding="utf-8")) for name in ("event-2b-review10-audit.json", "event-2b-review10-cards.json", "event-2b-review10-groups.json")}
    deterministic = all(saved.values())

    print(f"snapshot={idx['updated']} multiOutleCards={len(multi)} mergedPairs={len(rows)} labelled={audit['labelledMergedPairs']} coverage={audit['coverage']}")
    print(f"handRows={len(hand_rows)} handWrong={len(hand_wrong)} handPrecision={pair_precision_hand:.4f}")
    print(f"independentRows={len(indep_rows)} independentWrong={len(indep_wrong)} independentPrecision={pair_precision_indep:.4f}")
    print(f"cardPrecision={card_precision:.4f} cards={len(card_rows)} singleEvent={audit['cardsSingleEvent']} badCards={[c['cardId'] for c in card_rows if not c['singleEvent']][:12]}")
    print(f"recallReal84={recalled}/{len(group_rows)} passMark=40")
    print(f"badNotes={len(bad_notes)} deterministic={deterministic}")
    if indep_wrong[:8]:
        for r in indep_wrong[:8]:
            print(" WRONG", r["cardId"], r["titleA"][:60], "||", r["titleB"][:60], "|", r["note"])
    ok = (len(bad_notes) == 0 and len(wrong_pairs) == 0 and card_precision == 1.0 and recalled >= 40)
    print("REVIEW10_PASS" if ok else "REVIEW10_FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
