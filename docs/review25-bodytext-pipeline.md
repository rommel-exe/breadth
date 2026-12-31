# Body text pipeline run summary

- Run at: 2026-12-31T10:31:28Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T10:31:28Z

## Counts

- Links seen: 5206
- Fetched: 8
- Would fetch: 8
- Already done: 1267
- Skipped by age: 1360
- Skipped by cap: 0
- Skipped blocked domain: 2571
- Not attempted (time budget): 0
- Text kinds fetched: full=8, standfirst=0, none=0
- Day file text kinds: full=265, standfirst=51, none=0
- Results: ok=8, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 382 | 0 | 0 | 0 | 0 | 0 | 382 | - |
| afr | 132 | 0 | 0 | 51 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 436 | 0 | 0 | 0 | 0 | 0 | 436 | - |
| daily-telegraph | 409 | 0 | 0 | 0 | 0 | 0 | 409 | - |
| guardian-au | 673 | 5 | 5 | 272 | 396 | 0 | 0 | 2026-12-31T10:00:46Z to 2026-12-31T10:29:57Z |
| herald-sun | 481 | 0 | 0 | 0 | 0 | 0 | 481 | - |
| mercury | 308 | 0 | 0 | 0 | 0 | 0 | 308 | - |
| smh | 465 | 0 | 0 | 268 | 197 | 0 | 0 | - |
| the-age | 459 | 0 | 0 | 263 | 196 | 0 | 0 | - |
| the-australian | 555 | 0 | 0 | 0 | 0 | 0 | 555 | - |
| the-west-australian | 818 | 3 | 3 | 384 | 431 | 0 | 0 | 2026-12-31T10:05:55Z to 2026-12-31T10:30:00Z |
| **Total** | **5206** | **8** | **8** | **1267** | **1360** | **0** | **2571** | |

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
