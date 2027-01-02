# Body text pipeline run summary

- Run at: 2027-01-02T08:04:26Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T08:04:26Z

## Counts

- Links seen: 7179
- Fetched: 17
- Would fetch: 17
- Already done: 2101
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3704
- Not attempted (time budget): 0
- Text kinds fetched: full=7, standfirst=10, none=0
- Day file text kinds: full=124, standfirst=41, none=0
- Results: ok=7, paywall=10, standfirst=10, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 554 | 0 | 0 | 0 | 0 | 0 | 554 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 620 | 0 | 0 | 0 | 0 | 0 | 620 | - |
| daily-telegraph | 583 | 0 | 0 | 0 | 0 | 0 | 583 | - |
| guardian-au | 864 | 2 | 2 | 469 | 393 | 0 | 0 | 2027-01-02T06:00:40Z to 2027-01-02T07:00:43Z |
| herald-sun | 697 | 0 | 0 | 0 | 0 | 0 | 697 | - |
| mercury | 423 | 0 | 0 | 0 | 0 | 0 | 423 | - |
| smh | 644 | 7 | 7 | 440 | 197 | 0 | 0 | 2027-01-02T07:36:11Z to 2027-01-02T08:00:33Z |
| the-age | 636 | 7 | 7 | 433 | 196 | 0 | 0 | 2027-01-02T07:36:11Z to 2027-01-02T08:00:33Z |
| the-australian | 827 | 0 | 0 | 0 | 0 | 0 | 827 | - |
| the-west-australian | 1058 | 1 | 1 | 626 | 431 | 0 | 0 | 2027-01-02T07:50:01Z to 2027-01-02T07:50:01Z |
| **Total** | **7179** | **17** | **17** | **2101** | **1357** | **0** | **3704** | |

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
