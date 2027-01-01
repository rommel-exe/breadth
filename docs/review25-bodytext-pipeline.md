# Body text pipeline run summary

- Run at: 2027-01-01T00:32:32Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T00:32:32Z

## Counts

- Links seen: 5811
- Fetched: 7
- Would fetch: 7
- Already done: 1505
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2940
- Not attempted (time budget): 0
- Text kinds fetched: full=7, standfirst=0, none=0
- Day file text kinds: full=10, standfirst=1, none=0
- Results: ok=7, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 456 | 0 | 0 | 0 | 0 | 0 | 456 | - |
| afr | 148 | 0 | 0 | 67 | 81 | 0 | 0 | - |
| canberra-times | 96 | 0 | 0 | 37 | 59 | 0 | 0 | - |
| courier-mail | 498 | 0 | 0 | 0 | 0 | 0 | 498 | - |
| daily-telegraph | 468 | 0 | 0 | 0 | 0 | 0 | 468 | - |
| guardian-au | 735 | 5 | 5 | 335 | 395 | 0 | 0 | 2026-12-31T23:20:27Z to 2027-01-01T00:07:01Z |
| herald-sun | 547 | 0 | 0 | 0 | 0 | 0 | 547 | - |
| mercury | 344 | 0 | 0 | 0 | 0 | 0 | 344 | - |
| smh | 515 | 0 | 0 | 318 | 197 | 0 | 0 | - |
| the-age | 508 | 0 | 0 | 312 | 196 | 0 | 0 | - |
| the-australian | 627 | 0 | 0 | 0 | 0 | 0 | 627 | - |
| the-west-australian | 869 | 2 | 2 | 436 | 431 | 0 | 0 | 2027-01-01T00:09:09Z to 2027-01-01T00:20:36Z |
| **Total** | **5811** | **7** | **7** | **1505** | **1359** | **0** | **2940** | |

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
