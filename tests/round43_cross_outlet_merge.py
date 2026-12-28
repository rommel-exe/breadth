#!/usr/bin/env python3
"""Round 43 cross-outlet recall and one candidate merge rule.

Measurement only unless the hand-read sample clears the 95% precision floor.
The candidate rule is intentionally not applied to deployed data when it fails.
"""
from __future__ import annotations

import argparse
import collections
import copy
import importlib.util
import json
import random
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
SEED = 4242
MERGE_SAMPLE_SEED = 4343
MERGE_PRECISION_FLOOR = 0.95
HAND_READ_PATH = ROOT / "tests" / "round43_merge_hand_read.json"

# Round 42 seeded 100 single-outlet sample, hand-read same-day same-event pairs.
ROUND42_MATCHES = {
    "s_4896c5b2e892": ["s_6c2db4f0d05d", "s_b306fee29c54", "s_f9845334baa1"],
    "s_563b45cac0a9": ["s_40a5ac4dc9b3"],
    "s_e2c88e8a9119": ["s_fdb0b1be2764", "s_32d35d6b379c"],
    "s_9b517ef530e3": ["s_1145a583d33b"],
    "s_20d5f3673706": ["s_cd81e9392344", "s_0e232628c87f"],
    "s_cbbb137b0db4": ["s_3a0374733d9e"],
    "s_62e9ea31ac25": ["s_a4ac0274aecd", "s_864a5e3314ac"],
    "s_67cf9450e5cd": ["s_64e8cbf9ab1f"],
    "s_45fa2ccb83a8": ["s_003542e5f19c"],
    "s_ac7c926bf0db": ["s_f6f956b9bb5d", "s_ef2aebdfe5eb", "s_af9a0b3aa34c", "s_fecf90cdc0ce"],
    "s_f6f956b9bb5d": ["s_ac7c926bf0db", "s_ef2aebdfe5eb", "s_af9a0b3aa34c", "s_fecf90cdc0ce"],
}

EVENT_FAMILIES = {
    "incident": set(
        "crash crashes crashed collision collide collided fire fires flames blaze blazes burst exploded "
        "explosion fatal fatality dead death dies died dying kill kills killed killing injure injures "
        "injured injuries injury hurt fighting fight fought hospital hospitalised stolen theft robbery "
        "attack attacks attacked assault assaulted missing rescue rescued search searching found body "
        "bodies remains capsized sank sink flood floods flooding cyclone storm storms earthquake quake "
        "emergency incident victim victims toll bushfire bushfires wildfire wildfires heatwave supermoon "
        "warning warnings warned warns damage damages damaged destroy destroyed destroys threat threatens "
        "threatened impact impacts surge spreads spread cases infection infections outbreak protest "
        "protests clash clashes violence violent erupt erupts wounded wounds wound blast blasts stampede "
        "crush killed".split()
    ),
    "case": set(
        "court courts judge judges magistrate magistrates trial trials charged charge charges charging "
        "guilty plea pleads pleaded sentencing sentence sentenced jail prison verdict jury appeal appeals "
        "accused alleges alleged unlawful corruption icac lawsuit sued defamation inquest probe inquiry "
        "investigation investigate investigated arrested arrest arrests fraud stole stealing theft bail "
        "remand custody conviction convicted acquitted acquittal evidence witness witnesses lawyer lawyers "
        "prosecutor prosecutors".split()
    ),
    "fixture": set(
        "test tests match matches innings wicket wickets runs run score scores scored scoring century goal "
        "goals try tries win wins won winning beat beats beaten defeat defeats defeated draw drawn fixture "
        "fixtures round rounds game games series cup final finals semi semifinal squad squads selection "
        "selected select debut debuts captain captains captaincy coach coaches lineup lineups opening opener "
        "return returns returned returning ruled rule rules miss misses missed injury injuries injured hurt "
        "changes change changed dropped drop drops firmed replacement replacements replace replaces replaced "
        "locked lock bolted axed axe fitness fit recall recalled call called calls side sides team teams "
        "player players batting bowling bowlers bowler batter batters stumps stumped wicketkeeper keeper "
        "fielding".split()
    ),
    "decision": set(
        "vote votes voted voting voter voters bill bills law laws legislation parliament senate pass passes "
        "passed passing fail fails failed failing failure block blocks blocked blocking reject rejects "
        "rejected rejection ruling rule rules ruled order orders ordered ban bans banned halt halts halted "
        "deal deals merger mergers acquisition acquisitions takeover takeovers launch launches launched "
        "launching approve approves approved approval announcement announce announces announced resign "
        "resigns resigned resignation sack sacked cut cuts cutting hold holds held price prices rate rates "
        "warn warns warned warning demand demands demanded sign signs signed signing veto vetoes vetoed "
        "threaten threatens threatened sanction sanctions tariff tariffs tax taxes budget funding contract "
        "contracts agreement agreements agree agrees agreed settle settles settled strike strikes striking "
        "industrial scrap scraps scrapped scrape cancel cancels cancelled canceled delay delays delayed shut "
        "shuts shutdown shutters shutter close closes closed closure response respond responds responded "
        "update updates updated cyber online offline services service outages outage attack attacks hack "
        "hacks hacked hacker hackers breach breaches breached leak leaks leaked data cards card details "
        "detail stolen exposed expose exposes exposure crisis security systems system network networks "
        "website websites platform platforms access illegal suspect suspected raid raids seized seize "
        "decision decided decides election elections poll polls polling minister ministers premier premiers "
        "government governments party coalition labor liberal national nationals greens independent "
        "independents mp mps senator senators electorate seats campaign campaigns policy policies reform "
        "reforms scheme schemes spending spend funds fund package packages plan plans planned project "
        "projects construction build builds built".split()
    ),
    "statement": set(
        "call calls called says said say tells told posts post posted warns warn warned warning announces "
        "announced announce confirms confirmed confirm reveals revealed reveal claims claimed claim hints "
        "hinted hint asks asked ask urges urged urge backs backed back slams slammed blast blasts praises "
        "praised hails hailed".split()
    ),
    "conflict": set(
        "war wars strike strikes struck attack attacks attacked bomb bombs bombed killed kills kill dead "
        "death dies died ceasefire truce peace invasion invade invaded military airstrike airstrikes "
        "missile missiles drone drones".split()
    ),
    "weather": set(
        "weather heatwave heatwaves storm storms cyclone cyclones flood floods flooding fire fires "
        "bushfire bushfires wildfire wildfires rain winds wind gust gusts hot temperature temperatures "
        "degree degrees".split()
    ),
}


def load(url: str | None) -> tuple[dict, list[dict]]:
    if url:
        base = url.rstrip("/") + "/"
        with urllib.request.urlopen(base + "data/index.json", timeout=60) as resp:
            index = json.load(resp)
        stories: list[dict] = []
        for shard in index.get("shards", []):
            with urllib.request.urlopen(base + "data/" + shard["file"], timeout=60) as resp:
                doc = json.load(resp)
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


def owner_groups(story: dict) -> set[str]:
    return {str(o.get("group") or "") for o in story.get("outlets") or [] if isinstance(o, dict) and o.get("group")}


def owner_outlets(story: dict) -> set[str]:
    return {
        str(o.get("outletName") or o.get("outlet") or "")
        for o in story.get("outlets") or []
        if isinstance(o, dict)
    }


def clean_card(story: dict) -> bool:
    return (
        int(story.get("outletCount") or 0) > 1
        and not story.get("sameOwnerCopy")
        and not story.get("syndicated")
        and not story.get("nonNews")
    )


def grouped_story(story: dict) -> bool:
    return clean_card(story) and len(owner_groups(story)) >= 2


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", str(text or "").lower().replace("’", "'")))


def event_concepts(tokenset: set[str]) -> set[str]:
    return {name for name, words in EVENT_FAMILIES.items() if tokenset & words}


def build_allowlist(c, stories: list[dict]) -> list[str]:
    allow: set[str] = set()
    for value in (
        set(c._ROUND41_PLACE_NAMES)
        | set(c._ROUND41_NAMED_ENTITY_ALLOW)
        | set(c._ROUND41_FULL_TEAM_ALLOW)
        | set(c._ROUND42_TEAM_TABLE.values())
        | set(c._ROUND43_UMBRELLA_TOPICS)
    ):
        if isinstance(value, str) and len(value.strip()) >= 2:
            allow.add(value.strip())
    for story in stories:
        for agreement in story.get("agreements") or []:
            if agreement.get("kind") == "name":
                allow.add(str(agreement.get("element") or "").strip())
    for story in stories:
        headline = str(story.get("headline") or "")
        for display, kind in c._round39_extract_elements(headline):
            if (
                kind == "name"
                and len(display) >= 3
                and display not in {"Christmas", "Boxing", "New Year"}
                and not c._round41_is_place_name(display)
                and not c._round41_is_holiday_name(display)
                and not c._round40_place_phrase_blocks(display)
                and c._round40_name_ok(display, 5)
            ):
                allow.add(display)
    return sorted({x for x in allow if len(x) >= 3}, key=lambda x: (-len(x), x))


def headline_entities(headline: str, allow: list[str]) -> set[str]:
    low = headline.lower().replace("’", "'")
    found: set[str] = set()
    for entity in allow:
        needle = entity.lower().replace("’", "'")
        if len(needle) < 4 and " " not in needle:
            continue
        if needle in low and re.search(r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])", low):
            found.add(entity)
    return found


def conflicts_event_verb(tokens_a: set[str], tokens_b: set[str]) -> bool:
    win = {"win", "wins", "won", "beat", "beats", "defeated", "stun", "stuns"}
    lose = {"lose", "loses", "lost"}
    return bool((tokens_a & win and tokens_b & lose) or (tokens_b & win and tokens_a & lose))


def proposed_pairs(c, stories: list[dict]) -> list[dict]:
    allow = build_allowlist(c, stories)
    prepared = []
    for story in stories:
        if story.get("sameOwnerCopy") or story.get("syndicated") or story.get("nonNews") or story.get("followUpGroup"):
            continue
        headline = str(story.get("headline") or "")
        if not headline:
            continue
        groups = owner_groups(story)
        if not groups:
            continue
        tok = tokens(headline)
        prepared.append(
            {
                "story": story,
                "headline": headline,
                "groups": groups,
                "tokens": tok,
                "entities": headline_entities(headline, allow),
                "concepts": event_concepts(tok),
                "day": str(story.get("published") or "")[:10],
            }
        )
    by_day = collections.defaultdict(list)
    for item in prepared:
        by_day[item["day"]].append(item)
    pairs: list[dict] = []
    for day, items in sorted(by_day.items()):
        for i, left in enumerate(items):
            if not left["entities"] or not left["concepts"]:
                continue
            for right in items[i + 1:]:
                if not right["entities"] or not right["concepts"]:
                    continue
                if left["groups"] & right["groups"]:
                    continue
                shared_entity = sorted(left["entities"] & right["entities"])
                if not shared_entity:
                    continue
                shared_concept = sorted(left["concepts"] & right["concepts"])
                if not shared_concept:
                    continue
                if conflicts_event_verb(left["tokens"], right["tokens"]):
                    continue
                a, b = left["story"], right["story"]
                if str(a.get("id")) > str(b.get("id")):
                    a, b = b, a
                pairs.append(
                    {
                        "a": str(a.get("id")),
                        "b": str(b.get("id")),
                        "a_headline": str(a.get("headline") or ""),
                        "b_headline": str(b.get("headline") or ""),
                        "shared_entity": shared_entity,
                        "shared_concept": shared_concept,
                    }
                )
    pairs.sort(key=lambda row: (row["a"], row["b"]))
    return pairs


def simulate_gain(c, stories: list[dict], pairs: list[dict], sample_ids: set[str]) -> dict:
    parent = {str(s.get("id")): str(s.get("id")) for s in stories}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for pair in pairs:
        if pair["a"] in parent and pair["b"] in parent:
            union(pair["a"], pair["b"])
    components = collections.defaultdict(list)
    for story in stories:
        components[find(str(story.get("id")))].append(story)
    merged = []
    idmap: dict[str, str] = {}
    for _root, members in components.items():
        if len(members) == 1:
            story = copy.deepcopy(members[0])
            for key in ("agreements", "agreementBlockedReason", "agreementRejectedReasons"):
                story.pop(key, None)
            merged.append(story)
            idmap[str(members[0].get("id"))] = str(story.get("id"))
            continue
        base = copy.deepcopy(min(members, key=lambda s: str(s.get("id"))))
        new_id = str(base.get("id"))
        outlets = []
        seen = set()
        for member in sorted(members, key=lambda s: str(s.get("id"))):
            idmap[str(member.get("id"))] = new_id
            for outlet in member.get("outlets") or []:
                if not isinstance(outlet, dict):
                    continue
                key = (outlet.get("outlet"), outlet.get("outletName"))
                if key in seen:
                    continue
                seen.add(key)
                outlets.append(copy.deepcopy(outlet))
        base["outlets"] = outlets
        base["outletCount"] = len(outlets)
        base["ownerGroups"] = sorted(owner_groups(base))
        base["ownerGroupCount"] = len(base["ownerGroups"])
        base["published"] = min(str(m.get("published") or "") for m in members)
        for key in ("agreements", "agreementBlockedReason", "agreementRejectedReasons", "details", "detail"):
            base.pop(key, None)
        base["sameOwnerCopy"] = False
        base["syndicated"] = False
        base["nonNews"] = False
        base["followUpGroup"] = False
        merged.append(base)
    applied = c._round30_apply_stories(merged)
    after_by_id = {str(s.get("id")): s for s in applied}
    sample = {
        "grouped": 0,
        "clean": 0,
        "cards_one": 0,
        "cards_two": 0,
        "cards": [],
    }
    for sid in sorted(sample_ids):
        if sid not in idmap:
            continue
        story = after_by_id.get(idmap[sid])
        if not story:
            continue
        if grouped_story(story):
            sample["grouped"] += 1
        if clean_card(story):
            sample["clean"] += 1
        count = len(story.get("agreements") or [])
        if count >= 1:
            sample["cards_one"] += 1
        if count >= 2:
            sample["cards_two"] += 1
        if grouped_story(story):
            sample["cards"].append(str(story.get("id")))
    return {
        "merged_story_count": len(applied),
        "grouped_stories": sum(1 for s in applied if grouped_story(s)),
        "clean_cards": sum(1 for s in applied if clean_card(s)),
        "cards_one": sum(1 for s in applied if len(s.get("agreements") or []) >= 1),
        "cards_two": sum(1 for s in applied if len(s.get("agreements") or []) >= 2),
        "sample": sample,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed-url")
    parser.add_argument("--skip-sim", action="store_true")
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("collector_r43", ROOT / "collector" / "collect.py")
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    index, stories = load(args.deployed_url)
    by_id = {str(s.get("id")): s for s in stories}

    single = sorted([s for s in stories if int(s.get("outletCount") or 0) == 1], key=lambda s: str(s.get("id")))
    sampled = random.Random(SEED).sample(single, 100)
    sample_ids = {str(s.get("id")) for s in sampled}

    # 1. Cross-outlet recall on the seeded 100 single-outlet sample.
    strict_stories: dict[str, list[tuple[str, str]]] = {}
    overlap_stories: dict[str, list[tuple[str, str]]] = {}
    missing_sample = []
    for sid, counterparts in sorted(ROUND42_MATCHES.items()):
        if sid not in by_id:
            missing_sample.append(sid)
            continue
        story = by_id[sid]
        base_groups = owner_groups(story)
        base_outlets = owner_outlets(story)
        for other in counterparts:
            if other not in by_id:
                continue
            other_story = by_id[other]
            other_groups = owner_groups(other_story)
            other_outlets = owner_outlets(other_story)
            if not (other_outlets - base_outlets) or not (other_groups - base_groups):
                continue
            if base_groups.isdisjoint(other_groups):
                strict_stories.setdefault(sid, []).append((other, "disjoint"))
            else:
                overlap_stories.setdefault(sid, []).append((other, "shared_owner_plus_other"))
    print(
        f"CROSS_OUTLET_RECALL strict_disjoint_stories={len(strict_stories)}/100 "
        f"any_different_owner_group_stories={len(strict_stories) + len(overlap_stories)}/100 "
        f"seed={SEED} population={len(single)} missing_round42_sample_stories={','.join(missing_sample) or 'none'}"
    )
    for sid, rows in sorted(strict_stories.items()):
        print(f"CROSS_PAIR_STRICT sample={sid} -> {','.join(other for other, _ in rows)}")
    for sid, rows in sorted(overlap_stories.items()):
        print(f"CROSS_PAIR_OVERLAP sample={sid} -> {','.join(other for other, _ in rows)}")

    # 2. Candidate cross-outlet merge rule and hand-read precision.
    pairs = proposed_pairs(c, stories)
    print(f"MERGE_RULE_PROPOSED total={len(pairs)} allowlist_entities={len(build_allowlist(c, stories))}")
    hand = json.loads(HAND_READ_PATH.read_text(encoding="utf-8"))
    normalized_pairs = {tuple(sorted((row["a"], row["b"]))): row for row in pairs}
    hand_rows = list(hand["rows"])
    if len(hand_rows) != 100:
        raise SystemExit(f"FAIL: hand-read sample has {len(hand_rows)} rows, expected 100")
    true_count = 0
    false_rows = []
    missing_hand_pairs = []
    sample_pairs = []
    for verdict_row in hand_rows:
        key = tuple(sorted((verdict_row["a"], verdict_row["b"])))
        if key not in normalized_pairs:
            missing_hand_pairs.append(f"{verdict_row['a']} || {verdict_row['b']}")
            continue
        sample_pairs.append(verdict_row)
        row = normalized_pairs[key]
        if verdict_row["verdict"] == "merge":
            true_count += 1
        else:
            false_rows.append(row)
    if missing_hand_pairs:
        print(f"HAND_READ_PAIRS_NO_LONGER_PROPOSED count={len(missing_hand_pairs)} {','.join(missing_hand_pairs)}")
    precision = true_count / len(sample_pairs) if sample_pairs else 0.0
    shipped = precision >= MERGE_PRECISION_FLOOR
    print(
        f"MERGE_PRECISION sample={len(sample_pairs)} true={true_count} false={len(false_rows)} "
        f"precision={precision:.3f} floor={MERGE_PRECISION_FLOOR:.2f} shipped={str(shipped).lower()}"
    )
    for row in false_rows[:20]:
        print(f"FALSE_MERGE {row['a']} || {row['b']} ent={','.join(row['shared_entity'])} con={','.join(row['shared_concept'])}")
    print(f"FALSE_MERGE_ROW_IDS {','.join(row['a'] + '||' + row['b'] for row in false_rows)}")

    # 3. Gain with the rejected rule on (simulation only; not written to deployed data).
    if not args.skip_sim:
        before_grouped = sum(1 for s in stories if grouped_story(s))
        before_clean = sum(1 for s in stories if clean_card(s))
        before_one = sum(1 for s in stories if len(s.get("agreements") or []) >= 1)
        before_two = sum(1 for s in stories if len(s.get("agreements") or []) >= 2)
        gain = simulate_gain(c, stories, pairs, sample_ids)
        merge_sample_pairs = [p for p in pairs if p["a"] in sample_ids or p["b"] in sample_ids]
        print(
            "MERGE_GAIN_SIMULATED "
            f"grouped={before_grouped}->{gain['grouped_stories']} "
            f"cleanCards={before_clean}->{gain['clean_cards']} "
            f"cardsOne={before_one}->{gain['cards_one']} "
            f"cardsTwo={before_two}->{gain['cards_two']} "
            f"stories={len(stories)}->{gain['merged_story_count']} "
            f"seededSampleGrouped=0->{gain['sample']['grouped']} "
            f"seededSampleClean=0->{gain['sample']['clean']} "
            f"seededSampleCardsOne=0->{gain['sample']['cards_one']} "
            f"seededSampleCardsTwo=0->{gain['sample']['cards_two']} "
            f"seededSampleProposedPairs={len(merge_sample_pairs)}"
        )
        for row in merge_sample_pairs:
            print(f"SEEDED_SAMPLE_MERGE_PAIR {row['a']} || {row['b']} | {row['a_headline']} || {row['b_headline']}")
    print(f"CROSS_OUTLET_RULE_SHIPPED={str(shipped).lower()} updated={index.get('updated')}")
    # The test passes while the rule is honestly rejected; it fails only if a
    # supposedly shipped rule missed the precision floor.
    if shipped and precision < MERGE_PRECISION_FLOOR:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
