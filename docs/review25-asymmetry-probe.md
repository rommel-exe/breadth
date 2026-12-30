# Review 25 read-only probe: asymmetry_fill

## Scope and definitions

Frozen truth: `docs/event-2b-pair-truth-frozen-2026-12-31.json` (sha256 `05e037893163a8623c45c992d35e0e45561c83c1509dd6dfa8f99329b14e1264`). No rule was committed. No network fetch was run.

Fields in the table are the typed headline-extraction fields before the fallback builder: subject, place, day, action and victim count. `EMPTY` means blank; `filled:` shows the value. Records are ordered by headline, so Group 3 R0-R1 are the two all-blank records.

`asymmetry_fill` probe rule: for the 18 target groups (`field_missing_one_side` and `field_absent_both`), a record joins the group anchor when every field filled on both sides agrees, at least one field is filled on both sides, and no engine hard veto fires. Empty on one side is not a conflict. Place agreement uses the hierarchy; day/action/subject/victim count use equality. Groups lost are checked against the 26 currently merged /81 groups.

## Per-record field table (18 groups)

| Group | Bucket | Record | Subject | Place | Day | Action | Victim count | Headline |
|---:|---|---|---|---|---|---|---|---|
| 1 | field_missing_one_side | R0 | filled: place:diggers_rest | filled: diggers_rest | filled: 2026-12-24 | filled: rescue | EMPTY | Accused Christmas Eve intruder rescued in Diggers Rest |
| 1 | field_missing_one_side | R1 | filled: place:diggers_rest | filled: diggers_rest | filled: 2026-12-24 | filled: rescue | EMPTY | Accused Christmas Eve intruder rescued in Diggers Rest |
| 1 | field_missing_one_side | R2 | filled: place:diggers_rest | filled: diggers_rest | filled: 2026-12-24 | filled: rescue | EMPTY | Accused Christmas Eve intruder rescued in Diggers Rest |
| 1 | field_missing_one_side | R3 | EMPTY | EMPTY | EMPTY | filled: rescue | EMPTY | Alleged Xmas intruder rescued after chase |
| 1 | field_missing_one_side | R4 | EMPTY | EMPTY | EMPTY | filled: rescue | EMPTY | Alleged Xmas intruder rescued after chase |
| 1 | field_missing_one_side | R5 | EMPTY | EMPTY | EMPTY | filled: rescue | EMPTY | Alleged Xmas intruder rescued after chase |
| 1 | field_missing_one_side | R6 | EMPTY | EMPTY | EMPTY | filled: rescue | EMPTY | Alleged Xmas intruder rescued after chase |
| 3 | field_absent_both | R0 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Eve Markoski-Wood breaks silence after stepfather Sam Wood confesses to domestic violence against Snezana |
| 3 | field_absent_both | R1 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Sam Wood’s stepdaughter breaks social media silence, sharing family update |
| 3 | field_absent_both | R2 | filled: person:sam_wood | EMPTY | filled: 2026-12-23 | filled: charge | EMPTY | Sam Wood’s stepdaughter shares family update after ex-Bachelor star’s domestic violence plea |
| 4 | field_absent_both | R0 | filled: person:gerry_harvey | EMPTY | filled: 2026-12-26 | filled: business_result | EMPTY | Flat Boxing Day sales an ominous sign, says Gerry Harvey |
| 4 | field_absent_both | R1 | EMPTY | EMPTY | EMPTY | filled: business_result | EMPTY | Flat Boxing Day sales mirror weak economy |
| 4 | field_absent_both | R2 | EMPTY | EMPTY | EMPTY | filled: business_result | EMPTY | Flat Boxing Day sales mirror weak economy |
| 4 | field_absent_both | R3 | EMPTY | EMPTY | EMPTY | filled: business_result | EMPTY | Retailers tip 3.6pc rise in Boxing Day sales |
| 12 | field_missing_one_side | R0 | filled: person:gadi_eisenkot | EMPTY | filled: 2026-12-27 | filled: protest | EMPTY | Eisenkot stands ground as Israel protests turn violent again |
| 12 | field_missing_one_side | R1 | EMPTY | filled: israel | EMPTY | filled: protest | EMPTY | Large protest against new government in Israel erupts into ‘severe violence’ |
| 12 | field_missing_one_side | R2 | filled: person:benjamin_netanyahu | filled: tel_aviv | filled: 2026-12-26 | filled: protest | EMPTY | Pro-Netanyahu protesters clash with Israeli police |
| 12 | field_missing_one_side | R3 | EMPTY | filled: tel_aviv | EMPTY | filled: protest | EMPTY | Protest against new Israeli government turns violent |
| 12 | field_missing_one_side | R4 | filled: person:benjamin_netanyahu | EMPTY | filled: 2026-12-26 | filled: protest | EMPTY | Water cannon is fired at pro-Netanyahu protesters amid clashes with police |
| 13 | field_missing_one_side | R0 | filled: organisation:dutch_court | EMPTY | filled: 2026-12-24 | filled: court_ruling | EMPTY | Dutch court bans sale of Meta smart glasses over personal privacy concerns |
| 13 | field_missing_one_side | R1 | filled: organisation:dutch_court | filled: netherlands | filled: 2026-12-24 | filled: court_ruling | EMPTY | Dutch court orders Meta to halt sales of smart glasses |
| 20 | field_absent_both | R0 | EMPTY | EMPTY | EMPTY | filled: business_result | EMPTY | Customers of liquidated camper trailer business thrown major lifeline by investor group |
| 20 | field_absent_both | R1 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Customers of liquidated camper trailer business thrown major lifeline by investor group |
| 20 | field_absent_both | R2 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Customers thrown lifeline after $11m blunder |
| 20 | field_absent_both | R3 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Customers thrown lifeline after $11m blunder |
| 21 | field_absent_both | R0 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | First impressions of the new Harry Potter show |
| 21 | field_absent_both | R1 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | HBO delivers a Christmas miracle with two perfect episodes of the new Harry Potter TV adaptation |
| 21 | field_absent_both | R2 | filled: person:harry_potter | EMPTY | filled: 2026-12-25 | filled: court_ruling | EMPTY | Harry Potter and the Philosopher’s Stone HBO TV series remake captures the magic of wizarding world |
| 21 | field_absent_both | R3 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Harry Potter and the Philosopher’s Stone review – the most magical TV imaginable |
| 21 | field_absent_both | R4 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Loved the first Harry Potter film? The new show does it better |
| 21 | field_absent_both | R5 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Loved the first Harry Potter film? The new show does it better |
| 30 | field_missing_one_side | R0 | EMPTY | filled: daylesford | EMPTY | filled: death | EMPTY | Mother killed as tree falls on holiday home |
| 30 | field_missing_one_side | R1 | EMPTY | filled: daylesford | EMPTY | filled: death | EMPTY | Mother killed as tree falls on holiday home |
| 30 | field_missing_one_side | R2 | EMPTY | EMPTY | EMPTY | filled: death | EMPTY | Mother of two crushed by falling tree while on holiday with family in regional Victoria |
| 30 | field_missing_one_side | R3 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Mother of two crushed by falling tree while on holiday with family in regional Victoria |
| 30 | field_missing_one_side | R4 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Woman crushed by tree in horror accident |
| 38 | field_missing_one_side | R0 | EMPTY | EMPTY | EMPTY | filled: death | EMPTY | 18yo footy star tragically dies in car crash |
| 38 | field_missing_one_side | R1 | filled: person:boyden_george | filled: south_trayning | filled: 2026-12-27 | filled: death | EMPTY | Boyden George: Tributes flow for 18yo who died in devastating crash in South Trayning that also killed 14yo |
| 38 | field_missing_one_side | R2 | filled: person:boyden_george | EMPTY | filled: 2026-12-26 | filled: death | EMPTY | Oakleigh Chargers captain and Caulfield Grammar footballer Boyden George dies at age 18 |
| 38 | field_missing_one_side | R3 | filled: person:boyden_george | EMPTY | filled: 2026-12-26 | filled: death | EMPTY | Young footy player Boyden George tragically dies in car crash aged 18 |
| 42 | field_absent_both | R0 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Next Starc: Young gun’s freak first-ball habit |
| 42 | field_absent_both | R1 | filled: person:joel_davies | EMPTY | filled: 2026-12-28 | filled: match_result | EMPTY | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc |
| 42 | field_absent_both | R2 | filled: person:joel_davies | EMPTY | filled: 2026-12-27 | filled: match_result | EMPTY | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc |
| 49 | field_absent_both | R0 | filled: organisation:victoria_police | EMPTY | filled: 2026-12-27 | filled: closure | EMPTY | Massive Victoria Police crackdown shuts 211 black market tobacco stores across 50 suburbs |
| 49 | field_absent_both | R1 | EMPTY | EMPTY | EMPTY | filled: closure | EMPTY | Tobacco crackdown busts hundreds of black market stores |
| 56 | field_missing_one_side | R0 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Holiday horror as family run over by Jeep |
| 56 | field_missing_one_side | R1 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Holiday horror as family run over by Jeep |
| 56 | field_missing_one_side | R2 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Holiday horror as family run over by Jeep |
| 56 | field_missing_one_side | R3 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Holiday horror as family run over by Jeep |
| 56 | field_missing_one_side | R4 | filled: place:riverland | filled: riverland | filled: 2026-12-28 | filled: injury | filled: 3 | Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region |
| 56 | field_missing_one_side | R5 | filled: place:riverland | filled: riverland | filled: 2026-12-27 | filled: injury | filled: 3 | Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region |
| 56 | field_missing_one_side | R6 | filled: place:riverland | filled: riverland | filled: 2026-12-27 | filled: injury | filled: 3 | Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region |
| 58 | field_absent_both | R0 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | JK Rowling backs Harry Potter show's Snape casting |
| 58 | field_absent_both | R1 | filled: person:jk_rowling | EMPTY | filled: 2026-12-27 | filled: approval_licence | EMPTY | JK Rowling loves the new Harry Potter. Should fans, and HBO, be worried? |
| 58 | field_absent_both | R2 | filled: person:jk_rowling | EMPTY | filled: 2026-12-27 | filled: approval_licence | EMPTY | JK Rowling loves the new Harry Potter. Should fans, and HBO, be worried? |
| 59 | field_absent_both | R0 | EMPTY | EMPTY | EMPTY | filled: announcement | EMPTY | First trailer for The Legend of Zelda movie released |
| 59 | field_absent_both | R1 | filled: person:sam_neill | EMPTY | filled: 2026-12-25 | filled: announcement | EMPTY | Trailer confirms Sam Neill's posthumous Zelda role |
| 69 | field_missing_one_side | R0 | EMPTY | EMPTY | EMPTY | filled: fire | EMPTY | Battery blaze grounds EV truck fleet, $28m wiped off shares |
| 69 | field_missing_one_side | R1 | EMPTY | EMPTY | EMPTY | filled: fire | EMPTY | Battery blaze grounds EV truck fleet, $28m wiped off shares |
| 69 | field_missing_one_side | R2 | EMPTY | EMPTY | EMPTY | filled: fire | EMPTY | Battery blaze grounds EV truck fleet, $28m wiped off shares |
| 69 | field_missing_one_side | R3 | EMPTY | EMPTY | EMPTY | filled: fire | EMPTY | Battery blaze grounds EV truck fleet, $28m wiped off shares |
| 69 | field_missing_one_side | R4 | EMPTY | filled: moorebank | EMPTY | filled: fire | EMPTY | EV company Janus pulls trucks off the road after ‘thermal event’ |
| 69 | field_missing_one_side | R5 | EMPTY | EMPTY | EMPTY | filled: fire | EMPTY | EV company grounds entire fleet after truck battery fire |
| 72 | field_missing_one_side | R0 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | Australian sheep farmers plead for Anthony Albanese to intervene over looming US lamb tariffs |
| 72 | field_missing_one_side | R1 | filled: person:donald_trump | EMPTY | filled: 2026-12-24 | filled: announcement | EMPTY | Trump trade watchdog urges new tariff hit to Australian lamb |
| 73 | field_missing_one_side | R0 | EMPTY | filled: mcg | EMPTY | filled: closure | EMPTY | Australia faces spin crisis ahead of India tour after another batting collapse |
| 73 | field_missing_one_side | R1 | EMPTY | EMPTY | EMPTY | filled: closure | EMPTY | Australia faces spin crisis ahead of India tour after another batting collapse |
| 73 | field_missing_one_side | R2 | EMPTY | EMPTY | EMPTY | filled: closure | EMPTY | Australia faces spin crisis ahead of India tour after another batting collapse |
| 73 | field_missing_one_side | R3 | EMPTY | EMPTY | EMPTY | filled: closure | EMPTY | Australia faces spin crisis ahead of India tour after another batting collapse |
| 73 | field_missing_one_side | R4 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | In a spin: Aussies’ issue again exposed |
| 75 | field_absent_both | R0 | filled: person:paul | EMPTY | filled: 2026-12-25 | filled: match_result | EMPTY | Ex-social media star Paul suffers another brutal defeat |
| 75 | field_absent_both | R1 | filled: person:jake_paul | EMPTY | filled: 2026-12-26 | filled: match_result | EMPTY | Jake Paul vows to fight on after ‘embarrassing’ knockout loss to Doumbé |
| 75 | field_absent_both | R2 | filled: person:jake_paul | EMPTY | filled: 2026-12-24 | filled: match_result | EMPTY | Jake Paul’s boxing career at a crossroads after brutal knockout by Cédric Doumbé |
| 75 | field_absent_both | R3 | EMPTY | EMPTY | EMPTY | EMPTY | EMPTY | OUT COLD! Jake Paul v Cedric Doumbe: Highlights |

## asymmetry_fill result (bucket-scoped, read-only)

- Groups won: **7** — G1, G4, G12, G13, G49, G59, G69
- Groups lost: **0**
- New merged pairs added inside the 18 groups: **40**; merged pairs would be **1938** (from 1898)
- Wrong pairs against frozen truth: **4** total; wrong pairs added: **0**
- Unlabelled pairs: **549** (from 511; +38)
- Recall would rise from 26/81 to **33/81** (bucket-scoped); the /68 count rises only for won groups that are in the genuine-68 set.

### Every group it wins (with headlines)

- **G1** (field_missing_one_side): Accused Christmas Eve intruder rescued in Diggers Rest || Alleged Xmas intruder rescued after chase
- **G4** (field_absent_both): Flat Boxing Day sales an ominous sign, says Gerry Harvey || Flat Boxing Day sales mirror weak economy || Retailers tip 3.6pc rise in Boxing Day sales
- **G12** (field_missing_one_side): Eisenkot stands ground as Israel protests turn violent again || Large protest against new government in Israel erupts into ‘severe violence’ || Pro-Netanyahu protesters clash with Israeli police || Protest against new Israeli government turns violent || Water cannon is fired at pro-Netanyahu protesters amid clashes with police
- **G13** (field_missing_one_side): Dutch court bans sale of Meta smart glasses over personal privacy concerns || Dutch court orders Meta to halt sales of smart glasses
- **G49** (field_absent_both): Massive Victoria Police crackdown shuts 211 black market tobacco stores across 50 suburbs || Tobacco crackdown busts hundreds of black market stores
- **G59** (field_absent_both): First trailer for The Legend of Zelda movie released || Trailer confirms Sam Neill's posthumous Zelda role
- **G69** (field_missing_one_side): Battery blaze grounds EV truck fleet, $28m wiped off shares || EV company Janus pulls trucks off the road after ‘thermal event’ || EV company grounds entire fleet after truck battery fire

### Every wrong pair it adds

None. **0** wrong pairs are added inside the 18-group probe. The 4 baseline frozen wrong pairs stay 4.

### Global warning

If the same rule is applied across all cards globally, it over-merges: a card-union probe gives 1,744,539 merged pairs, 404,204 wrong pairs and 1,337,149 unlabelled pairs, with a giant component of 1,868 records. That global result is unusable. The bucket-scoped result above is the meaningful read-only answer for the 18 blank-field groups.

## All-blank records

- Groups with at least one record with every field blank: **4** in `field_missing_one_side`, **6** in `field_absent_both` (10 total).
- Those records have no field to agree on; asymmetry alone cannot fill them. They need real body text.

## Which lever is bigger

**Real article body text is the bigger lever.** `asymmetry_fill` wins only **7** groups and leaves **11** of 18 unwon; 10 of the 18 groups contain an all-blank record that this rule cannot fill. Body text can fill raw fields in all 10 all-blank groups and in the other missing-field groups, without the global over-merge risk of relaxing empty-field conflicts.

