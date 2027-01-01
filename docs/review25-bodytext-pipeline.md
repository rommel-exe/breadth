# Body text pipeline run summary

- Run at: 2027-01-01T23:32:05Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T23:32:05Z

## Counts

- Links seen: 6791
- Fetched: 6
- Would fetch: 6
- Already done: 1957
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3471
- Not attempted (time budget): 0
- Text kinds fetched: full=6, standfirst=0, none=0
- Day file text kinds: full=389, standfirst=70, none=11
- Results: ok=6, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 526 | 0 | 0 | 0 | 0 | 0 | 526 | - |
| afr | 158 | 0 | 0 | 77 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 586 | 0 | 0 | 0 | 0 | 0 | 586 | - |
| daily-telegraph | 542 | 0 | 0 | 0 | 0 | 0 | 542 | - |
| guardian-au | 835 | 1 | 1 | 441 | 393 | 0 | 0 | 2027-01-01T22:58:36Z to 2027-01-01T22:58:36Z |
| herald-sun | 649 | 0 | 0 | 0 | 0 | 0 | 649 | - |
| mercury | 404 | 0 | 0 | 0 | 0 | 0 | 404 | - |
| smh | 611 | 2 | 2 | 412 | 197 | 0 | 0 | 2027-01-01T23:22:41Z to 2027-01-01T23:23:46Z |
| the-age | 604 | 2 | 2 | 406 | 196 | 0 | 0 | 2027-01-01T23:22:41Z to 2027-01-01T23:23:46Z |
| the-australian | 764 | 0 | 0 | 0 | 0 | 0 | 764 | - |
| the-west-australian | 1002 | 1 | 1 | 570 | 431 | 0 | 0 | 2027-01-01T23:31:43Z to 2027-01-01T23:31:43Z |
| **Total** | **6791** | **6** | **6** | **1957** | **1357** | **0** | **3471** | |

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
