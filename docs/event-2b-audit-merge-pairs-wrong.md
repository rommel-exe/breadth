# Event2b on the 67 wrong audit merge pairs

Snapshot: 2026-12-29T07:32:30Z. Rows from `docs/event-2b-audit-merge-pairs.json` and appendix.

| Row | Fault | event2b action | event2b reason code | anchor article | shared entity (count/N) | confirmation | action veto | stage veto | piece A/B |
|---:|---|---|---|---|---|---|---|---|---|
| 30 | Opinion/analysis | blocked | `piece_type_gate:live_blog_vs_straight_news` | guardian-au: Why has the US attacked Cuba, and what might happen next? | country:mexico (10/20) | none: | allowed | allowed | live_blog/straight_news |
| 31 | Opinion/analysis | blocked | `piece_type_gate:opinion_vs_straight_news` | guardian-au: US strikes on Cuba are yet another test for Australia’s relations with | : (0/20) | place:cuba | allowed | allowed | opinion/straight_news |
| 32 | Live blog | blocked | `piece_type_gate:live_blog_vs_straight_news` | herald-sun: World news live blog: US strikes Cuban military and naval base | : (0/20) | place:cuba | allowed | allowed | live_blog/straight_news |
| 33 | Live blog | blocked | `piece_type_gate:live_blog_vs_straight_news` | herald-sun: World news live blog: US strikes Cuban military and naval base | : (0/20) | none: | allowed | allowed | live_blog/straight_news |
| 34 | Opinion/analysis | blocked | `piece_type_gate:analysis_vs_opinion` | smh: What we know about the US strikes on Cuba | country:mexico (10/20) | place:cuba | allowed | allowed | analysis/opinion |
| 37 | Stage/update | split | `no_shared_rare_entity` | the-age: Australians in Cuba deliver message of condemnation | : (0/20) | day:2026-12-29 | allowed | allowed | straight_news/straight_news |
| 45 | Opinion/analysis | merged | `merged_by_identity` | smh: What we know about the US strikes on Cuba | country:mexico (10/20) | day:2026-12-29..2026-12-28 | allowed | allowed | analysis/analysis |
| 46 | Opinion/analysis | blocked | `piece_type_gate:straight_news_vs_analysis` | the-australian: ‘Sad truth’: US strike brings four centuries of Spanish rule in Cuba b | : (0/20) | place:cuba | allowed | allowed | straight_news/analysis |
| 47 | Opinion/analysis | blocked | `piece_type_gate:straight_news_vs_analysis` | the-australian: Seen and heard in wake of US strikes on Cuba | : (0/20) | place:cuba | allowed | allowed | straight_news/analysis |
| 48 | Different event | blocked | `piece_type_gate:analysis_vs_straight_news` | smh: What we know about the US strikes on Cuba | : (0/20) | day:2026-12-29 | allowed | allowed | analysis/straight_news |
| 49 | Stage/update | blocked | `piece_type_gate:analysis_vs_straight_news` | smh: What we know about the US strikes on Cuba | : (0/20) | day:2026-12-29 | allowed | allowed | analysis/straight_news |
| 50 | Opinion/analysis | blocked | `piece_type_gate:straight_news_vs_live_blog` | guardian-au: Why has the US attacked Cuba, and what might happen next? | : (0/20) | place_fulltext:cuba | allowed | allowed | straight_news/live_blog |
| 51 | Live blog | blocked | `piece_type_gate:straight_news_vs_live_blog` | herald-sun: World news live blog: US strikes Cuban military and naval base | : (0/20) | day:2026-12-28 | allowed | allowed | straight_news/live_blog |
| 52 | Stage/update | split | `no_shared_rare_entity` | the-age: Explosions heard in Havana after US strike | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | straight_news/straight_news |
| 59 | Opinion/analysis | merged | `merged_by_identity` | smh: What we know about the US strikes on Cuba | country:mexico (10/20) | day:2026-12-29..2026-12-28 | allowed | allowed | analysis/analysis |
| 60 | Stage/update | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: Flight-Tracking Data Shows US Military Buildup Ahead of Reported Strik | : (0/20) | place:cuba | allowed | allowed | analysis/straight_news |
| 61 | Opinion/analysis | split | `no_shared_rare_entity` | the-australian: ‘Sad truth’: US strike brings four centuries of Spanish rule in Cuba b | : (0/20) | place:cuba | allowed | allowed | analysis/analysis |
| 62 | Opinion/analysis | blocked | `piece_type_gate:straight_news_vs_analysis` | the-australian: Trump targets fall of Cuban communist regime | region:havana (0/20) | victim_name:donald_trump | allowed | allowed | straight_news/analysis |
| 63 | Stage/update | blocked | `piece_type_gate:analysis_vs_straight_news` | the-age: What we know about the US strikes on Cuba | : (0/20) | place:cuba | allowed | allowed | analysis/straight_news |
| 64 | Stage/update | blocked | `piece_type_gate:analysis_vs_straight_news` | the-age: Timing of US attack ‘very questionable’ | : (0/20) | place:cuba | allowed | allowed | analysis/straight_news |
| 65 | Stage/update | split | `no_shared_rare_entity` | the-age: Trump claiming drones could reach US ‘in a matter of minutes’ | : (0/20) | place:cuba | allowed | allowed | straight_news/straight_news |
| 66 | Opinion/analysis | blocked | `piece_type_gate:analysis_vs_opinion` | the-australian: Australian gas buyers face surprise geopolitical risk after Cuba strik | country:mexico (10/20) | day:2026-12-28..2026-12-29 | allowed | allowed | analysis/opinion |
| 67 | Opinion/analysis | blocked | `piece_type_gate:analysis_vs_opinion` | the-australian: Hegseth Compares Cuba Strike to Iran | : (0/20) | place:cuba | allowed | allowed | analysis/opinion |
| 68 | Opinion/analysis | blocked | `piece_type_gate:analysis_vs_opinion` | the-australian: Trump gives shifting justifications for Cuba strikes | : (0/20) | place:cuba | allowed | allowed | analysis/opinion |
| 69 | Live blog | blocked | `piece_type_gate:straight_news_vs_live_blog` | herald-sun: World news live blog: US strikes Cuban military and naval base | : (0/20) | place:cuba | allowed | allowed | straight_news/live_blog |
| 70 | Live blog | blocked | `piece_type_gate:analysis_vs_live_blog` | herald-sun: World news live blog: US strikes Cuban military and naval base | : (0/20) | place:cuba | allowed | allowed | analysis/live_blog |
| 71 | Opinion/analysis | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: Australian gas buyers face surprise geopolitical risk after Cuba strik | : (0/20) | day:2026-12-28 | allowed | allowed | analysis/straight_news |
| 72 | Stage/update | blocked | `no_shared_rare_entity` | smh: Explosions heard in Havana after US strike | : (0/20) | day:2026-12-28 | allowed | allowed | straight_news/straight_news |
| 73 | Opinion/analysis | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: Trump targets fall of Cuban communist regime | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | analysis/straight_news |
| 74 | Opinion/analysis | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: Seen and heard in wake of US strikes on Cuba | : (0/20) | place:cuba | allowed | allowed | analysis/straight_news |
| 77 | Stage/update | blocked | `piece_type_gate:straight_news_vs_analysis` | the-australian: Protests erupt across Europe following US strikes on Cuba | : (0/20) | day:2026-12-28 | allowed | allowed | straight_news/analysis |
| 79 | Opinion/analysis | blocked | `piece_type_gate:opinion_vs_straight_news` | the-australian: WSJ Opinion: Calling It ‘Phase One,’ Donald Trump Orders a Military St | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | opinion/straight_news |
| 81 | Stage/update | blocked | `piece_type_gate:straight_news_vs_analysis` | the-age: Timing of US attack ‘very questionable’ | : (0/20) | place:cuba | allowed | allowed | straight_news/analysis |
| 82 | Stage/update | blocked | `no_shared_rare_entity` | the-age: Explosions heard in Havana after US strike | : (0/20) | day:2026-12-28 | allowed | allowed | straight_news/straight_news |
| 83 | Stage/update | blocked | `no_shared_rare_entity` | the-australian: Anthony Albanese breaks with Trump on Cuba in biggest foreign policy s | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | straight_news/straight_news |
| 84 | Opinion/analysis | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: Trump targets fall of Cuban communist regime | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | analysis/straight_news |
| 85 | Opinion/analysis | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: Trump targets fall of Cuban communist regime | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | analysis/straight_news |
| 86 | Stage/update | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: Hegseth Compares Cuba Strike to Iran | : (0/20) | place:cuba | allowed | allowed | analysis/straight_news |
| 87 | Stage/update | split | `no_shared_rare_entity` | the-australian: Protests erupt across Europe following US strikes on Cuba | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | straight_news/straight_news |
| 88 | Stage/update | blocked | `piece_type_gate:straight_news_vs_analysis` | the-australian: Protests erupt across Europe following US strikes on Cuba | : (0/20) | day:2026-12-28 | allowed | allowed | straight_news/analysis |
| 89 | Stage/update | split | `no_shared_rare_entity` | the-age: Explosions heard in Havana after US strike | : (0/20) | place:havana | allowed | allowed | straight_news/straight_news |
| 90 | Opinion/analysis | blocked | `piece_type_gate:opinion_vs_straight_news` | the-australian: WSJ Opinion: Calling It ‘Phase One,’ Donald Trump Orders a Military St | : (0/20) | day:2026-12-28 | allowed | allowed | opinion/straight_news |
| 92 | Different event | split | `no_shared_rare_entity` | the-australian: Flight-Tracking Data Shows US Military Buildup Ahead of Reported Strik | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | straight_news/straight_news |
| 93 | Different event | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: Hegseth Compares Cuba Strike to Iran | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | analysis/straight_news |
| 94 | Stage/update | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: Trump gives shifting justifications for Cuba strikes | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | analysis/straight_news |
| 95 | Stage/update | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: Trump gives shifting justifications for Cuba strikes | : (0/20) | place:cuba | allowed | allowed | analysis/straight_news |
| 96 | Different event | split | `no_shared_rare_entity` | the-australian: Protests erupt across Europe following US strikes on Cuba | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | straight_news/straight_news |
| 97 | Opinion/analysis | blocked | `piece_type_gate:analysis_vs_straight_news` | the-australian: ‘Sad truth’: US strike brings four centuries of Spanish rule in Cuba b | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | analysis/straight_news |
| 98 | Different event | blocked | `no_shared_rare_entity` | the-australian: US allies and adversaries unite in condemnation of Donald Trump’s stri | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | straight_news/straight_news |
| 99 | Stage/update | split | `no_shared_rare_entity` | smh: New video shows moment of US strikes | : (0/20) | day:2026-12-29 | allowed | allowed | straight_news/straight_news |
| 100 | Stage/update | split | `no_shared_rare_entity` | the-west-australian: US strike on Cuba met with global protest, condemnation | : (0/20) | place:cuba | allowed | allowed | straight_news/straight_news |
| 101 | Stage/update | split | `no_shared_rare_entity` | the-age: New video shows moment of US strikes | : (0/20) | day:2026-12-29 | allowed | allowed | straight_news/straight_news |
| 102 | Stage/update | blocked | `no_shared_rare_entity` | the-west-australian: Trump defiant as protests against Cuba strike grow | : (0/20) | place:cuba | allowed | allowed | straight_news/straight_news |
| 103 | Stage/update | blocked | `no_shared_rare_entity` | the-age: Explosions heard in Havana after US strike | : (0/20) | day:2026-12-28 | allowed | allowed | straight_news/straight_news |
| 105 | Stage/update | blocked | `no_shared_rare_entity` | the-australian: Thousands of Cubans march in Havana to oppose US attack | : (0/20) | day:2026-12-28 | allowed | allowed | straight_news/straight_news |
| 106 | Different event | split | `no_shared_rare_entity` | the-west-australian: Cuba rules out surrender amid US invasion threat | : (0/20) | place:cuba | allowed | allowed | straight_news/straight_news |
| 107 | Different event | split | `locality_veto:rockingham_vs_europe` | the-west-australian: Cuba rules out surrender amid US invasion threat | : (0/20) | day:2026-12-27..2026-12-28 | allowed | allowed | straight_news/straight_news |
| 108 | Opinion/analysis | blocked | `piece_type_gate:straight_news_vs_analysis` | the-west-australian: Cuba rules out surrender amid US invasion threat | : (0/20) | place:cuba | allowed | allowed | straight_news/analysis |
| 109 | Different event | blocked | `no_shared_rare_entity` | the-west-australian: Cuba rules out surrender amid US invasion threat | : (0/20) | place:cuba | allowed | allowed | straight_news/straight_news |
| 110 | Stage/update | split | `victim_type_veto:unspecified_vs_specified` | courier-mail: AFL star feared missing after man ‘failed to resurface’ in boat horror | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | straight_news/straight_news |
| 121 | Stage/update | split | `victim_type_veto:unspecified_vs_specified` | daily-telegraph: AFL star feared missing is named after man ‘failed to resurface’ in bo | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | straight_news/straight_news |
| 129 | Stage/update | split | `victim_type_veto:unspecified_vs_specified` | mercury: AFL star feared missing after man ‘failed to resurface’ in boat horror | : (0/20) | day:2026-12-28..2026-12-29 | allowed | allowed | straight_news/straight_news |
| 146 | Different event | blocked | `not_groupable:region_only_subject` | herald-sun: Sydney shivers through coldest Christmas in 14 years as storms spark f | : (0/20) | none: | allowed | allowed | straight_news/straight_news |
| 147 | Different event | blocked | `not_groupable:region_only_subject` | the-west-australian: Chaotic conditions level the field for Sydney to Hobart | : (0/20) | day:2026-12-24 | allowed | allowed | straight_news/straight_news |
| 148 | Different event | blocked | `not_groupable:region_only_subject` | the-west-australian: Chaotic conditions level the field for Sydney to Hobart | : (0/20) | day:2026-12-24 | allowed | allowed | straight_news/straight_news |
| 149 | Different event | blocked | `not_groupable:subject_not_in_headline` | the-australian: Wild scenes as beachgoers lashed by massive wave at popular Sydney bea | : (0/20) | none: | allowed | allowed | straight_news/straight_news |
| 150 | Different event | blocked | `not_groupable:region_only_subject` | the-west-australian: Chaotic conditions level the field for Sydney to Hobart | : (0/20) | day:2026-12-24..2026-12-25 | allowed | allowed | straight_news/straight_news |

## Totals by fault

| Fault | merged | blocked | split |
|---|---:|---:|---:|
| Different event | 0 | 9 | 4 |
| Live blog | 0 | 5 | 0 |
| Opinion/analysis | 2 | 19 | 1 |
| Stage/update | 0 | 16 | 11 |

## Reason codes on wrong rows

| Reason code | Rows |
|---|---:|
| `no_shared_rare_entity` | 20 |
| `piece_type_gate:analysis_vs_straight_news` | 15 |
| `piece_type_gate:straight_news_vs_analysis` | 7 |
| `piece_type_gate:analysis_vs_opinion` | 4 |
| `not_groupable:region_only_subject` | 4 |
| `piece_type_gate:live_blog_vs_straight_news` | 3 |
| `piece_type_gate:opinion_vs_straight_news` | 3 |
| `piece_type_gate:straight_news_vs_live_blog` | 3 |
| `victim_type_veto:unspecified_vs_specified` | 3 |
| `merged_by_identity` | 2 |
| `piece_type_gate:analysis_vs_live_blog` | 1 |
| `locality_veto:rockingham_vs_europe` | 1 |
| `not_groupable:subject_not_in_headline` | 1 |
