# Body text pipeline run summary

- Run at: 2027-01-02T02:32:10Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T02:32:10Z

## Counts

- Links seen: 6902
- Fetched: 11
- Would fetch: 11
- Already done: 1999
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3535
- Not attempted (time budget): 0
- Text kinds fetched: full=7, standfirst=4, none=0
- Day file text kinds: full=42, standfirst=9, none=0
- Results: ok=7, paywall=4, standfirst=4, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 533 | 0 | 0 | 0 | 0 | 0 | 533 | - |
| afr | 160 | 0 | 0 | 79 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 594 | 0 | 0 | 0 | 0 | 0 | 594 | - |
| daily-telegraph | 552 | 0 | 0 | 0 | 0 | 0 | 552 | - |
| guardian-au | 846 | 1 | 1 | 452 | 393 | 0 | 0 | 2027-01-01T21:39:00Z to 2027-01-01T21:39:00Z |
| herald-sun | 666 | 0 | 0 | 0 | 0 | 0 | 666 | - |
| mercury | 410 | 0 | 0 | 0 | 0 | 0 | 410 | - |
| smh | 620 | 3 | 3 | 420 | 197 | 0 | 0 | 2027-01-02T02:12:37Z to 2027-01-02T02:30:37Z |
| the-age | 613 | 3 | 3 | 414 | 196 | 0 | 0 | 2027-01-02T02:12:37Z to 2027-01-02T02:30:37Z |
| the-australian | 780 | 0 | 0 | 0 | 0 | 0 | 780 | - |
| the-west-australian | 1018 | 4 | 4 | 583 | 431 | 0 | 0 | 2027-01-02T02:06:59Z to 2027-01-02T02:26:00Z |
| **Total** | **6902** | **11** | **11** | **1999** | **1357** | **0** | **3535** | |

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
