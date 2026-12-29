# Stage 2B event engine report

Status: new engine built beside the old engine. `BREADTH_EVENT_ENGINE` defaults to `legacy`, so the live site still uses the old engine. No flag was flipped, no new card was deployed and no old rule was deleted. Stage 2 is not done.

Live snapshot: `2026-12-29T06:34:35Z`, 1836 stories, 3068 articles.

## Coverage of full records (subject and action)

- Full records: 1279 / 3068 = 41.69% (target 40%).
- Without the 46 broad-place single records: 40.19%.
- Groupable records for merging: 351 / 3068 = 11.44% (conservative; requires a verbatim proof sentence and a non-ambiguous key).
- Cards: 190 total, 60 multi-outlet, 190 with chip, 16 with one agreed fact, 11 with two agreed facts.

Reason codes on records:

- `no_action_pattern`: 1193
- `proof_sentence_missing`: 700
- `action_cue_but_no_typed_subject`: 510
- `ok`: 351
- `match_opponent_missing`: 152
- `subject_type_rejected`: 66
- `broad_place_single`: 46
- `election_person_ambiguous`: 27
- `generic_subject_rejected`: 20
- `strike_target_missing`: 3

Reason codes on cards:

- `single_outlet_no_group`: 174
- `ok`: 16

## Hand-read proposed merges (100 pairs)

- Sample: 100 pairs from 100 proposed cross-outlet pairs; read both stored titles and summaries.
- Correct: 100 / 100 = 100.0% (target 95%).
- Merges on empty or generic keys: 0 (target 0).

| Action | Hand-read pairs | Correct | Precision | 2A labelled pairs | Recalled | Recall |
|---|---:|---:|---:|---:|---:|---:|
| accident_at_work | 0 | 0 | — | 0 | 0 | — |
| announcement | 4 | 4 | 100.0% | 397 | 18 | 4.5% |
| approval_licence | 0 | 0 | — | 6 | 3 | 50.0% |
| arrest | 3 | 3 | 100.0% | 60 | 3 | 5.0% |
| assault_attack | 0 | 0 | — | 6 | 0 | 0.0% |
| award | 0 | 0 | — | 0 | 0 | — |
| business_result | 0 | 0 | — | 21 | 0 | 0.0% |
| ceasefire | 5 | 5 | 100.0% | 35 | 3 | 8.6% |
| charge | 3 | 3 | 100.0% | 61 | 0 | 0.0% |
| closure | 8 | 8 | 100.0% | 127 | 10 | 7.9% |
| court_ruling | 0 | 0 | — | 97 | 0 | 0.0% |
| crash | 1 | 1 | 100.0% | 3 | 3 | 100.0% |
| cyber_breach | 7 | 7 | 100.0% | 29 | 6 | 20.7% |
| death | 19 | 19 | 100.0% | 1624 | 65 | 4.0% |
| election_vote | 0 | 0 | — | 22 | 0 | 0.0% |
| fire | 3 | 3 | 100.0% | 88 | 7 | 8.0% |
| injury | 2 | 2 | 100.0% | 78 | 8 | 10.3% |
| match_result | 2 | 2 | 100.0% | 978 | 11 | 1.1% |
| military_strike | 12 | 12 | 100.0% | 4775 | 165 | 3.5% |
| missing_person | 7 | 7 | 100.0% | 0 | 0 | — |
| outbreak | 0 | 0 | — | 0 | 0 | — |
| price_rate | 0 | 0 | — | 0 | 0 | — |
| protest | 1 | 1 | 100.0% | 9 | 0 | 0.0% |
| rescue | 1 | 1 | 100.0% | 20 | 0 | 0.0% |
| resignation_appointment | 6 | 6 | 100.0% | 251 | 3 | 1.2% |
| sentence | 3 | 3 | 100.0% | 14 | 1 | 7.1% |
| strike_dispute | 3 | 3 | 100.0% | 0 | 0 | — |
| transfer | 4 | 4 | 100.0% | 0 | 0 | — |
| weather_event | 6 | 6 | 100.0% | 152 | 6 | 4.0% |

## Actions the patterns cannot carry (no multi-outlet merge or no full record)

- `accident_at_work`: no multi-outlet merge; 5 full records, main reason action_cue_but_no_typed_subject
- `election_vote`: no multi-outlet merge; 30 full records, main reason election_person_ambiguous
- `award`: no multi-outlet merge; 8 full records, main reason proof_sentence_missing
- `recall`: no full record; main reason action_cue_but_no_typed_subject
- `court_ruling`: no multi-outlet merge; 34 full records, main reason proof_sentence_missing
- `assault_attack`: no multi-outlet merge; 30 full records, main reason proof_sentence_missing
- `approval_licence`: no multi-outlet merge; 14 full records, main reason proof_sentence_missing
- `business_result`: no multi-outlet merge; 12 full records, main reason action_cue_but_no_typed_subject
- `price_rate`: no multi-outlet merge; 3 full records, main reason action_cue_but_no_typed_subject

## 2A label sets side by side

- Own 2A labels (`tests/event_2a_labelled.json`): live 2026-12-29T06:04:36Z; group recall 0.9247; pair precision 0.9546.
- Independent audit (`docs/event-2a-audit.md`): BLOCKED: file not present on origin/main (HTTP 404) when this run was measured, so its 120-story sheet could not be read or reconciled. The audit figures reported by the user (11/80 multi-outlet cards with a wrong-event article; 14/120 stories with a same-event counterpart in another card) are noted but cannot be turned into per-story disagreements without the sheet.

## Still blocking 2C

- Flag not flipped; live cards still come from the old engine.
- Groupable full-record rate is conservative (proof sentence + unambiguous key needed).
- Actions with weak pattern reach are listed above.
- Audit reconciliation is blocked until `docs/event-2a-audit.md` is in the repo.
