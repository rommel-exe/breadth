# Body text pipeline run summary

- Run at: 2027-01-02T10:04:03Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T10:04:03Z

## Counts

- Links seen: 7269
- Fetched: 18
- Would fetch: 18
- Already done: 2153
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3741
- Not attempted (time budget): 0
- Text kinds fetched: full=14, standfirst=4, none=0
- Day file text kinds: full=165, standfirst=49, none=4
- Results: ok=14, paywall=4, standfirst=4, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 558 | 0 | 0 | 0 | 0 | 0 | 558 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 629 | 0 | 0 | 0 | 0 | 0 | 629 | - |
| daily-telegraph | 591 | 0 | 0 | 0 | 0 | 0 | 591 | - |
| guardian-au | 873 | 0 | 0 | 480 | 393 | 0 | 0 | - |
| herald-sun | 704 | 0 | 0 | 0 | 0 | 0 | 704 | - |
| mercury | 425 | 0 | 0 | 0 | 0 | 0 | 425 | - |
| smh | 655 | 2 | 2 | 456 | 197 | 0 | 0 | 2027-01-02T09:42:03Z to 2027-01-02T09:46:23Z |
| the-age | 648 | 2 | 2 | 450 | 196 | 0 | 0 | 2027-01-02T09:42:03Z to 2027-01-02T09:46:23Z |
| the-australian | 834 | 0 | 0 | 0 | 0 | 0 | 834 | - |
| the-west-australian | 1079 | 14 | 14 | 634 | 431 | 0 | 0 | 2027-01-02T09:48:19Z to 2027-01-02T10:00:00Z |
| **Total** | **7269** | **18** | **18** | **2153** | **1357** | **0** | **3741** | |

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
