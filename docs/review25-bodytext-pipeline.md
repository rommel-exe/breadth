# Body text pipeline run summary

- Run at: 2027-01-01T08:02:45Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T08:02:45Z

## Counts

- Links seen: 6248
- Fetched: 16
- Would fetch: 16
- Already done: 1688
- Skipped by age: 1358
- Skipped by cap: 0
- Skipped blocked domain: 3186
- Not attempted (time budget): 0
- Text kinds fetched: full=8, standfirst=8, none=0
- Day file text kinds: full=174, standfirst=28, none=7
- Results: ok=8, paywall=8, standfirst=8, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 489 | 0 | 0 | 0 | 0 | 0 | 489 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 102 | 0 | 0 | 43 | 59 | 0 | 0 | - |
| courier-mail | 548 | 0 | 0 | 0 | 0 | 0 | 548 | - |
| daily-telegraph | 501 | 0 | 0 | 0 | 0 | 0 | 501 | - |
| guardian-au | 767 | 1 | 1 | 372 | 394 | 0 | 0 | 2027-01-01T07:48:50Z to 2027-01-01T07:48:50Z |
| herald-sun | 595 | 0 | 0 | 0 | 0 | 0 | 595 | - |
| mercury | 371 | 0 | 0 | 0 | 0 | 0 | 371 | - |
| smh | 555 | 5 | 5 | 353 | 197 | 0 | 0 | 2027-01-01T07:31:32Z to 2027-01-01T08:00:00Z |
| the-age | 546 | 5 | 5 | 345 | 196 | 0 | 0 | 2027-01-01T07:31:32Z to 2027-01-01T08:00:00Z |
| the-australian | 682 | 0 | 0 | 0 | 0 | 0 | 682 | - |
| the-west-australian | 937 | 5 | 5 | 501 | 431 | 0 | 0 | 2027-01-01T06:02:00Z to 2027-01-01T08:00:00Z |
| **Total** | **6248** | **16** | **16** | **1688** | **1358** | **0** | **3186** | |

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
