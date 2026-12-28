#!/usr/bin/env python3
"""Round 24 fact distinctness gate.

Checks every clean card: no two shared facts repeat the same claim by word
overlap, every fact is a full sentence with a subject and verb, and column
voice is rejected unless it sits inside a direct quote. Also checks the six
audited fact fixes and the helper on synthetic failing lines.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r24_facts", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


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
    c = load_collector()
    clean = clean_cards()
    by_id = {str(s.get("id")): s for s in clean}
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    check("clean card count is 98", len(clean) == 98, str(len(clean)))
    fact_total = 0
    for story in clean:
        sid = str(story.get("id"))
        facts = [str(f) for f in (story.get("sharedFacts") or []) if str(f).strip()]
        for index, fact in enumerate(facts):
            fact_total += 1
            check("fact full sentence with subject and verb " + sid, c._round24_fact_full_sentence(fact), fact)
            check("fact has no unquoted column voice " + sid, not c._round24_fact_column_voice(fact), fact)
            for prior in facts[:index]:
                check("no duplicate fact claim " + sid, not c._round24_fact_duplicate(fact, prior), fact + " || " + prior)

    # Synthetic gate proof: reject the audited bad lines.
    check("gate rejects fragment with no subject", not c._round24_fact_full_sentence("Part of its broad closure program, which will see 23 of its 28 stores closed by the end of January."))
    check("gate rejects column voice", c._round24_fact_column_voice("The Sydney Roosters have landed another major blow and delivered fans the ultimate Christmas gift."))
    check("gate rejects column opinion", c._round24_fact_column_voice("It is no great surprise that Socceroos coach Tony Popovic has opted to depart the role."))
    check("gate allows column phrase inside a direct quote", "ultimate Christmas gift" in 'He called the deal the "ultimate Christmas gift".' and not c._round24_fact_column_voice('He called the deal the "ultimate Christmas gift".'))
    check("gate accepts full factual sentence", c._round24_fact_full_sentence("The closures are part of a broad program that will see 23 of its 28 stores closed by the end of January."))
    check("overlap gate rejects repeated claim wording",
          c._round24_fact_duplicate(
              "Tony Popovic steps down to leave FA scrambling to find new Socceroos coach.",
              "It is no great surprise that Socceroos coach Tony Popovic has opted to depart the role and left FA scrambling.",
          ))

    # Audited fixes.
    check("s_e765 duplicate store closure fact dropped", len(by_id["s_e765a9b52e55"]["sharedFacts"]) == 4 and sum("nine" in f.lower() for f in by_id["s_e765a9b52e55"]["sharedFacts"]) == 1, str(by_id["s_e765a9b52e55"]["sharedFacts"]))
    check("s_e765 fact 6 is a full sentence", all(c._round24_fact_full_sentence(f) for f in by_id["s_e765a9b52e55"]["sharedFacts"]), str(by_id["s_e765a9b52e55"]["sharedFacts"]))
    check("s_8ed opinion and headline-restating facts dropped", len(by_id["s_8ed867c005ef"]["sharedFacts"]) == 2 and all(c._round24_fact_full_sentence(f) and not c._round24_fact_column_voice(f) for f in by_id["s_8ed867c005ef"]["sharedFacts"]), str(by_id["s_8ed867c005ef"]["sharedFacts"]))
    check("s_20bf column voice replaced", all(not c._round24_fact_column_voice(f) and "major blow" not in f.lower() and "ultimate christmas gift" not in f.lower() for f in by_id["s_20bfca2bd422"]["sharedFacts"]), str(by_id["s_20bfca2bd422"]["sharedFacts"]))
    check("s_0d5c fact names Lifestyle Camper Trailers", all("Lifestyle Camper Trailers" in f for f in by_id["s_0d5c39a2b30a"]["sharedFacts"]), str(by_id["s_0d5c39a2b30a"]["sharedFacts"]))
    check("s_190 duplicate claim removed", len(by_id["s_1907421d711c"]["sharedFacts"]) == 1, str(by_id["s_1907421d711c"]["sharedFacts"]))
    check("s_974 fact has subject and verb", len(by_id["s_974cec562884"]["sharedFacts"]) == 1 and c._round24_fact_full_sentence(by_id["s_974cec562884"]["sharedFacts"][0]) and not by_id["s_974cec562884"]["sharedFacts"][0].startswith("US ‘unable"), str(by_id["s_974cec562884"]["sharedFacts"]))

    if failures:
        print(f"Round 24 fact distinctness gate FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:40]:
            print(" -", item)
        return 1
    print(f"Round 24 fact distinctness gate PASS: {checks} checks; 98 clean cards; {fact_total} shared facts; duplicate, sentence and column-voice gates active; 6 audited fact cards fixed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
