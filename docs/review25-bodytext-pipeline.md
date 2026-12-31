# Body text pipeline run summary

- Run at: 2026-12-31T22:02:58Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T22:02:58Z

## Counts

- Links seen: 5698
- Fetched: 5
- Would fetch: 5
- Already done: 1472
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2862
- Not attempted (time budget): 0
- Text kinds fetched: full=3, standfirst=2, none=0
- Day file text kinds: full=437, standfirst=80, none=1
- Results: ok=3, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 441 | 0 | 0 | 0 | 0 | 0 | 441 | - |
| afr | 147 | 2 | 2 | 64 | 81 | 0 | 0 | 2026-12-31T21:44:44Z to 2026-12-31T22:00:00Z |
| canberra-times | 94 | 0 | 0 | 35 | 59 | 0 | 0 | - |
| courier-mail | 490 | 0 | 0 | 0 | 0 | 0 | 490 | - |
| daily-telegraph | 453 | 0 | 0 | 0 | 0 | 0 | 453 | - |
| guardian-au | 727 | 2 | 2 | 330 | 395 | 0 | 0 | 2026-12-31T20:53:04Z to 2026-12-31T21:28:55Z |
| herald-sun | 532 | 0 | 0 | 0 | 0 | 0 | 532 | - |
| mercury | 335 | 0 | 0 | 0 | 0 | 0 | 335 | - |
| smh | 508 | 0 | 0 | 311 | 197 | 0 | 0 | - |
| the-age | 501 | 0 | 0 | 305 | 196 | 0 | 0 | - |
| the-australian | 611 | 0 | 0 | 0 | 0 | 0 | 611 | - |
| the-west-australian | 859 | 1 | 1 | 427 | 431 | 0 | 0 | 2026-12-31T21:59:10Z to 2026-12-31T21:59:10Z |
| **Total** | **5698** | **5** | **5** | **1472** | **1359** | **0** | **2862** | |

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
