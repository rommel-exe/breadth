# Stage 2B event engine report

Status: new engine built beside the old engine. `BREADTH_EVENT_ENGINE` defaults to `legacy`, so the live site still uses the old engine. No flag was flipped, no new card was deployed and no old rule was deleted. Stage 2 is not done.

**WARNING (top line): event2b is worse than legacy on cards with an agreed fact on this snapshot: event2b 60 vs legacy 66.**

Live snapshot: `2026-12-29T06:34:35Z`, 1836 legacy stories, 3068 articles.

## Card-level output: legacy live vs event2b (same snapshot)

| Metric | Legacy live (old engine) | Event2b (new engine) | Event2b minus legacy |
|---|---:|---:|---:|
| Cards | 1836 | 658 | -1178 |
| Cards with 2+ outlets | 437 | 145 | -292 |
| Cards with 1+ agreed fact | 66 | 60 | -6 |
| Cards with 2+ agreed facts | 29 | 47 | +18 |
| Articles on a 2+ outlet card | 1604 | 596 | -1008 |

Legacy quality counters for reference: cleanMultiOutletCards=120, genuineMultiOutletStories=120. Legacy cards with 1+ agreed fact use `agreements`; event2b uses agreed facts from slots shared by 2+ owner groups. This snapshot is live data, not edited by this run.

## Supporting record-level counts (not the floor)

- Full records (subject and action): 1402 / 3068 = 45.70%; without broad-place singles: 44.04%.
- Groupable records: 1150 / 3068 = 37.48% (merge on record equality; proof is display only).
- Records with no verbatim proof sentence (kept and marked proof_missing): 921.
- Cards: 658 total, 145 multi-outlet, 60 across 2+ owner groups, 627 with chip, 60 with one agreed fact, 47 with two, 492 with at least one proof_missing outlet.

Reason codes on records:

- `no_action_pattern`: 1199
- `ok`: 1150
- `action_cue_but_no_typed_subject`: 389
- `match_opponent_missing`: 151
- `subject_type_rejected`: 61
- `broad_place_single`: 51
- `election_person_ambiguous`: 28
- `role_subject_needs_place`: 19
- `generic_subject_rejected`: 17
- `strike_target_missing`: 3

Reason codes on cards:

- `single_outlet_no_group`: 598
- `ok`: 59
- `subject_not_in_headline_or_lead`: 1

## Full-text fetch (five allowed outlets only)

- Fetcher: `collector/full_text.py`; allowlist Guardian Australia, Canberra Times, The West Australian, The Age, SMH; six News Corp domains hard-blocked and never requested; robots.txt checked; >=1 request/second; browser User-Agent; Retry-After honoured; stop on 403/429; no paywall bypass; extracted number/day fields only, never body/HTML; request and wall caps.
- Latest measurement: `docs/event-2b-fulltext-measure.md` (40 articles, 8 per allowed outlet, all fetched ok). Report there gives before/after number/day coverage. Card grouping does not change because full text supplies only extracted number/day fields, not a subject or action.

## Hand-read proposed merges (100 pairs)

- Sample: 100 pairs from 100 proposed cross-outlet pairs; read both stored titles and summaries.
- Correct: 100 / 100 = 100.0% (target 95%).
- Merges on empty or generic keys: 0 (target 0).

| Action | Hand-read pairs | Correct | Precision | 2A labelled pairs | Recalled | Recall |
|---|---:|---:|---:|---:|---:|---:|
| accident_at_work | 0 | 0 | — | 0 | 0 | — |
| announcement | 4 | 4 | 100.0% | 397 | 59 | 14.9% |
| approval_licence | 0 | 0 | — | 6 | 3 | 50.0% |
| arrest | 3 | 3 | 100.0% | 60 | 3 | 5.0% |
| assault_attack | 0 | 0 | — | 6 | 6 | 100.0% |
| award | 0 | 0 | — | 0 | 0 | — |
| business_result | 0 | 0 | — | 21 | 3 | 14.3% |
| ceasefire | 5 | 5 | 100.0% | 35 | 35 | 100.0% |
| charge | 3 | 3 | 100.0% | 61 | 2 | 3.3% |
| closure | 8 | 8 | 100.0% | 127 | 18 | 14.2% |
| court_ruling | 0 | 0 | — | 97 | 3 | 3.1% |
| crash | 1 | 1 | 100.0% | 3 | 3 | 100.0% |
| cyber_breach | 7 | 7 | 100.0% | 29 | 12 | 41.4% |
| death | 19 | 19 | 100.0% | 1624 | 311 | 19.1% |
| election_vote | 0 | 0 | — | 22 | 0 | 0.0% |
| fire | 3 | 3 | 100.0% | 88 | 23 | 26.1% |
| injury | 2 | 2 | 100.0% | 78 | 25 | 32.0% |
| match_result | 2 | 2 | 100.0% | 978 | 59 | 6.0% |
| military_strike | 12 | 12 | 100.0% | 4775 | 1399 | 29.3% |
| missing_person | 7 | 7 | 100.0% | 0 | 0 | — |
| outbreak | 0 | 0 | — | 0 | 0 | — |
| price_rate | 0 | 0 | — | 0 | 0 | — |
| protest | 1 | 1 | 100.0% | 9 | 2 | 22.2% |
| recall | 0 | 0 | — | 0 | 0 | — |
| rescue | 1 | 1 | 100.0% | 20 | 0 | 0.0% |
| resignation_appointment | 6 | 6 | 100.0% | 251 | 73 | 29.1% |
| sentence | 3 | 3 | 100.0% | 14 | 2 | 14.3% |
| strike_dispute | 3 | 3 | 100.0% | 0 | 0 | — |
| transfer | 4 | 4 | 100.0% | 0 | 0 | — |
| weather_event | 6 | 6 | 100.0% | 152 | 20 | 13.2% |

## Actions the patterns cannot carry (no multi-outlet merge or no full record)

- `accident_at_work`: no multi-outlet merge; 7 full records, main reason ok
- `election_vote`: no multi-outlet merge; 30 full records, main reason election_person_ambiguous
- `recall`: no multi-outlet merge; 2 full records, main reason ok
- `price_rate`: no multi-outlet merge; 6 full records, main reason action_cue_but_no_typed_subject

## 2A label sets side by side

- Own 2A labels (`tests/event_2a_labelled.json`): live 2026-12-29T06:04:36Z; group recall 0.9247; pair precision 0.9546.
- Independent audit (`docs/event-2a-audit.md`): present; reconciled in `docs/event-2a-reconciliation.md`. 9 disagreements (7 purity, 2 split-list omissions). Corrected on the 120 audit stories: pair precision 0.9633, group recall 0.8684, article purity 0.9675.

## Still blocking 2C

- Flag not flipped; live cards still come from the old engine.
- Card-level recall is still below legacy on cards with an agreed fact and on multi-outlet cards; report does not hide it.
- Actions with weak pattern reach are listed above.
- Full-text day from article metadata mostly matches the feed published day; it does not add a new event day on the sample.
