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

## Decision 8 (round 9): anchor hand-read truth frozen, anchors unwired

Ruling from hand-read: the round-8 setting passed the old guard but 29 of 163
added pairs are wrong because the used anchor was a body mention, not the
topic. `ANCHOR_WIRED=False` again; the place veto stays in code.

Frozen truth: `docs/event-2b-anchor-pairs-truth.csv` (same bytes as the
hand-read attachment) plus `docs/event-2b-anchor-pairs-truth.json`.
SHA-256: `fd6d728aaa3e1526a150137e465796bf8fcebf62d74dad83744534c8da262ff2`.
Labels: same_event 119, wrong 29, unclear 15 (total 163).

## Round 9 result: prominence + non-event detector, new setting wired

Frozen truth scored for the anchor path too:

- `docs/event-2b-anchor-pairs-truth.csv` sha256
  `fd6d728aaa3e1526a150137e465796bf8fcebf62d74dad83744534c8da262ff2`
  (same bytes as the hand-read attachment), and
  `docs/event-2b-anchor-pairs-truth.json` with verdicts, URLs and anchors.
  Labels as given: same_event 119, wrong 29, unclear 15. The CSV byte match
  confirms the attachment order and labels. One wording note: the Man
  City/Brighton vs "10 things" pair is idx 85 and the CSV labels it
  `unclear`, while the message names it as a wrong example; labels were not
  changed.

Prominence at the round-8 candidate setting (minSh 2, dfCap 10, weight off,
specific-place veto on; truth precision = same_event / (same_event + wrong),
wrong = matched truth pairs labelled wrong; recall is the 81-group sweep):

| Prominence | Non-event exclusion | Recall /81 | Truth matched | same_event | wrong | unclear | Truth precision | Truth wrong idx |
|---|---|---:|---:|---:|---:|---:|---:|---|
| title only | off | 32/81 | 6 | 3 | 2 | 1 | 0.6000 | 135, 142 |
| title + 300 | off | 32/81 | 29 | 16 | 8 | 5 | 0.6667 | 118, 119, 120, 133, 135, 140, 142, 145 |
| title + 600 | off | 33/81 | 37 | 18 | 12 | 7 | 0.6000 | 1, 118, 119, 120, 124, 129, 133, 135, 140, 142, 145, 146 |
| title only | on | 32/81 | 6 | 3 | 2 | 1 | 0.6000 | 135, 142 |
| title + 300 | on | 32/81 | 16 | 13 | 2 | 1 | 0.8667 | 135, 142 |
| title + 600 | on | 33/81 | 20 | 15 | 2 | 3 | 0.8824 | 135, 142 |

Prominence kills the body-mention majority (title+300 removes 21 of 29 wrong
pairs with non-event off; title+600 removes 17; title only removes 27) but
costs most of the 119 same_event pairs (matched same_event 16/18/3). The
remaining wrong pairs under prominence + non-event exclusion are the Qantas
Las Vegas vs VietJet pair (135, 142).

Non-event detector (`collector/digest.py`, full report in
`docs/review25-non-events.md|json`): 235 of 3115 articles flagged, including
the 34 old digests. Wrong pairs removed per rule (either article flagged):
quiz 1 (idx 75); listicle 4 (idx 2, 17, 82, 98); opinion/analysis 14
(idx 1, 52, 101, 102, 118, 119, 120, 124, 129, 133, 140, 145, 146, 160);
existing digest 0. Union 19 of 29 wrong pairs; same_event cost 1 pair (idx 15)
from the opinion/analysis rule. Non-event articles and cards holding them
cannot take an anchor edge.

108-row round-9 sweep (`docs/review25-anchor-round9.md|json`):
18 settings x 3 prominence variants x non-event exclusion off/on, place veto
fixed on. Guard passed 78 rows; truth passed 7 rows; both tests passed 4
rows (all minSh 3, dfCap 10, non-event exclusion on, place veto on):

| Weight | Prominence | Accepted edges | Recall /81 | Recall /68 | Truth matched | same_event | wrong | unclear | Truth precision | Guard wrong/comp/outlet/card |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| on | title+300 | 1 | 32/81 | 29/68 | 1 | 1 | 0 | 0 | 1.0000 | 4 / 22 / 7 / 0 |
| off | title+300 | 1 | 32/81 | 29/68 | 1 | 1 | 0 | 0 | 1.0000 | 4 / 22 / 7 / 0 |
| on | title+600 | 9 | 33/81 | 30/68 | 14 | 12 | 0 | 2 | 1.0000 | 4 / 22 / 7 / 0 |
| off | title+600 | 8 | 33/81 | 30/68 | 13 | 11 | 0 | 2 | 1.0000 | 4 / 22 / 7 / 0 |

Selected and wired (`ANCHOR_WIRED=True`):
`ANCHOR_SETTING = {'minSharedAnchors': 3, 'dfCap': 10,
'weightAnchors': False, 'excludeDigests': True, 'excludeNonEvents': True,
'specificPlaceVeto': True, 'prominenceChars': 600}`.
The `split_mixed_cards` default path passes prominence 600 and non-event
exclusion. The place veto stays wired in code.

Truth before round 9 (round-8 setting, full anchors): all 163 added pairs
matched, 119 same_event / 29 wrong / 15 unclear; precision 0.8039
(119/148), strict precision 0.7301 (119/163), wrong 29/163.
Truth after (wired setting): 13 of 163 matched, 11 same_event / 0 wrong /
2 unclear; precision 1.0000 (11/11), strict precision 0.8462 (11/13), wrong
0/163; recall 33/81 (recall68 30/68).

Verify with the wired default path (`python3
tools/event2b_review10_verify.py`): cards **474**, mergedPairs **2040**,
recall **33/81**, recall68 **30/68**, wrong **4 corrected / 14 raw**, largest
**22**, max outlet **7**, card gate **0 bad**. The four guard gate numbers:
wrong corrected **4 <= 4**, largest component **22 <= 40**, max outlet
**7 <= 8**, card gate bad **0**. `tests/review25_anchors.py` passes **51
cases** (45 existing + 4 wrong examples + titled anchor join + body-only
anchor rejection); `tests/review13_card_gate.py` passes.

Stage 2 stays not done. The earlier Stage 2B measure remains red; do not
claim Stage 2 completion.

## Round 10: anchor switch off; subject prominence, honest truth labels and fixed bar

1. `ANCHOR_WIRED=False` at commit `47392a4` (pushed first). The round-9
   setting is not active.

2. Truth reconciliation. The attachment bytes are SHA-256
   `fd6d728aaa3e1526a150137e465796bf8fcebf62d74dad83744534c8da262ff2`.
   That attachment line 85 reads `85,unclear,...`, not `wrong`. Per the
   explicit round-10 instruction I relabelled idx 85 to `wrong`; all other
   rows already match the attachment. The scoring file therefore has SHA-256
   `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b`
   and counts 119 same_event, 30 wrong, 14 unclear (not the stated 29/15,
   because no other label was changed without evidence). I did not force the
   counts. If another row is meant to be unclear, send the row or corrected
   attachment.

3. Subject prominence (`collector/anchors.py`): an anchor counts only when it
   is the subject of both articles: (a) appears in the headline, (b) is in
   the head phrase of the main-verb clause in the lede, or (c) recurs at
   least twice as a noun phrase in the first three paragraphs. Lede falls
   back to the summary only when stored body text is empty. Place veto and
   non-event exclusion stay on.

   Component scoring at the round-8 candidate setting (minSh 2, dfCap 10,
   weight off; place/non-event on):

   | Component | Accepted /163 | Coverage | same | wrong | unclear | Strict precision | Whole-set strict | Wrong refused | same cost | Recall /81 |
   |---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
   | headline | 1 | 0.0061 | 0 | 0 | 1 | 0.0000 | 0.0000 | 30 | 119 | 32/81 |
   | lede_head | 0 | 0.0000 | 0 | 0 | 0 | 0.0000 | 0.0000 | 30 | 119 | 32/81 |
   | repeated | 1 | 0.0061 | 1 | 0 | 0 | 1.0000 | 0.0061 | 30 | 118 | 33/81 |
   | subject_any | 5 | 0.0307 | 4 | 0 | 1 | 0.8000 | 0.0245 | 30 | 115 | 33/81 |

   Best coverage row per component (all guard pass; strict = same / accepted,
   unclear not proven; wrong refused out of 30 where 29 was the original
   wrong list plus relabelled idx 85):

   | Component | Setting | Accepted /163 | Strict | Whole-set strict | same | wrong | unclear | Wrong refused | same cost | Recall /81 | Recall /68 |
   |---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
   | headline | min1 cap40 weight on | 29 | 0.8621 | 0.1534 | 25 | 2 (135,142) | 2 | 28 | 94 | 34/81 | 31/68 |
   | lede_head | min1 cap20 weight on | 10 | 1.0000 | 0.0613 | 10 | 0 | 0 | 30 | 109 | 32/81 | 29/68 |
   | repeated | min1 cap40 weight off | 43 | 0.8837 | 0.2331 | 38 | 4 (3,110,135,142) | 1 | 26 | 81 | 33/81 | 30/68 |
   | subject_any | min1 cap10 weight on | 43 | 0.8605 | 0.2270 | 37 | 2 (135,142) | 4 | 28 | 82 | 33/81 | 30/68 |

   Of the original 29 wrong rows (excluding idx85), headline refuses 27,
   lede_head 29, repeated 25, subject_any 27. Same-event cost is the 119
   same_event truth pairs refused. Non-event refuses idx85 itself.

4. 72-row subject sweep (`docs/review25-anchor-round10.md|json`):
   3 minSh x 3 dfCap x 2 weight x 4 subject modes; place veto and non-event
   exclusion fixed on. Guard pass 72 rows; truth bar pass 0; recall bar pass
   2; coverage bar pass 0; **all-bar pass 0**. Maximum coverage is 43/163
   (26.4%) with strict precision 0.8837 (repeated) or 0.8605 (subject_any).
   No setting reaches coverage >= 100/163, so the fixed bar is not met and
   **nothing is wired** (`ANCHOR_WIRED=False`). Best guard numbers remain
   wrong corrected 4, component <= 24, outlet 7, card gate 0 bad, but truth
   coverage and strict precision fail.

5. Non-event correction and tests: removed the `verdict` summary cue that
   wrongly flagged idx 15; per-rule wrong removal is now quiz 1 (75),
   listicle 5 (2,17,82,85,98), opinion/analysis 14 (1,52,101,102,118,119,
   120,124,129,133,140,145,146,160), digest 0; union 20/30, same_event cost
   0. `tests/review25_anchors.py` passes **55 cases** (45 old + 4 round-9 +
   idx85 list/match, Qantas/VietJet 135/142, idx15 same_event, headline vs
   body-only mention).

6. `tools/event_2b_measure.py` completed (exit 0) on the current head with
   the real gate report, gate **passed false**:
   - real-news audit group recall **0.3333 (28/84)** < 0.95;
   - full 411-pair audit precision **0.9304 (815/876, 61 wrong pairs)** < 0.96;
   - full audit wrong pairs **61** != 0;
   - link coverage **0.2994 (203/678)** < 0.6.
   Stage 2 remains not done.
