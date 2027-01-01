# Body text pipeline run summary

- Run at: 2027-01-01T01:03:40Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T01:03:40Z

## Counts

- Links seen: 5837
- Fetched: 12
- Would fetch: 12
- Already done: 1512
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2954
- Not attempted (time budget): 0
- Text kinds fetched: full=8, standfirst=3, none=1
- Day file text kinds: full=18, standfirst=4, none=1
- Results: ok=8, paywall=3, standfirst=3, no_article=1, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 457 | 0 | 0 | 0 | 0 | 0 | 457 | - |
| afr | 149 | 1 | 1 | 67 | 81 | 0 | 0 | 2027-01-01T01:00:00Z to 2027-01-01T01:00:00Z |
| canberra-times | 98 | 2 | 2 | 37 | 59 | 0 | 0 | 2027-01-01T00:30:00Z to 2027-01-01T00:30:00Z |
| courier-mail | 502 | 0 | 0 | 0 | 0 | 0 | 502 | - |
| daily-telegraph | 468 | 0 | 0 | 0 | 0 | 0 | 468 | - |
| guardian-au | 736 | 1 | 1 | 340 | 395 | 0 | 0 | 2026-12-31T21:44:20Z to 2026-12-31T21:44:20Z |
| herald-sun | 551 | 0 | 0 | 0 | 0 | 0 | 551 | - |
| mercury | 345 | 0 | 0 | 0 | 0 | 0 | 345 | - |
| smh | 519 | 4 | 4 | 318 | 197 | 0 | 0 | 2027-01-01T00:35:04Z to 2027-01-01T01:02:19Z |
| the-age | 512 | 4 | 4 | 312 | 196 | 0 | 0 | 2027-01-01T00:35:04Z to 2027-01-01T01:02:19Z |
| the-australian | 631 | 0 | 0 | 0 | 0 | 0 | 631 | - |
| the-west-australian | 869 | 0 | 0 | 438 | 431 | 0 | 0 | - |
| **Total** | **5837** | **12** | **12** | **1512** | **1359** | **0** | **2954** | |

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
