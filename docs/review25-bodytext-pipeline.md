# Body text pipeline run summary

- Run at: 2027-01-01T16:02:53Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T16:02:53Z

## Counts

- Links seen: 6504
- Fetched: 8
- Would fetch: 8
- Already done: 1813
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3326
- Not attempted (time budget): 0
- Text kinds fetched: full=8, standfirst=0, none=0
- Day file text kinds: full=268, standfirst=52, none=8
- Results: ok=8, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 506 | 0 | 0 | 0 | 0 | 0 | 506 | - |
| afr | 156 | 1 | 1 | 74 | 81 | 0 | 0 | 2027-01-01T16:02:08Z to 2027-01-01T16:02:08Z |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 564 | 0 | 0 | 0 | 0 | 0 | 564 | - |
| daily-telegraph | 519 | 0 | 0 | 0 | 0 | 0 | 519 | - |
| guardian-au | 811 | 6 | 6 | 412 | 393 | 0 | 0 | 2027-01-01T15:00:22Z to 2027-01-01T15:56:35Z |
| herald-sun | 620 | 0 | 0 | 0 | 0 | 0 | 620 | - |
| mercury | 386 | 0 | 0 | 0 | 0 | 0 | 386 | - |
| smh | 571 | 0 | 0 | 374 | 197 | 0 | 0 | - |
| the-age | 563 | 0 | 0 | 367 | 196 | 0 | 0 | - |
| the-australian | 731 | 0 | 0 | 0 | 0 | 0 | 731 | - |
| the-west-australian | 974 | 1 | 1 | 542 | 431 | 0 | 0 | 2027-01-01T15:59:35Z to 2027-01-01T15:59:35Z |
| **Total** | **6504** | **8** | **8** | **1813** | **1357** | **0** | **3326** | |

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
