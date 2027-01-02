# Body text pipeline run summary

- Run at: 2027-01-02T09:32:48Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T09:32:48Z

## Counts

- Links seen: 7248
- Fetched: 8
- Would fetch: 8
- Already done: 2145
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3738
- Not attempted (time budget): 0
- Text kinds fetched: full=6, standfirst=2, none=0
- Day file text kinds: full=151, standfirst=45, none=4
- Results: ok=6, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 557 | 0 | 0 | 0 | 0 | 0 | 557 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 629 | 0 | 0 | 0 | 0 | 0 | 629 | - |
| daily-telegraph | 591 | 0 | 0 | 0 | 0 | 0 | 591 | - |
| guardian-au | 873 | 3 | 3 | 477 | 393 | 0 | 0 | 2027-01-02T09:00:44Z to 2027-01-02T09:01:35Z |
| herald-sun | 704 | 0 | 0 | 0 | 0 | 0 | 704 | - |
| mercury | 424 | 0 | 0 | 0 | 0 | 0 | 424 | - |
| smh | 653 | 2 | 2 | 454 | 197 | 0 | 0 | 2027-01-02T09:22:21Z to 2027-01-02T09:28:13Z |
| the-age | 646 | 2 | 2 | 448 | 196 | 0 | 0 | 2027-01-02T09:22:21Z to 2027-01-02T09:28:13Z |
| the-australian | 833 | 0 | 0 | 0 | 0 | 0 | 833 | - |
| the-west-australian | 1065 | 1 | 1 | 633 | 431 | 0 | 0 | 2027-01-02T09:17:41Z to 2027-01-02T09:17:41Z |
| **Total** | **7248** | **8** | **8** | **2145** | **1357** | **0** | **3738** | |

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
