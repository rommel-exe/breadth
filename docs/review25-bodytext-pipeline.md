# Body text pipeline run summary

- Run at: 2027-01-01T07:31:54Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T07:31:54Z

## Counts

- Links seen: 6218
- Fetched: 19
- Would fetch: 19
- Already done: 1669
- Skipped by age: 1358
- Skipped by cap: 0
- Skipped blocked domain: 3172
- Not attempted (time budget): 0
- Text kinds fetched: full=13, standfirst=4, none=2
- Day file text kinds: full=166, standfirst=20, none=7
- Results: ok=13, paywall=4, standfirst=4, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 485 | 0 | 0 | 0 | 0 | 0 | 485 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 102 | 0 | 0 | 43 | 59 | 0 | 0 | - |
| courier-mail | 545 | 0 | 0 | 0 | 0 | 0 | 545 | - |
| daily-telegraph | 497 | 0 | 0 | 0 | 0 | 0 | 497 | - |
| guardian-au | 766 | 5 | 5 | 367 | 394 | 0 | 0 | 2027-01-01T07:00:12Z to 2027-01-01T07:00:15Z |
| herald-sun | 594 | 0 | 0 | 0 | 0 | 0 | 594 | - |
| mercury | 370 | 0 | 0 | 0 | 0 | 0 | 370 | - |
| smh | 550 | 5 | 5 | 348 | 197 | 0 | 0 | 2027-01-01T07:05:18Z to 2027-01-01T07:30:00Z |
| the-age | 541 | 4 | 4 | 341 | 196 | 0 | 0 | 2027-01-01T07:05:18Z to 2027-01-01T07:24:42Z |
| the-australian | 681 | 0 | 0 | 0 | 0 | 0 | 681 | - |
| the-west-australian | 932 | 5 | 5 | 496 | 431 | 0 | 0 | 2027-01-01T03:44:39Z to 2027-01-01T07:20:31Z |
| **Total** | **6218** | **19** | **19** | **1669** | **1358** | **0** | **3172** | |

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
