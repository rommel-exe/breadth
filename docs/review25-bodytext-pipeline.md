# Body text pipeline run summary

- Run at: 2026-12-31T18:03:47Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T18:03:47Z

## Counts

- Links seen: 5533
- Fetched: 47
- Would fetch: 47
- Already done: 1374
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2753
- Not attempted (time budget): 0
- Text kinds fetched: full=43, standfirst=4, none=0
- Day file text kinds: full=395, standfirst=66, none=1
- Results: ok=43, paywall=4, standfirst=4, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 425 | 0 | 0 | 0 | 0 | 0 | 425 | - |
| afr | 141 | 4 | 4 | 56 | 81 | 0 | 0 | 2026-12-31T17:44:43Z to 2026-12-31T18:00:00Z |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 469 | 0 | 0 | 0 | 0 | 0 | 469 | - |
| daily-telegraph | 443 | 0 | 0 | 0 | 0 | 0 | 443 | - |
| guardian-au | 713 | 1 | 1 | 317 | 395 | 0 | 0 | 2026-12-31T17:24:38Z to 2026-12-31T17:24:38Z |
| herald-sun | 503 | 0 | 0 | 0 | 0 | 0 | 503 | - |
| mercury | 324 | 0 | 0 | 0 | 0 | 0 | 324 | - |
| smh | 498 | 19 | 19 | 282 | 197 | 0 | 0 | 2026-12-31T18:00:00Z to 2026-12-31T18:00:00Z |
| the-age | 491 | 18 | 18 | 277 | 196 | 0 | 0 | 2026-12-31T18:00:00Z to 2026-12-31T18:00:00Z |
| the-australian | 589 | 0 | 0 | 0 | 0 | 0 | 589 | - |
| the-west-australian | 849 | 5 | 5 | 413 | 431 | 0 | 0 | 2026-12-31T18:00:00Z to 2026-12-31T18:01:41Z |
| **Total** | **5533** | **47** | **47** | **1374** | **1359** | **0** | **2753** | |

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
