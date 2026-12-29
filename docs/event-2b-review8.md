# Stage 2B review 8

Snapshot: `2026-12-29T07:32:30Z`. One combined fixture for all numbers and tools: `fixtures/event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz`.

## Measured numbers (one snapshot)

| Metric | Value |
|---|---|
| Full 411-pair audit precision | 1.0 (237 / 411) |
| Wrong pairs (full audit) | 0 |
| Recall on fixed 84-group file | 0.2143 (18 / 84) |
| Link coverage | 0.2212 |
| Gate | FAIL |

Gate failures: multi-outlet cards 119 < legacy 462; real-news audit group recall on fixed 84-group file 0.2143 (18 / 84) < 0.95 (legacy 0.8721); fixed 84-group recall 18/84 < 40/84; link coverage 0.2212 < 0.6

## Gate trend (reviews 5, 6, 7)

| Review | Full pair precision | Correct / total | Wrong pairs | Recall fixed 84 | Link coverage | Multi-outlet cards | Purity | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 5 | 0.9724 | 953 / 980 | 27 | 16/86 (0.186, fixed-84 not yet defined) | n/a | 138 | 0.7223 | fail |
| 6 | 0.8871 | 338 / 381 | 43 | 22/84 (0.2619) | 0.2271 | 148 | 0.7542 | fail |
| 7 | 0.8005 | 329 / 411 | 82 | 17/84 (0.2024) | 0.1844 | 112 | 0.7448 | fail |

## Review-7 over-merge evidence

See `docs/event-2b-review7-overmerge.md`: all 9 cards, 82 wrong pairs, anchor/member records, route, field/token and confirmation. The Altona-to-Murray join was `unnamed_region_value` on `region:melbourne` + `victim_role:man` for Altona and `region:murray_river` + `victim_role:man` for the Murray River records against the Adrian Blanksby anchor.

## Review-8 hard-veto fixtures (9 cards, expected no merge)

| Card | Review-7 wrong pairs | Veto type | Reason | Fixture |
|---|---:|---|---|---|
| `ev_d6008179c0b7` | 42 | `victim_identity` | `victim_identity_veto:place_day_only:altona` | `tests/event_2b_review8_overmerge_fixtures.json` |
| `ev_73df64472543` | 16 | `locality` | `locality_veto:myalup,rockingham_vs_bentley` | `tests/event_2b_review8_overmerge_fixtures.json` |
| `ev_4e2447cba0bb` | 8 | `locality` | `locality_veto:rockingham_vs_centurion` | `tests/event_2b_review8_overmerge_fixtures.json` |
| `ev_0c775f4356d2` | 5 | `no_shared_rare_entity` | `no_shared_rare_entity` | `tests/event_2b_review8_overmerge_fixtures.json` |
| `ev_508e1f43b4e8` | 3 | `event_kind` | `event_kind_veto:military_strike_vs_ceasefire` | `tests/event_2b_review8_overmerge_fixtures.json` |
| `ev_95c007ae253b` | 3 | `event_kind` | `event_kind_veto:protest_vs_military_strike` | `tests/event_2b_review8_overmerge_fixtures.json` |
| `ev_0ab92db7fc79` | 2 | `no_shared_rare_entity` | `no_shared_rare_entity` | `tests/event_2b_review8_overmerge_fixtures.json` |
| `ev_400286cfffbe` | 2 | `victim_count` | `victim_count_veto:2_vs_1` | `tests/event_2b_review8_overmerge_fixtures.json` |
| `ev_8008d8b0a363` | 1 | `no_shared_rare_entity` | `no_shared_rare_entity` | `tests/event_2b_review8_overmerge_fixtures.json` |

Hard vetoes on every path: differing named locality (`locality_veto`), differing victim count (`victim_count_veto`), differing or unspecified victim type (`victim_type_veto`), place+day victim identity with no specific typed value (`victim_identity_veto`), military_strike vs ceasefire/protest (`event_kind_veto`); generic nouns never count as identity. One test per rule is in `tests/event_2b_test.py`.

## Subject probe (40 headlines, zero wrong)

Total 40, wrong 0; committed at `docs/event-2b-review8-subject-probe.json`. Includes Wall St, Cooma and Forrest Highway.

| Headline | Expected subject | Actual subject | Type | Match |
|---|---|---|---|---|
| Wall St drops on China bill jitters, Cuba strikes | Wall St | Wall St | organisation | yes |
| Cooma, NSW: Murder charge laid after elderly man’s body found in chest freezer | Cooma | Cooma | place | yes |
| Forrest Highway crash: Teen driver airlifted to Royal Perth Hospital after ute rolls in Myalup, | Myalup | Myalup | place | yes |
| How Channel Nine broke the news of Shane Warne and Glenn McGrath's Test retirements | Shane Warne | Shane Warne | person | yes |
| Weather report for Bendigo | Bendigo | Bendigo | place | yes |
| Weather report for Bayside | Bayside | Bayside | place | yes |
| Croatia detour lands T20 world record holder BBL deal | BBL | BBL | organisation | yes |
| Jarman Impey: AFL star’s emotional interview about dad’s death resurfaces after Murray River bo | Jarman Impey | Jarman Impey | person | yes |
| Lions beat Giants, roar into NFC North title contention | Lions | Lions | team | yes |
| Rockingham man arrested after horror attack on mother and child in public bathroom of Warnbro C | Rockingham | Rockingham | place | yes |
| Police investigate after teenage car passenger suffers serious head injuries during rock attack | Bentley | Bentley | place | yes |
| Here’s a radical thought. Why not take NextDC’s suitors at their word? | NextDC | NextDC | organisation | yes |
| Flat Boxing Day sales an ominous sign, says Gerry Harvey | Gerry Harvey | Gerry Harvey | person | yes |
| Bondi terror attack ruling prompts NSW push to overhaul child crime victim payments | Bondi | Bondi | place | yes |
| Trump claims ‘we’re not finished’ after Cuba strikes; UN security council to hold emergency tal | Trump | Trump | person | yes |
| Australian gas buyers face new geopolitical risk after Cuba strikes | Cuba | Cuba | country | yes |
| Launceston’s BeerFest doubles in size despite Boags axe | Launceston | Launceston | place | yes |
| Man charged after allegedly lighting six bushfires in Tasmania during total fire ban | Tasmania | Tasmania | place | yes |
| Port fans at Alberton react to Jarman Impey’s tragic death | Jarman Impey | Jarman Impey | person | yes |
| Teen hospitalised with serious injuries after rock thrown through car window in Bentley, Perth | Bentley | Bentley | place | yes |
| The eight countries where Trump has ordered military strikes this year | Trump | Trump | person | yes |
| Albanese calls for de-escalation as DFAT issues Cuba travel ban | Albanese | Albanese | person | yes |
| Footy fans devastated as ex-Port star Jarman Impey’s body found | Jarman Impey | Jarman Impey | person | yes |
| Jarman Impey: AFL star’s body found in tragic end to police search following boat accident on M | Jarman Impey | Jarman Impey | person | yes |
| Body found in search for Jarman Impey | Jarman Impey | Jarman Impey | person | yes |
| NextDC rejects Goodman, Digital Realty control push; Albanese urges de-escalation on Cuba; Trum | Trump’s Havana | Trump’s Havana | person | yes |
| Who is Jarman Impey: Everything to know about the Hawthorn AFL player feared dead in the Murray | Jarman Impey | Jarman Impey | person | yes |
| Videos show Jarman Impey enjoying Murray River before boat crash | Murray River | Murray River | place | yes |
| Jarman Impey missing: Speedboat videos Hawthorn AFL star shared days before Murray River boatin | Jarman Impey | Jarman Impey | person | yes |
| Jarman Impey: Hawthorn and AFL confirm Hawks star as missing man after boat accident | Jarman Impey | Jarman Impey | person | yes |
| Grave fears for Hawk Impey who is missing after boat crash on Murray River | Impey | Impey | person | yes |
| Trump defiant as protests against Cuba strike grow | Trump | Trump | person | yes |
| 'We're not finished': Trump says after strike on Cuba | Trump | Trump | person | yes |
| Former QLD police commissioner’s son lands Adelaide Strikers deal after breaking cricket world  | Former QLD police | Former QLD police | organisation | yes |
| Trump threatens mores strikes against Cuba | Trump | Trump | person | yes |
| Three in hospital and man believed to be AFL star missing after boat capsizes | AFL | AFL | organisation | yes |
| Trump’s war on Cuba is impulsive, ill-conceived and disastrous | Moira Donegan | Trump | Trump | person | yes |
| Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | Jarman Impey | Jarman Impey | organisation | yes |
| The Guardian view on Trump and Cuba: this president is normalising rogue state behaviour | Edit | Trump | Trump | person | yes |
| Brazil leads leftwing Latin America in denouncing Trump’s Cuba attack | Trump | Trump | person | yes |

## Other review-8 tables

- Folded `no_shared_rare_entity` correct pairs and named field: `docs/event-2b-review8-blocked-no-shared.md`.
- Piece-gate per-pair decisions: `docs/event-2b-review8-piece-gate.md`.
- Side-by-side records for #17, #28, #38, #42, #49: `docs/event-2b-review8-records-groups.md`.
- Trend data: `docs/event-2b-gate-trend.json`; gate table in `docs/event-2b-report.md`.

