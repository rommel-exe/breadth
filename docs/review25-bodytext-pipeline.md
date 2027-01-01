# Body text pipeline run summary

- Run at: 2027-01-01T04:33:02Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T04:33:02Z

## Counts

- Links seen: 6036
- Fetched: 5
- Would fetch: 5
- Already done: 1584
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 3088
- Not attempted (time budget): 0
- Text kinds fetched: full=5, standfirst=0, none=0
- Day file text kinds: full=79, standfirst=10, none=3
- Results: ok=5, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 472 | 0 | 0 | 0 | 0 | 0 | 472 | - |
| afr | 153 | 0 | 0 | 72 | 81 | 0 | 0 | - |
| canberra-times | 102 | 1 | 1 | 42 | 59 | 0 | 0 | 2027-01-01T04:17:17Z to 2027-01-01T04:17:17Z |
| courier-mail | 527 | 0 | 0 | 0 | 0 | 0 | 527 | - |
| daily-telegraph | 485 | 0 | 0 | 0 | 0 | 0 | 485 | - |
| guardian-au | 746 | 0 | 0 | 351 | 395 | 0 | 0 | - |
| herald-sun | 583 | 0 | 0 | 0 | 0 | 0 | 583 | - |
| mercury | 362 | 0 | 0 | 0 | 0 | 0 | 362 | - |
| smh | 531 | 1 | 1 | 333 | 197 | 0 | 0 | 2027-01-01T04:30:00Z to 2027-01-01T04:30:00Z |
| the-age | 524 | 1 | 1 | 327 | 196 | 0 | 0 | 2027-01-01T04:30:00Z to 2027-01-01T04:30:00Z |
| the-australian | 659 | 0 | 0 | 0 | 0 | 0 | 659 | - |
| the-west-australian | 892 | 2 | 2 | 459 | 431 | 0 | 0 | 2027-01-01T04:00:00Z to 2027-01-01T04:20:00Z |
| **Total** | **6036** | **5** | **5** | **1584** | **1359** | **0** | **3088** | |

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
