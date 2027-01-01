# Body text pipeline run summary

- Run at: 2027-01-01T12:32:54Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T12:32:54Z

## Counts

- Links seen: 6409
- Fetched: 8
- Would fetch: 8
- Already done: 1773
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3271
- Not attempted (time budget): 0
- Text kinds fetched: full=7, standfirst=0, none=1
- Day file text kinds: full=230, standfirst=50, none=8
- Results: ok=7, paywall=0, standfirst=0, no_article=1, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 498 | 0 | 0 | 0 | 0 | 0 | 498 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 557 | 0 | 0 | 0 | 0 | 0 | 557 | - |
| daily-telegraph | 512 | 0 | 0 | 0 | 0 | 0 | 512 | - |
| guardian-au | 788 | 6 | 6 | 389 | 393 | 0 | 0 | 2027-01-01T11:30:16Z to 2027-01-01T12:04:54Z |
| herald-sun | 608 | 0 | 0 | 0 | 0 | 0 | 608 | - |
| mercury | 381 | 0 | 0 | 0 | 0 | 0 | 381 | - |
| smh | 567 | 0 | 0 | 370 | 197 | 0 | 0 | - |
| the-age | 559 | 0 | 0 | 363 | 196 | 0 | 0 | - |
| the-australian | 715 | 0 | 0 | 0 | 0 | 0 | 715 | - |
| the-west-australian | 966 | 2 | 2 | 533 | 431 | 0 | 0 | 2027-01-01T12:04:52Z to 2027-01-01T12:10:58Z |
| **Total** | **6409** | **8** | **8** | **1773** | **1357** | **0** | **3271** | |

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
