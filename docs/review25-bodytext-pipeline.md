# Body text pipeline run summary

- Run at: 2027-01-02T06:02:27Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T06:02:27Z

## Counts

- Links seen: 7072
- Fetched: 6
- Would fetch: 6
- Already done: 2063
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3646
- Not attempted (time budget): 0
- Text kinds fetched: full=6, standfirst=0, none=0
- Day file text kinds: full=89, standfirst=25, none=0
- Results: ok=6, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 547 | 0 | 0 | 0 | 0 | 0 | 547 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 614 | 0 | 0 | 0 | 0 | 0 | 614 | - |
| daily-telegraph | 569 | 0 | 0 | 0 | 0 | 0 | 569 | - |
| guardian-au | 854 | 0 | 0 | 461 | 393 | 0 | 0 | - |
| herald-sun | 685 | 0 | 0 | 0 | 0 | 0 | 685 | - |
| mercury | 421 | 0 | 0 | 0 | 0 | 0 | 421 | - |
| smh | 632 | 0 | 0 | 435 | 197 | 0 | 0 | - |
| the-age | 625 | 0 | 0 | 429 | 196 | 0 | 0 | - |
| the-australian | 810 | 0 | 0 | 0 | 0 | 0 | 810 | - |
| the-west-australian | 1043 | 6 | 6 | 606 | 431 | 0 | 0 | 2027-01-02T05:34:23Z to 2027-01-02T06:00:48Z |
| **Total** | **7072** | **6** | **6** | **2063** | **1357** | **0** | **3646** | |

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
