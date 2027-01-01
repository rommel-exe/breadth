# Body text pipeline run summary

- Run at: 2027-01-01T15:04:09Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T15:04:09Z

## Counts

- Links seen: 6487
- Fetched: 4
- Would fetch: 4
- Already done: 1808
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3318
- Not attempted (time budget): 0
- Text kinds fetched: full=2, standfirst=2, none=0
- Day file text kinds: full=259, standfirst=52, none=8
- Results: ok=2, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 505 | 0 | 0 | 0 | 0 | 0 | 505 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 564 | 0 | 0 | 0 | 0 | 0 | 564 | - |
| daily-telegraph | 519 | 0 | 0 | 0 | 0 | 0 | 519 | - |
| guardian-au | 805 | 1 | 1 | 411 | 393 | 0 | 0 | 2027-01-01T14:48:29Z to 2027-01-01T14:48:29Z |
| herald-sun | 615 | 0 | 0 | 0 | 0 | 0 | 615 | - |
| mercury | 386 | 0 | 0 | 0 | 0 | 0 | 386 | - |
| smh | 571 | 1 | 1 | 373 | 197 | 0 | 0 | 2027-01-01T14:49:25Z to 2027-01-01T14:49:25Z |
| the-age | 563 | 1 | 1 | 366 | 196 | 0 | 0 | 2027-01-01T14:49:25Z to 2027-01-01T14:49:25Z |
| the-australian | 729 | 0 | 0 | 0 | 0 | 0 | 729 | - |
| the-west-australian | 972 | 1 | 1 | 540 | 431 | 0 | 0 | 2027-01-01T14:58:30Z to 2027-01-01T14:58:30Z |
| **Total** | **6487** | **4** | **4** | **1808** | **1357** | **0** | **3318** | |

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
