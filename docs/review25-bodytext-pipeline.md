# Body text pipeline run summary

- Run at: 2026-12-31T23:02:50Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T23:02:50Z

## Counts

- Links seen: 5750
- Fetched: 15
- Would fetch: 15
- Already done: 1481
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2895
- Not attempted (time budget): 0
- Text kinds fetched: full=15, standfirst=0, none=0
- Day file text kinds: full=456, standfirst=80, none=1
- Results: ok=15, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 451 | 0 | 0 | 0 | 0 | 0 | 451 | - |
| afr | 147 | 0 | 0 | 66 | 81 | 0 | 0 | - |
| canberra-times | 95 | 1 | 1 | 35 | 59 | 0 | 0 | 2026-12-31T06:00:42Z to 2026-12-31T06:00:42Z |
| courier-mail | 494 | 0 | 0 | 0 | 0 | 0 | 494 | - |
| daily-telegraph | 459 | 0 | 0 | 0 | 0 | 0 | 459 | - |
| guardian-au | 730 | 3 | 3 | 332 | 395 | 0 | 0 | 2026-12-31T22:14:26Z to 2026-12-31T22:48:10Z |
| herald-sun | 538 | 0 | 0 | 0 | 0 | 0 | 538 | - |
| mercury | 338 | 0 | 0 | 0 | 0 | 0 | 338 | - |
| smh | 514 | 4 | 4 | 313 | 197 | 0 | 0 | 2026-12-31T22:34:44Z to 2026-12-31T23:01:36Z |
| the-age | 507 | 4 | 4 | 307 | 196 | 0 | 0 | 2026-12-31T22:34:44Z to 2026-12-31T23:01:36Z |
| the-australian | 615 | 0 | 0 | 0 | 0 | 0 | 615 | - |
| the-west-australian | 862 | 3 | 3 | 428 | 431 | 0 | 0 | 2026-12-31T22:44:19Z to 2026-12-31T23:01:19Z |
| **Total** | **5750** | **15** | **15** | **1481** | **1359** | **0** | **2895** | |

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
