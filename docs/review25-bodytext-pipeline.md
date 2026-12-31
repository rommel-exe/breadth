# Body text pipeline run summary

- Run at: 2026-12-31T06:31:30Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T06:31:30Z

## Counts

- Links seen: 5055
- Fetched: 50
- Would fetch: 50
- Already done: 1125
- Skipped by age: 1361
- Skipped by cap: 0
- Skipped blocked domain: 2519
- Not attempted (time budget): 0
- Text kinds fetched: full=40, standfirst=10, none=0
- Day file text kinds: full=194, standfirst=22, none=0
- Results: ok=40, paywall=10, standfirst=10, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 379 | 0 | 0 | 0 | 0 | 0 | 379 | - |
| afr | 131 | 0 | 0 | 50 | 81 | 0 | 0 | - |
| canberra-times | 88 | 3 | 3 | 26 | 59 | 0 | 0 | 2026-12-31T04:32:33Z to 2026-12-31T06:00:42Z |
| courier-mail | 427 | 0 | 0 | 0 | 0 | 0 | 427 | - |
| daily-telegraph | 402 | 0 | 0 | 0 | 0 | 0 | 402 | - |
| guardian-au | 650 | 16 | 16 | 237 | 397 | 0 | 0 | 2026-12-31T05:00:41Z to 2026-12-31T06:18:30Z |
| herald-sun | 469 | 0 | 0 | 0 | 0 | 0 | 469 | - |
| mercury | 302 | 0 | 0 | 0 | 0 | 0 | 302 | - |
| smh | 441 | 11 | 11 | 233 | 197 | 0 | 0 | 2026-12-31T05:00:00Z to 2026-12-31T06:04:47Z |
| the-age | 435 | 10 | 10 | 229 | 196 | 0 | 0 | 2026-12-31T05:00:00Z to 2026-12-31T06:04:47Z |
| the-australian | 540 | 0 | 0 | 0 | 0 | 0 | 540 | - |
| the-west-australian | 791 | 10 | 10 | 350 | 431 | 0 | 0 | 2026-12-30T19:00:00Z to 2026-12-31T06:30:37Z |
| **Total** | **5055** | **50** | **50** | **1125** | **1361** | **0** | **2519** | |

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
