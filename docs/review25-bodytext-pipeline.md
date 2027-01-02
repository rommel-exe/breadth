# Body text pipeline run summary

- Run at: 2027-01-02T10:33:19Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T10:33:19Z

## Counts

- Links seen: 7277
- Fetched: 4
- Would fetch: 4
- Already done: 2171
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3745
- Not attempted (time budget): 0
- Text kinds fetched: full=4, standfirst=0, none=0
- Day file text kinds: full=169, standfirst=49, none=4
- Results: ok=4, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 559 | 0 | 0 | 0 | 0 | 0 | 559 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 630 | 0 | 0 | 0 | 0 | 0 | 630 | - |
| daily-telegraph | 592 | 0 | 0 | 0 | 0 | 0 | 592 | - |
| guardian-au | 873 | 0 | 0 | 480 | 393 | 0 | 0 | - |
| herald-sun | 704 | 0 | 0 | 0 | 0 | 0 | 704 | - |
| mercury | 425 | 0 | 0 | 0 | 0 | 0 | 425 | - |
| smh | 655 | 0 | 0 | 458 | 197 | 0 | 0 | - |
| the-age | 648 | 0 | 0 | 452 | 196 | 0 | 0 | - |
| the-australian | 835 | 0 | 0 | 0 | 0 | 0 | 835 | - |
| the-west-australian | 1083 | 4 | 4 | 648 | 431 | 0 | 0 | 2027-01-02T10:07:27Z to 2027-01-02T10:21:15Z |
| **Total** | **7277** | **4** | **4** | **2171** | **1357** | **0** | **3745** | |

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
