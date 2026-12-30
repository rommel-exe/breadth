# Body text pipeline run summary

- Run at: 2026-12-30T22:31:07Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-30.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-28T22:31:07Z

## Counts

- Links seen: 4708
- Fetched: 64
- Would fetch: 64
- Already done: 896
- Skipped by age: 1369
- Skipped by cap: 0
- Skipped blocked domain: 2379
- Not attempted (time budget): 0
- Text kinds fetched: full=49, standfirst=15, none=0
- Day file text kinds: full=798, standfirst=152, none=10
- Results: ok=49, paywall=15, standfirst=15, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 361 | 0 | 0 | 0 | 0 | 0 | 361 | - |
| afr | 120 | 1 | 1 | 38 | 81 | 0 | 0 | 2026-12-30T21:24:56Z to 2026-12-30T21:24:56Z |
| canberra-times | 79 | 1 | 1 | 19 | 59 | 0 | 0 | 2026-12-29T00:04:26Z to 2026-12-29T00:04:26Z |
| courier-mail | 405 | 0 | 0 | 0 | 0 | 0 | 405 | - |
| daily-telegraph | 382 | 0 | 0 | 0 | 0 | 0 | 382 | - |
| guardian-au | 614 | 8 | 8 | 208 | 398 | 0 | 0 | 2026-12-28T22:37:50Z to 2026-12-30T22:23:23Z |
| herald-sun | 443 | 0 | 0 | 0 | 0 | 0 | 443 | - |
| mercury | 287 | 0 | 0 | 0 | 0 | 0 | 287 | - |
| smh | 397 | 17 | 17 | 180 | 200 | 0 | 0 | 2026-12-28T22:31:30Z to 2026-12-30T21:57:28Z |
| the-age | 393 | 17 | 17 | 176 | 200 | 0 | 0 | 2026-12-28T22:31:30Z to 2026-12-30T21:57:28Z |
| the-australian | 501 | 0 | 0 | 0 | 0 | 0 | 501 | - |
| the-west-australian | 726 | 20 | 20 | 275 | 431 | 0 | 0 | 2026-12-28T23:01:46Z to 2026-12-30T22:05:08Z |
| **Total** | **4708** | **64** | **64** | **896** | **1369** | **0** | **2379** | |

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
