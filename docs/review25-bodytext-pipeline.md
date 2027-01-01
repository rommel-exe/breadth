# Body text pipeline run summary

- Run at: 2027-01-01T05:32:44Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T05:32:44Z

## Counts

- Links seen: 6113
- Fetched: 24
- Would fetch: 24
- Already done: 1606
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 3124
- Not attempted (time budget): 0
- Text kinds fetched: full=21, standfirst=1, none=2
- Day file text kinds: full=114, standfirst=14, none=5
- Results: ok=21, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 479 | 0 | 0 | 0 | 0 | 0 | 479 | - |
| afr | 155 | 1 | 1 | 73 | 81 | 0 | 0 | 2027-01-01T05:10:10Z to 2027-01-01T05:10:10Z |
| canberra-times | 102 | 0 | 0 | 43 | 59 | 0 | 0 | - |
| courier-mail | 536 | 0 | 0 | 0 | 0 | 0 | 536 | - |
| daily-telegraph | 490 | 0 | 0 | 0 | 0 | 0 | 490 | - |
| guardian-au | 756 | 9 | 9 | 352 | 395 | 0 | 0 | 2027-01-01T04:47:55Z to 2027-01-01T05:00:12Z |
| herald-sun | 588 | 0 | 0 | 0 | 0 | 0 | 588 | - |
| mercury | 364 | 0 | 0 | 0 | 0 | 0 | 364 | - |
| smh | 539 | 4 | 4 | 338 | 197 | 0 | 0 | 2027-01-01T05:16:00Z to 2027-01-01T05:28:56Z |
| the-age | 530 | 3 | 3 | 331 | 196 | 0 | 0 | 2027-01-01T05:16:00Z to 2027-01-01T05:28:56Z |
| the-australian | 667 | 0 | 0 | 0 | 0 | 0 | 667 | - |
| the-west-australian | 907 | 7 | 7 | 469 | 431 | 0 | 0 | 2027-01-01T00:56:08Z to 2027-01-01T05:29:35Z |
| **Total** | **6113** | **24** | **24** | **1606** | **1359** | **0** | **3124** | |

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
