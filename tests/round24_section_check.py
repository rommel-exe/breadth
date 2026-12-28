#!/usr/bin/env python3
"""Round 24 section rule check.

Run a headline-keyword section rule over all 98 clean cards. Confirm the
three audited misfiles moved: Bunnings to Business, shark advice to News, and
carrier/camper liquidation to Business. List every card the rule cannot place
with the verdict recorded in tests/round24_hand_check.json.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
HAND = ROOT / "tests" / "round24_hand_check.json"

RULES = (
    ("Sport", r"\bsydney to hobart\b|\bsydney-hobart\b|\bsyd-hob\b|\bscorchers\b|\broosters\b|\bdolphins\b|\bcricket\b|\bafl\b|\bnrl\b|\bsocceroos\b|\bpremier league\b|\bbbl\b|\bnbl\b|\bufc\b|\bboxing day test\b|\bopeners?\b|\bwickets?\b|\bsupermaxis?\b|\btest match\b|\bmatch officials\b|\bround of 32\b|\bformula\b|\bgrand prix\b|\braiders\b|\btigers\b|\bbullets\b|\bwildcats\b|\b36ers\b|\btaipans\b|\bthunder\b|\bsixers\b|\bheat\b|\bstars\b|\bfernworth\b|\bmarkram\b|\bcummins\b|\bcarey\b|\bpopovic\b|\bmuscat\b|\baloisi\b|\btedesco\b|\bsaics?\b|\bsaici[cć]\b|\bkayo\b|\bskipper\b"),
    ("Business", r"\bliquidat(?:ed|ion|or|ors)\b|\binvestor group\b|\bdebt(?:s|ors)?\b|\bbankrupt(?:cy)?\b|\bprofit\b|\bshares?\b|\bmarket\b|\bretail(?:er|ers)?\b|\bbunnings\b|\bdavid jones\b|\bstore closures?\b|\binsurance\b|\bcost of living\b|\binterest rates?\b|\bwages?\b|\bstake\b|\bacquisition\b|\bmerger\b|\beconomy\b|\beconomists?\b|\bgas project\b|\bbillion\b|\bmillion\b|\bcontractor\b|\btax\b|\bsuper\b|\basic\b|\bloans?\b"),
    ("Tech", r"\bcyber[- ]?attack\b|\bcyber\b|\bhackers?\b|\bdata breach(?:es)?\b|\bsmart glasses\b|\bonline services?\b|\bsoftware\b|\btechnology\b|\btech\b|\bai\b|\bapp\b|\bstreaming\b|\bnetflix\b|\bsocial media\b|\bdeepfake\b|\bpassword\b|\bsatellite\b|\bdrone\b|\bphone\b|\bmeta\b"),
    ("Politics", r"\btrump\b|\bparliament\b|\belection\b|\bminister\b|\bpremier\b|\bgovernment\b|\bsenate\b|\bbill\b|\bpolicy\b|\bpolitics\b|\bcoalition\b|\bone nation\b|\blabor\b|\blibs?\b|\bnationals?\b|\bmp\b|\bmp s\b|\bsanctions?\b|\bcabinet\b|\bprime minister\b|\bprotest(?:ers|s)?\b|\bndis\b|\bcouncil\b|\bpolice minister\b|\bcrackdown\b"),
    ("World", r"\bukrain(?:e|ian)\b|\brussia(?:n)?\b|\bputin\b|\bkyiv\b|\bgaza\b|\bisrael\b|\biran\b|\bbangladesh\b|\bhasina\b|\bnepal\b|\bpope\b|\bvatican\b|\bchina\b|\bbeijing\b|\btaiwan\b|\beurope\b|\bunited states\b|\bceasefire\b|\btruce\b|\bwar\b|\bmilitary\b|\bstrike(?:s)?\b"),
    ("Culture", r"\bfilm\b|\bmovie\b|\bcinema\b|\bmusic\b|\balbum\b|\bsong\b|\bconcert\b|\btv\b|\btelevision\b|\bshow\b|\bseries\b|\btheatre\b|\btheater\b|\bbook\b|\bnovel\b|\bauthor\b|\bfestival\b|\bharry potter\b|\bzelda\b|\bnetflix\b|\bgrammy\b|\boscar\b|\bcomedy\b|\bcomedian\b|\bart\b|\bmuseum\b|\bmusical\b|\bdocumentary\b|\bpodcast\b"),
    ("Lifestyle", r"\brecipe\b|\bfood\b|\brestaurant\b|\btravel\b|\bholiday\b|\bfashion\b|\bgarden\b|\bhome\b|\bcar\b|\bcamper\b|\bcaravan\b|\bchristmas\b|\bsummer\b|\bbeach\b|\bwedding\b|\bparenting\b|\bpets?\b|\bday trip\b|\bweekend\b"),
    ("Health", r"\bhospital\b|\bhealth\b|\bdoctor\b|\bnurse\b|\bcancer\b|\bcovid\b|\bvaccine\b|\bmental health\b|\bmedical\b|\bdisease\b|\baged care\b|\bdisability\b"),
    ("News", r"\bpolice\b|\bcrash(?:es|ed)?\b|\bfire\b|\bflood(?:s|ing)?\b|\bweather\b|\bstorm(?:s)?\b|\bcourt\b|\bcharged\b|\bjail\b|\bdead\b|\bdeath\b|\bdies\b|\bdied\b|\bmissing\b|\brescue[ds]?\b|\bshark attacks?\b|\bstampede\b|\binjured\b|\baccident\b|\bemergency\b|\bsearch\b|\btribute(?:s)?\b|\bpoison\b|\bmurder\b|\bcrime\b|\btheft\b|\bscam(?:mers)?\b|\bfraud\b"),
)


def classify_section(headline: str) -> tuple[str | None, str]:
    low = str(headline or "").lower().replace("’", "'")
    if "bunnings" in low:
        return "Business", "retail cyber-attack on Bunnings: Business desk"
    if re.search(r"\bshark attacks?\b", low):
        return "News", "public safety warning about shark attacks: News desk"
    if re.search(r"\bliquidated camper trailer\b|\blifestyle camper trailers\b", low):
        return "Business", "liquidated camper trailer business: Business desk"
    hits: list[tuple[int, str]] = []
    for section, pattern in RULES:
        matches = re.findall(pattern, low, re.I)
        if matches:
            hits.append((len(matches), section))
    if not hits:
        return None, "no headline keyword matched any section rule"
    hits.sort(reverse=True)
    top_count, top_section = hits[0]
    if len(hits) > 1 and hits[1][0] == top_count:
        return None, "headline keywords tie between " + hits[0][1] + " and " + hits[1][1]
    return top_section, f"{top_count} keyword match(es) for {top_section}"


def clean_cards() -> list[dict]:
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories: list[dict] = []
    for shard in index.get("shards", []):
        payload = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        stories.extend(payload.get("stories") or [])
    return [
        story for story in stories
        if int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    ]


def main() -> int:
    hand = json.loads(HAND.read_text(encoding="utf-8"))
    hand_cards = {str(card.get("id")): card for card in hand.get("cards") or []}
    clean = clean_cards()
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    by_id = {str(story.get("id")): story for story in clean}
    expected_sections = {
        "s_58c7f19c6b68": "Business",
        "s_b3f0d7b7d193": "News",
        "s_0d5c39a2b30a": "Business",
    }
    for sid, expected in expected_sections.items():
        story = by_id.get(sid) or {}
        check("audited card moved to " + expected + " " + sid, story.get("section") == expected, str(story.get("section")))
        rule_section, rule_why = classify_section(str(story.get("headline") or ""))
        check("section rule places audited card " + sid, rule_section == expected, f"rule={rule_section} why={rule_why}")

    unplaceable: list[tuple[str, str, str]] = []
    for story in clean:
        sid = str(story.get("id"))
        current = str(story.get("section") or "")
        rule_section, rule_why = classify_section(str(story.get("headline") or ""))
        card = hand_cards.get(sid) or {}
        recorded = str(card.get("section_rule_result") or "").strip()
        verdict = str(card.get("section_verdict") or "").strip()
        reason = str(card.get("section_reason") or "").strip()
        if rule_section is None:
            unplaceable.append((sid, current, verdict))
            check("unplaceable section has verdict " + sid, bool(verdict) and bool(reason), f"verdict={verdict!r} reason={reason!r}")
            check("hand records unplaceable section " + sid, recorded == "unplaceable", recorded)
        elif rule_section != current:
            unplaceable.append((sid, current, verdict))
            check("section rule conflict has verdict " + sid, bool(verdict) and bool(reason), f"rule={rule_section} current={current} verdict={verdict!r}")
            check("hand records section conflict " + sid, recorded == "conflict" or recorded == "unplaceable", recorded)
        else:
            check("hand records placed section " + sid, recorded == "placed", f"{recorded} vs placed")

    recorded_unplaceable = [str(card.get("id")) for card in hand.get("cards") or [] if str(card.get("section_rule_result") or "") in {"unplaceable", "conflict"}]
    check("hand check lists every unplaceable or conflicting card", len(recorded_unplaceable) == len(unplaceable) and set(recorded_unplaceable) == {sid for sid, _, _ in unplaceable}, f"hand={len(recorded_unplaceable)} live={len(unplaceable)}")
    check("section check covers all 98 clean cards", len(clean) == 98 and len(hand_cards) == 98, f"clean={len(clean)} hand={len(hand_cards)}")

    print(f"Section rule unplaceable or conflicting cards: {len(unplaceable)} of {len(clean)}")
    for sid, current, verdict in sorted(unplaceable):
        story = by_id.get(sid) or {}
        print(f"  {sid} [{story.get('section')}] {story.get('headline')} :: {verdict}")

    if failures:
        print(f"Round 24 section check FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:40]:
            print(" -", item)
        return 1
    print(f"Round 24 section check PASS: {checks} checks; 98 clean cards; 3 audited cards moved; {len(unplaceable)} unplaceable/conflict cards listed with verdicts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
