# Body text pipeline run summary

- Run at: 2026-12-30T21:02:47Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-30.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-28T21:02:47Z

## Counts

- Links seen: 4666
- Fetched: 233
- Would fetch: 305
- Already done: 663
- Skipped by age: 1339
- Skipped by cap: 0
- Skipped blocked domain: 2359
- Not attempted (time budget): 72
- Text kinds fetched: full=183, standfirst=49, none=1
- Day file text kinds: full=749, standfirst=137, none=10
- Results: ok=183, paywall=49, standfirst=49, no_article=1, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 359 | 0 | 0 | 0 | 0 | 0 | 359 | - |
| afr | 119 | 9 | 11 | 29 | 79 | 0 | 0 | 2026-12-28T21:56:05Z to 2026-12-29T05:08:38Z |
| canberra-times | 79 | 4 | 5 | 15 | 59 | 0 | 0 | 2026-12-29T00:04:26Z to 2026-12-30T16:00:00Z |
| courier-mail | 401 | 0 | 0 | 0 | 0 | 0 | 401 | - |
| daily-telegraph | 377 | 0 | 0 | 0 | 0 | 0 | 377 | - |
| guardian-au | 609 | 48 | 54 | 160 | 395 | 0 | 0 | 2026-12-28T21:19:55Z to 2026-12-30T20:57:55Z |
| herald-sun | 441 | 0 | 0 | 0 | 0 | 0 | 441 | - |
| mercury | 284 | 0 | 0 | 0 | 0 | 0 | 284 | - |
| smh | 391 | 52 | 72 | 128 | 191 | 0 | 0 | 2026-12-28T21:07:52Z to 2026-12-30T20:46:24Z |
| the-age | 387 | 46 | 66 | 130 | 191 | 0 | 0 | 2026-12-28T21:07:52Z to 2026-12-30T20:46:24Z |
| the-australian | 497 | 0 | 0 | 0 | 0 | 0 | 497 | - |
| the-west-australian | 722 | 74 | 97 | 201 | 424 | 0 | 0 | 2026-12-28T21:28:30Z to 2026-12-30T21:02:25Z |
| **Total** | **4666** | **233** | **305** | **663** | **1339** | **0** | **2359** | |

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
