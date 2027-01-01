# Body text pipeline run summary

- Run at: 2027-01-01T04:03:35Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T04:03:35Z

## Counts

- Links seen: 6018
- Fetched: 8
- Would fetch: 8
- Already done: 1576
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 3075
- Not attempted (time budget): 0
- Text kinds fetched: full=5, standfirst=1, none=2
- Day file text kinds: full=74, standfirst=10, none=3
- Results: ok=5, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 471 | 0 | 0 | 0 | 0 | 0 | 471 | - |
| afr | 153 | 1 | 1 | 71 | 81 | 0 | 0 | 2027-01-01T03:57:42Z to 2027-01-01T03:57:42Z |
| canberra-times | 101 | 1 | 1 | 41 | 59 | 0 | 0 | 2027-01-01T03:30:00Z to 2027-01-01T03:30:00Z |
| courier-mail | 524 | 0 | 0 | 0 | 0 | 0 | 524 | - |
| daily-telegraph | 483 | 0 | 0 | 0 | 0 | 0 | 483 | - |
| guardian-au | 746 | 0 | 0 | 351 | 395 | 0 | 0 | - |
| herald-sun | 581 | 0 | 0 | 0 | 0 | 0 | 581 | - |
| mercury | 362 | 0 | 0 | 0 | 0 | 0 | 362 | - |
| smh | 530 | 1 | 1 | 332 | 197 | 0 | 0 | 2027-01-01T03:54:41Z to 2027-01-01T03:54:41Z |
| the-age | 523 | 1 | 1 | 326 | 196 | 0 | 0 | 2027-01-01T03:54:41Z to 2027-01-01T03:54:41Z |
| the-australian | 654 | 0 | 0 | 0 | 0 | 0 | 654 | - |
| the-west-australian | 890 | 4 | 4 | 455 | 431 | 0 | 0 | 2027-01-01T03:24:07Z to 2027-01-01T04:00:15Z |
| **Total** | **6018** | **8** | **8** | **1576** | **1359** | **0** | **3075** | |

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
