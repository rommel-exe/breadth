# Body text pipeline run summary

- Run at: 2027-01-02T05:32:22Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T05:32:22Z

## Counts

- Links seen: 7058
- Fetched: 12
- Would fetch: 12
- Already done: 2051
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3638
- Not attempted (time budget): 0
- Text kinds fetched: full=8, standfirst=4, none=0
- Day file text kinds: full=83, standfirst=25, none=0
- Results: ok=8, paywall=4, standfirst=4, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 546 | 0 | 0 | 0 | 0 | 0 | 546 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 613 | 0 | 0 | 0 | 0 | 0 | 613 | - |
| daily-telegraph | 567 | 0 | 0 | 0 | 0 | 0 | 567 | - |
| guardian-au | 854 | 2 | 2 | 459 | 393 | 0 | 0 | 2027-01-02T05:00:39Z to 2027-01-02T05:00:39Z |
| herald-sun | 684 | 0 | 0 | 0 | 0 | 0 | 684 | - |
| mercury | 421 | 0 | 0 | 0 | 0 | 0 | 421 | - |
| smh | 632 | 4 | 4 | 431 | 197 | 0 | 0 | 2027-01-02T05:03:34Z to 2027-01-02T05:27:21Z |
| the-age | 625 | 4 | 4 | 425 | 196 | 0 | 0 | 2027-01-02T05:03:34Z to 2027-01-02T05:27:21Z |
| the-australian | 807 | 0 | 0 | 0 | 0 | 0 | 807 | - |
| the-west-australian | 1037 | 2 | 2 | 604 | 431 | 0 | 0 | 2027-01-02T05:05:55Z to 2027-01-02T05:27:58Z |
| **Total** | **7058** | **12** | **12** | **2051** | **1357** | **0** | **3638** | |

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
