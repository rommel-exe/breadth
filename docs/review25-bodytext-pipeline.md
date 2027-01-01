# Body text pipeline run summary

- Run at: 2027-01-01T03:32:44Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T03:32:44Z

## Counts

- Links seen: 6001
- Fetched: 9
- Would fetch: 9
- Already done: 1569
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 3064
- Not attempted (time budget): 0
- Text kinds fetched: full=9, standfirst=0, none=0
- Day file text kinds: full=69, standfirst=9, none=1
- Results: ok=9, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 469 | 0 | 0 | 0 | 0 | 0 | 469 | - |
| afr | 152 | 0 | 0 | 71 | 81 | 0 | 0 | - |
| canberra-times | 100 | 0 | 0 | 41 | 59 | 0 | 0 | - |
| courier-mail | 523 | 0 | 0 | 0 | 0 | 0 | 523 | - |
| daily-telegraph | 482 | 0 | 0 | 0 | 0 | 0 | 482 | - |
| guardian-au | 746 | 2 | 2 | 349 | 395 | 0 | 0 | 2027-01-01T03:16:31Z to 2027-01-01T03:16:35Z |
| herald-sun | 577 | 0 | 0 | 0 | 0 | 0 | 577 | - |
| mercury | 362 | 0 | 0 | 0 | 0 | 0 | 362 | - |
| smh | 530 | 2 | 2 | 331 | 197 | 0 | 0 | 2027-01-01T03:07:46Z to 2027-01-01T03:17:12Z |
| the-age | 523 | 2 | 2 | 325 | 196 | 0 | 0 | 2027-01-01T03:07:46Z to 2027-01-01T03:17:12Z |
| the-australian | 651 | 0 | 0 | 0 | 0 | 0 | 651 | - |
| the-west-australian | 886 | 3 | 3 | 452 | 431 | 0 | 0 | 2027-01-01T01:22:11Z to 2027-01-01T03:10:02Z |
| **Total** | **6001** | **9** | **9** | **1569** | **1359** | **0** | **3064** | |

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
