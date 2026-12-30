# Review 25 baseline table (truth-first wrong-pair counter)

All three runs use the fixed truth-first counter in `tools/event2b_review10_verify.py` and each commit's own `docs/event-2b-pair-truth.json`, on snapshot `2026-12-29T07:32:30Z`.

| Commit | Recall /81 | Recall /68 | Merged pairs | Wrong raw | Wrong corrected | Unlabelled | Cards | Old precision | Old confirmed precision | New precision | New confirmed precision |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `52d0926` | 25/81 | 23/68 | 2029 | 24 | 8 | 569 | 453 | 0.7726 | 0.7031 | 0.9978 | 0.9978 |
| `b4a016b` | 26/81 | 24/68 | 1898 | 14 | 4 | 511 | 452 | 0.7699 | 0.6547 | 0.9978 | 0.9978 |
| `e199817` | 26/81 | 24/68 | 1898 | 14 | 4 | 511 | 452 | 0.7699 | 0.6547 | 0.9978 | 0.9978 |

## Current head

The current head is the commit containing this table, one commit above `e199817` (the counter and four truth labels commit). It adds the truth-first counter to the verify tool and four `same_event` truth rows for the Aiden Markram and Jarman Impey pairs. Its full verify on the same snapshot gives:

| Commit | Recall /81 | Recall /68 | Merged pairs | Wrong raw | Wrong corrected | Unlabelled | Cards | Old precision | Old confirmed precision | New precision | New confirmed precision |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Current head (above `e199817`) | 26/81 | 24/68 | 1898 | 10 | 0 | 511 | 452 | 0.7699 | 0.6547 | 0.9978 | 0.9978 |

`e199817` is the last pre-label baseline. The raw count at the current head is 10 because the four newly labelled pairs are now hand truth rows; the 10 remaining raw checker-wrong pairs are all truth-labelled `correct`, so the corrected count is 0. The verify pass/fail condition uses the corrected number.
