# Body text pipeline run summary

- Run at: 2027-01-01T13:04:12Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T13:04:12Z

## Counts

- Links seen: 6425
- Fetched: 8
- Would fetch: 8
- Already done: 1781
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3279
- Not attempted (time budget): 0
- Text kinds fetched: full=8, standfirst=0, none=0
- Day file text kinds: full=238, standfirst=50, none=8
- Results: ok=8, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 498 | 0 | 0 | 0 | 0 | 0 | 498 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 557 | 0 | 0 | 0 | 0 | 0 | 557 | - |
| daily-telegraph | 514 | 0 | 0 | 0 | 0 | 0 | 514 | - |
| guardian-au | 789 | 1 | 1 | 395 | 393 | 0 | 0 | 2027-01-01T13:02:44Z to 2027-01-01T13:02:44Z |
| herald-sun | 608 | 0 | 0 | 0 | 0 | 0 | 608 | - |
| mercury | 381 | 0 | 0 | 0 | 0 | 0 | 381 | - |
| smh | 570 | 3 | 3 | 370 | 197 | 0 | 0 | 2027-01-01T12:59:00Z to 2027-01-01T13:01:00Z |
| the-age | 562 | 3 | 3 | 363 | 196 | 0 | 0 | 2027-01-01T12:59:00Z to 2027-01-01T13:01:00Z |
| the-australian | 721 | 0 | 0 | 0 | 0 | 0 | 721 | - |
| the-west-australian | 967 | 1 | 1 | 535 | 431 | 0 | 0 | 2027-01-01T12:51:16Z to 2027-01-01T12:51:16Z |
| **Total** | **6425** | **8** | **8** | **1781** | **1357** | **0** | **3279** | |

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
