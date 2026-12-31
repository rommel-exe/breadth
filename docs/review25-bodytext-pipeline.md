# Body text pipeline run summary

- Run at: 2026-12-31T20:03:12Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T20:03:12Z

## Counts

- Links seen: 5643
- Fetched: 10
- Would fetch: 10
- Already done: 1440
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2834
- Not attempted (time budget): 0
- Text kinds fetched: full=10, standfirst=0, none=0
- Day file text kinds: full=422, standfirst=68, none=1
- Results: ok=10, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 439 | 0 | 0 | 0 | 0 | 0 | 439 | - |
| afr | 143 | 0 | 0 | 62 | 81 | 0 | 0 | - |
| canberra-times | 93 | 0 | 0 | 34 | 59 | 0 | 0 | - |
| courier-mail | 481 | 0 | 0 | 0 | 0 | 0 | 481 | - |
| daily-telegraph | 450 | 0 | 0 | 0 | 0 | 0 | 450 | - |
| guardian-au | 722 | 7 | 7 | 320 | 395 | 0 | 0 | 2026-12-30T14:00:25Z to 2026-12-31T17:30:02Z |
| herald-sun | 528 | 0 | 0 | 0 | 0 | 0 | 528 | - |
| mercury | 332 | 0 | 0 | 0 | 0 | 0 | 332 | - |
| smh | 502 | 1 | 1 | 304 | 197 | 0 | 0 | 2026-12-31T19:41:31Z to 2026-12-31T19:41:31Z |
| the-age | 495 | 1 | 1 | 298 | 196 | 0 | 0 | 2026-12-31T19:41:31Z to 2026-12-31T19:41:31Z |
| the-australian | 604 | 0 | 0 | 0 | 0 | 0 | 604 | - |
| the-west-australian | 854 | 1 | 1 | 422 | 431 | 0 | 0 | 2026-12-31T19:54:54Z to 2026-12-31T19:54:54Z |
| **Total** | **5643** | **10** | **10** | **1440** | **1359** | **0** | **2834** | |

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
