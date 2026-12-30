# Review 25 — wrong-pair recount

## File diff check: `git diff 52d0926..b4a016b --stat`

Changed files:

- `collector/event.py`
- `collector/place_hierarchy.py`
- `docs/event-2b-merge-audit.json`
- `docs/event-2b-review10-audit.json`
- `docs/event-2b-review10-cards.json`
- `docs/event-2b-review10-groups.json`
- `docs/event-2b-review11-groups.md`
- `docs/review25-place-fallback.md`
- `tests/review25_place_fallback.py`
- `tools/event2b_review10_checker.py`
- `tools/split_mixed_cards.py`

No truth, label or expected-pair file changed. `docs/event-2b-pair-truth.json` is unchanged.

## 24 baseline verify-wrong pairs (`52d0926`)

```text
('https://thewest.com.au/news/court-justice/kevin-caton-ex-afl-star-accused-of-one-punch-attack-outside-perths-si-paradiso-that-left-man-in-induced-coma-c-23348556', 'https://www.smh.com.au/national/western-australia/ex-afl-player-and-anti-violence-advocate-charged-over-alleged-one-punch-attack-20261229-p61p8c.html')
('https://thewest.com.au/news/court-justice/kevin-caton-ex-afl-star-accused-of-one-punch-attack-outside-perths-si-paradiso-that-left-man-in-induced-coma-c-23348556', 'https://www.theage.com.au/national/western-australia/ex-afl-player-and-anti-violence-advocate-charged-over-alleged-one-punch-attack-20261229-p61p8c.html')
('https://thewest.com.au/news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan-c-23343789', 'https://www.heraldsun.com.au/news/breaking-news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan/news-story/52b2606b2c4b1d43b534227851f7fa14')
('https://thewest.com.au/news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan-c-23343789', 'https://www.themercury.com.au/news/breaking-news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan/news-story/52b2606b2c4b1d43b534227851f7fa14')
('https://thewest.com.au/news/nsw/cooma-nsw-murder-charge-laid-after-elderly-mans-body-found-in-chest-freezer-c-23348106', 'https://www.theguardian.com/australia-news/2026/dec/29/cooma-man-charged-murder-body-found-freezer-nsw-police-say-ntwnfb')
('https://thewest.com.au/sport/afl/afl-star-jarman-impey-death-hawthorn-draftee-mathew-walker-injured-in-fatal-boat-accident-days-before-wedding-c-23348953', 'https://www.adelaidenow.com.au/news/south-australia/afl-community-rallies-as-hawthorn-star-former-power-player-jarman-impey-goes-missing-on-murray-river/news-story/68ce7c92e2a1b41c3522bc2b90255437')
('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://thewest.com.au/sport/hawthorn-hawks/jarman-impey-police-reportedly-pull-afl-stars-body-from-murray-river-in-tragic-end-to-search--c-23348635')
('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://www.smh.com.au/national/victoria/grave-fears-for-man-missing-after-boat-crash-on-murray-river-20261229-p61p3m.html')
('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://www.theage.com.au/national/victoria/grave-fears-for-man-missing-after-boat-crash-on-murray-river-20261229-p61p3m.html')
('https://thewest.com.au/sport/cricket/todd-murphy-to-become-australias-fourth-spinner-in-as-many-tests-against-new-zealand-on-boxing-day--c-23340489', 'https://www.theguardian.com/sport/2026/dec/25/australia-make-four-changes-for-boxing-day-test-with-pat-cummins-back-as-captain')
('https://thewest.com.au/sport/hawthorn-hawks/jarman-impey-afl-stars-emotional-interview-about-dads-death-resurfaces-after-murray-river-boat-accident-c-23349739', 'https://www.dailytelegraph.com.au/sport/afl/three-in-hospital-and-man-believed-to-be-afl-star-missing-after-boat-capsizes/news-story/dfb740d51e00e97bbf66cd05eac9fcfa')
('https://www.adelaidenow.com.au/sport/football/tony-popovic-departs-from-socceroos-top-job/video/b9ce78a3a02916545a6cbaebf14344f2', 'https://www.couriermail.com.au/sport/football/tony-popovic-set-to-depart-socceroos-head-coach-role-after-two-years-in-charge/news-story/4b2fa2a22692dd666d2b4ed3e80ffea3')
('https://www.adelaidenow.com.au/sport/football/tony-popovic-departs-from-socceroos-top-job/video/b9ce78a3a02916545a6cbaebf14344f2', 'https://www.dailytelegraph.com.au/sport/football/tony-popovic-set-to-depart-socceroos-head-coach-role-after-two-years-in-charge/news-story/4b2fa2a22692dd666d2b4ed3e80ffea3')
('https://www.adelaidenow.com.au/sport/football/tony-popovic-departs-from-socceroos-top-job/video/b9ce78a3a02916545a6cbaebf14344f2', 'https://www.themercury.com.au/sport/football/tony-popovic-set-to-depart-socceroos-head-coach-role-after-two-years-in-charge/news-story/4b2fa2a22692dd666d2b4ed3e80ffea3')
('https://www.afr.com/politics/federal/boxing-day-sales-australia-v-new-zealand-cricket-test-at-the-mcg-and-the-sydney-to-hobart-starts-after-wild-weather-20261226-p61ot5', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')
('https://www.couriermail.com.au/sport/cricket/aiden-markram-faces-sanction-after-thrown-bat-hits-england-fan-in-centurion-crowd/news-story/a2a14d61b80133cb248953db83f2d3c9', 'https://www.theguardian.com/sport/2026/dec/27/south-africa-apologise-aiden-markram-bat-hits-england-fan-second-test-day-two-cricket')
('https://www.dailytelegraph.com.au/newslocal/thesouthcoastnews/cloudy-in-the-head-cooma-freezer-murder-accused-sent-for-mental-health-assessment/news-story/8cca53677415061fe082e99ed0377761', 'https://www.theguardian.com/australia-news/2026/dec/29/cooma-man-charged-murder-body-found-freezer-nsw-police-say-ntwnfb')
('https://www.dailytelegraph.com.au/newslocal/thesouthcoastnews/hospital-arrest-after-remains-of-elderly-man-found-in-cooma-home/news-story/25f3a0f074961ad7d0ec960f9135af1d', 'https://www.theguardian.com/australia-news/2026/dec/29/cooma-man-charged-murder-body-found-freezer-nsw-police-say-ntwnfb')
('https://www.smh.com.au/politics/federal/credit-card-details-leaked-in-electrolux-hack-bunnings-buyers-warned-20261227-p61oxu.html', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')
('https://www.theage.com.au/politics/federal/credit-card-details-leaked-in-electrolux-hack-bunnings-buyers-warned-20261227-p61oxu.html', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')
('https://www.theaustralian.com.au/breaking-news/aiden-markram-faces-sanction-after-thrown-bat-hits-england-fan-in-centurion-crowd/news-story/a2a14d61b80133cb248953db83f2d3c9', 'https://www.theguardian.com/sport/2026/dec/27/south-africa-apologise-aiden-markram-bat-hits-england-fan-second-test-day-two-cricket')
('https://www.theaustralian.com.au/nation/bunnings-warns-online-shoppers-data-breach-could-be-worse-than-first-thought/news-story/bc8d6230a3c80179ee3d0ac769cb3eb1', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')
('https://www.theaustralian.com.au/news/bunnings-warns-online-shoppers-data-breach-could-be-worse-than-first-thought/news-story/bc8d6230a3c80179ee3d0ac769cb3eb1', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')
('https://www.theaustralian.com.au/news/hundreds-mourn-hezbollah-commander-killed-in-israeli-strike/video/1fd94c055b3a9bbd5a4a3172d046ad15', 'https://www.theaustralian.com.au/news/israel-military-denies-strikes-that-caused-large-fire-near-beirut/video/8e68f607b63270e2fc40a9ac364099b6')
```

## 14 current verify-wrong pairs (`b4a016b`)

```text
('https://thewest.com.au/news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan-c-23343789', 'https://www.heraldsun.com.au/news/breaking-news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan/news-story/52b2606b2c4b1d43b534227851f7fa14')
('https://thewest.com.au/news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan-c-23343789', 'https://www.themercury.com.au/news/breaking-news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan/news-story/52b2606b2c4b1d43b534227851f7fa14')
('https://thewest.com.au/sport/afl/afl-star-jarman-impey-death-hawthorn-draftee-mathew-walker-injured-in-fatal-boat-accident-days-before-wedding-c-23348953', 'https://www.adelaidenow.com.au/news/south-australia/afl-community-rallies-as-hawthorn-star-former-power-player-jarman-impey-goes-missing-on-murray-river/news-story/68ce7c92e2a1b41c3522bc2b90255437')
('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://thewest.com.au/sport/hawthorn-hawks/jarman-impey-police-reportedly-pull-afl-stars-body-from-murray-river-in-tragic-end-to-search--c-23348635')
('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://www.smh.com.au/national/victoria/grave-fears-for-man-missing-after-boat-crash-on-murray-river-20261229-p61p3m.html')
('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://www.theage.com.au/national/victoria/grave-fears-for-man-missing-after-boat-crash-on-murray-river-20261229-p61p3m.html')
('https://thewest.com.au/sport/hawthorn-hawks/jarman-impey-afl-stars-emotional-interview-about-dads-death-resurfaces-after-murray-river-boat-accident-c-23349739', 'https://www.dailytelegraph.com.au/sport/afl/three-in-hospital-and-man-believed-to-be-afl-star-missing-after-boat-capsizes/news-story/dfb740d51e00e97bbf66cd05eac9fcfa')
('https://www.afr.com/politics/federal/boxing-day-sales-australia-v-new-zealand-cricket-test-at-the-mcg-and-the-sydney-to-hobart-starts-after-wild-weather-20261226-p61ot5', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')
('https://www.couriermail.com.au/sport/cricket/aiden-markram-faces-sanction-after-thrown-bat-hits-england-fan-in-centurion-crowd/news-story/a2a14d61b80133cb248953db83f2d3c9', 'https://www.theguardian.com/sport/2026/dec/27/south-africa-apologise-aiden-markram-bat-hits-england-fan-second-test-day-two-cricket')
('https://www.smh.com.au/politics/federal/credit-card-details-leaked-in-electrolux-hack-bunnings-buyers-warned-20261227-p61oxu.html', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')
('https://www.theage.com.au/politics/federal/credit-card-details-leaked-in-electrolux-hack-bunnings-buyers-warned-20261227-p61oxu.html', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')
('https://www.theaustralian.com.au/breaking-news/aiden-markram-faces-sanction-after-thrown-bat-hits-england-fan-in-centurion-crowd/news-story/a2a14d61b80133cb248953db83f2d3c9', 'https://www.theguardian.com/sport/2026/dec/27/south-africa-apologise-aiden-markram-bat-hits-england-fan-second-test-day-two-cricket')
('https://www.theaustralian.com.au/nation/bunnings-warns-online-shoppers-data-breach-could-be-worse-than-first-thought/news-story/bc8d6230a3c80179ee3d0ac769cb3eb1', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')
('https://www.theaustralian.com.au/news/bunnings-warns-online-shoppers-data-breach-could-be-worse-than-first-thought/news-story/bc8d6230a3c80179ee3d0ac769cb3eb1', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')
```

## The 10 pairs no longer in the verify-wrong list

1. `('https://thewest.com.au/sport/cricket/todd-murphy-to-become-australias-fourth-spinner-in-as-many-tests-against-new-zealand-on-boxing-day--c-23340489', 'https://www.theguardian.com/sport/2026/dec/25/australia-make-four-changes-for-boxing-day-test-with-pat-cummins-back-as-captain')`
   - A: Australia make four changes for Boxing Day Test, with Pat Cummins back as captain
   - B: Todd Murphy to become Australia’s fourth spinner in as many Tests against New Zealand on Boxing Day
   - Baseline note: Wrong: named place differs (australia vs new zealand).
   - Current status: not merged
   - Rule change: stopped merging: place_conflict veto (Australia vs New Zealand neither contains the other)
2. `('https://www.theaustralian.com.au/news/hundreds-mourn-hezbollah-commander-killed-in-israeli-strike/video/1fd94c055b3a9bbd5a4a3172d046ad15', 'https://www.theaustralian.com.au/news/israel-military-denies-strikes-that-caused-large-fire-near-beirut/video/8e68f607b63270e2fc40a9ac364099b6')`
   - A: Hundreds mourn Hezbollah commander killed in Israeli strike
   - B: Israel military denies strikes that caused large fire near Beirut
   - Baseline note: Wrong: named place differs (israel vs beirut).
   - Current status: not merged
   - Rule change: stopped merging: place_conflict veto (Israel vs Beirut neither contains the other)
3. `('https://www.adelaidenow.com.au/sport/football/tony-popovic-departs-from-socceroos-top-job/video/b9ce78a3a02916545a6cbaebf14344f2', 'https://www.couriermail.com.au/sport/football/tony-popovic-set-to-depart-socceroos-head-coach-role-after-two-years-in-charge/news-story/4b2fa2a22692dd666d2b4ed3e80ffea3')`
   - A: Tony Popovic departs as Socceroos head coach role after two years in charge
   - B: Tony Popovic departs from Socceroos top job
   - Baseline note: Wrong: named place differs (round vs socceroos).
   - Current status: unlabelled
   - Rule change: still merged, now unlabelled: checker ignores unknown/non-hierarchy "round" and "socceroos" as places
4. `('https://www.adelaidenow.com.au/sport/football/tony-popovic-departs-from-socceroos-top-job/video/b9ce78a3a02916545a6cbaebf14344f2', 'https://www.dailytelegraph.com.au/sport/football/tony-popovic-set-to-depart-socceroos-head-coach-role-after-two-years-in-charge/news-story/4b2fa2a22692dd666d2b4ed3e80ffea3')`
   - A: Tony Popovic departs as Socceroos head coach role after two years in charge
   - B: Tony Popovic departs from Socceroos top job
   - Baseline note: Wrong: named place differs (round vs socceroos).
   - Current status: unlabelled
   - Rule change: still merged, now unlabelled: checker ignores unknown/non-hierarchy "round" and "socceroos" as places
5. `('https://www.adelaidenow.com.au/sport/football/tony-popovic-departs-from-socceroos-top-job/video/b9ce78a3a02916545a6cbaebf14344f2', 'https://www.themercury.com.au/sport/football/tony-popovic-set-to-depart-socceroos-head-coach-role-after-two-years-in-charge/news-story/4b2fa2a22692dd666d2b4ed3e80ffea3')`
   - A: Tony Popovic departs as Socceroos head coach role after two years in charge
   - B: Tony Popovic departs from Socceroos top job
   - Baseline note: Wrong: named place differs (round vs socceroos).
   - Current status: unlabelled
   - Rule change: still merged, now unlabelled: checker ignores unknown/non-hierarchy "round" and "socceroos" as places
6. `('https://www.dailytelegraph.com.au/newslocal/thesouthcoastnews/hospital-arrest-after-remains-of-elderly-man-found-in-cooma-home/news-story/25f3a0f074961ad7d0ec960f9135af1d', 'https://www.theguardian.com/australia-news/2026/dec/29/cooma-man-charged-murder-body-found-freezer-nsw-police-say-ntwnfb')`
   - A: Hospital arrest after remains of elderly man found in Cooma home
   - B: Man charged with murder after body found in freezer in NSW Snowy Mountains
   - Baseline note: Wrong: named place differs (cooma vs new south wales,nsw snowy mountains).
   - Current status: unlabelled
   - Rule change: still merged, now unlabelled: hierarchy resolves Cooma inside New South Wales/Snowy Mountains
7. `('https://www.dailytelegraph.com.au/newslocal/thesouthcoastnews/cloudy-in-the-head-cooma-freezer-murder-accused-sent-for-mental-health-assessment/news-story/8cca53677415061fe082e99ed0377761', 'https://www.theguardian.com/australia-news/2026/dec/29/cooma-man-charged-murder-body-found-freezer-nsw-police-say-ntwnfb')`
   - A: ‘Cloudy in the head’: Cooma freezer murder accused sent for mental health assessment
   - B: Man charged with murder after body found in freezer in NSW Snowy Mountains
   - Baseline note: Wrong: named place differs (cooma vs new south wales,nsw snowy mountains).
   - Current status: correct
   - Rule change: still merged, now correct: hierarchy resolves Cooma inside New South Wales/Snowy Mountains
8. `('https://thewest.com.au/news/nsw/cooma-nsw-murder-charge-laid-after-elderly-mans-body-found-in-chest-freezer-c-23348106', 'https://www.theguardian.com/australia-news/2026/dec/29/cooma-man-charged-murder-body-found-freezer-nsw-police-say-ntwnfb')`
   - A: Cooma, NSW: Murder charge laid after elderly man’s body found in chest freezer
   - B: Man charged with murder after body found in freezer in NSW Snowy Mountains
   - Baseline note: Wrong: named place differs (cooma vs new south wales,nsw snowy mountains).
   - Current status: correct
   - Rule change: still merged, now correct: hierarchy resolves Cooma inside New South Wales/Snowy Mountains
9. `('https://thewest.com.au/news/court-justice/kevin-caton-ex-afl-star-accused-of-one-punch-attack-outside-perths-si-paradiso-that-left-man-in-induced-coma-c-23348556', 'https://www.smh.com.au/national/western-australia/ex-afl-player-and-anti-violence-advocate-charged-over-alleged-one-punch-attack-20261229-p61p8c.html')`
   - A: Ex-AFL player and anti-violence advocate charged over alleged one-punch attack
   - B: Kevin Caton: Ex-AFL star accused of one-punch attack outside Perth’s Si Paradiso that left man in induced coma
   - Baseline note: Wrong: named place differs (crown casino vs perth).
   - Current status: unlabelled
   - Rule change: still merged, now unlabelled: hierarchy maps Crown Casino to Perth
10. `('https://thewest.com.au/news/court-justice/kevin-caton-ex-afl-star-accused-of-one-punch-attack-outside-perths-si-paradiso-that-left-man-in-induced-coma-c-23348556', 'https://www.theage.com.au/national/western-australia/ex-afl-player-and-anti-violence-advocate-charged-over-alleged-one-punch-attack-20261229-p61p8c.html')`
   - A: Ex-AFL player and anti-violence advocate charged over alleged one-punch attack
   - B: Kevin Caton: Ex-AFL star accused of one-punch attack outside Perth’s Si Paradiso that left man in induced coma
   - Baseline note: Wrong: named place differs (crown casino vs perth).
   - Current status: unlabelled
   - Rule change: still merged, now unlabelled: hierarchy maps Crown Casino to Perth

None of these 10 is a genuinely different-event pair that still merged and was wrongly counted correct. Two stopped merging by `place_conflict`; eight still merge as the same event and stopped being counted wrong because the hierarchy resolved containment or the checker ignored non-place tokens. The 24-to-14 verify drop is therefore not hiding 10 extra wrong merges. The 14 verify number still contains 10 pairs that the fixed truth file labels `correct`; the fresh recount below applies the fixed truth labels.

## Fresh recount

Script: `tools/review25_wrongpair_recount.py`

Reads `docs/event-2b-pair-truth.json` and `docs/event-2b-review10-audit.json`. Truth overrides the checker where a row exists; a pair with no truth row keeps the verify verdict; only merged pairs in verify output are counted.

```text
wrong_pairs_raw=14 wrong_pairs_corrected=4 verify_wrong_not_in_truth=4 merged_pairs=1898
```

The corrected count is **4** wrong merged pairs, not 14. The 10 current verify-wrong pairs that truth says correct are false positives from the independent checker action labels; the 4 remaining verify-wrong pairs have no truth row and stay wrong under this recount. Baseline corrected count under the same script is 8 (1 truth-wrong merged pair plus 7 verify-wrong pairs absent from truth).


## Update: four uncovered pairs labelled, counter moved into verify

The four verify-wrong pairs without a truth row were hand-labelled `same_event` from their headlines and visible article text: two Aiden Markram thrown-bat reports and two Jarman Impey Murray River boat-crash reports. They now have `correct` truth rows (rows 1822-1825). The truth-first counter now lives in `tools/event2b_review10_verify.py`; this recount script imports the same function. At the current head verify prints `wrong_pairs_raw=10 wrong_pairs_corrected=0` (the 10 remaining raw checker-wrong pairs are truth-labelled `correct`). The historical baseline at `e199817` with its old truth file was `wrong_pairs_raw=14 wrong_pairs_corrected=4`.

## Freeze update

The measurement truth is now frozen at `docs/event-2b-pair-truth-frozen-2026-12-31.json` (sha256 `05e037893163a8623c45c992d35e0e45561c83c1509dd6dfa8f99329b14e1264`). The verify tool defaults to it and accepts `--truth`; the recount wrapper imports the same counter. The four later rows are advice only in `docs/review25-new-labels.json`. Frozen current-head count is 4; live-label count is 0.
