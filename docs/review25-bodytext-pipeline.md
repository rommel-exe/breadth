# Body text pipeline run summary

- Run at: 2026-12-31T22:32:27Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T22:32:27Z

## Counts

- Links seen: 5724
- Fetched: 4
- Would fetch: 4
- Already done: 1477
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2884
- Not attempted (time budget): 0
- Text kinds fetched: full=4, standfirst=0, none=0
- Day file text kinds: full=441, standfirst=80, none=1
- Results: ok=4, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 449 | 0 | 0 | 0 | 0 | 0 | 449 | - |
| afr | 147 | 0 | 0 | 66 | 81 | 0 | 0 | - |
| canberra-times | 94 | 0 | 0 | 35 | 59 | 0 | 0 | - |
| courier-mail | 493 | 0 | 0 | 0 | 0 | 0 | 493 | - |
| daily-telegraph | 456 | 0 | 0 | 0 | 0 | 0 | 456 | - |
| guardian-au | 727 | 0 | 0 | 332 | 395 | 0 | 0 | - |
| herald-sun | 534 | 0 | 0 | 0 | 0 | 0 | 534 | - |
| mercury | 337 | 0 | 0 | 0 | 0 | 0 | 337 | - |
| smh | 510 | 2 | 2 | 311 | 197 | 0 | 0 | 2026-12-31T22:30:00Z to 2026-12-31T22:30:00Z |
| the-age | 503 | 2 | 2 | 305 | 196 | 0 | 0 | 2026-12-31T22:30:00Z to 2026-12-31T22:30:00Z |
| the-australian | 615 | 0 | 0 | 0 | 0 | 0 | 615 | - |
| the-west-australian | 859 | 0 | 0 | 428 | 431 | 0 | 0 | - |
| **Total** | **5724** | **4** | **4** | **1477** | **1359** | **0** | **2884** | |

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
