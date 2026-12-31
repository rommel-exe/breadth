# Body text pipeline run summary

- Run at: 2026-12-31T15:32:29Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T15:32:29Z

## Counts

- Links seen: 5430
- Fetched: 1
- Would fetch: 1
- Already done: 1353
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2717
- Not attempted (time budget): 0
- Text kinds fetched: full=0, standfirst=1, none=0
- Day file text kinds: full=332, standfirst=62, none=1
- Results: ok=0, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 418 | 0 | 0 | 0 | 0 | 0 | 418 | - |
| afr | 137 | 1 | 1 | 55 | 81 | 0 | 0 | 2026-12-31T15:24:43Z to 2026-12-31T15:24:43Z |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 467 | 0 | 0 | 0 | 0 | 0 | 467 | - |
| daily-telegraph | 432 | 0 | 0 | 0 | 0 | 0 | 432 | - |
| guardian-au | 706 | 0 | 0 | 311 | 395 | 0 | 0 | - |
| herald-sun | 493 | 0 | 0 | 0 | 0 | 0 | 493 | - |
| mercury | 322 | 0 | 0 | 0 | 0 | 0 | 322 | - |
| smh | 477 | 0 | 0 | 280 | 197 | 0 | 0 | - |
| the-age | 471 | 0 | 0 | 275 | 196 | 0 | 0 | - |
| the-australian | 585 | 0 | 0 | 0 | 0 | 0 | 585 | - |
| the-west-australian | 834 | 0 | 0 | 403 | 431 | 0 | 0 | - |
| **Total** | **5430** | **1** | **1** | **1353** | **1359** | **0** | **2717** | |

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
