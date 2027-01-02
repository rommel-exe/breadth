# Body text pipeline run summary

- Run at: 2027-01-02T04:03:05Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T04:03:05Z

## Counts

- Links seen: 6985
- Fetched: 7
- Would fetch: 7
- Already done: 2034
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3587
- Not attempted (time budget): 0
- Text kinds fetched: full=5, standfirst=2, none=0
- Day file text kinds: full=63, standfirst=19, none=0
- Results: ok=5, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 540 | 0 | 0 | 0 | 0 | 0 | 540 | - |
| afr | 160 | 0 | 0 | 79 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 604 | 0 | 0 | 0 | 0 | 0 | 604 | - |
| daily-telegraph | 560 | 0 | 0 | 0 | 0 | 0 | 560 | - |
| guardian-au | 848 | 0 | 0 | 455 | 393 | 0 | 0 | - |
| herald-sun | 674 | 0 | 0 | 0 | 0 | 0 | 674 | - |
| mercury | 415 | 0 | 0 | 0 | 0 | 0 | 415 | - |
| smh | 629 | 2 | 2 | 430 | 197 | 0 | 0 | 2027-01-02T03:46:40Z to 2027-01-02T03:54:46Z |
| the-age | 622 | 2 | 2 | 424 | 196 | 0 | 0 | 2027-01-02T03:46:40Z to 2027-01-02T03:54:46Z |
| the-australian | 794 | 0 | 0 | 0 | 0 | 0 | 794 | - |
| the-west-australian | 1029 | 3 | 3 | 595 | 431 | 0 | 0 | 2027-01-02T03:40:25Z to 2027-01-02T03:57:05Z |
| **Total** | **6985** | **7** | **7** | **2034** | **1357** | **0** | **3587** | |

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
