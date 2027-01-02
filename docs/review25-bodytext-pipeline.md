# Body text pipeline run summary

- Run at: 2027-01-02T06:33:00Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T06:33:00Z

## Counts

- Links seen: 7099
- Fetched: 11
- Would fetch: 11
- Already done: 2069
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3662
- Not attempted (time budget): 0
- Text kinds fetched: full=11, standfirst=0, none=0
- Day file text kinds: full=100, standfirst=25, none=0
- Results: ok=11, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 548 | 0 | 0 | 0 | 0 | 0 | 548 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 1 | 1 | 51 | 59 | 0 | 0 | 2027-01-02T06:00:00Z to 2027-01-02T06:00:00Z |
| courier-mail | 616 | 0 | 0 | 0 | 0 | 0 | 616 | - |
| daily-telegraph | 573 | 0 | 0 | 0 | 0 | 0 | 573 | - |
| guardian-au | 857 | 3 | 3 | 461 | 393 | 0 | 0 | 2027-01-02T06:00:43Z to 2027-01-02T06:02:31Z |
| herald-sun | 688 | 0 | 0 | 0 | 0 | 0 | 688 | - |
| mercury | 422 | 0 | 0 | 0 | 0 | 0 | 422 | - |
| smh | 633 | 1 | 1 | 435 | 197 | 0 | 0 | 2027-01-02T06:21:27Z to 2027-01-02T06:21:27Z |
| the-age | 626 | 1 | 1 | 429 | 196 | 0 | 0 | 2027-01-02T06:21:27Z to 2027-01-02T06:21:27Z |
| the-australian | 815 | 0 | 0 | 0 | 0 | 0 | 815 | - |
| the-west-australian | 1048 | 5 | 5 | 612 | 431 | 0 | 0 | 2027-01-02T06:02:50Z to 2027-01-02T06:32:00Z |
| **Total** | **7099** | **11** | **11** | **2069** | **1357** | **0** | **3662** | |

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
