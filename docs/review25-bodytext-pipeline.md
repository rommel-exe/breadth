# Body text pipeline run summary

- Run at: 2027-01-01T09:03:06Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T09:03:06Z

## Counts

- Links seen: 6291
- Fetched: 3
- Would fetch: 3
- Already done: 1724
- Skipped by age: 1358
- Skipped by cap: 0
- Skipped blocked domain: 3206
- Not attempted (time budget): 0
- Text kinds fetched: full=3, standfirst=0, none=0
- Day file text kinds: full=191, standfirst=36, none=7
- Results: ok=3, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 492 | 0 | 0 | 0 | 0 | 0 | 492 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 552 | 0 | 0 | 0 | 0 | 0 | 552 | - |
| daily-telegraph | 502 | 0 | 0 | 0 | 0 | 0 | 502 | - |
| guardian-au | 769 | 0 | 0 | 375 | 394 | 0 | 0 | - |
| herald-sun | 599 | 0 | 0 | 0 | 0 | 0 | 599 | - |
| mercury | 374 | 0 | 0 | 0 | 0 | 0 | 374 | - |
| smh | 560 | 0 | 0 | 363 | 197 | 0 | 0 | - |
| the-age | 552 | 1 | 1 | 355 | 196 | 0 | 0 | 2027-01-01T09:00:00Z to 2027-01-01T09:00:00Z |
| the-australian | 687 | 0 | 0 | 0 | 0 | 0 | 687 | - |
| the-west-australian | 946 | 2 | 2 | 513 | 431 | 0 | 0 | 2027-01-01T08:38:00Z to 2027-01-01T08:46:10Z |
| **Total** | **6291** | **3** | **3** | **1724** | **1358** | **0** | **3206** | |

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
