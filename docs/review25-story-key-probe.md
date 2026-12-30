# Review 25 story-key probe

Snapshot `2026-12-29T07:32:30Z` · fixture `fixtures/event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz` (3115 articles, 1884 stories) · base `902178cd` · read-only probe.

Inputs: the fixture records, `docs/event-2b-review10-groups.json` / the audit truth groups, `docs/event-2b-pair-truth.json` (1,819 labelled pairs: 1,752 correct, 67 wrong) and the 68 distinct genuine groups from `docs/event-2b-independent-audit-r14.md` (71 same_event rows less duplicate rows 83=28, 85=70, 86=52). The r14 file is not on branch `probe/storykey` at 902178cd; its 68 group numbers are kept in `tools/storykey_probe.py`.

Definitions used below:

- **fetchable typed record**: a record with a typed `action` and `subject.key` (the 1,200 full records; all also have `day`). Records with no action or subject are blocked records.
- **event_kind**: the record does not store this field, so it is the engine `EVENT_FAMILY` class of `action` (for example death/injury -> emergency, match_result -> sport, military_strike -> other/public).
- **object** is the record primary `object` string; **place** is `place.key`; **day** is `day.iso`; **subject** is `subject.key`. A field agrees only when both sides have a non-empty equal value.
- **rule D/F entity pair**: the typed subject plus a second named entity (person/organisation/team/place/country from the engine alias scan) in the same sentence of title or summary. F allows the two days to differ by at most one calendar day.
- Rules are applied standalone to all 3,115 records, with no current hard-veto, stage gate or piece-type gate. **Group merges** means every fixture link of the group lands in one predicted cluster (groups have 2+ links). **Unlabelled pairs** are pairs the rule merges that have no verdict in the pair truth. **Truth pairs not merged** is the other reading of left unlabelled: labelled truth pairs the rule does not merge.

## 1. Reachability of the 68 genuine groups

- Current engine merges **23/68** genuine groups (unmerged 45): 2, 8, 9, 15, 16, 19, 22, 25, 26, 32, 36, 37, 47, 50, 52, 54, 60, 65, 67, 70, 71, 74, 77.
- Groups with **no fetchable typed record**: **16** — 6, 7, 15, 16, 20, 22, 26, 27, 29, 30, 46, 68, 69, 73, 76, 77.
- Groups with **only one fetchable typed record**: **9** — 3, 4, 10, 18, 21, 49, 57, 59, 72.
- Groups whose **only records are vetoed by piece type** (live blog / opinion / analysis): **1** — 23.
- **Out of reach without a rule change (union): 26 of 68.** Five of them (15, 16, 22, 26, 77) are already joined today by the same-title-same-day fallback, not by an identity field. The other 21 are unmerged: 3, 4, 6, 7, 10, 18, 20, 21, 23, 27, 29, 30, 46, 49, 57, 59, 68, 69, 72, 73, 76.

### Records held for every genuine group (one line per article)

Fields in each line, in order: outlet | headline | action | subject | object | place | day | event_kind. `-` means missing.

### G1 · unmerged · held 7 · typed 3 · groupable 3 · pieces straight_news:7

1. advertiser | Alleged Xmas intruder rescued after chase | rescue | - | - | - | - | emergency
2. courier-mail | Alleged Xmas intruder rescued after chase | rescue | - | - | - | - | emergency
3. daily-telegraph | Alleged Xmas intruder rescued after chase | rescue | - | - | - | - | emergency
4. herald-sun | Accused Christmas Eve intruder rescued in Diggers Rest | rescue | diggers_rest | santa | diggers_rest | 2026-12-24 | emergency
5. mercury | Alleged Xmas intruder rescued after chase | rescue | - | - | - | - | emergency
6. the-australian | Accused Christmas Eve intruder rescued in Diggers Rest | rescue | diggers_rest | santa | diggers_rest | 2026-12-24 | emergency
7. the-west-australian | Accused Christmas Eve intruder rescued in Diggers Rest | rescue | diggers_rest | santa | diggers_rest | 2026-12-24 | emergency

### G2 · merged · held 2 · typed 2 · groupable 2 · pieces straight_news:2

1. mercury | David Jones shuts nine stores across Australia after entering voluntary administration | closure | david_jones | department | australia | 2026-12-26 | business
2. the-west-australian | David Jones shuts nine stores across Australia after entering voluntary administration | closure | david_jones | department | australia | 2026-12-26 | business

### G3 · unmerged · held 3 · typed 1 · groupable 1 · pieces straight_news:3 — **OUT OF REACH**: only one fetchable typed record

1. courier-mail | Sam Wood’s stepdaughter shares family update after ex-Bachelor star’s domestic violence plea | charge | sam_wood | markoski | - | 2026-12-23 | justice
2. herald-sun | Sam Wood’s stepdaughter breaks social media silence, sharing family update | - | - | - | - | - | -
3. the-west-australian | Eve Markoski-Wood breaks silence after stepfather Sam Wood confesses to domestic violence against Snezana | - | - | stepdaughter | - | - | -

### G4 · unmerged · held 4 · typed 1 · groupable 1 · pieces straight_news:4 — **OUT OF REACH**: only one fetchable typed record

1. advertiser | Flat Boxing Day sales mirror weak economy | business_result | - | - | - | - | business
2. afr | Flat Boxing Day sales an ominous sign, says Gerry Harvey | business_result | gerry_harvey | retailers | - | 2026-12-26 | business
3. daily-telegraph | Flat Boxing Day sales mirror weak economy | business_result | - | - | - | - | business
4. the-australian | Retailers tip 3.6pc rise in Boxing Day sales | business_result | - | nation | - | - | business

### G5 · unmerged · held 9 · typed 5 · groupable 5 · pieces straight_news:9

1. canberra-times | Man accused of murdering 92yo found in freezer says he feels 'bit cloudy in head' | charge | - | freezer | - | - | justice
2. daily-telegraph | Hospital arrest after remains of elderly man found in Cooma home | arrest | cooma | remains | cooma | 2026-12-27 | justice
3. daily-telegraph | ‘Cloudy in the head’: Cooma freezer murder accused sent for mental health assessment | death | cooma | freezer | - | 2026-12-28 | emergency
4. guardian-au | Man charged with murder after body found in freezer in NSW Snowy Mountains | death | nsw_snowy_mountains | freezer | new_south_wales | 2026-12-29 | emergency
5. smh | Arrest made after body found in home | death | - | remains | - | - | emergency
6. the-age | Arrest made after body found in home | death | - | remains | - | - | emergency
7. the-west-australian | Cooma, NSW: Murder charge laid after elderly man’s body found in chest freezer | death | cooma | freezer | - | 2026-12-28 | emergency
8. the-west-australian | Man charged after body of man, 92, allegedly found inside freezer at Cooma home | charge | cooma | freezer | cooma | 2026-12-28 | justice
9. the-west-australian | Murder charge after elderly man's body found in freezer | death | - | freezer | - | - | emergency

### G6 · unmerged · held 4 · typed 0 · groupable 0 · pieces straight_news:4 — **OUT OF REACH**: no fetchable typed record

1. smh | Chariot eyes African lithium big league with Nigerian nod | transfer | - | chariot | - | - | sport
2. the-age | Chariot eyes African lithium big league with Nigerian nod | transfer | - | chariot | - | - | sport
3. the-australian | Ministerial approval has Chariot on the path to maiden lithium drilling | match_result | - | chariot | nigeria | - | sport
4. the-west-australian | Chariot eyes African lithium big league with Nigerian nod | transfer | - | chariot | - | - | sport

### G7 · unmerged · held 2 · typed 0 · groupable 0 · pieces straight_news:2 — **OUT OF REACH**: no fetchable typed record

1. the-age | Breakers coach unloads on 'pathetic' effort | announcement | - | zealand | - | - | public
2. the-west-australian | Hawks beat 'pathetic' Breakers, sweat on star's injury | injury | - | illawarra | - | - | emergency

### G8 · merged · held 4 · typed 4 · groupable 4 · pieces straight_news:4

1. courier-mail | Aiden Markram faces sanction after thrown bat hits England fan in Centurion crowd | match_result | aiden_markram | bat | centurion | 2026-12-27 | sport
2. guardian-au | South Africa apologise after Aiden Markram’s bat hits fan in ‘freakish accident’ | announcement | aiden_markram | bat | - | 2026-12-27 | public
3. the-australian | Aiden Markram faces sanction after thrown bat hits England fan in Centurion crowd | match_result | aiden_markram | bat | centurion | 2026-12-27 | sport
4. the-west-australian | South Africa apologise after bat hits England fan | match_result | south_africa | bat | - | 2026-12-27 | sport

### G9 · merged · held 3 · typed 3 · groupable 3 · pieces straight_news:3

1. smh | The theatre was bombed, but Ukraine’s Christmas show will go on | military_strike | ukraine | missile | - | 2026-12-25 | conflict
2. the-age | The theatre was bombed, but Ukraine’s Christmas show will go on | military_strike | ukraine | missile | - | 2026-12-25 | conflict
3. the-west-australian | Ukraine's Christmas Eve ballet at theatre hit by drone | military_strike | ukraine | missile | - | 2026-12-24 | conflict

### G10 · unmerged · held 8 · typed 1 · groupable 1 · pieces straight_news:8 — **OUT OF REACH**: only one fetchable typed record

1. advertiser | Police arrest driver after man allegedly stabbed in chest with spear gun | arrest | - | spear_gun | - | - | justice
2. courier-mail | Police arrest driver after man allegedly stabbed in chest with spear gun | arrest | - | spear_gun | - | - | justice
3. daily-telegraph | Man in custody after victim allegedly stabbed in chest with spear gun at Wallsend, Newcastle | arrest | wallsend | spear_gun | wallsend | 2026-12-26 | justice
4. daily-telegraph | Man stabbed in chest with spear gun, cops | assault_attack | - | spear_gun | - | - | emergency
5. herald-sun | Man stabbed in chest with spear gun, cops | assault_attack | - | spear_gun | - | - | emergency
6. mercury | Man stabbed in chest with spear gun, cops | assault_attack | - | spear_gun | - | - | emergency
7. the-australian | Police arrest driver after man allegedly stabbed in chest with spear gun | arrest | - | spear_gun | - | - | justice
8. the-west-australian | Police arrest driver after man allegedly stabbed in chest with spear gun | arrest | - | spear_gun | - | - | justice

### G12 · unmerged · held 5 · typed 3 · groupable 3 · pieces straight_news:5

1. afr | Eisenkot stands ground as Israel protests turn violent again | protest | gadi_eisenkot | israeli | - | 2026-12-27 | public
2. guardian-au | Large protest against new government in Israel erupts into ‘severe violence’ | protest | - | demonstrators | israel | - | public
3. the-australian | Protest against new Israeli government turns violent | protest | - | thousands | tel_aviv | - | public
4. the-australian | Water cannon is fired at pro-Netanyahu protesters amid clashes with police | protest | benjamin_netanyahu | supporters | - | 2026-12-26 | public
5. the-west-australian | Pro-Netanyahu protesters clash with Israeli police | protest | benjamin_netanyahu | thousands | tel_aviv | 2026-12-26 | public

### G13 · unmerged · held 2 · typed 2 · groupable 0 · pieces straight_news:2

1. guardian-au | Dutch court bans sale of Meta smart glasses over personal privacy concerns | court_ruling | dutch_court | smart_glasses | - | 2026-12-24 | justice
2. the-west-australian | Dutch court orders Meta to halt sales of smart glasses | court_ruling | dutch_court | smart_glasses | netherlands | 2026-12-24 | justice

### G15 · merged · held 2 · typed 0 · groupable 0 · pieces straight_news:2 — **OUT OF REACH**: no fetchable typed record

1. mercury | Minister accuses Coalition of stoking ‘fear and panic’ over AI-supercharged cyber attacks | - | - | strike | - | - | -
2. the-west-australian | Minister accuses Coalition of stoking ‘fear and panic’ over AI-supercharged cyber attacks | - | - | strike | - | - | -

### G16 · merged · held 4 · typed 0 · groupable 0 · pieces straight_news:4 — **OUT OF REACH**: no fetchable typed record

1. advertiser | ‘Alarming’: Urgent calls for tougher regulation on smart glasses | announcement | - | smart_glasses | - | - | public
2. daily-telegraph | ‘Alarming’: Urgent calls for tougher regulation on smart glasses | announcement | - | smart_glasses | - | - | public
3. herald-sun | ‘Alarming’: Urgent calls for tougher regulation on smart glasses | announcement | - | smart_glasses | - | - | public
4. the-west-australian | ‘Alarming’: Urgent calls for tougher regulation on smart glasses | announcement | - | smart_glasses | - | - | public

### G17 · unmerged · held 9 · typed 7 · groupable 7 · pieces straight_news:9

1. advertiser | Elderly woman dies after man pulled from house fire in Logan | death | logan | fire | logan | 2026-12-27 | emergency
2. courier-mail | Elderly woman dies after man pulled from house fire in Logan | death | logan | fire | logan | 2026-12-27 | emergency
3. courier-mail | Grave fears after two pulled from Logan house fire | fire | logan | fire | - | 2026-12-27 | emergency
4. herald-sun | Elderly woman fighting for life after pair pulled from house fire in Logan | injury | logan | fire | logan | 2026-12-26 | emergency
5. mercury | Elderly woman fighting for life after pair pulled from house fire in Logan | injury | logan | fire | logan | 2026-12-26 | emergency
6. smh | Mum dead, son fighting for life after house fire south of Brisbane | death | - | fire | - | - | emergency
7. the-age | Mum dead, son fighting for life after house fire south of Brisbane | death | - | fire | - | - | emergency
8. the-australian | Elderly woman dies after man pulled from house fire in Logan | death | logan | fire | logan | 2026-12-27 | emergency
9. the-west-australian | Elderly woman dies after man pulled from house fire in Logan | death | logan | fire | logan | 2026-12-27 | emergency

### G18 · unmerged · held 6 · typed 1 · groupable 1 · pieces straight_news:6 — **OUT OF REACH**: only one fetchable typed record

1. advertiser | UFC icon suffers ‘irreversible’ brain damage and reveals illegal act to blame for condition | announcement | - | legendary | - | - | public
2. courier-mail | UFC icon suffers ‘irreversible’ brain damage and reveals illegal act to blame for condition | announcement | - | legendary | - | - | public
3. daily-telegraph | UFC icon suffers ‘irreversible’ brain damage and reveals illegal act to blame for condition | announcement | - | legendary | - | - | public
4. herald-sun | UFC icon suffers ‘irreversible’ brain damage and reveals illegal act to blame for condition | announcement | - | legendary | - | - | public
5. mercury | UFC icon suffers ‘irreversible’ brain damage and reveals illegal act to blame for condition | announcement | - | legendary | - | - | public
6. the-west-australian | Former UFC star says he has 'irreversible' brain damage | resignation_appointment | ufc | retired | - | 2026-12-23 | public

### G19 · merged · held 3 · typed 3 · groupable 3 · pieces straight_news:3

1. herald-sun | Erin Patterson: Convicted mushroom poisoner awaits decision on first step of High Court appeal | sentence | erin_patterson | convicted | - | 2026-12-24 | justice
2. the-australian | Erin Patterson: Convicted mushroom poisoner awaits decision on first step of High Court appeal | sentence | erin_patterson | convicted | - | 2026-12-24 | justice
3. the-west-australian | Erin Patterson: Convicted mushroom poisoner awaits decision on first step of High Court appeal | sentence | erin_patterson | convicted | - | 2026-12-24 | justice

### G20 · unmerged · held 4 · typed 0 · groupable 0 · pieces straight_news:4 — **OUT OF REACH**: no fetchable typed record

1. advertiser | Customers of liquidated camper trailer business thrown major lifeline by investor group | business_result | - | customers | - | - | business
2. courier-mail | Customers thrown lifeline after $11m blunder | - | - | - | - | - | -
3. herald-sun | Customers thrown lifeline after $11m blunder | - | - | - | - | - | -
4. the-west-australian | Customers of liquidated camper trailer business thrown major lifeline by investor group | business_result | - | customers | - | - | business

### G21 · unmerged · held 6 · typed 1 · groupable 0 · pieces straight_news:6 — **OUT OF REACH**: only one fetchable typed record

1. courier-mail | First impressions of the new Harry Potter show | - | - | - | - | - | -
2. guardian-au | Harry Potter and the Philosopher’s Stone review – the most magical TV imaginable | - | - | bigger | - | - | -
3. smh | Loved the first Harry Potter film? The new show does it better | - | - | story | - | - | -
4. the-age | Loved the first Harry Potter film? The new show does it better | - | - | story | - | - | -
5. the-west-australian | HBO delivers a Christmas miracle with two perfect episodes of the new Harry Potter TV adaptation | - | - | christmas | - | - | -
6. the-west-australian | Harry Potter and the Philosopher’s Stone HBO TV series remake captures the magic of wizarding world | court_ruling | harry_potter | millions | - | 2026-12-25 | justice

### G22 · merged · held 5 · typed 0 · groupable 0 · pieces straight_news:5 — **OUT OF REACH**: no fetchable typed record

1. courier-mail | ‘Lost one of our own’: Police officer dies chasing man from station | death | - | queensland | - | - | emergency
2. herald-sun | ‘Lost one of our own’: Police officer dies chasing man from station | death | - | queensland | - | - | emergency
3. mercury | ‘Lost one of our own’: Police officer dies chasing man from station | death | - | queensland | - | - | emergency
4. the-australian | ‘Lost one of our own’: Police officer dies chasing man from station | death | - | queensland | - | - | emergency
5. the-west-australian | ‘Lost one of our own’: Police officer dies chasing man from station | death | - | queensland | - | - | emergency

### G23 · unmerged · held 3 · typed 2 · groupable 2 · pieces analysis:2, live_blog:1 — **OUT OF REACH**: all records vetoed by piece type (analysis, live_blog)

1. guardian-au | US launches ‘unprovoked’ attack on Cuba: what happens next? – Full Story podcast | military_strike | united_states | strike | cuba | 2026-12-29 | conflict
2. guardian-au | Why has the US attacked Cuba, and what might happen next? | military_strike | united_states | strike | havana | 2026-12-28 | conflict
3. the-australian | How the US ‘precision’ attack on Cuba unfolded | assault_attack | - | strike | cuba | - | emergency

### G25 · merged · held 3 · typed 3 · groupable 3 · pieces straight_news:3

1. afr | VietJet Australia’s first plane arrives to take on Qantas and Virgin | announcement | qantas | plane | qantas | 2026-12-24 | public
2. the-west-australian | Vietjet Australia to chase Qantas and Virgin’s corporate customers with plans for at least 10 jets | announcement | qantas | plane | - | 2026-12-25 | public
3. the-west-australian | Vietjet lands first plane in Brisbane as new domestic carrier eyes 2027 launch to rival Qantas | announcement | qantas | plane | brisbane | 2026-12-24 | public

### G26 · merged · held 4 · typed 0 · groupable 0 · pieces straight_news:4 — **OUT OF REACH**: no fetchable typed record

1. courier-mail | Man fined, evicted from MCG after entering field dressed as ICC official during Boxing Day Test | match_result | - | fined | mcg | - | sport
2. daily-telegraph | Man fined, evicted from MCG after entering field dressed as ICC official during Boxing Day Test | match_result | - | fined | mcg | - | sport
3. herald-sun | Man fined, evicted from MCG after entering field dressed as ICC official during Boxing Day Test | match_result | - | fined | mcg | - | sport
4. the-west-australian | Man fined, evicted from MCG after entering field dressed as ICC official during Boxing Day Test | match_result | - | fined | mcg | - | sport

### G27 · unmerged · held 2 · typed 0 · groupable 0 · pieces straight_news:2 — **OUT OF REACH**: no fetchable typed record

1. the-australian | ‘Extremely hot’: Deadly Christmas fire razes Brazil retirement home | death | - | fire | porto_belo | - | emergency
2. the-west-australian | Christmas Day retirement home fire kills 14 in Brazil | death | - | fire | brazil | - | emergency

### G28 · unmerged · held 40 · typed 38 · groupable 36 · pieces opinion:3, straight_news:37

1. advertiser | AFL star Jarman Impey identified as man missing after boat capsizes in Murray River | missing_person | jarman_impey | boat | murray_river | 2026-12-28 | emergency
2. advertiser | Desperate search on the Murray River for missing man, believed to be well-known AFL player | missing_person | afl | fergus | murray_river | 2026-12-28 | emergency
3. advertiser | Footy fans devastated as ex-Port star Jarman Impey’s body found | death | jarman_impey | boat | murray_river | 2026-12-29 | emergency
4. advertiser | Port fans at Alberton react to Jarman Impey’s tragic death | death | jarman_impey | - | alberton | 2026-12-29 | emergency
5. advertiser | Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | announcement | jarman_impey | warning | murray_river | 2026-12-28 | public
6. courier-mail | AFL star Jarman Impey identified as man missing after boat capsizes in Murray River | missing_person | jarman_impey | boat | murray_river | 2026-12-28 | emergency
7. courier-mail | AFL star feared missing after boat horror in Murray River | missing_person | afl | boat | murray_river | 2026-12-28 | emergency
8. courier-mail | AFL star feared missing after man ‘failed to resurface’ in boat horror on Murray River | missing_person | afl | boat | murray_river | 2026-12-28 | emergency
9. daily-telegraph | AFL star feared missing is named after man ‘failed to resurface’ in boat horror on Murray River | missing_person | afl | boat | murray_river | 2026-12-28 | emergency
10. daily-telegraph | Body found in Murray River during search for missing AFL star Jarman Impey | death | jarman_impey | remains | murray_river | 2026-12-28 | emergency
11. daily-telegraph | Tributes flow across Australian football after body of Jarman Impey found near Torrumbarry | death | jarman_impey | remains | torrumbarry | 2026-12-28 | emergency
12. daily-telegraph | ‘Failed to resurface’: Fears for AFL star | missing_person | afl | boat | murray_river | 2026-12-28 | emergency
13. guardian-au | Search for missing man after boat capsizes on Murray River on NSW-Victoria border | death | - | boat | murray_river | - | emergency
14. herald-sun | AFL star feared missing after boat horror in Murray River | missing_person | afl | boat | murray_river | 2026-12-28 | emergency
15. herald-sun | Desperate search on the Murray River for missing man, believed to be well-known AFL player | missing_person | afl | fergus | murray_river | 2026-12-28 | emergency
16. herald-sun | Three in hospital and man believed to be AFL star missing after boat capsizes | missing_person | afl | boat | - | 2026-12-28 | emergency
17. herald-sun | Tributes flow across Australian football after body of Jarman Impey found near Torrumbarry | death | jarman_impey | remains | torrumbarry | 2026-12-28 | emergency
18. herald-sun | Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | announcement | jarman_impey | warning | murray_river | 2026-12-28 | public
19. mercury | AFL star feared missing after boat horror in Murray River | missing_person | afl | boat | murray_river | 2026-12-28 | emergency
20. mercury | AFL star feared missing after man ‘failed to resurface’ in boat horror on Murray River | missing_person | afl | boat | murray_river | 2026-12-28 | emergency
21. mercury | Desperate search on the Murray River for missing man, believed to be well-known AFL player | missing_person | afl | fergus | murray_river | 2026-12-28 | emergency
22. mercury | Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | announcement | jarman_impey | warning | murray_river | 2026-12-28 | public
23. smh | Body found in search for Jarman Impey | death | jarman_impey | boat | murray_river | 2026-12-29 | emergency
24. smh | Grave fears for Hawk Impey who is missing after boat crash on Murray River | missing_person | jarman_impey | boat | murray_river | 2026-12-29 | emergency
25. smh | Videos show Jarman Impey enjoying Murray River before boat crash | crash | murray_river | boat | - | 2026-12-29 | emergency
26. the-age | Body found in search for Jarman Impey | death | jarman_impey | boat | murray_river | 2026-12-29 | emergency
27. the-age | Grave fears for Hawk Impey who is missing after boat crash on Murray River | missing_person | jarman_impey | boat | murray_river | 2026-12-29 | emergency
28. the-age | Videos show Jarman Impey enjoying Murray River before boat crash | crash | murray_river | boat | - | 2026-12-29 | emergency
29. the-australian | AFL star feared missing after boat horror in Murray River | missing_person | afl | boat | murray_river | 2026-12-28 | emergency
30. the-australian | Search launched for AFL star Jarman Impey player after Murray River boat crash | missing_person | jarman_impey | boat | victoria | 2026-12-28 | emergency
31. the-australian | Three in hospital and man believed to be AFL star missing after boat capsizes | missing_person | afl | boat | - | 2026-12-28 | emergency
32. the-australian | Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | announcement | jarman_impey | warning | murray_river | 2026-12-28 | public
33. the-west-australian | High-profile AFL player believed missing after boat capsizes on Murray River near Torrumbarry | missing_person | afl | boat | murray_river | 2026-12-28 | emergency
34. the-west-australian | Jarman Impey missing: Speedboat videos Hawthorn AFL star shared days before Murray River boating accident | death | jarman_impey | eerie | - | 2026-12-28 | emergency
35. the-west-australian | Jarman Impey: AFL star’s body found in tragic end to police search following boat accident on Murray River | death | jarman_impey | boat | murray_river | 2026-12-29 | emergency
36. the-west-australian | Jarman Impey: AFL star’s emotional interview about dad’s death resurfaces after Murray River boat accident | death | jarman_impey | boat | murray_river | 2026-12-29 | emergency
37. the-west-australian | Jarman Impey: Hawthorn and AFL confirm Hawks star as missing man after boat accident | missing_person | jarman_impey | boat | - | 2026-12-28 | emergency
38. the-west-australian | Man missing after Murray River boat capsize | death | - | boat | murray_river | - | emergency
39. the-west-australian | Three in hospital and man believed to be AFL star missing after boat capsizes | missing_person | afl | boat | - | 2026-12-28 | emergency
40. the-west-australian | Who is Jarman Impey: Everything to know about the Hawthorn AFL player feared dead in the Murray River | death | jarman_impey | boat | murray_river | 2026-12-29 | emergency

### G29 · unmerged · held 2 · typed 0 · groupable 0 · pieces straight_news:2 — **OUT OF REACH**: no fetchable typed record

1. guardian-au | Covid cases surge in lead-up to Christmas as new variant spreads in Australia | - | - | covid | australia | - | -
2. mercury | Covid cases double in Tasmania in three weeks as doctors issue health warning | announcement | - | tasmanian | tasmania | - | public

### G30 · unmerged · held 5 · typed 0 · groupable 0 · pieces straight_news:5 — **OUT OF REACH**: no fetchable typed record

1. advertiser | Woman crushed by tree in horror accident | - | - | tree | - | - | -
2. daily-telegraph | Mother of two crushed by falling tree while on holiday with family in regional Victoria | death | - | tree | - | - | emergency
3. smh | Mother killed as tree falls on holiday home | death | - | tree | daylesford | - | emergency
4. the-age | Mother killed as tree falls on holiday home | death | - | tree | daylesford | - | emergency
5. the-west-australian | Mother of two crushed by falling tree while on holiday with family in regional Victoria | death | - | tree | - | - | emergency

### G31 · unmerged · held 19 · typed 15 · groupable 15 · pieces opinion:2, straight_news:17

1. advertiser | Robbie Slater: Replacement candidates for Tony Popovic’s Socceroos job – and why FA must act fast | resignation_appointment | tony_popovic | great | - | 2026-12-27 | public
2. advertiser | Tony Popovic departs from Socceroos top job | resignation_appointment | tony_popovic | - | - | 2026-12-28 | public
3. advertiser | ‘We’re going to take our time’: FA boss reveals Popovic replacement plan | announcement | tony_popovic | - | - | 2026-12-28 | public
4. courier-mail | Tony Popovic departs as Socceroos head coach role after two years in charge | resignation_appointment | tony_popovic | popovic | round | 2026-12-27 | public
5. courier-mail | Who should replace Popovic – and why decision must come fast | resignation_appointment | tony_popovic | great | - | 2026-12-28 | public
6. daily-telegraph | Tony Popovic departs as Socceroos head coach role after two years in charge | resignation_appointment | tony_popovic | popovic | round | 2026-12-27 | public
7. guardian-au | Socceroos lose their man as timing of Tony Popovic’s exit heralds uncertain times for FA / Joey Lynch | resignation_appointment | tony_popovic | coach | - | 2026-12-28 | public
8. guardian-au | Tony Popovic steps down to leave FA scrambling to find new Socceroos coach | resignation_appointment | tony_popovic | coach | - | 2026-12-27 | public
9. herald-sun | Who should replace Popovic – and why decision must come fast | resignation_appointment | tony_popovic | great | - | 2026-12-28 | public
10. mercury | Tony Popovic departs as Socceroos head coach role after two years in charge | resignation_appointment | tony_popovic | popovic | round | 2026-12-27 | public
11. mercury | Who should replace Popovic – and why decision must come fast | resignation_appointment | tony_popovic | great | - | 2026-12-28 | public
12. smh | Why history will be kinder to Tony Popovic than Socceroos fans have been | - | - | three | - | - | -
13. smh | ‘Hindsight’s a beautiful thing’: Popovic’s Socceroos exit leaves Football Australia at the altar | resignation_appointment | tony_popovic | deputy | - | 2026-12-28 | public
14. the-age | Why history will be kinder to Tony Popovic than Socceroos fans have been | - | - | three | - | - | -
15. the-age | ‘Hindsight’s a beautiful thing’: Popovic’s Socceroos exit leaves Football Australia at the altar | resignation_appointment | tony_popovic | deputy | - | 2026-12-28 | public
16. the-west-australian | FA says Popovic wait didn't cost Socceroos next coach | - | - | remains | - | - | -
17. the-west-australian | Socceroos greats among potential Popovic successors | - | - | kevin | - | - | -
18. the-west-australian | Tony Popovic steps down as Socceroos coach: ‘Proud of progress’ | resignation_appointment | tony_popovic | decision | - | 2026-12-27 | public
19. the-west-australian | Tony Popovic: Football Australia’s next appointment as Socceroos coach should define who they want to be | resignation_appointment | tony_popovic | popovic | - | 2026-12-28 | public

### G32 · merged · held 6 · typed 6 · groupable 6 · pieces straight_news:6

1. daily-telegraph | Australian broadcasting icon Jim Maxwell announces retirement after 53-year career | resignation_appointment | jim_maxwell | maxwell | scg | 2026-12-28 | public
2. guardian-au | Jim Maxwell, ‘voice of the summer’, to retire from lead commentary role with ABC radio | resignation_appointment | jim_maxwell | hailed | - | 2026-12-29 | public
3. herald-sun | Australian broadcasting icon Jim Maxwell announces retirement after 53-year career | resignation_appointment | jim_maxwell | maxwell | scg | 2026-12-28 | public
4. smh | Jim Maxwell to retire from commentary after Sydney Test | resignation_appointment | jim_maxwell | australian | - | 2026-12-29 | public
5. the-age | Jim Maxwell to retire from commentary after Sydney Test | resignation_appointment | jim_maxwell | australian | - | 2026-12-29 | public
6. the-west-australian | Tributes flow as much-loved cricket presenter Jim Maxwell makes retirement announcement | resignation_appointment | jim_maxwell | quite | - | 2026-12-29 | public

### G33 · unmerged · held 2 · typed 2 · groupable 1 · pieces straight_news:2

1. guardian-au | Serbia’s student movement faces ideological reckoning after presidential election | election_vote | serbia | nationalist | serbia | 2026-12-28 | public
2. the-west-australian | Serbia's Saicic tipped to win presidential vote | election_vote | serbia_saicic | serbia | - | 2026-12-27 | public

### G35 · unmerged · held 4 · typed 4 · groupable 0 · pieces straight_news:4

1. advertiser | Thousands without power as storms batter NSW; Thredbo gets a snowy white Christmas | weather_event | new_south_wales | thousands | - | 2026-12-24 | weather
2. daily-telegraph | Christmas chaos: Wild weather and king tides swamp NSW | weather_event | new_south_wales | - | - | 2026-12-25 | weather
3. herald-sun | Thousands without power as storms batter NSW, with parts of the state colder than London on Christmas Day | weather_event | new_south_wales | thousands | - | 2026-12-25 | weather
4. the-west-australian | Thousands without power as wild weather smashes NSW, Victoria on Christmas Eve | fire | victoria | destructive | - | 2026-12-25 | emergency

### G36 · merged · held 4 · typed 4 · groupable 4 · pieces straight_news:4

1. daily-telegraph | Dog slashed with machete during wild brawl in Orange, NSW | assault_attack | orange | lacerations | orange | 2026-12-29 | emergency
2. mercury | Dog slashed with machete during wild brawl in Orange, NSW | assault_attack | orange | lacerations | orange | 2026-12-29 | emergency
3. the-australian | Dog slashed with machete during wild brawl in Orange, NSW | assault_attack | orange | lacerations | orange | 2026-12-29 | emergency
4. the-west-australian | Dog slashed with machete during wild brawl in Orange, NSW | assault_attack | orange | lacerations | orange | 2026-12-29 | emergency

### G37 · merged · held 3 · typed 3 · groupable 3 · pieces straight_news:3

1. smh | Ex-AFL player and anti-violence advocate charged over alleged one-punch attack | charge | afl | strike | crown_casino | 2026-12-29 | justice
2. the-age | Ex-AFL player and anti-violence advocate charged over alleged one-punch attack | charge | afl | strike | crown_casino | 2026-12-29 | justice
3. the-west-australian | Kevin Caton: Ex-AFL star accused of one-punch attack outside Perth’s Si Paradiso that left man in induced coma | charge | kevin_caton | strike | perth | 2026-12-29 | justice

### G38 · unmerged · held 4 · typed 3 · groupable 3 · pieces straight_news:4

1. advertiser | 18yo footy star tragically dies in car crash | death | - | car | - | - | emergency
2. herald-sun | Oakleigh Chargers captain and Caulfield Grammar footballer Boyden George dies at age 18 | death | boyden_george | oakleigh | - | 2026-12-26 | emergency
3. mercury | Young footy player Boyden George tragically dies in car crash aged 18 | death | boyden_george | car | - | 2026-12-26 | emergency
4. the-west-australian | Boyden George: Tributes flow for 18yo who died in devastating crash in South Trayning that also killed 14yo | death | boyden_george | football | south_trayning | 2026-12-27 | emergency

### G40 · unmerged · held 6 · typed 6 · groupable 6 · pieces live_blog:1, opinion:1, straight_news:4

1. guardian-au | Freedom and desire: Pochettino instils new belief in Manchester United attack / Will Unwin | match_result | manchester_united | strike | - | 2026-12-27 | sport
2. guardian-au | Manchester United off the bottom after Tielemans and Rashford floor Nottingham Forest | match_result | marcus_rashford | marcus | - | 2026-12-27 | sport
3. guardian-au | Manchester United v Nottingham Forest: Premier League – live | match_result | manchester_united | premier | - | 2026-12-27 | sport
4. smh | Rashford snaps goal drought to lift Man United | match_result | marcus_rashford | marcus | - | 2026-12-27 | sport
5. the-age | Rashford snaps goal drought to lift Man United | match_result | marcus_rashford | marcus | - | 2026-12-27 | sport
6. the-west-australian | Man Utd off the bottom as Rashford ends goal drought | match_result | marcus_rashford | manchester | - | 2026-12-27 | sport

### G42 · unmerged · held 3 · typed 2 · groupable 2 · pieces straight_news:3

1. advertiser | Next Starc: Young gun’s freak first-ball habit | - | - | gun | - | - | -
2. herald-sun | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc | match_result | joel_davies | mitchell | - | 2026-12-28 | sport
3. the-west-australian | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc | match_result | joel_davies | mitchell | - | 2026-12-28 | sport

### G43 · unmerged · held 3 · typed 2 · groupable 1 · pieces live_blog:1, straight_news:2

1. guardian-au | Iran dismisses US proposal of direct talks as propaganda to ‘prepare ground for another attack’ | military_strike | united_states | strike | cuba | 2026-12-28 | conflict
2. the-australian | Iran rejects US move for direct negotiations over war | announcement | united_states | dismissed | persian_gulf | 2026-12-28 | public
3. the-australian | ‘No more mediators’: US seeks direct talks with Iran | - | - | president | - | - | -

### G44 · unmerged · held 7 · typed 5 · groupable 0 · pieces analysis:2, straight_news:5

1. advertiser | Women and young voters desert Labor as Newspoll exposes deep Anthony Albanese slide | election_vote | anthony_albanese | prime | - | 2026-12-26 | public
2. courier-mail | Women and young voters desert Labor as Newspoll exposes deep Anthony Albanese slide | election_vote | anthony_albanese | prime | - | 2026-12-26 | public
3. herald-sun | Women and young voters desert Labor as Newspoll exposes deep Anthony Albanese slide | election_vote | anthony_albanese | prime | - | 2026-12-26 | public
4. the-australian | Newspoll reveals Labor’s support among women has plunged 10 points to just 25 per cent since May | announcement | - | - | - | - | public
5. the-australian | Newspoll: women, youth and part-timers abandon Anthony Albanese in new quarterly analysis of polls | - | - | labor | - | - | -
6. the-west-australian | Newspoll: Labor vote hits record low 25 per cent as Anthony Albanese trails Angus Taylor as preferred PM | election_vote | anthony_albanese | labor | anthony_albanese | 2026-12-27 | public
7. the-west-australian | Support for Labor plunges nationwide as Australians abandon Anthony Albanese | election_vote | anthony_albanese | fresh | - | 2026-12-27 | public

### G46 · unmerged · held 7 · typed 0 · groupable 0 · pieces straight_news:7 — **OUT OF REACH**: no fetchable typed record

1. advertiser | Police hunt rider after tunnel escape | - | - | - | - | - | -
2. courier-mail | Police hunt rider after tunnel escape | - | - | - | - | - | -
3. daily-telegraph | Police hunt rider after tunnel escape | - | - | - | - | - | -
4. herald-sun | Police hunt rider after tunnel escape | - | - | - | - | - | -
5. mercury | Police track rider through Sunnybank Hills, Calamvale and Acacia Ridge before tunnel escape | - | - | motorcyclist | - | - | -
6. the-australian | Police track rider through Sunnybank Hills, Calamvale and Acacia Ridge before tunnel escape | - | - | motorcyclist | - | - | -
7. the-west-australian | Police track rider through Sunnybank Hills, Calamvale and Acacia Ridge before tunnel escape | - | - | motorcyclist | - | - | -

### G47 · merged · held 2 · typed 2 · groupable 2 · pieces straight_news:2

1. the-australian | Cricket Australia warned to adapt contracts or lose stars to mega franchise deals | match_result | australia | players | - | 2026-12-28 | sport
2. the-west-australian | Cricket Australia warned to adapt contracts or lose stars to mega franchise deals | match_result | australia | players | - | 2026-12-28 | sport

### G48 · unmerged · held 7 · typed 7 · groupable 7 · pieces live_blog:2, straight_news:5

1. guardian-au | Bedingham’s brilliant 182 leaves England facing record run chase to beat South Africa | match_result | david_bedingham | south | centurion | 2026-12-28 | sport
2. guardian-au | England seize upper hand against South Africa in second Test despite Bavuma defiance | match_result | england | robinson | - | 2026-12-26 | sport
3. guardian-au | Gus Atkinson rescues England with bat in second Test before South Africa dig in | match_result | england | bat | - | 2026-12-27 | sport
4. guardian-au | South Africa v England: second Test, day two – live | match_result | south_africa | second | - | 2026-12-27 | sport
5. guardian-au | South Africa v England: second men’s cricket Test, day three – live | match_result | south_africa | updates | - | 2026-12-28 | sport
6. the-west-australian | Bowlers shine to put England on top in South Africa | match_result | england | captain | south_africa | 2026-12-26 | sport
7. the-west-australian | England face record chase after Bedingham brilliance | match_result | david_bedingham | south | - | 2026-12-28 | sport

### G49 · unmerged · held 2 · typed 1 · groupable 1 · pieces straight_news:2 — **OUT OF REACH**: only one fetchable typed record

1. herald-sun | Massive Victoria Police crackdown shuts 211 black market tobacco stores across 50 suburbs | closure | victoria_police | operation | - | 2026-12-27 | business
2. the-west-australian | Tobacco crackdown busts hundreds of black market stores | closure | - | multi | - | - | business

### G50 · merged · held 2 · typed 2 · groupable 2 · pieces straight_news:2

1. smh | Qantas launches first non-stop Las Vegas flight from Australia | announcement | qantas | flight | - | 2026-12-28 | public
2. the-age | Qantas launches first non-stop Las Vegas flight from Australia | announcement | qantas | flight | - | 2026-12-28 | public

### G51 · unmerged · held 8 · typed 2 · groupable 2 · pieces straight_news:8

1. afr | Card details stolen in major hack on popular label | cyber_breach | - | data_breach | - | - | business
2. daily-telegraph | Retailer’s apology, payment details exposed | - | - | - | - | - | -
3. guardian-au | Supré apologises to 32,000 online shoppers after hackers stole credit card details over six weeks | - | - | data_breach | - | - | -
4. herald-sun | Supre issues apology, payment details of up to 32k customers breached | announcement | supre | data_breach | - | 2026-12-24 | public
5. herald-sun | Supré cyber attack exposes credit card details of more than 32,000 shoppers | cyber_breach | supre | strike | - | 2026-12-24 | business
6. smh | Customer card details exposed in cyberattack on popular fashion label | cyber_breach | - | data_breach | - | - | business
7. the-age | Customer card details exposed in cyberattack on popular fashion label | cyber_breach | - | data_breach | - | - | business
8. the-west-australian | Card details stolen in major hack on popular label | cyber_breach | - | data_breach | - | - | business

### G52 · merged · held 3 · typed 3 · groupable 3 · pieces straight_news:3

1. guardian-au | Bunnings warns all online customers they may have been affected in cyber-attack | cyber_breach | bunnings | strike | - | 2026-12-27 | business
2. the-australian | Bunnings can’t confirm full scale of hack weeks after 70,000 customer records were stolen | cyber_breach | bunnings | data_breach | - | 2026-12-28 | business
3. the-australian | Bunnings warns online shoppers data breach could be worse than first thought | cyber_breach | bunnings | data_breach | - | 2026-12-27 | business

### G54 · merged · held 7 · typed 7 · groupable 7 · pieces straight_news:7

1. advertiser | Sydney Roosters sign Herbie Farnworth on major deal from 2028 as Dolphins exodus continues | transfer | sydney_roosters | sydney | - | 2026-12-24 | sport
2. courier-mail | Sydney Roosters sign Herbie Farnworth on major deal from 2028 as Dolphins exodus continues | transfer | sydney_roosters | sydney | - | 2026-12-24 | sport
3. daily-telegraph | Sydney Roosters sign Herbie Farnworth on major deal from 2028 as Dolphins exodus continues | transfer | sydney_roosters | sydney | - | 2026-12-24 | sport
4. herald-sun | Sydney Roosters sign Herbie Farnworth on major deal from 2028 as Dolphins exodus continues | transfer | sydney_roosters | sydney | - | 2026-12-24 | sport
5. smh | Roosters land Herbie Farnworth as Tedesco’s successor on $1.2m-a-year deal | announcement | sydney_roosters | reigning | - | 2026-12-25 | public
6. the-age | Roosters land Herbie Farnworth as Tedesco’s successor on $1.2m-a-year deal | announcement | sydney_roosters | reigning | - | 2026-12-25 | public
7. the-australian | Sydney Roosters sign Herbie Farnworth on major deal from 2028 as Dolphins exodus continues | transfer | sydney_roosters | sydney | - | 2026-12-24 | sport

### G55 · unmerged · held 14 · typed 9 · groupable 9 · pieces straight_news:14

1. courier-mail | Heat turned on misfiring batters as four Boxing Day changes locked in | - | - | - | - | - | -
2. guardian-au | Australia make four changes for Boxing Day Test, with Pat Cummins back as captain | match_result | pat_cummins | offspinner | australia | 2026-12-26 | sport
3. guardian-au | Matt Renshaw ruled out of Boxing Day Test as Cummins and Hazlewood near return | injury | matt_renshaw | train | - | 2026-12-26 | emergency
4. herald-sun | Renshaw to miss Boxing Day Test, replacement locked in | match_result | matt_renshaw | - | - | 2026-12-26 | sport
5. mercury | Renshaw to miss Boxing Day Test, replacement locked in | match_result | matt_renshaw | - | - | 2026-12-26 | sport
6. smh | Four changes as Australia try to prevent 40-year first | - | - | brettig | - | - | -
7. smh | Home-town expertise helps Todd Murphy earn Boxing Day recall as Australia confirm four changes | match_result | todd_murphy | aussies | - | 2026-12-26 | sport
8. the-age | Four changes as Australia try to prevent 40-year first | - | - | brettig | - | - | -
9. the-age | Home-town expertise helps Todd Murphy earn Boxing Day recall as Australia confirm four changes | match_result | todd_murphy | aussies | - | 2026-12-26 | sport
10. the-australian | CRICKET: Crack on and make four changes | - | - | season | - | - | -
11. the-australian | Injury cloud looms over Aus Test side ahead of Boxing Day | injury | - | - | - | - | emergency
12. the-west-australian | Australia make four changes for Boxing Day Test | match_result | australia | australia | - | 2026-12-26 | sport
13. the-west-australian | Clues dropped as Pat Cummins and Josh Hazlewood firm for Boxing Day return | announcement | pat_cummins | glaring | australia | 2026-12-26 | public
14. the-west-australian | Jake Weatherald to make Test return on Boxing Day after injured Matt Renshaw ruled out | injury | matt_renshaw | weatherald | - | 2026-12-26 | emergency

### G56 · unmerged · held 7 · typed 3 · groupable 3 · pieces straight_news:7

1. advertiser | Holiday horror as family run over by Jeep | - | - | jeep | - | - | -
2. courier-mail | Holiday horror as family run over by Jeep | - | - | jeep | - | - | -
3. daily-telegraph | Holiday horror as family run over by Jeep | - | - | jeep | - | - | -
4. herald-sun | Holiday horror as family run over by Jeep | - | - | jeep | - | - | -
5. mercury | Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region | injury | riverland | jeep | riverland | 2026-12-28 | emergency
6. the-australian | Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region | injury | riverland | jeep | riverland | 2026-12-28 | emergency
7. the-west-australian | Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region | injury | riverland | jeep | riverland | 2026-12-28 | emergency

### G57 · unmerged · held 5 · typed 1 · groupable 1 · pieces straight_news:5 — **OUT OF REACH**: only one fetchable typed record

1. afr | Wilson government fails to pass key laws in marathon pre-Christmas sitting | match_result | - | adult | - | - | sport
2. guardian-au | Victorian Coalition fury as One Nation joins with Greens and Labor to thwart bid to rush new bail laws | announcement | - | attorney | - | - | public
3. herald-sun | Wilson’s ‘adult time’ laws pass parliament; one-strike bail policy blocked | - | - | strike | - | - | -
4. the-australian | Jess Wilson’s Christmas Eve bail laws defeat a wake-up call | match_result | jess_wilson | - | - | 2026-12-24 | sport
5. the-australian | ‘Got into bed with Labor’: One Nation sinks Jess Wilson’s bail bill on Christmas Eve | - | - | - | - | - | -

### G58 · unmerged · held 3 · typed 2 · groupable 2 · pieces straight_news:3

1. smh | JK Rowling loves the new Harry Potter. Should fans, and HBO, be worried? | approval_licence | jk_rowling | normally | - | 2026-12-27 | business
2. the-age | JK Rowling loves the new Harry Potter. Should fans, and HBO, be worried? | approval_licence | jk_rowling | normally | - | 2026-12-27 | business
3. the-west-australian | JK Rowling backs Harry Potter show's Snape casting | - | - | selling | - | - | -

### G59 · unmerged · held 2 · typed 1 · groupable 1 · pieces straight_news:2 — **OUT OF REACH**: only one fetchable typed record

1. guardian-au | First trailer for The Legend of Zelda movie released | announcement | - | initial | - | - | public
2. the-west-australian | Trailer confirms Sam Neill's posthumous Zelda role | announcement | sam_neill | neill | - | 2026-12-25 | public

### G60 · merged · held 8 · typed 8 · groupable 8 · pieces straight_news:8

1. advertiser | Jelena Dokic announces engagement to partner Yane Veselinov | announcement | jelena_dokic | australia | - | 2026-12-27 | public
2. daily-telegraph | ‘You had me at hello’: Jelena Dokic, 43, announces engagement to Melbourne partner | announcement | jelena_dokic | australian | - | 2026-12-27 | public
3. mercury | Jelena Dokic announces engagement to partner Yane Veselinov | announcement | jelena_dokic | australia | - | 2026-12-27 | public
4. smh | Tennis legend Jelena Dokic announces engagement | announcement | jelena_dokic | aussie | - | 2026-12-27 | public
5. the-age | Tennis legend Jelena Dokic announces engagement | announcement | jelena_dokic | aussie | - | 2026-12-27 | public
6. the-australian | Jelena Dokic announces engagement to partner Yane Veselinov | announcement | jelena_dokic | australia | - | 2026-12-27 | public
7. the-west-australian | Aussie tennis icon Jelena Dokic announces engagement to Yane Veselinov: ‘Yes forever’ | announcement | jelena_dokic | favourite | - | 2026-12-28 | public
8. the-west-australian | Jelena Dokic announces engagement to partner Yane Veselinov | announcement | jelena_dokic | australia | - | 2026-12-27 | public

### G61 · unmerged · held 7 · typed 6 · groupable 6 · pieces straight_news:7

1. afr | China threatens retaliation after Trump signs bill restricting chips | match_result | donald_trump | beijing | tasmania | 2026-12-24 | sport
2. daily-telegraph | ‘I’m going to sign it’: Trump vows to sign controversial bill amid trade war fears | - | - | - | - | - | -
3. guardian-au | Trump says he will approve crackdown on Chinese access to advanced AI chips | approval_licence | donald_trump | president | china | 2026-12-23 | business
4. the-australian | Trump says he plans to read chip export bill and sign it into law | announcement | donald_trump | president | china | 2026-12-24 | public
5. the-australian | Trump won’t veto US chip export control bill despite ‘problems’ | match_result | donald_trump | president | - | 2026-12-24 | sport
6. the-west-australian | Trump to sign China AI chip bill despite misgivings | transfer | china_ai | president | - | 2026-12-24 | sport
7. the-west-australian | US, China in trade truce as AI chip access restricted | ceasefire | united_states | ceasefire | - | 2026-12-24 | conflict

### G62 · unmerged · held 4 · typed 4 · groupable 4 · pieces straight_news:4

1. afr | KPMG global bosses approve bailout of scandal-hit Australia business | approval_licence | kpmg | approved | australia | 2026-12-24 | business
2. courier-mail | KPMG International approves financial lifeline to stem partner exodus at Australian branch | approval_licence | kpmg | international | - | 2026-12-24 | business
3. daily-telegraph | KPMG global chiefs back bailout of scandal-hit Australian offshoot | business_result | kpmg | - | - | 2026-12-25 | business
4. the-australian | KPMG International approves financial lifeline to stem partner exodus at Australian branch | approval_licence | kpmg | international | - | 2026-12-24 | business

### G64 · unmerged · held 3 · typed 3 · groupable 3 · pieces straight_news:3

1. advertiser | Steve Smith retirement rumour swirls as struggling Aussies fuel ‘end of an era’ claim | resignation_appointment | steve_smith | smith | kayo_sports | 2026-12-27 | public
2. daily-telegraph | Steve Smith retirement rumour swirls as struggling Aussies fuel ‘end of an era’ claim | resignation_appointment | steve_smith | smith | kayo_sports | 2026-12-27 | public
3. the-west-australian | Speculation surround Australian superstar Steve Smith retiring in Sydney mounting | match_result | steve_smith | mounting | sydney | 2026-12-28 | sport

### G65 · merged · held 4 · typed 4 · groupable 4 · pieces straight_news:4

1. herald-sun | Teen hospitalised with serious injuries after rock thrown through car window in Bentley, Perth | injury | bentley | car | bentley | 2026-12-29 | emergency
2. the-australian | Teen hospitalised with serious injuries after rock thrown through car window in Bentley, Perth | injury | bentley | car | bentley | 2026-12-29 | emergency
3. the-west-australian | Police investigate after teenage car passenger suffers serious head injuries during rock attack in Bentley | injury | bentley | car | bentley | 2026-12-29 | emergency
4. the-west-australian | Teen hospitalised with serious injuries after rock thrown through car window in Bentley, Perth | injury | bentley | car | bentley | 2026-12-29 | emergency

### G66 · unmerged · held 8 · typed 8 · groupable 1 · pieces follow_up:2, straight_news:6

1. advertiser | ‘Insane’: Furious music fans stranded after Beyond The Valley issues late cancellation over extreme heat | weather_event | beyond_the_valley | fire | - | 2026-12-27 | weather
2. courier-mail | ‘Insane’: Furious music fans stranded after Beyond The Valley issues late cancellation over extreme heat | weather_event | beyond_the_valley | fire | - | 2026-12-27 | weather
3. herald-sun | Grim announcement as Beyond The Valley music festival cancels events | announcement | beyond_the_valley | australian | - | 2026-12-27 | public
4. smh | Beyond the Valley festivalgoers stranded as severe weather cancels day 2 | weather_event | beyond_the_valley | beyond | - | 2026-12-28 | weather
5. the-age | Beyond the Valley festivalgoers stranded as severe weather cancels day 2 | weather_event | beyond_the_valley | beyond | - | 2026-12-28 | weather
6. the-west-australian | Beyond The Valley music festival cancels its first two days due to extreme weather | weather_event | beyond_the_valley | severe | - | 2026-12-27 | weather
7. the-west-australian | Beyond The Valley: Perth partyers ‘stranded’ in Melbourne after popular NYE festival cancels first two days | weather_event | melbourne | thousands | melbourne | 2026-12-28 | weather
8. the-west-australian | ‘Insane’: Furious music fans stranded after Beyond The Valley issues late cancellation over extreme heat | weather_event | beyond_the_valley | fire | - | 2026-12-27 | weather

### G67 · merged · held 2 · typed 2 · groupable 2 · pieces straight_news:2

1. herald-sun | Australian box office passes $1bn for first time since 2019 after blockbuster year | business_result | australian_box_office | covid | - | 2026-12-29 | business
2. the-west-australian | Australian box office passes $1bn for first time since 2019 after blockbuster year | business_result | australian_box_office | covid | - | 2026-12-29 | business

### G68 · unmerged · held 2 · typed 0 · groupable 0 · pieces straight_news:2 — **OUT OF REACH**: no fetchable typed record

1. the-australian | Rescuers race to find survivors after deadly building collapse in Germany | closure | - | rescue | germany | - | business
2. the-west-australian | Search for survivors after German building collapse | death | - | three | - | - | emergency

### G69 · unmerged · held 6 · typed 0 · groupable 0 · pieces straight_news:6 — **OUT OF REACH**: no fetchable typed record

1. afr | EV company Janus pulls trucks off the road after ‘thermal event’ | fire | - | fire | moorebank | - | emergency
2. courier-mail | Battery blaze grounds EV truck fleet, $28m wiped off shares | fire | - | ute | - | - | emergency
3. daily-telegraph | Battery blaze grounds EV truck fleet, $28m wiped off shares | fire | - | ute | - | - | emergency
4. herald-sun | Battery blaze grounds EV truck fleet, $28m wiped off shares | fire | - | ute | - | - | emergency
5. mercury | Battery blaze grounds EV truck fleet, $28m wiped off shares | fire | - | ute | - | - | emergency
6. the-australian | EV company grounds entire fleet after truck battery fire | fire | - | ute | - | - | emergency

### G70 · merged · held 9 · typed 9 · groupable 9 · pieces straight_news:9

1. advertiser | Ukraine and Russia hold delicate Christmas ceasefire as both sides exchange war dead | ceasefire | russia_ukraine | ceasefire | - | 2026-12-24 | conflict
2. afr | Christmas truce takes hold in Ukraine, West calls for longer ceasefire | ceasefire | russia_ukraine | missile | ukraine | 2026-12-24 | conflict
3. guardian-au | Ukraine war briefing: Russia has received ‘no other’ truce requests, Putin says, as first ceasefire appears to hold | ceasefire | russia_ukraine | ceasefire | zaporizhzhia | 2026-12-25 | conflict
4. guardian-au | Zelenskyy and European leaders call for Russia-Ukraine ceasefire extension | ceasefire | russia_ukraine | ceasefire | - | 2026-12-24 | conflict
5. herald-sun | Ukraine and Russia hold delicate Christmas ceasefire as both sides exchange war dead | ceasefire | russia_ukraine | ceasefire | - | 2026-12-24 | conflict
6. smh | Fragile ceasefire between Russia and Ukraine appears to hold | ceasefire | russia_ukraine | ceasefire | - | 2026-12-25 | conflict
7. the-age | Fragile ceasefire between Russia and Ukraine appears to hold | ceasefire | russia_ukraine | ceasefire | - | 2026-12-25 | conflict
8. the-australian | Ukraine and Russia say Christmas truce holds despite violations | ceasefire | russia_ukraine | ceasefire | - | 2026-12-24 | conflict
9. the-west-australian | Ukraine, Russia trade blame as Christmas truce begins | ceasefire | russia_ukraine | ceasefire | - | 2026-12-24 | conflict

### G71 · merged · held 2 · typed 2 · groupable 0 · pieces straight_news:2

1. daily-telegraph | Bondi terror attack ruling prompts NSW push to overhaul child crime victim payments | court_ruling | bondi | strike | - | 2026-12-29 | justice
2. herald-sun | Bondi terror attack ruling prompts NSW push to overhaul child crime victim payments | court_ruling | bondi | strike | - | 2026-12-29 | justice

### G72 · unmerged · held 2 · typed 1 · groupable 1 · pieces straight_news:2 — **OUT OF REACH**: only one fetchable typed record

1. afr | Trump trade watchdog urges new tariff hit to Australian lamb | announcement | donald_trump | international | - | 2026-12-24 | public
2. the-west-australian | Australian sheep farmers plead for Anthony Albanese to intervene over looming US lamb tariffs | - | - | australian | - | - | -

### G73 · unmerged · held 5 · typed 0 · groupable 0 · pieces straight_news:5 — **OUT OF REACH**: no fetchable typed record

1. advertiser | In a spin: Aussies’ issue again exposed | - | - | aussies | - | - | -
2. courier-mail | Australia faces spin crisis ahead of India tour after another batting collapse | closure | - | australia | mcg | - | business
3. herald-sun | Australia faces spin crisis ahead of India tour after another batting collapse | closure | - | australia | mcg | - | business
4. the-australian | Australia faces spin crisis ahead of India tour after another batting collapse | closure | - | australia | mcg | - | business
5. the-west-australian | Australia faces spin crisis ahead of India tour after another batting collapse | closure | - | australia | mcg | - | business

### G74 · merged · held 2 · typed 2 · groupable 2 · pieces straight_news:2

1. guardian-au | Boko Haram kills 56 Chadian soldiers amid surge in jihadist violence | death | boko_haram | strike | chad | 2026-12-26 | emergency
2. the-west-australian | Chad vows to pursue Boko Haram militants who killed 56 | death | boko_haram | strike | - | 2026-12-26 | emergency

### G75 · unmerged · held 4 · typed 3 · groupable 3 · pieces straight_news:4

1. advertiser | OUT COLD! Jake Paul v Cedric Doumbe: Highlights | - | - | - | - | - | -
2. guardian-au | Jake Paul vows to fight on after ‘embarrassing’ knockout loss to Doumbé | match_result | jake_paul | concussion | - | 2026-12-26 | sport
3. guardian-au | Jake Paul’s boxing career at a crossroads after brutal knockout by Cédric Doumbé | match_result | jake_paul | frenchman | - | 2026-12-24 | sport
4. the-west-australian | Ex-social media star Paul suffers another brutal defeat | match_result | paul | suffered | - | 2026-12-25 | sport

### G76 · unmerged · held 5 · typed 0 · groupable 0 · pieces opinion:2, straight_news:3 — **OUT OF REACH**: no fetchable typed record

1. guardian-au | At least 21 die in Cameroon stadium crush before show by French rapper Tiakola | death | - | stampede | cameroon | - | emergency
2. smh | ‘People clinging to the walls’: Deadly stampede ahead of French rapper’s concert | death | - | stampede | cameroon | - | emergency
3. the-age | ‘People clinging to the walls’: Deadly stampede ahead of French rapper’s concert | death | - | stampede | cameroon | - | emergency
4. the-australian | Witnesses describe chaos before Cameroon concert crush | death | - | stampede | cameroon | - | emergency
5. the-west-australian | Several die in stampede before rap concert in Cameroon | death | - | stampede | cameroon | - | emergency

### G77 · merged · held 2 · typed 0 · groupable 0 · pieces straight_news:2 — **OUT OF REACH**: no fetchable typed record

1. afr | Wet and chilly Christmas but spirit of giving strong | announcement | - | windy | australia | - | public
2. the-west-australian | Wet and chilly Christmas but spirit of giving strong | announcement | - | windy | australia | - | public

## 2. Field disagreements for every pair inside each unmerged group

Unmerged groups are the 45 genuine groups the current engine does not join. Records are numbered in the order listed in section 1. Field keys: a=action, s=subject, o=object, p=place, d=day, k=event_kind. A field is listed only when it differs (one side missing counts as a difference; both missing does not).

|G|Pair|Fields|
|---:|---|---|
|1|1-2|none|
|1|1-3|none|
|1|1-4|sopd|
|1|1-5|none|
|1|1-6|sopd|
|1|1-7|sopd|
|1|2-3|none|
|1|2-4|sopd|
|1|2-5|none|
|1|2-6|sopd|
|1|2-7|sopd|
|1|3-4|sopd|
|1|3-5|none|
|1|3-6|sopd|
|1|3-7|sopd|
|1|4-5|sopd|
|1|4-6|none|
|1|4-7|none|
|1|5-6|sopd|
|1|5-7|sopd|
|1|6-7|none|
|3|1-2|asodk|
|3|1-3|asodk|
|3|2-3|o|
|4|1-2|sod|
|4|1-3|none|
|4|1-4|o|
|4|2-3|sod|
|4|2-4|sod|
|4|3-4|o|
|5|1-2|asopd|
|5|1-3|asdk|
|5|1-4|aspdk|
|5|1-5|aok|
|5|1-6|aok|
|5|1-7|asdk|
|5|1-8|spd|
|5|1-9|ak|
|5|2-3|aopdk|
|5|2-4|asopdk|
|5|2-5|aspdk|
|5|2-6|aspdk|
|5|2-7|aopdk|
|5|2-8|aod|
|5|2-9|asopdk|
|5|3-4|spd|
|5|3-5|sod|
|5|3-6|sod|
|5|3-7|none|
|5|3-8|apk|
|5|3-9|sd|
|5|4-5|sopd|
|5|4-6|sopd|
|5|4-7|spd|
|5|4-8|aspdk|
|5|4-9|spd|
|5|5-6|none|
|5|5-7|sod|
|5|5-8|asopdk|
|5|5-9|o|
|5|6-7|sod|
|5|6-8|asopdk|
|5|6-9|o|
|5|7-8|apk|
|5|7-9|sd|
|5|8-9|aspdk|
|6|1-2|none|
|6|1-3|ap|
|6|1-4|none|
|6|2-3|ap|
|6|2-4|none|
|6|3-4|ap|
|7|1-2|aok|
|10|1-2|none|
|10|1-3|spd|
|10|1-4|ak|
|10|1-5|ak|
|10|1-6|ak|
|10|1-7|none|
|10|1-8|none|
|10|2-3|spd|
|10|2-4|ak|
|10|2-5|ak|
|10|2-6|ak|
|10|2-7|none|
|10|2-8|none|
|10|3-4|aspdk|
|10|3-5|aspdk|
|10|3-6|aspdk|
|10|3-7|spd|
|10|3-8|spd|
|10|4-5|none|
|10|4-6|none|
|10|4-7|ak|
|10|4-8|ak|
|10|5-6|none|
|10|5-7|ak|
|10|5-8|ak|
|10|6-7|ak|
|10|6-8|ak|
|10|7-8|none|
|12|1-2|sopd|
|12|1-3|sopd|
|12|1-4|sod|
|12|1-5|sopd|
|12|2-3|op|
|12|2-4|sopd|
|12|2-5|sopd|
|12|3-4|sopd|
|12|3-5|sd|
|12|4-5|op|
|13|1-2|p|
|17|1-2|none|
|17|1-3|ap|
|17|1-4|ad|
|17|1-5|ad|
|17|1-6|spd|
|17|1-7|spd|
|17|1-8|none|
|17|1-9|none|
|17|2-3|ap|
|17|2-4|ad|
|17|2-5|ad|
|17|2-6|spd|
|17|2-7|spd|
|17|2-8|none|
|17|2-9|none|
|17|3-4|apd|
|17|3-5|apd|
|17|3-6|asd|
|17|3-7|asd|
|17|3-8|ap|
|17|3-9|ap|
|17|4-5|none|
|17|4-6|aspd|
|17|4-7|aspd|
|17|4-8|ad|
|17|4-9|ad|
|17|5-6|aspd|
|17|5-7|aspd|
|17|5-8|ad|
|17|5-9|ad|
|17|6-7|none|
|17|6-8|spd|
|17|6-9|spd|
|17|7-8|spd|
|17|7-9|spd|
|17|8-9|none|
|18|1-2|none|
|18|1-3|none|
|18|1-4|none|
|18|1-5|none|
|18|1-6|asod|
|18|2-3|none|
|18|2-4|none|
|18|2-5|none|
|18|2-6|asod|
|18|3-4|none|
|18|3-5|none|
|18|3-6|asod|
|18|4-5|none|
|18|4-6|asod|
|18|5-6|asod|
|20|1-2|aok|
|20|1-3|aok|
|20|1-4|none|
|20|2-3|none|
|20|2-4|aok|
|20|3-4|aok|
|21|1-2|o|
|21|1-3|o|
|21|1-4|o|
|21|1-5|o|
|21|1-6|asodk|
|21|2-3|o|
|21|2-4|o|
|21|2-5|o|
|21|2-6|asodk|
|21|3-4|none|
|21|3-5|o|
|21|3-6|asodk|
|21|4-5|o|
|21|4-6|asodk|
|21|5-6|asodk|
|23|1-2|pd|
|23|1-3|asdk|
|23|2-3|aspdk|
|27|1-2|p|
|28|1-2|so|
|28|1-3|ad|
|28|1-4|aopd|
|28|1-5|aok|
|28|1-6|none|
|28|1-7|s|
|28|1-8|s|
|28|1-9|s|
|28|1-10|ao|
|28|1-11|aop|
|28|1-12|s|
|28|1-13|asd|
|28|1-14|s|
|28|1-15|so|
|28|1-16|sp|
|28|1-17|aop|
|28|1-18|aok|
|28|1-19|s|
|28|1-20|s|
|28|1-21|so|
|28|1-22|aok|
|28|1-23|ad|
|28|1-24|d|
|28|1-25|aspd|
|28|1-26|ad|
|28|1-27|d|
|28|1-28|aspd|
|28|1-29|s|
|28|1-30|p|
|28|1-31|sp|
|28|1-32|aok|
|28|1-33|s|
|28|1-34|aop|
|28|1-35|ad|
|28|1-36|ad|
|28|1-37|p|
|28|1-38|asd|
|28|1-39|sp|
|28|1-40|ad|
|28|2-3|asod|
|28|2-4|asopd|
|28|2-5|asok|
|28|2-6|so|
|28|2-7|o|
|28|2-8|o|
|28|2-9|o|
|28|2-10|aso|
|28|2-11|asop|
|28|2-12|o|
|28|2-13|asod|
|28|2-14|o|
|28|2-15|none|
|28|2-16|op|
|28|2-17|asop|
|28|2-18|asok|
|28|2-19|o|
|28|2-20|o|
|28|2-21|none|
|28|2-22|asok|
|28|2-23|asod|
|28|2-24|sod|
|28|2-25|asopd|
|28|2-26|asod|
|28|2-27|sod|
|28|2-28|asopd|
|28|2-29|o|
|28|2-30|sop|
|28|2-31|op|
|28|2-32|asok|
|28|2-33|o|
|28|2-34|asop|
|28|2-35|asod|
|28|2-36|asod|
|28|2-37|sop|
|28|2-38|asod|
|28|2-39|op|
|28|2-40|asod|
|28|3-4|op|
|28|3-5|aodk|
|28|3-6|ad|
|28|3-7|asd|
|28|3-8|asd|
|28|3-9|asd|
|28|3-10|od|
|28|3-11|opd|
|28|3-12|asd|
|28|3-13|sd|
|28|3-14|asd|
|28|3-15|asod|
|28|3-16|aspd|
|28|3-17|opd|
|28|3-18|aodk|
|28|3-19|asd|
|28|3-20|asd|
|28|3-21|asod|
|28|3-22|aodk|
|28|3-23|none|
|28|3-24|a|
|28|3-25|asp|
|28|3-26|none|
|28|3-27|a|
|28|3-28|asp|
|28|3-29|asd|
|28|3-30|apd|
|28|3-31|aspd|
|28|3-32|aodk|
|28|3-33|asd|
|28|3-34|opd|
|28|3-35|none|
|28|3-36|none|
|28|3-37|apd|
|28|3-38|sd|
|28|3-39|aspd|
|28|3-40|none|
|28|4-5|aopdk|
|28|4-6|aopd|
|28|4-7|asopd|
|28|4-8|asopd|
|28|4-9|asopd|
|28|4-10|opd|
|28|4-11|opd|
|28|4-12|asopd|
|28|4-13|sopd|
|28|4-14|asopd|
|28|4-15|asopd|
|28|4-16|asopd|
|28|4-17|opd|
|28|4-18|aopdk|
|28|4-19|asopd|
|28|4-20|asopd|
|28|4-21|asopd|
|28|4-22|aopdk|
|28|4-23|op|
|28|4-24|aop|
|28|4-25|asop|
|28|4-26|op|
|28|4-27|aop|
|28|4-28|asop|
|28|4-29|asopd|
|28|4-30|aopd|
|28|4-31|asopd|
|28|4-32|aopdk|
|28|4-33|asopd|
|28|4-34|opd|
|28|4-35|op|
|28|4-36|op|
|28|4-37|aopd|
|28|4-38|sopd|
|28|4-39|asopd|
|28|4-40|op|
|28|5-6|aok|
|28|5-7|asok|
|28|5-8|asok|
|28|5-9|asok|
|28|5-10|aok|
|28|5-11|aopk|
|28|5-12|asok|
|28|5-13|asodk|
|28|5-14|asok|
|28|5-15|asok|
|28|5-16|asopk|
|28|5-17|aopk|
|28|5-18|none|
|28|5-19|asok|
|28|5-20|asok|
|28|5-21|asok|
|28|5-22|none|
|28|5-23|aodk|
|28|5-24|aodk|
|28|5-25|asopdk|
|28|5-26|aodk|
|28|5-27|aodk|
|28|5-28|asopdk|
|28|5-29|asok|
|28|5-30|aopk|
|28|5-31|asopk|
|28|5-32|none|
|28|5-33|asok|
|28|5-34|aopk|
|28|5-35|aodk|
|28|5-36|aodk|
|28|5-37|aopk|
|28|5-38|asodk|
|28|5-39|asopk|
|28|5-40|aodk|
|28|6-7|s|
|28|6-8|s|
|28|6-9|s|
|28|6-10|ao|
|28|6-11|aop|
|28|6-12|s|
|28|6-13|asd|
|28|6-14|s|
|28|6-15|so|
|28|6-16|sp|
|28|6-17|aop|
|28|6-18|aok|
|28|6-19|s|
|28|6-20|s|
|28|6-21|so|
|28|6-22|aok|
|28|6-23|ad|
|28|6-24|d|
|28|6-25|aspd|
|28|6-26|ad|
|28|6-27|d|
|28|6-28|aspd|
|28|6-29|s|
|28|6-30|p|
|28|6-31|sp|
|28|6-32|aok|
|28|6-33|s|
|28|6-34|aop|
|28|6-35|ad|
|28|6-36|ad|
|28|6-37|p|
|28|6-38|asd|
|28|6-39|sp|
|28|6-40|ad|
|28|7-8|none|
|28|7-9|none|
|28|7-10|aso|
|28|7-11|asop|
|28|7-12|none|
|28|7-13|asd|
|28|7-14|none|
|28|7-15|o|
|28|7-16|p|
|28|7-17|asop|
|28|7-18|asok|
|28|7-19|none|
|28|7-20|none|
|28|7-21|o|
|28|7-22|asok|
|28|7-23|asd|
|28|7-24|sd|
|28|7-25|aspd|
|28|7-26|asd|
|28|7-27|sd|
|28|7-28|aspd|
|28|7-29|none|
|28|7-30|sp|
|28|7-31|p|
|28|7-32|asok|
|28|7-33|none|
|28|7-34|asop|
|28|7-35|asd|
|28|7-36|asd|
|28|7-37|sp|
|28|7-38|asd|
|28|7-39|p|
|28|7-40|asd|
|28|8-9|none|
|28|8-10|aso|
|28|8-11|asop|
|28|8-12|none|
|28|8-13|asd|
|28|8-14|none|
|28|8-15|o|
|28|8-16|p|
|28|8-17|asop|
|28|8-18|asok|
|28|8-19|none|
|28|8-20|none|
|28|8-21|o|
|28|8-22|asok|
|28|8-23|asd|
|28|8-24|sd|
|28|8-25|aspd|
|28|8-26|asd|
|28|8-27|sd|
|28|8-28|aspd|
|28|8-29|none|
|28|8-30|sp|
|28|8-31|p|
|28|8-32|asok|
|28|8-33|none|
|28|8-34|asop|
|28|8-35|asd|
|28|8-36|asd|
|28|8-37|sp|
|28|8-38|asd|
|28|8-39|p|
|28|8-40|asd|
|28|9-10|aso|
|28|9-11|asop|
|28|9-12|none|
|28|9-13|asd|
|28|9-14|none|
|28|9-15|o|
|28|9-16|p|
|28|9-17|asop|
|28|9-18|asok|
|28|9-19|none|
|28|9-20|none|
|28|9-21|o|
|28|9-22|asok|
|28|9-23|asd|
|28|9-24|sd|
|28|9-25|aspd|
|28|9-26|asd|
|28|9-27|sd|
|28|9-28|aspd|
|28|9-29|none|
|28|9-30|sp|
|28|9-31|p|
|28|9-32|asok|
|28|9-33|none|
|28|9-34|asop|
|28|9-35|asd|
|28|9-36|asd|
|28|9-37|sp|
|28|9-38|asd|
|28|9-39|p|
|28|9-40|asd|
|28|10-11|p|
|28|10-12|aso|
|28|10-13|sod|
|28|10-14|aso|
|28|10-15|aso|
|28|10-16|asop|
|28|10-17|p|
|28|10-18|aok|
|28|10-19|aso|
|28|10-20|aso|
|28|10-21|aso|
|28|10-22|aok|
|28|10-23|od|
|28|10-24|aod|
|28|10-25|asopd|
|28|10-26|od|
|28|10-27|aod|
|28|10-28|asopd|
|28|10-29|aso|
|28|10-30|aop|
|28|10-31|asop|
|28|10-32|aok|
|28|10-33|aso|
|28|10-34|op|
|28|10-35|od|
|28|10-36|od|
|28|10-37|aop|
|28|10-38|sod|
|28|10-39|asop|
|28|10-40|od|
|28|11-12|asop|
|28|11-13|sopd|
|28|11-14|asop|
|28|11-15|asop|
|28|11-16|asop|
|28|11-17|none|
|28|11-18|aopk|
|28|11-19|asop|
|28|11-20|asop|
|28|11-21|asop|
|28|11-22|aopk|
|28|11-23|opd|
|28|11-24|aopd|
|28|11-25|asopd|
|28|11-26|opd|
|28|11-27|aopd|
|28|11-28|asopd|
|28|11-29|asop|
|28|11-30|aop|
|28|11-31|asop|
|28|11-32|aopk|
|28|11-33|asop|
|28|11-34|op|
|28|11-35|opd|
|28|11-36|opd|
|28|11-37|aop|
|28|11-38|sopd|
|28|11-39|asop|
|28|11-40|opd|
|28|12-13|asd|
|28|12-14|none|
|28|12-15|o|
|28|12-16|p|
|28|12-17|asop|
|28|12-18|asok|
|28|12-19|none|
|28|12-20|none|
|28|12-21|o|
|28|12-22|asok|
|28|12-23|asd|
|28|12-24|sd|
|28|12-25|aspd|
|28|12-26|asd|
|28|12-27|sd|
|28|12-28|aspd|
|28|12-29|none|
|28|12-30|sp|
|28|12-31|p|
|28|12-32|asok|
|28|12-33|none|
|28|12-34|asop|
|28|12-35|asd|
|28|12-36|asd|
|28|12-37|sp|
|28|12-38|asd|
|28|12-39|p|
|28|12-40|asd|
|28|13-14|asd|
|28|13-15|asod|
|28|13-16|aspd|
|28|13-17|sopd|
|28|13-18|asodk|
|28|13-19|asd|
|28|13-20|asd|
|28|13-21|asod|
|28|13-22|asodk|
|28|13-23|sd|
|28|13-24|asd|
|28|13-25|aspd|
|28|13-26|sd|
|28|13-27|asd|
|28|13-28|aspd|
|28|13-29|asd|
|28|13-30|aspd|
|28|13-31|aspd|
|28|13-32|asodk|
|28|13-33|asd|
|28|13-34|sopd|
|28|13-35|sd|
|28|13-36|sd|
|28|13-37|aspd|
|28|13-38|none|
|28|13-39|aspd|
|28|13-40|sd|
|28|14-15|o|
|28|14-16|p|
|28|14-17|asop|
|28|14-18|asok|
|28|14-19|none|
|28|14-20|none|
|28|14-21|o|
|28|14-22|asok|
|28|14-23|asd|
|28|14-24|sd|
|28|14-25|aspd|
|28|14-26|asd|
|28|14-27|sd|
|28|14-28|aspd|
|28|14-29|none|
|28|14-30|sp|
|28|14-31|p|
|28|14-32|asok|
|28|14-33|none|
|28|14-34|asop|
|28|14-35|asd|
|28|14-36|asd|
|28|14-37|sp|
|28|14-38|asd|
|28|14-39|p|
|28|14-40|asd|
|28|15-16|op|
|28|15-17|asop|
|28|15-18|asok|
|28|15-19|o|
|28|15-20|o|
|28|15-21|none|
|28|15-22|asok|
|28|15-23|asod|
|28|15-24|sod|
|28|15-25|asopd|
|28|15-26|asod|
|28|15-27|sod|
|28|15-28|asopd|
|28|15-29|o|
|28|15-30|sop|
|28|15-31|op|
|28|15-32|asok|
|28|15-33|o|
|28|15-34|asop|
|28|15-35|asod|
|28|15-36|asod|
|28|15-37|sop|
|28|15-38|asod|
|28|15-39|op|
|28|15-40|asod|
|28|16-17|asop|
|28|16-18|asopk|
|28|16-19|p|
|28|16-20|p|
|28|16-21|op|
|28|16-22|asopk|
|28|16-23|aspd|
|28|16-24|spd|
|28|16-25|asd|
|28|16-26|aspd|
|28|16-27|spd|
|28|16-28|asd|
|28|16-29|p|
|28|16-30|sp|
|28|16-31|none|
|28|16-32|asopk|
|28|16-33|p|
|28|16-34|aso|
|28|16-35|aspd|
|28|16-36|aspd|
|28|16-37|s|
|28|16-38|aspd|
|28|16-39|none|
|28|16-40|aspd|
|28|17-18|aopk|
|28|17-19|asop|
|28|17-20|asop|
|28|17-21|asop|
|28|17-22|aopk|
|28|17-23|opd|
|28|17-24|aopd|
|28|17-25|asopd|
|28|17-26|opd|
|28|17-27|aopd|
|28|17-28|asopd|
|28|17-29|asop|
|28|17-30|aop|
|28|17-31|asop|
|28|17-32|aopk|
|28|17-33|asop|
|28|17-34|op|
|28|17-35|opd|
|28|17-36|opd|
|28|17-37|aop|
|28|17-38|sopd|
|28|17-39|asop|
|28|17-40|opd|
|28|18-19|asok|
|28|18-20|asok|
|28|18-21|asok|
|28|18-22|none|
|28|18-23|aodk|
|28|18-24|aodk|
|28|18-25|asopdk|
|28|18-26|aodk|
|28|18-27|aodk|
|28|18-28|asopdk|
|28|18-29|asok|
|28|18-30|aopk|
|28|18-31|asopk|
|28|18-32|none|
|28|18-33|asok|
|28|18-34|aopk|
|28|18-35|aodk|
|28|18-36|aodk|
|28|18-37|aopk|
|28|18-38|asodk|
|28|18-39|asopk|
|28|18-40|aodk|
|28|19-20|none|
|28|19-21|o|
|28|19-22|asok|
|28|19-23|asd|
|28|19-24|sd|
|28|19-25|aspd|
|28|19-26|asd|
|28|19-27|sd|
|28|19-28|aspd|
|28|19-29|none|
|28|19-30|sp|
|28|19-31|p|
|28|19-32|asok|
|28|19-33|none|
|28|19-34|asop|
|28|19-35|asd|
|28|19-36|asd|
|28|19-37|sp|
|28|19-38|asd|
|28|19-39|p|
|28|19-40|asd|
|28|20-21|o|
|28|20-22|asok|
|28|20-23|asd|
|28|20-24|sd|
|28|20-25|aspd|
|28|20-26|asd|
|28|20-27|sd|
|28|20-28|aspd|
|28|20-29|none|
|28|20-30|sp|
|28|20-31|p|
|28|20-32|asok|
|28|20-33|none|
|28|20-34|asop|
|28|20-35|asd|
|28|20-36|asd|
|28|20-37|sp|
|28|20-38|asd|
|28|20-39|p|
|28|20-40|asd|
|28|21-22|asok|
|28|21-23|asod|
|28|21-24|sod|
|28|21-25|asopd|
|28|21-26|asod|
|28|21-27|sod|
|28|21-28|asopd|
|28|21-29|o|
|28|21-30|sop|
|28|21-31|op|
|28|21-32|asok|
|28|21-33|o|
|28|21-34|asop|
|28|21-35|asod|
|28|21-36|asod|
|28|21-37|sop|
|28|21-38|asod|
|28|21-39|op|
|28|21-40|asod|
|28|22-23|aodk|
|28|22-24|aodk|
|28|22-25|asopdk|
|28|22-26|aodk|
|28|22-27|aodk|
|28|22-28|asopdk|
|28|22-29|asok|
|28|22-30|aopk|
|28|22-31|asopk|
|28|22-32|none|
|28|22-33|asok|
|28|22-34|aopk|
|28|22-35|aodk|
|28|22-36|aodk|
|28|22-37|aopk|
|28|22-38|asodk|
|28|22-39|asopk|
|28|22-40|aodk|
|28|23-24|a|
|28|23-25|asp|
|28|23-26|none|
|28|23-27|a|
|28|23-28|asp|
|28|23-29|asd|
|28|23-30|apd|
|28|23-31|aspd|
|28|23-32|aodk|
|28|23-33|asd|
|28|23-34|opd|
|28|23-35|none|
|28|23-36|none|
|28|23-37|apd|
|28|23-38|sd|
|28|23-39|aspd|
|28|23-40|none|
|28|24-25|asp|
|28|24-26|a|
|28|24-27|none|
|28|24-28|asp|
|28|24-29|sd|
|28|24-30|pd|
|28|24-31|spd|
|28|24-32|aodk|
|28|24-33|sd|
|28|24-34|aopd|
|28|24-35|a|
|28|24-36|a|
|28|24-37|pd|
|28|24-38|asd|
|28|24-39|spd|
|28|24-40|a|
|28|25-26|asp|
|28|25-27|asp|
|28|25-28|none|
|28|25-29|aspd|
|28|25-30|aspd|
|28|25-31|asd|
|28|25-32|asopdk|
|28|25-33|aspd|
|28|25-34|asod|
|28|25-35|asp|
|28|25-36|asp|
|28|25-37|asd|
|28|25-38|aspd|
|28|25-39|asd|
|28|25-40|asp|
|28|26-27|a|
|28|26-28|asp|
|28|26-29|asd|
|28|26-30|apd|
|28|26-31|aspd|
|28|26-32|aodk|
|28|26-33|asd|
|28|26-34|opd|
|28|26-35|none|
|28|26-36|none|
|28|26-37|apd|
|28|26-38|sd|
|28|26-39|aspd|
|28|26-40|none|
|28|27-28|asp|
|28|27-29|sd|
|28|27-30|pd|
|28|27-31|spd|
|28|27-32|aodk|
|28|27-33|sd|
|28|27-34|aopd|
|28|27-35|a|
|28|27-36|a|
|28|27-37|pd|
|28|27-38|asd|
|28|27-39|spd|
|28|27-40|a|
|28|28-29|aspd|
|28|28-30|aspd|
|28|28-31|asd|
|28|28-32|asopdk|
|28|28-33|aspd|
|28|28-34|asod|
|28|28-35|asp|
|28|28-36|asp|
|28|28-37|asd|
|28|28-38|aspd|
|28|28-39|asd|
|28|28-40|asp|
|28|29-30|sp|
|28|29-31|p|
|28|29-32|asok|
|28|29-33|none|
|28|29-34|asop|
|28|29-35|asd|
|28|29-36|asd|
|28|29-37|sp|
|28|29-38|asd|
|28|29-39|p|
|28|29-40|asd|
|28|30-31|sp|
|28|30-32|aopk|
|28|30-33|sp|
|28|30-34|aop|
|28|30-35|apd|
|28|30-36|apd|
|28|30-37|p|
|28|30-38|aspd|
|28|30-39|sp|
|28|30-40|apd|
|28|31-32|asopk|
|28|31-33|p|
|28|31-34|aso|
|28|31-35|aspd|
|28|31-36|aspd|
|28|31-37|s|
|28|31-38|aspd|
|28|31-39|none|
|28|31-40|aspd|
|28|32-33|asok|
|28|32-34|aopk|
|28|32-35|aodk|
|28|32-36|aodk|
|28|32-37|aopk|
|28|32-38|asodk|
|28|32-39|asopk|
|28|32-40|aodk|
|28|33-34|asop|
|28|33-35|asd|
|28|33-36|asd|
|28|33-37|sp|
|28|33-38|asd|
|28|33-39|p|
|28|33-40|asd|
|28|34-35|opd|
|28|34-36|opd|
|28|34-37|ao|
|28|34-38|sopd|
|28|34-39|aso|
|28|34-40|opd|
|28|35-36|none|
|28|35-37|apd|
|28|35-38|sd|
|28|35-39|aspd|
|28|35-40|none|
|28|36-37|apd|
|28|36-38|sd|
|28|36-39|aspd|
|28|36-40|none|
|28|37-38|aspd|
|28|37-39|s|
|28|37-40|apd|
|28|38-39|aspd|
|28|38-40|sd|
|28|39-40|aspd|
|29|1-2|aopk|
|30|1-2|ak|
|30|1-3|apk|
|30|1-4|apk|
|30|1-5|ak|
|30|2-3|p|
|30|2-4|p|
|30|2-5|none|
|30|3-4|none|
|30|3-5|p|
|30|4-5|p|
|31|1-2|od|
|31|1-3|aod|
|31|1-4|op|
|31|1-5|d|
|31|1-6|op|
|31|1-7|od|
|31|1-8|o|
|31|1-9|d|
|31|1-10|op|
|31|1-11|d|
|31|1-12|asodk|
|31|1-13|od|
|31|1-14|asodk|
|31|1-15|od|
|31|1-16|asodk|
|31|1-17|asodk|
|31|1-18|o|
|31|1-19|od|
|31|2-3|a|
|31|2-4|opd|
|31|2-5|o|
|31|2-6|opd|
|31|2-7|o|
|31|2-8|od|
|31|2-9|o|
|31|2-10|opd|
|31|2-11|o|
|31|2-12|asodk|
|31|2-13|o|
|31|2-14|asodk|
|31|2-15|o|
|31|2-16|asodk|
|31|2-17|asodk|
|31|2-18|od|
|31|2-19|o|
|31|3-4|aopd|
|31|3-5|ao|
|31|3-6|aopd|
|31|3-7|ao|
|31|3-8|aod|
|31|3-9|ao|
|31|3-10|aopd|
|31|3-11|ao|
|31|3-12|asodk|
|31|3-13|ao|
|31|3-14|asodk|
|31|3-15|ao|
|31|3-16|asodk|
|31|3-17|asodk|
|31|3-18|aod|
|31|3-19|ao|
|31|4-5|opd|
|31|4-6|none|
|31|4-7|opd|
|31|4-8|op|
|31|4-9|opd|
|31|4-10|none|
|31|4-11|opd|
|31|4-12|asopdk|
|31|4-13|opd|
|31|4-14|asopdk|
|31|4-15|opd|
|31|4-16|asopdk|
|31|4-17|asopdk|
|31|4-18|op|
|31|4-19|pd|
|31|5-6|opd|
|31|5-7|o|
|31|5-8|od|
|31|5-9|none|
|31|5-10|opd|
|31|5-11|none|
|31|5-12|asodk|
|31|5-13|o|
|31|5-14|asodk|
|31|5-15|o|
|31|5-16|asodk|
|31|5-17|asodk|
|31|5-18|od|
|31|5-19|o|
|31|6-7|opd|
|31|6-8|op|
|31|6-9|opd|
|31|6-10|none|
|31|6-11|opd|
|31|6-12|asopdk|
|31|6-13|opd|
|31|6-14|asopdk|
|31|6-15|opd|
|31|6-16|asopdk|
|31|6-17|asopdk|
|31|6-18|op|
|31|6-19|pd|
|31|7-8|d|
|31|7-9|o|
|31|7-10|opd|
|31|7-11|o|
|31|7-12|asodk|
|31|7-13|o|
|31|7-14|asodk|
|31|7-15|o|
|31|7-16|asodk|
|31|7-17|asodk|
|31|7-18|od|
|31|7-19|o|
|31|8-9|od|
|31|8-10|op|
|31|8-11|od|
|31|8-12|asodk|
|31|8-13|od|
|31|8-14|asodk|
|31|8-15|od|
|31|8-16|asodk|
|31|8-17|asodk|
|31|8-18|o|
|31|8-19|od|
|31|9-10|opd|
|31|9-11|none|
|31|9-12|asodk|
|31|9-13|o|
|31|9-14|asodk|
|31|9-15|o|
|31|9-16|asodk|
|31|9-17|asodk|
|31|9-18|od|
|31|9-19|o|
|31|10-11|opd|
|31|10-12|asopdk|
|31|10-13|opd|
|31|10-14|asopdk|
|31|10-15|opd|
|31|10-16|asopdk|
|31|10-17|asopdk|
|31|10-18|op|
|31|10-19|pd|
|31|11-12|asodk|
|31|11-13|o|
|31|11-14|asodk|
|31|11-15|o|
|31|11-16|asodk|
|31|11-17|asodk|
|31|11-18|od|
|31|11-19|o|
|31|12-13|asodk|
|31|12-14|none|
|31|12-15|asodk|
|31|12-16|o|
|31|12-17|o|
|31|12-18|asodk|
|31|12-19|asodk|
|31|13-14|asodk|
|31|13-15|none|
|31|13-16|asodk|
|31|13-17|asodk|
|31|13-18|od|
|31|13-19|o|
|31|14-15|asodk|
|31|14-16|o|
|31|14-17|o|
|31|14-18|asodk|
|31|14-19|asodk|
|31|15-16|asodk|
|31|15-17|asodk|
|31|15-18|od|
|31|15-19|o|
|31|16-17|o|
|31|16-18|asodk|
|31|16-19|asodk|
|31|17-18|asodk|
|31|17-19|asodk|
|31|18-19|od|
|33|1-2|sopd|
|35|1-2|od|
|35|1-3|d|
|35|1-4|asodk|
|35|2-3|o|
|35|2-4|asok|
|35|3-4|asok|
|38|1-2|sod|
|38|1-3|sd|
|38|1-4|sopd|
|38|2-3|o|
|38|2-4|opd|
|38|3-4|opd|
|40|1-2|so|
|40|1-3|o|
|40|1-4|so|
|40|1-5|so|
|40|1-6|so|
|40|2-3|so|
|40|2-4|none|
|40|2-5|none|
|40|2-6|o|
|40|3-4|so|
|40|3-5|so|
|40|3-6|so|
|40|4-5|none|
|40|4-6|o|
|40|5-6|o|
|42|1-2|asodk|
|42|1-3|asodk|
|42|2-3|none|
|43|1-2|aopk|
|43|1-3|asopdk|
|43|2-3|asopdk|
|44|1-2|none|
|44|1-3|none|
|44|1-4|asod|
|44|1-5|asodk|
|44|1-6|opd|
|44|1-7|od|
|44|2-3|none|
|44|2-4|asod|
|44|2-5|asodk|
|44|2-6|opd|
|44|2-7|od|
|44|3-4|asod|
|44|3-5|asodk|
|44|3-6|opd|
|44|3-7|od|
|44|4-5|aok|
|44|4-6|asopd|
|44|4-7|asod|
|44|5-6|aspdk|
|44|5-7|asodk|
|44|6-7|op|
|46|1-2|none|
|46|1-3|none|
|46|1-4|none|
|46|1-5|o|
|46|1-6|o|
|46|1-7|o|
|46|2-3|none|
|46|2-4|none|
|46|2-5|o|
|46|2-6|o|
|46|2-7|o|
|46|3-4|none|
|46|3-5|o|
|46|3-6|o|
|46|3-7|o|
|46|4-5|o|
|46|4-6|o|
|46|4-7|o|
|46|5-6|none|
|46|5-7|none|
|46|6-7|none|
|48|1-2|sopd|
|48|1-3|sopd|
|48|1-4|sopd|
|48|1-5|sop|
|48|1-6|sopd|
|48|1-7|p|
|48|2-3|od|
|48|2-4|sod|
|48|2-5|sod|
|48|2-6|op|
|48|2-7|sod|
|48|3-4|so|
|48|3-5|sod|
|48|3-6|opd|
|48|3-7|sod|
|48|4-5|od|
|48|4-6|sopd|
|48|4-7|sod|
|48|5-6|sopd|
|48|5-7|so|
|48|6-7|sopd|
|49|1-2|sod|
|51|1-2|aok|
|51|1-3|ak|
|51|1-4|asdk|
|51|1-5|sod|
|51|1-6|none|
|51|1-7|none|
|51|1-8|none|
|51|2-3|o|
|51|2-4|asodk|
|51|2-5|asodk|
|51|2-6|aok|
|51|2-7|aok|
|51|2-8|aok|
|51|3-4|asdk|
|51|3-5|asodk|
|51|3-6|ak|
|51|3-7|ak|
|51|3-8|ak|
|51|4-5|aok|
|51|4-6|asdk|
|51|4-7|asdk|
|51|4-8|asdk|
|51|5-6|sod|
|51|5-7|sod|
|51|5-8|sod|
|51|6-7|none|
|51|6-8|none|
|51|7-8|none|
|55|1-2|asopdk|
|55|1-3|asodk|
|55|1-4|asdk|
|55|1-5|asdk|
|55|1-6|o|
|55|1-7|asodk|
|55|1-8|o|
|55|1-9|asodk|
|55|1-10|o|
|55|1-11|ak|
|55|1-12|asodk|
|55|1-13|asopdk|
|55|1-14|asodk|
|55|2-3|asopk|
|55|2-4|sop|
|55|2-5|sop|
|55|2-6|asopdk|
|55|2-7|sop|
|55|2-8|asopdk|
|55|2-9|sop|
|55|2-10|asopdk|
|55|2-11|asopdk|
|55|2-12|sop|
|55|2-13|aok|
|55|2-14|asopk|
|55|3-4|aok|
|55|3-5|aok|
|55|3-6|asodk|
|55|3-7|asok|
|55|3-8|asodk|
|55|3-9|asok|
|55|3-10|asodk|
|55|3-11|sod|
|55|3-12|asok|
|55|3-13|asopk|
|55|3-14|o|
|55|4-5|none|
|55|4-6|asodk|
|55|4-7|so|
|55|4-8|asodk|
|55|4-9|so|
|55|4-10|asodk|
|55|4-11|asdk|
|55|4-12|so|
|55|4-13|asopk|
|55|4-14|aok|
|55|5-6|asodk|
|55|5-7|so|
|55|5-8|asodk|
|55|5-9|so|
|55|5-10|asodk|
|55|5-11|asdk|
|55|5-12|so|
|55|5-13|asopk|
|55|5-14|aok|
|55|6-7|asodk|
|55|6-8|none|
|55|6-9|asodk|
|55|6-10|o|
|55|6-11|aok|
|55|6-12|asodk|
|55|6-13|asopdk|
|55|6-14|asodk|
|55|7-8|asodk|
|55|7-9|none|
|55|7-10|asodk|
|55|7-11|asodk|
|55|7-12|so|
|55|7-13|asopk|
|55|7-14|asok|
|55|8-9|asodk|
|55|8-10|o|
|55|8-11|aok|
|55|8-12|asodk|
|55|8-13|asopdk|
|55|8-14|asodk|
|55|9-10|asodk|
|55|9-11|asodk|
|55|9-12|so|
|55|9-13|asopk|
|55|9-14|asok|
|55|10-11|aok|
|55|10-12|asodk|
|55|10-13|asopdk|
|55|10-14|asodk|
|55|11-12|asodk|
|55|11-13|asopdk|
|55|11-14|sod|
|55|12-13|asopk|
|55|12-14|asok|
|55|13-14|asopk|
|56|1-2|none|
|56|1-3|none|
|56|1-4|none|
|56|1-5|aspdk|
|56|1-6|aspdk|
|56|1-7|aspdk|
|56|2-3|none|
|56|2-4|none|
|56|2-5|aspdk|
|56|2-6|aspdk|
|56|2-7|aspdk|
|56|3-4|none|
|56|3-5|aspdk|
|56|3-6|aspdk|
|56|3-7|aspdk|
|56|4-5|aspdk|
|56|4-6|aspdk|
|56|4-7|aspdk|
|56|5-6|none|
|56|5-7|none|
|56|6-7|none|
|57|1-2|aok|
|57|1-3|aok|
|57|1-4|sod|
|57|1-5|aok|
|57|2-3|aok|
|57|2-4|asodk|
|57|2-5|aok|
|57|3-4|asodk|
|57|3-5|o|
|57|4-5|asdk|
|58|1-2|none|
|58|1-3|asodk|
|58|2-3|asodk|
|59|1-2|sod|
|61|1-2|asopdk|
|61|1-3|aopdk|
|61|1-4|aopk|
|61|1-5|op|
|61|1-6|asop|
|61|1-7|asopk|
|61|2-3|asopdk|
|61|2-4|asopdk|
|61|2-5|asodk|
|61|2-6|asodk|
|61|2-7|asodk|
|61|3-4|adk|
|61|3-5|apdk|
|61|3-6|aspdk|
|61|3-7|asopdk|
|61|4-5|apk|
|61|4-6|aspk|
|61|4-7|asopk|
|61|5-6|as|
|61|5-7|asok|
|61|6-7|asok|
|62|1-2|op|
|62|1-3|aopd|
|62|1-4|op|
|62|2-3|aod|
|62|2-4|none|
|62|3-4|aod|
|64|1-2|none|
|64|1-3|aopdk|
|64|2-3|aopdk|
|66|1-2|none|
|66|1-3|aok|
|66|1-4|od|
|66|1-5|od|
|66|1-6|o|
|66|1-7|sopd|
|66|1-8|none|
|66|2-3|aok|
|66|2-4|od|
|66|2-5|od|
|66|2-6|o|
|66|2-7|sopd|
|66|2-8|none|
|66|3-4|aodk|
|66|3-5|aodk|
|66|3-6|aok|
|66|3-7|asopdk|
|66|3-8|aok|
|66|4-5|none|
|66|4-6|od|
|66|4-7|sop|
|66|4-8|od|
|66|5-6|od|
|66|5-7|sop|
|66|5-8|od|
|66|6-7|sopd|
|66|6-8|o|
|66|7-8|sopd|
|68|1-2|aopk|
|69|1-2|op|
|69|1-3|op|
|69|1-4|op|
|69|1-5|op|
|69|1-6|op|
|69|2-3|none|
|69|2-4|none|
|69|2-5|none|
|69|2-6|none|
|69|3-4|none|
|69|3-5|none|
|69|3-6|none|
|69|4-5|none|
|69|4-6|none|
|69|5-6|none|
|72|1-2|asodk|
|73|1-2|aopk|
|73|1-3|aopk|
|73|1-4|aopk|
|73|1-5|aopk|
|73|2-3|none|
|73|2-4|none|
|73|2-5|none|
|73|3-4|none|
|73|3-5|none|
|73|4-5|none|
|75|1-2|asodk|
|75|1-3|asodk|
|75|1-4|asodk|
|75|2-3|od|
|75|2-4|sod|
|75|3-4|sod|
|76|1-2|none|
|76|1-3|none|
|76|1-4|none|
|76|1-5|none|
|76|2-3|none|
|76|2-4|none|
|76|2-5|none|
|76|3-4|none|
|76|3-5|none|
|76|4-5|none|

Total pair rows: 1503.

## 3. Six candidate identity rules across all 3,115 articles

| Rule | Identity requirement | Groups merged (of 68) | Merged pairs | Wrong pairs (truth) | Unlabelled merged pairs | Truth pairs not merged | Truth-correct hit (of 1,752) |
|---|---|---:|---:|---:|---:|---:|---:|
| A | today: action, subject, object, place, day all agree | 3 | 465 | 4 | 216 | 1570 | 245 |
| B | drop action: subject, object, place, day agree | 3 | 486 | 4 | 233 | 1566 | 249 |
| C | drop object: subject, action, place, day agree | 3 | 710 | 10 | 380 | 1489 | 320 |
| D | shared subject + second sentence entity, same day | 11 | 5703 | 27 | 4953 | 1069 | 723 |
| E | same event_kind, day, subject, place | 3 | 735 | 10 | 392 | 1476 | 333 |
| F | same as D, day may differ by one | 15 | 11706 | 57 | 10720 | 833 | 929 |

Merged groups per rule:

- **A** (3): 2, 36, 65
- **B** (3): 2, 36, 65
- **C** (3): 2, 36, 65
- **D** (11): 2, 8, 36, 37, 40, 47, 50, 65, 67, 71, 74
- **E** (3): 2, 36, 65
- **F** (15): 2, 8, 9, 25, 36, 37, 40, 47, 48, 50, 64, 65, 67, 71, 74

Winner by groups merged: **F** (15 groups).

## 4. Winning rule hand-check

### Groups rule F merges (15)

| Group | Current engine | Records | Event |
|---:|---|---:|---|
| 2 | merged | 2 (typed 2) | David Jones closes nine stores after voluntary administration |
| 8 | merged | 4 (typed 4) | Aiden Markram's thrown bat hits England fan at Centurion |
| 9 | merged | 3 (typed 3) | Kyiv ballet performs Christmas show weeks after opera house drone damage |
| 25 | merged | 3 (typed 3) | VietJet Australia's first plane arrives in Brisbane |
| 36 | merged | 4 (typed 4) | Dog slashed with machete during brawl in Orange, NSW |
| 37 | merged | 3 (typed 3) | Ex-AFL player Kevin Caton charged over alleged one-punch attack |
| 40 | NOT merged | 6 (typed 6) | Manchester United beat Nottingham Forest 2-0 |
| 47 | merged | 2 (typed 2) | Players' union warns Cricket Australia over contracts |
| 48 | NOT merged | 7 (typed 7) | South Africa build 385-run lead over England on day three |
| 50 | merged | 2 (typed 2) | Qantas launches first non-stop Las Vegas flight from Australia |
| 64 | NOT merged | 3 (typed 3) | Speculation grows that Steve Smith may retire after Sydney Test |
| 65 | merged | 4 (typed 4) | Teen hospitalised after rock thrown through car window in Bentley, Perth |
| 67 | merged | 2 (typed 2) | Australian box office passes $1bn for first time since 2019 |
| 71 | merged | 2 (typed 2) | Bondi terror attack tribunal ruling prompts NSW victim payment reform |
| 74 | merged | 2 (typed 2) | Boko Haram attack kills 56 Chadian soldiers at Lake Chad |

Rule F adds **3** groups over the current engine's 23: 40, 48, 64 (union 26/68).

### 20 pairs rule F creates that the current rule refuses (hand-checked: 9 right, 11 wrong)

| # | Group / context | Outlet A · headline A | Outlet B · headline B | Pair truth | Hand verdict | Why |
|---:|---|---|---|---|---|---|
| 1 | G40 | `the-west-australian` · Man Utd off the bottom as Rashford ends goal drought | `guardian-au` · Freedom and desire: Pochettino instils new belief in Manchester United attack / Will Unwin | unlabelled | **wrong** | Analysis column about the same match; vetoed piece class (analysis), not straight news. |
| 2 | G40 | `smh` · Rashford snaps goal drought to lift Man United | `guardian-au` · Freedom and desire: Pochettino instils new belief in Manchester United attack / Will Unwin | unlabelled | **wrong** | Analysis column about the same match; vetoed piece class (analysis), not straight news. |
| 3 | G40 | `smh` · Rashford snaps goal drought to lift Man United | `guardian-au` · Manchester United v Nottingham Forest: Premier League – live | correct | **right** | Same Premier League match: match report vs live match page; pair truth says correct. |
| 4 | G40 | `the-age` · Rashford snaps goal drought to lift Man United | `guardian-au` · Manchester United v Nottingham Forest: Premier League – live | correct | **right** | Same Premier League match: match report vs live match page; pair truth says correct. |
| 5 | G48 | `the-west-australian` · Bowlers shine to put England on top in South Africa | `guardian-au` · England seize upper hand against South Africa in second Test despite Bavuma defiance | unlabelled | **right** | Same second Test, day one report from two outlets. |
| 6 | G48 | `the-west-australian` · Bowlers shine to put England on top in South Africa | `guardian-au` · South Africa v England: second Test, day two – live | unlabelled | **right** | Same second Test: day one report vs day two over-by-over live page. |
| 7 | G48 | `the-west-australian` · England face record chase after Bedingham brilliance | `guardian-au` · Gus Atkinson rescues England with bat in second Test before South Africa dig in | unlabelled | **right** | Same second Test: day-three report vs day-two report. |
| 8 | G48 | `the-west-australian` · England face record chase after Bedingham brilliance | `guardian-au` · South Africa v England: second men’s cricket Test, day three – live | unlabelled | **right** | Same second Test: day-three report vs day-three live page. |
| 9 | G64 | `the-west-australian` · Speculation surround Australian superstar Steve Smith retiring in Sydney mounting | `advertiser` · Steve Smith retirement rumour swirls as struggling Aussies fuel ‘end of an era’ claim | correct | **right** | Same Steve Smith retirement report; pair truth says correct. |
| 10 | G64 | `the-west-australian` · Speculation surround Australian superstar Steve Smith retiring in Sydney mounting | `daily-telegraph` · Steve Smith retirement rumour swirls as struggling Aussies fuel ‘end of an era’ claim | correct | **right** | Same Steve Smith retirement report; pair truth says correct. |
| 11 | cluster 133 records | `the-west-australian` · Trump defiant as protests against Cuba strike grow | `the-age` · Australians in Cuba deliver message of condemnation | wrong (Stage/update) | **wrong** | Cuba strike reaction/protest follow-up; pair truth says wrong (Stage/update). |
| 12 | cluster 133 records | `the-west-australian` · Trump defiant as protests against Cuba strike grow | `the-age` · Explosions heard in Havana after US strike | wrong (Stage/update) | **wrong** | Cuba strike explosion follow-up; pair truth says wrong (Stage/update). |
| 13 | cluster 133 records | `the-west-australian` · Trump defiant as protests against Cuba strike grow | `the-australian` · Thousands of Cubans march in Havana to oppose US attack | wrong (Stage/update) | **wrong** | Cuba strike march follow-up; pair truth says wrong (Stage/update). |
| 14 | cluster 133 records | `the-west-australian` · Cuba rules out surrender amid US invasion threat | `the-australian` · Aus breaks with US on Cuba | wrong (Different event) | **wrong** | US invasion threat vs Australia breaking with US; pair truth says wrong (Different event). |
| 15 | cluster 133 records | `the-west-australian` · Cuba rules out surrender amid US invasion threat | `the-australian` · Protests erupt across Europe following US strikes on Cuba | wrong (Different event) | **wrong** | US invasion threat vs European protests; pair truth says wrong (Different event). |
| 16 | cluster 133 records | `daily-telegraph` · Donald Trump confirms US military launched ‘precision strike’ on Cuba | `the-west-australian` · Trump defiant as protests against Cuba strike grow | unlabelled | **wrong** | Strike confirmation vs Trump/protests follow-up; stage/update inside the Cuba mega-cluster. |
| 17 | cluster 58 records | `advertiser` · Remembering Hawthorn star Jarman Impey after tragic passing | `the-west-australian` · Jarman Impey: Inside Hawthorn star’s life with wife Annabelle and son Zion, from AFL milestone to house sale | unlabelled | **wrong** | Jarman Impey tribute/obituary vs life-profile and house-sale feature; different story. |
| 18 | cluster 29 records | `the-west-australian` · Clues dropped as Pat Cummins and Josh Hazlewood firm for Boxing Day return | `guardian-au` · Australia v New Zealand: third men’s Test, day four – live | unlabelled | **wrong** | Boxing Day Test selection news vs day-four live Test page; different stage and live page. |
| 19 | cluster 25 records | `advertiser` · Ukraine and Russia hold delicate Christmas ceasefire as both sides exchange war dead | `guardian-au` · Ukraine war briefing: Putin admits Russian missile entered Finland in ‘unintentional incident’ | unlabelled | **wrong** | Ukraine Christmas ceasefire vs Ukraine war briefing on Finland missile and strikes; different events. |
| 20 | cluster 16 records | `the-west-australian` · England face record chase after Bedingham brilliance | `the-australian` · South Africa v England / 2nd Test, Day 3 / Full Highlights | unlabelled | **right** | Same second Test, day-three report vs day-three highlights video. |

## 5. Recommendation

No single candidate identity rule reaches the pass mark of 40: the best is F with 15 of 68 groups, and F adds only 3 groups (40, 48, 64) to today's 23 (union 26), while creating 10,722 pairs the current engine refuses, 57 wrong pairs against the pair truth and 10,720 unlabelled pairs; 11 of 20 hand-checked pairs are wrong. I would not build F as-is. If one narrow rule is built, I would build **D** (the same-day subject plus second-sentence-entity pair) rather than F: the extra day in F buys 4 groups (9, 25, 48, 64) for roughly double the pairs and double the wrong pairs (27 -> 57), and D still adds only group 40 over the current engine. The bigger finding is the reachability wall: 26 of 68 genuine groups cannot be won by an identity rule at all without changing record extraction or piece-type rules.
