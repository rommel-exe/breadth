# Body text pipeline run summary

- Run at: 2026-12-31T05:00:54Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T05:00:54Z

## Counts

- Links seen: 4984
- Fetched: 32
- Would fetch: 32
- Already done: 1094
- Skipped by age: 1365
- Skipped by cap: 0
- Skipped blocked domain: 2493
- Not attempted (time budget): 0
- Text kinds fetched: full=29, standfirst=3, none=0
- Day file text kinds: full=154, standfirst=12, none=0
- Results: ok=29, paywall=3, standfirst=3, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 378 | 0 | 0 | 0 | 0 | 0 | 378 | - |
| afr | 131 | 4 | 4 | 46 | 81 | 0 | 0 | 2026-12-31T04:17:49Z to 2026-12-31T04:59:16Z |
| canberra-times | 85 | 1 | 1 | 25 | 59 | 0 | 0 | 2026-12-31T00:00:00Z to 2026-12-31T00:00:00Z |
| courier-mail | 420 | 0 | 0 | 0 | 0 | 0 | 420 | - |
| daily-telegraph | 397 | 0 | 0 | 0 | 0 | 0 | 397 | - |
| guardian-au | 634 | 1 | 1 | 236 | 397 | 0 | 0 | 2026-12-31T04:37:39Z to 2026-12-31T04:37:39Z |
| herald-sun | 463 | 0 | 0 | 0 | 0 | 0 | 463 | - |
| mercury | 301 | 0 | 0 | 0 | 0 | 0 | 301 | - |
| smh | 432 | 6 | 6 | 227 | 199 | 0 | 0 | 2026-12-31T04:00:00Z to 2026-12-31T04:50:00Z |
| the-age | 427 | 6 | 6 | 223 | 198 | 0 | 0 | 2026-12-31T04:00:00Z to 2026-12-31T04:50:00Z |
| the-australian | 534 | 0 | 0 | 0 | 0 | 0 | 534 | - |
| the-west-australian | 782 | 14 | 14 | 337 | 431 | 0 | 0 | 2026-12-31T01:09:19Z to 2026-12-31T04:54:32Z |
| **Total** | **4984** | **32** | **32** | **1094** | **1365** | **0** | **2493** | |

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
