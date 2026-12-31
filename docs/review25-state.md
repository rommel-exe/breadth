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

## Round 11: one evidence score; fixed bar fails, nothing wired

1. Truth frozen. `docs/event-2b-anchor-pairs-truth-frozen.md` records the
   frozen labels 119 same_event / 30 wrong / 14 unclear, idx85 wrong, and
   SHA-256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b`.
   No label changed in round 11. The frozen note carries the rule that a
   later round reports a suspected label error and stops instead of editing.

2. Built `collector/review25_evidence_score.py` and
   `tools/review25_evidence_round11.py` (report:
   `docs/review25-evidence-round11.json|md`). One linear score per
   cross-outlet candidate pair uses: anchor in headline, anchor in lede
   subject, anchor repeated in first three paragraphs, best text similarity
   from `collector/text_similarity.py` (max of title, summary and combined
   TF-IDF cosine), shared specific place, shared named person, shared
   organisation, day gap in days, and action compatibility one-hot (same,
   compatible, incompatible, unknown). Non-event on either card/article and
   specific place conflict are hard vetoes, never scored and never joined.
   Candidate universe: 2,730,501 cross-outlet pairs inside 72 hours scanned;
   134,563 candidate pairs after vetoes. Truth hard veto: non-event card veto
   excludes 29/163 truth pairs (3 same_event, 20 wrong, 6 unclear); specific
   place conflict excludes 0. Eligible cross-outlet training rows: 125 (107
   same_event, 10 wrong, 8 unclear); 9 same-outlet truth pairs excluded.

3. Final all-truth logistic weights (raw scale, deterministic L2=0.05):
   anchor_headline 0.855478, anchor_lede_subject 0.908834, anchor_repeated
   0.846292, text_similarity 1.132010, shared_specific_place 0.572806,
   shared_named_person 0.908168, shared_organisation -1.988724, day_gap_days
   0.157491, action_same 0.458525, action_compatible -0.514536,
   action_incompatible 0.000000, action_unknown -0.398223; intercept
   0.638882; selected threshold 1.792251243959037. Max zero-content score at
   text floor 1.210608, below the threshold. Weights and threshold are stored
   in the module as `ROUND11_*`; `EVIDENCE_SCORE_WIRED=False`.

4. Parity split and bar result (threshold tuned on train half only to maximize
   accepted truth pairs with strict precision >= 0.95; ties pick higher
   threshold; held-out half scored once):

   | Model | Train rows | Threshold | Whole truth accepted / strict / wrong / unclear | Held-out half accepted / strict / wrong / unclear | Engine recall /81 | Recall /68 | Wrong corrected | Guard fail |
   |---|---:|---:|---|---|---|---:|---:|---:|---|
   | even parity train | 61 (55 same, 6 other) | 1.625565 | 87 / 0.9655 / 2 / 1 | odd: 40 / 0.9750 / 1 / 0 | 41/81 | 38/68 | 1153 | wrong > 4 |
   | odd parity train | 64 (52 same, 12 other) | 1.585779 | 95 / 0.9368 / 4 / 2 | even: 51 / 0.9216 / 2 / 2 | 46/81 | 42/68 | 1145 | wrong > 4 |
   | all truth (in-sample) | 125 (107 same, 18 other) | 1.792251 | 91 / 0.9560 / 2 / 2 | even 48 / 0.9375; odd 43 / 0.9767 | 43/81 | 39/68 | 923 | wrong > 4 |

   Every row has component <= 40, max outlet <= 8 and card gate 0 bad.
   Fixed bar fails on all:
   - even-train model: whole coverage 87 < 100; held-out odd coverage 40 < 50;
     wrong corrected 1153 > 4; whole/held-out bars also fail guard wrong.
   - odd-train model: whole coverage 95 < 100, whole strict 0.9368 < 0.95;
     held-out even strict 0.9216 < 0.95; wrong corrected 1145 > 4; held-out
     coverage 51 clears 50 but strict and guard fail.
   - all-truth model: whole coverage 91 < 100 (55.8%); strict 0.9560 passes;
     wrong truth pairs joined 2 <= 8 passes; recall 43/81 >= 34 and recall68
     39/68 >= 30 pass; component 40, outlet 8, card gate 0 pass; guard wrong
     923 > 4 fails.
   Best achievable edge-guarded whole coverage with strict >= 0.95 is 91/163
   (same as selected all-truth threshold); even relaxing strict, maximum
   edge-guarded coverage is 97/163 (strict 0.9278, 4 wrong, 3 unclear), still
   below the 100 coverage bar. Guard wrong corrected is 1153/1145/923 at the
   selected thresholds, far above 4. No special case for any pair was added.
   **Nothing wired.**

5. Feature contributions on the 125 eligible training rows (weight; mean
   score contribution same_event vs wrong/unclear; active counts same/non):
   anchor_headline 0.855478 (0.49570 vs 0.23763; 62/5);
   anchor_lede_subject 0.908834 (0.07644 vs 0.00000; 9/0);
   anchor_repeated 0.846292 (0.15028 vs 0.04702; 19/1);
   text_similarity 1.132010 (0.27493 vs 0.20279; 105/15);
   shared_specific_place 0.572806 (0.16060 vs 0.06365; 30/2);
   shared_named_person 0.908168 (0.41589 vs 0.10091; 49/2);
   shared_organisation -1.988724 (-0.13010 vs -0.77339; 7/7);
   day_gap_days 0.157491 (0.07093 vs 0.08570; 107/18);
   action_same 0.458525 (0.38139 vs 0.33116; 89/13);
   action_compatible -0.514536 (-0.01443 vs -0.05717; 3/2);
   action_incompatible 0.000000 (0.00000 vs 0.00000; 0/0);
   action_unknown -0.398223 (-0.05583 vs -0.06637; 15/3);
   intercept 0.638882. Shared organisation has the strongest weight and is
   the main wrong-pair penalty; anchors, person and place are positive but
   coverage still stops at 91 because many same-event pairs lack direct
   eligible features and hard vetoes remove 29 truth pairs.

6. Tests: `tests/review25_evidence_score.py` passes 4 cases (list articles
   "10 things"/"time capsule"/quiz never join a report; box office story vs
   film review mentioning same studio never joins; same prominent name with
   different specific places never joins due to conflict veto; weak-anchor
   same-event pair with strong text and same specific place joins).
   `tests/review25_anchors.py` passes 55 cases. py_compile passes for the
   module, tool and tests.
7. Real gate at end: `python3 tools/event_2b_measure.py` completed (exit 0)
   on this head; gate **passed false**:
   - real-news audit group recall **0.3333 (28/84)** < 0.95;
   - full 411-pair audit precision **0.9304 (815/876, 61 wrong pairs)** < 0.96;
   - full audit wrong pairs **61** != 0;
   - link coverage **0.2994 (203/678)** < 0.6.
   These are the same four numbers as round 10 because nothing was wired.
   Stage 2 remains not done.

## Round 12: unreached audit, guard root cause and model-shape candidates

Truth unchanged and frozen: SHA-256
`a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b`,
119 same_event / 30 wrong / 14 unclear. Bar, guard, card gate and truth
file did not move.

1. Unreached-pair audit (`docs/review25-unreached-pairs.json|md`). Best
   round-11 model accepts 91/163; the 72 unreached rows are all present in
   the file with idx, label, headlines, article fields, full feature
   vector, score and class. Counts: **no_evidence 5, evidence_conflict 43,
   model_shape 24**. By label: no_evidence 1 same / 2 wrong / 2 unclear;
   evidence_conflict 9 same / 25 wrong / 9 unclear; model_shape 22 same /
   1 wrong / 1 unclear. The 5 no_evidence rows: 3 have full body in the
   repo for both sides, 2 have body on one side only; needed fields are
   full-body entity/place extraction and full-text similarity. The 24
   model_shape rows are 22 component-guard refusals of a high-scoring
   pair plus 2 same-outlet pairs that need a third-outlet group article.
   The 43 evidence_conflict rows are 27 non-event hard vetoes, 10 shared
   organisation penalties (-1.988724 each), 4 action-unknown penalties
   (-0.398223), and 2 pairs outside the 72h day-gap window. Answer:
   **coverage 100 is not reachable from these two articles alone** under
   the fixed vetoes/guards; 29 pairs need another field or a group shape,
   and 43 are held down by a veto/negative feature.

2. Guard blow-up root cause (`docs/review25-guard-wrong-pairs.json|md`).
   Fresh deterministic engine-scale rerun on this head gives **838 wrong
   corrected pairs** (round 11 report recorded 923; the audit uses the
   fresh run). Of 838: **584 transitive fan-out** (73 same-outlet
   transitive, 511 other transitive; 171 in 40-article components) and
   254 direct edges above threshold. Shared place appears in 473 wrong
   pairs, shared person in 166, shared organisation in 26. Direct edges:
   place 236, person 137, anchor 129, organisation 2, text>=0.25 44,
   text>=0.5 12, day gap>=1.5 40; high-text+large-day-gap wire copy 0;
   organisation-only wrong pairs 0. Dominant cause is transitive
   fan-out inside large components built from place/person/anchor hubs,
   not near-duplicate wire copy and not organisation-only pairs. No wrong
   pair is organisation-only because the organisation weight is negative
   (-1.988724), so organisation alone cannot clear threshold.

3. Model shapes (`docs/review25-model-shape-round12.json|md`), same
   round-11 weights and threshold (no threshold tuning), all guard limits
   enforced:

   | Model | Truth accepted /163 | Coverage | Strict | same/wrong/unclear | Recall /81 | Recall /68 | Engine wrong | Component/outlet/card gate | Bar |
   |---|---:|---:|---:|---|---:|---:|---:|---|---|
   | baseline round 11 | 91 | 0.5583 | 0.9560 | 87/2/2 | 43/81 | 39/68 | 838 | 40/8/0 | fail: coverage, guard wrong |
   | cluster support triangles only | 66 | 0.4049 | 0.9697 | 64/2/0 | 38/81 | 34/68 | 615 | 40/8/0 | fail: coverage, guard wrong |
   | cluster support triangles or two families | 70 | 0.4294 | 0.9571 | 67/2/1 | 41/81 | 37/68 | 628 | 40/8/0 | fail: coverage, guard wrong |
   | group scoring (permissive floor 1.0, bonus 0.20) | 93 | 0.5706 | 0.9355 | 87/4/2 | 46/81 | 42/68 | 1332 | 40/8/0 | fail: coverage, strict, guard wrong |

   Cluster support: 4,945 threshold edges; triangles supported 4,504,
   two families 2,770; refused lone edges 441 (triangles-only) or 296
   (triangles-or-families). It reduces engine wrong pairs (615/628 vs
   838) but drops truth coverage to 66/70; it does not reach the bar.
   Group scoring keeps 122 groups (sizes 2-28), splits 34,346 conflicts
   at group boundaries and 1,158 guard refusals; it slightly raises truth
   coverage to 93 and recall to 46/81, 42/68, but strict precision falls
   to 0.9355 and engine wrong rises to 1,332. Both shapes fail; **nothing
   wired** (`wired=False`), no bar/guard/card-gate/truth changes.

4. Tests: `tests/review25_model_shapes.py` passes 4 cases (cluster support
   refuses a lone edge; group scoring splits a group with one conflicting
   place; organisation-only pair refused; unreached no_evidence idx40
   reported with denominator 163/72). `tests/review25_evidence_score.py`
   passes 4 and `tests/review25_anchors.py` passes 55. py_compile passes.
5. Real gate at end: `python3 tools/event_2b_measure.py` completed (exit 0)
   on this head; gate **passed false**:
   - real-news audit group recall **0.3333 (28/84)** < 0.95;
   - full 411-pair audit precision **0.9304 (815/876, 61 wrong pairs)** < 0.96;
   - full audit wrong pairs **61** != 0;
   - link coverage **0.2994 (203/678)** < 0.6.
   These are the same four numbers as round 10/11 because nothing was
   wired. Stage 2 remains not done.


## Round 13 — body and third-article triad evidence

# Review 25 round 13: body text and third-article triad evidence

Frozen truth SHA-256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (119 same_event, 30 wrong, 14 unclear). All bars, guard limits, card gate, pass marks, truth and round-11 weights/threshold are unchanged.

## Source 1: body availability (sidecar rows, 1,070 ok bodies)

| Pair set | Both bodies | One body | Neither | Total |
|---|---:|---:|---:|---:|
| Truth pairs | 69 | 82 | 12 | 163 |
| Unreached pairs | 34 | 35 | 3 | 72 |

Unreached by class: `{"no_evidence": {"both": 3, "one": 2, "neither": 0}, "evidence_conflict": {"both": 19, "one": 21, "neither": 3}, "model_shape": {"both": 12, "one": 12, "neither": 0}}`.

Body extraction uses proper-noun entities, places, people, organisations and numbers with units from the body via the `docs/data/bodytext/*.jsonl.gz` sidecar. Body evidence is additive only: with no body on either side (or only one side) the pair feature vector and score are byte-identical to round 11. When both bodies exist, shared person/place/proper/number evidence adds to the existing positive features and body TF-IDF similarity can raise `text_similarity`. If both bodies are present and first-three-sentence topic places conflict, topic people are disjoint, or topic numbers with units are disjoint, the pair is split and cannot join even if its headline/lede score clears threshold.

## Source 2: third-article triad evidence

A triad uses three distinct articles from three distinct base cards/outlets, one shared evidence key across all three (anchor, person, organisation, place; body keys when +body is on), and one hop only: support is computed from base articles and never fed back into another triad. Any digest/non-event article or card is refused as the third article. Component <=40, outlet <=8 and card gate are still enforced.

Model_shape reach: **22 of 24** model_shape truth pairs are reached by a triad (`supportedCardPairs=28124`, `triadKeys=4749`).

Transitive fan-out wrong pairs: Round 12 reported **584** transitive of 838 wrong. Triad evidence measured on the fresh same-process baseline: **269 of 666 transitive fan-out wrong pairs removed/repaired** (397 still wrong); 24 direct wrong pairs removed; **878 new wrong pairs** added, net wrong **1509** (baseline 924).

## Setting measurements

| Setting | Truth accepted /163 | Coverage | Strict | same/wrong/unclear | Recall /81 | recall68 /68 | Engine wrong pairs | Component max | Max outlet | Card gate bad | Wired |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| round 11 baseline | 91 | 0.5583 | 0.9560 | 87/2/2 | 43/81 | 39 | 838 | 40 | 8 | 0 | no |
| +body only | 99 | 0.6074 | 0.9293 | 92/4/3 | 41/81 | 37 | 1191 | 40 | 8 | 0 | no |
| +triad only | 95 | 0.5828 | 0.9368 | 89/3/3 | 43/81 | 39 | 1509 | 40 | 8 | 0 | no |
| +both | 99 | 0.6074 | 0.9192 | 91/4/4 | 42/81 | 38 | 1752 | 40 | 8 | 0 | no |
| +both with cluster support (triangles or two families) | 98 | 0.6012 | 0.9184 | 90/4/4 | 40/81 | 36 | 1764 | 40 | 8 | 0 | no |

Bar for wiring (all must hold): coverage >=100/163, strict >=0.95, wrong <=8/163, recall >=34/81, recall68 >=30/68, engine wrong <=4, component <=40, outlet <=8, card gate 0 bad. Threshold was not moved.

**Nothing wired.** `allBarsPass=false`, `wired=false`. Best row by failed-bar count: **round 11 baseline**; blocking numbers: coverage **91/163** (needs >=100) and engine wrong **838** (needs <=4). The best new row is +body only with coverage 99/163, strict 0.9293 and engine wrong 1191; it fails three bars.

Baseline note: the round-11 baseline row uses the official round-12 manifest baseline (91 accepted, strict 0.9560, same/wrong/unclear 87/2/2, recall 43/81, recall68 39/68, engine wrong 838, component 40, outlet 8, gate 0). A same-process baseline rerun here gives engine wrong 924; all new settings are measured in this same process.

Tests: `tests/review25_new_evidence.py` passes 4 named cases (body never required / no-body identical score; triad refuses digest third article; triad cannot chain past one hop; body topic disagreement splits a pair the score would join).

No source wires anything into the default path; `collect.yml`, `collector/review25_tie.py`, tie sidecar, pass marks and truth
file were not touched.

Real gate at end: `python3 tools/event_2b_measure.py` completed (exit 0)
on this head; gate **passed false**: real-news audit group recall
**0.3333 (28/84)** < 0.95; full 411-pair audit precision **0.9304
(815/876, 61 wrong pairs)** < 0.96; full audit wrong pairs **61** != 0;
link coverage **0.2994 (203/678)** < 0.6. Same four numbers as round
10/11/12 because nothing was wired.

## Round 14 — pairwise verification of components

# Review 25 round 14: pairwise verification of components

Frozen truth SHA-256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (119 same_event, 30 wrong, 14 unclear). All bars, guard limits, card gate, pass marks, truth and round-11 weights/threshold are unchanged.

## Pairwise component check

Union-find builds provisional components from threshold edges. Before commit, each component is verified member by member (members are base cards; splitting restores original base cards):

- seed = lowest-id member of the component;
- a member stays if it passes the direct pair test against every kept member (clique), or if it directly passes the seed with its own independent evidence (at least 2 independent signal families: anchor, text, person, place);
- members surviving only through a middle article are split out;
- component <=40 records, one outlet <=8 and card gate are rechecked after the split; split-out cards pass the gate and keep card gate bad at 0 in this run.

Body modes: unused; split-only (body topic disagreement vetoes a pair, no additive score); full (additive body features plus split veto). Body is never required: a missing body leaves the baseline score exactly unchanged.

## Fan-out breakdown with and without the check (fresh same-process baseline)

| Metric | Count |
|---|---:|
| Baseline wrong pairs (fresh) | 858 |
| Baseline transitive fan-out wrong pairs | 600 |
| Baseline direct-edge wrong pairs | 258 |
| Transitive fan-out wrong pairs removed by check | 582 |
| Baseline transitive fan-out wrong pairs still wrong | 18 |
| Direct-edge wrong pairs removed by check | 198 |
| New wrong pairs created by splits | 0 |
| New wrong pairs: transitive | 0 |
| New wrong pairs: direct | 0 |
| Pairwise setting wrong pairs | 78 |
| Net wrong-pair change | -780 |

Round 12 reported 838 engine wrong pairs and 584 transitive fan-out. The fresh same-process baseline here is 858 wrong pairs (600 transitive). The pairwise check removes 582 of those transitive wrong pairs and creates 0 new wrong pairs from splits (net -780).

## Setting measurements

| Setting | Truth accepted /163 | Coverage | Strict | same/wrong/unclear | Recall /81 | recall68 /68 | Engine wrong pairs | Component max | Max outlet | Card gate bad | Components split by check | Wired |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| baseline | 91 | 0.5583 | 0.9560 | 87/2/2 | 43/81 | 39 | 838 | 40 | 8 | 0 | 0 | no |
| baseline + pairwise check | 41 | 0.2515 | 0.9512 | 39/2/0 | 38/81 | 35 | 78 | 35 | 8 | 0 | 64 | no |
| baseline + pairwise + body-split | 60 | 0.3681 | 0.9667 | 58/2/0 | 37/81 | 34 | 167 | 38 | 8 | 0 | 63 | no |
| baseline + pairwise + body-full | 35 | 0.2147 | 1.0000 | 35/0/0 | 36/81 | 32 | 69 | 36 | 8 | 0 | 73 | no |

Bar for wiring (all must hold): coverage >=100/163, strict >=0.95, wrong <=8/163, recall >=34/81, recall68 >=30/68, guard wrong <=4 fresh, component <=40 records, one outlet <=8, card gate 0 bad. Threshold was not moved.

**Nothing wired.** `allBarsPass=false`, `wired=false`. Best row by failed-bar count: **baseline**; blocking numbers: coverage **91/163** (needs >=100), engine wrong **838** (needs <=4). Best new row is baseline + pairwise + body-split with coverage 60/163, strict 0.9667, engine wrong 167, components split 63; failed bars: coverageTruthMin, guardWrongMax.

Baseline note: the baseline row uses the official round-12 manifest baseline (91 accepted, strict 0.9560, 87/2/2, recall 43/81, recall68 39/68, engine wrong 838, component 40, outlet 8, gate 0). A fresh same-process baseline here gives engine wrong 858.

Tests: `tests/review25_pairwise_check.py` passes 4 named cases (clique rejects a pair that only chains through a middle article; clique refuses a two-hop chain; body split signal is never required for a pair to score; split components keep card gate at 0 bad).

No source wires anything into the default path; `collect.yml`, `collector/review25_tie.py`, tie sidecar, pass marks and truth file were not touched.

Real gate at end: `python3 tools/event_2b_measure.py` completed (exit 0)
on this head; gate **passed false**: real-news audit group recall
**0.3333 (28/84)** < 0.95; full 411-pair audit precision **0.9304
(815/876, 61 wrong pairs)** < 0.96; full audit wrong pairs **61** != 0;
link coverage **0.2994 (203/678)** < 0.6. Same four numbers as round
10/11/12/13 because nothing was wired.

## Round 15 — controlled widening

# Review 25 round 15: controlled widening beside the clique control

Frozen truth SHA-256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (119 same_event, 30 wrong, 14 unclear). All bars, guard limits, card gate, pass marks, truth and round-11 weights/threshold are unchanged.

## Variants

- **C Clique control**: as round 14. A member stays only for a direct clique against every kept member, or direct seed evidence with at least two independent signal families.
- **A Star**: join a member only with direct evidence to the seed (any one signal family) and no field contradiction with any kept member.
- **B One-hop connector cap**: join a member only with direct evidence to one kept member, no field contradiction with any kept member, no kept member acts as connector more than 3 times, and a member with more than 8 direct links that day cannot act as a connector at all.
- **Field contradiction**: disagreeing place, person, day or action class between the candidate and a kept member.
- **No two-hop chain**: every join needs a direct test to a kept member; a member never joins through a middle article only.

Body modes: off (no body), split (body topic disagreement vetoes a pair; no additive score), full (additive body features plus split veto). A missing body never changes the baseline score.

Closest row: **A Star | body-full**; failed bars: coverageTruthMin; blocking numbers: coverage 10/163 (needs >=100).

**Nothing wired.** `allBarsPass=false`, `wired=false`. The bar is coverage >=100/163, strict >=0.95, wrong <=8/163, recall >=34/81, recall68 >=30/68, guard wrong <=4 fresh, component <=40, outlet <=8, card gate 0 bad.

## Setting measurements

| Variant | Body | Truth accepted /163 | Coverage | Strict | same/wrong/unclear | Recall /81 | recall68 /68 | Engine wrong pairs | Transitive wrong remaining | New wrong pairs created | Splits | Component max | Max outlet | Card gate bad | Wired |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A Star | off | 19 | 0.1166 | 1.0000 | 19/0/0 | 34/81 | 31 | 32 | 2 | 0 | 99 | 22 | 8 | 0 | no |
| A Star | body-split | 19 | 0.1166 | 1.0000 | 19/0/0 | 34/81 | 31 | 30 | 2 | 0 | 101 | 22 | 8 | 0 | no |
| A Star | body-full | 10 | 0.0613 | 1.0000 | 10/0/0 | 34/81 | 31 | 4 | 2 | 0 | 119 | 22 | 8 | 0 | no |
| B One-hop connector cap | off | 10 | 0.0613 | 1.0000 | 10/0/0 | 34/81 | 31 | 4 | 2 | 0 | 104 | 22 | 7 | 0 | no |
| B One-hop connector cap | body-split | 10 | 0.0613 | 1.0000 | 10/0/0 | 34/81 | 31 | 4 | 2 | 0 | 105 | 22 | 7 | 0 | no |
| B One-hop connector cap | body-full | 10 | 0.0613 | 1.0000 | 10/0/0 | 33/81 | 30 | 4 | 2 | 0 | 123 | 22 | 7 | 0 | no |
| C Clique control | off | 41 | 0.2515 | 0.9512 | 39/2/0 | 38/81 | 35 | 78 | 18 | 0 | 64 | 35 | 8 | 0 | no |
| C Clique control | body-split | 60 | 0.3681 | 0.9667 | 58/2/0 | 37/81 | 34 | 167 | 22 | 5 | 63 | 38 | 8 | 0 | no |
| C Clique control | body-full | 35 | 0.2147 | 1.0000 | 35/0/0 | 36/81 | 32 | 69 | 27 | 19 | 73 | 36 | 8 | 0 | no |

Baseline reference: official round-12 baseline 91/163 accepted, strict 0.9560, 87/2/2, recall 43/81, recall68 39/68, engine wrong 838. Fresh same-process baseline here: 91 accepted, engine wrong 881, transitive fan-out 624.

Splits = provisional components changed by the variant check. Transitive wrong remaining classifies setting wrong pairs by the direct pair score without body: below threshold = transitive.

Tests: `tests/review25_pairwise_widen.py` passes 4 named cases (weak hub link through a high-degree article refused; field contradiction splits a component; connector cap stops a fourth join by one article; no row requires body text to score).

No source wires anything into the default path; `collect.yml`, `collector/review25_tie.py`, tie sidecar, pass marks and truth file were not touched.

Real gate at end: `python3 tools/event_2b_measure.py` completed (exit 0)
on this head; gate **passed false**: real-news audit group recall
**0.3333 (28/84)** < 0.95; full 411-pair audit precision **0.9304
(815/876, 61 wrong pairs)** < 0.96; full audit wrong pairs **61** != 0;
link coverage **0.2994 (203/678)** < 0.6. Same four numbers as round
10/11/12/13/14 because nothing was wired.

## Round 16: pairwise splitter on the real gate path

`collector/event.py` `build_cards` now calls `collector/review25_gate_pairwise.py`
after the existing tie step, behind one flag `BREADTH_EVENT2B_PAIRWISE_SPLIT`
defaulting to `off` (`off`, `clique`, `clique_body_split`). `collect.yml`,
live behavior, `collector/review25_tie.py`, tie sidecar, pass marks, truth and
guard limits are untouched. The splitter only splits existing real cards into
a direct clique using `event.widened_compatible` and keeps the card gate at 0
bad; it never joins base cards. Splitter pair-test cache lives at
`/tmp/round16_gate_pair_cache.pkl` (local, not committed).

Three real gate runs (`python3 tools/event_2b_measure.py`, exit 0 each):

| Run | Recall /84 | Pair precision (true/total) | Wrong pairs | Link coverage /678 | Multi-outlet cards | Gate |
|---|---:|---:|---:|---:|---:|---|
| flag off | 0.3333 (28/84) | 0.9304 (815/876) | 61 | 0.2994 (203/678) | 472 | false |
| clique split | 0.2024 (17/84) | 0.9671 (382/395) | 13 | 0.2448 (166/678) | 120 | false |
| clique + body-split | 0.1786 (15/84) | 0.9712 (371/382) | 11 | 0.2419 (164/678) | 119 | false |

Clique and body-split improve pair precision (pass the 0.96 bar) and cut
wrong pairs, but worsen recall and link coverage and drop multi-outlet cards
below the 462 legacy bar. vs off: clique recall -11 groups / -0.1309,
coverage -37 links / -0.0546; body-split recall -13 groups / -0.1547,
coverage -39 links / -0.0575. Body-split vs clique: precision +0.0041,
wrong -2, recall -2 groups, coverage -2 links.

Proxy rows (Round 14 same controls): off 91/163 strict 0.9560 engine wrong
838; clique 41/163 strict 0.9512 wrong 78; body-split 60/163 strict 0.9667
wrong 167. Official truth sha
`a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` unchanged.
Gate blocker remains real-news group recall 0.3333 (28/84; needs 80/84, 52
groups missing), caused by `group_records` anchor rule requiring typed
subject/action plus direct `widened_compatible` proof to the earliest record
with no transitive chain or title/body fallback.

Tests: `tests/review25_round16_gate_pairwise.py` passes 4 named cases (flag
off reproduces gate numbers; splitter cannot join two base cards through a
middle article; frozen truth unchanged; flag on same card fields/card gate).
Reports: `docs/review25-evidence-round16.md|json`.

## Round 17: any-member proof and headline fallback on the real gate

`collector/event.py` `group_records` and `collector/review25_recall17.py`
add flag `BREADTH_EVENT2B_RECALL_MODE`, default `off`: `off`, `any_member`,
`any_headline`, `any_headline_body`. Any-member accepts proof to any member
already in the group. Headline fallback handles a record with a missing typed
subject or action: proper noun from the headline, action class from the
headline verb, same day required, place/person/action contradiction blocked.
Body text is an optional extra signal only, never required. Splitter flag
stays default `off`. `collect.yml`, tie code/sidecar, pass marks, truth and
guard limits untouched. No row is wired because all four break bars (control
`off` is closest overall, 2 of 6 gate checks passed).

| Run | Recall /84 | Pair precision (true/total) | Wrong pairs | Link coverage /678 | Multi-outlet | Purity | Gate |
|---|---:|---:|---:|---:|---:|---:|---|
| off | 0.3333 (28/84) | 0.9304 (815/876) | 61 | 0.2994 (203/678) | 472 | 0.7805 | false |
| any_member | 0.3095 (26/84) | 0.9417 (1034/1098) | 64 | 0.2832 (192/678) | 451 | 0.7430 | false |
| any_headline | 0.3214 (27/84) | 0.9432 (1063/1127) | 64 | 0.2817 (191/678) | 456 | 0.7129 | false |
| any_headline_body | 0.3214 (27/84) | 0.8966 (1067/1190) | 123 | 0.2478 (168/678) | 470 | 0.6323 | false |

Any-member alone recovers 0 of the 56 missing groups, loses previously recalled
#27 and #49, and adds 3 new wrong pairs (61 -> 64, removed 0; one Boxing Day
Test article vs three cricket articles). Headline fallback reaches 1 of 56
(#68), loses the same #27/#49 through any-member, and adds 0 new wrong pairs
beyond any-member (true 1034 -> 1063, total 1098 -> 1127). Body reaches the
same #68 and adds no group; its loose body signal adds wrong pairs (64 -> 123)
and fails purity. 55 of 56 missing stay unreachable after headline fallback:
9 all links typed split, 20 no headline identity, 4 cross-day, 1 place/person
contradiction, 1 action-class contradiction, 20 some headline identity but
another link cannot join. Closest row overall is `off`, blocked by recall
0.3333 (28/84; needs 80/84, 52 missing); closest fallback is `any_headline`,
blocked by recall 0.3214 (27/84; 53 missing).

Tests: `tests/review25_round17_recall.py` passes 4 named cases (proof to
non-earliest member; contradictory place/person blocks headline fallback;
body never needed; splitter default off and off gate numbers unchanged).
Reports: `docs/review25-evidence-round17.md|json`.


## Round 18: group-level formation on the real gate

Regression cause (report only; no special-case fix): any-member widening added
the-west-australian records to the AFL missing card (`ev_79f0a6c4d608` ->
`ev_0307fd968f2d`), raising that outlet count from 6 to 10. The
`review25_tie.merge_cards_with_tie` hard guard checks `max_outlet > 8` over all
components, not only accepted tie pairs, so it returned the original cards and
dropped all 22 accepted tie joins, including previously recalled #27 and #49.
#27: the-australian `Extremely hot...` (`ev_6c5cf6ba71a2`) stopped joining
the-west `Christmas Day retirement home fire...` (`ev_7868698d8896`);
#49: the-west `Tobacco crackdown...` (`ev_8347fa16ef24`) stopped joining
herald-sun `Massive Victoria Police...` (`ev_a2fdeba19f04`). Tie rule and
sidecar were not touched.

New flag `BREADTH_EVENT2B_GROUP_MODE`, default `off`, in
`collector/review25_group18.py` hooked from `collector/event.py`
`group_records`. Union-find over eligible records sharing same day/event
window and headline identity (proper noun + action class), typed subject+action
pair, or a shared named entity in the headline. Keep a component only with
>=2 outlets, no place/person/action-class contradiction, and no digest/non-event
member; run the round 16 clique split on kept components (splitter flag stays
default `off` on its own); failed components stay single cards. Headline
fallback from round 17 is optional (`BREADTH_EVENT2B_RECALL_MODE=any_headline`).

Four real gate runs (`python3 tools/event_2b_measure.py`, exit 0 each):

| Run | Recall /84 | Pair precision (true/total) | Wrong pairs | Coverage /678 | Multi-outlet | Purity | Gate | Engine wrong pairs |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| a off | 0.3333 (28/84) | 0.9304 (815/876) | 61 | 0.2994 (203/678) | 472 | 0.7805 | false | 4 |
| b group on | 0.1905 (16/84) | 0.9695 (254/262) | 8 | 0.2950 (200/678) | 491 | 0.9606 | false | 0 |
| c group + clique | 0.1071 (9/84) | 1.0000 (126/126) | 0 | 0.2286 (155/678) | 136 | 0.9775 | false | 0 |
| d group + headline | 0.1905 (16/84) | 0.9689 (249/257) | 8 | 0.2920 (198/678) | 491 | 0.9587 | false | 0 |

Engine wrong pairs = `review25_anchor_sweep.fast_score` `wrongCorrected` on
`docs/event-2b-pair-truth-frozen-2026-12-31.json`. No row passes all gates, so
nothing is wired and the flag stays off. Closest row is `b_group` (3 of 6 gate
checks passed), blocked by real-news recall 0.1905 (16/84; needs 80/84), wrong
pairs 8 != 0, and coverage 0.295 (200/678) < 0.6. `c_group_clique` reaches
wrong 0 and 1.0 precision but fails multi-outlet 136 < 462 plus recall and
coverage. Tests: `tests/review25_round18_groups.py` passes 4 named cases
(group never keeps one outlet; place contradiction splits a group; clique split
still runs inside group mode; group mode off equals today's output on a
fixture). Reports: `docs/review25-evidence-round18.md|json`.
