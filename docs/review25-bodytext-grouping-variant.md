# Review 25 body-text grouping variant

Variant: fill missing record fields from all 446 sidecar rows (376 ok with text) before grouping.

| Metric | Before (report-only) | Variant |
|---|---:|---:|
| Recall /81 | 31/81 | 27/81 |
| Recall /68 | 28/68 | 25/68 |
| Wrong corrected | 4 | 16 |
| Wrong raw | 14 | 26 |
| Largest component | 22 | 22 |
| Max outlet | 7 | 7 |
| Card gate | PASS cards=466 bad=0 | PASS cards=463 bad=0 |

**Result: REFUSED and rolled back to report-only.** The wrong-pair limit (wrong <= 4) failed: 16 corrected and 26 raw. Recall also fell. Largest component and max outlet passed. The verify NEW single-event check had 1 day-bad card, but the card gate passed.

No default change was committed; `bodytext_rows` remains opt-in for tests and report-only tooling.
