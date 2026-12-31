# Body text pipeline run summary

- Run at: 2026-12-31T20:32:23Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T20:32:23Z

## Counts

- Links seen: 5651
- Fetched: 2
- Would fetch: 2
- Already done: 1450
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2840
- Not attempted (time budget): 0
- Text kinds fetched: full=1, standfirst=1, none=0
- Day file text kinds: full=423, standfirst=69, none=1
- Results: ok=1, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 439 | 0 | 0 | 0 | 0 | 0 | 439 | - |
| afr | 144 | 1 | 1 | 62 | 81 | 0 | 0 | 2026-12-31T20:07:02Z to 2026-12-31T20:07:02Z |
| canberra-times | 94 | 1 | 1 | 34 | 59 | 0 | 0 | 2026-12-31T18:30:00Z to 2026-12-31T18:30:00Z |
| courier-mail | 484 | 0 | 0 | 0 | 0 | 0 | 484 | - |
| daily-telegraph | 451 | 0 | 0 | 0 | 0 | 0 | 451 | - |
| guardian-au | 722 | 0 | 0 | 327 | 395 | 0 | 0 | - |
| herald-sun | 529 | 0 | 0 | 0 | 0 | 0 | 529 | - |
| mercury | 333 | 0 | 0 | 0 | 0 | 0 | 333 | - |
| smh | 502 | 0 | 0 | 305 | 197 | 0 | 0 | - |
| the-age | 495 | 0 | 0 | 299 | 196 | 0 | 0 | - |
| the-australian | 604 | 0 | 0 | 0 | 0 | 0 | 604 | - |
| the-west-australian | 854 | 0 | 0 | 423 | 431 | 0 | 0 | - |
| **Total** | **5651** | **2** | **2** | **1450** | **1359** | **0** | **2840** | |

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
