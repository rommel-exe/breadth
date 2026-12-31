# Body text pipeline run summary

- Run at: 2026-12-31T21:32:05Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2026-12-31.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-29T21:32:05Z

## Counts

- Links seen: 5687
- Fetched: 13
- Would fetch: 13
- Already done: 1459
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2856
- Not attempted (time budget): 0
- Text kinds fetched: full=7, standfirst=6, none=0
- Day file text kinds: full=434, standfirst=78, none=1
- Results: ok=7, paywall=6, standfirst=6, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 439 | 0 | 0 | 0 | 0 | 0 | 439 | - |
| afr | 145 | 0 | 0 | 64 | 81 | 0 | 0 | - |
| canberra-times | 94 | 0 | 0 | 35 | 59 | 0 | 0 | - |
| courier-mail | 488 | 0 | 0 | 0 | 0 | 0 | 488 | - |
| daily-telegraph | 453 | 0 | 0 | 0 | 0 | 0 | 453 | - |
| guardian-au | 725 | 0 | 0 | 330 | 395 | 0 | 0 | - |
| herald-sun | 530 | 0 | 0 | 0 | 0 | 0 | 530 | - |
| mercury | 335 | 0 | 0 | 0 | 0 | 0 | 335 | - |
| smh | 508 | 5 | 5 | 306 | 197 | 0 | 0 | 2026-12-31T21:17:05Z to 2026-12-31T21:29:09Z |
| the-age | 501 | 5 | 5 | 300 | 196 | 0 | 0 | 2026-12-31T21:17:05Z to 2026-12-31T21:29:09Z |
| the-australian | 611 | 0 | 0 | 0 | 0 | 0 | 611 | - |
| the-west-australian | 858 | 3 | 3 | 424 | 431 | 0 | 0 | 2026-12-31T21:05:03Z to 2026-12-31T21:11:58Z |
| **Total** | **5687** | **13** | **13** | **1459** | **1359** | **0** | **2856** | |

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
