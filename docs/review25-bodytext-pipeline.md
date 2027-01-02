# Body text pipeline run summary

- Run at: 2027-01-02T03:32:08Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T03:32:08Z

## Counts

- Links seen: 6961
- Fetched: 16
- Would fetch: 16
- Already done: 2018
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3570
- Not attempted (time budget): 0
- Text kinds fetched: full=10, standfirst=6, none=0
- Day file text kinds: full=58, standfirst=17, none=0
- Results: ok=10, paywall=6, standfirst=6, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 537 | 0 | 0 | 0 | 0 | 0 | 537 | - |
| afr | 160 | 0 | 0 | 79 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 603 | 0 | 0 | 0 | 0 | 0 | 603 | - |
| daily-telegraph | 556 | 0 | 0 | 0 | 0 | 0 | 556 | - |
| guardian-au | 848 | 1 | 1 | 454 | 393 | 0 | 0 | 2027-01-02T00:30:16Z to 2027-01-02T00:30:16Z |
| herald-sun | 673 | 0 | 0 | 0 | 0 | 0 | 673 | - |
| mercury | 414 | 0 | 0 | 0 | 0 | 0 | 414 | - |
| smh | 627 | 5 | 5 | 425 | 197 | 0 | 0 | 2027-01-02T03:14:31Z to 2027-01-02T03:29:36Z |
| the-age | 620 | 5 | 5 | 419 | 196 | 0 | 0 | 2027-01-02T03:14:31Z to 2027-01-02T03:29:36Z |
| the-australian | 787 | 0 | 0 | 0 | 0 | 0 | 787 | - |
| the-west-australian | 1026 | 5 | 5 | 590 | 431 | 0 | 0 | 2027-01-02T03:03:45Z to 2027-01-02T03:31:20Z |
| **Total** | **6961** | **16** | **16** | **2018** | **1357** | **0** | **3570** | |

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
