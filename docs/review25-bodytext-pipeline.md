# Body text pipeline run summary

- Run at: 2026-12-30T16:15:38Z
- Mode: collect
- UTC day file: docs/data/bodytext/2026-12-30.jsonl.gz
- Max links per run: 120
- Max age hours: 48
- Age cutoff: 2026-12-28T16:15:38Z

## Counts

- Links seen: 4438
- Fetched: 120
- Would fetch: 120
- Already done: 120
- Skipped by age: 1237
- Skipped by cap: 710
- Skipped blocked domain: 2251
- Not attempted (time budget): 0
- Text kinds fetched: full=97, standfirst=23, none=0
- Day file text kinds: full=195, standfirst=39, none=6
- Results: ok=97, paywall=23, standfirst=23, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 341 | 0 | 0 | 0 | 0 | 0 | 341 | - |
| afr | 112 | 5 | 5 | 3 | 73 | 31 | 0 | 2026-12-30T03:40:08Z to 2026-12-30T06:00:00Z |
| canberra-times | 72 | 0 | 0 | 0 | 52 | 20 | 0 | - |
| courier-mail | 387 | 0 | 0 | 0 | 0 | 0 | 387 | - |
| daily-telegraph | 361 | 0 | 0 | 0 | 0 | 0 | 361 | - |
| guardian-au | 583 | 20 | 20 | 42 | 381 | 140 | 0 | 2026-12-30T04:00:10Z to 2026-12-30T16:02:15Z |
| herald-sun | 418 | 0 | 0 | 0 | 0 | 0 | 418 | - |
| mercury | 265 | 0 | 0 | 0 | 0 | 0 | 265 | - |
| smh | 364 | 27 | 27 | 19 | 165 | 153 | 0 | 2026-12-30T03:24:01Z to 2026-12-30T08:00:00Z |
| the-age | 360 | 25 | 25 | 20 | 165 | 150 | 0 | 2026-12-30T03:24:01Z to 2026-12-30T08:00:00Z |
| the-australian | 479 | 0 | 0 | 0 | 0 | 0 | 479 | - |
| the-west-australian | 696 | 43 | 43 | 36 | 401 | 216 | 0 | 2026-12-30T03:01:00Z to 2026-12-30T16:10:39Z |
| **Total** | **4438** | **120** | **120** | **120** | **1237** | **710** | **2251** | |

## Rules

- At most 120 new links per run.
- One request per link; no retries on 403 or 429.
- At least 1 second between requests to the same host.
- Any link already stored in a sidecar under docs/data/bodytext/ is skipped.
- Only links published in the last 48 hours are selected.
- A standfirst-only page stays status=paywall with textKind=standfirst and keeps the standfirst text.
- No paywall bypass, no login and no archive copies.
- If this step throws, the collector logs it and keeps the stored articles.
