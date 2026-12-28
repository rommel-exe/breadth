#!/usr/bin/env python3
"""Round 39 agreement-element gate.

Local or --deployed-url checks:
- joined outlet text (headline + snippet + all article headlines and snippets)
- 5% document frequency over distinct stories, with blocklist
- canonical matching for money, comma numbers and dates; raw display lines
- every element proved in every named outlet; every line exact substring
- number kind alive; group count proof; lifehold floors and zero broken lines
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
BOUND = set(".,;:!?—–()[]\"'“”")


def norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def outlet_components(outlet: dict) -> list[str]:
    out: list[str] = []
    for key in ("headline", "snippet", "description"):
        value = norm_ws(outlet.get(key))
        if value:
            out.append(value)
    for article in outlet.get("articles") or []:
        if isinstance(article, dict):
            for key in ("headline", "title", "snippet", "description"):
                value = norm_ws(article.get(key))
                if value:
                    out.append(value)
    return out


def outlet_text(outlet: dict) -> str:
    return " ".join(outlet_components(outlet))


def load(url: str | None) -> tuple[dict, list[dict], str | None]:
    if url:
        base = url.rstrip("/") + "/"
        with urllib.request.urlopen(base + "data/index.json", timeout=60) as r:
            index = json.load(r)
        stories: list[dict] = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"], timeout=60) as r:
                doc = json.load(r)
            for story in doc.get("stories") or []:
                story["_r39_shard"] = shard["file"]
                stories.append(story)
        app_js = ""
        try:
            with urllib.request.urlopen(base + "app.js", timeout=60) as r:
                app_js = r.read().decode("utf-8", "replace")
        except Exception:
            app_js = ""
        return index, stories, app_js
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        doc = json.loads((DATA / shard["file"]).read_text(encoding="utf-8"))
        for story in doc.get("stories") or []:
            story["_r39_shard"] = shard["file"]
            stories.append(story)
    app_js = (ROOT / "docs" / "app.js").read_text(encoding="utf-8") if (ROOT / "docs" / "app.js").exists() else ""
    return index, stories, app_js


def story_text(story: dict) -> str:
    return " ".join(outlet_text(o) for o in story.get("outlets") or [] if isinstance(o, dict))


def is_clean(story: dict, c) -> bool:
    return (
        int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
        and c._round28_copy_count(story) >= 2
    )


def clause_boundary_ok(line: str, outlet: dict) -> bool:
    needle = norm_ws(line)
    for text in outlet_components(outlet):
        hay = norm_ws(text)
        pos = hay.find(needle)
        while pos >= 0:
            left = hay[:pos].rstrip()
            right = hay[pos + len(needle):].lstrip()
            start_ok = not left or left[-1] in BOUND
            end_ok = not right or right[0] in BOUND
            if start_ok and end_ok:
                return True
            pos = hay.find(needle, pos + 1)
    return False


def make_outlet(oid: str, name: str, group: str, headline: str, snippet: str, articles: list[dict] | None = None) -> dict:
    return {
        "outlet": oid,
        "outletName": name,
        "group": group,
        "headline": headline,
        "snippet": snippet,
        "link": "https://example.test/" + oid,
        "articles": articles or [{"headline": headline, "snippet": snippet, "link": "https://example.test/" + oid}],
    }


def make_story(outlets: list[dict]) -> dict:
    return {
        "id": "s_synthetic_r39",
        "headline": "Synthetic Round 39 story",
        "outletCount": len(outlets),
        "outlets": outlets,
    }


def pad_stories(main_story: dict, pad: int = 40) -> list[dict]:
    stories = [main_story]
    for i in range(pad):
        stories.append(
            {
                "id": f"s_pad_{i}",
                "headline": "Unrelated weather report",
                "outletCount": 1,
                "outlets": [
                    make_outlet(
                        "pad-outlet",
                        "Pad Outlet",
                        "Pad Group",
                        "Unrelated weather report",
                        "Unrelated weather report for a quiet day.",
                    )
                ],
            }
        )
    return stories


def synthetic_state(c, main_story: dict, pad: int = 40) -> dict:
    # Total stories is fixed by the state list; pad outlets do not contain the test element.
    state = c._round39_corpus_state(pad_stories(main_story, pad))
    state["total"] = pad + 1
    return state


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--deployed-url")
    args = ap.parse_args()
    spec = importlib.util.spec_from_file_location("collector_r39", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    index, stories, app_js = load(args.deployed_url)
    failures: list[str] = []

    # 1. Joined outlet text: an element only in an article headline must count.
    syn = make_story(
        [
            make_outlet(
                "left-outlet",
                "Left Paper",
                "Left Group",
                "Weather update",
                "The club confirmed the move on its website.",
                articles=[
                    {
                        "headline": "Nathan Cleary signs new deal with Bulldogs",
                        "snippet": "The coach praised the signing.",
                        "link": "https://example.test/left-article",
                    }
                ],
            ),
            make_outlet(
                "right-outlet",
                "Right Paper",
                "Right Group",
                "League news",
                "Nathan Cleary will join the Bulldogs next season.",
            ),
        ]
    )
    syn_state = synthetic_state(c, syn)
    syn_agreements = c._round39_build_agreements(syn, syn_state)
    target = [a for a in syn_agreements if c._round39_key(a.get("element", "")) == c._round39_key("Nathan Cleary")]
    if not target:
        failures.append("joined text: article headline element did not make an agreement")
    else:
        rows = target[0]["outlets"]
        left = next((r for r in rows if r["outlet"] == "left-outlet"), None)
        if not left or "Nathan Cleary signs new deal" not in left["line"]:
            failures.append("joined text: displayed line did not come from article headline")
        if not all(c._round39_contains_key(c._round39_key("Nathan Cleary"), outlet_text(o)) for o in syn["outlets"]):
            failures.append("joined text: element not in both outlets' joined text")

    # 2. Rarity is under 5% of distinct stories (not articles).
    def rarity_state(count: int) -> dict:
        items = []
        for i in range(100):
            text = "Nathan Cleary returns to training today." if i < count else "Unrelated report about quiet weather."
            items.append({"id": f"s_r{i}", "outlets": [make_outlet(f"r{i}", "R", "RGroup", "Report", text)]})
        return c._round39_corpus_state(items)

    if not c._round39_element_rare(rarity_state(4), "Nathan Cleary"):
        failures.append("rarity: 4 of 100 stories should pass under 5%")
    if c._round39_element_rare(rarity_state(5), "Nathan Cleary"):
        failures.append("rarity: 5 of 100 stories must fail at 5%")
    if c._round39_element_rare(rarity_state(80), "Nathan Cleary"):
        failures.append("rarity: 80 of 100 stories must fail")

    # 3. Blocklist: generic material cannot become an element, even when rare.
    block_words = [
        "Australia", "Police", "Government", "Mr", "Ms", "Prime Minister",
        "New South Wales", "Sydney", "Monday", "December", "Christmas", "Boxing Day",
    ]
    blocked_state = rarity_state(1)
    for word in block_words:
        if not c._round39_blocked(word, blocked_state):
            failures.append(f"blocklist did not block {word!r}")
        if c._round39_element_rare(blocked_state, word):
            failures.append(f"blocklist allowed rare generic word {word!r} as element")
    generic_story = make_story(
        [
            make_outlet("g1", "G1", "Group One", "Daily update", "Australia and the Government will hold talks today."),
            make_outlet("g2", "G2", "Group Two", "Daily update", "Australia and the Government will hold talks today."),
        ]
    )
    generic_agreements = c._round39_build_agreements(generic_story, synthetic_state(c, generic_story))
    if generic_agreements:
        failures.append(f"blocklist let generic story make agreements: {[a['element'] for a in generic_agreements]}")
    outlet_name_state = c._round39_corpus_state(
        [make_story([make_outlet("o1", "The Australian", "News Corp", "News", "A report today.")])]
    )
    for word in ("The Australian", "News Corp"):
        if not c._round39_blocked(word, outlet_name_state):
            failures.append(f"blocklist did not block outlet/group name {word!r}")

    # 4. Canonical matching must not change displayed text.
    pairs = [
        ("$11m", "$11 million", "The debt is now $11m after talks.", "The debt is now $11 million after talks.", "number"),
        ("75,000 customers", "75000 customers", "The breach hit 75,000 customers this week.", "The breach hit 75000 customers this week.", "number"),
        ("December 28", "28 December", "The strike happened on December 28 in Melbourne.", "The strike happened on 28 December in Melbourne.", "date"),
    ]
    for var_a, var_b, text_a, text_b, kind in pairs:
        if c._round39_key(var_a) != c._round39_key(var_b):
            failures.append(f"normalization keys differ for {var_a!r} and {var_b!r}")
        if not c._round39_contains_key(c._round39_key(var_a), text_b):
            failures.append(f"normalized key {var_a!r} not found in text with variant {var_b!r}")
        story = make_story(
            [
                make_outlet("va", "Variant A", "Group A", "Daily report", text_a),
                make_outlet("vb", "Variant B", "Group B", "Daily report", text_b),
            ]
        )
        ags = c._round39_build_agreements(story, synthetic_state(c, story))
        hit = next((a for a in ags if c._round39_key(a.get("element", "")) == c._round39_key(var_a)), None)
        if not hit:
            failures.append(f"normalization did not match {var_a!r} with {var_b!r}")
            continue
        if hit.get("kind") != kind:
            failures.append(f"normalization kind {hit.get('kind')} != {kind} for {var_a!r}")
        rows = {r["outlet"]: r for r in hit.get("outlets", [])}
        for oid, variant, source_text in (("va", var_a, text_a), ("vb", var_b, text_b)):
            row = rows.get(oid)
            if not row:
                failures.append(f"normalization missing outlet {oid} for {var_a!r}")
                continue
            if row["line"] not in source_text:
                failures.append(f"normalization display line is not raw outlet text: {row['line']!r}")
            if variant not in row["line"]:
                failures.append(f"normalization line lost the outlet's own spelling {variant!r}: {row['line']!r}")
            if not (row["line"].islower() is False or True):
                pass

    # 5. Each kind is extracted and the number kind has forms with units.
    kinds = Counter(kind for _val, kind in c._round39_extract_elements(
        "Nathan Cleary scored 103-96 on December 28 after 56 soldiers and $11m and 75,000 customers and three years."
    ))
    for kind in ("name", "number", "score", "date"):
        if kinds.get(kind, 0) < 1:
            failures.append(f"element kind missing from synthetic extraction: {kind}")
    if kinds.get("number", 0) < 3:
        failures.append(f"number kind extraction too narrow: {dict(kinds)}")

    # 6. Three or more carrying owner groups prove every group and chip markup.
    syn3 = make_story(
        [
            make_outlet("t1", "T1", "Group One", "Daily update", "Nathan Cleary will play on Friday in Sydney."),
            make_outlet("t2", "T2", "Group Two", "Daily update", "Coach said Nathan Cleary is ready to play."),
            make_outlet("t3", "T3", "Group Three", "Daily update", "Fans hope Nathan Cleary can lead the team."),
        ]
    )
    ags3 = c._round39_build_agreements(syn3, synthetic_state(c, syn3))
    hit3 = next((a for a in ags3 if c._round39_key(a.get("element", "")) == c._round39_key("Nathan Cleary")), None)
    if not hit3:
        failures.append("group count test: no agreement for three owner groups")
    else:
        if int(hit3.get("groupCount") or 0) != 3:
            failures.append(f"group count test: groupCount={hit3.get('groupCount')} expected 3")
        groups = set(hit3.get("groups") or [])
        if groups != {"Group One", "Group Two", "Group Three"}:
            failures.append(f"group count test: groups={groups}")
        key = c._round39_key(hit3["element"])
        for group in groups:
            if not any(
                c._round37_outlet_group(o) == group and c._round39_contains_key(key, outlet_text(o))
                for o in syn3["outlets"]
            ):
                failures.append(f"group count test: group {group!r} text lacks element")
    if "groupCount >= 3" not in app_js or "element-group-count" not in app_js:
        failures.append("chip markup lacks proved group-count display rule")

    # 7. Deployed / local data gate.
    clean = [s for s in stories if is_clean(s, c)]
    total_stories = len(stories)
    corpus_texts = [c._round39_canon(story_text(s)) for s in stories]
    df_cache: dict[str, int] = {}

    def real_df(key: str) -> int:
        if key not in df_cache:
            rx = re.compile(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])")
            df_cache[key] = sum(1 for text in corpus_texts if rx.search(text))
        return df_cache[key]

    cards_one = 0
    cards_two = 0
    elements_by_kind: Counter[str] = Counter()
    groups_proved = 0
    group_count_chips = 0
    hold_clean = 0
    hold_agreement = 0
    zero_cards = 0
    broken_lines = 0
    normalized_variants_proved = 0
    for story in clean:
        sid = str(story.get("id"))
        outlets = [o for o in story.get("outlets") or [] if isinstance(o, dict)]
        by_id = {str(o.get("outlet") or ""): o for o in outlets}
        agreements = [a for a in story.get("agreements") or [] if isinstance(a, dict)]
        if agreements:
            cards_one += 1
        if len(agreements) >= 2:
            cards_two += 1
        if not agreements and not (story.get("details") or story.get("detail")):
            zero_cards += 1
            failures.append(f"{sid}: clean card has no agreement and no detail line")
        if agreements and (story.get("sameOwnerCopy") or story.get("syndicated") or story.get("followUpGroup")):
            failures.append(f"{sid}: forbidden card type has agreements")
        seen_keys: list[str] = []
        for agreement in agreements:
            element = str(agreement.get("element") or "").strip()
            kind = str(agreement.get("kind") or "")
            key = c._round39_key(element)
            if not element or not key:
                failures.append(f"{sid}: empty element")
                continue
            if kind not in {"name", "number", "score", "date"}:
                failures.append(f"{sid}: bad kind {kind!r}")
            elements_by_kind[kind] += 1
            if c._round39_blocked(element, {}):
                failures.append(f"{sid}: blocklisted element displayed: {element!r}")
            if any(key == k or key in k or k in key for k in seen_keys):
                failures.append(f"{sid}: overlapping elements displayed: {element!r}")
            seen_keys.append(key)
            df = int(agreement.get("documentFrequency") or 0)
            total = int(agreement.get("totalStories") or 0)
            computed_df = real_df(key)
            if total != total_stories:
                failures.append(f"{sid}: totalStories={total} != {total_stories} for {element!r}")
            if df != computed_df:
                failures.append(f"{sid}: documentFrequency={df} != {computed_df} for {element!r}")
            if total <= 0 or df / total >= 0.05:
                failures.append(f"{sid}: rarity is not under 5% of stories for {element!r} ({df}/{total})")
            rows = [r for r in agreement.get("outlets") or [] if isinstance(r, dict)]
            if len(rows) != 2:
                failures.append(f"{sid}: agreement {element!r} has {len(rows)} outlet lines")
            groups = [str(r.get("group") or "") for r in rows]
            if len(set(groups)) < 2:
                failures.append(f"{sid}: agreement {element!r} lines are not from two owner groups")
            for row in rows:
                oid = str(row.get("outlet") or "")
                outlet = by_id.get(oid)
                line = str(row.get("line") or "").strip()
                if not outlet:
                    failures.append(f"{sid}: named outlet {oid!r} not on card for {element!r}")
                    continue
                if str(outlet.get("headline") or "").strip().lower().startswith("earlier:"):
                    failures.append(f"{sid}: Earlier outlet counted for {element!r}")
                joined = outlet_text(outlet)
                hay = norm_ws(joined)
                if norm_ws(line) not in hay or line not in joined:
                    failures.append(f"{sid}: line is not an exact substring of outlet {oid!r} text: {line!r}")
                    broken_lines += 1
                if not c._round39_contains_key(key, joined):
                    failures.append(f"{sid}: element {element!r} not present in outlet {oid!r} text")
                if not c._round39_contains_key(key, line):
                    failures.append(f"{sid}: line for {oid!r} lacks element {element!r}: {line!r}")
                words = line.split()
                if not (3 <= len(words) <= 40):
                    failures.append(f"{sid}: line length {len(words)} bad for {element!r}")
                    broken_lines += 1
                if not (line[:1].isupper() or line[:1].isdigit() or line[:1] == "$"):
                    failures.append(f"{sid}: line starts badly: {line!r}")
                    broken_lines += 1
                if c._round39_dangle(line) or c._ROUND37_BAD_START.search(line) or not (
                    c._round36_has_finite_verb(line) or c._ROUND39_EXTRA_VERB.search(line)
                ):
                    failures.append(f"{sid}: broken/dangling line: {line!r}")
                    broken_lines += 1
                if not clause_boundary_ok(line, outlet):
                    failures.append(f"{sid}: line cuts inside a clause: {line!r}")
                    broken_lines += 1
                if c._round39_key(row.get("outletName") or "") == key:
                    failures.append(f"{sid}: outlet name used as element")
            group_count = int(agreement.get("groupCount") or 0)
            carrying = list(agreement.get("groups") or [])
            if group_count != len(carrying):
                failures.append(f"{sid}: groupCount={group_count} != groups={len(carrying)} for {element!r}")
            if carrying:
                for group in carrying:
                    proved = any(
                        c._round37_outlet_group(o) == group and c._round39_contains_key(key, outlet_text(o))
                        for o in outlets
                    )
                    if not proved:
                        failures.append(f"{sid}: group {group!r} does not carry {element!r} in its text")
                    else:
                        groups_proved += 1
            if group_count >= 3:
                group_count_chips += 1
        shard_file = str(story.get("_r39_shard") or "")
        in_holdout_file = bool(re.search(r"stories/2026-12-(?:10|11|12|13|14|15|16|17|18|19|20)\.json$", shard_file))
        day = str(story.get("published") or "")[:10]
        if in_holdout_file or "2026-12-10" <= day <= "2026-12-20":
            hold_clean += 1
            if agreements:
                hold_agreement += 1
    hold_ratio = (hold_agreement / hold_clean) if hold_clean else 0.0
    quality = index.get("quality") or {}
    if int(quality.get("storiesWithAgreementElement") or 0) != cards_one:
        failures.append(f"quality storiesWithAgreementElement={quality.get('storiesWithAgreementElement')} computed={cards_one}")
    if int(quality.get("storiesWithTwoAgreementElements") or 0) != cards_two:
        failures.append(f"quality storiesWithTwoAgreementElements={quality.get('storiesWithTwoAgreementElements')} computed={cards_two}")
    for kind, field in (
        ("name", "agreementElementsByName"),
        ("number", "agreementElementsByNumber"),
        ("score", "agreementElementsByScore"),
        ("date", "agreementElementsByDate"),
    ):
        if int(quality.get(field) or 0) != elements_by_kind.get(kind, 0):
            failures.append(f"quality {field}={quality.get(field)} computed={elements_by_kind.get(kind, 0)}")
    if cards_one < 55:
        failures.append(f"floor: clean cards with 1+ agreement element {cards_one} < 55")
    if cards_two < 30:
        failures.append(f"floor: clean cards with 2+ agreement elements {cards_two} < 30")
    if zero_cards != 0:
        failures.append(f"floor: {zero_cards} clean cards with no detail line")
    if broken_lines != 0:
        failures.append(f"floor: {broken_lines} broken or dangling agreement lines")
    if hold_ratio < 0.60:
        failures.append(f"floor: hold-out agreement ratio {hold_ratio:.3f} < 0.60 ({hold_agreement}/{hold_clean})")
    if elements_by_kind.get("number", 0) <= 5:
        failures.append(f"number kind is not alive: {elements_by_kind.get('number', 0)}")
    if int(quality.get("storiesWithNoDetails") or 0) != 0:
        failures.append(f"quality storiesWithNoDetails={quality.get('storiesWithNoDetails')} != 0")

    if failures:
        for item in failures[:80]:
            print("FAIL", item)
        print(f"Round 39 gate FAILED: {len(failures)} failures")
        return 1
    print(
        "Round 39 agreement element gate PASS:",
        f"updated={index.get('updated')}",
        f"clean={len(clean)}",
        f"cardsWithAgreement={cards_one}",
        f"cardsWithTwoAgreements={cards_two}",
        f"elementsByName={elements_by_kind.get('name', 0)}",
        f"elementsByNumber={elements_by_kind.get('number', 0)}",
        f"elementsByScore={elements_by_kind.get('score', 0)}",
        f"elementsByDate={elements_by_kind.get('date', 0)}",
        f"groupCountChips={group_count_chips}",
        f"groupsProved={groups_proved}",
        f"zeroDetailCards={zero_cards}",
        f"brokenLines={broken_lines}",
        f"holdoutClean={hold_clean}",
        f"holdoutWithAgreement={hold_agreement}",
        f"holdoutRatio={hold_ratio:.3f}",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
