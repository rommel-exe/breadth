# Review 25 body-text backfill

Date range: 2026-12-15 to 2026-12-29. Audit dates: 2026-12-15 to 2026-12-29 (15 days). Input links: 3115 (unique 3115).

**Cap this run:** max **320** fetches and **210** seconds. Fetches attempted: **252**. Elapsed: 195.363s. Stopped reason: `max_seconds`. Remaining eligible: 1041.

Resumable rule: skip every link already in any sidecar file. Links from News Corp outlets and AFR are recorded as permanently unknown and are not fetched this round.

## Run counts

- Already in sidecar (skipped, no fetch): 194
- Known permanently blocked (skipped, no fetch): 1628
- Fetches attempted this run: 252
- Rows written this run: 252
- This run statuses: {'ok': 182, 'empty': 70}
- This run textKind: {'full': 181, 'none': 70, 'standfirst': 1}
- This run reasons: {'ok': 182, 'empty': 70}

## Per-day coverage after run

| Date | Links | Sidecar rows | Full | Standfirst | None | ok | blocked_bot | paywall | empty | error | Attempted this run |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-12-15 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| 2026-12-16 | 3 | 2 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 2 |
| 2026-12-17 | 3 | 3 | 3 | 0 | 0 | 3 | 0 | 0 | 0 | 0 | 3 |
| 2026-12-18 | 3 | 2 | 1 | 0 | 1 | 1 | 0 | 0 | 1 | 0 | 2 |
| 2026-12-19 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| 2026-12-20 | 2 | 2 | 2 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 2 |
| 2026-12-21 | 5 | 5 | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 5 |
| 2026-12-22 | 15 | 10 | 10 | 0 | 0 | 10 | 0 | 0 | 0 | 0 | 9 |
| 2026-12-23 | 47 | 41 | 40 | 0 | 1 | 40 | 0 | 0 | 1 | 0 | 40 |
| 2026-12-24 | 490 | 50 | 36 | 0 | 14 | 36 | 0 | 0 | 14 | 0 | 32 |
| 2026-12-25 | 228 | 55 | 39 | 2 | 14 | 41 | 0 | 0 | 14 | 0 | 36 |
| 2026-12-26 | 288 | 31 | 30 | 1 | 0 | 31 | 0 | 0 | 0 | 0 | 25 |
| 2026-12-27 | 766 | 70 | 54 | 0 | 16 | 54 | 0 | 0 | 16 | 0 | 43 |
| 2026-12-28 | 982 | 119 | 84 | 21 | 14 | 105 | 0 | 0 | 14 | 0 | 29 |
| 2026-12-29 | 281 | 54 | 36 | 8 | 10 | 44 | 0 | 0 | 10 | 0 | 22 |

Coverage totals: full **344**, standfirst **32**, none **70**.

## Blocked and non-ok counts per outlet

| Outlet | Rows | Full | Standfirst | None | Reasons |
|---|---:|---:|---:|---:|---|
| canberra-times | 53 | 53 | 0 | 0 | ok=53 |
| guardian-au | 134 | 131 | 1 | 2 | empty=2, ok=132 |
| smh | 70 | 21 | 15 | 34 | empty=34, ok=36 |
| the-age | 71 | 21 | 16 | 34 | empty=34, ok=37 |
| the-west-australian | 118 | 118 | 0 | 0 | ok=118 |

## Counts per reason

| Reason | Rows |
|---|---:|
| empty | 70 |
| ok | 376 |

Known permanently blocked outlets (not fetched this round):

- advertiser: {'permanently_unknown_news_corp_403': 225}
- afr: {'permanently_unknown_afr_paywall': 90}
- courier-mail: {'permanently_unknown_news_corp_403': 256}
- daily-telegraph: {'permanently_unknown_news_corp_403': 237}
- herald-sun: {'permanently_unknown_news_corp_403': 295}
- mercury: {'permanently_unknown_news_corp_403': 185}
- the-australian: {'permanently_unknown_news_corp_403': 340}

## Previously empty cards in the 40 data-blocked groups

- Cards without a sidecar row before backfill: **145** (138 unique links).
- Of those, 134 are News Corp or AFR cards (permanently unknown).
- Readable cards before backfill: 11. All 11 were attempted.
- Now with readable text: **7** (The West Australian 4, Guardian 3).
- Empty row, no text: 4. Still no sidecar row: 134 (the permanently blocked outlets).
- All 40 data-blocked groups now have all four fields agreeing across all cards: **0** (unchanged).
