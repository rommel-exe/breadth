# Body text pipeline run summary

- Run at: 2027-01-01T22:32:08Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T22:32:08Z

## Counts

- Links seen: 6757
- Fetched: 10
- Would fetch: 10
- Already done: 1939
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3451
- Not attempted (time budget): 0
- Text kinds fetched: full=9, standfirst=0, none=1
- Day file text kinds: full=377, standfirst=68, none=11
- Results: ok=9, paywall=0, standfirst=0, no_article=1, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 524 | 0 | 0 | 0 | 0 | 0 | 524 | - |
| afr | 158 | 0 | 0 | 77 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 580 | 0 | 0 | 0 | 0 | 0 | 580 | - |
| daily-telegraph | 541 | 0 | 0 | 0 | 0 | 0 | 541 | - |
| guardian-au | 834 | 10 | 10 | 431 | 393 | 0 | 0 | 2027-01-01T07:50:13Z to 2027-01-01T22:03:05Z |
| herald-sun | 648 | 0 | 0 | 0 | 0 | 0 | 648 | - |
| mercury | 401 | 0 | 0 | 0 | 0 | 0 | 401 | - |
| smh | 607 | 0 | 0 | 410 | 197 | 0 | 0 | - |
| the-age | 600 | 0 | 0 | 404 | 196 | 0 | 0 | - |
| the-australian | 757 | 0 | 0 | 0 | 0 | 0 | 757 | - |
| the-west-australian | 997 | 0 | 0 | 566 | 431 | 0 | 0 | - |
| **Total** | **6757** | **10** | **10** | **1939** | **1357** | **0** | **3451** | |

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
