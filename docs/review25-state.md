# Review 25 — state of branches

Numeric snapshot from `python3 tools/event2b_review10_verify.py` on the current fixture. "Card gate" is `tests/review13_card_gate.py`.

## Live branches

| Branch | Commit | Recall /81 | Recall /68 | Wrong pairs | Confirmed precision | Cards | Single-event cards | Card gate |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `review25/combined` (base) | `3c39cff` | 25/81 | 23/68 | 24 | 0.9836 | 453 | 350 | pass, bad=0 |
| `review25/liveblog` | `2333074` | 25/81 | 23/68 | 24 | 0.9836 | 453 | 350 | pass, bad=0 |
| `review25/cardsplit` | `537e641` | 25/81 | 23/68 | 26 | 0.9821 | 452 | 350 | pass, bad=0 |
| `review25/rolegacy` | `b68f419` | 25/81 | 23/68 | 34 | 0.9768 | 453 | 346 | pass, bad=0 |
| `review25/subject` | `3fd206f` | 24/81 | not in old audit | 106 | 0.9393 | 459 | 337 | not recorded |
| `review25/actionclass` (remote only) | `812cc35` | 24/81 | not in old audit | 106 | 0.9393 | 459 | 337 | not recorded |

For `review25/combined`, local commit `3c39cff` has the same tree as `review25/liveblog` `2333074`. The cherry-picked commits are `8238b96` (action compatibility table) and `3c39cff` (victim counts and Impey pair evidence). Origin `review25/combined` was force-pushed back to `f35197c` in step 2; no further push was made after the cherry-picks.

## What each branch holds

- **`review25/combined` — base.** Holds the waterway/cardsplit engine, `statementOf` rule, headline grammatical-subject work, action compatibility table, and the victim-count/Impey pair evidence. It is the base because it keeps `f35197c`'s recall (`25/81`, `23/68`) while cutting wrong pairs from 26 to 24 and lifting confirmed precision from 0.9821 to 0.9836. Further subject/entity rules are stopped: they gave no recall gain and added wrong pairs.
- **`review25/liveblog`.** Action-table work on top of `f35197c`: commits `37cabf6` and `2333074`. Same tree and numbers as the new base; source for the cherry-picks.
- **`review25/cardsplit`.** Card-split and waterway-engine work, including the group 8 and opinion-piece fixes. Recall is the same as base, but wrong pairs are 26 and the card count is 452.
- **`review25/rolegacy`.** The joint-support summary-subject experiment (`b68f419`). Kept so the work is not lost. It added wrong pairs (34) and cut single-event cards (346) with no recall change; it is not the base.
- **`review25/subject`.** Headline grammatical-subject phrase work (`3fd206f`), merged into the combined line at `5144ee7`. Its own committed audit is older: 24/81, 106 wrong, 0.9393 precision, 459 cards. Not the base.
- **`review25/actionclass`.** Remote-only earlier action-class experiment (`812cc35`) on an older base. Its committed audit is older: 24/81, 106 wrong, 0.9393 precision, 459 cards. Not the base.

## Blockers, largest first

Counts of unmerged groups from the final verify diagnosis (`56` unmerged groups of `81`; `45` of `68` genuine groups remain unmerged):

1. `field_conflict:action` — 12 groups.
2. `field_missing_one_side` — 10 groups.
3. `field_absent_both` — 10 groups.
4. `vetoed:piece_live_blog` — 7 groups.
5. `no_candidate:time_window` — 6 groups.
6. `vetoed:piece_opinion` — 3 groups.
7. `vetoed:object_state` — 2 groups.
8. `no_candidate:no_shared_identity` — 2 groups.
9. `vetoed:event_kind` — 2 groups.
10. `vetoed:locality` — 1 group.
11. `no_record` — 1 group.

The large buckets are missing article text: blank summaries, missing named subjects/actions, and records with no usable event fields. They cannot be recovered by more identity, entity or subject matching rules on this fixture. That line of work is closed.

## Base decision

Use `review25/combined` (`3c39cff`) as the base for future work. It has the best measured state on this fixture: `25/81`, `23/68`, wrong pairs `24`, confirmed precision `0.9836`, cards `453`, single-event cards `350`, card gate pass. The next work, if any, should improve the article-text input rather than add matching rules.

## Fact checker branch

`review25/facts` (work branch `freebuff/d39f27e8595c7cc4eee08edc`) holds the stored-fact extractor guard work on the Review 25 conflict base. It does not change grouping logic, the tie rule, frozen truth or pass marks. The fact truth sample, root causes, before/after table and remaining failures are in `docs/review25-fact-truth-report.md`. Regression test: `python3 tests/review25_fact_truth_test.py` -> `REVIEW25_FACT_HANDCHECK_PASS 10/10`, `REVIEW25_FACT_TRUTH_TEST_PASS`.
