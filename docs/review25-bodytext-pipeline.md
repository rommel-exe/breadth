# Body text pipeline run summary

- Run at: 2027-01-02T09:04:05Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T09:04:05Z

## Counts

- Links seen: 7231
- Fetched: 8
- Would fetch: 8
- Already done: 2137
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3729
- Not attempted (time budget): 0
- Text kinds fetched: full=6, standfirst=2, none=0
- Day file text kinds: full=145, standfirst=43, none=4
- Results: ok=6, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 557 | 0 | 0 | 0 | 0 | 0 | 557 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 626 | 0 | 0 | 0 | 0 | 0 | 626 | - |
| daily-telegraph | 587 | 0 | 0 | 0 | 0 | 0 | 587 | - |
| guardian-au | 870 | 0 | 0 | 477 | 393 | 0 | 0 | - |
| herald-sun | 704 | 0 | 0 | 0 | 0 | 0 | 704 | - |
| mercury | 424 | 0 | 0 | 0 | 0 | 0 | 424 | - |
| smh | 651 | 2 | 2 | 452 | 197 | 0 | 0 | 2027-01-02T08:39:26Z to 2027-01-02T08:45:30Z |
| the-age | 644 | 3 | 3 | 445 | 196 | 0 | 0 | 2027-01-02T08:39:26Z to 2027-01-02T09:00:00Z |
| the-australian | 831 | 0 | 0 | 0 | 0 | 0 | 831 | - |
| the-west-australian | 1064 | 3 | 3 | 630 | 431 | 0 | 0 | 2027-01-02T08:39:26Z to 2027-01-02T09:00:00Z |
| **Total** | **7231** | **8** | **8** | **2137** | **1357** | **0** | **3729** | |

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
