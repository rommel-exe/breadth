# Review 7 cheap 14: keyword action fallbacks removed

Snapshot: `2026-12-29T06:04:36Z`. The review-6 keyword fallbacks (`apologise`, `seeks`, `backs`, `vows`, `plead`, `OUT COLD/highlights`, `American intervention`) are removed. Action now comes only from the action syntax patterns, with a named subject in the headline.

Typed after removal: **3 of 14**; untyped after removal: **11 of 14**.

| Ceiling # | Audit row | Event | Outlet | Headline | Reason before | After action | After subject | Typed after | Reason after |
|---:|---:|---|---|---|---|---|---|---|---|
| 8 | 8 | Aiden Markram's thrown bat hits England fan at Centurion | guardian-au | South Africa apologise after Aiden Markram’s bat hits fan in ‘freakish accident’ | `no_action_pattern` |  |  | False | `no_action_pattern` |
| 9 | 9 | Kyiv ballet performs Christmas show weeks after opera house drone damage | the-west-australian | Ukraine's Christmas Eve ballet at theatre hit by drone | `action_cue_but_no_typed_subject` | military_strike | ukraine | True | `` |
| 34 | 34 | Thousands of Cubans march in Havana against US strike | afr | On Havana’s decaying streets, Cubans pray this is just the start | `no_action_pattern` |  |  | False | `no_action_pattern` |
| 38 | 38 | Footy player Boyden George dies in crash at South Trayning aged 18 | advertiser | 18yo footy star tragically dies in car crash | `action_cue_but_no_typed_subject` | death |  | False | `action_cue_but_no_typed_subject` |
| 42 | 42 | Feature on cricketer Joel Davies and first-over wickets | advertiser | Next Starc: Young gun’s freak first-ball habit | `no_action_pattern` |  |  | False | `no_action_pattern` |
| 43 | 43 | US seeks direct talks with Iran; Iran dismisses proposal | the-australian | ‘No more mediators’: US seeks direct talks with Iran | `no_action_pattern` |  |  | False | `no_action_pattern` |
| 45 | 46 | US launches strikes on Cuba and world reacts | the-west-australian | Wall St drops on China bill jitters, Cuba strikes | `action_cue_but_no_typed_subject` | military_strike | china | True | `` |
| 49 | 50 | Victoria Police crackdown shuts 211 black market tobacco stores | the-west-australian | Tobacco crackdown busts hundreds of black market stores | `action_cue_but_no_typed_subject` | closure |  | False | `action_cue_but_no_typed_subject` |
| 58 | 60 | JK Rowling backs Snape casting in new Harry Potter series | the-west-australian | JK Rowling backs Harry Potter show's Snape casting | `no_action_pattern` |  |  | False | `no_action_pattern` |
| 61 | 64 | Trump signs bill restricting China's access to AI chips | daily-telegraph | ‘I’m going to sign it’: Trump vows to sign controversial bill amid trade war fears | `no_action_pattern` |  |  | False | `no_action_pattern` |
| 69 | 72 | Battery fire grounds Janus Electric truck fleet; shares fall $28m | the-australian | EV company grounds entire fleet after truck battery fire | `action_cue_but_no_typed_subject` | fire |  | False | `action_cue_but_no_typed_subject` |
| 71 | 74 | Bondi terror attack tribunal ruling prompts NSW victim payment reform | daily-telegraph | Bondi terror attack ruling prompts NSW push to overhaul child crime victim payments | `action_cue_but_no_typed_subject` | court_ruling | bondi | True | `place_generic_subject` |
| 72 | 75 | US trade panel recommends lamb tariffs on Australia | the-west-australian | Australian sheep farmers plead for Anthony Albanese to intervene over looming US lamb tariffs | `no_action_pattern` |  |  | False | `no_action_pattern` |
| 75 | 78 | Jake Paul knocked out by Cédric Doumbé in Dubai | advertiser | OUT COLD! Jake Paul v Cedric Doumbe: Highlights | `no_action_pattern` |  |  | False | `no_action_pattern` |

The 3 remaining typed rows (#9 military_strike/ukraine, #45 military_strike/china, #71 court_ruling/bondi) are not from the removed keyword fallbacks; #71 is never groupable and #45 is still a wrong-subject fact because the verb syntax is not being parsed correctly.
