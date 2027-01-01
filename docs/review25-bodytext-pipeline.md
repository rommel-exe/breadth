# Body text pipeline run summary

- Run at: 2027-01-01T16:32:18Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T16:32:18Z

## Counts

- Links seen: 6509
- Fetched: 3
- Would fetch: 3
- Already done: 1821
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3328
- Not attempted (time budget): 0
- Text kinds fetched: full=3, standfirst=0, none=0
- Day file text kinds: full=271, standfirst=52, none=8
- Results: ok=3, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 506 | 0 | 0 | 0 | 0 | 0 | 506 | - |
| afr | 156 | 0 | 0 | 75 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 564 | 0 | 0 | 0 | 0 | 0 | 564 | - |
| daily-telegraph | 520 | 0 | 0 | 0 | 0 | 0 | 520 | - |
| guardian-au | 812 | 1 | 1 | 418 | 393 | 0 | 0 | 2027-01-01T16:00:23Z to 2027-01-01T16:00:23Z |
| herald-sun | 620 | 0 | 0 | 0 | 0 | 0 | 620 | - |
| mercury | 386 | 0 | 0 | 0 | 0 | 0 | 386 | - |
| smh | 571 | 0 | 0 | 374 | 197 | 0 | 0 | - |
| the-age | 563 | 0 | 0 | 367 | 196 | 0 | 0 | - |
| the-australian | 732 | 0 | 0 | 0 | 0 | 0 | 732 | - |
| the-west-australian | 976 | 2 | 2 | 543 | 431 | 0 | 0 | 2027-01-01T16:29:38Z to 2027-01-01T16:31:40Z |
| **Total** | **6509** | **3** | **3** | **1821** | **1357** | **0** | **3328** | |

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
