# Body text pipeline run summary

- Run at: 2026-12-31T23:32:03Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T23:32:03Z

## Counts

- Links seen: 5767
- Fetched: 5
- Would fetch: 5
- Already done: 1496
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2907
- Not attempted (time budget): 0
- Text kinds fetched: full=5, standfirst=0, none=0
- Day file text kinds: full=461, standfirst=80, none=1
- Results: ok=5, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 452 | 0 | 0 | 0 | 0 | 0 | 452 | - |
| afr | 147 | 0 | 0 | 66 | 81 | 0 | 0 | - |
| canberra-times | 96 | 1 | 1 | 36 | 59 | 0 | 0 | 2026-12-31T23:28:13Z to 2026-12-31T23:28:13Z |
| courier-mail | 495 | 0 | 0 | 0 | 0 | 0 | 495 | - |
| daily-telegraph | 461 | 0 | 0 | 0 | 0 | 0 | 461 | - |
| guardian-au | 730 | 0 | 0 | 335 | 395 | 0 | 0 | - |
| herald-sun | 539 | 0 | 0 | 0 | 0 | 0 | 539 | - |
| mercury | 338 | 0 | 0 | 0 | 0 | 0 | 338 | - |
| smh | 515 | 1 | 1 | 317 | 197 | 0 | 0 | 2026-12-31T23:10:00Z to 2026-12-31T23:10:00Z |
| the-age | 508 | 1 | 1 | 311 | 196 | 0 | 0 | 2026-12-31T23:10:00Z to 2026-12-31T23:10:00Z |
| the-australian | 622 | 0 | 0 | 0 | 0 | 0 | 622 | - |
| the-west-australian | 864 | 2 | 2 | 431 | 431 | 0 | 0 | 2026-12-31T23:11:23Z to 2026-12-31T23:27:28Z |
| **Total** | **5767** | **5** | **5** | **1496** | **1359** | **0** | **2907** | |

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
