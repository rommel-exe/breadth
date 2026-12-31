# Body text pipeline run summary

- Run at: 2026-12-31T11:02:33Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T11:02:33Z

## Counts

- Links seen: 5249
- Fetched: 5
- Would fetch: 5
- Already done: 1275
- Skipped by age: 1360
- Skipped by cap: 0
- Skipped blocked domain: 2609
- Not attempted (time budget): 0
- Text kinds fetched: full=3, standfirst=2, none=0
- Day file text kinds: full=268, standfirst=53, none=0
- Results: ok=3, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 386 | 0 | 0 | 0 | 0 | 0 | 386 | - |
| afr | 132 | 0 | 0 | 51 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 450 | 0 | 0 | 0 | 0 | 0 | 450 | - |
| daily-telegraph | 418 | 0 | 0 | 0 | 0 | 0 | 418 | - |
| guardian-au | 674 | 1 | 1 | 277 | 396 | 0 | 0 | 2026-12-31T10:47:07Z to 2026-12-31T10:47:07Z |
| herald-sun | 484 | 0 | 0 | 0 | 0 | 0 | 484 | - |
| mercury | 311 | 0 | 0 | 0 | 0 | 0 | 311 | - |
| smh | 466 | 1 | 1 | 268 | 197 | 0 | 0 | 2026-12-31T10:43:16Z to 2026-12-31T10:43:16Z |
| the-age | 460 | 1 | 1 | 263 | 196 | 0 | 0 | 2026-12-31T10:43:16Z to 2026-12-31T10:43:16Z |
| the-australian | 560 | 0 | 0 | 0 | 0 | 0 | 560 | - |
| the-west-australian | 820 | 2 | 2 | 387 | 431 | 0 | 0 | 2026-12-31T10:34:13Z to 2026-12-31T10:44:33Z |
| **Total** | **5249** | **5** | **5** | **1275** | **1360** | **0** | **2609** | |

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
