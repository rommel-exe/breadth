# Review 25 evidence — round 18: group-level formation on the real gate

Frozen truth: `docs/event-2b-anchor-pairs-truth.csv` sha256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (119 same_event / 30 wrong / 14 unclear). Unchanged. `collect.yml`, `collector/review25_tie.py`, tie sidecar, pass marks, card gate, guard limits and live path untouched. New flag `BREADTH_EVENT2B_GROUP_MODE`, default `off`; splitter flag remains default `off` on its own; no row is wired.

## 1. Regression cause (report only; no special-case fix)

Any-member widening lost #27 and #49 because the frozen tie pass rejected its whole run, not because of a new pairwise proof edge on those groups:

- In `off`, card `ev_79f0a6c4d608` (AFL star feared missing after boat horror in Murray River) has 22 links and 6 `the-west-australian` records. In `any_member`, widening joins more `the-west-australian` records into `ev_0307fd968f2d` (same event), giving 36 links and 10 `the-west-australian` records.
- `review25_tie.merge_cards_with_tie` ends with the hard guard `if enforce_guard and (wrong_new > 0 or max_comp > 40 or max_outlet > 8): return cards`. `max_outlet` is computed over all components, not only the accepted tie pairs. Here `wrong_new=0`, `max_comp=36 <= 40`, but `max_outlet=10 > 8`. The tie pass therefore returns the original cards and drops all 22 accepted tie joins.
- Group #27: the-australian `Extremely hot: Deadly Christmas fire razes Brazil retirement home` (card `ev_6c5cf6ba71a2`, link `.../video/ba1b9f2758589d2b90cffdb50aa5b427`) stops joining the-west `Christmas Day retirement home fire kills 14 in Brazil` (card `ev_7868698d8896`, `.../c-23342993`). Under `off` the tie pass applied this pair as `ev_2920588a919a`.
- Group #49: the-west `Tobacco crackdown busts hundreds of black market stores` (card `ev_8347fa16ef24`, `.../c-23345585`) stops joining herald-sun `Massive Victoria Police crackdown shuts 211 black market tobacco stores` (card `ev_a2fdeba19f04`). Under `off` the tie pass applied this pair as `ev_8e3521a428f9`.
- Both stopped joins fail under the tie guard check `max_outlet > 8`, triggered by the unrelated any-member AFL card; the tie rule/sidecar stays untouched.

## 2. Group-level formation and four real gate runs

Implementation: `collector/review25_group18.py`, hooked from `collector/event.py` `group_records` only when `BREADTH_EVENT2B_GROUP_MODE=on`. Union-find over eligible records sharing same day / event window and one of: headline identity (proper noun + action class), typed subject+action pair, or a shared named entity in the headline. Each component is kept only with >=2 outlets, no place conflict, no person conflict, no action-class conflict (existing compatibility table), and no digest/non-event member. Kept components then run the round 16 pairwise clique split internally (splitter flag still defaults `off` on its own); splitter flag `clique` produces the same split pass. Failed components stay single cards. With Round 17 headline fallback (`BREADTH_EVENT2B_RECALL_MODE=any_headline`) on, records with valid headline fallback also enter candidate components.

Exact numbers from `python3 tools/event_2b_measure.py` (logs `/tmp/measure_r18_*.log`). Engine wrong pairs are `review25_anchor_sweep.fast_score` `wrongCorrected` on `docs/event-2b-pair-truth-frozen-2026-12-31.json`.

| Run | Recall /84 | Pair precision (true / total) | Wrong pairs | Coverage /678 | Multi-outlet cards | Gate | Engine wrong pairs |
|---|---:|---:|---:|---:|---:|---|---:|
| a: off | 0.3333 (28 / 84) | 0.9304 (815 / 876) | 61 | 0.2994 (203 / 678) | 472 | false | 4 |
| b: group mode on | 0.1905 (16 / 84) | 0.9695 (254 / 262) | 8 | 0.2950 (200 / 678) | 491 | false | 0 |
| c: group mode + clique split | 0.1071 (9 / 84) | 1.0000 (126 / 126) | 0 | 0.2286 (155 / 678) | 136 | false | 0 |
| d: group mode + round17 headline fallback | 0.1905 (16 / 84) | 0.9689 (249 / 257) | 8 | 0.2920 (198 / 678) | 491 | false | 0 |

All four rows have gate false. Control `a_off` reproduces baseline exactly. Row `b_group` cuts wrong pairs and passes precision, purity and multi-outlet, but recall falls to 16/84. Row `c_group_clique` reaches precision 1.0000 and wrong 0, but multi-outlet falls to 136 < 462, recall 9/84 and coverage 0.2286. Row `d_group_headline` matches `b_group` recall 16/84 and wrong 8, with slightly lower coverage 198/678, precision 0.9689 and purity 0.9587.

Closest row: **`b_group` (group mode on)** passes 3 of 6 gate checks (precision 0.9695 >= 0.96, multi-outlet 491 >= 462, purity 0.9606 >= legacy 0.6904) and fails 3: real-news group recall 0.1905 (16 / 84) < 0.95 (needs 80 / 84), full audit wrong pairs 8 != 0, and link coverage 0.295 (200 / 678) < 0.6. `c_group_clique` also fails 3 checks, blocked by multi-outlet 136 < 462 plus recall and coverage; `d_group_headline` fails the same three checks as `b_group`.

## 3. Four named tests

`tests/review25_round18_groups.py`:
- `test_group_never_keeps_one_outlet`
- `test_place_contradiction_splits_a_group`
- `test_clique_split_still_runs_inside_group_mode`
- `test_group_mode_off_equals_today_output_on_fixture`

All four pass (`REVIEW25_ROUND18_GROUPS_PASS 4 cases`). Reports: `docs/review25-evidence-round18.md|json`.
