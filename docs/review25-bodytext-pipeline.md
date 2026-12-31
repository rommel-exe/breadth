# Body text pipeline run summary

- Run at: 2026-12-31T07:44:58Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T07:44:58Z

## Counts

- Links seen: 5091
- Fetched: 26
- Would fetch: 26
- Already done: 1175
- Skipped by age: 1361
- Skipped by cap: 0
- Skipped blocked domain: 2529
- Not attempted (time budget): 0
- Text kinds fetched: full=21, standfirst=5, none=0
- Day file text kinds: full=215, standfirst=27, none=0
- Results: ok=21, paywall=5, standfirst=5, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 380 | 0 | 0 | 0 | 0 | 0 | 380 | - |
| afr | 132 | 1 | 1 | 50 | 81 | 0 | 0 | 2026-12-31T07:00:00Z to 2026-12-31T07:00:00Z |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 427 | 0 | 0 | 0 | 0 | 0 | 427 | - |
| daily-telegraph | 404 | 0 | 0 | 0 | 0 | 0 | 404 | - |
| guardian-au | 659 | 9 | 9 | 253 | 397 | 0 | 0 | 2026-12-31T06:57:46Z to 2026-12-31T07:00:46Z |
| herald-sun | 472 | 0 | 0 | 0 | 0 | 0 | 472 | - |
| mercury | 305 | 0 | 0 | 0 | 0 | 0 | 305 | - |
| smh | 445 | 4 | 4 | 244 | 197 | 0 | 0 | 2026-12-31T06:31:48Z to 2026-12-31T07:37:11Z |
| the-age | 438 | 3 | 3 | 239 | 196 | 0 | 0 | 2026-12-31T06:31:48Z to 2026-12-31T07:37:11Z |
| the-australian | 541 | 0 | 0 | 0 | 0 | 0 | 541 | - |
| the-west-australian | 800 | 9 | 9 | 360 | 431 | 0 | 0 | 2026-12-31T06:33:55Z to 2026-12-31T07:30:00Z |
| **Total** | **5091** | **26** | **26** | **1175** | **1361** | **0** | **2529** | |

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
