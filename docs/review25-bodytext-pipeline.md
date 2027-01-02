# Body text pipeline run summary

- Run at: 2027-01-02T07:33:00Z
- Mode: collect
- Backfill mode: no
- UTC day file: docs/data/bodytext/2027-01-02.jsonl.gz
- Max links per run: 400
- Max age hours: 48
- Age cutoff: 2026-12-31T07:33:00Z

## Counts

- Links seen: 7150
- Fetched: 14
- Would fetch: 14
- Already done: 2087
- Skipped by age: 1357
- Skipped by cap: 0
- Skipped blocked domain: 3692
- Not attempted (time budget): 0
- Text kinds fetched: full=10, standfirst=4, none=0
- Day file text kinds: full=117, standfirst=31, none=0
- Results: ok=10, paywall=4, standfirst=4, no_article=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 552 | 0 | 0 | 0 | 0 | 0 | 552 | - |
| afr | 162 | 0 | 0 | 81 | 81 | 0 | 0 | - |
| canberra-times | 111 | 0 | 0 | 52 | 59 | 0 | 0 | - |
| courier-mail | 618 | 0 | 0 | 0 | 0 | 0 | 618 | - |
| daily-telegraph | 579 | 0 | 0 | 0 | 0 | 0 | 579 | - |
| guardian-au | 862 | 3 | 3 | 466 | 393 | 0 | 0 | 2027-01-02T06:00:43Z to 2027-01-02T07:00:43Z |
| herald-sun | 695 | 0 | 0 | 0 | 0 | 0 | 695 | - |
| mercury | 422 | 0 | 0 | 0 | 0 | 0 | 422 | - |
| smh | 637 | 4 | 4 | 436 | 197 | 0 | 0 | 2027-01-02T07:14:25Z to 2027-01-02T07:30:22Z |
| the-age | 629 | 3 | 3 | 430 | 196 | 0 | 0 | 2027-01-02T07:14:25Z to 2027-01-02T07:30:22Z |
| the-australian | 826 | 0 | 0 | 0 | 0 | 0 | 826 | - |
| the-west-australian | 1057 | 4 | 4 | 622 | 431 | 0 | 0 | 2027-01-02T07:03:28Z to 2027-01-02T07:30:14Z |
| **Total** | **7150** | **14** | **14** | **2087** | **1357** | **0** | **3692** | |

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
