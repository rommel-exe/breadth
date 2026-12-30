# Review 25: unmerged census and missing-field fix

Baseline: `4a2f2c1` (before A4 engine wiring), recall 26/81, 55 unmerged groups.

## Job 1: A4 tie rule wired into the engine

- Wired A4 tie rule into `collector/event.py` with its hard guard (`review25_tie.merge_cards_with_tie`).
- Engine verify after wiring: `wrong_pairs_raw=14 wrong_pairs_corrected=4`, `recall=28/81`, `recall68=26/68`.
- A4 guard tool remains PASS: 1,911 pairs, wrong 4, largest component 22, max outlet 7.
- Verify exit code 1 only because `passMark=40` is not reached; stage is not done.

## Job 2: census of the 55 unmerged groups

First stopping condition order: only one record; no action at all; record missing the field (action, subject, place or day); subject disagree; day outside window; action pair not in the table; place conflict. Full body text means a non-weak sidecar row with text.

| Group | Records | First condition |
|---:|---:|---|
| 1 | 7 | record missing the field |
| 3 | 3 | record missing the field |
| 4 | 4 | record missing the field |
| 5 | 9 | record missing the field |
| 6 | 4 | record missing the field |
| 7 | 2 | record missing the field |
| 10 | 8 | record missing the field |
| 12 | 5 | record missing the field |
| 13 | 2 | record missing the field |
| 17 | 9 | record missing the field |
| 18 | 6 | record missing the field |
| 20 | 4 | record missing the field |
| 21 | 6 | record missing the field |
| 23 | 3 | record missing the field |
| 27 | 2 | record missing the field |
| 28 | 40 | record missing the field |
| 29 | 2 | record missing the field |
| 30 | 5 | record missing the field |
| 31 | 19 | record missing the field |
| 34 | 2 | record missing the field |
| 35 | 4 | subject disagree |
| 38 | 4 | record missing the field |
| 39 | 13 | record missing the field |
| 40 | 6 | record missing the field |
| 41 | 15 | record missing the field |
| 42 | 3 | record missing the field |
| 43 | 3 | record missing the field |
| 44 | 7 | record missing the field |
| 45 | 26 | subject disagree |
| 46 | 7 | no action at all |
| 48 | 7 | subject disagree |
| 49 | 2 | record missing the field |
| 51 | 8 | record missing the field |
| 53 | 16 | record missing the field |
| 55 | 14 | record missing the field |
| 56 | 7 | record missing the field |
| 57 | 5 | record missing the field |
| 58 | 3 | record missing the field |
| 59 | 2 | record missing the field |
| 61 | 7 | record missing the field |
| 62 | 4 | record missing the field |
| 63 | 46 | record missing the field |
| 64 | 3 | action pair not in the table |
| 66 | 8 | record missing the field |
| 68 | 2 | record missing the field |
| 69 | 6 | record missing the field |
| 72 | 2 | record missing the field |
| 73 | 5 | record missing the field |
| 75 | 4 | record missing the field |
| 76 | 5 | record missing the field |
| 80 | 97 | record missing the field |
| 81 | 16 | record missing the field |
| 82 | 15 | record missing the field |
| 83 | 40 | record missing the field |
| 84 | 5 | day outside window |

### Census summary

| Condition | Groups stopped | Full body stored (any record) | Full body stored (all records) |
|---|---:|---:|---:|
| only one record | 0 | 0 | 0 |
| no action at all | 1 | 1 | 0 |
| record missing the field | 49 | 39 | 2 |
| subject disagree | 3 | 3 | 1 |
| day outside window | 1 | 1 | 0 |
| action pair not in the table | 1 | 1 | 0 |
| place conflict | 0 | 0 | 0 |

Full body text stored for every missing-field record: 4 groups (G28, G58, G59, G83).

## Winner fix: missing-field rare-subject merge

Largest condition is `record missing the field` (49 groups). The broad fix (fill all missing fields from stored body text) was not safe: recall 27/81, wrong 10 (added 6 wrong pairs). Subject fill gave wrong 12; place fill gave recall 27; action-only and day-only gave no recall gain. The fix was tightened until it earned recall with zero added wrong pairs.

- Rule: post-split cards only; straight news both; same typed non-generic subject (at most 5 records across the fixture); same action or a pair in the closed action-compatibility table; same event day window; one side missing place; no hard or action veto.
- Guard: rejects the whole run if any new wrong pair appears, wrong > 4, largest component > 40, or one outlet > 8 records in a component.
- Wins: G13 (Dutch court vs Meta smart glasses) and G62 (KPMG bailout).
- Wrong pairs added: none (0). `newWrongPairs=[]`.
- Global after fix: cards 464; mergedPairs 1913; wrong corrected 4 (raw 14); recall 30/81; recall68 28/68; unlabelled 523.
- Fix guard verdict: PASS (`ok=true`, mergedComponents 3, wrongBefore 4, wrongAfter 4, largestComponent 22, maxOutletRecords 7; limits 4 / 40 / 8).

## Frozen wrong at head (unchanged)

- Corrected wrong: 4; raw wrong verdicts: 14.
- 2 pairs: Aiden Markram sanction vs South Africa apologise (both headlines above).
- 2 pairs: Grave fears for Hawk Impey vs Who is Jarman Impey.

## Guard verdict

- A4 tie guard: PASS (1,911 pairs, wrong 4, largest component 22, max outlet 7).
- Missing-field fix guard: PASS (wrong 4, largest component 22, max outlet 7, new wrong 0).
- Stage not declared done.
