# Body text pipeline run summary

- Run at: 2026-12-31T10:01:43Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T10:01:43Z

## Counts

- Links seen: 5188
- Fetched: 6
- Would fetch: 6
- Already done: 1261
- Skipped by age: 1360
- Skipped by cap: 0
- Skipped blocked domain: 2561
- Not attempted (time budget): 0
- Text kinds fetched: full=6, standfirst=0, none=0
- Day file text kinds: full=257, standfirst=51, none=0
- Results: ok=6, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 381 | 0 | 0 | 0 | 0 | 0 | 381 | - |
| afr | 132 | 0 | 0 | 51 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 434 | 0 | 0 | 0 | 0 | 0 | 434 | - |
| daily-telegraph | 407 | 0 | 0 | 0 | 0 | 0 | 407 | - |
| guardian-au | 668 | 1 | 1 | 271 | 396 | 0 | 0 | 2026-12-31T09:34:59Z to 2026-12-31T09:34:59Z |
| herald-sun | 480 | 0 | 0 | 0 | 0 | 0 | 480 | - |
| mercury | 308 | 0 | 0 | 0 | 0 | 0 | 308 | - |
| smh | 465 | 1 | 1 | 267 | 197 | 0 | 0 | 2026-12-31T10:00:00Z to 2026-12-31T10:00:00Z |
| the-age | 459 | 1 | 1 | 262 | 196 | 0 | 0 | 2026-12-31T10:00:00Z to 2026-12-31T10:00:00Z |
| the-australian | 551 | 0 | 0 | 0 | 0 | 0 | 551 | - |
| the-west-australian | 815 | 3 | 3 | 381 | 431 | 0 | 0 | 2026-12-31T09:44:20Z to 2026-12-31T10:00:00Z |
| **Total** | **5188** | **6** | **6** | **1261** | **1360** | **0** | **2561** | |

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
