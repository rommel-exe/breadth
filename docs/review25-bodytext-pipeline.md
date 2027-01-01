# Body text pipeline run summary

- Run at: 2027-01-01T06:04:13Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T06:04:13Z

## Counts

- Links seen: 6151
- Fetched: 20
- Would fetch: 20
- Already done: 1628
- Skipped by age: 1358
- Skipped by cap: 0
- Skipped blocked domain: 3145
- Not attempted (time budget): 0
- Text kinds fetched: full=20, standfirst=0, none=0
- Day file text kinds: full=134, standfirst=14, none=5
- Results: ok=20, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 481 | 0 | 0 | 0 | 0 | 0 | 481 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 102 | 0 | 0 | 43 | 59 | 0 | 0 | - |
| courier-mail | 537 | 0 | 0 | 0 | 0 | 0 | 537 | - |
| daily-telegraph | 495 | 0 | 0 | 0 | 0 | 0 | 495 | - |
| guardian-au | 756 | 1 | 1 | 361 | 394 | 0 | 0 | 2027-01-01T05:27:42Z to 2027-01-01T05:27:42Z |
| herald-sun | 591 | 0 | 0 | 0 | 0 | 0 | 591 | - |
| mercury | 368 | 0 | 0 | 0 | 0 | 0 | 368 | - |
| smh | 543 | 5 | 5 | 341 | 197 | 0 | 0 | 2027-01-01T05:34:26Z to 2027-01-01T06:02:01Z |
| the-age | 535 | 6 | 6 | 333 | 196 | 0 | 0 | 2027-01-01T05:30:00Z to 2027-01-01T06:02:01Z |
| the-australian | 673 | 0 | 0 | 0 | 0 | 0 | 673 | - |
| the-west-australian | 915 | 8 | 8 | 476 | 431 | 0 | 0 | 2027-01-01T03:01:57Z to 2027-01-01T06:00:00Z |
| **Total** | **6151** | **20** | **20** | **1628** | **1358** | **0** | **3145** | |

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
