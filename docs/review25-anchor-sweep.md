# Review 25 shared rare-anchor sweep

Sweep of min shared anchors x document-frequency cap on frozen truth.

| minSh | dfCap | Accepted edges | Recall /81 | Recall /68 | Wrong corrected | Wrong raw | Cards | mergedPairs | Largest | Max outlet | Card gate bad | Guard | Failed limits |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | 10 | 1433 | 36/81 | 33/68 | 59937 | 59960 | 369 | 385508 | 877 | 263 | 5 | FAIL | wrong corrected > 4, largest component > 40, max outlet > 8, card gate bad > 0 |
| 2 | 10 | 247 | 34/81 | 31/68 | 60 | 67 | 478 | 3038 | 30 | 13 | 10 | FAIL | wrong corrected > 4, max outlet > 8, card gate bad > 0 |
| 3 | 10 | 108 | 33/81 | 30/68 | 30 | 37 | 467 | 2556 | 30 | 13 | 5 | FAIL | wrong corrected > 4, max outlet > 8, card gate bad > 0 |
| 1 | 20 | 2524 | 38/81 | 35/68 | 121567 | 121589 | 319 | 708346 | 1190 | 325 | 2 | FAIL | wrong corrected > 4, largest component > 40, max outlet > 8, card gate bad > 0 |
| 2 | 20 | 513 | 35/81 | 32/68 | 296 | 315 | 460 | 5887 | 49 | 19 | 16 | FAIL | wrong corrected > 4, largest component > 40, max outlet > 8, card gate bad > 0 |
| 3 | 20 | 245 | 33/81 | 30/68 | 64 | 83 | 459 | 3529 | 39 | 19 | 7 | FAIL | wrong corrected > 4, max outlet > 8, card gate bad > 0 |
| 1 | 40 | 5544 | 43/81 | 38/68 | 186197 | 186219 | 250 | 1093579 | 1479 | 372 | 1 | FAIL | wrong corrected > 4, largest component > 40, max outlet > 8, card gate bad > 0 |
| 2 | 40 | 1044 | 35/81 | 32/68 | 11786 | 11809 | 426 | 64796 | 354 | 127 | 12 | FAIL | wrong corrected > 4, largest component > 40, max outlet > 8, card gate bad > 0 |
| 3 | 40 | 425 | 33/81 | 30/68 | 332 | 351 | 444 | 5005 | 44 | 20 | 10 | FAIL | wrong corrected > 4, largest component > 40, max outlet > 8, card gate bad > 0 |

Selected setting: none

Added pairs under selected setting:

- none

Wrong pairs that appeared under selected setting:

- none

All nine settings were refused. No setting passes the guard, so no anchor setting is wired into the default path.

Anchor-path candidate pairs for hand-reading (default anchor parameters min 2, df cap 20; not wired):

- G6: https://thewest.com.au/business/bulls-n-bears/chariot-eyes-african-lithium-big-league-with-nigerian-nod-c-23348810 (the-west-australian) <-> https://www.theaustralian.com.au/business/stockhead/content/ministerial-approval-has-chariot-on-the-path-to-maiden-lithium-drilling/news-story/145cf5ce980d449463d2a4b4a0168627 (the-australian) verdict=merge
- G7: https://thewest.com.au/sport/basketball/hawks-beat-pathetic-breakers-sweat-on-stars-injury-c-23344235 (the-west-australian) <-> https://www.theage.com.au/sport/basketball/breakers-coach-unloads-on-pathetic-effort-20261228-p61p1d.html (the-age) verdict=merge
- G12: https://thewest.com.au/politics/pro-netanyahu-protesters-in-clashes-with-israeli-police-c-23343473 (the-west-australian) <-> https://www.theguardian.com/world/2026/dec/27/protest-eisenkot-government-israel-violent (guardian-au) verdict=merge
- G18: https://thewest.com.au/sport/wrestling/former-ufc-star-says-he-has-irreversible-brain-damage-c-23338086 (the-west-australian) <-> https://www.adelaidenow.com.au/sport/boxing-mma/ufcicon-suffers-irreversible-brain-damage-and-reveals-illegal-act-to-blame-for-condition/news-story/020dbbeed2a5868e4359ccb7fcc9c89e (advertiser) verdict=merge
- G21: https://thewest.com.au/entertainment/tv/harry-potter-and-the-philosophers-stone-hbo-tv-series-remake-captures-the-magic-of-wizarding-world-c-23338292 (the-west-australian) <-> https://www.theguardian.com/tv-and-radio/2026/dec/25/harry-potter-and-philosophers-stone-hbo-series-review (guardian-au) verdict=merge
- G28: https://thewest.com.au/news/three-in-hospital-and-man-believed-to-be-afl-star-missing-after-boat-capsizes-c-23348098 (the-west-australian) <-> https://www.theguardian.com/australia-news/2026/dec/29/missing-man-boat-capsize-murray-river-torrumbarry-victoria-nsw-border-ntwnfb (guardian-au) verdict=merge
- G44: https://thewest.com.au/politics/federal-politics/newspoll-labor-vote-hits-record-low-25-per-cent-as-anthony-albanese-trails-angus-taylor-as-preferred-pm-c-23344651 (the-west-australian) <-> https://www.theaustralian.com.au/commentary/editorials/so-much-for-labors-political-realignment/news-story/caa34a212031dcd6bce0ea4bc6595860 (the-australian) verdict=merge
- G45: https://thewest.com.au/politics/world-politics/australia-joins-condemnation-of-us-attack-on-cuba-c-23348289 (the-west-australian) <-> https://www.theguardian.com/australia-news/2026/dec/29/donald-trump-cuba-strikes-havana-australia-doesnt-support-albanese-says (guardian-au) verdict=merge
- G51: https://thewest.com.au/business/card-details-stolen-in-major-hack-on-popular-label-c-23340441 (the-west-australian) <-> https://www.smh.com.au/business/companies/customer-card-details-exposed-in-cyberattack-on-popular-fashion-label-20261225-p61ory.html (smh) verdict=merge
- G55: https://thewest.com.au/sport/cricket/clearer-selection-picture-to-emerge-for-boxing-day-test-c-23339925 (the-west-australian) <-> https://www.theguardian.com/sport/2026/dec/25/australia-make-four-changes-for-boxing-day-test-with-pat-cummins-back-as-captain (guardian-au) verdict=merge
- G58: https://thewest.com.au/entertainment/jk-rowling-backs-harry-potter-shows-snape-casting-c-23343139 (the-west-australian) <-> https://www.smh.com.au/culture/tv-and-radio/jk-rowling-loves-the-new-harry-potter-should-fans-and-hbo-be-worried-20261227-p61ow9.html (smh) verdict=merge
- G59: https://thewest.com.au/entertainment/trailer-confirms-sam-neills-posthumous-zelda-role-c-23340427 (the-west-australian) <-> https://www.theguardian.com/games/2026/dec/22/first-trailer-for-the-legend-of-zelda-movie-released (guardian-au) verdict=merge
- G75: https://thewest.com.au/sport/boxing/ex-social-media-star-paul-suffers-another-brutal-defeat-c-23340395 (the-west-australian) <-> https://www.adelaidenow.com.au/sport/boxing-mma/out-cold-jake-paul-v-cedric-doumbe-highlights/video/490f70e9f4a6a4649005a18e6c37117e (advertiser) verdict=merge
- G83: https://thewest.com.au/news/three-in-hospital-and-man-believed-to-be-afl-star-missing-after-boat-capsizes-c-23348098 (the-west-australian) <-> https://www.theguardian.com/australia-news/2026/dec/29/missing-man-boat-capsize-murray-river-torrumbarry-victoria-nsw-border-ntwnfb (guardian-au) verdict=merge
