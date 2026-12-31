# Review 25 evidence — round 16: pairwise splitter on the real gate path

Frozen truth: `docs/event-2b-anchor-pairs-truth.csv` sha256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (`docs/event-2b-anchor-pairs-truth.json` labels: 119 same_event / 30 wrong / 14 unclear). Frozen truth file unchanged by all three runs.

Flag: `BREADTH_EVENT2B_PAIRWISE_SPLIT`, default `off`. `collect.yml`, live behavior, `collector/review25_tie.py`, tie sidecar, pass marks, truth and guard limits are untouched. Hook is in `collector/event.py` `build_cards` after the existing tie step; module is `collector/review25_gate_pairwise.py`. The splitter only splits existing real cards into a direct clique (and body-split veto when set); it never joins base cards.

## Real gate numbers (exact from `python3 tools/event_2b_measure.py`)

| Run | Group recall /84 | Pair precision (true / total) | Wrong pairs | Link coverage /678 | Multi-outlet cards | Gate passed |
|---|---:|---:|---:|---:|---:|---|
| flag off (baseline) | 0.3333 (28 / 84) | 0.9304 (815 / 876) | 61 | 0.2994 (203 / 678) | 472 | False |
| clique split on | 0.2024 (17 / 84) | 0.9671 (382 / 395) | 13 | 0.2448 (166 / 678) | 120 | False |
| clique + body-split | 0.1786 (15 / 84) | 0.9712 (371 / 382) | 11 | 0.2419 (164 / 678) | 119 | False |

Note: the pair precision denominator shrinks from 876 to 395 and 382 because splitting removes cross-card pairs; baseline was 815/876. Gate still reports false for all three runs.

## What each variant improves and what it worsens (real gate)

- **Clique split on vs flag off**: improves pair precision from 0.9304 to 0.9671 (**+0.0367**, +3.67 pp; passes the 0.96 precision bar) and cuts wrong pairs from 61 to 13 (**-48**). Worsens group recall from 28/84 (0.3333) to 17/84 (0.2024): **-11 groups, -0.1309 (-13.09 pp, -39.3% relative)**. Worsens link coverage from 203/678 (0.2994) to 166/678 (0.2448): **-37 links, -0.0546 (-5.46 pp)**. Multi-outlet cards fall 472 to 120 (new gate failure) and cards rise 2197 to 2807.
- **Clique + body-split vs flag off**: improves pair precision from 0.9304 to 0.9712 (**+0.0408**, +4.08 pp; passes 0.96) and cuts wrong pairs from 61 to 11 (**-50**). Worsens group recall from 28/84 to 15/84 (0.1786): **-13 groups, -0.1547 (-15.47 pp)**. Worsens link coverage from 203/678 to 164/678 (0.2419): **-39 links, -0.0575 (-5.75 pp)**. Multi-outlet cards fall 472 to 119.
- **Clique + body-split vs clique alone**: precision +0.0041 (0.9671 to 0.9712, +0.41 pp), wrong pairs -2 (13 to 11), true pairs -11 (382 to 371, total -13); recall -2 groups (17/84 to 15/84, -0.0238 / -2.38 pp); link coverage -2 links (166/678 to 164/678, -0.0029 / -0.29 pp); multi-outlet cards -1 (120 to 119).

## Proxy numbers alongside the real gate

| Run | Frozen truth coverage /163 | Strict | Engine wrong pairs | Proxy engine recall | Real gate recall | Real gate precision | Real gate wrong pairs | Real gate link coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| flag off | 91/163 (0.5583) | 0.9560 | 838 | 43/81 | 0.3333 | 0.9304 | 61 | 0.2994 |
| clique split on | 41/163 (0.2515) | 0.9512 | 78 | 38/81 | 0.2024 | 0.9671 | 13 | 0.2448 |
| clique + body-split | 60/163 (0.3681) | 0.9667 | 167 | 37/81 | 0.1786 | 0.9712 | 11 | 0.2419 |

Proxy rows are the same-control rows from `docs/review25-evidence-round14.json` (`baseline`, `baseline_pairwise`, `baseline_pairwise_body_split`); the official baseline proxy is 838 wrong, while the fresh R14 baseline measurement was 858. The real gate and the proxy now move in the same direction on wrong pairs (838 -> 78 -> 167 proxy vs 61 -> 13 -> 11 real), but not on coverage/recall: body-split raises proxy coverage 41 -> 60 and engine wrong 78 -> 167 while real link coverage falls 166 -> 164 and recall falls 17 -> 15.

## Gate pair cache

The splitter pair cache lives at `/tmp/round16_gate_pair_cache.pkl` (local, not committed). It caches direct-pair test results keyed by article links plus record fields, and body-split pair results keyed by link pair; writes use an atomic replace. All three gate runs completed with exit 0. Gate logs: `/tmp/measure_r16_off.log`, `/tmp/measure_r16_clique.log`, `/tmp/measure_r16_body.log`. The cache avoids repeating the pair tests in this path; `event.py` still rebuilds cards per gate call, so the full gate was run detached to fit the time limit.

## Single number most blocking the gate and merge-rule cause

**Real-news audit group recall 0.3333 (28 / 84)** is the single most blocking number: the bar is >=0.95, which needs 80 / 84, so **52 groups are missing**. `collector/event.py` `group_records` (anchor mode) lets a record join only when it has groupable typed subject + action and `widened_compatible(rec, earliest_record)` grants direct identity proof; anchor mode forbids transitive chains and has no title/body fallback, so untyped or field-conflicting expected links stay single-outlet. Splitting cards cannot add links, and the splitter reduces recall further to 17/84 (clique) and 15/84 (body-split), lowers link coverage, and lowers multi-outlet cards below the 462 legacy bar.

## Tests (four named)

`tests/review25_round16_gate_pairwise.py`:

- `test_flag_off_reproduces_today_real_gate_numbers_exactly`
- `test_splitter_cannot_join_two_base_cards_through_middle_article`
- `test_frozen_truth_file_unchanged_by_all_three_runs`
- `test_flag_on_writes_same_card_fields_and_passes_card_gate`

All four pass (`REVIEW25_ROUND16_GATE_PAIRWISE_PASS 4 cases`).

