# Event 2b independent hand audit (review 14)

Read-only audit of `rommel-exe/breadth` branch `review4/event2b` head `d7786498fa102249abd5b6414b33132aacaec1f1`, snapshot `fixtures/event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz` (2026-12-29T07:32:30Z). No code, branch or engine file changed; this one file only.

| Measure | Independent hand result | Engine owner reported |
|---|---:|---:|
| Genuine one-event groups | **71 of 81** (68 distinct events; 3 duplicate rows) | 81 groups, recall 19/81 |
| Cross-headline merged-pair precision | **180/208 = 86.5%** (28 wrong) | 68 wrong + 671 unlabelled of 2122 |
| Mixed cards in 80-card check | **5 of 80** (top-40: 5, random-40: 0) | 450 cards, 79 bad, card precision 0.82 |

## 1. The 81 groups

Rule: `same_event` only when every headline describes the same real-world event with consistent subject, action, object, place, day and number. Follow-ups, tributes, statements, analysis and explainers about that event count as the same event. A second incident, different subject/place/action, or a separate rally/market/story makes it `different_event`. Word overlap alone was not accepted.

Result: **71 same_event, 10 different_event, 0 unclear**. Duplicate/overlapping rows: G83=G28 (identical 40 links), G86=G52, G85=G70 plus one headline, G81=G53; G2/G25/G23 are subsets of different_event clusters G82/G84/G80.

| Group | Verdict | Matched fields: subject; action; object; place; day; number |
|---:|---|---|
| 1 | same_event | intruder/bad Santa; rescued after roof chase; roof/break-in; Diggers Rest, Melbourne; Christmas Eve 24 Dec; 1 man |
| 2 | same_event | David Jones; shuts 9 stores after voluntary administration; 9 stores; Australia; 27-28 Dec; 9 (23 of 28 by Jan) |
| 3 | same_event | Eve Markoski-Wood (Sam Wood's stepdaughter); breaks silence/shares update; Sam Wood DV plea; 26-27 Dec |
| 4 | same_event | retailers/Gerry Harvey; flat sales/tip 3.6% rise; Boxing Day sales; Australia; 26 Dec; 3.6pc |
| 5 | same_event | 92yo man/man accused/police; body found, arrest, murder charge, mental assessment; body in chest freezer; Cooma NSW; 27-28 Dec; 92 |
| 6 | same_event | Chariot Resources; Nigeria approves transfers; 3 lithium leases (Fonlo, Saki); Nigeria; 29 Dec; 3 |
| 7 | same_event | Illawarra Hawks/NZ Breakers; Hawks beat Breakers, Neto injured; NBL match; ~26-27 Dec; 11-point win |
| 8 | same_event | Aiden Markram/South Africa; bat hits fan, apology/sanction; bat/England fan; Centurion; 27 Dec; 1 fan |
| 9 | same_event | Kyiv National Opera House/ballet; Christmas show goes on after drone damage; theatre/ballet; Kyiv; 24 Dec; 1 musician killed |
| 10 | same_event | 39yo man/65yo victim/NSW Police; stabbing, arrest; spear gun/chest; Wallsend Newcastle; 27 Dec; 39 & 65 |
| 12 | same_event | pro-Netanyahu protesters/Israeli police; clashes, water cannon; protest vs new Eisenkot govt; Tel Aviv; 26 Dec; thousands |
| 13 | same_event | Dutch court/Meta; bans/halts sales; Meta smart glasses; Netherlands; ~24-25 Dec |
| 15 | same_event | minister/Albanese govt vs Coalition; accuses stoking fear; AI cyber attacks; Australia; ~24 Dec |
| 16 | same_event | smart glasses; urgent calls for tougher regulation; smart glasses; Australia; 26 Dec |
| 17 | same_event | elderly woman/mother & man/son; pulled from fire, woman dies, son critical; house fire; Logan Qld; 26-27 Dec; 2, 5 crews |
| 18 | same_event | Dustin Poirier; reveals; irreversible brain damage; 24 Dec |
| 19 | same_event | Erin Patterson; awaits High Court appeal decision; appeal; 24 Dec; 3rd Christmas in prison |
| 20 | same_event | customers/investor group; thrown lifeline; liquidated camper-trailer business ($11m); Australia; 28 Dec; $11m |
| 21 | same_event | HBO Harry Potter TV series; release/reviews; Philosopher's Stone adaptation; 25 Dec; 2 episodes |
| 22 | same_event | Queensland police officer; dies chasing man; police station/chase; Queensland; 26 Dec; 1 officer |
| 23 | same_event | US/Trump; precision strike; military facility/naval shipyard; Havana Cuba; 28 Dec |
| 25 | same_event | VietJet Australia; first plane arrives/lands; first jet; Brisbane; 24 Dec; 10+ jets planned |
| 26 | same_event | man; fined/evicted; MCG field dressed as ICC official; MCG; Boxing Day Test; 1 man |
| 27 | same_event | retirement-home fire; fire kills; retirement home; Porto Belo, Brazil; 25 Dec; 14 dead |
| 28 | same_event | Jarman Impey/AFL star; boat capsized, missing then body found; boat/Murray River; Torrumbarry/Moama; 28-29 Dec; 31yo, 4 in water, 3 hospital |
| 29 | same_event | Covid cases/new variant; double/surge; Covid-19/PJ.2.1; Tasmania/Australia; pre-Christmas; doubled |
| 30 | same_event | mother of two; killed by falling tree; tree/holiday home; near Daylesford Vic; 28 Dec; 1 woman |
| 31 | same_event | Tony Popovic/Football Australia; departs, replacement search; Socceroos coach role; Australia; 27-28 Dec |
| 32 | same_event | Jim Maxwell; announces retirement; ABC cricket commentary; MCG/SCG; 28-29 Dec; 53 years, 76yo |
| 33 | same_event | Radomir Saicic/Serbia students; wins/tips presidential vote, aftermath; presidential election; Serbia; ~28 Dec |
| 34 | different_event | A Havana street feature on hopes for regime change vs a separate march opposing the US attack. |
| 35 | same_event | storms/wild weather; batter NSW, power outages; power/flooding/king tides; NSW/Victoria; 24-25 Dec; thousands without power |
| 36 | same_event | dog/teenage boy; slashed with machete; dog/brawl; Orange NSW; 28 Dec |
| 37 | same_event | Kevin Caton/ex-AFL player; charged over one-punch attack; man in induced coma; Perth (Si Paradiso); 29 Dec; 1 punch |
| 38 | same_event | Boyden George 18yo; dies in car crash; car crash; South Trayning WA; 25-26 Dec; 18, also 14yo |
| 39 | different_event | David Jones store closures (nine stores) mixed with the separate rescue/debt-recovery story (buyer search, Hilco). |
| 40 | same_event | Manchester United/Nottingham Forest; Man Utd win 2-0, Rashford goal; PL match; Nottingham; 27 Dec; 2-0 |
| 41 | different_event | The US strike on Cuba mixed with a separate Miami street celebration by Cuban-Americans. |
| 42 | same_event | Joel Davies/Australian cricket; first-ball wicket habit; cricket T20/BBL; Australia; 27 Dec; first ball |
| 43 | same_event | Iran/US (Vance); Iran rejects direct talks; negotiations/war; Iran/US; ~28 Dec |
| 44 | same_event | Labor/Anthony Albanese; support plunges; Newspoll; Australia; 26 Dec; 25pc, down 10 |
| 45 | different_event | The US strike on Cuba mixed with reactions and other events: Albanese statement, ASX/Wall St, European protests, activists. |
| 46 | same_event | motorcyclist/Qld Police; pursuit, tunnel escape; motorcycle; Brisbane south; 27 Dec; 1 rider |
| 47 | same_event | players' union/Cricket Australia; warns on contracts; player contracts/franchise deals; Australia; 27 Dec |
| 48 | same_event | South Africa/England; 2nd Test days 1-3, Bedingham 182; Test match; Centurion; 26-28 Dec; 385 lead, 182 |
| 49 | same_event | Victoria Police; crackdown shuts stores; black-market tobacco; Victoria 50 suburbs; ~26-27 Dec; 211 stores |
| 50 | same_event | Qantas; launches first non-stop flight; Las Vegas route; Australia-Las Vegas; 28 Dec; first |
| 51 | same_event | Supré/Cotton On; cyber attack stole card details, apologises; card details; Australia/online; 25 Dec; 32,000 customers |
| 52 | same_event | Bunnings; data breach warning; customer records; Australia/online; 27-28 Dec; 70,000 records |
| 53 | different_event | Altona Pier jet ski deaths mixed with 'Tributes for young mum killed in tree fall tragedy' (a tree-fall death, not the jet ski). |
| 54 | same_event | Sydney Roosters/Herbie Farnworth; signs deal; NRL contract from 2028; Sydney; 24-25 Dec; $1.2m/yr |
| 55 | same_event | Australia cricket; four changes; Boxing Day Test squad; MCG; 24-25 Dec; 4 changes |
| 56 | same_event | family of three; Jeep drives over tent; Jeep/tent; Riverland SA; 27-28 Dec; 3 injured |
| 57 | same_event | Victorian parliament/Wilson govt; blocks bail bill, passes adult-crime laws; bail laws; Victoria; 24 Dec; one-strike bail |
| 58 | same_event | JK Rowling; backs/loves; new Harry Potter/Snape casting; 27 Dec |
| 59 | same_event | Legend of Zelda movie; first trailer released; trailer/Sam Neill role; ~24-25 Dec |
| 60 | same_event | Jelena Dokic; announces engagement; Yane Veselinov; Melbourne; 26-28 Dec |
| 61 | same_event | Trump/US/China; signs bill, China threatens retaliation; AI chip export restrictions; US/China; 24 Dec |
| 62 | same_event | KPMG International; approves bailout; Australian offshoot; Australia; 24 Dec |
| 63 | different_event | The US strike on Cuba mixed with protests, tanker-plane repositioning, opinion pieces and other side stories. |
| 64 | same_event | Steve Smith; retirement speculation; Test series vs NZ; Sydney; 27-28 Dec |
| 65 | same_event | 17yo boy; rock thrown through car window; rock/car; Bentley Perth; 29 Dec; 17yo |
| 66 | same_event | Beyond The Valley festival; cancels first 2 days; festival; west Melbourne; 27-28 Dec; 2 days |
| 67 | same_event | Australian box office; passes $1bn; box office; Australia; 28 Dec; $1bn |
| 68 | same_event | German apartment building; collapse after explosion; building; western Germany; 28 Dec; 2 dead, 3 missing |
| 69 | same_event | Janus Electric; grounds fleet; EV truck battery fire; Sydney Moorebank; 27-28 Dec; $28m shares |
| 70 | same_event | Russia/Ukraine; Christmas ceasefire holds; 48-hour truce; Ukraine; 24-25 Dec; 48 hours |
| 71 | same_event | NSW government; push to overhaul payments; child crime-victim payments/Bondi ruling; NSW; 29 Dec |
| 72 | same_event | US ITC/Australian sheep farmers; recommends tariffs/pleads intervention; Australian lamb; US/Australia; ~24-28 Dec; 4-year regime |
| 73 | same_event | Australia cricket; batting collapse/spin weakness; spin bowling; MCG; 26 Dec |
| 74 | same_event | Boko Haram/Chadian soldiers; attack kills 56; military patrol; Lake Chad; 25-26 Dec; 56 dead, 145 wounded |
| 75 | same_event | Jake Paul/Cédric Doumbé; knockout loss; cruiserweight fight; Dubai; 24-25 Dec; 6th-round KO |
| 76 | same_event | fans/Cameroon stadium; crush/stampede; Tiakola concert; Yaoundé Cameroon; 26 Dec; 21 dead, 31 injured |
| 77 | same_event | Australian weather/Christmas; wet and chilly Christmas; Christmas Day weather; south-east Australia; 25 Dec |
| 80 | different_event | 97-link Cuba super-cluster mixing the strike with markets, protests, opinion, explainers and reactions (several distinct events). |
| 81 | different_event | Same as group 53: Altona Pier jet ski deaths mixed with the tree-fall tribute headline. |
| 82 | different_event | David Jones closures mixed with the separate rescue/debt-recovery story (superset of group 39). |
| 83 | same_event | same as G28: Jarman Impey; boat capsized, missing then body found; boat/Murray River; Torrumbarry/Moama; 28-29 Dec; 31yo |
| 84 | different_event | Qantas's first non-stop Las Vegas flight mixed with VietJet Australia's first plane in Brisbane. |
| 85 | same_event | same as G70: Russia/Ukraine; Christmas ceasefire holds; 48-hour truce; Ukraine; 24-25 Dec; 48 hours |
| 86 | same_event | same as G52: Bunnings; data breach warning; customer records; Australia/online; 27-28 Dec; 70,000 |

Not one event: G34 (Havana street feature vs anti-attack march); G39 (David Jones closures + rescue/debt story); G41 (Cuba strike + Miami celebration); G45 (Cuba strike + reactions/markets/protests); G53 (Altona jet ski deaths + tree-fall tribute); G63 (Cuba strike + protests/opinion/tankers); G80 (97-link Cuba mega-cluster); G81 (same as G53); G82 (David Jones closures + rescue/debt); G84 (Qantas Las Vegas flight + VietJet first plane).

## 2. Cross-headline merged-pair precision

Selection: from `docs/event-2b-review10-audit.json` `pairs`, all pairs with `titleA != titleB` (1,247; same as `verdictSource != same_headline`), file order, every 6th starting at the first: `cross[::6]` = 208 pairs.

Result: **180/208 = 0.8654 (86.5%)**; **28 wrong**. Engine labels on these 208 (context only): correct on engine correct/hand=69, correct on engine correct/independent=8, correct on engine unlabelled/independent=94, correct on engine wrong/independent=9, wrong on engine correct/hand=7, wrong on engine unlabelled/independent=20, wrong on engine wrong/independent=1.

| # | Card id | Headline A | Headline B | Why wrong |
|---:|---|---|---|---|
| 15 | `ev_783fe50b337f` | Sydney Roosters sign Herbie Farnworth on major deal from… | Screen Queen TV Reviews: Mark Rober’s new show, Black Sno… | Roosters signing Herbie Farnworth vs TV review column; 'Dolphins' is a TV show here, not the NRL club. |
| 16 | `ev_783fe50b337f` | Sydney Roosters sign Herbie Farnworth on major deal from… | Screen Queen TV Reviews: Mark Rober’s new show, Black Sno… | Roosters signing Herbie Farnworth vs the same TV review column; only the word 'Dolphins' overlaps. |
| 17 | `ev_87cbb1aaca50` | Trump says Marco Rubio has been speaking with Cuba ‘a lot’ | The Murdoch primary: mogul’s attacks threaten Vance bid t… | Trump/Rubio talks with Cuba vs a Murdoch/Vance/Rubio succession story; different events. |
| 22 | `ev_c2cae34a7cf0` | Bunnings warns all online customers they may have been af… | Credit card details leaked in Electrolux hack, Bunnings b… | Bunnings cyber-attack warning vs an Electrolux hack story; different company and different breach. |
| 23 | `ev_c2cae34a7cf0` | Credit card details leaked in Electrolux hack, Bunnings b… | Bunnings can’t confirm full scale of hack weeks after 70,… | Electrolux card-detail hack story vs Bunnings 70,000-record breach; different company and breach. |
| 36 | `ev_522accc32f30` | Hezbollah says top commander killed in Israeli strike nea… | Israel military denies strikes that caused large fire nea… | Hezbollah commander killed in an Israeli strike vs a later alleged Beirut fire strike that Israel denies. |
| 37 | `ev_522accc32f30` | Israel launches wave of strikes on eastern Lebanon, after… | Israel military denies strikes that caused large fire nea… | Israel's wave of strikes in eastern Lebanon vs the denied Beirut fire strikes; different target area and action. |
| 49 | `ev_ef6cdba25371` | Australia vs New Zealand LIVE: Cummins, Aussies desperate… | How Channel Nine broke the news of Shane Warne and Glenn… | Live Australia-New Zealand Test at the MCG vs a 2006 Shane Warne/Glenn McGrath retirement feature. |
| 59 | `ev_851de570913e` | ‘Heartbreak of losing you’: Tributes flow for Melbourne m… | Two swimmers killed after being hit by a jet ski next to… | Adrian Blanksby's Murray River jet ski death vs the Altona Pier double fatality; different place and incident. |
| 60 | `ev_851de570913e` | ‘Heartbreak of losing you’: Tributes flow for Melbourne m… | Two killed in horror jetski accident | Murray River jet ski death tribute vs the Altona Pier double fatality. |
| 61 | `ev_851de570913e` | ‘Heartbreak of losing you’: Tributes flow for Melbourne m… | Man, child killed by jetski while swimming | Murray River jet ski death tribute vs the Altona Pier double fatality. |
| 62 | `ev_851de570913e` | ‘Heartbreak of losing you’: Tributes flow for Melbourne m… | Double fatal tragedy sparks pleas for jet ski ban | Murray River jet ski death tribute vs the Altona Pier double fatality (jet ski ban call). |
| 63 | `ev_851de570913e` | ‘Heartbreak of losing you’: Tributes flow for Melbourne m… | Jet ski rules under scrutiny after double fatal tragedy | Murray River jet ski death tribute vs the Altona Pier double fatality (jet ski rules scrutiny). |
| 65 | `ev_851de570913e` | Two swimmers killed after being hit by a jet ski at Alton… | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | 'My beautiful boy' is the Murray River (Adrian Blanksby) tribute, not the Altona Pier deaths. |
| 69 | `ev_851de570913e` | Man and child killed after jetski hits swimmers near Melb… | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Altona Pier double fatality vs the Murray River (Adrian Blanksby) tribute. |
| 73 | `ev_851de570913e` | Two swimmers killed after being hit by a jet ski next to… | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Altona Pier double fatality vs the Murray River (Adrian Blanksby) tribute. |
| 84 | `ev_851de570913e` | Two swimmers dead after being struck by jetski | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Altona Pier double fatality vs the Murray River (Adrian Blanksby) tribute. |
| 88 | `ev_851de570913e` | Two killed when struck by jet-ski at Altona Pier | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Altona Pier double fatality vs the Murray River (Adrian Blanksby) tribute. |
| 94 | `ev_851de570913e` | Two killed in horror jetski accident | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Altona Pier double fatality vs the Murray River (Adrian Blanksby) tribute. |
| 96 | `ev_851de570913e` | Man and child killed after jetski hits swimmers near Melb… | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Altona Pier double fatality vs the Murray River (Adrian Blanksby) tribute. |
| 102 | `ev_851de570913e` | Arrest made as man and girl die after being hit by jetski… | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Altona Pier double fatality vs the Murray River (Adrian Blanksby) tribute. |
| 104 | `ev_851de570913e` | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Man, child killed by jetski while swimming | Murray River (Adrian Blanksby) tribute vs the Altona Pier double fatality. |
| 105 | `ev_851de570913e` | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | ‘He is loved by everyone’: Altona jet-ski victim remember… | Murray River (Adrian Blanksby) tribute vs the Altona Pier double fatality. |
| 106 | `ev_851de570913e` | Man, child killed by jetski while swimming | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Altona Pier double fatality vs the Murray River (Adrian Blanksby) tribute. |
| 113 | `ev_851de570913e` | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Two killed in jetski crash | Murray River (Adrian Blanksby) tribute vs the Altona Pier double fatality. |
| 114 | `ev_851de570913e` | ‘My beautiful boy’: Mum’s heartbreaking tribute after son… | Moments after jet-ski crash at Altona Pier | Murray River (Adrian Blanksby) tribute vs the Altona Pier double fatality. |
| 127 | `ev_fc0065ec5314` | An AI attack on a central bank and UBS in Miami? One bank’s 10 wild predictions for 2027 | Cuban Americans in Miami hail Trump and celebrate US strikes on the island | A 2027 bank-prediction listicle that mentions Miami vs Cuban-Americans celebrating the US strikes in Miami. |
| 199 | `ev_d8b48f167bf2` | Timelapse Shows Cuban Airspace Emptying After US Strike | Putin admits Russian missile crossed into Finland, says it was ‘unintentional’ | Cuban airspace emptying after the US strike vs Putin admitting a Russian missile crossed into Finland. |

**Wrong indices (28):** 15, 16, 17, 22, 23, 36, 37, 49, 59-63, 65, 69, 73, 84, 88, 94, 96, 102, 104-106, 113-114, 127, 199. **Correct indices (180):** 1-14, 18-21, 24-35, 38-48, 50-58, 64, 66-68, 70-72, 74-83, 85-87, 89-93, 95, 97-101, 103, 107-112, 115-126, 128-198, 200-208.

Biggest single cause: the **jet ski incident collision in card `ev_851de570913e`** — 18 of 28 wrong pairs mix the Altona Pier double fatality with the separate Murray River jet ski death of Adrian Blanksby (including the "My beautiful boy" tribute, which the fixture story grouping ties to the Murray River death). Next: Bunnings breach vs Electrolux hack (2); `Dolphins` NRL club vs TV show (2); Hezbollah commander killing vs separate denied Beirut fire strikes (2); Warne/McGrath 2006 retirement feature in a live MCG Test card (1); Trump/Rubio Cuba talks vs Murdoch/Vance succession (1); Miami bank-prediction listicle vs Miami strike celebration (1); Cuban airspace vs Putin/Finland missile (1).

## 3. Card check

Population: 450 multi-outlet cards in `docs/event-2b-review10-cards.json`. Top 40: sorted by `recordCount` desc, tie-break `cardId` asc (ranks 40/41 both have 4 records). Random 40 from remaining 410: `random.Random(14).sample(rest, 40)`.

Result: **5 mixed of top 40, 0 mixed of random 40, 5 mixed of 80**.

| Rank | Card id | Records | Verdict | Two events (if mixed) |
|---:|---|---:|---|---|
| 1 | `ev_851de570913e` | 28 | mixed | Altona Pier jet ski double fatality vs Murray River jet ski death of Adrian Blanksby (records 1, 14, 19 are the Murray River event). |
| 2 | `ev_1b896c1a8430` | 23 | one_event | |
| 3 | `ev_b5238fbbad13` | 20 | one_event | |
| 4 | `ev_fff559603d84` | 12 | one_event | |
| 5 | `ev_53bdd5b5fc46` | 10 | one_event | |
| 6 | `ev_b44c7ebed1a6` | 9 | one_event | |
| 7 | `ev_233446b5f329` | 8 | one_event | |
| 8 | `ev_522accc32f30` | 8 | mixed | Israeli strike killing Hezbollah commander (and funeral) vs separate eastern-Lebanon strike wave and alleged Beirut fire strike that Israel denies. |
| 9 | `ev_63e0549fd403` | 8 | one_event | |
| 10 | `ev_783fe50b337f` | 8 | mixed | Sydney Roosters signing Herbie Farnworth vs Screen Queen TV review column ('Dolphins: My Close Encounters' is a TV show). |
| 11 | `ev_ef6cdba25371` | 8 | mixed | Australia v New Zealand Test at the MCG vs 2006 Shane Warne/Glenn McGrath/Langer retirement feature (records 7-8). |
| 12 | `ev_1a0988da2c70` | 7 | one_event | |
| 13 | `ev_ac48e2032d36` | 7 | one_event | |
| 14 | `ev_1af7581fe856` | 6 | one_event | |
| 15 | `ev_33cbd05a014b` | 6 | one_event | |
| 16 | `ev_9f7a0ccfb6c5` | 6 | one_event | |
| 17 | `ev_c2cae34a7cf0` | 6 | mixed | Bunnings cyber-attack/data breach vs Electrolux card-detail hack (records 3-4 are the Electrolux breach). |
| 18 | `ev_f574ebea1e69` | 6 | one_event | |
| 19 | `ev_0014897b4834` | 5 | one_event | |
| 20 | `ev_0fcb9179c59a` | 5 | one_event | |
| 21 | `ev_130cb969f532` | 5 | one_event | |
| 22 | `ev_1b8be8de5620` | 5 | one_event | |
| 23 | `ev_33f5e76809ee` | 5 | one_event | |
| 24 | `ev_3535b0ed6592` | 5 | one_event | |
| 25 | `ev_44401e735db7` | 5 | one_event | |
| 26 | `ev_4793fe1d28df` | 5 | one_event | |
| 27 | `ev_59cdca9b7079` | 5 | one_event | |
| 28 | `ev_9228a652412c` | 5 | one_event | |
| 29 | `ev_9abe36d4b03d` | 5 | one_event | |
| 30 | `ev_bb999d04b0b2` | 5 | one_event | |
| 31 | `ev_daa4e539660e` | 5 | one_event | |
| 32 | `ev_e15e60d9f80d` | 5 | one_event | |
| 33 | `ev_f55e8219a1ee` | 5 | one_event | |
| 34 | `ev_059ac14b194b` | 4 | one_event | |
| 35 | `ev_08386a997777` | 4 | one_event | |
| 36 | `ev_0b180c128f6c` | 4 | one_event | |
| 37 | `ev_0b671bb3f54c` | 4 | one_event | |
| 38 | `ev_0dee8a956a11` | 4 | one_event | |
| 39 | `ev_1154e1124ecd` | 4 | one_event | |
| 40 | `ev_131eb0e71859` | 4 | one_event | |

Borderline top-40 counted one_event (commentary/context on the same event, not a second incident): `ev_f574ebea1e69` (rank 18) includes a Cummins Test-captain succession feature; `ev_4793fe1d28df` (rank 26) includes a listicle on the eight countries where Trump ordered strikes this year.

Random 40: **all one_event**: `ev_547dbc6c5249`(3), `ev_aa95013d93e1`(2), `ev_cddfe101cea1`(2), `ev_e847e4f1c1bc`(2), `ev_b8817cbfbbac`(2), `ev_83af1399c7fe`(2), `ev_12ef8c36b26c`(2), `ev_1bfae4f14426`(2), `ev_dfa4ccddaf4e`(2), `ev_18eac8f21efc`(2), `ev_2469ddb23415`(2), `ev_df4112d8a1d6`(2), `ev_1923ca2ead41`(3), `ev_bd3d5dd0c600`(2), `ev_664cb2894a44`(2), `ev_2bf5bbe39de6`(2), `ev_6eb61128c423`(2), `ev_c7a4cba00ddb`(2), `ev_55e2535d9177`(2), `ev_544c73c4925f`(2), `ev_f028711ac68a`(2), `ev_6e16b434d8df`(3), `ev_196cfa2d2753`(2), `ev_05cc9646f959`(2), `ev_2fb436c917b0`(2), `ev_4553972948e7`(2), `ev_192e560bd115`(2), `ev_459d35c12090`(2), `ev_aef1f2cc2f8d`(2), `ev_7c26f4c3e8f5`(2), `ev_9937ed4066a5`(3), `ev_ace157b0feed`(3), `ev_8b16aac3c354`(2), `ev_c06ae7d63907`(2), `ev_bef8cddcc708`(2), `ev_1ea301f91753`(2), `ev_be276c9f98e9`(3), `ev_245263576ce6`(4), `ev_0a7a3c2a051b`(3), `ev_71a319c23f47`(3).

## Commands run (rerun)

```bash
git clone https://github.com/rommel-exe/breadth.git breadth
cd breadth && git checkout review4/event2b && git rev-parse HEAD   # d7786498fa102249abd5b6414b33132aacaec1f1
```

Sampling snippet from `breadth/` (uses only `collector/event.py` `build_cards` and `tools/snapshot_fixture.py` `load_fixture`, read-only; card ids/counts matched `docs/event-2b-review10-cards.json` exactly, 450 cards, 0 mismatches):

```python
import sys, json, random
from pathlib import Path
ROOT = Path('.').resolve(); sys.path[:0] = [str(ROOT/'collector'), str(ROOT/'tools')]
import event as E
from snapshot_fixture import load_fixture
_idx, _stories, articles = load_fixture()
_r, cards = E.build_cards(articles)
multi = [c for c in cards if len(c.get('outlets') or []) >= 2]
groups = json.loads((ROOT/'docs/event-2b-review10-groups.json').read_text())['groups']
audit = json.loads((ROOT/'docs/event-2b-review10-audit.json').read_text())
cross = [p for p in audit['pairs'] if p.get('titleA') != p.get('titleB')]
sample = cross[::6]                 # 208 pairs, audit file order, every 6th
rows = json.loads((ROOT/'docs/event-2b-review10-cards.json').read_text())['cards']
ranked = sorted(rows, key=lambda r: (-r['recordCount'], r['cardId']))
top40 = ranked[:40]
rand40 = random.Random(14).sample(ranked[40:], 40)
print(len(multi), len(groups), len(cross), len(sample), len(top40), len(rand40))
# 450 81 1247 208 40 40
```

## What I could not determine

- Pair 121 (card `ev_f4f18a67bf40`, "Aussie TV veteran dead") has no summaries; marked correct on identical headline wording, but the person's identity is unverified.
- Single-headline groups (G15, G16, G19, G22, G26, G47, G50, G67, G71, G77) and many single-story cards: "one event" describes that one story, not multi-outlet confirmation.
- Pair 21 (AFR morning wrap "Bunnings ...; Melbourne to Hobart yacht race cancelled" vs Bunnings warning) is counted correct because the shared Bunnings breach is the main item; the wrap also contains a different event.
- Judged from headlines and fixture summaries only, not full article text; some summaries are empty.