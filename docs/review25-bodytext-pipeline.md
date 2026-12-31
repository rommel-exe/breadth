# Body text pipeline run summary

- Run at: 2026-12-31T17:03:23Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T17:03:23Z

## Counts

- Links seen: 5458
- Fetched: 8
- Would fetch: 8
- Already done: 1365
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2726
- Not attempted (time budget): 0
- Text kinds fetched: full=8, standfirst=0, none=0
- Day file text kinds: full=351, standfirst=62, none=1
- Results: ok=8, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 421 | 0 | 0 | 0 | 0 | 0 | 421 | - |
| afr | 137 | 0 | 0 | 56 | 81 | 0 | 0 | - |
| canberra-times | 88 | 0 | 0 | 29 | 59 | 0 | 0 | - |
| courier-mail | 467 | 0 | 0 | 0 | 0 | 0 | 467 | - |
| daily-telegraph | 434 | 0 | 0 | 0 | 0 | 0 | 434 | - |
| guardian-au | 711 | 0 | 0 | 316 | 395 | 0 | 0 | - |
| herald-sun | 496 | 0 | 0 | 0 | 0 | 0 | 496 | - |
| mercury | 321 | 0 | 0 | 0 | 0 | 0 | 321 | - |
| smh | 479 | 1 | 1 | 281 | 197 | 0 | 0 | 2026-12-31T16:35:19Z to 2026-12-31T16:35:19Z |
| the-age | 473 | 1 | 1 | 276 | 196 | 0 | 0 | 2026-12-31T16:35:19Z to 2026-12-31T16:35:19Z |
| the-australian | 587 | 0 | 0 | 0 | 0 | 0 | 587 | - |
| the-west-australian | 844 | 6 | 6 | 407 | 431 | 0 | 0 | 2026-12-31T16:31:25Z to 2026-12-31T16:45:37Z |
| **Total** | **5458** | **8** | **8** | **1365** | **1359** | **0** | **2726** | |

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
