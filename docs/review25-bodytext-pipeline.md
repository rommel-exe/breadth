# Body text pipeline run summary

- Run at: 2027-01-01T06:33:30Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T06:33:30Z

## Counts

- Links seen: 6171
- Fetched: 11
- Would fetch: 11
- Already done: 1648
- Skipped by age: 1358
- Skipped by cap: 0
- Skipped blocked domain: 3154
- Not attempted (time budget): 0
- Text kinds fetched: full=11, standfirst=0, none=0
- Day file text kinds: full=145, standfirst=14, none=5
- Results: ok=11, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 484 | 0 | 0 | 0 | 0 | 0 | 484 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 102 | 0 | 0 | 43 | 59 | 0 | 0 | - |
| courier-mail | 538 | 0 | 0 | 0 | 0 | 0 | 538 | - |
| daily-telegraph | 496 | 0 | 0 | 0 | 0 | 0 | 496 | - |
| guardian-au | 761 | 5 | 5 | 362 | 394 | 0 | 0 | 2027-01-01T06:00:12Z to 2027-01-01T06:08:38Z |
| herald-sun | 592 | 0 | 0 | 0 | 0 | 0 | 592 | - |
| mercury | 368 | 0 | 0 | 0 | 0 | 0 | 368 | - |
| smh | 544 | 1 | 1 | 346 | 197 | 0 | 0 | 2027-01-01T06:19:19Z to 2027-01-01T06:19:19Z |
| the-age | 536 | 1 | 1 | 339 | 196 | 0 | 0 | 2027-01-01T06:19:19Z to 2027-01-01T06:19:19Z |
| the-australian | 676 | 0 | 0 | 0 | 0 | 0 | 676 | - |
| the-west-australian | 919 | 4 | 4 | 484 | 431 | 0 | 0 | 2027-01-01T06:17:41Z to 2027-01-01T06:32:44Z |
| **Total** | **6171** | **11** | **11** | **1648** | **1358** | **0** | **3154** | |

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
