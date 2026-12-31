# Body text pipeline run summary

- Run at: 2026-12-31T00:35:52Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T00:35:52Z

## Counts

- Links seen: 4802
- Fetched: 22
- Would fetch: 22
- Already done: 997
- Skipped by age: 1369
- Skipped by cap: 0
- Skipped blocked domain: 2414
- Not attempted (time budget): 0
- Text kinds fetched: full=21, standfirst=1, none=0
- Day file text kinds: full=55, standfirst=4, none=0
- Results: ok=21, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 365 | 0 | 0 | 0 | 0 | 0 | 365 | - |
| afr | 124 | 1 | 1 | 42 | 81 | 0 | 0 | 2026-12-31T00:15:22Z to 2026-12-31T00:15:22Z |
| canberra-times | 82 | 3 | 3 | 20 | 59 | 0 | 0 | 2026-12-31T00:00:00Z to 2026-12-31T00:30:00Z |
| courier-mail | 410 | 0 | 0 | 0 | 0 | 0 | 410 | - |
| daily-telegraph | 389 | 0 | 0 | 0 | 0 | 0 | 389 | - |
| guardian-au | 621 | 2 | 2 | 221 | 398 | 0 | 0 | 2026-12-30T22:30:00Z to 2026-12-31T00:00:35Z |
| herald-sun | 448 | 0 | 0 | 0 | 0 | 0 | 448 | - |
| mercury | 292 | 0 | 0 | 0 | 0 | 0 | 292 | - |
| smh | 412 | 7 | 7 | 205 | 200 | 0 | 0 | 2026-12-31T00:00:00Z to 2026-12-31T00:30:00Z |
| the-age | 408 | 7 | 7 | 201 | 200 | 0 | 0 | 2026-12-31T00:00:00Z to 2026-12-31T00:30:00Z |
| the-australian | 510 | 0 | 0 | 0 | 0 | 0 | 510 | - |
| the-west-australian | 741 | 2 | 2 | 308 | 431 | 0 | 0 | 2026-12-31T00:13:57Z to 2026-12-31T00:17:59Z |
| **Total** | **4802** | **22** | **22** | **997** | **1369** | **0** | **2414** | |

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
