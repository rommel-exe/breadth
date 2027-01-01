# Body text pipeline run summary

- Run at: 2027-01-01T11:32:50Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T11:32:50Z

## Counts

- Links seen: 6383
- Fetched: 7
- Would fetch: 7
- Already done: 1763
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3256
- Not attempted (time budget): 0
- Text kinds fetched: full=7, standfirst=0, none=0
- Day file text kinds: full=220, standfirst=50, none=7
- Results: ok=7, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 496 | 0 | 0 | 0 | 0 | 0 | 496 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 555 | 0 | 0 | 0 | 0 | 0 | 555 | - |
| daily-telegraph | 506 | 0 | 0 | 0 | 0 | 0 | 506 | - |
| guardian-au | 782 | 4 | 4 | 385 | 393 | 0 | 0 | 2027-01-01T10:30:16Z to 2027-01-01T11:00:18Z |
| herald-sun | 606 | 0 | 0 | 0 | 0 | 0 | 606 | - |
| mercury | 380 | 0 | 0 | 0 | 0 | 0 | 380 | - |
| smh | 567 | 0 | 0 | 370 | 197 | 0 | 0 | - |
| the-age | 559 | 0 | 0 | 363 | 196 | 0 | 0 | - |
| the-australian | 713 | 0 | 0 | 0 | 0 | 0 | 713 | - |
| the-west-australian | 961 | 3 | 3 | 527 | 431 | 0 | 0 | 2027-01-01T11:14:39Z to 2027-01-01T11:30:00Z |
| **Total** | **6383** | **7** | **7** | **1763** | **1357** | **0** | **3256** | |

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
