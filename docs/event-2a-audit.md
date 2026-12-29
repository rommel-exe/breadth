# Event 2A independent audit

Read-only check of the live Breadth data on 29 December 2026. I changed nothing in the Breadth repo.

- Live snapshot: `index.json` updated `2026-12-29T06:04:36Z`. 3,033 articles in 1,823 stories. Index quality reports 1,390 single-outlet stories, 118 clean multi-outlet cards, 297 same-owner copy stories and 4 syndicated stories. It reports 65 cards with an agreement element out of 132 broad clean cards (49%).
- Sample seed: **20261229**. I sorted the multi-outlet and single-outlet populations by story id, then used Python `random.Random(20261229).sample` without replacement for 80 multi-outlet cards and 40 single-outlet cards. Multi-outlet population = 118 clean cards (2+ outlets, 2+ distinct reports, not same-owner copy or syndicated). Single-outlet population = 1,390 stories with `outletCount == 1`.
- Text used: the live shards contain only **headline and feed snippet** (summary). They do not contain full article bodies. I read every available headline and snippet for all 120 stories, including sub-articles stored under an outlet. In the 80 multi-outlet stories, 49 of 350 outlet rows (14.0%) had no snippet; 17 of the 40 single-outlet stories were headline-only. This is a hard limit on any typed extractor, so I label from the text Breadth actually holds.
- One-row summary: 120 stories labelled. 11 of 80 multi-outlet cards contain a wrong article. 14 of the 120 stories had at least one same-event counterpart in another live card.

## 1. Hand-labelled sample

The sheet below is in sample order. `Same event?` is `no` when at least one article in the live card reports a different specific happening. Updates to the same happening (missing person becomes body found, injured person dies) stay `yes`. `Wrong article` uses outlet ids. `Action` is my one-word label; `other` means a real news action outside my 28 actions, and `none` means no news event (review, recipe, profile, weather report, etc.).

| # | kind | story id | Event in plain words | Same event? | Wrong article | Action |
|---:|---|---|---|---|---|---|
| 1 | multi | `s_b6faba34045a` | Alleged Christmas Eve intruder rescued after roof chase in Diggers Rest | yes | - | rescue |
| 2 | multi | `s_af19cd22b3b0` | David Jones closes nine stores after voluntary administration | yes | - | close |
| 3 | multi | `s_e2b8cc875b2d` | Sam Wood's stepdaughter Eve Markoski-Wood breaks social media silence | yes | - | speak |
| 4 | multi | `s_2ac8421e55f5` | Retailers report flat 3.6pc Boxing Day sales growth | yes | - | report |
| 5 | multi | `s_550d54228427` | Man charged with murder after 92-year-old body found in freezer at Cooma | no | herald-sun, mercury | charge |
| 6 | multi | `s_2769fd26b7ce` | Nigeria approves three mining lease transfers to Chariot Resources | yes | - | deal |
| 7 | multi | `s_f8dbd001b5df` | Illawarra Hawks beat New Zealand Breakers in NBL | yes | - | win |
| 8 | multi | `s_706473562a94` | Aiden Markram's thrown bat hits England fan at Centurion | yes | - | attack |
| 9 | multi | `s_286b549b59f3` | Kyiv ballet performs Christmas show weeks after opera house drone damage | yes | - | other |
| 10 | multi | `s_facd6953ea18` | Man arrested after 65-year-old stabbed with spear gun at Wallsend | yes | - | charge |
| 11 | multi | `s_ac0bd25be41c` | Teen driver airlifted after ute rolls on Forrest Highway at Myalup | no | courier-mail | crash |
| 12 | multi | `s_93fc2a8e5bed` | Tel Aviv protest against new Israeli government clashes with police | yes | - | protest |
| 13 | multi | `s_1aae61323d75` | Dutch court bans sale of Meta smart glasses over privacy | yes | - | rule |
| 14 | multi | `s_c5d6b14a9792` | Federal police seize Happy Water drug and warn public | no | advertiser, mercury | warn |
| 15 | multi | `s_06abdd73f551` | Minister accuses Coalition over AI-powered cyber attacks | yes | - | warn |
| 16 | multi | `s_7b1b5c9f92cb` | Calls for tougher regulation of smart glasses | yes | - | warn |
| 17 | multi | `s_765100dc1ab3` | Logan house fire kills elderly woman and injures man | yes | - | fire |
| 18 | multi | `s_27011636a132` | Dustin Poirier says he has irreversible brain damage | yes | - | speak |
| 19 | multi | `s_972a7072576c` | Erin Patterson awaits High Court appeal decision in prison | yes | - | rule |
| 20 | multi | `s_0d5c39a2b30a` | Investor group offers lifeline to customers of liquidated camper trailer business | yes | - | deal |
| 21 | multi | `s_b6e6412fbc57` | Review of the new Harry Potter TV series | yes | - | none |
| 22 | multi | `s_101228c0e481` | Queensland police officer dies chasing man from station | yes | - | die |
| 23 | multi | `s_a3e4716499ef` | How the US precision strike on Cuba unfolded | yes | - | strike |
| 24 | multi | `s_61caa9fff815` | Australian councillor says US strikes on Cuba are justified | yes | - | strike |
| 25 | multi | `s_c6d042620744` | VietJet Australia's first plane arrives in Brisbane | yes | - | launch |
| 26 | multi | `s_6dffdc7b9bf8` | Man fined and evicted from MCG after field stunt as ICC official | yes | - | fine |
| 27 | multi | `s_d433ff4b035e` | Christmas Day retirement home fire kills 14 in Brazil | yes | - | fire |
| 28 | multi | `s_f4e37b9c005e` | AFL player Jarman Impey missing then found dead after Murray River boat capsize | yes | - | crash |
| 29 | multi | `s_cd043eb9f5a2` | Covid cases surge in Australia and Tasmania before Christmas | yes | - | report |
| 30 | multi | `s_62d618950c5e` | Mother killed when tree falls on holiday home near Daylesford | yes | - | fall |
| 31 | multi | `s_6c2cb0e54f84` | Tony Popovic quits as Socceroos head coach | yes | - | quit |
| 32 | multi | `s_3b3e4bd02115` | Jim Maxwell announces retirement from ABC cricket commentary | yes | - | quit |
| 33 | multi | `s_827d3facdd46` | Radomir Saicic wins Serbia's presidential election | no | the-australian | elect |
| 34 | multi | `s_e7b3b5d2f12b` | Thousands of Cubans march in Havana against US strike | yes | - | protest |
| 35 | multi | `s_147cf39941c7` | Storms knock out power across NSW and Victoria at Christmas | yes | - | other |
| 36 | multi | `s_ac1ca76be46a` | Dog slashed with machete during brawl in Orange, NSW | yes | - | attack |
| 37 | multi | `s_d3a9e4e1043c` | Ex-AFL player Kevin Caton charged over alleged one-punch attack | yes | - | charge |
| 38 | multi | `s_5320d972f4a0` | Footy player Boyden George dies in crash at South Trayning aged 18 | yes | - | crash |
| 39 | multi | `s_a34dd973d86a` | David Jones closes nine stores as mass closures begin | no | the-australian, herald-sun | close |
| 40 | multi | `s_6de5cdaacd12` | Manchester United beat Nottingham Forest 2-0 | yes | - | win |
| 41 | multi | `s_67c32353f593` | Trump claims Cuban drones threatened the US after strike | yes | - | strike |
| 42 | multi | `s_7a8078df5141` | Feature on cricketer Joel Davies and first-over wickets | yes | - | none |
| 43 | multi | `s_6d5e6d20c7d5` | US seeks direct talks with Iran; Iran dismisses proposal | yes | - | other |
| 44 | multi | `s_0f492d6218fe` | Newspoll shows Labor support falling | yes | - | report |
| 45 | multi | `s_915d7e7b1a21` | Melbourne to Hobart yacht race sets sail after re-route | no | mercury | other |
| 46 | multi | `s_d1176784c2f5` | US launches strikes on Cuba and world reacts | yes | - | strike |
| 47 | multi | `s_ec44630ac263` | Police hunt motorcyclist after tunnel escape in Brisbane | yes | - | other |
| 48 | multi | `s_28e9483dc321` | Players' union warns Cricket Australia over contracts | yes | - | warn |
| 49 | multi | `s_3887b87f64f3` | South Africa build 385-run lead over England on day three | yes | - | play |
| 50 | multi | `s_1907421d711c` | Victoria Police crackdown shuts 211 black market tobacco stores | yes | - | close |
| 51 | multi | `s_b80f76399bdb` | Qantas launches first non-stop Las Vegas flight from Australia | no | guardian-au | launch |
| 52 | multi | `s_a7e4be438ebe` | Supré cyber attack exposes card details of 32,000 shoppers | yes | - | hack |
| 53 | multi | `s_777f8c5773f4` | Bunnings warns customers of possible data breach | yes | - | hack |
| 54 | multi | `s_46ebbfdc910b` | Man and girl killed by jet ski at Altona Pier | no | advertiser, courier-mail | kill |
| 55 | multi | `s_20bfca2bd422` | Sydney Roosters sign Herbie Farnworth from 2028 | yes | - | sign |
| 56 | multi | `s_f0536a87ff23` | Australia name four changes for Boxing Day Test; Renshaw out | yes | - | name |
| 57 | multi | `s_8d458bae0d8e` | Family of three injured when Jeep drives over tent in Riverland | yes | - | crash |
| 58 | multi | `s_18a1fd4a1d9d` | Woolworths runs grocery fire sales as cyber attack losses reach $1.1bn | no | the-west-australian | hack |
| 59 | multi | `s_1b436cd0771b` | Victorian bail bill blocked by One Nation with Labor and Greens | yes | - | other |
| 60 | multi | `s_64e8cbf9ab1f` | JK Rowling backs Snape casting in new Harry Potter series | yes | - | speak |
| 61 | multi | `s_d4d8db483bb8` | Whitby bushfire watch-and-act alert in WA south | no | mercury | fire |
| 62 | multi | `s_a4d03225dc54` | First trailer released for The Legend of Zelda movie | yes | - | other |
| 63 | multi | `s_4d5d5bdb3f4d` | Jelena Dokic announces engagement to Yane Veselinov | yes | - | speak |
| 64 | multi | `s_c845418a238f` | Trump signs bill restricting China's access to AI chips | yes | - | sign |
| 65 | multi | `s_6df7ce934969` | KPMG International approves bailout of Australian branch | yes | - | deal |
| 66 | multi | `s_9ad8e98f081b` | Trump confirms US military precision strike on Cuba | yes | - | strike |
| 67 | multi | `s_f8d8aa0c2a4e` | Speculation grows that Steve Smith may retire after Sydney Test | yes | - | speak |
| 68 | multi | `s_6b4195ad75ca` | Teen hospitalised after rock thrown through car window in Bentley, Perth | yes | - | attack |
| 69 | multi | `s_4f410798911a` | Beyond the Valley festival cancels first two days over extreme weather | yes | - | cancel |
| 70 | multi | `s_f1861099b532` | Australian box office passes $1bn for first time since 2019 | yes | - | report |
| 71 | multi | `s_3d128e483f99` | German apartment building collapses after explosion; rescuers search | yes | - | fall |
| 72 | multi | `s_0d5e187e9b07` | Battery fire grounds Janus Electric truck fleet; shares fall $28m | yes | - | fire |
| 73 | multi | `s_003542e5f19c` | Russia-Ukraine Christmas ceasefire largely holds | yes | - | ceasefire |
| 74 | multi | `s_11487b9b7175` | Bondi terror attack tribunal ruling prompts NSW victim payment reform | no | the-west-australian | rule |
| 75 | multi | `s_34ed595d863a` | US trade panel recommends lamb tariffs on Australia | yes | - | deal |
| 76 | multi | `s_3699eba6bffd` | Australia batting collapse exposes spin weakness before India tour | yes | - | fall |
| 77 | multi | `s_2f05eef6f55b` | Boko Haram attack kills 56 Chadian soldiers at Lake Chad | yes | - | attack |
| 78 | multi | `s_3872db8bec68` | Jake Paul knocked out by Cédric Doumbé in Dubai | yes | - | play |
| 79 | multi | `s_6ad4373bcadf` | Stampede before Tiakola concert in Cameroon kills at least 21 | yes | - | other |
| 80 | multi | `s_2357975317a9` | Wet and chilly Christmas weather across south-east Australia | yes | - | forecast |
| 81 | single | `s_88bde88e1c49` | Review of Illuminati by Michael Taylor | yes | - | none |
| 82 | single | `s_35d89e4f0596` | Weather report for Macedon Ranges | yes | - | forecast |
| 83 | single | `s_d37171fda3c0` | Moora man charged after fleeing police twice and faking theft report | yes | - | charge |
| 84 | single | `s_1260ed503070` | Opinion: rethink smoked salmon at Christmas | yes | - | none |
| 85 | single | `s_73ca723b2044` | Essay: 1986 lab discovery that changed understanding of life | yes | - | none |
| 86 | single | `s_35a435015a21` | Perth heatwave warning with 41C forecast for 2 January | yes | - | forecast |
| 87 | single | `s_6274830d357e` | New Zealand openers dig in after Cummins heroics on day two | yes | - | play |
| 88 | single | `s_b94870e4e09f` | Leftover Christmas recipes | yes | - | none |
| 89 | single | `s_e44fd4e4a1b7` | AFR's 18 predictions for 2027 | yes | - | none |
| 90 | single | `s_a2e857a499a4` | Best Perth concerts of 2026 | yes | - | none |
| 91 | single | `s_8794b785387a` | Car wash owner Anthony Sahade confronts intruders in Woollahra | yes | - | other |
| 92 | single | `s_94b9f1913966` | Sydney producer gets rare Hitchcock stage rights for Rope | yes | - | other |
| 93 | single | `s_e00919cec26b` | Personal essay: Christmas holiday in Colombia with infected bites | yes | - | none |
| 94 | single | `s_212e9e184d30` | Weather report for Redlands Coast | yes | - | forecast |
| 95 | single | `s_fc91bcc79250` | NSW service stations fined $500k in FuelCheck price crackdown | yes | - | fine |
| 96 | single | `s_511cae8b5a8a` | Indian-style Christmas leftover recipes | yes | - | none |
| 97 | single | `s_cdc7190f62a2` | Cyber expert warns fake AusPost delivery texts are top threat | yes | - | warn |
| 98 | single | `s_1035e73495de` | Macron calls on Iran to stop hostile actions against France | yes | - | warn |
| 99 | single | `s_ee1e096ea952` | Weather report for Preston | yes | - | forecast |
| 100 | single | `s_45af582127c3` | Teen charged after Boxing Day crime spree ends in inferno | yes | - | charge |
| 101 | single | `s_2d306427a7f4` | Weather report for Maryborough | yes | - | forecast |
| 102 | single | `s_c7a31382c621` | Blind date: Ben meets Becca | yes | - | none |
| 103 | single | `s_350f4a6b8c50` | Five injured in Kuitpo crash; car engine sparks grass fire | yes | - | crash |
| 104 | single | `s_f73db6792473` | Bonorong Wildlife Sanctuary backdrop for series Wild Hearts Down Under | yes | - | other |
| 105 | single | `s_06197b953b3e` | Nannup bushfire burns 539ha and threatens homes | yes | - | fire |
| 106 | single | `s_b2a5769a13cb` | Callout: have you been stockpiling food and essentials? | yes | - | none |
| 107 | single | `s_51927e1bdec0` | South Australia's 30 biggest Instagram stars ranked | yes | - | none |
| 108 | single | `s_58c1648ca185` | Ukrainian soldier welcomes Christmas truce on front line | yes | - | ceasefire |
| 109 | single | `s_f0891fff4089` | NSW builders close businesses and move interstate | yes | - | close |
| 110 | single | `s_734b63228bb2` | Pedestrian struck by car on Winara Drive, Ingle Farm | yes | - | crash |
| 111 | single | `s_4e3060731b6e` | Profile: could this man be Treasurer by September? | yes | - | none |
| 112 | single | `s_09a304ff8f00` | Building fire in Malaga triggers emergency response | yes | - | fire |
| 113 | single | `s_fb1e94104b88` | Profile: why an 80-year-old gives away her inheritance | yes | - | none |
| 114 | single | `s_215fc1d54161` | Podcast: time travel is possible | yes | - | none |
| 115 | single | `s_276d97f6f437` | Controversial $4.50 item returns to stores | yes | - | other |
| 116 | single | `s_fd588dfe87f9` | BBL highlights: Heat vs Strikers | yes | - | play |
| 117 | single | `s_aca1bb206bad` | Thief wore thongs duct-taped to feet | yes | - | other |
| 118 | single | `s_634fc70faa84` | Property feature: a neat trio in Stratford | yes | - | none |
| 119 | single | `s_2fe0b2aea8b4` | Vote now: top 2026 Premier Cricket moments | yes | - | none |
| 120 | single | `s_45ca08fbcf46` | China's industrial profit growth slows to 4.9 per cent | yes | - | report |

## 2. Score of the current live grouping

### Wrong joins

**11 of 80 multi-outlet cards (13.8%) contain at least one article about a different event.** That is **15 wrong outlet rows out of 350 (4.3%)**. No single-outlet card can have a wrong join. The 11 stories are:

- `s_550d54228427` (#5): wrong outlet(s) `herald-sun, mercury`
- `s_ac0bd25be41c` (#11): wrong outlet(s) `courier-mail`
- `s_c5d6b14a9792` (#14): wrong outlet(s) `advertiser, mercury`
- `s_827d3facdd46` (#33): wrong outlet(s) `the-australian`
- `s_a34dd973d86a` (#39): wrong outlet(s) `the-australian, herald-sun`
- `s_915d7e7b1a21` (#45): wrong outlet(s) `mercury`
- `s_b80f76399bdb` (#51): wrong outlet(s) `guardian-au`
- `s_46ebbfdc910b` (#54): wrong outlet(s) `advertiser, courier-mail`
- `s_18a1fd4a1d9d` (#58): wrong outlet(s) `the-west-australian`
- `s_d4d8db483bb8` (#61): wrong outlet(s) `mercury`
- `s_11487b9b7175` (#74): wrong outlet(s) `the-west-australian`

Three clear examples: `s_550d54228427` (#5) joins a Cooma freezer murder with Townsville and North Queensland deaths; `s_c5d6b14a9792` (#14) joins a Sydney drug seizure with an Adelaide beach traffic story; `s_46ebbfdc910b` (#54) joins the Altona jet-ski deaths with a South Australian ute fall. Other examples: `s_ac0bd25be41c` (#11, WA crash plus Queensland Irukandji sting), `s_b80f76399bdb` (#51, Qantas Las Vegas flight plus VietJet first plane), `s_d4d8db483bb8` (#61, WA fire plus Tasmanian fire).

### Missed same-event splits

**At least 8 same-event clusters are split across separate live cards. 14 of the 120 sheet stories have a same-event counterpart in another card.** The count is conservative; I only counted clusters I could confirm from headline, snippet, link or shared rare names. The biggest clusters:

- US strike on Cuba: 5 live cards in the sheet (`s_9ad8e98f081b`, `s_d1176784c2f5`, `s_67c32353f593`, `s_a3e4716499ef`, `s_61caa9fff815`), plus reaction/march pieces. One event is spread over at least 5 cards. **Example ids:** `s_9ad8e98f081b`, `s_d1176784c2f5`, `s_a3e4716499ef`.
- Altona jet-ski deaths: 6 live cards (`s_46ebbfdc910b`, `s_173697e7bc5f`, `s_ff20d186cabc`, `s_84ce1d65c222`, `s_9739fcd833e4`, `s_e9e26c72b8b9`). **Example ids:** `s_46ebbfdc910b`, `s_173697e7bc5f`, `s_ff20d186cabc`.
- David Jones nine-store closure: `s_af19cd22b3b0` and `s_a34dd973d86a`.
- Jarman Impey Murray River boat death: `s_f4e37b9c005e` and `s_cd10b37f5124` (plus single-outlet follow-ups).
- VietJet first plane arrives: `s_c6d042620744`, while a Guardian VietJet article sits wrongly inside `s_b80f76399bdb`.
- Ukraine Christmas truce: `s_003542e5f19c` and `s_58c1648ca185`.
- Bunnings data breach: `s_777f8c5773f4`, `s_c29af9678bc5`, `s_0076fbef9b40`.
- Woolworths cyber-attack fire sales: `s_18a1fd4a1d9d`, `s_864a5e3314ac`.

On the sample alone, the false-join rate (13.8% of multi-outlet cards) and the split rate (14 of 120 cards, 11.7%) are both high enough that a rebuilt event record must beat the current design on both, not just on one.

### Single-outlet sample

All 40 single-outlet cards are trivially one article. The useful finding is composition: 17 were headline-only, and 18 had no news event at all (reviews, recipes, personal essays, weather reports, profiles, lists, a podcast, a property feature, a vote). Any closed action list and any agreed-fact coverage estimate must separate news events from this long tail.

## 3. My closed action list and reach

I built 28 one-word actions from the 120 events, plus `other` for a real news action outside the 28 and `none` for no news event. Counts are card reach out of 120. The list is deliberately event-action based; updates to the same event take the same action (for example missing then body found is `crash`).

| Action | Reach | Share |
|---|---:|---:|
| none | 18 | 15.0% |
| other | 13 | 10.8% |
| crash | 6 | 5.0% |
| warn | 6 | 5.0% |
| fire | 6 | 5.0% |
| forecast | 6 | 5.0% |
| speak | 5 | 4.2% |
| report | 5 | 4.2% |
| charge | 5 | 4.2% |
| strike | 5 | 4.2% |
| close | 4 | 3.3% |
| deal | 4 | 3.3% |
| attack | 4 | 3.3% |
| play | 4 | 3.3% |
| rule | 3 | 2.5% |
| fall | 3 | 2.5% |
| hack | 3 | 2.5% |
| win | 2 | 1.7% |
| protest | 2 | 1.7% |
| launch | 2 | 1.7% |
| fine | 2 | 1.7% |
| quit | 2 | 1.7% |
| sign | 2 | 1.7% |
| ceasefire | 2 | 1.7% |
| rescue | 1 | 0.8% |
| die | 1 | 0.8% |
| elect | 1 | 0.8% |
| kill | 1 | 0.8% |
| name | 1 | 0.8% |
| cancel | 1 | 0.8% |
| **Total** | **120** | **100.0%** |

Reach is long-tailed. No single action reaches more than 6 events (5%) once `none` and `other` are set aside; the largest are crash, warn, fire and forecast at 6 each. `none` has 18 events and `other` has 13. That is the main warning for the closed list: the 28 news actions cover 89 of 120 sample events (74.2%) and 71 of 80 multi-outlet events (88.8%), but only 18 of 40 single-outlet events (45.0%). A 20 to 30 action list is viable for grouped news cards, not for the whole feed.

## 4. What typed patterns can extract, and where they fail

The table gives, for each event, what a typed pattern could reliably take from Breadth's headline and snippet text. `none` means no reliable value. The last column names the concrete failure I saw.

| # | story id | Subject | Action | Number | Place | Day | Where a typed pattern fails |
|---:|---|---|---|---|---|---|---|
| 1 | `s_b6faba34045a` | alleged intruder | rescue | none | Diggers Rest, Victoria | Christmas Eve | No name or age; "tight squeeze" not a slot; some outlets have no snippet |
| 2 | `s_af19cd22b3b0` | David Jones | close | nine stores; 23 of 28 by January | Australia | Monday, Boxing Day sales | Counts conflict (nine vs 23 vs 28); "188 years" is not the event count |
| 3 | `s_e2b8cc875b2d` | Eve Markoski-Wood; Sam Wood | speak | none | none | none | No number, place or day; relationship words (stepdaughter) vary; action is a social post |
| 4 | `s_2ac8421e55f5` | retailers; Boxing Day sales | report | 3.6pc rise | Australia | Boxing Day | "3.6pc rise" and "flat" conflict; three outlets give no number |
| 5 | `s_550d54228427` | Cooma man; 92-year-old man | charge | 92 | Cooma, NSW | Sunday | Two wrong articles add Townsville and North Queensland deaths; age is "elderly" in some outlets; "hospital" place is noise |
| 6 | `s_2769fd26b7ce` | Chariot Resources; Nigeria | deal | three leases | Nigeria; Fonlo and Saki | none | No day; company and project names vary; "three" can attach to leases or projects |
| 7 | `s_f8dbd001b5df` | Illawarra Hawks; NZ Breakers | win | 11-point win; fifth straight win | none | none | No place or day; two team names and two numbers; "star's injury" adds another subject |
| 8 | `s_706473562a94` | Aiden Markram; England fan | attack | none | Centurion | none | No number or day; "second Test" can be misread as a fact; accident vs sanction |
| 9 | `s_286b549b59f3` | ballerinas; Kyiv National Opera House | other | none | Kyiv | Christmas Eve | "weeks after" is relative; no number; action is perform, not in closed list |
| 10 | `s_facd6953ea18` | 39-year-old man; 65-year-old man | charge | 39; 65 | Wallsend, Newcastle | Sunday morning | Two ages; arrest vs charge; street place absent; "spear gun" is a weapon, not a slot |
| 11 | `s_ac0bd25be41c` | teenage driver; ute | crash | none | Forrest Highway, Myalup, WA | none | Wrong article is a Queensland Irukandji sting; "teen" gives no age; no day |
| 12 | `s_93fc2a8e5bed` | protesters; Israeli police | protest | thousands | Tel Aviv | Saturday night | "thousands" is vague; protest direction is contradictory (anti-government vs pro-Netanyahu); one date only in subarticle |
| 13 | `s_1aae61323d75` | Dutch court; Meta | rule | none | Netherlands | Thursday | No number; court is generic; "smart glasses" product name; no specific date |
| 14 | `s_c5d6b14a9792` | AFP; Happy Water | warn | eight times MDMA dose | Sydney | none | Two wrong articles are Adelaide beach traffic; "8 times" is a dose ratio; drug name spelling |
| 15 | `s_06abdd73f551` | minister; Coalition | warn | none | Australia | none | No names, number or date; "AI-supercharged" is not a fact; accuse vs warn |
| 16 | `s_7b1b5c9f92cb` | smart glasses; regulators | warn | none | Australia | none | No named caller, number or date; "alarming" is opinion; subject is a product category |
| 17 | `s_765100dc1ab3` | elderly woman; man; Logan house | fire | none | Logan, Queensland | none | No number in all outlets; status changes from fighting for life to dead; no street |
| 18 | `s_27011636a132` | Dustin Poirier | speak | none | none | none | No number, place or day; "irreversible" is not a slot; fighter nickname varies |
| 19 | `s_972a7072576c` | Erin Patterson | rule | third Christmas | none | Christmas | "third" and "two other inmates" are numbers but not event facts; no date; appeal stage differs |
| 20 | `s_0d5c39a2b30a` | camper trailer customers; investor group | deal | $11m debt | none | none | Company is unnamed in several outlets; no investor name; $11m is debt, not offer |
| 21 | `s_b6e6412fbc57` | Harry Potter TV series | none | none | none | none | No news event; review text; "first film" and "40,000 auditions" are noise |
| 22 | `s_101228c0e481` | police officer; Queensland Police | die | none | Queensland | none | Officer unnamed; no number or day; chain of events varies in description |
| 23 | `s_a3e4716499ef` | US; Trump; Cuba | strike | none | Havana | Monday 28 December | No number; "precision" is not a slot; one of five cards on the same Cuba strike |
| 24 | `s_61caa9fff815` | US; Cuba; Waverley councillor | strike | none | Havana; Cuba | Monday | Reaction and mediation angles; councillor unnamed in two outlets; part of Cuba cluster |
| 25 | `s_c6d042620744` | VietJet Australia | launch | first plane; 10 jets | Brisbane | Christmas Eve | "first" and "10 jets" compete; airline spelling VietJet vs Vietjet; 2027 target year |
| 26 | `s_6dffdc7b9bf8` | man; MCG | fine | none | MCG, Melbourne | Boxing Day Test | No name, age or fine amount; "ICC official" role; no day in some |
| 27 | `s_d433ff4b035e` | retirement home | fire | 14 dead | Porto Belo, Brazil | Christmas Day | "at least 14" vs 14; multiword place; country/state variants |
| 28 | `s_f4e37b9c005e` | Jarman Impey; boat | crash | four men; three hospital; 31 | Murray River, Moama | Monday; Tuesday | Missing-to-body-found update; name absent in some headlines; three numbers; split from another live story |
| 29 | `s_cd043eb9f5a2` | Covid cases; Tasmania | report | none | Australia; Tasmania | Christmas | National vs state scope; "double" without absolute number; variant name |
| 30 | `s_62d618950c5e` | mother; tree; holiday home | fall | none | Daylesford, Victoria | none | No name or day; "mother of two" adds a number in one outlet; no street |
| 31 | `s_6c2cb0e54f84` | Tony Popovic; Socceroos | quit | two years | none | none | Duration and 2024 year are noise; successor names; quit vs depart |
| 32 | `s_3b3e4bd02115` | Jim Maxwell; ABC | quit | 53 years; 370 Tests; 76 | SCG, Sydney | Sydney Test; New Year | Several numbers compete; age vs career length; retirement date is not a day |
| 33 | `s_827d3facdd46` | Radomir Saicic; Serbia | elect | none | Serbia | none | Wrong article is about an explosives factory blast; name spelling Saicic vs Saičić; "14-year rule" is noise |
| 34 | `s_e7b3b5d2f12b` | Cubans; Havana | protest | thousands | Havana | Monday | "thousands" vague; AFR piece is colour, not the march; part of Cuba cluster |
| 35 | `s_147cf39941c7` | NSW; Victoria; storms | other | thousands without power | NSW; Victoria | Christmas Eve; Christmas Day | "thousands" vague; multiple warnings and king tides; no place beyond state |
| 36 | `s_ac1ca76be46a` | dog; teenage boy | attack | none | Orange, NSW | none | No name, age, number or day; dog is subject, person is alleged attacker |
| 37 | `s_d3a9e4e1043c` | Kevin Caton | charge | 12 years ago | Perth; Beaufort Street | none | "12 years" is historical; "one-punch" looks numeric; venue varies; no day |
| 38 | `s_5320d972f4a0` | Boyden George | crash | 18; 14 | South Trayning, WA | none | Two ages; crash killed another 14-year-old; no day; cause is crash |
| 39 | `s_a34dd973d86a` | David Jones | close | nine stores; 23 of 28 | Australia; Perth; Sunshine Coast | Monday 28 December | Wrong articles are rescue-deal updates; counts 9/23/28 conflict; multiple store places |
| 40 | `s_6de5cdaacd12` | Manchester United; Nottingham Forest | win | 2-0 | Old Trafford | none | Score format and "51 minutes" goal time; club name variants; no day |
| 41 | `s_67c32353f593` | Trump; US; Cuba | strike | none | Cuba | 28 December | No number; "matter of minutes" is a phrase; one of five Cuba strike cards |
| 42 | `s_7a8078df5141` | Joel Davies | none | none | none | none | No news event; "first ball" and T20 numbers are cricket detail |
| 43 | `s_6d5e6d20c7d5` | US; Iran | other | three-week-old letter | Iran; Tehran | none | "three-week-old" is not an event number; propose vs reject; no day |
| 44 | `s_0f492d6218fe` | Labor; Anthony Albanese | report | 25%; 10 points | Australia | none | Multiple poll numbers; 25% appears only in one outlet; quarterly analysis |
| 45 | `s_915d7e7b1a21` | Melbourne to Hobart race | other | none | Melbourne; Hobart | none | Wrong article is Launceston to Hobart winner and race cancellation; start vs cancel conflict |
| 46 | `s_d1176784c2f5` | US; Trump; Cuba | strike | none | Havana | Monday 28 December | Reaction and market angles; "eight countries" is noise; live blog; part of Cuba cluster |
| 47 | `s_ec44630ac263` | motorcyclist; police | other | none | Brisbane | Sunday evening | No name, plate or number; three suburb names; escape vs hunt |
| 48 | `s_28e9483dc321` | Cricket Australia; players' union | warn | none | Australia | none | Union unnamed; no number or date; "mega franchise deals" vague |
| 49 | `s_3887b87f64f3` | South Africa; England; David Bedingham | play | 182; 405-9; 385 | Centurion | day three | Many cricket numbers and score formats; "day three" is ordinal; lead vs score |
| 50 | `s_1907421d711c` | Victoria Police; tobacco stores | close | 211 stores; 50 suburbs; 90 days | Victoria | none | "211" vs "hundreds" conflict; operation Tiana; three numbers |
| 51 | `s_b80f76399bdb` | Qantas | launch | none | Las Vegas; Australia | none | Wrong article is VietJet's first plane; "first non-stop" ordinal; route description |
| 52 | `s_a7e4be438ebe` | Supré | hack | 32,000 shoppers; six weeks | none | none | "32k" vs 32,000; brand spelling; six weeks is duration; no place or day |
| 53 | `s_777f8c5773f4` | Bunnings | hack | 70,000 records | Australia | weeks | 70,000 appears only in subarticle; Electrolux mention; "all customers" no number |
| 54 | `s_46ebbfdc910b` | man; girl; jet ski | kill | two dead; 66; 16 | Altona Pier, Melbourne | Monday 5.30pm | Two wrong articles are a ute fall; ages and counts vary; event split across six live cards |
| 55 | `s_20bfca2bd422` | Herbie Farnworth; Sydney Roosters | sign | $1.2m a year; 2028 | none | 2028 | Contract numbers and year; former club Dolphins; no day |
| 56 | `s_f0536a87ff23` | Australia cricket team; Matt Renshaw | name | four changes | MCG | Boxing Day | Four changes vs player list; "40-year first" noise; injury adds subject |
| 57 | `s_8d458bae0d8e` | family of three; Jeep | crash | three injured | Riverland, South Australia | none | "family-of-three" number; no town; cause is a vehicle over a tent |
| 58 | `s_18a1fd4a1d9d` | Woolworths | hack | $1.1bn | Australia | none | Wrong article is facial recognition pause; two different announcements; fire-sale counts absent |
| 59 | `s_1b436cd0771b` | Victorian Coalition; One Nation | other | none | Victoria | Christmas Eve | No number; two different laws (bail and adult time) in coverage; blocker list varies |
| 60 | `s_64e8cbf9ab1f` | JK Rowling; Harry Potter series | speak | none | none | none | No number, place or day; endorsement is opinion; character name Snape |
| 61 | `s_d4d8db483bb8` | Whitby bushfire; DFES | fire | none | Whitby, WA | Tuesday | Wrong article is Underwood blaze in Tasmania; no area or damage; alert wording |
| 62 | `s_a4d03225dc54` | The Legend of Zelda movie | other | none | none | none | No number, place or day; "first" ordinal; actor names are noise; release not in closed list |
| 63 | `s_4d5d5bdb3f4d` | Jelena Dokic; Yane Veselinov | speak | 43 | Melbourne | Sunday | Age 43 only in one outlet; engagement action; partner name varies |
| 64 | `s_c845418a238f` | Trump; China; AI chips | sign | none | US; China | Thursday | Bill is unnamed; no number; sign vs threaten; "AI chips" compound |
| 65 | `s_6df7ce934969` | KPMG International; KPMG Australia | deal | none | Australia | none | No amount, number or date; bailout vs lifeline; scandal background |
| 66 | `s_9ad8e98f081b` | US; Trump; Cuba | strike | none | Havana | Monday 28 December | No number; "precision" modifier; live updates and reaction; part of Cuba cluster |
| 67 | `s_f8d8aa0c2a4e` | Steve Smith; Australia | speak | 37 | Sydney | none | Rumour, not confirmed event; age 37; no day; "series by series" context |
| 68 | `s_6b4195ad75ca` | 17-year-old boy | attack | 17 | Bentley, Perth | Tuesday | Age 17; no offender name; "large rock" has no size |
| 69 | `s_4f410798911a` | Beyond the Valley festival | cancel | two days | west Melbourne | days before New Year | "first two days" number; reason varies (heat vs fire danger); venue absent |
| 70 | `s_f1861099b532` | Australian box office | report | $1bn | Australia | 2019 comparison | Money formatting; "first since 2019" year is comparison, not event day |
| 71 | `s_3d128e483f99` | apartment building; rescuers | fall | two dead; three missing | western Germany | Monday | Casualty numbers update; city unnamed; cause explosion; search vs collapse |
| 72 | `s_0d5e187e9b07` | Janus Electric; battery | fire | $28m | Sydney; Moorebank | weekend | "thermal event" vs fire; share loss dollar amount; cause unknown; no exact day |
| 73 | `s_003542e5f19c` | Russia; Ukraine | ceasefire | 48 hours; two days | Ukraine | Christmas | Truce length numbers; violations; extension proposal; "three truces" noise |
| 74 | `s_11487b9b7175` | Bondi terror victim; NSW | rule | none | NSW | none | Wrong article is royal commission warning by Jewish leader; tribunal vs royal commission; policy push |
| 75 | `s_34ed595d863a` | Australian lamb; US ITC | deal | four years | US; Australia | none | "four-year regime" duration; tariff rate absent; farmers plead vs ITC recommendation |
| 76 | `s_3699eba6bffd` | Australia cricket team | fall | none | MCG; India tour | none | Analysis not event; no player named in headline; "part-time spinner" no name |
| 77 | `s_2f05eef6f55b` | Boko Haram; Chadian soldiers | attack | 56 killed; 145 wounded; 200 militants | Lake Chad | none | Three casualty numbers; "more than 200" militant deaths; body count risk |
| 78 | `s_3872db8bec68` | Jake Paul; Cédric Doumbé | play | sixth round | Dubai | Christmas | Round number and "one second left"; second straight KO loss; boxing result |
| 79 | `s_6ad4373bcadf` | Tiakola concert; fans | other | 21 dead; 31 injured | Yaoundé, Cameroon | Saturday 26 December | "at least 21" vs unknown; injury 31; artist name; stadium unnamed; crush not in list |
| 80 | `s_2357975317a9` | Christmas weather | forecast | none | Sydney; Australia | Christmas Day | No numbers; "coldest Christmas ever" superlative; city scope differs |
| 81 | `s_88bde88e1c49` | Illuminati book; Michael Taylor | none | 18th century | none | none | Book review; "18th-century" is historical topic; no event |
| 82 | `s_35d89e4f0596` | Macedon Ranges weather | forecast | none | Macedon Ranges | none | Headline only, no snippet; no temperature or day; place is region |
| 83 | `s_d37171fda3c0` | Moora man | charge | twice; six weeks | Moora; Guildford, WA | none | "twice" and "six weeks" are counts/duration; no name; multiple charges; no day |
| 84 | `s_1260ed503070` | smoked salmon | none | none | none | Christmas | Opinion, not event; no factual slots |
| 85 | `s_73ca723b2044` | Paul Nurse; cell discovery | none | 1986 | none | 1986 | Essay; year is topic, not event date; no event |
| 86 | `s_35a435015a21` | Perth; South West; Wheatbelt | forecast | 41C; 90km/h | Perth; South West; Wheatbelt | 2 January | Two weather alerts in one outlet; 41C vs wind warning; region list |
| 87 | `s_6274830d357e` | New Zealand; Australia; Pat Cummins | play | none | MCG | day two | "second day" ordinal; no score in headline; Trans-Tasman Trophy |
| 88 | `s_b94870e4e09f` | leftover recipes | none | none | none | Christmas | Recipe list, not event; no factual slots |
| 89 | `s_e44fd4e4a1b7` | AFR; 2027 predictions | none | 18 | Australia | 2027 | Predictions, not event; "18" is list count |
| 90 | `s_a2e857a499a4` | Perth concerts | none | 2026 | Perth | 2026 | Round-up, not event; year and artist names |
| 91 | `s_8794b785387a` | Anthony Sahade | other | three intruders; two cars | Woollahra, Sydney | early morning | "three" and "two" numbers; no date; alleged break-in; confront not in list |
| 92 | `s_94b9f1913966` | Sydney producer; Hitchcock estate | other | 1948 | Sydney | none | 1948 is original film year; producer unnamed; rights grant not in list |
| 93 | `s_e00919cec26b` | travel essay | none | none | Colombia | Christmas | Personal essay, not news event |
| 94 | `s_212e9e184d30` | Redlands Coast weather | forecast | none | Redlands Coast | none | Headline only, no snippet; no values |
| 95 | `s_fc91bcc79250` | NSW service stations | fine | $500k | NSW | year | $500k is total fines; "hundreds" vague; no date |
| 96 | `s_511cae8b5a8a` | leftover recipes | none | none | none | Christmas | Recipe list, not event |
| 97 | `s_cdc7190f62a2` | cyber expert; AusPost | warn | none | Australia | none | Expert surname only; no number or date; scam description |
| 98 | `s_1035e73495de` | Macron; Iran; France | warn | none | France; Iran | none | Headline only, no snippet; no number or date; hostile actions vague |
| 99 | `s_ee1e096ea952` | Preston weather | forecast | none | Preston | none | Headline only, no snippet; no values |
| 100 | `s_45af582127c3` | teenager | charge | none | none | Boxing Day | Headline only; no age, place or charge list; "inferno" vague |
| 101 | `s_2d306427a7f4` | Maryborough weather | forecast | none | Maryborough | none | Headline only, no snippet; no values |
| 102 | `s_c7a31382c621` | Ben; Becca | none | 26 | none | none | Blind-date column, not event; age 26 |
| 103 | `s_350f4a6b8c50` | five people; car | crash | five injured | Kuitpo, Adelaide Hills | Christmas Day | "five" clear; engine and grass fire detail; no names |
| 104 | `s_f73db6792473` | Bonorong Wildlife Sanctuary; Wild Hearts Down Under | other | none | Bonorong, Tasmania | none | Series title; no date; production event not in list |
| 105 | `s_06197b953b3e` | Nannup bushfire | fire | 539ha; three communities; 100 firefighters | Nannup, WA South West | none | Three numbers; no day; fire size vs threat area; place region |
| 106 | `s_b2a5769a13cb` | stockpiling callout | none | none | none | none | Callout, not event; no factual slots |
| 107 | `s_51927e1bdec0` | SA Instagram stars | none | 30 | South Australia | none | Ranking, not event; "30" list count |
| 108 | `s_58c1648ca185` | Ukrainian soldier | ceasefire | none | Ukraine front line | Christmas Eve | Soldier unnamed; truce duration absent; reaction not event; split from main truce card |
| 109 | `s_f0891fff4089` | NSW builders | close | four times rate; five years | NSW | none | Trend numbers, not event count; no individual business; no date |
| 110 | `s_734b63228bb2` | pedestrian; car | crash | 7.30pm | Ingle Farm, Adelaide | none | Time is not a number; victim age absent; no name; major crash investigation |
| 111 | `s_4e3060731b6e` | Jim; Treasurer | none | none | none | September | Analysis/profile; no full name in headline; no event |
| 112 | `s_09a304ff8f00` | Malaga building | fire | none | Malaga, WA | Christmas morning | Headline only; no cause, damage or number; "overnight" |
| 113 | `s_fb1e94104b88` | 80-year-old woman | none | 80 | none | none | Profile/opinion; age 80; no event |
| 114 | `s_215fc1d54161` | time travel podcast | none | none | none | none | Podcast, not event; no slots |
| 115 | `s_276d97f6f437` | $4.50 item | other | $4.50 | none | none | Headline only; item unnamed; price is a number; return not in list |
| 116 | `s_fd588dfe87f9` | Heat; Strikers | play | none | none | none | Headline only; no result or score; highlights not event |
| 117 | `s_aca1bb206bad` | thief | other | none | none | none | Headline only; no name, place, day or number; theft not in list |
| 118 | `s_634fc70faa84` | Stratford home | none | none | Stratford | none | Property feature, not event; headline only |
| 119 | `s_2fe0b2aea8b4` | Premier Cricket moments | none | 2026 | none | 2026 | Vote/poll, not event; year |
| 120 | `s_45ca08fbcf46` | China industrial firms | report | 4.9%; 20.1% | China | November | Two percentages; month vs day; growth slower than October |

### Realistic coverage estimate

I measured a strict proxy on the 80 multi-outlet stories: a value appears in at least 2 outlet headlines/snippets of that card. A shared number appears in only **18 of 80 cards (22.5%)**; a shared date word (Christmas, Monday, Boxing Day, etc.) in **22 of 80 (27.5%)**; some shared proper-name token in 78 of 80 (97.5%), but that includes people, teams, companies and places mixed together. A named shared subject is the easy slot; a shared place is real in roughly half the cards; a shared day in roughly a third; a shared number in roughly a quarter after excluding scores, ages and years that need type checks.

A realistic estimate for the new design:

- **If an agreed fact can be a shared named subject:** about **65 to 75%** of clean multi-outlet cards could show one. That is a modest gain over the current 65/132 (49%) agreement-element rate.
- **If an agreed fact must be a specific number, place or day shared by two outlets:** about **50 to 60%** of clean multi-outlet cards. On the 69 sample multi cards that are actually one event, that is roughly 35 to 41 cards.
- **Across all 1,823 live stories:** even 60% of the 118 clean multi-outlet cards is only **~71 cards, or ~3.9% of all stories**. The binding limit is not extraction alone; only 118 of 1,823 stories (6.5%) are clean multi-outlet cards at all. Single-outlet stories cannot have an agreed fact from another outlet.
- The 14% of outlet rows with no snippet and the 17 headline-only single stories will lower recall. Typed patterns that read only the headline will miss numbers that sit in the snippet; patterns that read snippets will fail when the snippet is absent.

## 5. Three biggest risks in the event-record design, and what to test in 2B

### Risk 1: The closed action list splits one event or merges different events

The same event takes different actions across outlets. The Cuba strike appears as `strike`, `protest`, `talk` and `speak`; the Altona death appears as `kill`, `charge` and `speak`; David Jones appears as `close` and `deal`; the Impey accident appears as `crash` and `die`. A strict action match will split those cards. A loose match on subject plus action will merge different fires, crashes and court cases that share a subject and a verb.

**Test in 2B:** build a labelled pair set of same-event and different-event pairs from the 120 sheet plus the split clusters above. Score pairwise precision and recall for action-only, action+subject, and full record. Include update pairs (missing to body found, injured to dead, earlier to later counts) and same-subject different-action pairs (Woolworths fire sales vs facial recognition pause; David Jones closure vs rescue deal). Require both false-join and split rates to beat the live 13.8% / 11.7% sample baseline.

### Risk 2: Typed patterns on headline and snippet will miss or misread facts

There is no article body. Snippets are missing for 14% of multi-outlet outlet rows. Numbers are often scores, ages, years, durations or counts of something else (`2-0`, `51 minutes`, `14-year rule`, `three-week-old letter`, `40,000 auditions`). Place names are mixed with people, teams and companies. "At least 14", "hundreds" and "more than 200" do not match exact numbers. Updates change the number while keeping the event.

**Test in 2B:** a slot-level extraction test with separate precision and recall for subject, action, number, place and day. Stratify by snippet present vs headline-only. Adversarially include score-like numbers, ages, years, durations, ordinals and relative phrases. Check that an absent snippet produces `null`, not a guess. Check that an update conflict is flagged, not silently overwritten.

### Risk 3: Subject identity is not stable across outlets, and empty records will over-merge

Outlets call the same subject by different names: `AFL star`, `Jarman Impey`, `Hawthorn defender`; `mother`, `woman`, `mother of two`; `Cooma man`, `92-year-old`, `Steven Rogers Irvine`; `Tiakola`, `French rapper`, `French-Congolese artist`. A typed pattern can pick different surface forms for the same person, so records fail to match. The opposite danger is an empty or near-empty record: `other`/`none` cards, missing place/day/number, or only a broad action such as `fire` or `crash`. If grouping matches on the empty slots, the Whitby and Tasmania fires, or the WA and Queensland crashes, join again.

**Test in 2B:** a subject-normalisation check across outlets, with aliases, roles, pronouns and unnamed people, plus a negative set of different events that share a place, action or number. Add a rule that empty or generic records never merge on empty slots alone, and test it on the 18 non-news items and the 13 `other` events in the sheet. Measure both missed groups and false groups on that subset.

## What I did and what I found

I pulled the live index and all 22 story shards, read the live collector grouping rules, picked 120 stories with seed 20261229 (80 clean multi-outlet, 40 single-outlet), read every available headline and snippet, and labelled each story's event, whether every article in the live card reports it, and its action. I also checked all live stories near the sample for split clusters.

I found 11 of 80 multi-outlet cards (13.8%) with at least one wrong article, 15 wrong outlet rows out of 350 (4.3%), and at least 8 split same-event clusters involving 14 of the 120 stories. The worst are the US Cuba strike (5 cards), Altona jet-ski deaths (6 cards), David Jones closures (2 cards), the Impey boat death (2 cards), and a VietJet article sitting inside a Qantas card. My 28-action list covers 71 of 80 multi-outlet events (88.8%) but only 18 of 40 single-outlet events (45.0%). Realistic agreed-fact coverage is about 50 to 60% of multi-outlet cards for a specific shared number, place or day, or 65 to 75% if a shared named subject counts; that is only about 3 to 5% of all live stories because 76% are single-outlet. Stage 2 is not done. This audit only tests the foundation; the 2B tests above are needed before the event record can be trusted.
