# Body text pipeline run summary

- Run at: 2026-12-31T00:00:35Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T00:00:35Z

## Counts

- Links seen: 4769
- Fetched: 37
- Would fetch: 37
- Already done: 960
- Skipped by age: 1369
- Skipped by cap: 0
- Skipped blocked domain: 2403
- Not attempted (time budget): 0
- Text kinds fetched: full=34, standfirst=3, none=0
- Day file text kinds: full=34, standfirst=3, none=0
- Results: ok=34, paywall=3, standfirst=3, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 365 | 0 | 0 | 0 | 0 | 0 | 365 | - |
| afr | 123 | 3 | 3 | 39 | 81 | 0 | 0 | 2026-12-30T22:39:19Z to 2026-12-30T23:53:47Z |
| canberra-times | 79 | 0 | 0 | 20 | 59 | 0 | 0 | - |
| courier-mail | 409 | 0 | 0 | 0 | 0 | 0 | 409 | - |
| daily-telegraph | 387 | 0 | 0 | 0 | 0 | 0 | 387 | - |
| guardian-au | 619 | 5 | 5 | 216 | 398 | 0 | 0 | 2026-12-30T21:47:14Z to 2026-12-30T23:44:12Z |
| herald-sun | 447 | 0 | 0 | 0 | 0 | 0 | 447 | - |
| mercury | 290 | 0 | 0 | 0 | 0 | 0 | 290 | - |
| smh | 405 | 8 | 8 | 197 | 200 | 0 | 0 | 2026-12-30T22:56:39Z to 2026-12-30T23:40:42Z |
| the-age | 401 | 8 | 8 | 193 | 200 | 0 | 0 | 2026-12-30T22:56:39Z to 2026-12-30T23:40:42Z |
| the-australian | 505 | 0 | 0 | 0 | 0 | 0 | 505 | - |
| the-west-australian | 739 | 13 | 13 | 295 | 431 | 0 | 0 | 2026-12-30T16:33:48Z to 2026-12-30T23:54:03Z |
| **Total** | **4769** | **37** | **37** | **960** | **1369** | **0** | **2403** | |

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
