# Body text pipeline run summary

- Run at: 2027-01-01T02:32:37Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T02:32:37Z

## Counts

- Links seen: 5933
- Fetched: 15
- Would fetch: 15
- Already done: 1544
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 3015
- Not attempted (time budget): 0
- Text kinds fetched: full=15, standfirst=0, none=0
- Day file text kinds: full=48, standfirst=9, none=1
- Results: ok=15, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 463 | 0 | 0 | 0 | 0 | 0 | 463 | - |
| afr | 152 | 0 | 0 | 71 | 81 | 0 | 0 | - |
| canberra-times | 99 | 0 | 0 | 40 | 59 | 0 | 0 | - |
| courier-mail | 516 | 0 | 0 | 0 | 0 | 0 | 516 | - |
| daily-telegraph | 474 | 0 | 0 | 0 | 0 | 0 | 474 | - |
| guardian-au | 744 | 3 | 3 | 346 | 395 | 0 | 0 | 2027-01-01T02:11:14Z to 2027-01-01T02:27:02Z |
| herald-sun | 565 | 0 | 0 | 0 | 0 | 0 | 565 | - |
| mercury | 355 | 0 | 0 | 0 | 0 | 0 | 355 | - |
| smh | 525 | 4 | 4 | 324 | 197 | 0 | 0 | 2027-01-01T02:03:06Z to 2027-01-01T02:30:00Z |
| the-age | 518 | 4 | 4 | 318 | 196 | 0 | 0 | 2027-01-01T02:03:06Z to 2027-01-01T02:30:00Z |
| the-australian | 642 | 0 | 0 | 0 | 0 | 0 | 642 | - |
| the-west-australian | 880 | 4 | 4 | 445 | 431 | 0 | 0 | 2027-01-01T02:02:51Z to 2027-01-01T02:30:17Z |
| **Total** | **5933** | **15** | **15** | **1544** | **1359** | **0** | **3015** | |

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
