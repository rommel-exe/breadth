# Body text pipeline run summary

- Run at: 2026-12-31T19:32:39Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T19:32:39Z

## Counts

- Links seen: 5620
- Fetched: 3
- Would fetch: 3
- Already done: 1437
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2821
- Not attempted (time budget): 0
- Text kinds fetched: full=2, standfirst=1, none=0
- Day file text kinds: full=412, standfirst=68, none=1
- Results: ok=2, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 437 | 0 | 0 | 0 | 0 | 0 | 437 | - |
| afr | 143 | 1 | 1 | 61 | 81 | 0 | 0 | 2026-12-31T19:30:26Z to 2026-12-31T19:30:26Z |
| canberra-times | 93 | 0 | 0 | 34 | 59 | 0 | 0 | - |
| courier-mail | 480 | 0 | 0 | 0 | 0 | 0 | 480 | - |
| daily-telegraph | 448 | 0 | 0 | 0 | 0 | 0 | 448 | - |
| guardian-au | 715 | 0 | 0 | 320 | 395 | 0 | 0 | - |
| herald-sun | 524 | 0 | 0 | 0 | 0 | 0 | 524 | - |
| mercury | 331 | 0 | 0 | 0 | 0 | 0 | 331 | - |
| smh | 501 | 0 | 0 | 304 | 197 | 0 | 0 | - |
| the-age | 494 | 0 | 0 | 298 | 196 | 0 | 0 | - |
| the-australian | 601 | 0 | 0 | 0 | 0 | 0 | 601 | - |
| the-west-australian | 853 | 2 | 2 | 420 | 431 | 0 | 0 | 2026-12-31T19:14:50Z to 2026-12-31T19:20:33Z |
| **Total** | **5620** | **3** | **3** | **1437** | **1359** | **0** | **2821** | |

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
