# Body text pipeline run summary

- Run at: 2026-12-31T21:02:36Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T21:02:36Z

## Counts

- Links seen: 5663
- Fetched: 7
- Would fetch: 7
- Already done: 1452
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2845
- Not attempted (time budget): 0
- Text kinds fetched: full=4, standfirst=3, none=0
- Day file text kinds: full=427, standfirst=72, none=1
- Results: ok=4, paywall=3, standfirst=3, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 439 | 0 | 0 | 0 | 0 | 0 | 439 | - |
| afr | 145 | 1 | 1 | 63 | 81 | 0 | 0 | 2026-12-31T20:44:34Z to 2026-12-31T20:44:34Z |
| canberra-times | 94 | 0 | 0 | 35 | 59 | 0 | 0 | - |
| courier-mail | 485 | 0 | 0 | 0 | 0 | 0 | 485 | - |
| daily-telegraph | 452 | 0 | 0 | 0 | 0 | 0 | 452 | - |
| guardian-au | 725 | 3 | 3 | 327 | 395 | 0 | 0 | 2026-12-31T17:43:10Z to 2026-12-31T20:27:00Z |
| herald-sun | 529 | 0 | 0 | 0 | 0 | 0 | 529 | - |
| mercury | 334 | 0 | 0 | 0 | 0 | 0 | 334 | - |
| smh | 503 | 1 | 1 | 305 | 197 | 0 | 0 | 2026-12-31T20:36:19Z to 2026-12-31T20:36:19Z |
| the-age | 496 | 1 | 1 | 299 | 196 | 0 | 0 | 2026-12-31T20:36:19Z to 2026-12-31T20:36:19Z |
| the-australian | 606 | 0 | 0 | 0 | 0 | 0 | 606 | - |
| the-west-australian | 855 | 1 | 1 | 423 | 431 | 0 | 0 | 2026-12-31T21:02:00Z to 2026-12-31T21:02:00Z |
| **Total** | **5663** | **7** | **7** | **1452** | **1359** | **0** | **2845** | |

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
