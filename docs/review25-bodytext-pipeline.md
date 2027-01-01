# Body text pipeline run summary

- Run at: 2027-01-01T22:02:38Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T22:02:38Z

## Counts

- Links seen: 6739
- Fetched: 12
- Would fetch: 12
- Already done: 1927
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3443
- Not attempted (time budget): 0
- Text kinds fetched: full=10, standfirst=0, none=2
- Day file text kinds: full=368, standfirst=68, none=10
- Results: ok=10, paywall=0, standfirst=0, no_article=2, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 523 | 0 | 0 | 0 | 0 | 0 | 523 | - |
| afr | 158 | 0 | 0 | 77 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 575 | 0 | 0 | 0 | 0 | 0 | 575 | - |
| daily-telegraph | 541 | 0 | 0 | 0 | 0 | 0 | 541 | - |
| guardian-au | 824 | 8 | 8 | 423 | 393 | 0 | 0 | 2027-01-01T13:00:20Z to 2027-01-01T21:45:52Z |
| herald-sun | 648 | 0 | 0 | 0 | 0 | 0 | 648 | - |
| mercury | 401 | 0 | 0 | 0 | 0 | 0 | 401 | - |
| smh | 607 | 2 | 2 | 408 | 197 | 0 | 0 | 2027-01-01T22:00:00Z to 2027-01-01T22:00:00Z |
| the-age | 600 | 2 | 2 | 402 | 196 | 0 | 0 | 2027-01-01T22:00:00Z to 2027-01-01T22:00:00Z |
| the-australian | 755 | 0 | 0 | 0 | 0 | 0 | 755 | - |
| the-west-australian | 997 | 0 | 0 | 566 | 431 | 0 | 0 | - |
| **Total** | **6739** | **12** | **12** | **1927** | **1357** | **0** | **3443** | |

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
