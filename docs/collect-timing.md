# Collect run timings

Measured 31 December 2026. Times are wall-clock seconds.

## Real workflow runs (GitHub Actions jobs API)

The Actions log download needs a token (HTTP 403 without one), so per-step
times come from the run jobs endpoint. The `Collect new headlines and update
feed health` step includes feeds, broken-link cleanup, grouping and the body
text fetch (before this fix).

| Run start (UTC) | Collect step | Commit step | Full job |
|---|---:|---:|---:|
| 2026-12-31 00:00 | 487 s | 3 s | 502 s |
| 2026-12-31 00:35 | 355 s | 3 s | 369 s |
| 2026-12-31 02:00 | 461 s | 3 s | 475 s |
| 2026-12-31 03:30 | 508 s | 2 s | 522 s |
| 2026-12-31 05:00 | 375 s | 3 s | 387 s |

`runs.json` records `duration` before the body text step. It equals the
collect step minus body text. Example: 2026-12-31 05:00 run recorded 344.88 s
against a 375 s collect step, so body text took about 30 s in that run.

## Per-stage timings (instrumented local run, same code and data)

Run on a copy of `docs/data` with 4,984 stored articles. It added 73 new
articles (5,052 total), removed 4 broken links and fetched 48 body-text links.

| Stage | Seconds | Share |
|---|---:|---:|
| Primary feed fetch (12 feeds) + Google fallback (6 feeds) | ~7 | 1.4% |
| Load index and repair saved articles | ~1 | 0.2% |
| Broken-link cleanup (4,974 checks + 60 s retry wait) | 143.5 | 28.7% |
| Grouping and writing index + shards | 308.5 | 61.6% |
| Body text pipeline (48 links) | 35.7 | 7.1% |
| Other (health, run history, checks) | ~4 | 0.8% |
| **Total** | **500.5** | |

## What costs the time

1. **Grouping and writing `index.json` + shards: about 62% (308.5 s here,
   about 55% of the 05:00 CI step after subtracting body text).** Every run
   regroups all stored articles from scratch through `_safe_group_articles`
   and the round 25-30 story passes. Round 8 measured 7.47 s for 1,375
   articles; at about 5,000 articles plus the later round passes it is the
   dominant cost.
2. **Broken-link cleanup: about 29% (143.5 s).** Every run checks every saved
   link older than 2 hours (4,974 checks) with 16 workers, then sleeps 60 s
   when any link returns 404 or 410.
3. **Body text: about 7% in a normal run (35.7 s for 48 links).** It is
   capped at 180 s (400 links), so a high-news run can take 3 minutes.
4. **Feeds: about 1-2% (7 s).** The 12 RSS fetches took about 2.1 s and the
   four Google fallback decodes that ran before a 429 stop took about 4 s.
   The worst case is bounded by three waves of the 40 s Google budget.

The earlier estimate (feeds 5 min, merge 1 min, body text 3 min) does not
match the data. Feeds are fast. Grouping, not feeds, is the dominant cost.

## Fix and effect

The body text fetch moved out of the collect step into its own workflow step
that runs after the story commit. The collect step sets
`BREADTH_DEFER_BODYTEXT=1`, and `bodytext_pipeline.run_pipeline` returns at
once under that flag. The story commit no longer waits for body text,
and a timeout or crash during body text can no longer lose the stored
articles.

| | Before | After |
|---|---|---|
| Story commit happens | After body text (up to 180 s later) | Before body text |
| Timeout during body text | Loses all new stories and health | Stories and health already pushed; body text is retried next run |
| Collect step, CI 05:00 run | 375 s | about 345 s (body text removed) |
| Body text wall time | Inside collect step | Separate steps, 180 s cap |
| Body text loss risk | Whole run lost | Only that run's sidecar rows |

## What is still slow

- Grouping all stored articles each run (about 55-62% of the collect step).
- Broken-link cleanup over all saved links (about 29%).
- Body text worst case: 180 s when the run selects the 400-link cap.
