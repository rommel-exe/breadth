# Review 7 over-merge evidence (9 cards, 82 wrong pairs)

Snapshot: `2026-12-29T07:32:30Z`. Reconstructed from review-7 engine `b6483d8`/`07c3b5a` on that snapshot.

## `ev_d6008179c0b7` (42 wrong pairs)

Card anchor record: **herald-sun** | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby after fatal Murray River jet ski crash | action=`death` subject=`adrian_blanksby` place=`None` day=`2026-12-27` regionKeys=`['place:melbourne', 'place:murray_river']`

| Member record | Action | Subject | Place | Anchor match route | Field/token | Confirmation |
|---|---|---|---|---|---|---|
| herald-sun: Two swimmers killed after being hit by a jet ski at Altona Pier | `death` | `altona` | `altona` | `unnamed_region_value` | `region:melbourne` | victim_role:man |
| the-australian: Man and young girl die after being struck by jetski off Melbourne’s Altona  | `death` | `altona` | `melbourne_altona_pier` | `unnamed_region_value` | `region:melbourne` | victim_role:man |
| herald-sun: Desperate search on the Murray River for missing man, believed to be well-k | `missing_person` | `afl` | `None` | `unnamed_region_value` | `region:murray_river` | victim_role:man |
| mercury: Desperate search on the Murray River for missing man, believed to be well-k | `missing_person` | `afl` | `None` | `unnamed_region_value` | `region:murray_river` | victim_role:man |
| advertiser: Tributes for ‘humble’ man killed along with child after out-of-control jet  | `death` | `altona` | `altona` | `unnamed_region_value` | `region:melbourne` | victim_role:man |
| the-west-australian: Man and child killed after jetski hits swimmers near Melbourne’s Altona Pie | `death` | `altona` | `melbourne_altona_pier` | `unnamed_region_value` | `region:melbourne` | victim_role:man |
| courier-mail: AFL star feared missing after man ‘failed to resurface’ in boat horror on M | `missing_person` | `afl` | `murray_river` | `unnamed_region_value` | `region:murray_river` | victim_role:man |
| mercury: AFL star feared missing after man ‘failed to resurface’ in boat horror on M | `missing_person` | `afl` | `murray_river` | `unnamed_region_value` | `region:murray_river` | victim_role:man |
| advertiser: AFL star Jarman Impey identified as man missing after boat capsizes in Murr | `missing_person` | `jarman_impey` | `murray_river` | `unnamed_region_value` | `region:murray_river` | victim_role:man |
| courier-mail: AFL star Jarman Impey identified as man missing after boat capsizes in Murr | `missing_person` | `jarman_impey` | `murray_river` | `unnamed_region_value` | `region:murray_river` | victim_role:man |
| herald-sun: Three in hospital and man believed to be AFL star missing after boat capsiz | `missing_person` | `afl` | `moama` | `unnamed_region_value` | `region:murray_river` | victim_role:man |
| the-australian: Three in hospital and man believed to be AFL star missing after boat capsiz | `missing_person` | `afl` | `moama` | `unnamed_region_value` | `region:murray_river` | victim_role:man |
| the-west-australian: High-profile AFL player believed missing after boat capsizes on Murray Rive | `missing_person` | `afl` | `murray_river` | `unnamed_region_value` | `region:murray_river` | victim_role:man |
| daily-telegraph: Body found in Murray River during search for missing AFL star Jarman Impey | `death` | `jarman_impey` | `murray_river` | `unnamed_region_value` | `region:murray_river` | victim_role:man |
| daily-telegraph: AFL star feared missing is named after man ‘failed to resurface’ in boat ho | `missing_person` | `afl` | `murray_river` | `unnamed_region_value` | `region:murray_river` | victim_role:man |

Records in card:

- **herald-sun** | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby after fatal Murray River jet ski crash | action=`death` subject=`adrian_blanksby` place=`None` day=`2026-12-27` unnamedValues=`[('victim_name', 'adrian_blanksby'), ('victim_role', 'family'), ('victim_role', 'man')]`
- **herald-sun** | Two swimmers killed after being hit by a jet ski at Altona Pier | action=`death` subject=`altona` place=`altona` day=`2026-12-27` unnamedValues=`[('victim_age', '66yo'), ('victim_role', 'man')]`
- **the-australian** | Man and young girl die after being struck by jetski off Melbourne’s Altona Pier | action=`death` subject=`altona` place=`melbourne_altona_pier` day=`2026-12-28` unnamedValues=`[('victim_role', 'girl'), ('victim_role', 'man')]`
- **herald-sun** | Desperate search on the Murray River for missing man, believed to be well-known AFL player | action=`missing_person` subject=`afl` place=`None` day=`2026-12-28` unnamedValues=`[('victim_role', 'afl player'), ('victim_role', 'man')]`
- **mercury** | Desperate search on the Murray River for missing man, believed to be well-known AFL player | action=`missing_person` subject=`afl` place=`None` day=`2026-12-28` unnamedValues=`[('victim_role', 'afl player'), ('victim_role', 'man')]`
- **advertiser** | Tributes for ‘humble’ man killed along with child after out-of-control jet ski ploughs into Altona swimmers | action=`death` subject=`altona` place=`altona` day=`2026-12-28` unnamedValues=`[('victim_age', '66yo'), ('victim_role', 'child'), ('victim_role', 'man')]`
- **the-west-australian** | Man and child killed after jetski hits swimmers near Melbourne’s Altona Pier | action=`death` subject=`altona` place=`melbourne_altona_pier` day=`2026-12-28` unnamedValues=`[('number', 'two'), ('victim_role', 'child'), ('victim_role', 'man'), ('victim_role', 'pair')]`
- **courier-mail** | AFL star feared missing after man ‘failed to resurface’ in boat horror on Murray River | action=`missing_person` subject=`afl` place=`murray_river` day=`2026-12-28` unnamedValues=`[('number', 'four'), ('victim_role', 'afl player'), ('victim_role', 'afl star'), ('victim_role', 'man')]`
- **mercury** | AFL star feared missing after man ‘failed to resurface’ in boat horror on Murray River | action=`missing_person` subject=`afl` place=`murray_river` day=`2026-12-28` unnamedValues=`[('number', 'four'), ('victim_role', 'afl player'), ('victim_role', 'afl star'), ('victim_role', 'man')]`
- **advertiser** | AFL star Jarman Impey identified as man missing after boat capsizes in Murray River | action=`missing_person` subject=`jarman_impey` place=`murray_river` day=`2026-12-28` unnamedValues=`[('victim_name', 'jarman_impey'), ('victim_role', 'afl star'), ('victim_role', 'man')]`
- **courier-mail** | AFL star Jarman Impey identified as man missing after boat capsizes in Murray River | action=`missing_person` subject=`jarman_impey` place=`murray_river` day=`2026-12-28` unnamedValues=`[('victim_name', 'jarman_impey'), ('victim_role', 'afl star'), ('victim_role', 'man')]`
- **herald-sun** | Three in hospital and man believed to be AFL star missing after boat capsizes | action=`missing_person` subject=`afl` place=`moama` day=`2026-12-28` unnamedValues=`[('victim_role', 'afl star'), ('victim_role', 'man')]`
- **the-australian** | Three in hospital and man believed to be AFL star missing after boat capsizes | action=`missing_person` subject=`afl` place=`moama` day=`2026-12-28` unnamedValues=`[('victim_role', 'afl star'), ('victim_role', 'man')]`
- **the-west-australian** | High-profile AFL player believed missing after boat capsizes on Murray River near Torrumbarry | action=`missing_person` subject=`afl` place=`murray_river` day=`2026-12-28` unnamedValues=`[('number', '1000'), ('victim_role', 'afl player'), ('victim_role', 'man')]`
- **daily-telegraph** | Body found in Murray River during search for missing AFL star Jarman Impey | action=`death` subject=`jarman_impey` place=`murray_river` day=`2026-12-28` unnamedValues=`[('victim_name', 'jarman_impey'), ('victim_role', 'afl star'), ('victim_role', 'man')]`
- **daily-telegraph** | AFL star feared missing is named after man ‘failed to resurface’ in boat horror on Murray River | action=`missing_person` subject=`afl` place=`murray_river` day=`2026-12-28` unnamedValues=`[('number', 'four'), ('victim_role', 'afl star'), ('victim_role', 'man')]`

## `ev_4e2447cba0bb` (8 wrong pairs)

Card anchor record: **the-australian** | Aiden Markram faces sanction after thrown bat hits England fan in Centurion crowd | action=`match_result` subject=`england` place=`centurion` day=`2026-12-27` regionKeys=`['place:centurion', 'region:country:england', 'region:country:south_africa']`

| Member record | Action | Subject | Place | Anchor match route | Field/token | Confirmation |
|---|---|---|---|---|---|---|
| courier-mail: Aiden Markram faces sanction after thrown bat hits England fan in Centurion | `match_result` | `england` | `centurion` | `shared_rare_entity` | `person:aiden_markram` | place:centurion |
| guardian-au: Gus Atkinson rescues England with bat in second Test before South Africa di | `match_result` | `england` | `None` | `direct_same_subject` | `country:england` | day:2026-12-27 |
| the-west-australian: England secure slender first-innings lead over Proteas | `match_result` | `england` | `centurion` | `shared_rare_entity` | `place:centurion` | place:centurion |
| the-west-australian: South Africa apologise after bat hits England fan | `match_result` | `south_africa` | `None` | `shared_rare_entity` | `person:aiden_markram` | day:2026-12-27 |
| guardian-au: Bedingham’s brilliant 182 leaves England facing record run chase to beat So | `match_result` | `england` | `centurion` | `shared_rare_entity` | `place:centurion` | place:centurion |
| the-west-australian: England face record chase after Bedingham brilliance | `match_result` | `england` | `None` | `direct_same_subject` | `country:england` | day:2026-12-27..2026-12-28 |

Records in card:

- **the-australian** | Aiden Markram faces sanction after thrown bat hits England fan in Centurion crowd | action=`match_result` subject=`england` place=`centurion` day=`2026-12-27` unnamedValues=`[]`
- **courier-mail** | Aiden Markram faces sanction after thrown bat hits England fan in Centurion crowd | action=`match_result` subject=`england` place=`centurion` day=`2026-12-27` unnamedValues=`[]`
- **guardian-au** | Gus Atkinson rescues England with bat in second Test before South Africa dig in | action=`match_result` subject=`england` place=`None` day=`2026-12-27` unnamedValues=`[('number', '83')]`
- **the-west-australian** | England secure slender first-innings lead over Proteas | action=`match_result` subject=`england` place=`centurion` day=`2026-12-27` unnamedValues=`[]`
- **the-west-australian** | South Africa apologise after bat hits England fan | action=`match_result` subject=`south_africa` place=`None` day=`2026-12-27` unnamedValues=`[]`
- **guardian-au** | Bedingham’s brilliant 182 leaves England facing record run chase to beat South Africa | action=`match_result` subject=`england` place=`centurion` day=`2026-12-28` unnamedValues=`[('number', '405')]`
- **the-west-australian** | England face record chase after Bedingham brilliance | action=`match_result` subject=`england` place=`None` day=`2026-12-28` unnamedValues=`[]`

## `ev_0c775f4356d2` (5 wrong pairs)

Card anchor record: **courier-mail** | Fears mount for David Jones survival as major lender Hilco targets debt recovery | action=`rescue` subject=`david_jones` place=`None` day=`2026-12-27` regionKeys=`[]`

| Member record | Action | Subject | Place | Anchor match route | Field/token | Confirmation |
|---|---|---|---|---|---|---|
| the-australian: Fears mount for David Jones survival as major lender Hilco targets debt rec | `rescue` | `david_jones` | `None` | `direct_same_subject` | `organisation:david_jones` | day:2026-12-27 |
| daily-telegraph: Hopes fade for David Jones rescue deal | `rescue` | `david_jones` | `None` | `direct_same_subject` | `organisation:david_jones` | day:2026-12-27..2026-12-28 |
| herald-sun: Hopes fade for David Jones rescue deal | `rescue` | `david_jones` | `None` | `direct_same_subject` | `organisation:david_jones` | day:2026-12-27..2026-12-28 |

Records in card:

- **courier-mail** | Fears mount for David Jones survival as major lender Hilco targets debt recovery | action=`rescue` subject=`david_jones` place=`None` day=`2026-12-27` unnamedValues=`[]`
- **the-australian** | Fears mount for David Jones survival as major lender Hilco targets debt recovery | action=`rescue` subject=`david_jones` place=`None` day=`2026-12-27` unnamedValues=`[]`
- **daily-telegraph** | Hopes fade for David Jones rescue deal | action=`rescue` subject=`david_jones` place=`None` day=`2026-12-28` unnamedValues=`[]`
- **herald-sun** | Hopes fade for David Jones rescue deal | action=`rescue` subject=`david_jones` place=`None` day=`2026-12-28` unnamedValues=`[]`

## `ev_508e1f43b4e8` (3 wrong pairs)

Card anchor record: **the-west-australian** | Ukraine's Christmas Eve ballet at theatre hit by drone | action=`military_strike` subject=`ukraine` place=`None` day=`2026-12-24` regionKeys=`['place:kyiv', 'place:rockingham', 'place:western_australia', 'region:country:australia', 'region:country:russia', 'region:country:ukraine']`

| Member record | Action | Subject | Place | Anchor match route | Field/token | Confirmation |
|---|---|---|---|---|---|---|
| guardian-au: Zelenskyy and European leaders call for Russia-Ukraine ceasefire extension | `ceasefire` | `russia_ukraine` | `None` | `shared_rare_entity` | `place:kyiv` | day:2026-12-24 |
| smh: The theatre was bombed, but Ukraine’s Christmas show will go on | `military_strike` | `ukraine` | `None` | `shared_rare_entity` | `place:kyiv` | place_fulltext:ukraine |
| the-age: The theatre was bombed, but Ukraine’s Christmas show will go on | `military_strike` | `ukraine` | `None` | `shared_rare_entity` | `place:kyiv` | place_fulltext:ukraine |

Records in card:

- **the-west-australian** | Ukraine's Christmas Eve ballet at theatre hit by drone | action=`military_strike` subject=`ukraine` place=`None` day=`2026-12-24` unnamedValues=`[]`
- **guardian-au** | Zelenskyy and European leaders call for Russia-Ukraine ceasefire extension | action=`ceasefire` subject=`russia_ukraine` place=`None` day=`2026-12-24` unnamedValues=`[]`
- **smh** | The theatre was bombed, but Ukraine’s Christmas show will go on | action=`military_strike` subject=`ukraine` place=`None` day=`2026-12-25` unnamedValues=`[('number', '2')]`
- **the-age** | The theatre was bombed, but Ukraine’s Christmas show will go on | action=`military_strike` subject=`ukraine` place=`None` day=`2026-12-25` unnamedValues=`[('number', '2')]`

## `ev_95c007ae253b` (3 wrong pairs)

Card anchor record: **the-west-australian** | Pro-Netanyahu protesters clash with Israeli police | action=`protest` subject=`benjamin_netanyahu` place=`tel_aviv` day=`2026-12-26` regionKeys=`['place:rockingham', 'place:tel_aviv', 'place:western_australia', 'region:country:australia', 'region:country:israel']`

| Member record | Action | Subject | Place | Anchor match route | Field/token | Confirmation |
|---|---|---|---|---|---|---|
| afr: Eisenkot stands ground as Israel protests turn violent again | `protest` | `gadi_eisenkot` | `None` | `shared_rare_entity` | `person:gadi_eisenkot` | day:2026-12-26..2026-12-27 |
| the-australian: Water cannon is fired at pro-Netanyahu protesters amid clashes with police | `protest` | `benjamin_netanyahu` | `None` | `shared_rare_entity` | `person:benjamin_netanyahu` | day:2026-12-26 |
| guardian-au: Caribbean countries offer to mediate talks between Cuba and the US | `military_strike` | `united_states` | `None` | `shared_rare_entity` | `place:tel_aviv` | place_fulltext:australia |

Records in card:

- **the-west-australian** | Pro-Netanyahu protesters clash with Israeli police | action=`protest` subject=`benjamin_netanyahu` place=`tel_aviv` day=`2026-12-26` unnamedValues=`[('victim_name', 'benjamin_netanyahu')]`
- **afr** | Eisenkot stands ground as Israel protests turn violent again | action=`protest` subject=`gadi_eisenkot` place=`None` day=`2026-12-27` unnamedValues=`[('victim_name', 'gadi_eisenkot')]`
- **the-australian** | Water cannon is fired at pro-Netanyahu protesters amid clashes with police | action=`protest` subject=`benjamin_netanyahu` place=`None` day=`2026-12-26` unnamedValues=`[('victim_name', 'benjamin_netanyahu')]`
- **guardian-au** | Caribbean countries offer to mediate talks between Cuba and the US | action=`military_strike` subject=`united_states` place=`None` day=`2026-12-27` unnamedValues=`[('number', '2')]`

## `ev_0ab92db7fc79` (2 wrong pairs)

Card anchor record: **guardian-au** | VietJet puts Qantas and Virgin on notice as it seeks to ‘shake up’ domestic flights in Australia | action=`approval_licence` subject=`qantas` place=`australia` day=`2026-12-28` regionKeys=`['region:country:australia']`

| Member record | Action | Subject | Place | Anchor match route | Field/token | Confirmation |
|---|---|---|---|---|---|---|
| smh: Qantas launches first non-stop Las Vegas flight from Australia | `announcement` | `qantas` | `None` | `shared_rare_entity` | `organisation:qantas` | day:2026-12-28 |
| the-age: Qantas launches first non-stop Las Vegas flight from Australia | `announcement` | `qantas` | `None` | `shared_rare_entity` | `organisation:qantas` | day:2026-12-28 |

Records in card:

- **guardian-au** | VietJet puts Qantas and Virgin on notice as it seeks to ‘shake up’ domestic flights in Australia | action=`approval_licence` subject=`qantas` place=`australia` day=`2026-12-28` unnamedValues=`[]`
- **smh** | Qantas launches first non-stop Las Vegas flight from Australia | action=`announcement` subject=`qantas` place=`None` day=`2026-12-28` unnamedValues=`[]`
- **the-age** | Qantas launches first non-stop Las Vegas flight from Australia | action=`announcement` subject=`qantas` place=`None` day=`2026-12-28` unnamedValues=`[]`

## `ev_400286cfffbe` (2 wrong pairs)

Card anchor record: **courier-mail** | Two swimmers killed after being hit by a jet ski next to Altona Pier | action=`death` subject=`altona` place=`altona` day=`2026-12-27` regionKeys=`['place:altona']`

| Member record | Action | Subject | Place | Anchor match route | Field/token | Confirmation |
|---|---|---|---|---|---|---|
| smh: ‘He is loved by everyone’: Altona jet-ski victim remembered as humble and d | `death` | `altona` | `None` | `shared_rare_entity` | `place:altona` | day:2026-12-27..2026-12-29 |
| the-age: ‘He is loved by everyone’: Altona jet-ski victim remembered as humble and d | `death` | `altona` | `None` | `shared_rare_entity` | `place:altona` | day:2026-12-27..2026-12-29 |

Records in card:

- **courier-mail** | Two swimmers killed after being hit by a jet ski next to Altona Pier | action=`death` subject=`altona` place=`altona` day=`2026-12-27` unnamedValues=`[('victim_role', 'girl')]`
- **smh** | ‘He is loved by everyone’: Altona jet-ski victim remembered as humble and down-to-earth | action=`death` subject=`altona` place=`None` day=`2026-12-29` unnamedValues=`[('number', '70'), ('number', 'two'), ('victim_age', '66yo'), ('victim_role', 'man'), ('victim_role', 'victim')]`
- **the-age** | ‘He is loved by everyone’: Altona jet-ski victim remembered as humble and down-to-earth | action=`death` subject=`altona` place=`None` day=`2026-12-29` unnamedValues=`[('number', '70'), ('number', 'two'), ('victim_age', '66yo'), ('victim_role', 'man'), ('victim_role', 'victim')]`

## `ev_8008d8b0a363` (1 wrong pairs)

Card anchor record: **the-australian** | Woolworths unleashes grocery fire sales as cyber attack losses climb to $1.1bn | action=`cyber_breach` subject=`woolworths` place=`None` day=`2026-12-28` regionKeys=`[]`

| Member record | Action | Subject | Place | Anchor match route | Field/token | Confirmation |
|---|---|---|---|---|---|---|
| the-west-australian: Dan Murphy’s, BWS face sales hit from cyberattack: Expert | `cyber_breach` | `dan_murphy` | `None` | `shared_rare_entity` | `organisation:woolworths` | day:2026-12-28..2026-12-08 |
| the-west-australian: Woolworths stores across Australia gives away free fruit, vegetables, potat | `cyber_breach` | `woolworths` | `australia` | `shared_rare_entity` | `organisation:woolworths` | day:2026-12-28 |
| the-west-australian: Woolworths halts facial recognition amid cyber woes | `cyber_breach` | `woolworths` | `None` | `shared_rare_entity` | `organisation:woolworths` | day:2026-12-28..2026-12-29 |

Records in card:

- **the-australian** | Woolworths unleashes grocery fire sales as cyber attack losses climb to $1.1bn | action=`cyber_breach` subject=`woolworths` place=`None` day=`2026-12-28` unnamedValues=`[]`
- **the-west-australian** | Dan Murphy’s, BWS face sales hit from cyberattack: Expert | action=`cyber_breach` subject=`dan_murphy` place=`None` day=`2026-12-08` unnamedValues=`[('victim_name', 'dan_murphy')]`
- **the-west-australian** | Woolworths stores across Australia gives away free fruit, vegetables, potatoes and slash meat prices | action=`cyber_breach` subject=`woolworths` place=`australia` day=`2026-12-28` unnamedValues=`[]`
- **the-west-australian** | Woolworths halts facial recognition amid cyber woes | action=`cyber_breach` subject=`woolworths` place=`None` day=`2026-12-29` unnamedValues=`[]`

