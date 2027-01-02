# Body text pipeline run summary

- Run at: 2027-01-02T07:03:56Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T07:03:56Z

## Counts

- Links seen: 7114
- Fetched: 9
- Would fetch: 9
- Already done: 2078
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3670
- Not attempted (time budget): 0
- Text kinds fetched: full=7, standfirst=2, none=0
- Day file text kinds: full=107, standfirst=27, none=0
- Results: ok=7, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 549 | 0 | 0 | 0 | 0 | 0 | 549 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 616 | 0 | 0 | 0 | 0 | 0 | 616 | - |
| daily-telegraph | 574 | 0 | 0 | 0 | 0 | 0 | 574 | - |
| guardian-au | 859 | 2 | 2 | 464 | 393 | 0 | 0 | 2027-01-02T06:00:42Z to 2027-01-02T06:00:43Z |
| herald-sun | 691 | 0 | 0 | 0 | 0 | 0 | 691 | - |
| mercury | 422 | 0 | 0 | 0 | 0 | 0 | 422 | - |
| smh | 633 | 1 | 1 | 435 | 197 | 0 | 0 | 2027-01-02T06:45:20Z to 2027-01-02T06:45:20Z |
| the-age | 626 | 1 | 1 | 429 | 196 | 0 | 0 | 2027-01-02T06:45:20Z to 2027-01-02T06:45:20Z |
| the-australian | 818 | 0 | 0 | 0 | 0 | 0 | 818 | - |
| the-west-australian | 1053 | 5 | 5 | 617 | 431 | 0 | 0 | 2027-01-02T06:36:04Z to 2027-01-02T07:00:00Z |
| **Total** | **7114** | **9** | **9** | **2078** | **1357** | **0** | **3670** | |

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
