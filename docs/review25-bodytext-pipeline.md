# Body text pipeline run summary

- Run at: 2027-01-02T08:33:14Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T08:33:14Z

## Counts

- Links seen: 7215
- Fetched: 19
- Would fetch: 19
- Already done: 2118
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3721
- Not attempted (time budget): 0
- Text kinds fetched: full=15, standfirst=0, none=4
- Day file text kinds: full=139, standfirst=41, none=4
- Results: ok=15, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 555 | 0 | 0 | 0 | 0 | 0 | 555 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 625 | 0 | 0 | 0 | 0 | 0 | 625 | - |
| daily-telegraph | 584 | 0 | 0 | 0 | 0 | 0 | 584 | - |
| guardian-au | 870 | 6 | 6 | 471 | 393 | 0 | 0 | 2027-01-02T08:00:42Z to 2027-01-02T08:00:45Z |
| herald-sun | 704 | 0 | 0 | 0 | 0 | 0 | 704 | - |
| mercury | 423 | 0 | 0 | 0 | 0 | 0 | 423 | - |
| smh | 649 | 5 | 5 | 447 | 197 | 0 | 0 | 2027-01-02T08:15:55Z to 2027-01-02T08:31:50Z |
| the-age | 641 | 5 | 5 | 440 | 196 | 0 | 0 | 2027-01-02T08:15:55Z to 2027-01-02T08:31:50Z |
| the-australian | 830 | 0 | 0 | 0 | 0 | 0 | 830 | - |
| the-west-australian | 1061 | 3 | 3 | 627 | 431 | 0 | 0 | 2027-01-02T08:05:00Z to 2027-01-02T08:33:04Z |
| **Total** | **7215** | **19** | **19** | **2118** | **1357** | **0** | **3721** | |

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
