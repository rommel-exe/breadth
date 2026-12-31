# Body text pipeline run summary

- Run at: 2026-12-31T14:04:03Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T14:04:03Z

## Counts

- Links seen: 5392
- Fetched: 12
- Would fetch: 12
- Already done: 1326
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2695
- Not attempted (time budget): 0
- Text kinds fetched: full=12, standfirst=0, none=0
- Day file text kinds: full=317, standfirst=61, none=1
- Results: ok=12, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 414 | 0 | 0 | 0 | 0 | 0 | 414 | - |
| afr | 136 | 0 | 0 | 55 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 461 | 0 | 0 | 0 | 0 | 0 | 461 | - |
| daily-telegraph | 429 | 0 | 0 | 0 | 0 | 0 | 429 | - |
| guardian-au | 693 | 4 | 4 | 294 | 395 | 0 | 0 | 2026-12-31T13:13:28Z to 2026-12-31T13:30:45Z |
| herald-sun | 489 | 0 | 0 | 0 | 0 | 0 | 489 | - |
| mercury | 320 | 0 | 0 | 0 | 0 | 0 | 320 | - |
| smh | 477 | 4 | 4 | 276 | 197 | 0 | 0 | 2026-12-31T14:00:00Z to 2026-12-31T14:00:00Z |
| the-age | 471 | 4 | 4 | 271 | 196 | 0 | 0 | 2026-12-31T14:00:00Z to 2026-12-31T14:00:00Z |
| the-australian | 582 | 0 | 0 | 0 | 0 | 0 | 582 | - |
| the-west-australian | 832 | 0 | 0 | 401 | 431 | 0 | 0 | - |
| **Total** | **5392** | **12** | **12** | **1326** | **1359** | **0** | **2695** | |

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
