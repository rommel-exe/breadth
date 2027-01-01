# Body text pipeline run summary

- Run at: 2027-01-01T18:03:27Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T18:03:27Z

## Counts

- Links seen: 6578
- Fetched: 50
- Would fetch: 50
- Already done: 1826
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3345
- Not attempted (time budget): 0
- Text kinds fetched: full=48, standfirst=2, none=0
- Day file text kinds: full=321, standfirst=54, none=8
- Results: ok=48, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 508 | 0 | 0 | 0 | 0 | 0 | 508 | - |
| afr | 158 | 2 | 2 | 75 | 81 | 0 | 0 | 2027-01-01T18:00:00Z to 2027-01-01T18:00:00Z |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 566 | 0 | 0 | 0 | 0 | 0 | 566 | - |
| daily-telegraph | 521 | 0 | 0 | 0 | 0 | 0 | 521 | - |
| guardian-au | 812 | 0 | 0 | 419 | 393 | 0 | 0 | - |
| herald-sun | 625 | 0 | 0 | 0 | 0 | 0 | 625 | - |
| mercury | 387 | 0 | 0 | 0 | 0 | 0 | 387 | - |
| smh | 591 | 19 | 19 | 375 | 197 | 0 | 0 | 2027-01-01T18:00:00Z to 2027-01-01T18:00:00Z |
| the-age | 584 | 20 | 20 | 368 | 196 | 0 | 0 | 2027-01-01T18:00:00Z to 2027-01-01T18:00:00Z |
| the-australian | 738 | 0 | 0 | 0 | 0 | 0 | 738 | - |
| the-west-australian | 985 | 9 | 9 | 545 | 431 | 0 | 0 | 2027-01-01T18:00:00Z to 2027-01-01T18:00:00Z |
| **Total** | **6578** | **50** | **50** | **1826** | **1357** | **0** | **3345** | |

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
