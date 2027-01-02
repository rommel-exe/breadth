# Body text pipeline run summary

- Run at: 2027-01-02T05:03:24Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T05:03:24Z

## Counts

- Links seen: 7037
- Fetched: 14
- Would fetch: 14
- Already done: 2039
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3627
- Not attempted (time budget): 0
- Text kinds fetched: full=12, standfirst=2, none=0
- Day file text kinds: full=75, standfirst=21, none=0
- Results: ok=12, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 544 | 0 | 0 | 0 | 0 | 0 | 544 | - |
| afr | 162 | 2 | 2 | 79 | 81 | 0 | 0 | 2027-01-02T04:34:12Z to 2027-01-02T04:54:43Z |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 611 | 0 | 0 | 0 | 0 | 0 | 611 | - |
| daily-telegraph | 565 | 0 | 0 | 0 | 0 | 0 | 565 | - |
| guardian-au | 852 | 4 | 4 | 455 | 393 | 0 | 0 | 2027-01-01T16:13:19Z to 2027-01-02T04:21:53Z |
| herald-sun | 683 | 0 | 0 | 0 | 0 | 0 | 683 | - |
| mercury | 419 | 0 | 0 | 0 | 0 | 0 | 419 | - |
| smh | 629 | 1 | 1 | 431 | 197 | 0 | 0 | 2027-01-02T04:40:07Z to 2027-01-02T04:40:07Z |
| the-age | 622 | 1 | 1 | 425 | 196 | 0 | 0 | 2027-01-02T04:40:07Z to 2027-01-02T04:40:07Z |
| the-australian | 805 | 0 | 0 | 0 | 0 | 0 | 805 | - |
| the-west-australian | 1035 | 6 | 6 | 598 | 431 | 0 | 0 | 2027-01-01T09:00:00Z to 2027-01-02T04:59:34Z |
| **Total** | **7037** | **14** | **14** | **2039** | **1357** | **0** | **3627** | |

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
