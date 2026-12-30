# Body text pipeline run summary

- Run at: 2026-12-30T15:54:13Z
- Mode: dry-run
- UTC day file: docs/data/bodytext/2026-12-30.jsonl.gz
- Max links per run: 120
- Max age hours: 48
- Age cutoff: 2026-12-28T15:54:13Z

## Counts

- Links seen: 4415
- Fetched: 0
- Would fetch: 120
- Already done: 0
- Skipped by age: 1233
- Skipped by cap: 825
- Skipped blocked domain: 2237
- Not attempted (time budget): 0
- Results: ok=0, paywall=0, standfirst=0, blocked=0, error=0

## Per-outlet windows

The window is the published date range of links this run selects to fetch.

| Outlet | Links seen | Fetched | Would fetch | Already done | Skipped by age | Skipped by cap | Skipped blocked | Window (published) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| advertiser | 340 | 0 | 0 | 0 | 0 | 0 | 340 | - |
| afr | 110 | 0 | 1 | 0 | 73 | 36 | 0 | 2026-12-30T13:31:27Z to 2026-12-30T13:31:27Z |
| canberra-times | 72 | 0 | 0 | 0 | 52 | 20 | 0 | - |
| courier-mail | 383 | 0 | 0 | 0 | 0 | 0 | 383 | - |
| daily-telegraph | 356 | 0 | 0 | 0 | 0 | 0 | 356 | - |
| guardian-au | 579 | 0 | 42 | 0 | 379 | 158 | 0 | 2026-12-30T08:00:13Z to 2026-12-30T15:13:39Z |
| herald-sun | 417 | 0 | 0 | 0 | 0 | 0 | 417 | - |
| mercury | 263 | 0 | 0 | 0 | 0 | 0 | 263 | - |
| smh | 364 | 0 | 21 | 0 | 165 | 178 | 0 | 2026-12-30T08:00:00Z to 2026-12-30T15:27:45Z |
| the-age | 360 | 0 | 22 | 0 | 165 | 173 | 0 | 2026-12-30T08:00:00Z to 2026-12-30T15:27:45Z |
| the-australian | 478 | 0 | 0 | 0 | 0 | 0 | 478 | - |
| the-west-australian | 693 | 0 | 34 | 0 | 399 | 260 | 0 | 2026-12-30T08:01:57Z to 2026-12-30T15:00:27Z |
| **Total** | **4415** | **0** | **120** | **0** | **1233** | **825** | **2237** | |

## Rules

- At most 120 new links per run.
- One request per link; no retries on 403 or 429.
- At least 1 second between requests to the same host.
- Any link already stored in a sidecar under docs/data/bodytext/ is skipped.
- Only links published in the last 48 hours are selected.
- A standfirst-only page stays status=paywall with textKind=standfirst and keeps the standfirst text.
- No paywall bypass, no login and no archive copies.
- If this step throws, the collector logs it and keeps the stored articles.

## Links a dry-run would fetch

- `the-age` https://www.theage.com.au/business/companies/gucci-faces-backlash-after-executive-says-big-spenders-were-milked-like-cows-20261231-p61pfi.html
- `smh` https://www.smh.com.au/business/companies/gucci-faces-backlash-after-executive-says-big-spenders-were-milked-like-cows-20261231-p61pfi.html
- `guardian-au` https://www.theguardian.com/world/2026/dec/30/yorkshire-family-sentenced-for-keeping-84-dogs-in-filth-and-squalor
- `the-west-australian` https://thewest.com.au/business/milk-them-like-cows-gucci-pays-for-fashion-faux-pas-c-23354089
- `the-west-australian` https://thewest.com.au/news/conflict/israel-to-advance-west-bank-settlement-expansion-plans-c-23354080
- `the-west-australian` https://thewest.com.au/sport/soccer/brazilian-goalkeeper-dies-following-boating-accident-c-23354071
- `the-west-australian` https://thewest.com.au/lifestyle/motoring/2027-mazda-3-review-c-23354058
- `guardian-au` https://www.theguardian.com/sport/2026/dec/30/australia-new-zealand-cricket-analysis
- `guardian-au` https://www.theguardian.com/science/2026/dec/31/everything-everywhere-not-all-at-once-why-scientists-are-working-to-redefine-the-second
- `guardian-au` https://www.theguardian.com/australia-news/2026/dec/31/gambling-ads-travel-cost-public-transport-january-changes-2027
- `guardian-au` https://www.theguardian.com/lifeandstyle/2026/dec/31/buy-the-cheapest-mustard-except-dijon-my-lessons-from-eating-237-supermarket-products-in-2026
- `guardian-au` https://www.theguardian.com/commentisfree/2026/dec/31/a-calming-swim-in-the-ocean-is-the-perfect-antidote-to-these-head-spinning-times
- `guardian-au` https://www.theguardian.com/australia-news/2026/dec/31/australias-arts-sector-sounds-alarm-on-ai-copyright-plans-after-invite-only-government-briefing
- `guardian-au` https://www.theguardian.com/culture/ng-interactive/2026/dec/31/the-best-of-the-best-2026s-most-unmissable-books-shows-films-music-and-games
- `guardian-au` https://www.theguardian.com/australia-news/2026/dec/31/whats-on-for-new-years-eve-nye-2026-australia-fireworks-concerts-family-kids-transport
- `guardian-au` https://www.theguardian.com/commentisfree/2026/dec/30/60-minutes-viewership-cbs
- `guardian-au` https://www.theguardian.com/australia-news/audio/2026/dec/31/culture-is-stagnant-so-politics-is-stuck-playwright-james-graham-radical-thinking-full-story-podcast
- `guardian-au` https://www.theguardian.com/australia-news/2026/dec/31/woman-tasered-high-school-aged-16-secures-secret-settlement-state-queensland-ntwnfb
- `the-west-australian` https://thewest.com.au/news/conflict/russia-ukraine-begin-final-stage-of-prisoner-swap-c-23353828
- `afr` https://www.afr.com/politics/federal/pope-leo-urges-us-cuba-talks-to-spare-island-s-population-20261231-p61pfh
- `guardian-au` https://www.theguardian.com/football/2026/dec/30/transfer-targets-january-window-europe
- `guardian-au` https://www.theguardian.com/environment/2026/dec/30/attacks-culls-sightings-2026-year-of-the-bear-aoe
- `the-age` https://www.theage.com.au/national/superquiz-thursday-december-31-20261230-p61pdd.html
- `smh` https://www.smh.com.au/national/superquiz-thursday-december-31-20261230-p61pdd.html
- `guardian-au` https://www.theguardian.com/business/2026/dec/30/boss-of-gucci-owner-kering-top-customers-milk-like-cows-in-leaked-video
- `the-west-australian` https://thewest.com.au/sport/basketball/teonni-key-georgia-amoore-and-anneli-maley-dominate-as-perth-lynx-beat-geelong-venom-in-wnbl-c-23353596
- `the-west-australian` https://thewest.com.au/lifestyle/perth-new-years-eve-2026-farewell-set-with-city-wide-celebrations-designed-to-cater-to-everyone-c-23296468
- `the-west-australian` https://thewest.com.au/sport/basketball/fast-finishing-lynx-end-wnbl-losing-run-against-venom-c-23353808
- `guardian-au` https://www.theguardian.com/news/gallery/2026/dec/30/kyiv-starlings-and-a-nepalese-new-year-dance-photos-of-the-day-wednesday
- `the-west-australian` https://thewest.com.au/sport/perth-scorchers/aaron-kirby-perth-scorchers-are-leaving-themselves-short-changed-with-brainless-batting-c-23353400
- `guardian-au` https://www.theguardian.com/world/2026/dec/30/israel-beitar-jerusalem-chants-fifa-complaint
- `guardian-au` https://www.theguardian.com/world/2026/dec/30/ukraine-hit-by-huge-missile-and-drone-attack-on-eve-of-new-year-ceasefire
- `guardian-au` https://www.theguardian.com/sport/2026/dec/30/england-south-africa-cricket-series
- `guardian-au` https://www.theguardian.com/us-news/2026/dec/30/new-york-schumer-jeffries-trump-washington
- `guardian-au` https://www.theguardian.com/commentisfree/2026/dec/30/space-arms-race-stopped-tension-judgment-reaction
- `the-west-australian` https://thewest.com.au/sport/cricket/thunder-pull-off-freaky-catch-in-huge-win-over-perth-c-23353768
- `guardian-au` https://www.theguardian.com/technology/2026/dec/30/ai-will-bring-magical-medical-advances-in-2027-but-humans-risk-of-losing-control-mustafa-suleyman
- `the-west-australian` https://thewest.com.au/politics/state-politics/penalty-overhaul-handballed-and-l-plate-changes-delayed-as-wa-road-toll-rise-leaves-police-minister-stumped-c-23352649
- `the-west-australian` https://thewest.com.au/news/crime/flydubai-pilot-to-face-trial-over-failed-crash-plan-c-23353753
- `guardian-au` https://www.theguardian.com/world/live/2026/dec/30/cuba-strikes-us-donald-trump-marco-rubio-latest-news-updates
- `the-west-australian` https://thewest.com.au/sport/soccer/perth-win-to-continue-roars-cursed-redcliffe-streak-c-23353735
- `guardian-au` https://www.theguardian.com/film/2026/dec/30/joyce-carol-oates-apology-seth-rogen-mother-the-invite
- `the-west-australian` https://thewest.com.au/news/conflict/russia-cuts-power-in-ukraine-ahead-of-prisoner-swap-c-23353687
- `guardian-au` https://www.theguardian.com/media/2026/dec/30/gen-z-jobs-influencers-content-creators
- `the-age` https://www.theage.com.au/national/final-preparations-for-nye-extravaganza-on-sydney-harbour-20261230-p61pff.html
- `smh` https://www.smh.com.au/national/final-preparations-for-nye-extravaganza-on-sydney-harbour-20261230-p61pff.html
- `the-age` https://www.theage.com.au/national/final-preparations-are-under-way-for-brisbane-s-new-year-s-eve-celebrations-20261230-p61pfd.html
- `smh` https://www.smh.com.au/national/final-preparations-are-under-way-for-brisbane-s-new-year-s-eve-celebrations-20261230-p61pfd.html
- `guardian-au` https://www.theguardian.com/sport/2026/dec/30/the-womens-cricket-team-of-the-year-spin
- `the-west-australian` https://thewest.com.au/sport/perth-glory/a-league-men-perth-glory-beat-brisbane-roar-3-1-to-claim-first-away-win-of-2026-in-last-road-game-of-the-year-c-23353537
- `the-age` https://www.theage.com.au/national/south-australia-prepares-for-new-year-s-eve-20261230-p61pfc.html
- `smh` https://www.smh.com.au/national/south-australia-prepares-for-new-year-s-eve-20261230-p61pfc.html
- `the-age` https://www.theage.com.au/national/perth-partygoers-warned-to-expect-weapons-scans-on-nye-20261230-p61pfb.html
- `smh` https://www.smh.com.au/national/perth-partygoers-warned-to-expect-weapons-scans-on-nye-20261230-p61pfb.html
- `the-west-australian` https://thewest.com.au/sport/basketball/cottons-fourth-term-clinic-helps-36ers-down-bullets-c-23353648
- `the-west-australian` https://thewest.com.au/news/religion-and-belief/pope-calls-for-urgent-talks-between-us-and-cuba-c-23353627
- `the-west-australian` https://thewest.com.au/entertainment/sean-diddy-combs-prison-release-date-changed-again-c-23353609
- `guardian-au` https://www.theguardian.com/global-development/2026/dec/30/angola-has-renovated-its-neglected-cinemas-so-why-isnt-everyone-happy
- `guardian-au` https://www.theguardian.com/food/2026/dec/30/has-trout-taken-the-crown-from-king-of-fishes-salmon
- `guardian-au` https://www.theguardian.com/lifeandstyle/2026/dec/30/the-resolution-i-kept-i-quit-reading-celebrity-gossip-and-learned-some-hard-truths
- `guardian-au` https://www.theguardian.com/football/2026/dec/30/kathryn-nesbitt-world-cup-female-referees
- `the-age` https://www.theage.com.au/national/nsw/for-old-boys-sake-20261230-p61pb2.html
- `smh` https://www.smh.com.au/national/nsw/for-old-boys-sake-20261230-p61pb2.html
- `the-west-australian` https://thewest.com.au/sport/tennis/united-cup-tournament-director-stephen-farrow-says-usa-duo-ben-shelton-and-coco-gauff-deserved-favourites-c-23353209
- `the-west-australian` https://thewest.com.au/sport/perth-scorchers/big-bash-league-perth-scorchers-face-another-tough-chase-against-sydney-thunder-c-23352999
- `the-age` https://www.theage.com.au/national/queensland/it-was-a-macca-s-then-a-strip-club-now-this-brisbane-hotel-is-returning-to-its-historic-roots-20261230-p61pcd.html
- `smh` https://www.smh.com.au/national/queensland/it-was-a-macca-s-then-a-strip-club-now-this-brisbane-hotel-is-returning-to-its-historic-roots-20261230-p61pcd.html
- `the-west-australian` https://thewest.com.au/sport/afl/jarman-impey-crash-police-probe-mechanical-failure-after-afl-stars-speedboat-split-in-two-on-murray-river-c-23352436
- `guardian-au` https://www.theguardian.com/science/2026/dec/30/experts-warning-weight-loss-drugs-unregulated-online-sellers
- `the-age` https://www.theage.com.au/politics/federal/best-of-cartoons-december-31-2026-20261230-p61pea.html
- `smh` https://www.smh.com.au/politics/federal/best-of-cartoons-december-31-2026-20261230-p61pea.html
- `the-age` https://www.theage.com.au/politics/federal/cartoons-of-the-week-20261230-p61p1u.html
- `smh` https://www.smh.com.au/politics/federal/cartoons-of-the-week-20261230-p61p1u.html
- `the-west-australian` https://thewest.com.au/opinion/editorials/editorial-personal-responsibility-a-factor-for-safer-wa-roads-c-23352995
- `guardian-au` https://www.theguardian.com/business/live/2026/dec/30/uk-house-price-growth-interest-rates-stock-markets-latest-news-updates
- `the-west-australian` https://thewest.com.au/news/weather/perth-weather-scorching-39c-new-years-day-forecast-as-extreme-heatwave-warning-grips-northern-wa-c-23353304
- `the-west-australian` https://thewest.com.au/sport/cricket/black-caps-players-sign-usman-khawajas-book-at-mcg-after-boxing-day-test-wash-out-c-23353275
- `the-west-australian` https://thewest.com.au/news/wa/ashes-rice-and-ipl-device-among-bizarre-lost-property-found-in-rideshare-vehicles-taxis-and-public-transport-c-23290459
- `the-age` https://www.theage.com.au/national/brawl-erupts-outside-surfers-paradise-police-station-20261230-p61pf9.html
- `smh` https://www.smh.com.au/national/brawl-erupts-outside-surfers-paradise-police-station-20261230-p61pf9.html
- `the-age` https://www.theage.com.au/national/queensland-swelters-through-peak-of-severe-heatwave-20261230-p61pf8.html
- `smh` https://www.smh.com.au/national/queensland-swelters-through-peak-of-severe-heatwave-20261230-p61pf8.html
- `guardian-au` https://www.theguardian.com/sport/2026/dec/30/dallas-cowboys-disaster-season-blame-jerry-jones-dak-prescott
- `guardian-au` https://www.theguardian.com/books/2026/dec/30/deaths-a-bitch-by-eloise-rodger-review-a-deal-with-death-drives-a-darkly-fun-debut
- `guardian-au` https://www.theguardian.com/artanddesign/gallery/2026/dec/30/revellers-guerillas-bathers-bobsleigh-the-guardian-best-photographs-2026
- `the-age` https://www.theage.com.au/national/victoria/trump-s-attack-on-cuba-unjustified-and-hypocritical-20261230-p61pbe.html
- `smh` https://www.smh.com.au/sport/cricket/australian-cricket-is-an-institution-desperately-in-need-of-new-blood-20261230-p61pbh.html
- `the-west-australian` https://thewest.com.au/sport/cricket/australia-hold-on-for-draw-in-boxing-day-test-with-new-zealands-hopes-of-victory-dashed-by-rain-c-23353185
- `the-age` https://www.theage.com.au/world/north-america/the-start-of-the-affair-jensen-huang-alice-huang-and-china-s-chip-pipeline-20261230-p61pag.html
- `smh` https://www.smh.com.au/world/north-america/the-start-of-the-affair-jensen-huang-alice-huang-and-china-s-chip-pipeline-20261230-p61pag.html
- `guardian-au` https://www.theguardian.com/sport/2026/dec/30/emma-raducanu-tennis-fitness-comeback
- `the-west-australian` https://thewest.com.au/sport/cricket/nz-aussie-teams-marvel-at-kiwis-mcg-test-takeover-c-23353482
- `the-west-australian` https://thewest.com.au/sport/soccer/late-strike-takes-perth-glory-to-top-of-alw-ladder-c-23353471
- `the-age` https://www.theage.com.au/national/crackdown-on-smart-appliances-spying-on-aussies-20261230-p61pf7.html
- `smh` https://www.smh.com.au/national/crackdown-on-smart-appliances-spying-on-aussies-20261230-p61pf7.html
- `guardian-au` https://www.theguardian.com/football/2026/dec/30/santos-goalkeeper-diogenes-boat-accident-brazil
- `the-age` https://www.theage.com.au/national/hsc-students-are-turning-to-trade-subjects-with-white-collar-jobs-under-threat-20261230-p61ho1.html
- `the-age` https://www.theage.com.au/national/caroline-will-fight-to-the-end-for-survivors-of-child-sex-abuse-at-home-20261230-p61ene.html
- `smh` https://www.smh.com.au/national/hsc-students-are-turning-to-trade-subjects-with-white-collar-jobs-under-threat-20261230-p61ho1.html
- `smh` https://www.smh.com.au/national/caroline-will-fight-to-the-end-for-survivors-of-child-sex-abuse-at-home-20261230-p61ene.html
- `the-west-australian` https://thewest.com.au/sport/tennis/united-cup-usa-superstars-ben-shelton-and-coco-gauff-visit-trigg-beach-ahead-of-tennis-tournament-c-23350124
- `the-west-australian` https://thewest.com.au/news/crime/googles-ai-code-stolen-in-christmas-cyberattack-c-23353442
- `the-age` https://www.theage.com.au/national/nsw/banned-in-the-harbour-booming-in-the-bay-the-sydney-postcodes-where-jet-ski-numbers-have-soared-20261230-p61pdv.html
- `smh` https://www.smh.com.au/national/nsw/banned-in-the-harbour-booming-in-the-bay-the-sydney-postcodes-where-jet-ski-numbers-have-soared-20261230-p61pdv.html
- `the-age` https://www.theage.com.au/sport/cricket/where-are-the-aussies-kiwi-quip-stings-amid-home-side-s-40-year-slump-20261230-p61pbw.html
- `smh` https://www.smh.com.au/sport/cricket/where-are-the-aussies-kiwi-quip-stings-amid-home-side-s-40-year-slump-20261230-p61pbw.html
- `the-west-australian` https://thewest.com.au/news/man-49-dies-at-clovelly-beach-in-sydney-after-being-pulled-unconscious-from-the-water-c-23353398
- `the-west-australian` https://thewest.com.au/news/south-west/harvey-waroona-reporters-year-in-review-the-most-newsworthy-moments-across-the-region-in-2026-c-23239140
- `the-west-australian` https://thewest.com.au/news/traffic/caves-road-crash-horror-crash-closes-road-connecting-dunsborough-to-busselton-c-23353356
- `the-west-australian` https://thewest.com.au/countryman/news/angelique-mcavoy-ashton-gray-announced-for-cbh-and-gga-2027-leadership-scholarship-c-23353253
- `guardian-au` https://www.theguardian.com/technology/2026/dec/30/ai-agents-artificial-intelligence-automated-disinformation
- `guardian-au` https://www.theguardian.com/media/2026/dec/30/nostalgia-networks-hook-uk-social-media-users-disinformation-conspiracy-theories
- `guardian-au` https://www.theguardian.com/sport/2026/dec/30/the-best-sports-photos-of-2026-and-the-stories-behind-them
- `guardian-au` https://www.theguardian.com/commentisfree/2026/dec/30/2026-2027-boom-bust-investment-ai-climate-risks-global-financial-crisis
- `guardian-au` https://www.theguardian.com/world/2026/dec/30/donald-trump-fever-dream-cuba-former-latin-america-expert
- `the-age` https://www.theage.com.au/lifestyle/life-and-relationships/five-expert-backed-ways-to-cultivate-a-sense-of-hope-in-2027-20261230-p61l16.html
- `the-age` https://www.theage.com.au/culture/music/we-went-to-a-lot-of-gigs-in-2026-here-are-the-best-photos-20261230-p61p28.html
- `the-age` https://www.theage.com.au/business/consumer-affairs/billionaire-feels-like-an-idiot-after-losing-nearly-700m-in-alleged-bank-fraud-20261230-p61pbt.html
- `smh` https://www.smh.com.au/lifestyle/life-and-relationships/five-expert-backed-ways-to-cultivate-a-sense-of-hope-in-2027-20261230-p61l16.html
- `smh` https://www.smh.com.au/culture/music/we-went-to-a-lot-of-gigs-in-2026-here-are-the-best-photos-20261230-p61p28.html
