# Review 25 baseline table (frozen truth)

Frozen measurement truth: `docs/event-2b-pair-truth-frozen-2026-12-31.json`

- sha256: `05e037893163a8623c45c992d35e0e45561c83c1509dd6dfa8f99329b14e1264`
- Rows in frozen truth: 1821.
- The verify tool defaults to this frozen file. Every full verify and probe must pass `--truth docs/event-2b-pair-truth-frozen-2026-12-31.json` or use the default.
- The engine is judged on the `wrong corrected vs frozen` column.

The four new rows (rows 1822-1825: two Aiden Markram pairs and two Jarman Impey pairs) were added after `2026-12-31`. They are in `docs/review25-new-labels.json` as advice only and are in the live `docs/event-2b-pair-truth.json`. They are **not part of the frozen set** and appear only in the live column.

All runs use snapshot `2026-12-29T07:32:30Z` and the fixed truth-first counter in `tools/event2b_review10_verify.py`.

| Commit | Recall /81 | Recall /68 | Merged pairs | Wrong corrected vs frozen | Wrong corrected vs live labels | Unlabelled | Cards | Old precision | Old confirmed precision | New precision | New confirmed precision |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `52d0926` | 25/81 | 23/68 | 2029 | 8 | 4 | 569 | 453 | 0.7726 | 0.7031 | 0.9978 | 0.9978 |
| `b4a016b` | 26/81 | 24/68 | 1898 | 4 | 0 | 511 | 452 | 0.7699 | 0.6547 | 0.9978 | 0.9978 |
| `e199817` | 26/81 | 24/68 | 1898 | 4 | 0 | 511 | 452 | 0.7699 | 0.6547 | 0.9978 | 0.9978 |
| `ab8dfeb` | 26/81 | 24/68 | 1898 | 4 | 0 | 511 | 452 | 0.7699 | 0.6547 | 0.9978 | 0.9978 |

## Current head

The current head is the freeze-and-probe commit containing this table, one commit above `ab8dfeb`. It has the same engine as `ab8dfeb`; no engine rule changed. Its headline count is the frozen column: **wrong corrected vs frozen = 4** (raw verify wrong = 14; the four uncovered pairs are now advice-only live labels, not frozen truth). The live column is 0.

Raw verify wrong counts for audit: `52d0926` 24, `b4a016b` 14, `e199817` 14, `ab8dfeb` 14 (frozen runs). With live labels the raw counts become 20, 10, 10, 10.
