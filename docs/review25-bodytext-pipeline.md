# Body text pipeline run summary

- Run at: 2026-12-31T13:32:24Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T13:32:24Z

## Counts

- Links seen: 5366
- Fetched: 11
- Would fetch: 11
- Already done: 1315
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2681
- Not attempted (time budget): 0
- Text kinds fetched: full=11, standfirst=0, none=0
- Day file text kinds: full=305, standfirst=61, none=1
- Results: ok=11, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 407 | 0 | 0 | 0 | 0 | 0 | 407 | - |
| afr | 136 | 1 | 1 | 54 | 81 | 0 | 0 | 2026-12-31T13:08:37Z to 2026-12-31T13:08:37Z |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 460 | 0 | 0 | 0 | 0 | 0 | 460 | - |
| daily-telegraph | 424 | 0 | 0 | 0 | 0 | 0 | 424 | - |
| guardian-au | 689 | 6 | 6 | 288 | 395 | 0 | 0 | 2026-12-31T13:00:52Z to 2026-12-31T13:05:52Z |
| herald-sun | 488 | 0 | 0 | 0 | 0 | 0 | 488 | - |
| mercury | 320 | 0 | 0 | 0 | 0 | 0 | 320 | - |
| smh | 473 | 0 | 0 | 276 | 197 | 0 | 0 | - |
| the-age | 467 | 0 | 0 | 271 | 196 | 0 | 0 | - |
| the-australian | 582 | 0 | 0 | 0 | 0 | 0 | 582 | - |
| the-west-australian | 832 | 4 | 4 | 397 | 431 | 0 | 0 | 2026-12-31T13:06:54Z to 2026-12-31T13:17:01Z |
| **Total** | **5366** | **11** | **11** | **1315** | **1359** | **0** | **2681** | |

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
