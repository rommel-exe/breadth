# Body text pipeline run summary

- Run at: 2027-01-02T03:02:17Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T03:02:17Z

## Counts

- Links seen: 6926
- Fetched: 8
- Would fetch: 8
- Already done: 2010
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3551
- Not attempted (time budget): 0
- Text kinds fetched: full=6, standfirst=2, none=0
- Day file text kinds: full=48, standfirst=11, none=0
- Results: ok=6, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 536 | 0 | 0 | 0 | 0 | 0 | 536 | - |
| afr | 160 | 0 | 0 | 79 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 597 | 0 | 0 | 0 | 0 | 0 | 597 | - |
| daily-telegraph | 555 | 0 | 0 | 0 | 0 | 0 | 555 | - |
| guardian-au | 847 | 1 | 1 | 453 | 393 | 0 | 0 | 2027-01-02T02:24:40Z to 2027-01-02T02:24:40Z |
| herald-sun | 666 | 0 | 0 | 0 | 0 | 0 | 666 | - |
| mercury | 412 | 0 | 0 | 0 | 0 | 0 | 412 | - |
| smh | 622 | 2 | 2 | 423 | 197 | 0 | 0 | 2027-01-02T02:45:20Z to 2027-01-02T02:54:02Z |
| the-age | 615 | 2 | 2 | 417 | 196 | 0 | 0 | 2027-01-02T02:45:20Z to 2027-01-02T02:54:02Z |
| the-australian | 785 | 0 | 0 | 0 | 0 | 0 | 785 | - |
| the-west-australian | 1021 | 3 | 3 | 587 | 431 | 0 | 0 | 2027-01-02T02:38:00Z to 2027-01-02T02:44:25Z |
| **Total** | **6926** | **8** | **8** | **2010** | **1357** | **0** | **3551** | |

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
