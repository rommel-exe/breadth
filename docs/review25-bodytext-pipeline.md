# Body text pipeline run summary

- Run at: 2026-12-31T16:03:08Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T16:03:08Z

## Counts

- Links seen: 5443
- Fetched: 10
- Would fetch: 10
- Already done: 1354
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2720
- Not attempted (time budget): 0
- Text kinds fetched: full=10, standfirst=0, none=0
- Day file text kinds: full=342, standfirst=62, none=1
- Results: ok=10, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 419 | 0 | 0 | 0 | 0 | 0 | 419 | - |
| afr | 137 | 0 | 0 | 56 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 467 | 0 | 0 | 0 | 0 | 0 | 467 | - |
| daily-telegraph | 432 | 0 | 0 | 0 | 0 | 0 | 432 | - |
| guardian-au | 711 | 5 | 5 | 311 | 395 | 0 | 0 | 2026-12-31T14:49:08Z to 2026-12-31T15:38:06Z |
| herald-sun | 494 | 0 | 0 | 0 | 0 | 0 | 494 | - |
| mercury | 322 | 0 | 0 | 0 | 0 | 0 | 322 | - |
| smh | 478 | 1 | 1 | 280 | 197 | 0 | 0 | 2026-12-31T16:00:00Z to 2026-12-31T16:00:00Z |
| the-age | 472 | 1 | 1 | 275 | 196 | 0 | 0 | 2026-12-31T16:00:00Z to 2026-12-31T16:00:00Z |
| the-australian | 586 | 0 | 0 | 0 | 0 | 0 | 586 | - |
| the-west-australian | 837 | 3 | 3 | 403 | 431 | 0 | 0 | 2026-12-31T15:59:00Z to 2026-12-31T16:01:00Z |
| **Total** | **5443** | **10** | **10** | **1354** | **1359** | **0** | **2720** | |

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
