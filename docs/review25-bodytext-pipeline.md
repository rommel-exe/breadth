# Body text pipeline run summary

- Run at: 2026-12-30T18:53:02Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-30.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-28T18:53:02Z

## Counts

- Links seen: 4567
- Fetched: 205
- Would fetch: 400
- Already done: 240
- Skipped by age: 1305
- Skipped by cap: 313
- Skipped blocked domain: 2309
- Not attempted (time budget): 195
- Text kinds fetched: full=166, standfirst=39, none=0
- Day file text kinds: full=361, standfirst=78, none=6
- Results: ok=166, paywall=39, standfirst=39, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 348 | 0 | 0 | 0 | 0 | 0 | 348 | - |
| afr | 118 | 13 | 19 | 8 | 78 | 13 | 0 | 2026-12-29T13:30:52Z to 2026-12-30T18:00:00Z |
| canberra-times | 78 | 9 | 15 | 0 | 59 | 4 | 0 | 2026-12-29T17:00:00Z to 2026-12-30T18:30:00Z |
| courier-mail | 394 | 0 | 0 | 0 | 0 | 0 | 394 | - |
| daily-telegraph | 372 | 0 | 0 | 0 | 0 | 0 | 372 | - |
| guardian-au | 589 | 24 | 95 | 62 | 391 | 41 | 0 | 2026-12-29T10:00:45Z to 2026-12-30T18:30:33Z |
| herald-sun | 430 | 0 | 0 | 0 | 0 | 0 | 430 | - |
| mercury | 273 | 0 | 0 | 0 | 0 | 0 | 273 | - |
| smh | 384 | 49 | 79 | 46 | 182 | 77 | 0 | 2026-12-29T10:00:00Z to 2026-12-30T18:30:00Z |
| the-age | 380 | 49 | 79 | 45 | 182 | 74 | 0 | 2026-12-29T09:28:13Z to 2026-12-30T18:30:00Z |
| the-australian | 492 | 0 | 0 | 0 | 0 | 0 | 492 | - |
| the-west-australian | 709 | 61 | 113 | 79 | 413 | 104 | 0 | 2026-12-29T09:40:36Z to 2026-12-30T18:02:00Z |
| **Total** | **4567** | **205** | **400** | **240** | **1305** | **313** | **2309** | |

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
