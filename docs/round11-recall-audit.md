# Round 11 recall audit and precision record

Snapshot: `2026-12-27T12:40:35Z`. This round does not declare Stage 2 finished.

## Recall audit over the 840 single-outlet cards

The audit rebuilt all 840 old single-outlet stories and scored every pair from
different outlets with a gap of 48 hours or less: **11,918 pairs**. Scores use
headline word overlap, shared names/numbers, headline Jaccard and snippet
Jaccard. The top 250 scored pairs are stored in
`tools/round11_recall_pairs.json`; the top 110 were checked by hand, plus
targeted checks of the reported misses and further same-event clusters.

### Honest duplicate count

- **70 of the 840 old single-outlet cards (8.3%)** were merged into a card
  with at least two outlets by the new rules.
- **18 new genuine multi-owner events** were built from at least two old
  single-outlet cards; they contain **44 old single cards** between them.
  Another 26 old single cards joined existing multi-outlet cards (64 joined
  genuine multi-owner cards, 6 joined same-owner cards).
- One more confirmed duplicate pair found in the audit, **Bunnings cyber-attack**
  (AFR `Business` and Guardian `Tech`), is still split. With those two cards the
  honest lower bound is **72 of 840 = 8.6%** of old single cards being duplicate
  events.
- Limitation: only the top 110 scored pairs were read by hand. Pairs lower in
  the 250 list were not all read, so 8.6% is a lower bound, not a claim that the
  rest are clean.

### Live data advanced during the round

While this round was being checked, the scheduled collector published a newer
snapshot: `2026-12-27T16:29:56Z` (1068 stories, 1483 articles) on `main` and
the live site. The audit tables above stay on the requested `12:40:35Z`
snapshot (840 single-outlet cards). The saved live data deployed from this
round is regrouped from the newest `16:29:56Z` snapshot so newer articles are
not overwritten: before regrouping it had 874 single, 58 genuine multi-owner,
134 same-owner and 2 syndicated cards; after regrouping it has **1011 stories:
812 single, 78 genuine multi-owner, 119 same-owner and 2 syndicated**. That
absorbed 69 of 874 old single cards (7.9%) and still created 18 new genuine
events from 44 old single cards. All 76 recall pairs are present and merged in
the newest snapshot.

### Confirmed same-event pairs from the audit top list

| Audit rank | Outlets | Gap | Same event | Result |
| --- | --- | ---: | --- | --- |
| 1 | WA / AFR | 9.7 h | Wet and chilly Christmas | merged |
| 2 | Guardian / WA | 6.0 h | Boxing Day Test selection | merged |
| 3 | Guardian / WA | 5.0 h | Dutch court / Meta smart glasses | merged |
| 4, 10, 14 | Herald Sun / Mercury / WA | 4.9–11.1 h | Boyden George crash death | merged |
| 5, 6 | Guardian / WA | 0.9–16.1 h | England v South Africa second Test | merged |
| 7, 11, 86 | Guardian / WA / Australian | 3.2–19.5 h | Boxing Day Test selection | merged |
| 8 | Guardian / WA | 9.8 h | Boko Haram kills 56 Chadian soldiers | merged |
| 31 | WA / Australian | 4.1 h | Pro-Netanyahu protesters / Israeli police | merged |
| 50, 53, 54 | Australian / AFR / Guardian | 1.3–8.2 h | Protest against new Israeli government | merged |
| 52 | Guardian / Mercury | 4.5 h | Covid surge before Christmas | merged |
| 58 | Guardian / WA | 23.2 h | Government online services shut down | merged |
| 62 | Guardian / Australian | 24.1 h | Christmas Eve supermoon | merged |
| 85 | Courier-Mail / Guardian | 18.8 h | King Charles Christmas broadcast | merged |
| 88 | Australian / Daily Telegraph | 2.2 h | Trump chip export bill | merged |
| 90 | AFR / Guardian | 30.0 h | Bunnings cyber-attack | **left split** |
| 100 | Australian / Guardian | 2.1 h | Selection opinion column v news | **left split (opinion)** |
| targeted | 4 outlets / 5 articles | <48 h | Far North Queensland cyclone | merged (9 pairs) |
| targeted | 4 outlets / 4 articles | <48 h | Scott Yung donation charges | merged (6 pairs) |
| targeted | 3 outlets / 3 articles | <48 h | Hezbollah commander air strike | merged (3 pairs) |

Confirmed non-duplicates in the top list were left split: Clint Eastwood
retrospectives, Sydney to Hobart profiles and forecast, court lists, quizzes,
opinion pieces, Albania/Israel diplomatic items and football match reports.

## Merges the new soft-section rule adds

These **18 new genuine multi-owner events** contain at least two old
single-outlet cards (44 old single cards total):

Boxing Day Test selection (7 outlets, 5 old singles); cyber shutdown (6, 3);
England v South Africa second Test (2, 3); Aston Villa/Leeds football report
(2, 3); Boyden George crash (3, 3); Israel protest violence (3, 3); supermoon
(2, 2); US lamb tariffs (2, 2); Boko Haram/Chad (2, 2); card-details hack (7, 2);
Trump chip bill (4, 2); Covid surge (2, 2); shark-attack advice (3, 2); Dutch
court/Meta glasses (2, 2); messy family Christmas (2, 2); King Charles broadcast
(2, 2); Pro-Netanyahu clash (2, 2); Wet Christmas (2, 2).

New regrouping also re-split 8 old genuine multi-owner cards that contained
unrelated same-subject material (for example an old Sports wrap that mixed
several different match moments), so the net genuine multi-owner count is
**74**, up from 54, while single-outlet cards fall from **840 to 777**.

## Pairs deliberately left split (precision proof)

The full Stage 2 fixture suite passed: the whole hard set, the 35 existing
pairs, the 5 Tasmanian boat near pairs, casualty-count stories, weather
follow-ups, court lists (`Everybody appearing at ...`, `Adelaide Magistrates
Court list`), quizzes and opinion pieces. Live examples left split:

- **Eye surgery rules Tribe out** v England second Test: one title carries a
  player-availability status signal, the other is match coverage; different
  events. Split by the availability/status guard.
- **Pro-Netanyahu protesters** v **anti-government protest**: two separate
  protests in the same city; kept in two cards as the user described.
- **America's Cup coach Mike Fletcher honoured** v **Loyal leads Sydney to
  Hobart**: memorial/tribute versus race result; different events.
- **Sydney to Hobart forecast** v **race updates**: forecast/preview versus
  result/retirement; two cards kept, no forecast outlet joins the race card.
- **Public servants warned of return to offices** v **Bureaucratic block: NSW
  reforms**: shared phrase "Public servants" only, different stories; the
  `public`/`servants` entity-noise guard now keeps them split.
- **JK Rowling backs Snape casting** v **Harry Potter period-drama feature**:
  different HBO series angles; the broad Harry Potter/HBO two-name anchor is
  blocked when no other detail is shared.
- **CRICKET: Crack on and make four changes** v Boxing Day team news: opinion
  column deliberately kept split.
- **Bunnings cyber-attack** (AFR v Guardian): confirmed same event left split;
  only one shared org name plus hyphenated `cyber-attack` wording. Recorded as
  an open recall miss rather than loosening the rule.
- **Court lists**, quizzes, weather follow-ups, casualty counts, and the 35
  existing split pairs remain split.

## Recall hard set

`tests/round11_recall_pairs.json` has **76 real live pairs across 17 events**,
all marked should-merge, including all 11 user examples and audit finds.
`tests/round11_recall_check.py` groups the saved live articles and requires
every pair to land in one story: **76/76 merged (100.0%)**, PASS.

## Shared facts before and after

Before (deployed Round 10 index): the Thunder card showed
`Shared facts: Thunder make bold, retire Bancroft`, made from its own headline.
After regrouping: the Thunder card has no shared-facts line (there is no real
shared detail), and merged cards show real details, for example:

- Boxing Day card: `four changes, Matt Renshaw`
- Bega Valley crash: `Bega Valley, Snowy Mountains Highway`
- Ukraine ceasefire: `Vladimir Putin, Jared Kushner`
- Scott Yung charges: `Chris Minns`

There are 17 stories with non-empty shared facts in the `12:40:35Z` regroup
and 19 in the newest `16:29:56Z` regroup. A check over all of them found **0**
facts whose words are all present in that card's headline. Facts are now names,
places and contextual numbers only, never headline fragments.

## Freshness

See `docs/freshness.md` for the measurement (10 scheduled runs, 9 gaps: min
3.44 h, median 5.56 h, max 7.66 h; newest scheduled 2026-12-27T09:15:17Z), the
90-minute stale banner, plain-language data age, and the `workflow_dispatch` /
`repository_dispatch` (`collect-now`) trigger. The external ping still needs a
free token on the user's side; no paid service is used.

## Check results

- `tests/stage2_check.py`: PASS 97, FAIL 0 (123 merge lines).
- `tests/adversarial_check.py`: PASS 565, FAIL 0.
- `tests/round11_recall_check.py`: PASS 76/76.
- `tools/round10_near_audit.py`: genuine 74, pairs >=2 words 29, >=3 words 1,
  should-merge 0.
- `collector/collect.py --validate-data`: PASS 1423 articles across 9 shards.
- `node --check docs/app.js`: PASS.
- Stage 1 gates and duplicate audit: results recorded in the final reply.
