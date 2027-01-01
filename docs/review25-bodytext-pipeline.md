# Body text pipeline run summary

- Run at: 2027-01-01T05:03:35Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T05:03:35Z

## Counts

- Links seen: 6074
- Fetched: 17
- Would fetch: 17
- Already done: 1589
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 3109
- Not attempted (time budget): 0
- Text kinds fetched: full=14, standfirst=3, none=0
- Day file text kinds: full=93, standfirst=13, none=3
- Results: ok=14, paywall=3, standfirst=3, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 477 | 0 | 0 | 0 | 0 | 0 | 477 | - |
| afr | 154 | 1 | 1 | 72 | 81 | 0 | 0 | 2027-01-01T05:00:00Z to 2027-01-01T05:00:00Z |
| canberra-times | 102 | 0 | 0 | 43 | 59 | 0 | 0 | - |
| courier-mail | 533 | 0 | 0 | 0 | 0 | 0 | 533 | - |
| daily-telegraph | 488 | 0 | 0 | 0 | 0 | 0 | 488 | - |
| guardian-au | 747 | 1 | 1 | 351 | 395 | 0 | 0 | 2027-01-01T04:49:47Z to 2027-01-01T04:49:47Z |
| herald-sun | 587 | 0 | 0 | 0 | 0 | 0 | 587 | - |
| mercury | 363 | 0 | 0 | 0 | 0 | 0 | 363 | - |
| smh | 535 | 4 | 4 | 334 | 197 | 0 | 0 | 2027-01-01T04:36:37Z to 2027-01-01T05:00:00Z |
| the-age | 527 | 3 | 3 | 328 | 196 | 0 | 0 | 2027-01-01T04:36:37Z to 2027-01-01T05:00:00Z |
| the-australian | 661 | 0 | 0 | 0 | 0 | 0 | 661 | - |
| the-west-australian | 900 | 8 | 8 | 461 | 431 | 0 | 0 | 2027-01-01T04:35:58Z to 2027-01-01T05:01:45Z |
| **Total** | **6074** | **17** | **17** | **1589** | **1359** | **0** | **3109** | |

## Rules

- At most 400 new links per run.
- One request per link; no retries on 403 or 429.
- At least 1 second between requests to the same host.
- Any link already stored in a sidecar under docs/data/bodytext/ is skipped.
- Only links published in the last 48 hours are selected.
- Blocked outlet domains are skipped and counted as skipped blocked domain.
- A standfirst-only page stays status=paywall with textKind=standfirst and keeps the standfirst text.
- No paywall bypass, no login and no archive copies.
- If this step throws, the collector logs it and keeps the stored articles.
