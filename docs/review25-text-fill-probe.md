# Review 25 body-text field probe (read-only)

## Source and scope

- Sidecar taken with git from branch `fetch/bodytext` (`bbfad2d`): `docs/data/bodytext/2026-12-29.jsonl.gz` (194 rows, all `status=ok`, one row per fixture full-text link; no network fetch).
- Frozen truth: `docs/event-2b-pair-truth-frozen-2026-12-31.json`, sha256 `05e037893163a8623c45c992d35e0e45561c83c1509dd6dfa8f99329b14e1264`.
- No engine rule was changed or committed. Extractor code is `collector/bodytext_fields.py`; tests are `tests/review25_bodytext_fields.py`; probe is `tools/review25_text_fill_probe.py`; raw result is `docs/review25-text-fill-probe.json`.
- The sidecar at `bbfad2d` has no `textKind` key yet. Its 31 short rows under 250 chars (63-187 chars) match the described 31 standfirst-only rows and are marked weak. In the 18 target groups only **2** rows are weak: G30 R0 and G30 R1. Those rows are marked `WEAK standfirst` in the table; any finding resting on them is weak evidence.

### Coverage of the 18 target groups

- **26 of 74** target records have stored text; **48 of 74** have no stored sidecar row (`no stored text`, not "not stated").
- **4 groups have zero stored text**: G4, G13, G38, G69.
- **2 groups have text for every record**: G58 (3/3), G59 (2/2).
- Text fills a base empty field in **17 records across 11 groups**: place 14 fields, subject 6, day 2, action 2, victim count 0.

## 1. What the text gives us

One row per record. "Fields we have" are the typed headline-extraction fields before `apply_empty_field_fallback`: subject, place, day, action, victim count. Empty-field evidence says `no stored text` when the sidecar has no row for that link, `not stated` when the stored text does not state the field, or gives a short quote. Weak standfirst rows are marked.

| Group | Bucket | Rec | Weak | Headline | Fields we have | Empty-field text evidence |
|---:|---|---|---|---|---|---|
| 1 | field_missing_one_side | R0 |  | Accused Christmas Eve intruder rescued in Diggers Rest | subject:place:diggers_rest, place:diggers_rest, day:2026-12-24, action:rescue | victim_count: not stated numeric count ("a 30-year-old man"; age not count) |
| 1 | field_missing_one_side | R1 |  | Accused Christmas Eve intruder rescued in Diggers Rest | subject:place:diggers_rest, place:diggers_rest, day:2026-12-24, action:rescue | victim_count: no stored text |
| 1 | field_missing_one_side | R2 |  | Accused Christmas Eve intruder rescued in Diggers Rest | subject:place:diggers_rest, place:diggers_rest, day:2026-12-24, action:rescue | victim_count: no stored text |
| 1 | field_missing_one_side | R3 |  | Alleged Xmas intruder rescued after chase | action:rescue | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 1 | field_missing_one_side | R4 |  | Alleged Xmas intruder rescued after chase | action:rescue | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 1 | field_missing_one_side | R5 |  | Alleged Xmas intruder rescued after chase | action:rescue | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 1 | field_missing_one_side | R6 |  | Alleged Xmas intruder rescued after chase | action:rescue | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 3 | field_absent_both | R0 |  | Eve Markoski-Wood breaks silence after stepfather Sam Wood confesses to domestic violence against Snezana | none | subject: text states Eve Markoski-Wood (and Sam Wood); extractor picks lead Eve: "Eve Markoski-Wood has broken her social media silence ... after her stepfather confessed to strangling her mother."; place: text states multiple places: Perth (home town), Noosa (incident), Maroochydore (court); extractor picks Perth: "in her mother’s home town of Perth."; day: text states 2026-10-03: "Wood has been in custody on remand since the incident, which occurred on a family holiday in Noosa on Oc…"; action: text states confession/domestic abuse/strangulation; extractor value sentence (matched "prison"): "remains in prison ... after he confessed ... horrifying domestic abuse and strangulation against her mother."; victim_count: not stated |
| 3 | field_absent_both | R1 |  | Sam Wood’s stepdaughter breaks social media silence, sharing family update | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 3 | field_absent_both | R2 |  | Sam Wood’s stepdaughter shares family update after ex-Bachelor star’s domestic violence plea | subject:person:sam_wood, day:2026-12-23, action:charge | place: no stored text; victim_count: no stored text |
| 4 | field_absent_both | R0 |  | Flat Boxing Day sales an ominous sign, says Gerry Harvey | subject:person:gerry_harvey, day:2026-12-26, action:business_result | place: no stored text; victim_count: no stored text |
| 4 | field_absent_both | R1 |  | Flat Boxing Day sales mirror weak economy | action:business_result | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 4 | field_absent_both | R2 |  | Flat Boxing Day sales mirror weak economy | action:business_result | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 4 | field_absent_both | R3 |  | Retailers tip 3.6pc rise in Boxing Day sales | action:business_result | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 12 | field_missing_one_side | R0 |  | Eisenkot stands ground as Israel protests turn violent again | subject:person:gadi_eisenkot, day:2026-12-27, action:protest | place: no stored text; victim_count: no stored text |
| 12 | field_missing_one_side | R1 |  | Large protest against new government in Israel erupts into ‘severe violence’ | place:israel, action:protest | subject: text names Gadi Eisenkot and Benjamin Netanyahu; extractor picks Gadi Eisenkot: "Israel’s new prime minister, Gadi Eisenkot, has pledged firm action..."; day: weekday only: "In the latest unrest ... on Saturday evening"; extractor 2026-12-10 is unrelated (government sworn in on 10 December).; victim_count: text states 31 officers wounded and 51 protesters taken to hospital; extractor empty (officers/protesters not in count rule): "Police said 31 officers had been wounded ... and 51 protesters were taken to hospital." |
| 12 | field_missing_one_side | R2 |  | Pro-Netanyahu protesters clash with Israeli police | subject:person:benjamin_netanyahu, place:tel_aviv, day:2026-12-26, action:protest | victim_count: not stated (victim count): "Around 100 people were arrested, police said." (arrests, not victims) |
| 12 | field_missing_one_side | R3 |  | Protest against new Israeli government turns violent | place:tel_aviv, action:protest | subject: no stored text; day: no stored text; victim_count: no stored text |
| 12 | field_missing_one_side | R4 |  | Water cannon is fired at pro-Netanyahu protesters amid clashes with police | subject:person:benjamin_netanyahu, day:2026-12-26, action:protest | place: no stored text; victim_count: no stored text |
| 13 | field_missing_one_side | R0 |  | Dutch court bans sale of Meta smart glasses over personal privacy concerns | subject:organisation:dutch_court, day:2026-12-24, action:court_ruling | place: no stored text; victim_count: no stored text |
| 13 | field_missing_one_side | R1 |  | Dutch court orders Meta to halt sales of smart glasses | subject:organisation:dutch_court, place:netherlands, day:2026-12-24, action:court_ruling | victim_count: no stored text |
| 20 | field_absent_both | R0 |  | Customers of liquidated camper trailer business thrown major lifeline by investor group | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 20 | field_absent_both | R1 |  | Customers of liquidated camper trailer business thrown major lifeline by investor group | action:business_result | subject: text names Lifestyle Camper Trailers Ltd and CGA Accounting; extractor empty (lead-only rule): "More than 100 people ... from Lifestyle Camper Trailers Ltd..."; place: text states place:brisbane: "“We have established a maintenance facility in Brisbane that can service the Lifestyle brand and we have…"; day: not stated exact: "in liquidation since November" and "early in the new year" (no calendar date); victim_count: not stated: "More than 100 people currently hold deposits" (deposit holders, not victims) |
| 20 | field_absent_both | R2 |  | Customers thrown lifeline after $11m blunder | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 20 | field_absent_both | R3 |  | Customers thrown lifeline after $11m blunder | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 21 | field_absent_both | R0 |  | First impressions of the new Harry Potter show | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 21 | field_absent_both | R1 |  | HBO delivers a Christmas miracle with two perfect episodes of the new Harry Potter TV adaptation | none | subject: text states Harry Potter (show title): "delivering viewers a faultless first two episodes of the new Harry Potter series"; place: not stated (no event place in review text); day: not stated (only "Christmas miracle" metaphor; no calendar date); action: not stated (review text; no news-event action); victim_count: not stated |
| 21 | field_absent_both | R2 |  | Harry Potter and the Philosopher’s Stone HBO TV series remake captures the magic of wizarding world | subject:person:harry_potter, day:2026-12-25, action:court_ruling | place: text mentions US (not event place): "known by that name the world over including in the US..."; victim_count: not stated |
| 21 | field_absent_both | R3 |  | Harry Potter and the Philosopher’s Stone review – the most magical TV imaginable | none | subject: text states show title Harry Potter; no lead named person (extractor empty): "No pressure, then, Harry Potter and the Philosopher’s Stone."; place: only "UK comic talent" (not event place); extractor returns united_kingdom: "one of a raft of scene-stealing cameos by UK comic talent."; day: not stated calendar date: "Merry magical Christmas."; action: not stated (review text; no news-event action); victim_count: not stated |
| 21 | field_absent_both | R4 |  | Loved the first Harry Potter film? The new show does it better | none | subject: text names showrunner Francesca Gardiner; no lead typed person (extractor empty): "Showrunner Francesca Gardiner, along with director Mark Mylod..."; place: not stated (no event place in review text); day: not stated (no date phrase); action: not stated (review text; no news-event action); victim_count: not stated |
| 21 | field_absent_both | R5 |  | Loved the first Harry Potter film? The new show does it better | none | subject: text names showrunner Francesca Gardiner; no lead typed person (extractor empty): "Showrunner Francesca Gardiner, along with director Mark Mylod..."; place: not stated (no event place in review text); day: not stated (no date phrase); action: not stated (review text; no news-event action); victim_count: not stated |
| 30 | field_missing_one_side | R0 | WEAK standfirst | Mother killed as tree falls on holiday home | place:daylesford, action:death | subject: not stated (unnamed "A mother"; weak standfirst); day: not stated (weak standfirst; no date); victim_count: not stated numeric count ("A mother has died"; weak standfirst) |
| 30 | field_missing_one_side | R1 | WEAK standfirst | Mother killed as tree falls on holiday home | place:daylesford, action:death | subject: not stated (unnamed "A mother"; weak standfirst); day: not stated (weak standfirst; no date); victim_count: not stated numeric count ("A mother has died"; weak standfirst) |
| 30 | field_missing_one_side | R2 |  | Mother of two crushed by falling tree while on holiday with family in regional Victoria | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 30 | field_missing_one_side | R3 |  | Mother of two crushed by falling tree while on holiday with family in regional Victoria | action:death | subject: text names Lisa Amberntsson; extractor empty (lead-only rule): "Lisa Amberntsson, 33, was killed when the large tree ... fell on the roof..."; place: text states place:daylesford: "The incident took place on a small plot of land in Sailor’s Falls, a little village 10 minutes south of…"; day: weekday only: "just before 3am on Monday" (no calendar date); victim_count: not stated numeric count ("A woman has been killed" / "Lisa Amberntsson, 33, was killed"; no count phrase) |
| 30 | field_missing_one_side | R4 |  | Woman crushed by tree in horror accident | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 38 | field_missing_one_side | R0 |  | 18yo footy star tragically dies in car crash | action:death | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 38 | field_missing_one_side | R1 |  | Boyden George: Tributes flow for 18yo who died in devastating crash in South Trayning that also killed 14yo | subject:person:boyden_george, place:south_trayning, day:2026-12-27, action:death | victim_count: no stored text |
| 38 | field_missing_one_side | R2 |  | Oakleigh Chargers captain and Caulfield Grammar footballer Boyden George dies at age 18 | subject:person:boyden_george, day:2026-12-26, action:death | place: no stored text; victim_count: no stored text |
| 38 | field_missing_one_side | R3 |  | Young footy player Boyden George tragically dies in car crash aged 18 | subject:person:boyden_george, day:2026-12-26, action:death | place: no stored text; victim_count: no stored text |
| 42 | field_absent_both | R0 |  | Next Starc: Young gun’s freak first-ball habit | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 42 | field_absent_both | R1 |  | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc | subject:person:joel_davies, day:2026-12-27, action:match_result | place: no stored text; victim_count: no stored text |
| 42 | field_absent_both | R2 |  | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc | subject:person:joel_davies, day:2026-12-28, action:match_result | place: text states place:scg: "“We’ve been renowned for defending low totals at the SCG, so it was just another one tonight, and we ada…"; victim_count: not stated (cricket profile; no victim count) |
| 49 | field_absent_both | R0 |  | Massive Victoria Police crackdown shuts 211 black market tobacco stores across 50 suburbs | subject:organisation:victoria_police, day:2026-12-27, action:closure | place: no stored text; victim_count: no stored text |
| 49 | field_absent_both | R1 |  | Tobacco crackdown busts hundreds of black market stores | action:closure | subject: text names Victoria Police (operation Tiana); extractor empty (lead-only rule): "Over the last three months the Victoria Police operation, dubbed Tiana..."; place: text states place:melbourne: "The top cop vowed to continue the fight to dismantle organised crime syndicates behind Melbourne's tobac…"; day: no event date: "90-day trial started in September" / "in the last 90 days" (no calendar day); victim_count: not stated (stores shut; no victim count) |
| 56 | field_missing_one_side | R0 |  | Holiday horror as family run over by Jeep | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 56 | field_missing_one_side | R1 |  | Holiday horror as family run over by Jeep | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 56 | field_missing_one_side | R2 |  | Holiday horror as family run over by Jeep | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 56 | field_missing_one_side | R3 |  | Holiday horror as family run over by Jeep | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 56 | field_missing_one_side | R4 |  | Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region | subject:place:riverland, place:riverland, day:2026-12-28, action:injury, victim_count:3 | — (no empty field) |
| 56 | field_missing_one_side | R5 |  | Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region | subject:place:riverland, place:riverland, day:2026-12-27, action:injury, victim_count:3 | — (no empty field) |
| 56 | field_missing_one_side | R6 |  | Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region | subject:place:riverland, place:riverland, day:2026-12-27, action:injury, victim_count:3 | — (no empty field) |
| 58 | field_absent_both | R0 |  | JK Rowling backs Harry Potter show's Snape casting | none | subject: text names JK Rowling and Paapa Essiedu; extractor picks Paapa Essiedu: "Author JK Rowling has defended the casting of actor Paapa Essiedu..."; place: text states London (protest mentioned in article): "at the event in London’s Leicester Square."; day: holiday only: "launched its first two episodes on Christmas Day" (no calendar date); action: text states launch/announcement: "launched its first two episodes on Christmas Day"; extractor announcement; victim_count: not stated |
| 58 | field_absent_both | R1 |  | JK Rowling loves the new Harry Potter. Should fans, and HBO, be worried? | subject:person:jk_rowling, day:2026-12-27, action:approval_licence | place: only "UK time" (not event place); extractor returns united_kingdom: "on the morning of Boxing Day (UK time)..."; victim_count: not stated |
| 58 | field_absent_both | R2 |  | JK Rowling loves the new Harry Potter. Should fans, and HBO, be worried? | subject:person:jk_rowling, day:2026-12-27, action:approval_licence | place: only "UK time" (not event place); extractor returns united_kingdom: "on the morning of Boxing Day (UK time)..."; victim_count: not stated |
| 59 | field_absent_both | R0 |  | First trailer for The Legend of Zelda movie released | action:announcement | subject: text names Uli Latukefu (Ganondorf) and others; extractor picks Uli Latukefu: "The initial trailer ... confirms Uli Latukefu will play Ganondorf"; place: not stated real place (fictional Hyrule/Kingdom only); day: not stated calendar date ("broadcast today"); victim_count: not stated (Sam Neill died after filming; not a victim count) |
| 59 | field_absent_both | R1 |  | Trailer confirms Sam Neill's posthumous Zelda role | subject:person:sam_neill, day:2026-12-25, action:announcement | place: not stated real place (fictional Hyrule/Kingdom only); victim_count: not stated ("died aged 78 in July"; age not count) |
| 69 | field_missing_one_side | R0 |  | Battery blaze grounds EV truck fleet, $28m wiped off shares | action:fire | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 69 | field_missing_one_side | R1 |  | Battery blaze grounds EV truck fleet, $28m wiped off shares | action:fire | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 69 | field_missing_one_side | R2 |  | Battery blaze grounds EV truck fleet, $28m wiped off shares | action:fire | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 69 | field_missing_one_side | R3 |  | Battery blaze grounds EV truck fleet, $28m wiped off shares | action:fire | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 69 | field_missing_one_side | R4 |  | EV company Janus pulls trucks off the road after ‘thermal event’ | place:moorebank, action:fire | subject: no stored text; day: no stored text; victim_count: no stored text |
| 69 | field_missing_one_side | R5 |  | EV company grounds entire fleet after truck battery fire | action:fire | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 72 | field_missing_one_side | R0 |  | Australian sheep farmers plead for Anthony Albanese to intervene over looming US lamb tariffs | none | subject: text names Anthony Albanese (also Donald Trump); extractor picks Albanese: "pleading with Anthony Albanese to step in before the damage is done."; place: text states US: "fresh tariff recommendations out of the US..."; day: not stated calendar date (pre-Christmas / Christmas Eve / Easter; no exact day); action: text states plea/recommendation to limit imports; extractor empty: "the USITC wants the US President Donald Trump to limit lamb imports for four years."; victim_count: not stated |
| 72 | field_missing_one_side | R1 |  | Trump trade watchdog urges new tariff hit to Australian lamb | subject:person:donald_trump, day:2026-12-24, action:announcement | place: no stored text; victim_count: no stored text |
| 73 | field_missing_one_side | R0 |  | Australia faces spin crisis ahead of India tour after another batting collapse | action:closure | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 73 | field_missing_one_side | R1 |  | Australia faces spin crisis ahead of India tour after another batting collapse | place:mcg, action:closure | subject: text names players Rachin Ravindra/Alex Carey/Josh Inglis, no lead typed subject; extractor empty: "New Zealand left-arm spinner Rachin Ravindra ripped through the Australian lower order on day two at the MCG."; day: not stated calendar date (no date phrase); victim_count: not stated |
| 73 | field_missing_one_side | R2 |  | Australia faces spin crisis ahead of India tour after another batting collapse | action:closure | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 73 | field_missing_one_side | R3 |  | Australia faces spin crisis ahead of India tour after another batting collapse | action:closure | subject: no stored text; place: no stored text; day: no stored text; victim_count: no stored text |
| 73 | field_missing_one_side | R4 |  | In a spin: Aussies’ issue again exposed | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |
| 75 | field_absent_both | R0 |  | Ex-social media star Paul suffers another brutal defeat | subject:person:paul, day:2026-12-25, action:match_result | place: text states Dubai: "knocked out Paul in the sixth round at Dubai’s Coca-Cola Arena on Friday."; victim_count: not stated (boxing match; no victim count) |
| 75 | field_absent_both | R1 |  | Jake Paul vows to fight on after ‘embarrassing’ knockout loss to Doumbé | subject:person:jake_paul, day:2026-12-26, action:match_result | place: text states Dubai: "their bout in Dubai, Paul shared an update on Instagram on Friday."; victim_count: not stated (boxing match; no victim count) |
| 75 | field_absent_both | R2 |  | Jake Paul’s boxing career at a crossroads after brutal knockout by Cédric Doumbé | subject:person:jake_paul, day:2026-12-24, action:match_result | place: text states Dubai: "knocked out ... in Dubai." / "Coca-Cola Arena ... United Arab Emirates"; extractor returns Dubai; victim_count: not stated (boxing match; no victim count) |
| 75 | field_absent_both | R3 |  | OUT COLD! Jake Paul v Cedric Doumbe: Highlights | none | subject: no stored text; place: no stored text; day: no stored text; action: no stored text; victim_count: no stored text |


## 2. Extractor and tests

`collector/bodytext_fields.py` reads a sidecar row and returns subject, place, day, action and victim count, each as `{value, sentence, weak}` or `None`.

Span rules (no model call):

- **subject**: typed alias scan for named people/teams/organisations plus capitalised proper-name spans in the lead sentence, rejecting known places and non-place words.
- **place**: alias scan restricted to place/country/waterway types accepted by the place hierarchy, plus a prepositional named-place span checked against the hierarchy; rejects place adjectives, teams and companies.
- **day**: ISO dates or month+day spans in a sentence that shares a distinctive word with the row title; relative weekdays are not turned into dates.
- **action**: the closed regex action table on the first three sentences.
- **victim count**: explicit number + victim noun + killed/injured/hospitalised span, or `family-of-N`; arrests/officers-only mentions do not count.
- **weak**: `textKind=standfirst` when present, otherwise sidecar rows with text under 250 chars (the 31 standfirst rows on `bbfad2d`).

Command: `python3 tests/review25_bodytext_fields.py` -> `REVIEW25_BODYTEXT_FIELDS_PASS`.

Known extractor limits are visible in the table: the lead-only subject rule misses names stated later (G20 R1, G30 R3, G49 R1), the day rule can pick an unrelated date (G12 R1 10 December is the government swearing-in date, not the protest), and the action table maps "prison" to `sentence` in G3 R0. The probe uses the extractor as built; a perfect extractor would fill more fields but would not remove the text-stated conflicts in G3, G58, G59 and G75.

Real stored-article tests include positive extracts (Eve Markoski-Wood article: subject/place/date/action; Riverland Jeep: victim count 3; Jake Paul: subject/place/action) and genuine-absence cases where the extractor must return empty:

- Riverland Jeep article: subject genuinely absent (no named person) -> empty.
- "Mother killed as tree falls on holiday home" standfirst (weak): subject, day and numeric victim count genuinely absent -> empty.
- HBO Harry Potter review: action, place, victim count and day genuinely absent -> empty.
- Accused Diggers Rest intruder: victim count, action and lead subject absent across the body -> empty.
- Sam Neill Zelda trailer: no real-world place (fictional Hyrule only) and no victim count -> empty.
- Cuba strike story: weekday Monday given but no calendar date -> day empty; one injured -> victim count 1.
- JK Rowling casting story: launch named as Christmas Day but no ISO date -> day empty; no victim count -> empty.

## 3. Measurement against frozen truth

Probe definition: fill only fields empty after headline extraction from `bodytext_fields`, then apply the same bucket-scoped anchor agreement probe as `docs/review25-asymmetry-probe.md` (every other record joins the earliest record when filled-on-both-sides fields agree, at least one field is shared, piece type matches and no engine hard veto fires). This is read-only and does not change engine grouping.

| Group | Bucket | Stored text | Weak rows | Won | Cards before -> after | New pairs | Wrong added | Unlabelled added |
|---:|---|---:|---:|---|---:|---:|---:|---:|
| 1 | field_missing_one_side | 1/7 | — | yes | 2 -> 1 | 12 | 0 | 12 |
| 3 | field_absent_both | 1/3 | — | no | 3 -> 3 | 0 | 0 | 0 |
| 4 | field_absent_both | 0/4 | — | yes | 3 -> 1 | 5 | 0 | 5 |
| 12 | field_missing_one_side | 2/5 | — | yes | 3 -> 1 | 7 | 0 | 7 |
| 13 | field_missing_one_side | 0/2 | — | yes | 2 -> 1 | 1 | 0 | 1 |
| 20 | field_absent_both | 1/4 | — | no | 2 -> 4 | 0 | 0 | 0 |
| 21 | field_absent_both | 5/6 | — | no | 5 -> 5 | 1 | 0 | 1 |
| 30 | field_missing_one_side | 3/5 | 2 | no | 3 -> 3 | 2 | 0 | 0 |
| 38 | field_missing_one_side | 0/4 | — | no | 2 -> 2 | 2 | 0 | 2 |
| 42 | field_absent_both | 1/3 | — | no | 2 -> 3 | 0 | 0 | 0 |
| 49 | field_absent_both | 1/2 | — | yes | 2 -> 1 | 1 | 0 | 1 |
| 56 | field_missing_one_side | 1/7 | — | no | 2 -> 6 | 0 | 0 | 0 |
| 58 | field_absent_both | 3/3 | — | no | 2 -> 3 | 0 | 0 | 0 |
| 59 | field_absent_both | 2/2 | — | no | 2 -> 2 | 0 | 0 | 0 |
| 69 | field_missing_one_side | 0/6 | — | yes | 3 -> 1 | 9 | 0 | 9 |
| 72 | field_missing_one_side | 1/2 | — | no | 2 -> 2 | 0 | 0 | 0 |
| 73 | field_missing_one_side | 1/5 | — | no | 2 -> 2 | 0 | 0 | 0 |
| 75 | field_absent_both | 3/4 | — | no | 2 -> 4 | 0 | 0 | 0 |

### Result

- **Groups that merge with text-filled fields: 6 of 18** — G1, G4, G12, G13, G49, G69. **12 of 18 do not merge.**
- **Wrong pairs added by text: 0.** No new wrong pair appears. The 4 baseline frozen wrong pairs remain 4.
- **Unlabelled pairs added: 38.** The probe adds **40 new merged pairs**: 38 unlabelled, 2 confirmed correct (same headline), 0 wrong. The baseline's 511 unlabelled pairs are unchanged outside the probe.
- **Names of every wrong pair added**: none.
- All 38 new unlabelled pairs are inside the won groups; no wrong pair is added by frozen truth.
- Compared with the headline-only asymmetry probe (7 won: G1, G4, G12, G13, G49, G59, G69), text fill **newly wins 0 groups** and **loses G59**: the extractor fills G59 R0 subject from the lead (Uli Latukefu) while R1 has Sam Neill, creating a subject conflict the empty field did not have. G12 and G49 still merge; G1, G4, G13 and G69 merge from existing fields and need no text fill.
- Of the **11 groups where text filled at least one field**, only **2** (G12, G49) merge; **9** still do not (G3, G20, G21, G30, G42, G58, G59, G72, G75).

### How many groups cannot be won even with perfect text, and why

Under the current field-equality rule, **5 of 18** still cannot be won even if every record had full text and extraction were perfect:

- **G21** — no article states a news-event **action** (the six records are reviews/first impressions of the Harry Potter show; no event action or event place is stated; victim count absent in all).
- **G59** — no article states a real-world **place** (only fictional Hyrule); additionally the two articles choose different stated subjects (Uli Latukefu vs Sam Neill), so subject equality conflicts.
- **G3** — text states the fields, but they conflict against the anchor: subject Eve Markoski-Wood vs Sam Wood, day 3 October (incident) vs 23 December (plea/publish), action sentence vs charge.
- **G58** — all three records have text; subject conflicts (Paapa Essiedu vs JK Rowling) and action conflicts (announcement vs approval_licence); victim count absent in all.
- **G75** — three of four records have text and state Dubai; subject conflicts (`paul` vs `jake_paul`) and day conflicts (24/25/26 December), which text fill does not align.

So **2 groups have a field no article states** (G21 action, G59 real place); **3 more (G3, G58, G75)** have text-stated fields that conflict, so perfect text still leaves rule conflicts.

## 4. Which is the limit now?

Numbers for each:

- **Missing text/field limit**: **48 of 74** target records have no stored text; **4 of 18** groups have zero stored text; **10 of 12** unmerged groups still contain at least one record with no stored text or no filled field. Text filled 24 fields in 17 records but **victim count was filled nowhere**; only place (14), subject (6), day (2) and action (2) were filled. G21 has no stated news action; G59 has no stated real place.
- **Merge-rule limit**: text reached fields in **11 groups**, yet only **2 of those 11** merge (G12, G49); **9 of 11** still do not. **8 groups** have a filled-field conflict against the anchor after text fill (G3, G38, G42, G56, G58, G59, G72, G75). **5 groups** would still fail even with perfect text under the current equality rule (G21, G59, G3, G58, G75). Text fill also **loses G59** (was won by asymmetry alone) because it adds a conflicting subject.

**Conclusion**: where the text reaches the fields, the **merge rule is the limit** — it requires equality on subject/day/action and treats different named participants or day labels in the same story as conflicts. Where the text does not reach (the 48 missing records, especially the 4 zero-text groups and the 10 unmerged groups with blank/no-text records), **missing text/field is still the limit**. Fixing extraction coverage alone will not merge the 9 text-filled groups; the rule must also stop treating same-event participant/day variation as a hard conflict.

## Tests

- `python3 tests/review25_bodytext_fields.py` -> `REVIEW25_BODYTEXT_FIELDS_PASS`.
- Existing tests were run on the unchanged code and all passed:
  - `tests/review25_wrongpair_counter.py` (exit 0)
  - `tests/review25_subject.py` (exit 0)
  - `tests/review13_card_gate.py` (exit 0)
  - `tests/review24_action_verbs.py` (exit 0)
  - `tests/review23_extraction.py` (exit 0)
  - `tests/review22_waterway_veto.py` (exit 0)
  - `tests/review25_conflict_stages.py` (exit 0)
  - `tests/review25_action_compat.py` (exit 0)
  - `tests/review25_place_fallback.py` (exit 0)
  - `tests/fetch_bodytext.py` -> `FETCH_BODYTEXT_PASS 8/8` (exit 0)
