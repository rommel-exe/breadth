# Body text pipeline run summary

- Run at: 2026-12-31T14:34:50Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T14:34:50Z

## Counts

- Links seen: 5409
- Fetched: 13
- Would fetch: 13
- Already done: 1338
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2699
- Not attempted (time budget): 0
- Text kinds fetched: full=13, standfirst=0, none=0
- Day file text kinds: full=330, standfirst=61, none=1
- Results: ok=13, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 415 | 0 | 0 | 0 | 0 | 0 | 415 | - |
| afr | 136 | 0 | 0 | 55 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 462 | 0 | 0 | 0 | 0 | 0 | 462 | - |
| daily-telegraph | 430 | 0 | 0 | 0 | 0 | 0 | 430 | - |
| guardian-au | 705 | 12 | 12 | 298 | 395 | 0 | 0 | 2026-12-31T14:00:51Z to 2026-12-31T14:13:35Z |
| herald-sun | 490 | 0 | 0 | 0 | 0 | 0 | 490 | - |
| mercury | 320 | 0 | 0 | 0 | 0 | 0 | 320 | - |
| smh | 477 | 0 | 0 | 280 | 197 | 0 | 0 | - |
| the-age | 471 | 0 | 0 | 275 | 196 | 0 | 0 | - |
| the-australian | 582 | 0 | 0 | 0 | 0 | 0 | 582 | - |
| the-west-australian | 833 | 1 | 1 | 401 | 431 | 0 | 0 | 2026-12-31T14:13:10Z to 2026-12-31T14:13:10Z |
| **Total** | **5409** | **13** | **13** | **1338** | **1359** | **0** | **2699** | |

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
