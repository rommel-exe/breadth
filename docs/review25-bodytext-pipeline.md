# Body text pipeline run summary

- Run at: 2026-12-31T11:32:33Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T11:32:33Z

## Counts

- Links seen: 5270
- Fetched: 5
- Would fetch: 5
- Already done: 1280
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2626
- Not attempted (time budget): 0
- Text kinds fetched: full=3, standfirst=2, none=0
- Day file text kinds: full=271, standfirst=55, none=0
- Results: ok=3, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 398 | 0 | 0 | 0 | 0 | 0 | 398 | - |
| afr | 132 | 0 | 0 | 51 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 451 | 0 | 0 | 0 | 0 | 0 | 451 | - |
| daily-telegraph | 418 | 0 | 0 | 0 | 0 | 0 | 418 | - |
| guardian-au | 673 | 0 | 0 | 278 | 395 | 0 | 0 | - |
| herald-sun | 484 | 0 | 0 | 0 | 0 | 0 | 484 | - |
| mercury | 315 | 0 | 0 | 0 | 0 | 0 | 315 | - |
| smh | 467 | 1 | 1 | 269 | 197 | 0 | 0 | 2026-12-31T11:10:36Z to 2026-12-31T11:10:36Z |
| the-age | 461 | 1 | 1 | 264 | 196 | 0 | 0 | 2026-12-31T11:10:36Z to 2026-12-31T11:10:36Z |
| the-australian | 560 | 0 | 0 | 0 | 0 | 0 | 560 | - |
| the-west-australian | 823 | 3 | 3 | 389 | 431 | 0 | 0 | 2026-12-31T11:04:27Z to 2026-12-31T11:25:35Z |
| **Total** | **5270** | **5** | **5** | **1280** | **1359** | **0** | **2626** | |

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
