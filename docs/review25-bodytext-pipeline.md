# Body text pipeline run summary

- Run at: 2026-12-31T19:03:23Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T19:03:23Z

## Counts

- Links seen: 5601
- Fetched: 9
- Would fetch: 9
- Already done: 1428
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2805
- Not attempted (time budget): 0
- Text kinds fetched: full=8, standfirst=1, none=0
- Day file text kinds: full=410, standfirst=67, none=1
- Results: ok=8, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 436 | 0 | 0 | 0 | 0 | 0 | 436 | - |
| afr | 142 | 1 | 1 | 60 | 81 | 0 | 0 | 2026-12-31T18:39:00Z to 2026-12-31T18:39:00Z |
| canberra-times | 93 | 5 | 5 | 29 | 59 | 0 | 0 | 2026-12-31T18:30:00Z to 2026-12-31T18:30:00Z |
| courier-mail | 478 | 0 | 0 | 0 | 0 | 0 | 478 | - |
| daily-telegraph | 446 | 0 | 0 | 0 | 0 | 0 | 446 | - |
| guardian-au | 715 | 2 | 2 | 318 | 395 | 0 | 0 | 2026-12-31T18:24:38Z to 2026-12-31T18:38:36Z |
| herald-sun | 515 | 0 | 0 | 0 | 0 | 0 | 515 | - |
| mercury | 330 | 0 | 0 | 0 | 0 | 0 | 330 | - |
| smh | 501 | 0 | 0 | 304 | 197 | 0 | 0 | - |
| the-age | 494 | 0 | 0 | 298 | 196 | 0 | 0 | - |
| the-australian | 600 | 0 | 0 | 0 | 0 | 0 | 600 | - |
| the-west-australian | 851 | 1 | 1 | 419 | 431 | 0 | 0 | 2026-12-31T19:01:46Z to 2026-12-31T19:01:46Z |
| **Total** | **5601** | **9** | **9** | **1428** | **1359** | **0** | **2805** | |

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
