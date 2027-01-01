# Body text pipeline run summary

- Run at: 2027-01-01T21:02:28Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T21:02:28Z

## Counts

- Links seen: 6706
- Fetched: 15
- Would fetch: 15
- Already done: 1906
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3428
- Not attempted (time budget): 0
- Text kinds fetched: full=3, standfirst=12, none=0
- Day file text kinds: full=354, standfirst=66, none=8
- Results: ok=3, paywall=12, standfirst=12, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 521 | 0 | 0 | 0 | 0 | 0 | 521 | - |
| afr | 158 | 0 | 0 | 77 | 81 | 0 | 0 | - |
| canberra-times | 110 | 0 | 0 | 51 | 59 | 0 | 0 | - |
| courier-mail | 573 | 0 | 0 | 0 | 0 | 0 | 573 | - |
| daily-telegraph | 539 | 0 | 0 | 0 | 0 | 0 | 539 | - |
| guardian-au | 814 | 0 | 0 | 421 | 393 | 0 | 0 | - |
| herald-sun | 647 | 0 | 0 | 0 | 0 | 0 | 647 | - |
| mercury | 399 | 0 | 0 | 0 | 0 | 0 | 399 | - |
| smh | 604 | 6 | 6 | 401 | 197 | 0 | 0 | 2027-01-01T20:46:00Z to 2027-01-01T21:01:06Z |
| the-age | 597 | 6 | 6 | 395 | 196 | 0 | 0 | 2027-01-01T20:46:00Z to 2027-01-01T21:01:06Z |
| the-australian | 749 | 0 | 0 | 0 | 0 | 0 | 749 | - |
| the-west-australian | 995 | 3 | 3 | 561 | 431 | 0 | 0 | 2027-01-01T20:36:11Z to 2027-01-01T21:00:00Z |
| **Total** | **6706** | **15** | **15** | **1906** | **1357** | **0** | **3428** | |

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
