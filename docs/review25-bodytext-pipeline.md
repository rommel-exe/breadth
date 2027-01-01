# Body text pipeline run summary

- Run at: 2027-01-01T10:32:20Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T10:32:20Z

## Counts

- Links seen: 6350
- Fetched: 7
- Would fetch: 7
- Already done: 1747
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3239
- Not attempted (time budget): 0
- Text kinds fetched: full=7, standfirst=0, none=0
- Day file text kinds: full=210, standfirst=44, none=7
- Results: ok=7, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 495 | 0 | 0 | 0 | 0 | 0 | 495 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 554 | 0 | 0 | 0 | 0 | 0 | 554 | - |
| daily-telegraph | 506 | 0 | 0 | 0 | 0 | 0 | 506 | - |
| guardian-au | 778 | 5 | 5 | 380 | 393 | 0 | 0 | 2027-01-01T09:59:43Z to 2027-01-01T10:23:37Z |
| herald-sun | 604 | 0 | 0 | 0 | 0 | 0 | 604 | - |
| mercury | 376 | 0 | 0 | 0 | 0 | 0 | 376 | - |
| smh | 564 | 0 | 0 | 367 | 197 | 0 | 0 | - |
| the-age | 556 | 0 | 0 | 360 | 196 | 0 | 0 | - |
| the-australian | 704 | 0 | 0 | 0 | 0 | 0 | 704 | - |
| the-west-australian | 955 | 2 | 2 | 522 | 431 | 0 | 0 | 2027-01-01T10:02:04Z to 2027-01-01T10:24:27Z |
| **Total** | **6350** | **7** | **7** | **1747** | **1357** | **0** | **3239** | |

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
