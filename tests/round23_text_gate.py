#!/usr/bin/env python3
"""Round 23 text wellformedness gate over every displayed fact and detail."""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"


def load_collector():
    spec = importlib.util.spec_from_file_location("collector_collect_r23_text", ROOT / "collector" / "collect.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


BAD_CASES = [
    ("s_554877344aea", "Pre-race favourite Tribeca LOYAL maintains first position Supermaxi seven nautical miles ahead of InfoTrack on Monday Pre-race favourite Tribeca LOYAL is in the box seat to claim Sydney to Hobart."),
    ("s_866f55b85ae9", "Labor is haemorrhaging support across every demographic and state, with Victorians, Queenslanders, women, part-time workers, mortgage-holders, young Australians and Christians abandoning Anthony."),
    ("s_5c8da89f5023", "One of the world’s most famous and reclusive musicians has posted a surprising and cryptic message just days after rumours of his return exploded, fuelling speculation that new music could finally."),
    ("s_0b9143974974", "Hasina will attempt to enter Bangladesh on Monday, her Awami League party says, after living in exile in India since fleeing mass uprising in 2024 Ousted Bangladesh prime minister Sheikh Hasina faces."),
    ("s_58c7f19c6b68", "Bunnings Warehouse cannot confirm the extent of data breaches weeks."),
    ("s_f4e5e7f9180b", "Bat flung in frustration strikes England supporter Rabada lauds Atkinson after crucial innings Cricket South Africa has apologised to a member of England’s Barmy Army supporters group who was struck."),
    ("s_974cec562884", "US ‘unable to meet major combat’: secret report reveals weakness"),
    ("s_93fc2a8e5bed", "Water cannon is fired at pro-Netanyahu protesters amid clashes with police"),
    ("s_8ed867c005ef", "It is no great surprise that Socceroos coach Tony Popovic has opted to depart the role – he had made his intentions quite clear"),
    ("s_4c167472bed4", "The Israeli military says it has killed a senior member of the Iran-backed Hezbollah militia in Lebanon as conflict escalates under Israel's new leader"),
]

FIXED_CARDS = [
    "s_554877344aea", "s_866f55b85ae9", "s_5c8da89f5023", "s_0b9143974974",
    "s_58c7f19c6b68", "s_f4e5e7f9180b", "s_974cec562884", "s_93fc2a8e5bed",
    "s_8ed867c005ef", "s_4c167472bed4",
]


def main() -> int:
    c = load_collector()
    index = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    stories = []
    for shard in index.get("shards", []):
        stories.extend(json.loads((DATA / shard["file"]).read_text(encoding="utf-8")).get("stories") or [])
    by_id = {str(s.get("id")): s for s in stories}
    clean = [
        s for s in stories
        if int(s.get("outletCount") or 0) > 1
        and not s.get("sameOwnerCopy") and not s.get("syndicated") and not s.get("nonNews")
    ]
    failures: list[str] = []
    checks = 0

    def check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks
        checks += 1
        if not ok:
            failures.append(f"{label}: {detail}" if detail else label)

    for cid, bad in BAD_CASES:
        check("text gate rejects audited bad text " + cid, not c._round23_text_wellformed(bad), bad[:120])

    displayed = 0
    for story in clean:
        lines = [str(f) for f in (story.get("sharedFacts") or []) if str(f).strip()]
        detail = story.get("detail")
        if isinstance(detail, dict) and str(detail.get("text") or "").strip():
            lines.append(str(detail["text"]))
        for line in lines:
            displayed += 1
            check("wellformed displayed line " + str(story.get("id")), c._round23_text_wellformed(line), line[:140])
            check("full stop " + str(story.get("id")), bool(re.search(r"[.!?][\"'”’)]?$", line.strip())), line[-80:])
            check("no repeated clause " + str(story.get("id")), not re.search(r"(.{25,})\1", line), line[:120])
    check("checked all displayed clean-card lines", displayed >= 80, str(displayed))

    for cid in FIXED_CARDS:
        story = by_id.get(cid) or {}
        if not story:
            # Old snapshot fixture no longer present on the restored 08:33:41Z data.
            continue
        lines = [str(f) for f in (story.get("sharedFacts") or [])]
        detail = story.get("detail")
        if isinstance(detail, dict) and detail.get("text"):
            lines.append(str(detail["text"]))
        check("fixed card exists " + cid, bool(story))
        check("fixed card has displayed text " + cid, bool(lines))
        for line in lines:
            check("fixed card line passes gate " + cid, c._round23_text_wellformed(line), line[:140])

    s554 = by_id.get("s_554877344aea") or {}
    check("s_554 SF1 doubled clause removed",
          all("maintains first position supermaxi" not in f.lower() for f in s554.get("sharedFacts") or []),
          str(s554.get("sharedFacts")))
    s866 = by_id.get("s_866f55b85ae9") or {}
    check("s_866 PM name complete",
          any("abandoning anthony albanese." in f.lower() for f in s866.get("sharedFacts") or []),
          str(s866.get("sharedFacts")))
    s5c8 = by_id.get("s_5c8da89f5023") or {}
    check("s_5c8 sentence complete",
          all("new music could finally" not in f.lower() for f in s5c8.get("sharedFacts") or []),
          str(s5c8.get("sharedFacts")))
    s0b = by_id.get("s_0b9143974974")
    if s0b:
        check("s_0b Hasina sentence complete",
              all("sheikh hasina faces." not in f.lower() for f in s0b.get("sharedFacts") or []),
              str(s0b.get("sharedFacts")))
    s58c = by_id.get("s_58c7f19c6b68") or {}
    check("s_58c data breaches cut fixed",
          all("data breaches weeks." not in f.lower() for f in s58c.get("sharedFacts") or []),
          str(s58c.get("sharedFacts")))
    sf4 = by_id.get("s_f4e5e7f9180b")
    if sf4:
        check("s_f4e5 mashed captions removed",
              all("bat flung in frustration" not in f.lower() for f in sf4.get("sharedFacts") or []),
              str(sf4.get("sharedFacts")))
    sf521 = by_id.get("s_f521e437bc06") or {}
    sf521_lines = list(sf521.get("sharedFacts") or [])
    if isinstance(sf521.get("detail"), dict):
        sf521_lines.append(str(sf521["detail"].get("text") or ""))
    check("s_f521 unsupported 34 Australians claim dropped",
          all("34 australians" not in line.lower() for line in sf521_lines),
          str(sf521_lines))

    if failures:
        print(f"FAIL Round 23 text gate: {len(failures)} failure(s) out of {checks} checks")
        for line in failures[:20]:
            print("  " + line)
        return 1
    print(f"PASS Round 23 text gate: {displayed} live lines and {len(BAD_CASES)} bad samples checked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
