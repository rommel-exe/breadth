# Body text pipeline run summary

- Run at: 2026-12-31T13:05:13Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T13:05:13Z

## Counts

- Links seen: 5324
- Fetched: 20
- Would fetch: 20
- Already done: 1295
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2650
- Not attempted (time budget): 0
- Text kinds fetched: full=13, standfirst=6, none=1
- Day file text kinds: full=294, standfirst=61, none=1
- Results: ok=13, paywall=6, standfirst=6, no_article=1, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 398 | 0 | 0 | 0 | 0 | 0 | 398 | - |
| afr | 135 | 3 | 3 | 51 | 81 | 0 | 0 | 2026-12-31T13:00:00Z to 2026-12-31T13:01:00Z |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 453 | 0 | 0 | 0 | 0 | 0 | 453 | - |
| daily-telegraph | 419 | 0 | 0 | 0 | 0 | 0 | 419 | - |
| guardian-au | 683 | 3 | 3 | 285 | 395 | 0 | 0 | 2026-12-31T12:00:49Z to 2026-12-31T12:20:42Z |
| herald-sun | 488 | 0 | 0 | 0 | 0 | 0 | 488 | - |
| mercury | 318 | 0 | 0 | 0 | 0 | 0 | 318 | - |
| smh | 473 | 6 | 6 | 270 | 197 | 0 | 0 | 2026-12-31T12:59:00Z to 2026-12-31T13:01:00Z |
| the-age | 467 | 6 | 6 | 265 | 196 | 0 | 0 | 2026-12-31T12:59:00Z to 2026-12-31T13:01:00Z |
| the-australian | 574 | 0 | 0 | 0 | 0 | 0 | 574 | - |
| the-west-australian | 828 | 2 | 2 | 395 | 431 | 0 | 0 | 2026-12-31T12:53:12Z to 2026-12-31T13:01:00Z |
| **Total** | **5324** | **20** | **20** | **1295** | **1359** | **0** | **2650** | |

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
