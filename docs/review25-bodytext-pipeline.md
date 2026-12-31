# Body text pipeline run summary

- Run at: 2026-12-31T18:32:16Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T18:32:16Z

## Counts

- Links seen: 5580
- Fetched: 7
- Would fetch: 7
- Already done: 1421
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2793
- Not attempted (time budget): 0
- Text kinds fetched: full=7, standfirst=0, none=0
- Day file text kinds: full=402, standfirst=66, none=1
- Results: ok=7, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 433 | 0 | 0 | 0 | 0 | 0 | 433 | - |
| afr | 141 | 0 | 0 | 60 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 476 | 0 | 0 | 0 | 0 | 0 | 476 | - |
| daily-telegraph | 446 | 0 | 0 | 0 | 0 | 0 | 446 | - |
| guardian-au | 713 | 0 | 0 | 318 | 395 | 0 | 0 | - |
| herald-sun | 512 | 0 | 0 | 0 | 0 | 0 | 512 | - |
| mercury | 328 | 0 | 0 | 0 | 0 | 0 | 328 | - |
| smh | 501 | 3 | 3 | 301 | 197 | 0 | 0 | 2026-12-31T18:05:00Z to 2026-12-31T18:30:00Z |
| the-age | 494 | 3 | 3 | 295 | 196 | 0 | 0 | 2026-12-31T18:05:00Z to 2026-12-31T18:30:00Z |
| the-australian | 598 | 0 | 0 | 0 | 0 | 0 | 598 | - |
| the-west-australian | 850 | 1 | 1 | 418 | 431 | 0 | 0 | 2026-12-31T18:26:44Z to 2026-12-31T18:26:44Z |
| **Total** | **5580** | **7** | **7** | **1421** | **1359** | **0** | **2793** | |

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
