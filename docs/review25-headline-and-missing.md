# Review 25: headline evidence, missing-field counts, large groups

## Headline pair test

- Exact normalised headline, cross-outlet pairs across the 3,115-article corpus: **960**; wrong: **0**.
- Exact pairs rejected because hard fields disagree: **104**; those records stay apart (no headline-only merge).
- Near form, word-order token SequenceMatcher ratio >= 0.75, non-exact pairs: **2077** (including exact: 3037); wrong: **6**; >=0.80 non-exact pairs: **37**, wrong: **0**.
- Near form refused: 6 wrong pairs exceed the limit 4, and the largest near similarity family is **79** records, above the fan-out cap **6**. Hard-field-filtered near pairs: 26, wrong 0, but no recall gain. Wrong near pairs are the weather-report place pairs (Hobart vs Gosford, Hobart vs Newcastle; 6 record pairs, 2 headline pairs).
- Judged example: "Flat Boxing Day sales an ominous sign, says Gerry Harvey" vs "Flat Boxing Day sales mirror weak economy"; token-order ratio **0.4706** (below 0.75); audit group G4 judges same event; no frozen pair row; not guessed.

## Headline attempt table

| Attempt | Candidate pairs | Accepted card edges | Merged comps | Cards | Multi cards | Wrong | Largest comp | Max outlet | Guard |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| exact cap 2 | 960 | 3 | 3 | 2227 | 467 | 4 | 22 | 7 | PASS |
| exact cap 3 | 960 | 3 | 3 | 2227 | 467 | 4 | 22 | 7 | PASS |
| exact cap 4 | 960 | 3 | 3 | 2227 | 467 | 4 | 22 | 7 | PASS |
| exact cap 6 (kept) | 960 | 3 | 3 | 2227 | 467 | 4 | 22 | 7 | PASS |
| near >=0.75 (refused) | 2077 | 0 | 0 | 2230 | 464 | 4 | 22 | 7 | FAIL wrong pairs +6 > 4 (6 wrong) and fan-out: largest family 79 > 6 |

Exact headline kept with fan-out cap 6, no chaining, hard-field agreement required. Near form refused. Frozen wrong at head: **4** corrected, **14** raw; cards 467; merged pairs 1916; recall 30/81; recall68 28/68.

## Missing-field count table (49 groups)

| Group | Records | Subject | Day | Action | Place | Missing values | Appear in headline |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 7 | 3 | 7 | 7 | 3 | 8 | 0 |
| 3 | 3 | 3 | 3 | 1 | 0 | 5 | 0 |
| 4 | 4 | 1 | 4 | 4 | 0 | 7 | 0 |
| 5 | 9 | 5 | 9 | 9 | 5 | 8 | 0 |
| 6 | 4 | 3 | 4 | 4 | 1 | 4 | 0 |
| 7 | 2 | 0 | 2 | 2 | 0 | 4 | 0 |
| 10 | 8 | 1 | 8 | 8 | 4 | 11 | 0 |
| 12 | 5 | 3 | 5 | 5 | 4 | 3 | 0 |
| 13 | 2 | 2 | 2 | 2 | 1 | 1 | 0 |
| 17 | 9 | 7 | 9 | 9 | 9 | 2 | 0 |
| 18 | 6 | 1 | 6 | 6 | 5 | 6 | 5 |
| 20 | 4 | 0 | 4 | 1 | 0 | 11 | 0 |
| 21 | 6 | 6 | 6 | 1 | 0 | 11 | 0 |
| 23 | 3 | 2 | 3 | 3 | 3 | 1 | 0 |
| 27 | 2 | 0 | 2 | 2 | 2 | 2 | 0 |
| 28 | 40 | 38 | 40 | 40 | 38 | 4 | 1 |
| 29 | 2 | 0 | 2 | 1 | 2 | 3 | 0 |
| 30 | 5 | 1 | 5 | 3 | 4 | 7 | 1 |
| 31 | 19 | 19 | 19 | 13 | 3 | 22 | 0 |
| 34 | 2 | 2 | 2 | 1 | 2 | 1 | 0 |
| 38 | 4 | 3 | 4 | 4 | 1 | 4 | 0 |
| 39 | 13 | 9 | 13 | 10 | 4 | 16 | 0 |
| 40 | 6 | 6 | 6 | 6 | 0 | 6 | 1 |
| 41 | 15 | 15 | 15 | 11 | 13 | 6 | 0 |
| 42 | 3 | 2 | 3 | 2 | 0 | 5 | 0 |
| 43 | 3 | 3 | 3 | 2 | 3 | 1 | 0 |
| 44 | 7 | 6 | 7 | 6 | 1 | 8 | 0 |
| 49 | 2 | 1 | 2 | 2 | 0 | 3 | 0 |
| 51 | 8 | 2 | 8 | 6 | 0 | 16 | 0 |
| 53 | 16 | 10 | 16 | 16 | 13 | 9 | 0 |
| 55 | 14 | 10 | 14 | 10 | 8 | 14 | 0 |
| 56 | 7 | 3 | 7 | 3 | 3 | 12 | 0 |
| 57 | 5 | 2 | 5 | 3 | 1 | 9 | 0 |
| 58 | 3 | 3 | 3 | 2 | 0 | 4 | 0 |
| 59 | 2 | 1 | 2 | 2 | 0 | 3 | 0 |
| 61 | 7 | 7 | 7 | 6 | 6 | 2 | 0 |
| 62 | 4 | 4 | 4 | 4 | 1 | 3 | 0 |
| 63 | 46 | 45 | 46 | 44 | 44 | 5 | 0 |
| 66 | 8 | 8 | 8 | 6 | 2 | 8 | 0 |
| 68 | 2 | 0 | 2 | 2 | 2 | 2 | 0 |
| 69 | 6 | 0 | 6 | 6 | 5 | 7 | 1 |
| 72 | 2 | 2 | 2 | 1 | 1 | 2 | 0 |
| 73 | 5 | 0 | 5 | 4 | 4 | 7 | 0 |
| 75 | 4 | 4 | 4 | 3 | 0 | 5 | 0 |
| 76 | 5 | 0 | 5 | 5 | 5 | 5 | 3 |
| 80 | 97 | 95 | 97 | 91 | 93 | 12 | 0 |
| 81 | 16 | 10 | 16 | 16 | 13 | 9 | 0 |
| 82 | 15 | 11 | 15 | 12 | 6 | 16 | 0 |
| 83 | 40 | 38 | 40 | 40 | 38 | 4 | 1 |
| **Total** | **507** | **397** | **507** | **447** | **353** | **324** | **13** |

Of 324 missing stored values, 13 appear in the headline itself (12 subject, 1 place; 0 action, 0 day). The rest are absent from the headline too.

## Large groups

- **G80** (97 records, 72 unique headlines, 11 outlets, 26-29 Dec): US military strikes on Cuba and the reaction — Trump drone-threat claims, Havana warnings, protests, Australian political reaction, markets and explainers. One event family with many angles, not many unrelated events.
- **G28** (40 records, 24 unique headlines, 10 outlets, 28-29 Dec): AFL player Jarman Impey missing after a Murray River boat capsize near Torrumbarry, then found dead; search, identification, tributes. One event.
- **G83** (40 records): identical 40 links to G28 — duplicate group entry for the same Jarman Impey event. One event.
