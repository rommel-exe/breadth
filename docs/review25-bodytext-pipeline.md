# Body text pipeline run summary

- Run at: 2027-01-01T23:03:09Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T23:03:09Z

## Counts

- Links seen: 6776
- Fetched: 8
- Would fetch: 8
- Already done: 1949
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3462
- Not attempted (time budget): 0
- Text kinds fetched: full=6, standfirst=2, none=0
- Day file text kinds: full=383, standfirst=70, none=11
- Results: ok=6, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 525 | 0 | 0 | 0 | 0 | 0 | 525 | - |
| afr | 158 | 0 | 0 | 77 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 583 | 0 | 0 | 0 | 0 | 0 | 583 | - |
| daily-telegraph | 541 | 0 | 0 | 0 | 0 | 0 | 541 | - |
| guardian-au | 834 | 0 | 0 | 441 | 393 | 0 | 0 | - |
| herald-sun | 649 | 0 | 0 | 0 | 0 | 0 | 649 | - |
| mercury | 403 | 0 | 0 | 0 | 0 | 0 | 403 | - |
| smh | 609 | 2 | 2 | 410 | 197 | 0 | 0 | 2027-01-01T22:54:09Z to 2027-01-01T22:55:22Z |
| the-age | 602 | 2 | 2 | 404 | 196 | 0 | 0 | 2027-01-01T22:54:09Z to 2027-01-01T22:55:22Z |
| the-australian | 761 | 0 | 0 | 0 | 0 | 0 | 761 | - |
| the-west-australian | 1001 | 4 | 4 | 566 | 431 | 0 | 0 | 2027-01-01T22:35:24Z to 2027-01-01T22:53:34Z |
| **Total** | **6776** | **8** | **8** | **1949** | **1357** | **0** | **3462** | |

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
