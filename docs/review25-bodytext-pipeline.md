# Body text pipeline run summary

- Run at: 2027-01-02T13:31:22Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T13:31:22Z

## Counts

- Links seen: 7340
- Fetched: 6
- Would fetch: 6
- Already done: 2190
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3787
- Not attempted (time budget): 0
- Text kinds fetched: full=2, standfirst=2, none=2
- Day file text kinds: full=191, standfirst=55, none=10
- Results: ok=2, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 565 | 0 | 0 | 0 | 0 | 0 | 565 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 637 | 0 | 0 | 0 | 0 | 0 | 637 | - |
| daily-telegraph | 601 | 0 | 0 | 0 | 0 | 0 | 601 | - |
| guardian-au | 877 | 1 | 1 | 483 | 393 | 0 | 0 | 2027-01-02T13:15:23Z to 2027-01-02T13:15:23Z |
| herald-sun | 708 | 0 | 0 | 0 | 0 | 0 | 708 | - |
| mercury | 429 | 0 | 0 | 0 | 0 | 0 | 429 | - |
| smh | 663 | 2 | 2 | 464 | 197 | 0 | 0 | 2027-01-02T13:05:27Z to 2027-01-02T13:22:21Z |
| the-age | 656 | 2 | 2 | 458 | 196 | 0 | 0 | 2027-01-02T13:05:27Z to 2027-01-02T13:22:21Z |
| the-australian | 847 | 0 | 0 | 0 | 0 | 0 | 847 | - |
| the-west-australian | 1084 | 1 | 1 | 652 | 431 | 0 | 0 | 2027-01-02T13:08:22Z to 2027-01-02T13:08:22Z |
| **Total** | **7340** | **6** | **6** | **2190** | **1357** | **0** | **3787** | |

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
