# Body text pipeline run summary

- Run at: 2026-12-31T09:30:55Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T09:30:55Z

## Counts

- Links seen: 5172
- Fetched: 15
- Would fetch: 15
- Already done: 1246
- Skipped by age: 1360
- Skipped by cap: 0
- Skipped blocked domain: 2551
- Not attempted (time budget): 0
- Text kinds fetched: full=15, standfirst=0, none=0
- Day file text kinds: full=251, standfirst=51, none=0
- Results: ok=15, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 380 | 0 | 0 | 0 | 0 | 0 | 380 | - |
| afr | 132 | 0 | 0 | 51 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 432 | 0 | 0 | 0 | 0 | 0 | 432 | - |
| daily-telegraph | 407 | 0 | 0 | 0 | 0 | 0 | 407 | - |
| guardian-au | 667 | 5 | 5 | 266 | 396 | 0 | 0 | 2026-12-31T08:59:29Z to 2026-12-31T09:08:50Z |
| herald-sun | 479 | 0 | 0 | 0 | 0 | 0 | 479 | - |
| mercury | 307 | 0 | 0 | 0 | 0 | 0 | 307 | - |
| smh | 464 | 3 | 3 | 264 | 197 | 0 | 0 | 2026-12-31T09:09:49Z to 2026-12-31T09:27:51Z |
| the-age | 458 | 3 | 3 | 259 | 196 | 0 | 0 | 2026-12-31T09:09:49Z to 2026-12-31T09:27:51Z |
| the-australian | 546 | 0 | 0 | 0 | 0 | 0 | 546 | - |
| the-west-australian | 812 | 4 | 4 | 377 | 431 | 0 | 0 | 2026-12-31T09:04:00Z to 2026-12-31T09:28:16Z |
| **Total** | **5172** | **15** | **15** | **1246** | **1360** | **0** | **2551** | |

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
