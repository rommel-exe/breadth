# Body text pipeline run summary

- Run at: 2027-01-01T11:03:32Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T11:03:32Z

## Counts

- Links seen: 6369
- Fetched: 9
- Would fetch: 9
- Already done: 1754
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3249
- Not attempted (time budget): 0
- Text kinds fetched: full=3, standfirst=6, none=0
- Day file text kinds: full=213, standfirst=50, none=7
- Results: ok=3, paywall=6, standfirst=6, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 495 | 0 | 0 | 0 | 0 | 0 | 495 | - |
| afr | 155 | 0 | 0 | 74 | 81 | 0 | 0 | - |
| canberra-times | 103 | 0 | 0 | 44 | 59 | 0 | 0 | - |
| courier-mail | 555 | 0 | 0 | 0 | 0 | 0 | 555 | - |
| daily-telegraph | 506 | 0 | 0 | 0 | 0 | 0 | 506 | - |
| guardian-au | 778 | 0 | 0 | 385 | 393 | 0 | 0 | - |
| herald-sun | 606 | 0 | 0 | 0 | 0 | 0 | 606 | - |
| mercury | 378 | 0 | 0 | 0 | 0 | 0 | 378 | - |
| smh | 567 | 3 | 3 | 367 | 197 | 0 | 0 | 2027-01-01T10:33:17Z to 2027-01-01T10:52:10Z |
| the-age | 559 | 3 | 3 | 360 | 196 | 0 | 0 | 2027-01-01T10:33:17Z to 2027-01-01T10:52:10Z |
| the-australian | 709 | 0 | 0 | 0 | 0 | 0 | 709 | - |
| the-west-australian | 958 | 3 | 3 | 524 | 431 | 0 | 0 | 2027-01-01T10:33:00Z to 2027-01-01T10:52:33Z |
| **Total** | **6369** | **9** | **9** | **1754** | **1357** | **0** | **3249** | |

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
