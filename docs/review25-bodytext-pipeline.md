# Body text pipeline run summary

- Run at: 2026-12-31T15:03:35Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T15:03:35Z

## Counts

- Links seen: 5417
- Fetched: 2
- Would fetch: 2
- Already done: 1351
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2705
- Not attempted (time budget): 0
- Text kinds fetched: full=2, standfirst=0, none=0
- Day file text kinds: full=332, standfirst=61, none=1
- Results: ok=2, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 415 | 0 | 0 | 0 | 0 | 0 | 415 | - |
| afr | 136 | 0 | 0 | 55 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 464 | 0 | 0 | 0 | 0 | 0 | 464 | - |
| daily-telegraph | 430 | 0 | 0 | 0 | 0 | 0 | 430 | - |
| guardian-au | 706 | 1 | 1 | 310 | 395 | 0 | 0 | 2026-12-31T14:36:48Z to 2026-12-31T14:36:48Z |
| herald-sun | 492 | 0 | 0 | 0 | 0 | 0 | 492 | - |
| mercury | 321 | 0 | 0 | 0 | 0 | 0 | 321 | - |
| smh | 477 | 0 | 0 | 280 | 197 | 0 | 0 | - |
| the-age | 471 | 0 | 0 | 275 | 196 | 0 | 0 | - |
| the-australian | 583 | 0 | 0 | 0 | 0 | 0 | 583 | - |
| the-west-australian | 834 | 1 | 1 | 402 | 431 | 0 | 0 | 2026-12-31T14:40:17Z to 2026-12-31T14:40:17Z |
| **Total** | **5417** | **2** | **2** | **1351** | **1359** | **0** | **2705** | |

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
