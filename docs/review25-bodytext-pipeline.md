# Body text pipeline run summary

- Run at: 2026-12-31T12:15:50Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T12:15:50Z

## Counts

- Links seen: 5289
- Fetched: 10
- Would fetch: 10
- Already done: 1285
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2635
- Not attempted (time budget): 0
- Text kinds fetched: full=10, standfirst=0, none=0
- Day file text kinds: full=281, standfirst=55, none=0
- Results: ok=10, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 398 | 0 | 0 | 0 | 0 | 0 | 398 | - |
| afr | 132 | 0 | 0 | 51 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 453 | 0 | 0 | 0 | 0 | 0 | 453 | - |
| daily-telegraph | 419 | 0 | 0 | 0 | 0 | 0 | 419 | - |
| guardian-au | 680 | 7 | 7 | 278 | 395 | 0 | 0 | 2026-12-31T11:00:48Z to 2026-12-31T11:56:23Z |
| herald-sun | 485 | 0 | 0 | 0 | 0 | 0 | 485 | - |
| mercury | 315 | 0 | 0 | 0 | 0 | 0 | 315 | - |
| smh | 467 | 0 | 0 | 270 | 197 | 0 | 0 | - |
| the-age | 461 | 0 | 0 | 265 | 196 | 0 | 0 | - |
| the-australian | 565 | 0 | 0 | 0 | 0 | 0 | 565 | - |
| the-west-australian | 826 | 3 | 3 | 392 | 431 | 0 | 0 | 2026-12-31T11:33:38Z to 2026-12-31T11:59:39Z |
| **Total** | **5289** | **10** | **10** | **1285** | **1359** | **0** | **2635** | |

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
