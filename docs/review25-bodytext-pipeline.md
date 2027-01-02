# Body text pipeline run summary

- Run at: 2027-01-02T13:05:19Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T13:05:19Z

## Counts

- Links seen: 7332
- Fetched: 2
- Would fetch: 2
- Already done: 2188
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3785
- Not attempted (time budget): 0
- Text kinds fetched: full=2, standfirst=0, none=0
- Day file text kinds: full=189, standfirst=53, none=8
- Results: ok=2, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 564 | 0 | 0 | 0 | 0 | 0 | 564 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 637 | 0 | 0 | 0 | 0 | 0 | 637 | - |
| daily-telegraph | 600 | 0 | 0 | 0 | 0 | 0 | 600 | - |
| guardian-au | 876 | 0 | 0 | 483 | 393 | 0 | 0 | - |
| herald-sun | 708 | 0 | 0 | 0 | 0 | 0 | 708 | - |
| mercury | 429 | 0 | 0 | 0 | 0 | 0 | 429 | - |
| smh | 661 | 1 | 1 | 463 | 197 | 0 | 0 | 2027-01-02T12:59:00Z to 2027-01-02T12:59:00Z |
| the-age | 654 | 1 | 1 | 457 | 196 | 0 | 0 | 2027-01-02T12:59:00Z to 2027-01-02T12:59:00Z |
| the-australian | 847 | 0 | 0 | 0 | 0 | 0 | 847 | - |
| the-west-australian | 1083 | 0 | 0 | 652 | 431 | 0 | 0 | - |
| **Total** | **7332** | **2** | **2** | **2188** | **1357** | **0** | **3785** | |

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
