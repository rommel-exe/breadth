# Body text pipeline run summary

- Run at: 2027-01-01T00:02:31Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T00:02:31Z

## Counts

- Links seen: 5785
- Fetched: 4
- Would fetch: 4
- Already done: 1501
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2921
- Not attempted (time budget): 0
- Text kinds fetched: full=3, standfirst=1, none=0
- Day file text kinds: full=3, standfirst=1, none=0
- Results: ok=3, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 452 | 0 | 0 | 0 | 0 | 0 | 452 | - |
| afr | 148 | 1 | 1 | 66 | 81 | 0 | 0 | 2026-12-31T23:34:09Z to 2026-12-31T23:34:09Z |
| canberra-times | 96 | 0 | 0 | 37 | 59 | 0 | 0 | - |
| courier-mail | 497 | 0 | 0 | 0 | 0 | 0 | 497 | - |
| daily-telegraph | 464 | 0 | 0 | 0 | 0 | 0 | 464 | - |
| guardian-au | 730 | 0 | 0 | 335 | 395 | 0 | 0 | - |
| herald-sun | 542 | 0 | 0 | 0 | 0 | 0 | 542 | - |
| mercury | 342 | 0 | 0 | 0 | 0 | 0 | 342 | - |
| smh | 515 | 0 | 0 | 318 | 197 | 0 | 0 | - |
| the-age | 508 | 0 | 0 | 312 | 196 | 0 | 0 | - |
| the-australian | 624 | 0 | 0 | 0 | 0 | 0 | 624 | - |
| the-west-australian | 867 | 3 | 3 | 433 | 431 | 0 | 0 | 2026-12-31T23:56:32Z to 2026-12-31T23:58:30Z |
| **Total** | **5785** | **4** | **4** | **1501** | **1359** | **0** | **2921** | |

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
