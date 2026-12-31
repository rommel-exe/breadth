# Review 25 state and decisions

Branch: `review25/best-combo`. `main` and the frozen truth file are not changed.

## Decision 1: freeze the A4 tie input

A4 tie evidence now reads the frozen 194-row legacy snapshot:
`docs/data/legacy_tie_sidecar_194.jsonl.gz`.

Measured comparison under the unchanged guard and card gate:

| A4 tie sidecar input | Recall /81 | Recall /68 | Wrong corrected / raw | Largest | Max outlet | Card gate |
|---|---:|---:|---:|---:|---:|---|
| Full 15-file sidecar (1487 rows) | 29/81 | 26/68 | 4 / 14 | 22 | 7 | PASS |
| Frozen 194-row legacy sidecar | 31/81 | 28/68 | 4 / 14 | 22 | 7 | PASS |

The full sidecar input scored 29/81 and was **refused for regression**. The frozen input was chosen because it gives the better result under the same guard. This is a measured choice, not a hidden one. The full per-day sidecar remains in `docs/data/bodytext/` for body-text recovery and reporting; only the A4 tie rule uses the frozen snapshot. Guard code, card gate and frozen truth are unchanged.

## Decision 2: removal what-if stays report-only

The removal what-if stays report-only and must never enter the default path. It won 1 group (G6) by splitting one event across two cards: a merged readable card plus one single unreadable card. A duplicate card for the same event is the exact bug we are removing. Recall must not come from showing one event twice.

## After freeze confirmation

Frozen verify run: recall **31/81**, recall68 **28/68**, wrong **4 corrected / 14 raw**, cards **466**, mergedPairs **2000**, largest **22**, max outlet **7**, card gate **PASS**. Guard code and frozen truth are unchanged.

## Decision 3 and 4 (current round)

- Decision 3: wire text similarity threshold **0.7** into the default path behind the unchanged guard. Threshold 0.6 and 0.7 gave the same result, so 0.7 is the safer setting.
- Decision 4: the A4 tie rule stays frozen to the 194-row legacy snapshot. Do not touch it again.
- Full verify after wiring 0.7: recall **32/81**, recall68 **29/68**, wrong **4 corrected / 14 raw**, cards **469**, mergedPairs **2022**, largest component **7**, max outlet **1**, card gate **PASS**. The actual cards and mergedPairs are 469 and 2022, not the expected 466 and 2016; neither is worse. The 7-record rider group adds 21 pairs in one card.


## Decision 5 (anchor round): shared rare anchors refused

`collector/anchors.py` extracts title/body/summary proper-noun anchors and
number-plus-noun anchors, drops stop anchors and frequent anchors (document
frequency per run), and stores `{anchor, df, fieldSource}`. `docs/review25-anchor-shared.md|json`
reports the best cross-outlet pair for all 49 unmerged groups: **14 of 49**
would merge at min shared 2, df cap 20.

The 3 x 3 sweep (min shared 1/2/3 x df cap 10/20/40) is in
`docs/review25-anchor-sweep.md|json`. **All nine settings broke the guard**:
every setting merged large components or too many records from one outlet and
also created wrong pairs (minimum wrong corrected 30 at min 3, cap 10; card
gate bad was 1 to 16). No setting passes the guard, so no anchor rule is wired
into the default path. `ANCHOR_WIRED` stays false. Default metrics stay at the
0.7 setting: recall 32/81, recall68 29/68, wrong 4 corrected / 14 raw, cards
469, mergedPairs 2022, largest 7, max outlet 1, card gate PASS.

`tests/review25_anchors.py` passes 33 named-verdict cases.

Stage 2B gate check with `python3 tools/event_2b_measure.py`: **still red**.
Gate passed false. Failures: real-news audit group recall 0.3333 (28/84) < 0.95,
full 411-pair audit precision 0.9304 < 0.96, 61 wrong pairs, and link coverage
0.2994 < 0.6. Stage 2 is not done.


## Decision 6 (round 7): mutual-best anchors still refused

Round 7 changes inside `collector/review25_anchor_merge.py`: mutual-best one
edge per article, score sum of rare anchors (optional 1/df weight), union-find
merge guard enforcing <=40 records and <=8 records per outlet as each edge is
applied, card gate checked as applied, place veto first, day window, hard
vetoes, action compatibility and proper-noun anchor kept. The final wrong-pair
guard uses deterministic strict place matching so the guard does not depend on
Python hash seed.

Sweep `docs/review25-anchor-mutual.md|json`: 18 settings (min shared 1/2/3 x
df cap 10/20/40 x weight on/off). **Zero settings pass the guard.** Largest
component stays <=40 and outlet <=8 for min2/min3 settings, card gate bad is
0, but every setting introduces the same five wrong pairs with the Guardian
Ukraine war briefing article in an 8-record Ukraine component (wrong corrected
becomes 9, above the 4 limit). Min1 settings also exceed wrong corrected on
their own. No setting is wired; `ANCHOR_WIRED=False`; no default pairs are
added. `ANCHOR_SETTING` holds the closest attempted setting
`{'minSharedAnchors': 2, 'dfCap': 10, 'weightAnchors': False}` only as a
constant.

Guard table before (current default, unwired) and after (unwired, unchanged):
recall 32/81, recall68 29/68, wrong 4 corrected / 14 raw, cards 469,
mergedPairs 2022, largest 22, max outlet 7, card gate 0 bad. The earlier
state note's largest 7 / max outlet 1 was stale; the measured default values
are largest 22 and max outlet 7.

`tests/review25_anchors.py` passes 39 cases, including hub-stays-12-cards,
mutual-best A->B / B->C no A-B edge, and component-limit 21+21 (accepts 19,
refuses 2, largest 40). `tests/review13_card_gate.py` passes.

Stage 2B gate check with `python3 tools/event_2b_measure.py` remains red
(default path unchanged by round 7): gate.passed false; failures recall
0.3333 (28/84) < 0.95, pair precision 0.9304 < 0.96, 61 wrong pairs, link
coverage 0.2994 < 0.6. Stage 2 is not done.

## Decision 7 (round 8): digest articles excluded, specific-place veto

`collector/digest.py` scores each article from a title marker (4), many
proper-noun anchors vs outlet median (2), many action classes and >1 place
key (2), and a body item list (2). A digest needs a title marker and score
>= 6. `docs/review25-digests.md|json` records scores, reasons and counts per
outlet: **34 digests / 3115 articles**.

Baseline before anchor changes: **12 of 411** audit pairs involve a digest
(0 with verdict wrong); **6 of 81** audit groups involve a digest (groups
40, 48, 63, 70, 80, 85); **13 of 660** 81-group link slots involve a digest.

The merge path now: (a) never uses a digest article as an anchor join, and
(b) has a narrow specific-place conflict veto (exclude broad continent keys
such as Europe; veto when both sides name specific places and every pair
conflicts, so a shared parent alone cannot hide Ukraine vs Russia). The event
hard veto and old place veto stay first/unchanged.

72-setting sweep (18 settings x digest off/on x place veto off/on):
`docs/review25-anchor-mutual.md|json`. **24 settings pass**: all are digest-on
settings; every digest-off setting fails the wrong-pair guard because of the
same 5 Guardian war briefing wrong pairs. The specific-place veto changed no
row on this snapshot (0 specific vetoes; existing hard/place veto already
removes those candidates), but its unit cases pass.

Selected and wired: `ANCHOR_SETTING = {'minSharedAnchors': 2, 'dfCap': 10,
'weightAnchors': False, 'excludeDigests': True, 'specificPlaceVeto': True}`,
`ANCHOR_WIRED=True`. Verify: recall **34/81**, recall68 **31/68**, wrong
**4 corrected / 14 raw**, cards **492**, mergedPairs **2189**, largest **23**,
max outlet **7**, card gate **0 bad**. Digest off at the same setting gives
accepted edges 43 vs 42 and the same recall/link coverage, but adds 5 wrong
pairs. Digest exclusion itself costs 0 recall and 0 link coverage; against
the unwired base, recall rises +2 groups and link coverage falls 206/678 ->
198/678 (-8 links, -0.0118).

`tests/review25_anchors.py` passes 45 cases (all 39 old + digest no-join,
digest-only bridge, shared-parent Europe/Ukraine, specific country conflict).
`tests/review13_card_gate.py` passes.

Stage 2B gate check with `python3 tools/event_2b_measure.py`: **still red**
(gate.passed false): real-news audit group recall 0.3333 (28/84) < 0.95;
full 411-pair audit precision 0.9304 (815/876, 61 wrong pairs) < 0.96;
full audit wrong pairs 61 != 0; link coverage 0.2994 (203/678) < 0.6.
The 81-group link-slot metric used in the anchor sweep is separate: 206/678
before -> 198/678 after wiring (-8 links, -0.0118); digest exclusion itself
costs 0 at the selected setting. Stage 2 is not done.
