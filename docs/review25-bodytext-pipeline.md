# Body text pipeline run summary

- Run at: 2026-12-31T02:00:46Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T02:00:46Z

## Counts

- Links seen: 4880
- Fetched: 45
- Would fetch: 45
- Already done: 1019
- Skipped by age: 1367
- Skipped by cap: 0
- Skipped blocked domain: 2449
- Not attempted (time budget): 0
- Text kinds fetched: full=41, standfirst=4, none=0
- Day file text kinds: full=96, standfirst=8, none=0
- Results: ok=41, paywall=4, standfirst=4, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 371 | 0 | 0 | 0 | 0 | 0 | 371 | - |
| afr | 126 | 2 | 2 | 43 | 81 | 0 | 0 | 2026-12-31T00:39:17Z to 2026-12-31T01:38:39Z |
| canberra-times | 82 | 0 | 0 | 23 | 59 | 0 | 0 | - |
| courier-mail | 413 | 0 | 0 | 0 | 0 | 0 | 413 | - |
| daily-telegraph | 392 | 0 | 0 | 0 | 0 | 0 | 392 | - |
| guardian-au | 630 | 9 | 9 | 223 | 398 | 0 | 0 | 2026-12-30T11:00:19Z to 2026-12-31T01:31:06Z |
| herald-sun | 457 | 0 | 0 | 0 | 0 | 0 | 457 | - |
| mercury | 296 | 0 | 0 | 0 | 0 | 0 | 296 | - |
| smh | 422 | 11 | 11 | 212 | 199 | 0 | 0 | 2026-12-31T00:36:39Z to 2026-12-31T01:50:42Z |
| the-age | 418 | 11 | 11 | 208 | 199 | 0 | 0 | 2026-12-31T00:36:39Z to 2026-12-31T01:50:42Z |
| the-australian | 520 | 0 | 0 | 0 | 0 | 0 | 520 | - |
| the-west-australian | 753 | 12 | 12 | 310 | 431 | 0 | 0 | 2026-12-31T00:38:02Z to 2026-12-31T01:55:27Z |
| **Total** | **4880** | **45** | **45** | **1019** | **1367** | **0** | **2449** | |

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
