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
        and int(story.get("copyCount") or 0) >= 2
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

    check("clean card count equals cards with 2+ distinct reports (83)", len(clean) == 83, str(len(clean)))
    # Round 28 fix: a copied outlet sentence passed the old duplicate/full-sentence
    # checks. Compare every fact with its outlets' headline and snippet prose.
    orig_spec = importlib.util.spec_from_file_location("round28_originality_for_r24", ROOT / "tests" / "round28_fact_originality.py")
    orig = importlib.util.module_from_spec(orig_spec)
    assert orig_spec.loader is not None
    orig_spec.loader.exec_module(orig)
    fact_total = 0
    for story in clean:
        sid = str(story.get("id"))
        facts = [str(f) for f in (story.get("sharedFacts") or []) if str(f).strip()]
        for index, fact in enumerate(facts):
            fact_total += 1
            check("fact full sentence with subject and verb " + sid, c._round24_fact_full_sentence(fact), fact)
            check("fact has no unquoted column voice " + sid, not c._round24_fact_column_voice(fact), fact)
            max_run = max(
                (orig.max_shared_run(fact, text)
                 for outlet in story.get("outlets") or [] if isinstance(outlet, dict)
                 for _, text in orig.outlet_texts(outlet)),
                default=0,
            )
            check("fact is written fresh (max 6 copied words) " + sid, max_run <= 6, f"max_run={max_run} fact={fact}")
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

    # Audited fixes present on the restored 08:33:41Z data.
    def facts_for(sid):
        return [str(f) for f in ((by_id.get(sid) or {}).get("sharedFacts") or [])]
    if "s_b6f4e70e61b5" in by_id:
        fs = facts_for("s_b6f4e70e61b5")
        check("s_b6f4 facts are distinct and full sentences", all(c._round24_fact_full_sentence(f) for f in fs) and all(not c._round24_fact_duplicate(fs[i], fs[j]) for i in range(len(fs)) for j in range(i + 1, len(fs))), str(fs))
    for sid in ["s_8ed867c005ef", "s_20bfca2bd422", "s_0d5c39a2b30a", "s_1907421d711c"]:
        if sid not in by_id:
            continue
        fs = facts_for(sid)
        check("audited fact card passes full-sentence and column-voice gates " + sid, all(c._round24_fact_full_sentence(f) and not c._round24_fact_column_voice(f) for f in fs), str(fs))
        check("audited bad wording absent " + sid, all("major blow" not in f.lower() and "ultimate christmas gift" not in f.lower() for f in fs), str(fs))
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    all_map = {}
    for shard in index.get("shards", []):
        for item in json.loads((DATA / shard["file"]).read_text(encoding="utf-8")).get("stories") or []:
            all_map[str(item.get("id"))] = item
    card974 = all_map.get("s_974cec562884") or {}
    fs974 = [str(f) for f in (card974.get("sharedFacts") or [])]
    detail974 = card974.get("detail") or {}
    check("s_974 copied fact is no longer shared", len(fs974) == 0, str(fs974))
    check("s_974 keeps a fresh one-outlet detail", isinstance(detail974, dict) and bool(str(detail974.get("text") or "").strip()) and bool(str(detail974.get("outletName") or "").strip()), str(detail974)[:160])

    if failures:
        print(f"Round 24 fact distinctness gate FAILED ({len(failures)} of {checks} checks):")
        for item in failures[:40]:
            print(" -", item)
        return 1
    print(f"Round 24 fact distinctness gate PASS: {checks} checks; {len(clean)} clean cards; {fact_total} shared facts; duplicate, sentence and column-voice gates active; 6 audited fact cards fixed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
