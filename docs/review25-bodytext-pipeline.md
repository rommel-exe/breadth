# Body text pipeline run summary

- Run at: 2027-01-01T09:32:24Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T09:32:24Z

## Counts

- Links seen: 6314
- Fetched: 14
- Would fetch: 14
- Already done: 1727
- Skipped by age: 1358
- Skipped by cap: 0
- Skipped blocked domain: 3215
- Not attempted (time budget): 0
- Text kinds fetched: full=10, standfirst=4, none=0
- Day file text kinds: full=201, standfirst=40, none=7
- Results: ok=10, paywall=4, standfirst=4, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 493 | 0 | 0 | 0 | 0 | 0 | 493 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 553 | 0 | 0 | 0 | 0 | 0 | 553 | - |
| daily-telegraph | 502 | 0 | 0 | 0 | 0 | 0 | 502 | - |
| guardian-au | 774 | 5 | 5 | 375 | 394 | 0 | 0 | 2027-01-01T09:00:14Z to 2027-01-01T09:00:17Z |
| herald-sun | 599 | 0 | 0 | 0 | 0 | 0 | 599 | - |
| mercury | 375 | 0 | 0 | 0 | 0 | 0 | 375 | - |
| smh | 562 | 2 | 2 | 363 | 197 | 0 | 0 | 2027-01-01T09:04:27Z to 2027-01-01T09:04:58Z |
| the-age | 554 | 2 | 2 | 356 | 196 | 0 | 0 | 2027-01-01T09:04:27Z to 2027-01-01T09:04:58Z |
| the-australian | 693 | 0 | 0 | 0 | 0 | 0 | 693 | - |
| the-west-australian | 951 | 5 | 5 | 515 | 431 | 0 | 0 | 2027-01-01T08:13:21Z to 2027-01-01T09:13:21Z |
| **Total** | **6314** | **14** | **14** | **1727** | **1358** | **0** | **3215** | |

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
