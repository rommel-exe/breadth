# Body text pipeline run summary

- Run at: 2026-12-30T15:56:21Z
- Mode: collect
- UTC day file: docs/data/bodytext/2026-12-30.jsonl.gz
- Max links per run: 120
- Max age hours: 48
- Age cutoff: 2026-12-28T15:56:21Z

## Counts

- Links seen: 4433
- Fetched: 120
- Would fetch: 120
- Already done: 0
- Skipped by age: 1233
- Skipped by cap: 829
- Skipped blocked domain: 2251
- Not attempted (time budget): 0
- Results: ok=98, paywall=16, standfirst=16, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 341 | 0 | 0 | 0 | 0 | 0 | 341 | - |
| afr | 112 | 3 | 3 | 0 | 73 | 36 | 0 | 2026-12-30T13:31:27Z to 2026-12-30T15:53:48Z |
| canberra-times | 72 | 0 | 0 | 0 | 52 | 20 | 0 | - |
| courier-mail | 387 | 0 | 0 | 0 | 0 | 0 | 387 | - |
| daily-telegraph | 361 | 0 | 0 | 0 | 0 | 0 | 361 | - |
| guardian-au | 579 | 42 | 42 | 0 | 379 | 158 | 0 | 2026-12-30T08:00:13Z to 2026-12-30T15:13:39Z |
| herald-sun | 418 | 0 | 0 | 0 | 0 | 0 | 418 | - |
| mercury | 265 | 0 | 0 | 0 | 0 | 0 | 265 | - |
| smh | 364 | 19 | 19 | 0 | 165 | 180 | 0 | 2026-12-30T08:17:46Z to 2026-12-30T15:27:45Z |
| the-age | 360 | 20 | 20 | 0 | 165 | 175 | 0 | 2026-12-30T08:00:00Z to 2026-12-30T15:27:45Z |
| the-australian | 479 | 0 | 0 | 0 | 0 | 0 | 479 | - |
| the-west-australian | 695 | 36 | 36 | 0 | 399 | 260 | 0 | 2026-12-30T08:01:57Z to 2026-12-30T15:50:35Z |
| **Total** | **4433** | **120** | **120** | **0** | **1233** | **829** | **2251** | |

## Rules

- At most 120 new links per run.
- One request per link; no retries on 403 or 429.
- At least 1 second between requests to the same host.
- Any link already stored in a sidecar under docs/data/bodytext/ is skipped.
- Only links published in the last 48 hours are selected.
- A standfirst-only page stays status=paywall with textKind=standfirst and keeps the standfirst text.
- No paywall bypass, no login and no archive copies.
- If this step throws, the collector logs it and keeps the stored articles.
