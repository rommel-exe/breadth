# Body text pipeline run summary

- Run at: 2027-01-01T03:02:02Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T03:02:02Z

## Counts

- Links seen: 5965
- Fetched: 12
- Would fetch: 12
- Already done: 1557
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 3037
- Not attempted (time budget): 0
- Text kinds fetched: full=12, standfirst=0, none=0
- Day file text kinds: full=60, standfirst=9, none=1
- Results: ok=12, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 466 | 0 | 0 | 0 | 0 | 0 | 466 | - |
| afr | 152 | 0 | 0 | 71 | 81 | 0 | 0 | - |
| canberra-times | 100 | 1 | 1 | 40 | 59 | 0 | 0 | 2027-01-01T01:00:00Z to 2027-01-01T01:00:00Z |
| courier-mail | 522 | 0 | 0 | 0 | 0 | 0 | 522 | - |
| daily-telegraph | 475 | 0 | 0 | 0 | 0 | 0 | 475 | - |
| guardian-au | 744 | 0 | 0 | 349 | 395 | 0 | 0 | - |
| herald-sun | 572 | 0 | 0 | 0 | 0 | 0 | 572 | - |
| mercury | 357 | 0 | 0 | 0 | 0 | 0 | 357 | - |
| smh | 528 | 4 | 4 | 327 | 197 | 0 | 0 | 2027-01-01T02:41:09Z to 2027-01-01T02:59:05Z |
| the-age | 521 | 4 | 4 | 321 | 196 | 0 | 0 | 2027-01-01T02:41:09Z to 2027-01-01T02:59:05Z |
| the-australian | 645 | 0 | 0 | 0 | 0 | 0 | 645 | - |
| the-west-australian | 883 | 3 | 3 | 449 | 431 | 0 | 0 | 2027-01-01T02:02:51Z to 2027-01-01T02:36:53Z |
| **Total** | **5965** | **12** | **12** | **1557** | **1359** | **0** | **3037** | |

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
