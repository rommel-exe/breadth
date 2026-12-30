# Review 25 body-text fetch

Branch `fetch/bodytext`, cut from `review25/combined` at `11e7320`.

## 1. What production does today

- `.github/workflows/collect.yml` runs `python collector/collect.py` every 30 minutes, then commits `docs/data/index.json`, `docs/data/stories`, `health.json` and `runs.json`.
- `collector/collect.py` requests the feed URLs (RSS, Bing News RSS, Google News decode pages). It does **not** fetch article pages to read article bodies.
- The only article-page requests in the live collector are:
  - `fetch_page_section()` for Canberra Times section metadata (`PAGE_SECTION_OUTLETS`).
  - `link_status()` for broken-link cleanup (reads 2 KB, checks 404/410).
  - Google News link decoding for News Corp feed links.
- `collector/full_text.py` is a separate Stage 2B module. It is not imported or called by `collect.py` or `collect.yml`, and it stores extracted fields only (numbers, day, places), never body text.
- The fixture and live `docs/data/index.json` shards store feed fields only. Body text is not there now.
- Body text belongs in a separate sidecar, not in `index.json` or the story shards, because page weight matters. This branch writes `docs/data/bodytext/YYYY-MM-DD.jsonl.gz`, keyed by URL. The live collector and merge rules are unchanged.

## 2. What was built

- `collector/bodytext.py`: fetcher and extractor.
  - Browser User-Agent, `Accept` and `Accept-Language` headers.
  - Per-host delay of at least 1 second, 10 second timeout, at most 2 retries for transient failures, one URL job per URL per run.
  - Extraction prefers `<article>` paragraphs, then known content classes, then the largest run of `<p>` tags, then JSON-LD `articleBody` when the page has no usable HTML paragraphs, then text inside article/content/main containers when there are no `<p>` tags.
  - Removes scripts, styles, nav, header/footer, share bars, related links and comments.
  - Keeps the first 8,000 characters and records `chars`.
  - Stores `status`, `http_status`, `final_url`, `content_type`, `fetched_at`, `chars`, `text`. Statuses are `ok`, `blocked_bot`, `paywall`, `empty`, `error`, `not_attempted`.
  - A page is `paywall` when the extracted body is short (< 1,200 characters) and a subscription string is present. It is stored as `paywall`, not `ok`. No text is stored for blocked, paywall or error records.
- `tools/fetch_bodytext.py`: CLI with `--limit N` (default off), `--max-seconds` (default 210), `--input`, `--out`. Default input is the live collected articles; default output is `docs/data/bodytext/YYYY-MM-DD.jsonl.gz`. Records are merged by URL.
- `tests/fetch_bodytext.py`: 8 offline cases with `tests/fixtures/bodytext_sample.html`.
- `tools/review25_route_test.py`: tests the three News Corp routes.
- `tools/review25_bodytext_measure.py`: applies fetched text to the 99 probe articles only and re-runs the existing extraction and card builder. No merge rule is changed.
- `docs/review25-bodytext-probe-list.json`: reconstructed list of the 99 articles in the 25 blocked groups.
  - The local probe branch commit `21d5504` and its files (`tools/storykey_text_probe.py`, `docs/review25-text-gap.md`) were not present in this workspace or on the remote. The remote `probe/storykey` is a different, older probe.
  - The list was rebuilt from the snapshot fixture using the stated counts. It matches all of them: 25 blocked groups, 99 articles, 58 News Corp articles across 21 groups, 29 with an existing `ok` fetch record, 17 headline-only.

## 3. News Corp routes tested

Five real News Corp URLs were tested in this order: normal browser header set, AMP URL form (`?amp`), then www/bare host toggle. No cache, no mirror, no headless browser.

| Outlet | Normal | AMP (`?amp`) | www/bare host toggle |
|---|---|---|---|
| courier-mail | 403 `blocked_bot` | 403 `blocked_bot` | 403 `blocked_bot` |
| herald-sun | 403 `blocked_bot` | 403 `blocked_bot` | 403 `blocked_bot` |
| daily-telegraph | 403 `blocked_bot` | 403 `blocked_bot` | 403 `blocked_bot` |
| advertiser | 403 `blocked_bot` | 403 `blocked_bot` | 403 `blocked_bot` |
| the-australian | 403 `blocked_bot` | 403 `blocked_bot` | 403 `blocked_bot` |

All 15 route requests returned HTTP 403. **No route worked.** Those News Corp outlets cannot be read this way from GitHub Actions with plain HTTP requests. The other 58 blocked articles were recorded as `blocked_bot` with no text.

## 4. Per-outlet read rate on the 99 probe articles

Command: `python3 tools/fetch_bodytext.py --input docs/review25-bodytext-probe-list.json --max-seconds 210`

| Outlet | Usable text (`ok`) | Total | Read rate | Failures |
|---|---:|---:|---:|---|
| the-west-australian | 22 | 22 | 1.000 | - |
| guardian-au | 5 | 5 | 1.000 | - |
| smh | 0 | 4 | 0.000 | 4 `empty` |
| the-age | 0 | 5 | 0.000 | 5 `empty` |
| afr | 0 | 5 | 0.000 | 5 `paywall` |
| the-australian | 0 | 12 | 0.000 | 12 `blocked_bot` |
| herald-sun | 0 | 12 | 0.000 | 12 `blocked_bot` |
| courier-mail | 0 | 10 | 0.000 | 10 `blocked_bot` |
| daily-telegraph | 0 | 9 | 0.000 | 9 `blocked_bot` |
| advertiser | 0 | 8 | 0.000 | 8 `blocked_bot` |
| mercury | 0 | 7 | 0.000 | 7 `blocked_bot` |

Totals: `ok=27`, `blocked_bot=58`, `paywall=5`, `empty=9`, `error=0`, `not_attempted=0`. The run took 43.6 seconds and 99 requests.

Notes:
- The 22 West Australian bodies came from the page's JSON-LD `articleBody` because the visible HTML was a subscription-page shell with no body `<p>` tags.
- The 9 `empty` records are SMH/The Age pages whose HTML served no extractable body text to this fetcher. No text was invented.
- The 5 AFR pages are short bodies with subscription strings and were recorded as `paywall`, not `ok`.
- The run wrote the sidecar to `docs/data/bodytext/2026-12-30.jsonl.gz` (99 rows, 39,886 bytes gzipped). It is generated output and is not committed to the branch.

## 5. Honest effect on grouping

Command: `python3 tools/review25_bodytext_measure.py`

Fetched body text was applied to the 27 usable records in the 99 probe articles only. The existing extractor and card builder were re-run, with no merge-rule change.

| Measure | Baseline | After body text |
|---|---:|---:|
| Merged recall /81 | 25/81 | 25/81 |
| Merged recall /68 | 23/68 | 23/68 |
| Wrong merged pairs | 24 | 24 |
| Unlabelled merged pairs | 569 | 579 |
| Cards | 453 | 452 |
| Confirmed precision | 0.9836 | 0.9836 |
| Card precision | 0.7726 | 0.7743 |
| Blocked groups with >= 2 action+subject records | 1/25 | 6/25 |

- **Merged recall did not move: 25/81 and 23/68, exactly the same before and after.**
- Wrong merged pairs stayed at 24. Confirmed precision stayed at 0.9836.
- Unlabelled merged pairs rose from 569 to 579, and cards fell from 453 to 452.
- Blocked groups with at least 2 records carrying an action and a subject rose from 1/25 to 6/25. The 6 are groups 3, 6, 21, 46, 72 and 73. Group 6 was already ready on the combined base; the 5 new groups are 3, 21, 46, 72 and 73.
- The measured gain is 5 blocked groups with usable extraction input. It did not improve merged recall on this fixture. The missing body text is still the blocker for the 58 News Corp articles and the 9 empty SMH/The Age pages.

## 6. Tests

Offline body-text tests: `python3 tests/fetch_bodytext.py` -> `FETCH_BODYTEXT_PASS 8/8`.

Existing tests run and their output is reported in the task reply:
`tests/review25_subject.py`, `tests/review13_card_gate.py`, `tests/review24_action_verbs.py`, `tests/review23_extraction.py`, `tests/review22_waterway_veto.py`, and `tools/event2b_review10_verify.py`.

## 7. Limits and decisions

- Could not read the local probe commit `21d5504` or its two files. The 99-article list was rebuilt from the fixture and matches every count in the brief.
- Could not read the 58 News Corp articles with any of the three routes.
- SMH and The Age returned 200 but no extractable body text with this HTML parser; they need a different extraction approach or are not usable this way.
- Body text is written only to the gzipped sidecar under `docs/data/bodytext/`, not into `index.json` or the story shards. The live `collect.yml` workflow is not changed here.
