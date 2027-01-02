# Body text pipeline run summary

- Run at: 2027-01-02T00:32:10Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T00:32:10Z

## Counts

- Links seen: 6829
- Fetched: 22
- Would fetch: 22
- Already done: 1961
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3489
- Not attempted (time budget): 0
- Text kinds fetched: full=21, standfirst=1, none=0
- Day file text kinds: full=21, standfirst=1, none=0
- Results: ok=21, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 529 | 0 | 0 | 0 | 0 | 0 | 529 | - |
| afr | 160 | 2 | 2 | 77 | 81 | 0 | 0 | 2027-01-01T23:49:55Z to 2027-01-02T00:07:29Z |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 587 | 0 | 0 | 0 | 0 | 0 | 587 | - |
| daily-telegraph | 545 | 0 | 0 | 0 | 0 | 0 | 545 | - |
| guardian-au | 843 | 8 | 8 | 442 | 393 | 0 | 0 | 2027-01-01T15:00:22Z to 2027-01-02T00:15:40Z |
| herald-sun | 653 | 0 | 0 | 0 | 0 | 0 | 653 | - |
| mercury | 406 | 0 | 0 | 0 | 0 | 0 | 406 | - |
| smh | 613 | 3 | 3 | 413 | 197 | 0 | 0 | 2027-01-02T00:00:10Z to 2027-01-02T00:13:57Z |
| the-age | 606 | 3 | 3 | 407 | 196 | 0 | 0 | 2027-01-02T00:00:10Z to 2027-01-02T00:13:57Z |
| the-australian | 769 | 0 | 0 | 0 | 0 | 0 | 769 | - |
| the-west-australian | 1008 | 6 | 6 | 571 | 431 | 0 | 0 | 2027-01-01T23:34:45Z to 2027-01-02T00:31:49Z |
| **Total** | **6829** | **22** | **22** | **1961** | **1357** | **0** | **3489** | |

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
