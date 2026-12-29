# Review 8: records for fixed-84 groups #17, #28, #38, #42 and #49

Snapshot: `2026-12-29T07:32:30Z`. Every article in each group is shown side by side.

## #17: Logan house fire kills elderly woman and injures man

Status: `split_across_cards`; expected outlets: advertiser, courier-mail, herald-sun, mercury, smh, the-age, the-australian, the-west-australian; cards: ev_5c21c6a856fb, ev_d664d0388c42, ev_dfb9e8f5d57b, ev_e509ee50646c.

| Outlet | Title | Action | Subject (surface/key/type) | Place | Day | Piece | Reason code |
|---|---|---|---|---|---|---|---|
| the-west-australian | Elderly woman dies after man pulled from house fire in Logan | `death` | Logan / `logan` / place | `logan` | `2026-12-27` | `straight_news` | `None` |
| advertiser | Elderly woman dies after man pulled from house fire in Logan | `death` | Logan / `logan` / place | `logan` | `2026-12-26` | `straight_news` | `None` |
| courier-mail | Elderly woman dies after man pulled from house fire in Logan | `death` | Logan / `logan` / place | `logan` | `2026-12-26` | `straight_news` | `None` |
| courier-mail | Grave fears after two pulled from Logan house fire | `fire` | Logan / `logan` / place | `None` | `2026-12-27` | `straight_news` | `None` |
| herald-sun | Elderly woman fighting for life after pair pulled from house fire in Logan | `injury` | Logan / `logan` / place | `logan` | `2026-12-26` | `straight_news` | `None` |
| smh | Mum dead, son fighting for life after house fire south of Brisbane | `death` | None / `None` / None | `None` | `None` | `straight_news` | `subject_not_in_headline` |
| the-age | Mum dead, son fighting for life after house fire south of Brisbane | `death` | None / `None` / None | `None` | `None` | `straight_news` | `subject_not_in_headline` |
| the-australian | Elderly woman dies after man pulled from house fire in Logan | `death` | Logan / `logan` / place | `logan` | `2026-12-26` | `straight_news` | `None` |
| mercury | Elderly woman fighting for life after pair pulled from house fire in Logan | `injury` | Logan / `logan` / place | `logan` | `2026-12-26` | `straight_news` | `None` |

**Missing field / grammar rule:** Missing field: `subject.place` on the SMH and The Age records. Their headline says "house fire south of Brisbane" and names no locality, so `subject_not_in_headline` rejects the place; the summary names Logan. Grammar rule that would fill it: place apposition from summary (`in Logan` / `suburb in south-eastern Queensland`) into a typed locality field while keeping the headline surface, plus victim-role pairing for "mum dead, son fighting for life".

## #28: AFL player Jarman Impey missing then found dead after Murray River boat capsize

Status: `split_across_cards`; expected outlets: advertiser, courier-mail, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-australian, the-west-australian; cards: ev_01d891a67933, ev_04798ee2929c, ev_0f2ff59746ef, ev_1d8e02c6506e, ev_2651b81fb4a8, ev_3f4e85e94264, ev_3ff0f097397a, ev_424c4c710b8b, ev_6393b5e1061c, ev_70308b609b56, ev_72fa2016426a, ev_c39e4b52f83b, ev_c76ed1b99f34, ev_ce8c943bb4a0, ev_d349938e3703, ev_df22be783c33, ev_f43f9cb47095, ev_ffcb050f29c0.

| Outlet | Title | Action | Subject (surface/key/type) | Place | Day | Piece | Reason code |
|---|---|---|---|---|---|---|---|
| the-west-australian | Jarman Impey: Hawthorn and AFL confirm Hawks star as missing man after boat accident | `missing_person` | Jarman Impey / `jarman_impey` / person | `None` | `2026-12-28` | `straight_news` | `None` |
| the-west-australian | Jarman Impey missing: Speedboat videos Hawthorn AFL star shared days before Murray River boatin | `death` | Jarman Impey / `jarman_impey` / person | `None` | `2026-12-28` | `straight_news` | `None` |
| the-west-australian | Jarman Impey: AFL star’s emotional interview about dad’s death resurfaces after Murray River bo | `death` | Jarman Impey / `jarman_impey` / person | `None` | `2026-12-29` | `straight_news` | `None` |
| the-west-australian | Jarman Impey: AFL star’s body found in tragic end to police search following boat accident on M | `death` | Jarman Impey / `jarman_impey` / person | `murray_river` | `2026-12-29` | `straight_news` | `None` |
| advertiser | Port fans at Alberton react to Jarman Impey’s tragic death | `death` | Jarman Impey / `jarman_impey` / person | `alberton` | `2026-12-29` | `straight_news` | `None` |
| advertiser | Footy fans devastated as ex-Port star Jarman Impey’s body found | `death` | Jarman Impey / `jarman_impey` / person | `None` | `2026-12-29` | `straight_news` | `None` |
| advertiser | AFL star Jarman Impey identified as man missing after boat capsizes in Murray River | `missing_person` | Jarman Impey / `jarman_impey` / person | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| advertiser | Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | `announcement` | Jarman Impey / `jarman_impey` / person | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| courier-mail | AFL star feared missing after boat horror in Murray River | `missing_person` | AFL / `afl` / organisation | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| courier-mail | AFL star feared missing after man ‘failed to resurface’ in boat horror on Murray River | `missing_person` | AFL / `afl` / organisation | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| courier-mail | AFL star Jarman Impey identified as man missing after boat capsizes in Murray River | `missing_person` | Jarman Impey / `jarman_impey` / person | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| daily-telegraph | ‘Failed to resurface’: Fears for AFL star | `missing_person` | AFL / `afl` / organisation | `None` | `2026-12-28` | `straight_news` | `None` |
| daily-telegraph | Tributes flow across Australian football after body of Jarman Impey found near Torrumbarry | `death` | Jarman Impey / `jarman_impey` / person | `australian` | `2026-12-28` | `straight_news` | `None` |
| daily-telegraph | AFL star feared missing is named after man ‘failed to resurface’ in boat horror on Murray River | `missing_person` | AFL / `afl` / organisation | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| daily-telegraph | Body found in Murray River during search for missing AFL star Jarman Impey | `death` | Jarman Impey / `jarman_impey` / person | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| herald-sun | Tributes flow across Australian football after body of Jarman Impey found near Torrumbarry | `death` | Jarman Impey / `jarman_impey` / person | `australian` | `2026-12-28` | `straight_news` | `None` |
| herald-sun | AFL star feared missing after boat horror in Murray River | `missing_person` | AFL / `afl` / organisation | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| herald-sun | Three in hospital and man believed to be AFL star missing after boat capsizes | `missing_person` | AFL / `afl` / organisation | `moama` | `2026-12-28` | `straight_news` | `None` |
| herald-sun | Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | `announcement` | Jarman Impey / `jarman_impey` / person | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| smh | Body found in search for Jarman Impey | `death` | Jarman Impey / `jarman_impey` / person | `None` | `2026-12-29` | `straight_news` | `None` |
| smh | Grave fears for Hawk Impey who is missing after boat crash on Murray River | `missing_person` | Impey / `jarman_impey` / person | `murray_river` | `2026-12-29` | `straight_news` | `None` |
| smh | Videos show Jarman Impey enjoying Murray River before boat crash | `crash` | Murray River / `murray_river` / place | `None` | `2026-12-29` | `straight_news` | `region_only_subject` |
| the-age | Body found in search for Jarman Impey | `death` | Jarman Impey / `jarman_impey` / person | `None` | `2026-12-29` | `straight_news` | `None` |
| the-age | Grave fears for Hawk Impey who is missing after boat crash on Murray River | `missing_person` | Impey / `jarman_impey` / person | `murray_river` | `2026-12-29` | `straight_news` | `None` |
| the-age | Videos show Jarman Impey enjoying Murray River before boat crash | `crash` | Murray River / `murray_river` / place | `None` | `2026-12-29` | `straight_news` | `region_only_subject` |
| the-australian | Three in hospital and man believed to be AFL star missing after boat capsizes | `missing_person` | AFL / `afl` / organisation | `moama` | `2026-12-28` | `straight_news` | `None` |
| the-australian | Search launched for AFL star Jarman Impey player after Murray River boat crash | `missing_person` | Jarman Impey / `jarman_impey` / person | `None` | `2026-12-28` | `straight_news` | `None` |
| the-australian | AFL star feared missing after boat horror in Murray River | `missing_person` | AFL / `afl` / organisation | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| the-australian | Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | `announcement` | Jarman Impey / `jarman_impey` / person | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| guardian-au | Search for missing man after boat capsizes on Murray River on NSW-Victoria border | `death` | None / `None` / None | `None` | `None` | `straight_news` | `subject_not_in_headline` |
| mercury | AFL star feared missing after boat horror in Murray River | `missing_person` | AFL / `afl` / organisation | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| mercury | AFL star feared missing after man ‘failed to resurface’ in boat horror on Murray River | `missing_person` | AFL / `afl` / organisation | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| mercury | Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | `announcement` | Jarman Impey / `jarman_impey` / person | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| the-west-australian | Man missing after Murray River boat capsize | `death` | None / `None` / None | `None` | `None` | `straight_news` | `subject_not_in_headline` |
| the-west-australian | Three in hospital and man believed to be AFL star missing after boat capsizes | `missing_person` | AFL / `afl` / organisation | `None` | `2026-12-28` | `straight_news` | `None` |
| the-west-australian | High-profile AFL player believed missing after boat capsizes on Murray River near Torrumbarry | `missing_person` | AFL / `afl` / organisation | `murray_river` | `2026-12-28` | `straight_news` | `None` |
| the-west-australian | Who is Jarman Impey: Everything to know about the Hawthorn AFL player feared dead in the Murray | `death` | Jarman Impey / `jarman_impey` / person | `None` | `2026-12-29` | `straight_news` | `None` |
| advertiser | Desperate search on the Murray River for missing man, believed to be well-known AFL player | `missing_person` | AFL / `afl` / organisation | `None` | `2026-12-28` | `opinion` | `None` |
| herald-sun | Desperate search on the Murray River for missing man, believed to be well-known AFL player | `missing_person` | AFL / `afl` / organisation | `None` | `2026-12-28` | `straight_news` | `None` |
| mercury | Desperate search on the Murray River for missing man, believed to be well-known AFL player | `missing_person` | AFL / `afl` / organisation | `None` | `2026-12-28` | `straight_news` | `None` |

**Missing field / grammar rule:** Missing fields: `subject` (person) on "AFL star ..." headlines that do not name Jarman Impey, and `action` on tribute/feature headlines with no action verb. Person-first alias selection and the role-noun person rule now type the named Jarman Impey records, but headlines that only say "AFL star" have no person surface in the headline, so they remain split. Grammar rule that would fill them: role apposition resolved from the summary when the summary names the person, and tribute stage mapped to the existing death/announcement ladder.

## #38: Footy player Boyden George dies in crash at South Trayning aged 18

Status: `split_across_cards`; expected outlets: advertiser, herald-sun, mercury, the-west-australian; cards: ev_71a319c23f47, ev_d5cd40ed3346.

| Outlet | Title | Action | Subject (surface/key/type) | Place | Day | Piece | Reason code |
|---|---|---|---|---|---|---|---|
| the-west-australian | Boyden George: Tributes flow for 18yo who died in devastating crash in South Trayning that also | `death` | Boyden George / `boyden_george` / person | `south_trayning` | `2026-12-27` | `straight_news` | `None` |
| advertiser | 18yo footy star tragically dies in car crash | `death` | None / `None` / None | `None` | `None` | `straight_news` | `action_cue_but_no_typed_subject` |
| herald-sun | Oakleigh Chargers captain and Caulfield Grammar footballer Boyden George dies at age 18 | `death` | Boyden George / `boyden_george` / person | `None` | `2026-12-26` | `straight_news` | `None` |
| mercury | Young footy player Boyden George tragically dies in car crash aged 18 | `death` | Boyden George / `boyden_george` / person | `None` | `2026-12-26` | `straight_news` | `None` |

**Missing field / grammar rule:** Missing field: `subject` (person) on the Advertiser record "18yo footy star tragically dies in car crash". It has action `death` but no named person or place in the title and its summary is empty. Grammar rule that would fill it: headless age/role NP (`18yo footy star`) needs the named victim from the summary or body; with an empty summary, no local field can supply the name without a cross-article copy rule, which is not allowed.

## #42: Feature on cricketer Joel Davies and first-over wickets

Status: `split_across_cards`; expected outlets: advertiser, herald-sun, the-west-australian; cards: ev_6339627e91a3, ev_f8e72d1d02d6.

| Outlet | Title | Action | Subject (surface/key/type) | Place | Day | Piece | Reason code |
|---|---|---|---|---|---|---|---|
| the-west-australian | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc | `match_result` | Joel Davies / `joel_davies` / person | `None` | `2026-12-28` | `straight_news` | `None` |
| advertiser | Next Starc: Young gun’s freak first-ball habit | `None` | None / `None` / None | `None` | `None` | `straight_news` | `no_action_pattern` |
| herald-sun | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc | `match_result` | Joel Davies / `joel_davies` / person | `None` | `2026-12-27` | `straight_news` | `None` |

**Missing field / grammar rule:** Missing fields: `action` and `subject` on the Advertiser record "Next Starc: Young gun’s freak first-ball habit". It has no action cue from the closed action list and no named subject in the title; the summary is empty. The other two records now type the person Joel Davies via the role-noun person grammar (`star Joel Davies builds`). Grammar rule that would fill the Advertiser record: sports-profile headline grammar mapping "Next <player>" and "first-ball habit" to the existing `match_result` context and the named player from the article body; the body/summary is missing offline.

## #49: Victoria Police crackdown shuts 211 black market tobacco stores

Status: `split_across_cards`; expected outlets: herald-sun, the-west-australian; cards: ev_150ab8c25897, ev_8347fa16ef24.

| Outlet | Title | Action | Subject (surface/key/type) | Place | Day | Piece | Reason code |
|---|---|---|---|---|---|---|---|
| the-west-australian | Tobacco crackdown busts hundreds of black market stores | `closure` | None / `None` / None | `None` | `None` | `straight_news` | `action_cue_but_no_typed_subject` |
| herald-sun | Massive Victoria Police crackdown shuts 211 black market tobacco stores across 50 suburbs | `closure` | Victoria Police / `victoria_police` / organisation | `None` | `2026-12-27` | `straight_news` | `None` |

**Missing field / grammar rule:** Missing field: `subject` on The West Australian record "Tobacco crackdown busts hundreds of black market stores". Its summary says only "A multi-agency operation" and never names Victoria Police, so the named agency in the Herald Sun record cannot be typed from this article. Grammar rule that would fill it: agency recovery from the summary or full text (`Victoria Police`); this article has neither, so it stays untyped.

