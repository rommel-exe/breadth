# Round 44 block table (item 6)

Base snapshot the user read: `2026-12-28T23:02:21Z` (39 cards 1+, 11 cards 2+, 67 blocked clean cards).
Latest refreshed base: `2026-12-28T23:02:21Z` (106 clean cards). Round 44 result: `2026-12-29T00:01:38Z` (109 clean cards, 54 cards 1+, 13 cards 2+, 55 blocked, 0 broken verbatim lines).

## A. Cards still fully blocked by a Round 43/44 reason in the final run

| Card | Blocked reason | Candidate chip | Support line | Why block is correct |
|---|---|---|---|---|
| `s_27011636a132` | `umbrella_topic_chip` | `UFC` | A retired UFC star and former interim lightweight champion says he has permanent brain damage | Chip is a league/scheme/topic or modifier in a setting phrase, not the grammatical actor or object of the reported verb. |
| `s_5305b38b1c20` | `age_without_person` | `92-year-old` | Police forced entry into Cooma home where body of a 92-year-old man was discovered on Sunday Get our breaking news email, free app or daily news podcast A New South Wales man has been charged with… | Bare age; the person is not named in the chip. |
| `s_779e1e48402d` | `date_without_event` | `January 18` | Bridge closes until January 18 as council begins 24-hour maintenance blitz | Date stands alone with no named event. |
| `s_85c49d0c5536` | `age_without_person` | `24-year-old` | Police are continuing a search for a missing kayaker at Kangaroo Lake in northern Victoria, with authorities holding grave concerns for the 24-year-old man’s safety | Bare age; the person is not named in the chip. |
| `s_a345f8ab0a3d` | `umbrella_topic_chip` | `NDIS` | The Federal Government is hailing its taskforce to disrupt criminal networks within the NDIS as ‘bearing fruit,’ with more than nine in ten cases of convicted NDIS fraud resulting in jail time in… | Chip is a league/scheme/topic or modifier in a setting phrase, not the grammatical actor or object of the reported verb. |
| `s_facd6953ea18` | `age_without_person` | `39-year-old` | A 39-year-old man is in police custody following an alleged spear gun attack at a service station in Newcastle’s west on Sunday morning | Bare age; the person is not named in the chip. |
| `s_facd6953ea18` | `age_without_person` | `65-year-old` | Police have arrested a 39-year-old man after a 65-year-old was allegedly stabbed in the chest with a spear gun | Bare age; the person is not named in the chip. |

## B. Cards displaying a different valid chip; every other candidate rejected by a new reason

| Card | Displayed valid chip(s) | Rejected chip | Reason | Support line | Why reject is correct |
|---|---|---|---|---|---|
| `s_05f4c9819910` | Todd Murphy | `MCG` | `person_not_full_name` | After a couple of years following him around the world to sporadic Test matches, Todd Murphy’s family have described watching him take a wicket for Australia at the MCG as “surreal” | Bare surname, generic word or single-token name/acronym with no person-name evidence in the support line. |
| `s_20cf914f0254` | Woodside | `North West Shelf` | `chip_not_subject_or_object` | The purchase of the 10.67 per cent stake comes just six weeks after the Abu Dhabi investor agreed a $2 billion entry into the North West Shelf | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_20cf914f0254` | Woodside | `West Shelf` | `chip_not_subject_or_object` | The purchase of the 10.67 per cent stake comes just six weeks after the Abu Dhabi investor agreed a $2 billion entry into the North West Shelf | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_231c37a377d3` | Adelaide 36ers | `103-96` | `score_without_teams_or_event` | Superstar Bryce Cotton again haunted his former side as the Adelaide 36ers’ rejuvenation continued with a 103-96 victory over the Perth Wildcats | Score has no team or event name attached. |
| `s_231c37a377d3` | Adelaide 36ers | `Perth Wildcats` | `chip_not_subject_or_object` | Superstar Bryce Cotton again haunted his former side as the Adelaide 36ers’ rejuvenation continued with a 103-96 victory over the Perth Wildcats | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_2f4b56229a6d` | Pat Cummins | `Boxing Day Test` | `chip_not_subject_or_object` | Updates from the Boxing Day Test at the MCG Get our cricket newsletter The Spin / Get in touch with an email 139th over: New Zealand 349-8 (Smith 33, Jamieson 1) Almost gets another, Cam Green | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_2f4b56229a6d` | Pat Cummins | `Hazlewood` | `person_not_full_name` | MCG Boxing Day Test: Cummins, Hazlewood strike as Aussies take late wickets; NZ lead passes 50 | Bare surname, generic word or single-token name/acronym with no person-name evidence in the support line. |
| `s_2f4b56229a6d` | Pat Cummins | `MCG` | `person_not_full_name` | Updates from the Boxing Day Test at the MCG Get our cricket newsletter The Spin / Get in touch with an email 139th over: New Zealand 349-8 (Smith 33, Jamieson 1) Almost gets another, Cam Green | Bare surname, generic word or single-token name/acronym with no person-name evidence in the support line. |
| `s_4d5d5bdb3f4d` | Jelena Dokic | `Yane Veselinov` | `chip_not_subject_or_object` | Australian tennis star Jelena Dokic has ended the year with the happiest news of all, announcing her engagement to Melbourne hospitality manager Yane Veselinov | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_6ad4373bcadf` | Tiakola | `21 people` | `chip_not_subject_or_object` | Thousands tried to pass through small entrances at venue in Yaoundé At least 21 people have been killed and 31 others injured in a crush at a stadium in Cameroon as fans queued for a concert by the… | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_6de5cdaacd12` | Marcus Rashford, Manchester United | `2-0` | `score_without_teams_or_event` | Manchester United have moved off the bottom of the Premier League table and out of the relegation zone courtesy of a 2-0 win at in-form Nottingham Forest | Score has no team or event name attached. |
| `s_6de5cdaacd12` | Marcus Rashford, Manchester United | `Nottingham Forest` | `chip_not_subject_or_object` | Fernandes and Rashford among those to show they are up for relegation battle in win against Nottingham Forest When the pitchside announcer declares Old Trafford as “the Theatre of Dreams” there are… | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_6dffdc7b9bf8` | Boxing Day Test | `ICC` | `umbrella_topic_chip` | A photo posted by a LinkedIn user captured the man dressed as an International Cricket Council (ICC) official being escorted out by police | Chip is a league/scheme/topic or modifier in a setting phrase, not the grammatical actor or object of the reported verb. |
| `s_6dffdc7b9bf8` | Boxing Day Test | `MCG` | `person_not_full_name` | A man has been fined over a bizarre stunt at the MCG, where he entered the field of play in a disguise during the Boxing Day Test | Bare surname, generic word or single-token name/acronym with no person-name evidence in the support line. |
| `s_7763a6e541bd` | Jarman Impey, Hawthorn | `Hawthorn AFL` | `chip_not_subject_or_object` | Hawks confirm All-Australian defender involved in ‘serious’ accident AFL working with club and relevant authorities to find 31-year-old Hawthorn AFL footballer Jarman Impey is missing after a boating… | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_7a8078df5141` | Joel Davies | `Mitchell Starc` | `chip_not_subject_or_object` | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_7a8078df5141` | Joel Davies | `Rising Aussie` | `chip_not_subject_or_object` | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_972a7072576c` | Erin Patterson | `High Court` | `chip_not_subject_or_object` | Erin Patterson: Convicted mushroom poisoner awaits decision on first step of High Court appeal | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_b49e7a01c1e5` | Melbourne Stars | `Perth Scorchers` | `chip_not_subject_or_object` | Melbourne Stars have snapped their eight-game losing streak to Perth Scorchers and delivered boom recruit Finn Allen the last laugh over his former side in a 31-run win at Optus Stadium | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |
| `s_c6d042620744` | VietJet Australia | `Qantas` | `chip_under_two_tokens` | Vietjet lands first plane in Brisbane as new domestic carrier eyes 2027 launch to rival Qantas | Single token is not a self-sufficient numeral with unit, named actor, place adjunct, mononym or event. |
| `s_e2b8cc875b2d` | Eve Markoski-Wood | `Sam Wood` | `chip_not_subject_or_object` | Eve Markoski-Wood has finally broken her social media silence after her stepfather, ex-Bachelor star Sam Wood, was arrested on domestic violence charges | Chip appears only inside a modifier/prepositional phrase; no support line gives it a verb subject/object role, an event context or a place-adjunct context. |

## C. Restored / new agreement cards compared with the 23:02:21Z user snapshot

| Card | Base chips | Round 44 chips | Headline |
|---|---|---|---|
| `s_0c9bf0523cde` | Jack Draper | Jack Draper, Australian Open | British ace to skip Australian Open to protect comeback |
| `s_0d5c39a2b30a` | — | $11m | Customers of liquidated camper trailer business thrown major lifeline by investor group |
| `s_1aae61323d75` | — | Meta | Dutch court bans sale of Meta smart glasses over personal privacy concerns |
| `s_1b436cd0771b` | — | One Nation | Victorian Coalition fury as One Nation joins with Greens and Labor to thwart bid to rush new bail laws |
| `s_20cf914f0254` | — | Woodside | Middle East energy giant returns with $615 million deal for piece of Browse gas project |
| `s_28e9483dc321` | — | Cricket Australia | Cricket Australia warned to adapt contracts or lose stars to mega franchise deals |
| `s_2efa66d01128` | — | Anthony Albanese, Donald Trump | US launches strikes on Cuba in a major escalation |
| `s_6ad4373bcadf` | — | Tiakola | ‘People clinging to the walls’: Deadly stampede ahead of French rapper’s concert |
| `s_6ba08a87c029` | — | Fortescue | WA iron ore: Fortescue seals deal with China’s iron ore cartel CMRG |
| `s_6df7ce934969` | — | KPMG | KPMG International approves financial lifeline to stem partner exodus at Australian branch |
| `s_6dffdc7b9bf8` | — | Boxing Day Test | Man fined, evicted from MCG after entering field dressed as ICC official during Boxing Day Test |
| `s_7763a6e541bd` | — | Jarman Impey, Hawthorn | Desperate search on the Murray River for missing man, believed to be well-known AFL player |
| `s_777f8c5773f4` | — | Bunnings | Bunnings cannot confirm extent of customer data breaches after cyber-attack |
| `s_8d535a29500b` | — | Altona Pier | Two killed when struck by jet-ski at Altona Pier |
| `s_93fc2a8e5bed` | — | Gadi Eisenkot | Protest against new Israeli government turns violent |
| `s_a4d03225dc54` | — | Legend Of Zelda | First trailer for The Legend of Zelda movie released |
| `s_aec576ae9607` | — | $500,000 | Man charged over $500,000 Christmas Eve house fire in Perth’s south |
| `s_af1bbc51f867` | — | Jarman Impey | Hawthorn Hawks’ Jarman Impey a leader, caring teammate, proud Yorta Yorta man |
| `s_c6e229c1ad72` | Tony Popovic, Kevin Muscat | Football Australia, Tony Popovic | Tony Popovic departs as Socceroos head coach role after two years in charge |
| `s_e49371a6c877` | Cameron Bancroft, Sydney Thunder | 35-run, Cameron Bancroft | ‘Not completely happy’: Cameron Bancroft reacts to Sydney Thunder retiring him out |
| `s_f0536a87ff23` | Matt Renshaw, Josh Hazlewood | Pat Cummins, Boxing Day Test | Renshaw to miss Boxing Day Test, replacement locked in |
