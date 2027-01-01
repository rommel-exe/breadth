# Body text pipeline run summary

- Run at: 2027-01-01T07:02:59Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T07:02:59Z

## Counts

- Links seen: 6190
- Fetched: 10
- Would fetch: 10
- Already done: 1659
- Skipped by age: 1358
- Skipped by cap: 0
- Skipped blocked domain: 3163
- Not attempted (time budget): 0
- Text kinds fetched: full=8, standfirst=2, none=0
- Day file text kinds: full=153, standfirst=16, none=5
- Results: ok=8, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 485 | 0 | 0 | 0 | 0 | 0 | 485 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 102 | 0 | 0 | 43 | 59 | 0 | 0 | - |
| courier-mail | 542 | 0 | 0 | 0 | 0 | 0 | 542 | - |
| daily-telegraph | 497 | 0 | 0 | 0 | 0 | 0 | 497 | - |
| guardian-au | 761 | 0 | 0 | 367 | 394 | 0 | 0 | - |
| herald-sun | 594 | 0 | 0 | 0 | 0 | 0 | 594 | - |
| mercury | 368 | 0 | 0 | 0 | 0 | 0 | 368 | - |
| smh | 545 | 1 | 1 | 347 | 197 | 0 | 0 | 2027-01-01T07:01:11Z to 2027-01-01T07:01:11Z |
| the-age | 537 | 1 | 1 | 340 | 196 | 0 | 0 | 2027-01-01T07:01:11Z to 2027-01-01T07:01:11Z |
| the-australian | 677 | 0 | 0 | 0 | 0 | 0 | 677 | - |
| the-west-australian | 927 | 8 | 8 | 488 | 431 | 0 | 0 | 2027-01-01T05:35:00Z to 2027-01-01T07:01:48Z |
| **Total** | **6190** | **10** | **10** | **1659** | **1358** | **0** | **3163** | |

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
