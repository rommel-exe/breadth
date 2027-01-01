# Body text pipeline run summary

- Run at: 2027-01-01T10:01:59Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T10:01:59Z

## Counts

- Links seen: 6332
- Fetched: 6
- Would fetch: 6
- Already done: 1741
- Skipped by age: 1358
- Skipped by cap: 0
- Skipped blocked domain: 3227
- Not attempted (time budget): 0
- Text kinds fetched: full=2, standfirst=4, none=0
- Day file text kinds: full=203, standfirst=44, none=7
- Results: ok=2, paywall=4, standfirst=4, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 494 | 0 | 0 | 0 | 0 | 0 | 494 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 554 | 0 | 0 | 0 | 0 | 0 | 554 | - |
| daily-telegraph | 504 | 0 | 0 | 0 | 0 | 0 | 504 | - |
| guardian-au | 774 | 0 | 0 | 380 | 394 | 0 | 0 | - |
| herald-sun | 600 | 0 | 0 | 0 | 0 | 0 | 600 | - |
| mercury | 376 | 0 | 0 | 0 | 0 | 0 | 376 | - |
| smh | 564 | 2 | 2 | 365 | 197 | 0 | 0 | 2027-01-01T09:51:19Z to 2027-01-01T09:52:37Z |
| the-age | 556 | 2 | 2 | 358 | 196 | 0 | 0 | 2027-01-01T09:51:19Z to 2027-01-01T09:52:37Z |
| the-australian | 699 | 0 | 0 | 0 | 0 | 0 | 699 | - |
| the-west-australian | 953 | 2 | 2 | 520 | 431 | 0 | 0 | 2027-01-01T09:56:50Z to 2027-01-01T09:57:52Z |
| **Total** | **6332** | **6** | **6** | **1741** | **1358** | **0** | **3227** | |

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
