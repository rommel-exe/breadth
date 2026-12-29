# Public data budget

Status: designed budget for `docs/data`, from the layout rules already in `collector/collect.py`, not from the current measurement. No live data was changed for this note.

## Design inputs

| Input | Value | Source |
|---|---|---|
| Retention window | 14 days | `MAX_AGE_DAYS = 14` in `collector/collect.py`; snapshot `oldestPublished` is 2026-12-15 against updated 2026-12-29 |
| Current daily rate | 220 articles/day | 3,068 live articles / 14 days = 219.1, rounded up |
| Peak daily rate | 440 articles/day | 2 x current rate, the synthetic growth test case |
| Peak articles in window | 6,160 | 14 days x 440/day |
| Measured bytes per article | 2,860 average; 3,522 worst full-shard average | 8,773,630 shard bytes / 3,068 articles on the 2026-12-29 snapshot |
| Design bytes per article | 3,600 | rounded above the worst measured shard average |
| Largest single story JSON | 32,571 bytes | measured on the same snapshot |
| Design unit ceiling | 40,000 bytes | rounded above the largest story; bounds rollover slack |
| Shard rollover target | 400,000 bytes | `SHARD_TARGET_BYTES` |
| Shard hard cap | 500,000 bytes | `SHARD_MAX_BYTES` |

## Worst case

- Peak payload at the design ceiling: 6,160 x 3,600 = 22,176,000 bytes.
- A full shard stops when the next unit would pass 400,000 bytes. Since one unit is at most 40,000 bytes, every full shard is at least 360,000 bytes. So the worst case needs at most ceil(22,176,000 / 360,000) = 62 shards.
- Worst-case shard bytes: 62 x 400,000 = 24,800,000 bytes.
- Index ceiling: 300,000 bytes. The current index is 72,194 bytes for 23 shards and 1,836 stories; 300,000 leaves room for the 62-shard, ~6,160-article case.
- Designed total budget: **25,100,000 bytes** (24.8 MB shards + 0.3 MB index). This is derived from the constants above, not copied from the current 8.8-9.2 MB reading.

## Current and synthetic measurements

- Current live snapshot (`2026-12-29T06:34:35Z`): 23 shards, 8,773,630 shard bytes + 70,785 index bytes = 8,844,415 bytes. Passes.
- Synthetic 2x current rate: 6,160 articles over 14 days at the measured 2,860 bytes/article; simulated rollover gives about 44-45 shards and about 17.7 MB + index. Passes.
- Synthetic 2x rate at the 3,600 byte design ceiling: 6,160 articles, worst-case payload 22,176,000 bytes; passes inside 25,100,000 bytes.
- Synthetic 3x current rate (660/day, 9,240 articles): exceeds 62 shards and 25,100,000 bytes; fails on purpose, proving the guard is real.

## Gate

`tests/adversarial_check.py` and `tests/data_budget_growth.py` use `tests/data_budget.py`:

- each shard <= 500,000 bytes (existing hard cap)
- shard count <= 62
- index <= 300,000 bytes
- shard bytes + index <= 25,100,000 bytes

The old 8,000,000 byte check and 40-shard check did not follow from any retention or growth rule. They broke when the live data crossed 8 MB. The new gate keeps the same 400 KB rollover and 500 KB hard cap, and sets the total from the 14-day 2x-rate worst case. A 3x rate fails the synthetic guard, so the next step is a design change (lower retention, smaller rollover, or smaller records), not raising the number again.
