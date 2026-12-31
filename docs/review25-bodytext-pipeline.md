# Body text pipeline run summary

- Run at: 2026-12-31T03:30:54Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T03:30:54Z

## Counts

- Links seen: 4927
- Fetched: 30
- Would fetch: 30
- Already done: 1064
- Skipped by age: 1366
- Skipped by cap: 0
- Skipped blocked domain: 2467
- Not attempted (time budget): 0
- Text kinds fetched: full=29, standfirst=1, none=0
- Day file text kinds: full=125, standfirst=9, none=0
- Results: ok=29, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 375 | 0 | 0 | 0 | 0 | 0 | 375 | - |
| afr | 127 | 1 | 1 | 45 | 81 | 0 | 0 | 2026-12-31T02:26:11Z to 2026-12-31T02:26:11Z |
| canberra-times | 84 | 2 | 2 | 23 | 59 | 0 | 0 | 2026-12-31T02:01:44Z to 2026-12-31T03:09:12Z |
| courier-mail | 416 | 0 | 0 | 0 | 0 | 0 | 416 | - |
| daily-telegraph | 393 | 0 | 0 | 0 | 0 | 0 | 393 | - |
| guardian-au | 634 | 4 | 4 | 232 | 398 | 0 | 0 | 2026-12-31T02:08:58Z to 2026-12-31T03:00:38Z |
| herald-sun | 459 | 0 | 0 | 0 | 0 | 0 | 459 | - |
| mercury | 298 | 0 | 0 | 0 | 0 | 0 | 298 | - |
| smh | 426 | 4 | 4 | 223 | 199 | 0 | 0 | 2026-12-31T02:26:30Z to 2026-12-31T03:02:34Z |
| the-age | 421 | 4 | 4 | 219 | 198 | 0 | 0 | 2026-12-31T02:26:30Z to 2026-12-31T03:02:34Z |
| the-australian | 526 | 0 | 0 | 0 | 0 | 0 | 526 | - |
| the-west-australian | 768 | 15 | 15 | 322 | 431 | 0 | 0 | 2026-12-30T23:04:21Z to 2026-12-31T03:17:51Z |
| **Total** | **4927** | **30** | **30** | **1064** | **1366** | **0** | **2467** | |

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
