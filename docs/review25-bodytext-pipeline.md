# Body text pipeline run summary

- Run at: 2027-01-01T02:02:58Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-01.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-30T02:02:58Z

## Counts

- Links seen: 5898
- Fetched: 11
- Would fetch: 11
- Already done: 1533
- Skipped by age: 1359
- Skipped by cap: 0
- Skipped blocked domain: 2995
- Not attempted (time budget): 0
- Text kinds fetched: full=7, standfirst=4, none=0
- Day file text kinds: full=33, standfirst=9, none=1
- Results: ok=7, paywall=4, standfirst=4, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 462 | 0 | 0 | 0 | 0 | 0 | 462 | - |
| afr | 152 | 2 | 2 | 69 | 81 | 0 | 0 | 2027-01-01T01:36:25Z to 2027-01-01T01:55:45Z |
| canberra-times | 99 | 0 | 0 | 40 | 59 | 0 | 0 | - |
| courier-mail | 509 | 0 | 0 | 0 | 0 | 0 | 509 | - |
| daily-telegraph | 473 | 0 | 0 | 0 | 0 | 0 | 473 | - |
| guardian-au | 741 | 2 | 2 | 344 | 395 | 0 | 0 | 2026-12-31T15:02:37Z to 2026-12-31T16:00:01Z |
| herald-sun | 562 | 0 | 0 | 0 | 0 | 0 | 562 | - |
| mercury | 352 | 0 | 0 | 0 | 0 | 0 | 352 | - |
| smh | 521 | 1 | 1 | 323 | 197 | 0 | 0 | 2027-01-01T01:56:52Z to 2027-01-01T01:56:52Z |
| the-age | 514 | 1 | 1 | 317 | 196 | 0 | 0 | 2027-01-01T01:56:52Z to 2027-01-01T01:56:52Z |
| the-australian | 637 | 0 | 0 | 0 | 0 | 0 | 637 | - |
| the-west-australian | 876 | 5 | 5 | 440 | 431 | 0 | 0 | 2027-01-01T01:38:57Z to 2027-01-01T01:54:47Z |
| **Total** | **5898** | **11** | **11** | **1533** | **1359** | **0** | **2995** | |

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
