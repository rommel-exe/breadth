# Review 25 round 8: digest articles

Detector: `collector/digest.py` (standard library only).

Score: title marker 4; many proper-noun anchors vs outlet median 2; many action classes and >1 place key 2; body list (>=3 named starts, >=4 paragraphs) 2. A digest needs a title marker and score >= 6, so a title word alone is not enough.

Total articles: 3115; detected digests: **34**.

## Baseline audit impact before any anchor change

- 411 audit pairs involving a digest article: **12** (0 with verdict wrong).
- 81 audit groups involving a digest article: **6** (group numbers: [40, 48, 63, 70, 80, 85]).
- Digest links in 81-group link slots: **13 / 660**.

## Digest counts by outlet

| Outlet | Digests | Articles | Share |
|---|---:|---:|---:|
| advertiser | 0 | 225 | 0.0 |
| afr | 0 | 90 | 0.0 |
| canberra-times | 0 | 62 | 0.0 |
| courier-mail | 0 | 256 | 0.0 |
| daily-telegraph | 1 | 237 | 0.0042 |
| guardian-au | 19 | 426 | 0.0446 |
| herald-sun | 0 | 295 | 0.0 |
| mercury | 1 | 185 | 0.0054 |
| smh | 6 | 249 | 0.0241 |
| the-age | 6 | 246 | 0.0244 |
| the-australian | 1 | 340 | 0.0029 |
| the-west-australian | 0 | 504 | 0.0 |

## Digest list

| Outlet | Score | Reasons | URL / title |
|---|---:|---|---|
| daily-telegraph | 6 | title_marker:live; many_anchors:8>=8.0 | https://www.dailytelegraph.com.au/business/work/leaders-companies/finance-cybersecurity-live-smarttraveller-warns-travellers-may-lose-access-to-money/live-coverage/8798c3a9c97d3b42770b03db3720011d — Finance, cybersecurity live: Iran fury as France accuses Tehran of massive hack |
| guardian-au | 8 | title_marker:live; many_actions_places:3,4; body_list:9 | https://www.theguardian.com/sport/live/2026/dec/29/australia-v-new-zealand-third-test-boxing-day-four-cricket-mcg-live-updates — Australia v New Zealand: third men’s Test, day four – live |
| guardian-au | 8 | title_marker:live; many_anchors:93>=84.6; body_list:5 | https://www.theguardian.com/sport/live/2026/dec/28/australia-v-new-zealand-third-test-boxing-day-three-cricket-mcg-live-updates — Australia v New Zealand: third men’s Test, day three – live |
| guardian-au | 6 | title_marker:live; body_list:4 | https://www.theguardian.com/sport/live/2026/dec/27/australia-v-new-zealand-third-test-boxing-day-two-cricket-mcg-live-updates — Australia v New Zealand: third men’s Test, day two – live |
| guardian-au | 10 | title_marker:live; many_anchors:108>=84.6; many_actions_places:3,2; body_list:7 | https://www.theguardian.com/football/live/2026/dec/27/coventry-city-v-chelsea-premier-league-live — Coventry City v Chelsea: Premier League – live |
| guardian-au | 8 | title_marker:live; many_anchors:90>=84.6; body_list:9 | https://www.theguardian.com/football/live/2026/dec/27/crystal-palace-v-arsenal-premier-league-live — Crystal Palace v Arsenal: Premier League – live |
| guardian-au | 6 | title_marker:live; body_list:6 | https://www.theguardian.com/commentisfree/2026/dec/24/harry-potter-hbo-jk-rowling-world-gender-politics — Harry Potter belongs to a world we no longer live in. Why is it back? | Jason Okundaye |
| guardian-au | 8 | title_marker:live; many_anchors:157>=84.6; body_list:17 | https://www.theguardian.com/football/live/2026/dec/27/manchester-united-v-nottingham-forest-buildup-palace-host-arsenal-matchday-live — Manchester United v Nottingham Forest buildup, Palace host Arsenal – matchday live |
| guardian-au | 8 | title_marker:live; many_anchors:112>=84.6; body_list:7 | https://www.theguardian.com/football/live/2026/dec/27/manchester-united-v-nottingham-forest-premier-league-live — Manchester United v Nottingham Forest: Premier League – live |
| guardian-au | 8 | title_marker:live; many_anchors:125>=84.6; body_list:37 | https://www.theguardian.com/sport/live/2026/dec/27/nfl-week-16-live-browns-v-ravens-panthers-v-steelers-patriots-v-jets-and-more-live — NFL week 16 live: Browns v Ravens, Panthers v Steelers, Patriots v Jets and more – live |
| guardian-au | 6 | title_marker:live; body_list:12 | https://www.theguardian.com/sport/live/2026/dec/27/pdc-world-championship-darts-luke-littler-beau-greaves-scott-williams-jack-drayton — PDC world darts: Schindler hits nine-darter, Greaves and Littler coming up – live |
| guardian-au | 6 | title_marker:live; body_list:6 | https://www.theguardian.com/sport/live/2026/dec/27/south-africa-v-england-second-test-day-two-live — South Africa v England: second Test, day two – live |
| guardian-au | 8 | title_marker:live; many_actions_places:3,5; body_list:7 | https://www.theguardian.com/sport/live/2026/dec/28/south-africa-v-england-second-mens-cricket-test-day-three-live — South Africa v England: second men’s cricket Test, day three – live |
| guardian-au | 8 | title_marker:live; many_actions_places:3,7; body_list:17 | https://www.theguardian.com/world/live/2026/dec/29/us-cuba-strikes-live-updates-protests-un-security-council-meeting — Trump claims ‘we’re not finished’ after Cuba strikes; UN security council to hold emergency talks – live |
| guardian-au | 10 | title_marker:live,updates; many_anchors:91>=84.6; many_actions_places:4,11; body_list:27 | https://www.theguardian.com/us-news/live/2026/dec/28/cuba-strike-attack-us-trump-administration-live-updates — Trump says US launched ‘precision strike’ against Cuba and claims ‘all offensive weapons’ destroyed – live updates |
| guardian-au | 6 | title_marker:briefing; body_list:7 | https://www.theguardian.com/world/2026/dec/29/ukraine-war-briefing-putin-apology-cruise-missile-finland — Ukraine war briefing: Putin admits Russian missile entered Finland in ‘unintentional incident’ |
| guardian-au | 8 | title_marker:briefing; many_actions_places:3,7; body_list:6 | https://www.theguardian.com/world/2026/dec/25/ukraine-war-briefing-russia-has-received-no-other-truce-requests-putin-says-as-first-ceasefire-appears-to-hold — Ukraine war briefing: Russia has received ‘no other’ truce requests, Putin says, as first ceasefire appears to hold |
| guardian-au | 6 | title_marker:briefing; body_list:5 | https://www.theguardian.com/world/2026/dec/28/ukraine-war-briefing-strike-russia-ukrainian-made-missiles — Ukraine war briefing: Zelenskyy hails strike on Russia using only Ukrainian-made missiles |
| guardian-au | 6 | title_marker:briefing; many_actions_places:5,10 | https://www.theguardian.com/world/2026/dec/27/ukraine-war-briefing-zelenskyy-warns-russia-planning-massive-attacks — Ukraine war briefing: Zelenskyy warns Russia planning ‘massive’ attacks before next ceasefire |
| guardian-au | 6 | title_marker:live; body_list:11 | https://www.theguardian.com/commentisfree/2026/dec/27/we-may-live-in-a-world-of-hatred-and-greed-but-we-must-choose-community-and-love-actually — We may live in a world of hatred and greed. But we must choose community and love – actually | Zoe Daniel |
| mercury | 6 | title_marker:live; many_anchors:8>=8.0 | https://www.themercury.com.au/news/world/world-news-live/live-coverage/f22216823e4409ab52cd7873aadf58ac — World news live: Chilling footage shows what Iran is building |
| smh | 6 | title_marker:live; many_anchors:25>=8.0 | https://www.smh.com.au/sport/cricket/australia-vs-new-zealand-third-test-live-smith-green-set-about-vital-rescue-mission-20261227-p61ouu.html — Australia vs NZ third Test LIVE: Stumps called on day two after ’keeper Carey’s late thrilling catch gives Australia hope at MCG |
| smh | 6 | title_marker:live; many_anchors:56>=8.0 | https://www.smh.com.au/sport/cricket/australia-vs-new-zealand-live-cummins-aussies-desperately-chase-wickets-as-black-caps-seek-series-win-at-boiling-mcg-20261229-p61p59.html — Australia vs New Zealand LIVE: Cummins, Aussies desperately chase wickets as Black Caps seek series win at boiling MCG |
| smh | 6 | title_marker:updates; many_anchors:76>=8.0 | https://www.smh.com.au/sport/sailing/sydney-to-hobart-yacht-race-live-updates-91-boats-prepare-for-81st-boxing-day-race-20261226-p61olw.html — Sydney to Hobart Yacht Race updates: Light winds hurting Tribeca LOYAL as Monday evening finish looms |
| smh | 6 | title_marker:live,updates; many_anchors:27>=8.0 | https://www.smh.com.au/world/north-america/us-action-in-cuba-live-updates-trump-says-military-launches-precision-strike-in-havana-20261228-p61p21.html — US attacks Cuba LIVE updates: Trump confirms US military strikes in Havana, says Cuba’s weapons facilities ‘eliminated and destroyed’ |
| smh | 6 | title_marker:live,updates; many_anchors:38>=8.0 | https://www.smh.com.au/national/victoria/victorian-heat-live-updates-trains-cancelled-parks-closed-ahead-of-catastrophic-fire-danger-20261229-p61p3p.html — Victorian heat live updates: Trains cancelled, parks closed ahead of catastrophic fire danger |
| smh | 8 | title_marker:what we know; many_anchors:73>=8.0; body_list:14 | https://www.smh.com.au/world/north-america/what-we-know-about-the-us-strikes-on-cuba-20261228-p61p3g.html — What we know about the US strikes on Cuba |
| the-age | 6 | title_marker:live; many_anchors:25>=8.1 | https://www.theage.com.au/sport/cricket/australia-vs-new-zealand-third-test-live-smith-green-set-about-vital-rescue-mission-20261227-p61ouu.html — Australia vs NZ third Test LIVE: Stumps called on day two after ’keeper Carey’s late thrilling catch gives Australia hope at MCG |
| the-age | 6 | title_marker:live; many_anchors:56>=8.1 | https://www.theage.com.au/sport/cricket/australia-vs-new-zealand-live-cummins-aussies-desperately-chase-wickets-as-black-caps-seek-series-win-at-boiling-mcg-20261229-p61p59.html — Australia vs New Zealand LIVE: Cummins, Aussies desperately chase wickets as Black Caps seek series win at boiling MCG |
| the-age | 6 | title_marker:updates; many_anchors:76>=8.1 | https://www.theage.com.au/sport/sailing/sydney-to-hobart-yacht-race-live-updates-91-boats-prepare-for-81st-boxing-day-race-20261226-p61olw.html — Sydney to Hobart Yacht Race updates: Light winds hurting Tribeca LOYAL as Monday evening finish looms |
| the-age | 6 | title_marker:live,updates; many_anchors:27>=8.1 | https://www.theage.com.au/world/north-america/us-action-in-cuba-live-updates-trump-says-military-launches-precision-strike-in-havana-20261228-p61p21.html — US attacks Cuba LIVE updates: Trump confirms US military strikes in Havana, says Cuba’s weapons facilities ‘eliminated and destroyed’ |
| the-age | 6 | title_marker:live,updates; many_anchors:38>=8.1 | https://www.theage.com.au/national/victoria/victorian-heat-live-updates-trains-cancelled-parks-closed-ahead-of-catastrophic-fire-danger-20261229-p61p3p.html — Victorian heat live updates: Trains cancelled, parks closed ahead of catastrophic fire danger |
| the-age | 8 | title_marker:what we know; many_anchors:73>=8.1; body_list:14 | https://www.theage.com.au/world/north-america/what-we-know-about-the-us-strikes-on-cuba-20261228-p61p3g.html — What we know about the US strikes on Cuba |
| the-australian | 6 | title_marker:live; many_anchors:8>=8.0 | https://www.theaustralian.com.au/sport/cricket/australia-v-new-zealand-boxing-day-test-day-4-live-lost-art-makes-wild-return-at-the-mcg/live-coverage/fc261cece20f290efb0f2c135cfa425c — Australia v New Zealand, Boxing Day Test, Day 4 live: Lost art makes wild return at the MCG |


## Digest exclusion cost (measured)

At the wired setting (min shared 2, df cap 10, weight off, specific-place veto on):

- Digest off: accepted edges 43, refused by merge guard 3, recall 34/81, recall68 31/68, wrong corrected 4, wrong raw 14, 5 new wrong pairs caught by final guard, link coverage 198/678.
- Digest on: accepted edges 42, refused by merge guard 2, recall 34/81, recall68 31/68, wrong corrected 4, wrong raw 14, 0 new wrong pairs, link coverage 198/678.
- Cost of excluding digests at that setting: **0 recall, 0 recall68, 0 link coverage**. It removes only the Guardian war briefing join that added 5 wrong pairs.
- Against the unwired base, wiring this setting raises recall 32/81 to 34/81 (+2) and recall68 29/68 to 31/68 (+2); 81-group link coverage falls from 206/678 (0.3038) to 198/678 (0.2920), **-8 links (-0.0118)**.
