# Body text pipeline run summary

- Run at: 2026-12-31T09:01:27Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T09:01:27Z

## Counts

- Links seen: 5150
- Fetched: 45
- Would fetch: 45
- Already done: 1201
- Skipped by age: 1360
- Skipped by cap: 0
- Skipped blocked domain: 2544
- Not attempted (time budget): 0
- Text kinds fetched: full=21, standfirst=24, none=0
- Day file text kinds: full=236, standfirst=51, none=0
- Results: ok=21, paywall=24, standfirst=24, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 380 | 0 | 0 | 0 | 0 | 0 | 380 | - |
| afr | 132 | 0 | 0 | 51 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 429 | 0 | 0 | 0 | 0 | 0 | 429 | - |
| daily-telegraph | 407 | 0 | 0 | 0 | 0 | 0 | 407 | - |
| guardian-au | 662 | 4 | 4 | 262 | 396 | 0 | 0 | 2026-12-31T08:00:44Z to 2026-12-31T08:00:46Z |
| herald-sun | 476 | 0 | 0 | 0 | 0 | 0 | 476 | - |
| mercury | 307 | 0 | 0 | 0 | 0 | 0 | 307 | - |
| smh | 461 | 16 | 16 | 248 | 197 | 0 | 0 | 2026-12-31T07:46:54Z to 2026-12-31T08:52:00Z |
| the-age | 455 | 17 | 17 | 242 | 196 | 0 | 0 | 2026-12-31T07:46:54Z to 2026-12-31T09:00:00Z |
| the-australian | 545 | 0 | 0 | 0 | 0 | 0 | 545 | - |
| the-west-australian | 808 | 8 | 8 | 369 | 431 | 0 | 0 | 2026-12-31T07:45:00Z to 2026-12-31T08:57:04Z |
| **Total** | **5150** | **45** | **45** | **1201** | **1360** | **0** | **2544** | |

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
