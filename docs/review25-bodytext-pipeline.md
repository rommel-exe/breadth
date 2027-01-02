# Body text pipeline run summary

- Run at: 2027-01-02T12:33:33Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T12:33:33Z

## Counts

- Links seen: 7322
- Fetched: 12
- Would fetch: 12
- Already done: 2176
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3777
- Not attempted (time budget): 0
- Text kinds fetched: full=12, standfirst=0, none=0
- Day file text kinds: full=187, standfirst=53, none=8
- Results: ok=12, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 563 | 0 | 0 | 0 | 0 | 0 | 563 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 636 | 0 | 0 | 0 | 0 | 0 | 636 | - |
| daily-telegraph | 599 | 0 | 0 | 0 | 0 | 0 | 599 | - |
| guardian-au | 876 | 3 | 3 | 480 | 393 | 0 | 0 | 2027-01-02T09:56:52Z to 2027-01-02T12:26:24Z |
| herald-sun | 708 | 0 | 0 | 0 | 0 | 0 | 708 | - |
| mercury | 429 | 0 | 0 | 0 | 0 | 0 | 429 | - |
| smh | 660 | 1 | 1 | 462 | 197 | 0 | 0 | 2027-01-02T12:20:02Z to 2027-01-02T12:20:02Z |
| the-age | 653 | 1 | 1 | 456 | 196 | 0 | 0 | 2027-01-02T12:20:02Z to 2027-01-02T12:20:02Z |
| the-australian | 842 | 0 | 0 | 0 | 0 | 0 | 842 | - |
| the-west-australian | 1083 | 7 | 7 | 645 | 431 | 0 | 0 | 2027-01-02T11:39:02Z to 2027-01-02T12:30:12Z |
| **Total** | **7322** | **12** | **12** | **2176** | **1357** | **0** | **3777** | |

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
