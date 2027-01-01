# Body text pipeline run summary

- Run at: 2027-01-01T14:03:40Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T14:03:40Z

## Counts

- Links seen: 6448
- Fetched: 2
- Would fetch: 2
- Already done: 1790
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3299
- Not attempted (time budget): 0
- Text kinds fetched: full=2, standfirst=0, none=0
- Day file text kinds: full=241, standfirst=50, none=8
- Results: ok=2, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 503 | 0 | 0 | 0 | 0 | 0 | 503 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 557 | 0 | 0 | 0 | 0 | 0 | 557 | - |
| daily-telegraph | 516 | 0 | 0 | 0 | 0 | 0 | 516 | - |
| guardian-au | 790 | 1 | 1 | 396 | 393 | 0 | 0 | 2027-01-01T13:40:04Z to 2027-01-01T13:40:04Z |
| herald-sun | 611 | 0 | 0 | 0 | 0 | 0 | 611 | - |
| mercury | 384 | 0 | 0 | 0 | 0 | 0 | 384 | - |
| smh | 570 | 0 | 0 | 373 | 197 | 0 | 0 | - |
| the-age | 562 | 0 | 0 | 366 | 196 | 0 | 0 | - |
| the-australian | 728 | 0 | 0 | 0 | 0 | 0 | 728 | - |
| the-west-australian | 969 | 1 | 1 | 537 | 431 | 0 | 0 | 2027-01-01T13:59:34Z to 2027-01-01T13:59:34Z |
| **Total** | **6448** | **2** | **2** | **1790** | **1357** | **0** | **3299** | |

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
