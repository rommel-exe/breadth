# Stage 2B event engine report (frozen 06:04:36Z fixture)

Snapshot: `2026-12-29T06:04:36Z`, 3033 articles, 1823 legacy stories. Every number below is offline from `fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz`.
The flag stays `legacy`; live cards still use the old engine. Stage 2 is not done; 2C is on hold.

## Gate

Gate passed: **False**. Rule: event2b audit group recall >= 0.95; article purity >= legacy; audit pair precision >= 0.96; multi-outlet cards >= legacy multi-outlet cards on the frozen 06:04:36Z fixture.
Failures: multi-outlet cards 138 < legacy 433, audit group recall 0.186 < 0.95 (legacy 0.9535), article purity 0.7223 < legacy 0.8987.
Numbers: group recall 0.186 (16 / 86), legacy 0.9535 (82 / 86); article purity 0.7223 vs legacy 0.8987; pair precision 0.9724 vs bar 0.96; multi-outlet cards 138 vs legacy 433.

Serving refusal: `collector/event.py require_event2b_gate() called by selected_engine() for event2b and event_2b_preview.render()`. Gate passed read: False. CI runs the refusal test always; the gate check fails only when `BREADTH_EVENT_ENGINE=event2b` and the gate fails, so a `legacy` push reports the gate and does not fail.

## Review 5: ceiling, anchor assignment and fact-level proof

- Ceiling table: `docs/event-2b-ceiling-table.md`. Fully typed groups 40 / 86 (max recall 0.4651); reachable groupable groups 27 / 86 (max recall 0.314); recalled today 16 / 86.

- Anchor assignment before/after on 150 labelled pairs: before merged 115, wrong merged 46 ({"Opinion/analysis": 15, "Stage/update": 24, "Different event": 7}); after merged 92, wrong merged 30 ({"Opinion/analysis": 10, "Stage/update": 16, "Different event": 4}); wrong merges removed 16. Details: `docs/event-2b-anchor-before-after.md`.

- Fact-level proof: cards 2623, outlet rows on cards 3033, agreed facts 86 (with proof 86, without proof 0); cards with an agreed fact 49, with no verbatim sentence 0. Outlets hidden by the proof rule: 0.

## Review 4: root cause, proof, landing table and precision

- Copy subject keys in final cards: 0. Multi-outlet weather/court cards: 0. Rule: weather_event and court_ruling are never groupable; a region-only place/country subject is never groupable.

- Existing sample30 recount (`docs/event-2b-proof-missing-sample30.md`): 28 recovered rows; 26 are exactly the outlet headline, 1 more is a headline sentence, and only 1 is a body/summary sentence (row 28). True recovered after banning headlines: 1 of 30; true proof-missing: 29 of 30.

- Strict proof rule moved to fact level: each agreed fact has one verbatim summary sentence (not the headline) that states subject and action, with its link. Facts without proof: 0; cards with an agreed fact but no sentence: 0; outlets hidden: 0.

- 86-group landing table: `docs/event-2b-audit-landing-table.md`; status counts {"split_across_cards": 70, "recalled_one_card": 16}. Each row shows each expected outlet and the final card it landed on, or no card with reason.

- Typed-record dependency: 46 of 86 audit groups have at least one expected story with no typed record; 7 have none typed; 40 are fully typed. Untyped expected links: 131 / 678; reasons {"action_cue_but_no_typed_subject": 50, "no_action_pattern": 72, "subject_type_rejected": 7, "generic_subject_rejected": 2}. Answer: an untyped article staying single-outlet is safe and correct, but it is not acceptable for shipping while recall is 0.186; the design needs typed coverage or a different typed model, not more cue patches.

- Precision contradiction: the gate pair precision is the wrong shipping metric. It scores only pairs inside engine cards where both links belong to the 120 audit-story links, and it treats all links in an audit cluster as the same event. On main `3c252c6` the gate reported 0.9667 (2234 / 2311). The 150-row pair audit on the same main code merges 126 rows and marks 51 wrong (75 / 126 = 0.5952; Stage/update 24, Opinion/analysis 15, Different event 12), while legacy merges 2 wrong rows. Scope check: 46 of 60 wrong rows present in the fixture are merged by main; only 19 have both links in audit scope, 13 of those are counted true through an audit cluster, only 1 more is counted false. Pair audit is the decision metric; gate pair precision hides false merges outside audit scope and inside clusters.

- Daily fuel pair admitted by the daily-series rule: same outlet `daily-telegraph`, same title `Where to find the cheapest fuel in Parramatta`, 2026-12-28T13:24:08Z and 2026-12-29T11:37:30Z (gap 22.22 hours), empty summaries, different links. It is one recurring daily fuel-price series, not two unrelated stories. It is also not one news event: two days are two time points, and the old story `s_aa642dc4b21f` also holds Hills Shire and Byron Bay links, a separate grouping bug.

## Legacy vs event2b on the same fixture (final shown cards)

| Metric | Legacy | event2b |
|---|---:|---:|
| Cards | 1823 | 2623 |
| Multi-outlet cards | 433 | 138 |
| Complete multi-outlet cards | 433 | 58 |
| Partial multi-outlet cards | 0 | 76 |
| Unmatched multi-outlet cards | 0 | 4 |
| One-fact cards | 65 | 49 |
| Two-fact cards | 29 | 37 |
| Articles on shared cards | 1579 | 538 |
| Audit pair precision | 0.9397 | 0.9724 |
| Audit group recall | 0.9535 | 0.186 |
| Article purity | 0.8987 | 0.7223 |

A complete multi-outlet card holds every outlet of a true multi-outlet story. A partial card overlaps a true story but misses at least one outlet; that is the number to shrink.

## Blind audit score, all 120 stories (final shown cards)

Verdicts: {"split": 65, "over-merged": 5, "pure": 50}. Fault types: {"split": 65, "different_event": 3, "stage": 2}.
Pair precision 0.9724 (953 / 980); group recall 0.186 (16 / 86); article purity 0.7223.
Per-story lines (story, engine card, verdict, fault type): `docs/event-2b-audit-score.md`.

## Complete vs partial multi-outlet cards

| Stage | Multi-outlet | Complete | Partial | Unmatched | Group recall | Pair precision | Purity |
|---|---:|---:|---:|---:|---:|---:|---:|
| Legacy | 433 | 433 | 0 | 0 | 0.9535 | 0.9397 | 0.8987 |
| event2b before full text (no proof filter) | 136 | 55 | 77 | 4 | 0.1628 | 0.9813 | 0.743 |
| event2b with full-text widening (no proof filter) | 138 | 58 | 76 | 4 | 0.186 | 0.9724 | 0.7223 |
| event2b final (proof line required) | 138 | 58 | 76 | 4 | 0.186 | 0.9724 | 0.7223 |

## Full text widening confirm

- Wired fields: `fullText.number`, `fullText.day`, `fullText.places` (place keys extracted from fetched page text using the subject alias table).
- Rule: the pair must already share typed subject type/key and action; a number, a day or a place from either fetched page then confirms the pair when summary fields reject it. Conflicting fetched numbers/days still block.
- Fixture pages fetched: 194 allowed-outlet articles on the split audit stories; stored as extracted fields in `fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json`.
- Before: group recall 0.1628 (14/86), pair precision 0.9813 (1105/1126), article purity 0.743, complete 55, partial 77.
- After: group recall 0.186 (16/86), pair precision 0.9724 (953/980), article purity 0.7223, complete 58, partial 76.
- Split audit stories that come back together: 2. #25 (split -> pure), #37 (split -> pure).
- Other verdict changes: none.
- Remaining split stories by fault class (final rows): {"action_but_no_typed_subject": 16, "no_action_pattern": 28, "different_action": 11, "different_subject_key": 5, "same_record_fields_different_card_grouping": 4, "slot_mismatch_place_target_opponent": 1}. Examples: {"action_but_no_typed_subject": [1, 4, 5, 9, 10, 16, 26, 38, 46, 50, 54, 71, 72, 74, 79, 80], "no_action_pattern": [3, 8, 11, 14, 18, 20, 21, 29, 30, 31, 34, 39, 41, 42, 43, 44, 47, 52, 56, 57, 59, 60, 64, 66, 69, 75, 76, 78], "different_action": [6, 7, 17, 23, 24, 28, 33, 35, 55, 65, 67], "different_subject_key": [12, 22, 49, 62, 86], "same_record_fields_different_card_grouping": [13, 48, 63, 82], "slot_mismatch_place_target_opponent": [27]}.
- Reason per fault class: full text cannot recover a pair with no typed subject/action or a different action/subject key, because the widening rule requires a shared typed subject and action before a fetched field can confirm. News Corp pages are blocked by the allowlist, so only 194 allowed-outlet pages supplied fields.

## Piece type

- Counts: {"straight_news": 2964, "analysis": 12, "opinion": 14, "live_blog": 19, "follow_up": 24}.
- Rule kills 126 opinion/analysis vs straight-news pairs and splits 0 straight-news pairs now.
- Legacy cards mixing opinion/analysis with straight news: 6 cards / 227 cross-piece pairs.
- The 3 straight-news pairs split in review 2 were Boxing Day Test match_result records where `place` captured "Boxing Day" or "MCG Cummins", so place mismatch blocked a direct merge and only a mixed-piece bridge joined them. Fix: sport place slots must resolve to a place/country alias; these 3 pairs now merge directly.

## Audit merge pairs (150 labelled rows)

Row-by-row output: `docs/event-2b-audit-merge-pairs-scored.tsv`; all 67 wrong rows with action and event2b reason code: `docs/event-2b-audit-merge-pairs-wrong.md`; JSON details: `docs/event-2b-audit-merge-pairs-scored.json`.

Sheet snapshot: 2026-12-29T07:32:30Z. Labels: 83 correct of 150 (55.3%).
Legacy verdict agreement: 126 / 150 (merged 63 pairs: 61 correct rows kept, wrong rows left apart 65 of 67); event2b verdict agreement: 99 / 150 (merged 92 pairs: 62 correct rows kept, 21 of 67 wrong rows blocked).
Wrong rows by fault and event2b action: {"Different event": {"blocked": 6, "merged": 4, "split": 3}, "Live blog": {"blocked": 5}, "Opinion/analysis": {"blocked": 7, "merged": 10, "split": 5}, "Stage/update": {"split": 8, "blocked": 3, "merged": 16}}.

## Proof-missing at fact level

- Existing sample30 recount: 28 rows had a recovered proof; 26 identical to the headline, 1 more a headline sentence, 1 body/summary; true proof-missing after headline ban 29 / 30. Details: `docs/event-2b-proof-missing-sample30.md`.

- Agreed facts: 86 total, 86 with a verbatim sentence and link, 0 without proof.
- Cards with an agreed fact: 49; cards with an agreed fact but no verbatim sentence: 0.
- Outlets restored: 3033 outlet rows on 2623 cards; proof rule hides 0 outlet rows and 0 cards. An outlet without its own proof line stays on the card; the fact proof comes from one outlet that states subject and action.

## Known broken chip cards

| Element | Card headline | Reason | Outlets it should have had |
|---|---|---|---:|
| Altona Pier | Horror moment young man killed in ute fall caught on camera (`s_46ebbfdc910b`) | known broken on the 11:04Z snapshot: proof lines exist in two owner groups, but the old headline/first-detail rule rejected the chip; collector subject rule now accepts 2+ outlet groups with proof lines, so the next collect should carry it | 10 |

Restored Round 43 expectations in `tests/round43_agreement_elements.py` and `tests/round43_deployed_render.mjs`: Tony Popovic, Socceroos, Altona Pier, Donald Trump, Havana. The deployed render test now asserts by headline/text rules and chip values, not card ids.

## Part 1 workflow gate proof

Branch proof run `52509406870` on `proof/stale-index-gate`: step 6 `Enforce feed health` failed after the branch workflow forced `docs/data/index.json` updated to `2026-12-20T00:00:00Z`.

## Random 40 legacy multi-outlet cards that event2b splits

Seed 20261229. One line says who is right; audit rows are used when present, otherwise the stated evidence rule.

| # | Headline | Outlets | Legacy card | event2b cards | Who is right |
|---:|---|---|---|---|---|
| 1 | Life in the ’burbs: Your favourite Brisbane suburbs of 2026 | smh, the-age | `s_eebf7bf5e3e2` | ev_a48f4d289f91, ev_fff3cbddaf2a | legacy right: same-owner/syndicated copies of one story |
| 2 | Trump to allow China AI chip export bill to become law | afr, guardian-au, smh, the-age, the-australian, the-west-australian | `s_e6124feefa86` | ev_32d35d6b379c, ev_962ba1145ced, ev_e6c59c74bcb8, ev_e2c88e8a9119, ev_fdb0b1be2764, ev_1f5dcf0c3643, +3 more | legacy right: split headlines share wording (Jaccard 1.00) |
| 3 | Paramedics rush to Fraser Coast boat ramp as man dies from medical episode | advertiser, courier-mail, mercury | `s_4ebab63bc3d4` | ev_c3763e25f83f, ev_6eb61128c423 | legacy right: same-owner/syndicated copies of one story |
| 4 | Why students are deserting this $55,000 university degree | smh, the-age | `s_75440b88ade5` | ev_d36e618375c6, ev_7f26880b0901 | legacy right: same-owner/syndicated copies of one story |
| 5 | The hidden airline rule costing Aussies free flights | courier-mail, herald-sun, mercury | `s_3bf2900d0212` | ev_1584e14c0f65, ev_4139201aad1d, ev_669b4f67aeca | legacy right: same-owner/syndicated copies of one story |
| 6 | Revealed: The $300m deal topping Australia’s biggest farm sales | daily-telegraph, herald-sun, mercury | `s_9eff7213319f` | ev_3c9a1372c00a, ev_262dd7481a2f, ev_40cab1967d98 | legacy right: same-owner/syndicated copies of one story |
| 7 | Elton, Mick, Kylie, Diana: All-star customers in my magical year of not thinking | smh, the-age | `s_3f87e960d24e` | ev_9a910cba9804, ev_b421d68b6918 | legacy right: same-owner/syndicated copies of one story |
| 8 | Tribeca LOYAL takes Sydney to Hobart line honours after River Derwent thriller | afr, guardian-au, mercury, smh, the-age, the-australian, the-west-australian | `s_dd559cb40f03` | ev_4e631c8abc3d, ev_8fb9fc157c7e, ev_23d7c3173e75, ev_74a2ca90aa55, ev_b019eb319eb5, ev_7dbe9eab26b3, +4 more | legacy right: split headlines share wording (Jaccard 1.00) |
| 9 | Hilarious fan tribute to All Blacks superstar | smh, the-age | `s_c14ef14a75d8` | ev_d5b5ce287570, ev_c4b7a428ba2e | legacy right: same-owner/syndicated copies of one story |
| 10 | Hedged eyes back-to-back wins in Christmas Stakes at Sandown | advertiser, daily-telegraph | `s_29384d325493` | ev_e90d537205b4, ev_62bdebec6979 | legacy right: same-owner/syndicated copies of one story |
| 11 | Hawks beat 'pathetic' Breakers, sweat on star's injury | the-age, the-west-australian | `s_f8dbd001b5df` | ev_248ac9e1bf6a, ev_f671525b5a7b | legacy right: audit marks legacy card pure; event2b split a true group |
| 12 | Free Transperth travel announced for New Year’s Eve revellers | smh, the-age | `s_0bd4c2f9942d` | ev_732d17a2e928, ev_baccbad53b53 | legacy right: same-owner/syndicated copies of one story |
| 13 | Big Bash League: Finn Allen half century leads Melbourne Stars to drought-breaking win over Perth Scorchers | the-australian, the-west-australian | `s_b49e7a01c1e5` | ev_9d6b69412211, ev_e1d376d49349 | event2b right: split headlines describe different events |
| 14 | Nurse sues hospital for $900k over patient ‘bear hug’ | advertiser, courier-mail, daily-telegraph, herald-sun, mercury | `s_a427d42b1fcd` | ev_fdd593cf1055, ev_eaf7cfc67467, ev_f55ba0f055e0, ev_636baf166d42, ev_19f83eb8fa35 | legacy right: same-owner/syndicated copies of one story |
| 15 | Morrow: Bad guys don’t play by the rules, so spare me your ‘international law’ | daily-telegraph, herald-sun, mercury | `s_36f1085394db` | ev_12399030b12c, ev_8ec5b692227c, ev_1c8fc4a8e353 | legacy right: same-owner/syndicated copies of one story |
| 16 | I spent half my year in Europe, half in Australia. Choosing between the two is easy | smh, the-age | `s_c631321d8b86` | ev_ac73c3d2902e, ev_25ba3ee1e501 | legacy right: same-owner/syndicated copies of one story |
| 17 | Police find suspected remains in freezer | courier-mail, daily-telegraph | `s_17e816cb167d` | ev_08fc3a7fb0e1, ev_ad106f82f6f6 | legacy right: same-owner/syndicated copies of one story |
| 18 | Aussies set to spend big in Boxing Day blitz | courier-mail, the-west-australian | `s_eaec47d61848` | ev_22d010eb8ac6, ev_312639bb15cb | event2b right: split headlines describe different events |
| 19 | The best places to watch Sydney’s NYE fireworks | smh, the-age, the-west-australian | `s_1cfc6407f89b` | ev_57ef773c6a42, ev_5d6e7506f908, ev_89219db27aed | legacy right: split headlines share wording (Jaccard 1.00) |
| 20 | Gold Coast locals ditch NYE hangovers for 27km LSKD Broadbeach run on January 1 | herald-sun, mercury | `s_d4cef9d2d6f7` | ev_1e10852cb1a0, ev_75d8dfe12a15 | legacy right: same-owner/syndicated copies of one story |
| 21 | Family taken to hospital after car runs over tent at Riverland campsite | advertiser, herald-sun | `s_78073bcfb517` | ev_b5f7849b2061, ev_ccd8432957d1, ev_2ec52bbca891 | legacy right: same-owner/syndicated copies of one story |
| 22 | How the property market changed in 2026 in a way nobody expected | smh, the-age | `s_f9e8f64c11b5` | ev_f29b7473fd65, ev_dc4fda2eae5e | legacy right: same-owner/syndicated copies of one story |
| 23 | Chopper winches stranded couple to safety after jet ski sinks off NT island | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-west-australian | `s_9bf4873feb7e` | ev_496c91bcec7f, ev_e85682fa4ec4, ev_0324d36d455a, ev_0305af2e2cd6, ev_6a521a50f06e, ev_bad86d1d3f8f, +1 more | legacy right: split headlines share wording (Jaccard 1.00) |
| 24 | Jake Paul’s boxing career at a crossroads after brutal knockout by Cédric Doumbé | advertiser, guardian-au, the-west-australian | `s_3872db8bec68` | ev_cf491b51d4a5, ev_906f6c30effd, ev_b12e1e004c54, ev_2407d3a7c6ba | legacy right: audit marks legacy card pure; event2b split a true group |
| 25 | World news live: Chilling footage shows what Iran is building | courier-mail, mercury | `s_ea9c6def5e99` | ev_0f11fba15f73, ev_8aa6040a4504 | legacy right: same-owner/syndicated copies of one story |
| 26 | Aussie households face tough 2027 as economists delay interest rate cut predictions | herald-sun, mercury | `s_79d982e3e280` | ev_a1447a31adf9, ev_fec5105a8d80 | legacy right: same-owner/syndicated copies of one story |
| 27 | Holiday horror as family run over by Jeep | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian, the-west-australian | `s_8d458bae0d8e` | ev_a88a241d7441, ev_72e7e15a0b72, ev_dba76db4a7ea, ev_e9f4e615baf1, ev_e7723a7362f4, ev_8041b6840229 | legacy right: audit marks legacy card pure; event2b split a true group |
| 28 | Father dies after being hit by rubbish truck on Christmas Eve | herald-sun, smh, the-age | `s_5e158844732e` | ev_b817b2d69098, ev_196cfa2d2753 | legacy right: split headlines share wording (Jaccard 1.00) |
| 29 | Qantas launches first non-stop Las Vegas flight from Australia | guardian-au, smh, the-age | `s_b80f76399bdb` | ev_c9e5af2d2bb4, ev_b4276cd596d3 | event2b right: audit marks legacy outlet row wrong (guardian-au) |
| 30 | ‘I’m really proud of it’: Australia’s most popular homes of 2026 | smh, the-age | `s_c4bc5a218629` | ev_513f3620c450, ev_f514caed7657 | legacy right: same-owner/syndicated copies of one story |
| 31 | Why Sydney’s New Year’s Eve fireworks promise to be the most spectacular yet | smh, the-age | `s_213d122fb071` | ev_988cf2af2431, ev_fe61af9880d9 | legacy right: same-owner/syndicated copies of one story |
| 32 | The 10 moments that defined WA in 2026 | smh, the-age | `s_df15cf503345` | ev_38a39fb1accd, ev_684df3e5a7f6 | legacy right: same-owner/syndicated copies of one story |
| 33 | New large cars and four-wheel-drives on the way in 2027 | advertiser, the-australian | `s_725d5de6249c` | ev_146448dbb2a5, ev_d6f821b4d488 | legacy right: same-owner/syndicated copies of one story |
| 34 | US launches strikes on Cuba in a major escalation | afr, courier-mail, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-australian, the-west-australian | `s_d1176784c2f5` | ev_e1f347082f1f, ev_2f2244c80b35, ev_8e1ea934fed3, ev_e60106086803, ev_c2f5a2de0106, ev_c9565ae5e930 | legacy right: audit marks legacy card pure; event2b split a true group |
| 35 | EgyptAir wants to fly to Australia. The airline’s not as bad as its reputation | smh, the-age | `s_993d6fab5d3f` | ev_893302b58afb, ev_cae32b0bf775 | legacy right: same-owner/syndicated copies of one story |
| 36 | Magnetic Island pair revive historic Santa tradition after record festive cruiser run | courier-mail, herald-sun, mercury | `s_80116d3d2695` | ev_e91cc7aab0f1, ev_68be7b1df0b7, ev_dedd2e2ad1e4 | legacy right: same-owner/syndicated copies of one story |
| 37 | Don’t wear yellow or shiny jewellery: Expert advice for avoiding shark attacks this summer | daily-telegraph, herald-sun, the-west-australian | `s_b3f0d7b7d193` | ev_8431dabc1efe, ev_e5f2ee8db620, ev_220e58caed5b | legacy right: split headlines share wording (Jaccard 1.00) |
| 38 | 'Seconds' between supermaxi rivals on final stretch | smh, the-age | `s_978ddf443533` | ev_7478523be6cb, ev_f3a5d1d74285 | legacy right: same-owner/syndicated copies of one story |
| 39 | Victorian Coalition fury as One Nation joins with Greens and Labor to thwart bid to rush new bail laws | afr, guardian-au, herald-sun, the-australian | `s_1b436cd0771b` | ev_c477b94e10ec, ev_3a2cd08f0f95, ev_77d0b8bb6b83, ev_ba33fafd38e5, ev_2067d60fb79f | legacy right: audit marks legacy card pure; event2b split a true group |
| 40 | Take a superhero movie. Add a Jumanji. That’s the winning offering this Boxing Day in cinemas | smh, the-age | `s_bc6f7823d75d` | ev_c5d057e9a4e3, ev_70212bddbe25 | legacy right: same-owner/syndicated copies of one story |
