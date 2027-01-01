# Body text pipeline run summary

- Run at: 2027-01-01T08:32:23Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T08:32:23Z

## Counts

- Links seen: 6274
- Fetched: 22
- Would fetch: 22
- Already done: 1702
- Skipped by age: 1358
- Skipped by cap: 0
- Skipped blocked domain: 3192
- Not attempted (time budget): 0
- Text kinds fetched: full=14, standfirst=8, none=0
- Day file text kinds: full=188, standfirst=36, none=7
- Results: ok=14, paywall=8, standfirst=8, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 489 | 0 | 0 | 0 | 0 | 0 | 489 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 1 | 1 | 43 | 59 | 0 | 0 | 2027-01-01T08:00:00Z to 2027-01-01T08:00:00Z |
| courier-mail | 550 | 0 | 0 | 0 | 0 | 0 | 550 | - |
| daily-telegraph | 501 | 0 | 0 | 0 | 0 | 0 | 501 | - |
| guardian-au | 769 | 2 | 2 | 373 | 394 | 0 | 0 | 2027-01-01T08:00:13Z to 2027-01-01T08:01:13Z |
| herald-sun | 595 | 0 | 0 | 0 | 0 | 0 | 595 | - |
| mercury | 373 | 0 | 0 | 0 | 0 | 0 | 373 | - |
| smh | 560 | 6 | 6 | 357 | 197 | 0 | 0 | 2027-01-01T08:11:10Z to 2027-01-01T08:31:13Z |
| the-age | 551 | 6 | 6 | 349 | 196 | 0 | 0 | 2027-01-01T08:11:10Z to 2027-01-01T08:31:13Z |
| the-australian | 684 | 0 | 0 | 0 | 0 | 0 | 684 | - |
| the-west-australian | 944 | 7 | 7 | 506 | 431 | 0 | 0 | 2027-01-01T06:33:52Z to 2027-01-01T08:29:05Z |
| **Total** | **6274** | **22** | **22** | **1702** | **1358** | **0** | **3192** | |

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
