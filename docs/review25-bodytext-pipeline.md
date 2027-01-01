# Body text pipeline run summary

- Run at: 2027-01-01T14:33:09Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T14:33:09Z

## Counts

- Links seen: 6474
- Fetched: 16
- Would fetch: 16
- Already done: 1792
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3309
- Not attempted (time budget): 0
- Text kinds fetched: full=16, standfirst=0, none=0
- Day file text kinds: full=257, standfirst=50, none=8
- Results: ok=16, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 505 | 0 | 0 | 0 | 0 | 0 | 505 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 560 | 0 | 0 | 0 | 0 | 0 | 560 | - |
| daily-telegraph | 517 | 0 | 0 | 0 | 0 | 0 | 517 | - |
| guardian-au | 804 | 14 | 14 | 397 | 393 | 0 | 0 | 2027-01-01T13:24:26Z to 2027-01-01T14:11:33Z |
| herald-sun | 614 | 0 | 0 | 0 | 0 | 0 | 614 | - |
| mercury | 385 | 0 | 0 | 0 | 0 | 0 | 385 | - |
| smh | 570 | 0 | 0 | 373 | 197 | 0 | 0 | - |
| the-age | 562 | 0 | 0 | 366 | 196 | 0 | 0 | - |
| the-australian | 728 | 0 | 0 | 0 | 0 | 0 | 728 | - |
| the-west-australian | 971 | 2 | 2 | 538 | 431 | 0 | 0 | 2027-01-01T14:05:24Z to 2027-01-01T14:06:40Z |
| **Total** | **6474** | **16** | **16** | **1792** | **1357** | **0** | **3309** | |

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
