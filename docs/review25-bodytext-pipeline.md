# Body text pipeline run summary

- Run at: 2027-01-01T21:31:57Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T21:31:57Z

## Counts

- Links seen: 6718
- Fetched: 6
- Would fetch: 6
- Already done: 1921
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3434
- Not attempted (time budget): 0
- Text kinds fetched: full=4, standfirst=2, none=0
- Day file text kinds: full=358, standfirst=68, none=8
- Results: ok=4, paywall=2, standfirst=2, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 521 | 0 | 0 | 0 | 0 | 0 | 521 | - |
| afr | 158 | 0 | 0 | 77 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 574 | 0 | 0 | 0 | 0 | 0 | 574 | - |
| daily-telegraph | 540 | 0 | 0 | 0 | 0 | 0 | 540 | - |
| guardian-au | 816 | 2 | 2 | 421 | 393 | 0 | 0 | 2027-01-01T19:55:31Z to 2027-01-01T20:35:00Z |
| herald-sun | 648 | 0 | 0 | 0 | 0 | 0 | 648 | - |
| mercury | 400 | 0 | 0 | 0 | 0 | 0 | 400 | - |
| smh | 605 | 1 | 1 | 407 | 197 | 0 | 0 | 2027-01-01T21:17:33Z to 2027-01-01T21:17:33Z |
| the-age | 598 | 1 | 1 | 401 | 196 | 0 | 0 | 2027-01-01T21:17:33Z to 2027-01-01T21:17:33Z |
| the-australian | 751 | 0 | 0 | 0 | 0 | 0 | 751 | - |
| the-west-australian | 997 | 2 | 2 | 564 | 431 | 0 | 0 | 2027-01-01T21:05:00Z to 2027-01-01T21:12:16Z |
| **Total** | **6718** | **6** | **6** | **1921** | **1357** | **0** | **3434** | |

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
