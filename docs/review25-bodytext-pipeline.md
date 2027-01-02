# Body text pipeline run summary

- Run at: 2027-01-02T11:33:27Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T11:33:27Z

## Counts

- Links seen: 7306
- Fetched: 6
- Would fetch: 6
- Already done: 2183
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3760
- Not attempted (time budget): 0
- Text kinds fetched: full=4, standfirst=0, none=2
- Day file text kinds: full=175, standfirst=53, none=8
- Results: ok=4, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 560 | 0 | 0 | 0 | 0 | 0 | 560 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 633 | 0 | 0 | 0 | 0 | 0 | 633 | - |
| daily-telegraph | 594 | 0 | 0 | 0 | 0 | 0 | 594 | - |
| guardian-au | 873 | 0 | 0 | 480 | 393 | 0 | 0 | - |
| herald-sun | 706 | 0 | 0 | 0 | 0 | 0 | 706 | - |
| mercury | 427 | 0 | 0 | 0 | 0 | 0 | 427 | - |
| smh | 659 | 1 | 1 | 461 | 197 | 0 | 0 | 2027-01-02T11:11:57Z to 2027-01-02T11:11:57Z |
| the-age | 652 | 1 | 1 | 455 | 196 | 0 | 0 | 2027-01-02T11:11:57Z to 2027-01-02T11:11:57Z |
| the-australian | 840 | 0 | 0 | 0 | 0 | 0 | 840 | - |
| the-west-australian | 1089 | 4 | 4 | 654 | 431 | 0 | 0 | 2027-01-02T11:05:53Z to 2027-01-02T11:21:59Z |
| **Total** | **7306** | **6** | **6** | **2183** | **1357** | **0** | **3760** | |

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
