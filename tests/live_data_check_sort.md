# Sort of every check in `.github/workflows/tests.yml`

Rule: a check that reads only code, fixtures, frozen files or synthetic input is a **code/fixture check**.
A check that reads live `docs/data/` or the deployed site output is a **live-data check**.

## 1. Code and fixture checks: blocking job `adversarial-checks` (red line)

This job runs on every branch and every pull request. Any failure blocks. It prints numbers on every run and never compares to the live-data baseline.

| Check | What it reads | Why it is code/fixture |
|---|---|---|
| `tests/adversarial_check.py` | Code, fixtures, and saved `docs/data/` only as the site input | Asserts structural site, collector and workflow contracts against whatever data is saved; it does not grade news-quality numbers. |
| `tests/adversarial_check_2.py` | Code, fixtures, and saved `docs/data/` only as the site input | Same structural contract suite; all assertions are invariant or dynamic against the saved corpus. Its health CLI test now uses a temp fresh index and fixed time, so stale live data cannot fail it. |
| `tests/fetch_bodytext.py` | Body-text code and local fixtures | Offline fetch/sidecar logic check. |
| `tests/bodytext_sidecar.py` | Body-text code and local fixtures | Offline sidecar logic check. |
| `tests/nine_bodytext.py` | Body-text code and local fixtures | Offline parser logic check. |
| `tests/bodytext_pipeline_test.py` | Body-text code, temp data dir, fixture outlets | Uses a temp data dir; no live collection output. |
| `tests/round29_no_id_tables.py` | Collector source code | Static source scan for story-id fact tables. |
| `tests/event_2b_test.py` | Event engine code and unit fixtures | Offline engine tests. |
| `tools/event_2b_measure.py --fetch --write-report --check` | Frozen `fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz` | Frozen snapshot gate; `--fetch` is kept for old callers and still loads the frozen fixture. |
| `tests/event_2b_fulltext_test.py` | Full-text fetcher code and fixtures | Offline rules and News Corp block test. |
| `tests/data_budget_growth.py` | Synthetic data budget inputs | Synthetic growth calculation. |
| `tests/event_2a_reconcile_test.py` | Frozen audit files | Offline reconciliation check. |
| `tests/round46_health_freshness.py` | Health code and temporary fixture data | Offline freshness logic test. |
| `tests/event_2b_fixture_stability.py` | Frozen fixture and engine code | Offline fixture stability check. |

Setup steps in this job (`checkout`, `setup-python`) are not checks.

## 2. Live-data checks: job `live-data-checks`

This job runs on every push, prints every check with its numbers, writes the same table to `GITHUB_STEP_SUMMARY`, and compares numbers to `tests/live_data_baseline.json`.
It fails only when a number is worse than the recorded baseline. It never fails just because new news moved a number within the baseline.

Two checks are hard failures and ignore the baseline:

- `tests/round29_empty_cards.py`: a card with no facts at all.
- `tests/round26_fact_support_truth.py`: a card whose facts have no source.

| Check | Reads |
|---|---|
| `tests/round24_empty_cards_check.py` | Live `docs/data/` |
| `tests/round24_fact_distinctness.py` | Live `docs/data/` |
| `tests/round24_headline_backing.py` | Live `docs/data/` |
| `tests/round24_section_check.py` | Live `docs/data/` |
| `tests/round25_no_data_rewind.py` | Live `docs/data/` and frozen rewind record |
| `tests/round25_progression_check.py` | Live `docs/data/` |
| `tests/round25_section_check.py` | Live `docs/data/` |
| `tests/round25_text_lint.py` | Live `docs/data/` |
| `tests/round25_zero_fact_state.py` | Live `docs/data/` |
| `tests/round26_duplicate_event_check.py` | Live `docs/data/` |
| `tests/round26_fact_support_truth.py` | Live `docs/data/` (hard failure) |
| `tests/round27_empty_snippet_support.py` | Live `docs/data/` |
| `tests/round27_fact_shape.py` | Live `docs/data/` |
| `tests/round27_snippet_topic.py` | Live `docs/data/` |
| `tests/round28_fact_originality.py` | Live `docs/data/` |
| `tests/round28_copy_support.py` | Live `docs/data/` |
| `tests/round28_section_majority.py` | Live `docs/data/` |
| `tests/round29_holdout_facts.py` | Live `docs/data/` |
| `tests/round29_report_coverage.py` | Live `docs/data/` |
| `tests/round29_empty_cards.py` | Live `docs/data/` (hard failure) |
| `tests/round30_fact_grammar.py` | Live `docs/data/` and grammar fixtures |
| `tests/round30_live_rewind.py` | Live `docs/data/` and deployed site |
| `tests/round35_stability.py` | Live `docs/data/` |
| `tests/round36_verbatim_lines.py` | Live `docs/data/` |
| `tests/round37_shared_lines.py` | Live `docs/data/` |
| `tests/round43_agreement_elements.py --deployed-url ...` | Deployed site data and DOM |
| `tests/round44_cross_outlet_merge.py --deployed-url ...` | Deployed site data |
| `tests/round45_agreement_fixes.py --deployed-url ...` | Deployed site data |
| `tests/round45_holdout_independent.py --deployed-url ...` | Deployed site data |
| `tests/round45_merge_candidates.py --deployed-url ...` | Deployed site data |

Setup steps in this job (`checkout`, `setup-python`, `setup-node`, Playwright install) are not checks.

## Runtime

`tools/live_data_checks.py` runs all live-data checks in table order. It prints each command's full output, extracts numeric metrics, compares directional metrics to `tests/live_data_baseline.json`, and writes the run-page summary.
The baseline file has a top-level `_comment` that records where it came from.
