# Stage 2B full-text field measurement

Snapshot: `2026-12-29T07:32:30Z`. Sample: 40 articles across the five allowed outlets (8 per outlet).
Only extracted fields (number with unit, day) were stored. No article body or HTML was stored.

## Fetch status

- canberra-times: sampled 8, fetched 8, number 3, day 8, statuses {'ok': 8}
- guardian-au: sampled 8, fetched 8, number 7, day 8, statuses {'ok': 8}
- smh: sampled 8, fetched 8, number 4, day 5, statuses {'ok': 8}
- the-age: sampled 8, fetched 8, number 4, day 5, statuses {'ok': 8}
- the-west-australian: sampled 8, fetched 8, number 2, day 8, statuses {'ok': 8}

## Coverage change on the fetched sample (before -> after full-text fields alone)

| Metric | Before | After | Change |
|---|---:|---:|---:|
| fullRecords | 18 | 18 | +0 |
| withNumber | 2 | 7 | +5 |
| withDayText | 0 | 0 | +0 |
| withNumberOrDayText | 2 | 7 | +5 |
| withNumberAndDayText | 0 | 0 | +0 |

## Whole-snapshot record fields and current-engine cards

- Records with number: 95 -> 100
- Records with day from text/fulltext: 128 -> 128
- Cards: 666 -> 666; multi-outlet 146 -> 146
- Cards with 1+ agreed fact (integrated engine): 61 -> 61
- Cards with 2+ agreed facts (integrated engine): 46 -> 46

Note: full text supplies only extracted number/day fields; it does not change subject/action typing or merge decisions. The main change is number/day field coverage and any extra second agreed fact that a shared day or number unlocks.

## Per-outlet fetch details

- canberra-times: 8/8 fetched, 3 with number, 8 with day
- guardian-au: 8/8 fetched, 7 with number, 8 with day
- smh: 8/8 fetched, 4 with number, 5 with day
- the-age: 8/8 fetched, 4 with number, 5 with day
- the-west-australian: 8/8 fetched, 2 with number, 8 with day
