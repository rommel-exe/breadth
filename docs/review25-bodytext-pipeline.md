# Body text pipeline run summary

- Run at: 2027-01-01T20:32:41Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T20:32:41Z

## Counts

- Links seen: 6684
- Fetched: 1
- Would fetch: 1
- Already done: 1905
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3421
- Not attempted (time budget): 0
- Text kinds fetched: full=1, standfirst=0, none=0
- Day file text kinds: full=351, standfirst=54, none=8
- Results: ok=1, paywall=0, standfirst=0, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 520 | 0 | 0 | 0 | 0 | 0 | 520 | - |
| afr | 158 | 0 | 0 | 77 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 573 | 0 | 0 | 0 | 0 | 0 | 573 | - |
| daily-telegraph | 538 | 0 | 0 | 0 | 0 | 0 | 538 | - |
| guardian-au | 814 | 1 | 1 | 420 | 393 | 0 | 0 | 2027-01-01T17:06:44Z to 2027-01-01T17:06:44Z |
| herald-sun | 645 | 0 | 0 | 0 | 0 | 0 | 645 | - |
| mercury | 398 | 0 | 0 | 0 | 0 | 0 | 398 | - |
| smh | 598 | 0 | 0 | 401 | 197 | 0 | 0 | - |
| the-age | 591 | 0 | 0 | 395 | 196 | 0 | 0 | - |
| the-australian | 747 | 0 | 0 | 0 | 0 | 0 | 747 | - |
| the-west-australian | 992 | 0 | 0 | 561 | 431 | 0 | 0 | - |
| **Total** | **6684** | **1** | **1** | **1905** | **1357** | **0** | **3421** | |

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
