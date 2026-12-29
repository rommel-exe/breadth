# Stage 2B failure sentences: 20 from unseen live data before and after

Snapshot `2026-12-29T07:32:30Z` (unseen before run). Before = baseline event2b; after = current event2b. No per-headline special cases: all fixes are general subject/action classes.

| # | Sentence | Class | Pattern class | Expected | Before | After |
|---:|---|---|---|---|---|---|
| 1 | Nurse sues hospital for $900k over patient ‘bear hug’ | subject_typed_role | role vs person | role:nurse | action_cue_but_no_typed_subject; injury; subject=None | role_subject_needs_place; injury; role:nurse |
| 2 | Fraser-McGurk unleashes another six-hitting blitz in Renegades win | subject_typed_team | team nickname vs club | team:renegades | action_cue_but_no_typed_subject; match_result; subject=None | ok; match_result; team:renegades |
| 3 | Bodies of three children found as search continues for missing brothers off Bicheno | subject_typed_place | place vs country | place:bicheno | action_cue_but_no_typed_subject; missing_person; subject=None | ok; missing_person; place:bicheno |
| 4 | ‘Lost one of our own’: Police officer dies chasing man from station | subject_typed_role | role vs person | role:police_officer | action_cue_but_no_typed_subject; death; subject=None | role_subject_needs_place; death; role:police_officer |
| 5 | Cyber attacks live: PM’s shutdown of online services slammed as GPs warned over cyber attacks | subject_typed_role | possessive | role:prime_minister | action_cue_but_no_typed_subject; cyber_breach; subject=None | ok; cyber_breach; role:prime_minister |
| 6 | Brett Lee urges Cameron Green to shorten run-up to unlock extra bowling pace | subject_typed_person | role vs person | person:brett_lee | subject_type_rejected; announcement; subject=None | ok; announcement; person:brett_lee |
| 7 | Man charged with murder over rural shooting, police investigate second death | subject_typed_place | passive voice / agency phrasing | place:townsville | action_cue_but_no_typed_subject; death; subject=None | ok; death; place:townsville |
| 8 | Victorian heat live updates: Trains cancelled, parks closed ahead of catastrophic fire danger | subject_typed_place | place vs country | place:victoria | action_cue_but_no_typed_subject; fire; subject=None | broad_place_single; fire; place:victoria |
| 9 | North Queensland truck driver given three months to live saved by brother’s stem cells | subject_typed_role | role vs person | role:queensland_truck_driver | generic_subject_rejected; rescue; subject=None | role_subject_needs_place; rescue; role:queensland_truck_driver |
| 10 | Open AI’s boss is adding prepper amenities to his house. Should we be worried? | subject_typed_person | possessive / agency phrasing | person:sam_altman | action_cue_but_no_typed_subject; announcement; subject=None | ok; announcement; person:sam_altman |
| 11 | Kids suffer burns from boat fire in the Murray River near Mulwala | subject_typed_place | place vs country | place:mulwala | action_cue_but_no_typed_subject; injury; subject=None | ok; injury; place:mulwala |
| 12 | Crossbow near-miss for police officer during arrests | subject_typed_role | role vs person | role:police_officer | action_cue_but_no_typed_subject; arrest; subject=None | role_subject_needs_place; arrest; role:police_officer |
| 13 | Townsville police launch investigation after man found dead with neck wound | subject_typed_organisation | agency phrasing | organisation:townsville_police | action_cue_but_no_typed_subject; death; subject=None | ok; death; organisation:townsville_police |
| 14 | Gaza death toll from Israel-Hamas war reaches 75,000 | subject_typed_place | place vs country | place:gaza | action_cue_but_no_typed_subject; death; subject=None | ok; death; place:gaza |
| 15 | Extreme snowfall kills at least nine in Kashmir region | subject_typed_place | passive voice / agency phrasing | place:kashmir | action_cue_but_no_typed_subject; death; subject=None | ok; death; place:kashmir |
| 16 | Dutch court orders Meta to halt sales of smart glasses | subject_typed_organisation | organisation name | organisation:dutch_court | subject_type_rejected; court_ruling; subject=None | ok; court_ruling; organisation:dutch_court |
| 17 | Family 'incredibly proud' of officer who died on duty | subject_typed_role | role vs person | role:officer | action_cue_but_no_typed_subject; death; subject=None | ok; death; role:officer |
| 18 | Nine suspects aged between 13 and 19 were arrested after alleged incidents in Berrimah and Yarr | subject_typed_role | pronoun / role vs person | role:officer | action_cue_but_no_typed_subject; arrest; subject=None | ok; arrest; role:officer |
| 19 | Men arrested after alleged altercation with group of youth at Glenelg | subject_typed_place | passive voice | place:glenelg | action_cue_but_no_typed_subject; arrest; subject=None | ok; arrest; place:glenelg |
| 20 | Teen fined after illegal midnight ride in Geelong | subject_typed_place | passive voice | place:geelong | action_cue_but_no_typed_subject; sentence; subject=None | ok; sentence; place:geelong |

Notes: "broad_place_single" on the Victorian heat row means the subject is now typed but a broad single place cannot carry a merge by itself; the typed field is the gain. Rows with false action cues (for example a podcast or opinion headline that matches an action verb) are not claimed as good fixes and were left out.
