# Review 25 evidence — round 17: any-member proof and headline fallback on the real gate

Frozen truth: `docs/event-2b-anchor-pairs-truth.csv` sha256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (`docs/event-2b-anchor-pairs-truth.json`: 119 same_event / 30 wrong / 14 unclear). Frozen truth unchanged. `collect.yml`, `collector/review25_tie.py`, tie sidecar, pass marks and guard limits are untouched. The splitter flag stays default `off`; no row is wired.

Flag: `BREADTH_EVENT2B_RECALL_MODE`, default `off`: `off`, `any_member`, `any_headline`, `any_headline_body`. Implementation is in `collector/event.py` `group_records` and `collector/review25_recall17.py`. Any-member joins when proof holds to any member already in the group. Headline fallback handles a record with a missing typed subject or action: it takes the proper noun from the headline and the action class from the headline verb, requires the same day and blocks place, person or action contradiction. Body text is an optional extra signal only; it is never required.

## Real gate numbers (exact from `python3 tools/event_2b_measure.py`)

| Run | Group recall /84 | Pair precision (true / total) | Wrong pairs | Link coverage /678 | Multi-outlet cards | Purity | Gate passed |
|---|---:|---:|---:|---:|---:|---:|---|
| flag off (control) | 0.3333 (28 / 84) | 0.9304 (815 / 876) | 61 | 0.2994 (203 / 678) | 472 | 0.7805 | False |
| any-member proof | 0.3095 (26 / 84) | 0.9417 (1034 / 1098) | 64 | 0.2832 (192 / 678) | 451 | 0.7430 | False |
| any-member + headline fallback | 0.3214 (27 / 84) | 0.9432 (1063 / 1127) | 64 | 0.2817 (191 / 678) | 456 | 0.7129 | False |
| any-member + headline + body | 0.3214 (27 / 84) | 0.8966 (1067 / 1190) | 123 | 0.2478 (168 / 678) | 470 | 0.6323 | False |

Pair precision denominator changes from 876 because any-member adds cross-card pairs (1098, 1127, 1190). Gate still false for all four runs; failure lists are in the JSON.

## Requirement 1: any-member proof alone

- Recovers **0 of the 56** missing baseline groups. It loses previously recalled groups **#27 and #49** (recall 28 -> 26).
- Adds **3 new wrong pairs** in the 411-pair audit (wrong pairs 61 -> 64, removed 0). The three new wrong pairs all join one The West Australian Boxing Day Test article to three other cricket articles.

## Requirement 2: headline fallback

- Any-member + headline fallback reaches **1 of the 56** missing groups: **#68**. It loses the same #27 and #49 from any-member, so total recall is 27/84 versus control 28/84.
- Headline fallback itself adds **0 new wrong pairs** beyond any-member (wrong stays 64; true pairs 1034 -> 1063, total 1098 -> 1127).
- Body mode reaches the **same 1 group (#68)** and adds no further recovered group; its extra body signal is loose, adding wrong pairs (64 -> 123) and lowering purity to 0.6323 (fails legacy purity 0.6904). Body is never required for the headline rule.

## Requirement 4: no row wired; closest row and blocker

No row passes all bars, so nothing is wired. Control `off` is closest overall: it passes 2 of 6 gate checks (article purity 0.7805 >= legacy 0.6904; multi-outlet cards 472 >= legacy 462) and fails 4. Each fallback row passes only 1 of 6 checks and fails 5. The closest fallback row is `any_headline` (multi-outlet 456 < 462, recall, precision, wrong pairs, coverage).

**Single number blocking the closest row (`off`): real-news audit group recall 0.3333 (28 / 84); needs >= 0.95 = 80 / 84, so 52 groups are missing.** For the closest fallback row (`any_headline`), the blocker is recall 0.3214 (27 / 84; 53 groups missing).

## Requirement 5: 56 missing groups and unreachable kinds

`any_member` reaches 0/56; `any_headline` and `any_headline_body` each reach 1/56 (#68), and lose #27/#49. The 55 missing groups still unreachable after headline fallback split by kind:

| Kind | Count |
|---|---:|
| All links typed but split across cards (fallback not applicable) | 9 |
| No headline proper noun or headline verb for a needed link | 20 |
| Needed link on a different day (same-day rule blocks) | 4 |
| Place or person contradiction blocks | 1 |
| Action-class contradiction blocks | 1 |
| Headline identity available for some links, but another link cannot join | 20 |

Examples: cross-day #3, #6, #7, #59; contradiction #12; action class #29; all links typed #11, #13, #24, #40, #45, #48, #62, #64, #84. Counts are over the baseline 56 missing groups; #68 is removed from the 21 headline-identity candidates (21 -> 20).

## Four named tests

`tests/review25_round17_recall.py`:

- `test_proof_to_non_earliest_member_keeps_same_group_when_only_proof`
- `test_contradictory_place_or_person_still_blocks_headline_fallback`
- `test_body_text_is_never_needed_to_reach_a_group`
- `test_splitter_default_stays_off_and_gate_numbers_with_it_off_are_unchanged`

All four pass (`REVIEW25_ROUND17_RECALL_PASS 4 cases`). Reports: `docs/review25-evidence-round17.md|json`.

