# Body text pipeline run summary

- Run at: 2027-01-01T01:32:34Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T01:32:34Z

## Counts

- Links seen: 5868
- Fetched: 9
- Would fetch: 9
- Already done: 1524
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2976
- Not attempted (time budget): 0
- Text kinds fetched: full=8, standfirst=1, none=0
- Day file text kinds: full=26, standfirst=5, none=1
- Results: ok=8, paywall=1, standfirst=1, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 458 | 0 | 0 | 0 | 0 | 0 | 458 | - |
| afr | 150 | 1 | 1 | 68 | 81 | 0 | 0 | 2027-01-01T01:04:46Z to 2027-01-01T01:04:46Z |
| canberra-times | 99 | 1 | 1 | 39 | 59 | 0 | 0 | 2027-01-01T01:30:00Z to 2027-01-01T01:30:00Z |
| courier-mail | 506 | 0 | 0 | 0 | 0 | 0 | 506 | - |
| daily-telegraph | 470 | 0 | 0 | 0 | 0 | 0 | 470 | - |
| guardian-au | 739 | 3 | 3 | 341 | 395 | 0 | 0 | 2026-12-31T14:00:52Z to 2027-01-01T01:10:10Z |
| herald-sun | 558 | 0 | 0 | 0 | 0 | 0 | 558 | - |
| mercury | 349 | 0 | 0 | 0 | 0 | 0 | 349 | - |
| smh | 520 | 1 | 1 | 322 | 197 | 0 | 0 | 2027-01-01T01:16:00Z to 2027-01-01T01:16:00Z |
| the-age | 513 | 1 | 1 | 316 | 196 | 0 | 0 | 2027-01-01T01:16:00Z to 2027-01-01T01:16:00Z |
| the-australian | 635 | 0 | 0 | 0 | 0 | 0 | 635 | - |
| the-west-australian | 871 | 2 | 2 | 438 | 431 | 0 | 0 | 2027-01-01T01:10:21Z to 2027-01-01T01:16:39Z |
| **Total** | **5868** | **9** | **9** | **1524** | **1359** | **0** | **2976** | |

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
