# Body text pipeline run summary

- Run at: 2026-12-30T19:13:31Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-30.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-28T19:13:31Z

## Counts

- Links seen: 4585
- Fetched: 218
- Would fetch: 400
- Already done: 445
- Skipped by age: 1311
- Skipped by cap: 112
- Skipped blocked domain: 2317
- Not attempted (time budget): 182
- Text kinds fetched: full=205, standfirst=10, none=3
- Day file text kinds: full=566, standfirst=88, none=9
- Results: ok=205, paywall=10, standfirst=10, no_article=3, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 350 | 0 | 0 | 0 | 0 | 0 | 350 | - |
| afr | 119 | 8 | 15 | 21 | 78 | 5 | 0 | 2026-12-29T01:00:00Z to 2026-12-30T19:07:51Z |
| canberra-times | 78 | 6 | 8 | 9 | 59 | 2 | 0 | 2026-12-29T01:05:45Z to 2026-12-29T18:30:00Z |
| courier-mail | 395 | 0 | 0 | 0 | 0 | 0 | 395 | - |
| daily-telegraph | 374 | 0 | 0 | 0 | 0 | 0 | 374 | - |
| guardian-au | 590 | 74 | 103 | 86 | 392 | 9 | 0 | 2026-12-29T01:01:16Z to 2026-12-30T18:24:29Z |
| herald-sun | 430 | 0 | 0 | 0 | 0 | 0 | 430 | - |
| mercury | 274 | 0 | 0 | 0 | 0 | 0 | 274 | - |
| smh | 386 | 33 | 77 | 95 | 183 | 31 | 0 | 2026-12-29T00:55:00Z to 2026-12-30T19:00:00Z |
| the-age | 382 | 36 | 74 | 94 | 183 | 31 | 0 | 2026-12-29T00:55:00Z to 2026-12-30T19:00:00Z |
| the-australian | 494 | 0 | 0 | 0 | 0 | 0 | 494 | - |
| the-west-australian | 713 | 61 | 123 | 140 | 416 | 34 | 0 | 2026-12-29T00:57:44Z to 2026-12-30T19:03:05Z |
| **Total** | **4585** | **218** | **400** | **445** | **1311** | **112** | **2317** | |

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
