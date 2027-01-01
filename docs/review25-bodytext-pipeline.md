# Body text pipeline run summary

- Run at: 2027-01-01T18:33:01Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T18:33:01Z

## Counts

- Links seen: 6641
- Fetched: 23
- Would fetch: 23
- Already done: 1876
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3385
- Not attempted (time budget): 0
- Text kinds fetched: full=23, standfirst=0, none=0
- Day file text kinds: full=344, standfirst=54, none=8
- Results: ok=23, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 514 | 0 | 0 | 0 | 0 | 0 | 514 | - |
| afr | 158 | 0 | 0 | 77 | 81 | 0 | 0 | - |
| canberra-times | 110 | 7 | 7 | 44 | 59 | 0 | 0 | 2027-01-01T18:30:00Z to 2027-01-01T18:30:00Z |
| courier-mail | 569 | 0 | 0 | 0 | 0 | 0 | 569 | - |
| daily-telegraph | 531 | 0 | 0 | 0 | 0 | 0 | 531 | - |
| guardian-au | 813 | 1 | 1 | 419 | 393 | 0 | 0 | 2027-01-01T18:12:38Z to 2027-01-01T18:12:38Z |
| herald-sun | 636 | 0 | 0 | 0 | 0 | 0 | 636 | - |
| mercury | 395 | 0 | 0 | 0 | 0 | 0 | 395 | - |
| smh | 598 | 7 | 7 | 394 | 197 | 0 | 0 | 2027-01-01T18:03:00Z to 2027-01-01T18:30:00Z |
| the-age | 591 | 7 | 7 | 388 | 196 | 0 | 0 | 2027-01-01T18:03:00Z to 2027-01-01T18:30:00Z |
| the-australian | 740 | 0 | 0 | 0 | 0 | 0 | 740 | - |
| the-west-australian | 986 | 1 | 1 | 554 | 431 | 0 | 0 | 2027-01-01T18:13:50Z to 2027-01-01T18:13:50Z |
| **Total** | **6641** | **23** | **23** | **1876** | **1357** | **0** | **3385** | |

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
