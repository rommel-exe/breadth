# Stage 2B event engine report (frozen 06:04:36Z fixture)

Snapshot: `2026-12-29T06:04:36Z`, 3033 articles, 1823 legacy stories. Every number below is offline from `fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz`.
The flag stays `legacy`; live cards still use the old engine. Stage 2 is not done; 2C is on hold.

## Gate

Gate passed: **False**. Rule: event2b real-news audit group recall >= 0.95 (all 86 groups minus non-news listing/weather pages); article purity >= legacy; audit pair precision >= 0.96; multi-outlet cards >= legacy multi-outlet cards on the frozen 06:04:36Z fixture.
Failures: multi-outlet cards 148 < legacy 433, real-news audit group recall 0.2619 (22 / 84) < 0.95 (legacy 0.9535), article purity 0.7542 < legacy 0.8987, audit pair precision 0.8871 < 0.96.
Numbers: group recall 0.2558 (22 / 86), legacy 0.9535 (82 / 86); article purity 0.7542 vs legacy 0.8987; pair precision 0.8871 vs bar 0.96; multi-outlet cards 148 vs legacy 433.

Serving refusal: `collector/event.py require_event2b_gate() called by selected_engine() for event2b and event_2b_preview.render()`. Gate passed read: False. CI runs the refusal test always; the gate check fails only when `BREADTH_EVENT_ENGINE=event2b` and the gate fails, so a `legacy` push reports the gate and does not fail.

## Review 5: ceiling, anchor assignment and fact-level proof

- Ceiling table: `docs/event-2b-ceiling-table.md`. Fully typed groups 50 / 86 (max recall 0.5814); reachable groupable groups 41 / 86 (max recall 0.4767); recalled today 22 / 86.

- Anchor assignment before/after on 150 labelled pairs: before merged 30, wrong merged 0 ({}); after merged 30, wrong merged 0 ({}); wrong merges removed 0. Details: `docs/event-2b-anchor-before-after.md`.

- Fact-level proof: cards 2572, outlet rows on cards 3033, agreed facts 100 (with proof 100, without proof 0); cards with an agreed fact 58, with no verbatim sentence 0. Outlets hidden by the proof rule: 0.

## Review 4: root cause, proof, landing table and precision

- Copy subject keys in final cards: 0. Multi-outlet weather/court cards: 0. Rule: weather_event and court_ruling are never groupable; a region-only place/country subject is never groupable.

- Existing sample30 recount (`docs/event-2b-proof-missing-sample30.md`): 28 recovered rows; 26 are exactly the outlet headline, 1 more is a headline sentence, and only 1 is a body/summary sentence (row 28). True recovered after banning headlines: 1 of 30; true proof-missing: 29 of 30.

- Strict proof rule moved to fact level: each agreed fact has one verbatim summary sentence (not the headline) that states subject and action, with its link. Facts without proof: 0; cards with an agreed fact but no sentence: 0; outlets hidden: 0.

- 86-group landing table: `docs/event-2b-audit-landing-table.md`; status counts {"split_across_cards": 64, "recalled_one_card": 22}. Each row shows each expected outlet and the final card it landed on, or no card with reason.

- Typed-record dependency: 36 of 86 audit groups have at least one expected story with no typed record; 7 have none typed; 50 are fully typed. Untyped expected links: 117 / 678; reasons {"action_cue_but_no_typed_subject": 46, "no_action_pattern": 62, "subject_type_rejected": 7, "generic_subject_rejected": 2}. Answer: an untyped article staying single-outlet is safe and correct, but it is not acceptable for shipping while recall is 0.2558; the design needs typed coverage or a different typed model, not more cue patches.

- Precision contradiction: the gate pair precision is the wrong shipping metric. It scores only pairs inside engine cards where both links belong to the 120 audit-story links, and it treats all links in an audit cluster as the same event. On main `3c252c6` the gate reported 0.9667 (2234 / 2311). The 150-row pair audit on the same main code merges 126 rows and marks 51 wrong (75 / 126 = 0.5952; Stage/update 24, Opinion/analysis 15, Different event 12), while legacy merges 2 wrong rows. Scope check: 46 of 60 wrong rows present in the fixture are merged by main; only 19 have both links in audit scope, 13 of those are counted true through an audit cluster, only 1 more is counted false. Pair audit is the decision metric; gate pair precision hides false merges outside audit scope and inside clusters.

- Daily fuel pair admitted by the daily-series rule: same outlet `daily-telegraph`, same title `Where to find the cheapest fuel in Parramatta`, 2026-12-28T13:24:08Z and 2026-12-29T11:37:30Z (gap 22.22 hours), empty summaries, different links. It is one recurring daily fuel-price series, not two unrelated stories. It is also not one news event: two days are two time points, and the old story `s_aa642dc4b21f` also holds Hills Shire and Byron Bay links, a separate grouping bug.

## Legacy vs event2b on the same fixture (final shown cards)

| Metric | Legacy | event2b |
|---|---:|---:|
| Cards | 1823 | 2572 |
| Multi-outlet cards | 433 | 148 |
| Complete multi-outlet cards | 433 | 71 |
| Partial multi-outlet cards | 0 | 70 |
| Unmatched multi-outlet cards | 0 | 7 |
| One-fact cards | 65 | 58 |
| Two-fact cards | 29 | 42 |
| Articles on shared cards | 1579 | 581 |
| Audit pair precision | 0.9397 | 0.8871 |
| Audit group recall | 0.9535 | 0.2558 |
| Article purity | 0.8987 | 0.7542 |

A complete multi-outlet card holds every outlet of a true multi-outlet story. A partial card overlaps a true story but misses at least one outlet; that is the number to shrink.

## Blind audit score, all 120 stories (final shown cards)

Verdicts: {"split": 58, "over-merged": 13, "pure": 49}. Fault types: {"split": 58, "stage": 5, "different_event": 8}.
Pair precision 0.8871 (338 / 381); group recall 0.2558 (22 / 86); article purity 0.7542.
Per-story lines (story, engine card, verdict, fault type): `docs/event-2b-audit-score.md`.

## Complete vs partial multi-outlet cards

| Stage | Multi-outlet | Complete | Partial | Unmatched | Group recall | Pair precision | Purity |
|---|---:|---:|---:|---:|---:|---:|---:|
| Legacy | 433 | 433 | 0 | 0 | 0.9535 | 0.9397 | 0.8987 |
| event2b before full text (no proof filter) | 138 | 73 | 57 | 8 | 0.2674 | 0.908 | 0.7861 |
| event2b with full-text widening (no proof filter) | 148 | 71 | 70 | 7 | 0.2558 | 0.8871 | 0.7542 |
| event2b final (proof line required) | 148 | 71 | 70 | 7 | 0.2558 | 0.8871 | 0.7542 |

## Full text widening confirm

- Wired fields: `fullText.number`, `fullText.day`, `fullText.places` (place keys extracted from fetched page text using the subject alias table).
- Rule: the pair must already share typed subject type/key and action; a number, a day or a place from either fetched page then confirms the pair when summary fields reject it. Conflicting fetched numbers/days still block.
- Fixture pages fetched: 194 allowed-outlet articles on the split audit stories; stored as extracted fields in `fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json`.
- Before: group recall 0.2674 (23/86), pair precision 0.908 (365/402), article purity 0.7861, complete 73, partial 57.
- After: group recall 0.2558 (22/86), pair precision 0.8871 (338/381), article purity 0.7542, complete 71, partial 70.
- Split audit stories that come back together: 0. .
- Other verdict changes: #78 (over-merged -> split).
- Remaining split stories by fault class (final rows): {"action_but_no_typed_subject": 13, "no_action_pattern": 20, "different_action": 10, "different_subject_key": 8, "same_record_fields_different_card_grouping": 5, "piece_type_mismatch": 1, "slot_mismatch_place_target_opponent": 1}. Examples: {"action_but_no_typed_subject": [1, 4, 5, 10, 16, 26, 38, 50, 54, 71, 72, 79, 80], "no_action_pattern": [3, 14, 18, 20, 21, 29, 30, 31, 39, 41, 42, 44, 47, 52, 56, 57, 59, 66, 69, 76], "different_action": [7, 17, 23, 24, 28, 33, 35, 43, 64, 74], "different_subject_key": [12, 22, 46, 49, 62, 75, 78, 86], "same_record_fields_different_card_grouping": [13, 32, 34, 68, 82], "piece_type_mismatch": [40], "slot_mismatch_place_target_opponent": [73]}.
- Reason per fault class: full text cannot recover a pair with no typed subject/action or a different action/subject key, because the widening rule requires a shared typed subject and action before a fetched field can confirm. News Corp pages are blocked by the allowlist, so only 194 allowed-outlet pages supplied fields.

## Piece type

- Counts: {"straight_news": 2896, "analysis": 33, "opinion": 63, "live_blog": 19, "follow_up": 22}.
- Rule kills 55 opinion/analysis vs straight-news pairs and splits 5 straight-news pairs now.
- Legacy cards mixing opinion/analysis with straight news: 13 cards / 554 cross-piece pairs.
- The 3 straight-news pairs split in review 2 were Boxing Day Test match_result records where `place` captured "Boxing Day" or "MCG Cummins", so place mismatch blocked a direct merge and only a mixed-piece bridge joined them. Fix: sport place slots must resolve to a place/country alias; these 3 pairs now merge directly.

## Audit merge pairs (150 labelled rows)

Row-by-row output: `docs/event-2b-audit-merge-pairs-scored.tsv`; all 67 wrong rows with action and event2b reason code: `docs/event-2b-audit-merge-pairs-wrong.md`; JSON details: `docs/event-2b-audit-merge-pairs-scored.json`.

Sheet snapshot: 2026-12-29T07:32:30Z. Labels: 83 correct of 150 (55.3%).
Legacy verdict agreement: 126 / 150 (merged 63 pairs: 61 correct rows kept, wrong rows left apart 65 of 67); event2b verdict agreement: 97 / 150 (merged 30 pairs: 30 correct rows kept, 42 of 67 wrong rows blocked).
Wrong rows by fault and event2b action: {"Different event": {"blocked": 7, "split": 6}, "Live blog": {"blocked": 5}, "Opinion/analysis": {"blocked": 19, "split": 3}, "Stage/update": {"split": 16, "blocked": 11}}.

## Proof-missing at fact level

- Existing sample30 recount: 28 rows had a recovered proof; 26 identical to the headline, 1 more a headline sentence, 1 body/summary; true proof-missing after headline ban 29 / 30. Details: `docs/event-2b-proof-missing-sample30.md`.

- Agreed facts: 100 total, 100 with a verbatim sentence and link, 0 without proof.
- Cards with an agreed fact: 58; cards with an agreed fact but no verbatim sentence: 0.
- Outlets restored: 3033 outlet rows on 2572 cards; proof rule hides 0 outlet rows and 0 cards. An outlet without its own proof line stays on the card; the fact proof comes from one outlet that states subject and action.

## Known broken chip cards

| Element | Card headline | Reason | Outlets it should have had |
|---|---|---|---:|
| Altona Pier | Horror moment young man killed in ute fall caught on camera (`s_46ebbfdc910b`) | known broken on the 11:04Z snapshot: proof lines exist in two owner groups, but the old headline/first-detail rule rejected the chip; collector subject rule now accepts 2+ outlet groups with proof lines, so the next collect should carry it | 10 |

Restored Round 43 expectations in `tests/round43_agreement_elements.py` and `tests/round43_deployed_render.mjs`: Tony Popovic, Socceroos, Altona Pier, Donald Trump, Havana. The deployed render test now asserts by headline/text rules and chip values, not card ids.

## Review 6: identity key, stage ladder, piece gate and link coverage

- Rare entity threshold N = 20 articles in the 24h window. Shared identity now requires one rare shared entity, one typed confirmation and a per-kind time window; action is a veto only.
- Double score: all 86 groups recall 0.2558 (22/86); real-news groups recall 0.2619 (22/84). Excluded non-news: [{'n': 78, 'auditRow': 82, 'event': 'Weather report for Macedon Ranges'}, {'n': 79, 'auditRow': 86, 'event': 'Perth heatwave warning with 41C forecast for 2 January'}]. Note: Only two of the 86 groups are non-news listing/weather pages (#78 weather report, #79 heatwave warning). No court-list group is in the 86; court-list pages are single-outlet cards. #82 is the David Jones split cluster, real news, so real-news count is 84, not 81.
- Link coverage on the same fixture: event2b 154/678 = 0.2271; legacy 544/678 = 0.8024.
- Per-pair reason detail for all 150 rows is in `docs/event-2b-audit-merge-pairs-scored.json` and `.tsv`; each row has anchor article, shared entity and count/N, confirmation type/value, action veto and stage veto.
- Cheap 14 table: `docs/event-2b-cheap14.md`. Rules JSON: `docs/event-2b-review6-rules.json`.

## Part 1 workflow gate proof

Branch proof run `52509406870` on `proof/stale-index-gate`: step 6 `Enforce feed health` failed after the branch workflow forced `docs/data/index.json` updated to `2026-12-20T00:00:00Z`.

## Random 40 legacy multi-outlet cards that event2b splits

Seed 20261229. One line says who is right; audit rows are used when present, otherwise the stated evidence rule.

| # | Headline | Outlets | Legacy card | event2b cards | Who is right |
|---:|---|---|---|---|---|
| 1 | Hawks beat 'pathetic' Breakers, sweat on star's injury | the-age, the-west-australian | `s_f8dbd001b5df` | ev_248ac9e1bf6a, ev_a4bfd5eba0ef | legacy right: audit marks legacy card pure; event2b split a true group |
| 2 | Big things, little packages: Top small cars for 2027 | advertiser, daily-telegraph, herald-sun | `s_f1e17744f91c` | ev_3a17777dc5f5, ev_8178f8f1d76a, ev_dd08bfc35e57 | legacy right: same-owner/syndicated copies of one story |
| 3 | Trump’s remarks on Taiwan hint at major policy change | smh, the-age | `s_50628be9caf3` | ev_9d6648604b32, ev_f4ca9f4828f9 | legacy right: same-owner/syndicated copies of one story |
| 4 | The King of Queens writer slams ‘nightmare’ sitcom and star Kevin James | advertiser, courier-mail, herald-sun | `s_7a22489c8fec` | ev_a8ff96251804, ev_9bf61eeb1659, ev_5b793ab5d05f | legacy right: same-owner/syndicated copies of one story |
| 5 | Warning for cash users as fake $50 and $100 banknotes surge across Australia | courier-mail, herald-sun | `s_43aafcf8ae7d` | ev_00fefe5d9778, ev_d6ca38209ef8 | legacy right: same-owner/syndicated copies of one story |
| 6 | Mark Wahlberg shows off his ripped physique during holiday beach outing with wife | advertiser, mercury | `s_a676f4da12df` | ev_10871f1934ff, ev_8775acb2bcfc | legacy right: same-owner/syndicated copies of one story |
| 7 | Aussies finally get first breakthrough on Day Two | mercury, the-australian | `s_463a8a9b6b8a` | ev_7a21a58faff2, ev_5e8b84ddc9b0 | legacy right: same-owner/syndicated copies of one story |
| 8 | This is Victoria’s bike theft capital, where one in five stolen bikes were pinched | smh, the-age | `s_e77f0995142d` | ev_098f10e26200, ev_602cf7807070 | legacy right: same-owner/syndicated copies of one story |
| 9 | AFL star Jarman Impey dies in boat crash months after welcoming baby boy | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, smh, the-age, the-west-australian | `s_cd10b37f5124` | ev_4b8cd5d1a957, ev_e27b3a91de55, ev_af03df155b2d, ev_9aa5bc6adbfe, ev_31d88671da5b, ev_9783efe3ace3 | legacy right: split headlines share wording (Jaccard 1.00) |
| 10 | ‘Ban them’: Aus declares war on truckzillas | advertiser, courier-mail, daily-telegraph, the-australian | `s_2c45e45df3e9` | ev_e06c7f1fc8f7, ev_11678e360354, ev_362af3b955d0, ev_b1c66ee7ea1b | legacy right: same-owner/syndicated copies of one story |
| 11 | Free Transperth travel announced for New Year’s Eve revellers | smh, the-age | `s_0bd4c2f9942d` | ev_732d17a2e928, ev_baccbad53b53 | legacy right: same-owner/syndicated copies of one story |
| 12 | Timing of US attack ‘very questionable’ | smh, the-age | `s_bba286ce3812` | ev_2f861770c25b, ev_56245ac7b39c | legacy right: same-owner/syndicated copies of one story |
| 13 | Aviation expert slams global airline rankings as wild survey variations spark ridicule | herald-sun, the-australian | `s_b2c0822019e5` | ev_9919cd91e7ba, ev_77fc7da4a6cd | legacy right: same-owner/syndicated copies of one story |
| 14 | Rescuers race to find survivors after deadly building collapse in Germany | the-australian, the-west-australian | `s_3d128e483f99` | ev_a778cee38853, ev_c4c50ced178a | legacy right: audit marks legacy card pure; event2b split a true group |
| 15 | Financial advisers overhaul cyber security defences amid fears of major data breaches | daily-telegraph, the-australian | `s_ce87657615c7` | ev_041c31237bc8, ev_bc515317ef37 | legacy right: same-owner/syndicated copies of one story |
| 16 | Police find suspected remains in freezer | courier-mail, daily-telegraph | `s_17e816cb167d` | ev_08fc3a7fb0e1, ev_ad106f82f6f6 | legacy right: same-owner/syndicated copies of one story |
| 17 | Don’t be an ICEhole: stay away from my EV charger in your petrol car | smh, the-age | `s_f7af66525bac` | ev_d8962c135af6, ev_7adb4cad565c | legacy right: same-owner/syndicated copies of one story |
| 18 | The best places to watch Sydney’s NYE fireworks | smh, the-age, the-west-australian | `s_1cfc6407f89b` | ev_57ef773c6a42, ev_5d6e7506f908, ev_89219db27aed | legacy right: split headlines share wording (Jaccard 1.00) |
| 19 | Festival partially cancelled amid fire warning | smh, the-age | `s_de8ed58fffdd` | ev_b48b39d483f2, ev_37c632a91b15 | legacy right: same-owner/syndicated copies of one story |
| 20 | Gruev’s comedy long-range own goal sinks Leeds as Aston Villa extend unbeaten run | advertiser, guardian-au | `s_801083bad381` | ev_a2f13cf9a8e8, ev_d2289dd82a49 | event2b right: split headlines describe different events |
| 21 | ‘You’ll go until I tell you to stop’: Inside Cheika’s pre-season torture sessions | smh, the-age | `s_a3d568bc0c85` | ev_ae8eb56f7e90, ev_1b2df0ab24da | legacy right: same-owner/syndicated copies of one story |
| 22 | Elton, Mick, Kylie, Diana: All-star customers in my magical year of not thinking | smh, the-age | `s_3f87e960d24e` | ev_9a910cba9804, ev_b421d68b6918 | legacy right: same-owner/syndicated copies of one story |
| 23 | ‘You will be caught’: New detector dogs deployed after record border biosecurity seizures | daily-telegraph, mercury | `s_f75dcb7960ca` | ev_8ddee3326932, ev_f7695e531ac9 | legacy right: same-owner/syndicated copies of one story |
| 24 | Organised retail gangs shift tactics to target toys and meat in Christmas surge | advertiser, courier-mail, herald-sun, the-australian | `s_83a8706f1710` | ev_1f528edbc6bd, ev_44cb5cb321f5, ev_85f1aaa9a7e1, ev_c8b10694be6d | legacy right: same-owner/syndicated copies of one story |
| 25 | ‘I’d been punched in the face enough’: Australia’s answer to Anna Wintour on the upsides of getting sacked | smh, the-age | `s_97d906bc5c03` | ev_6b2691b57da2, ev_0119e05e5601 | legacy right: same-owner/syndicated copies of one story |
| 26 | The best tips from gastroenterologists for avoiding heartburn at Christmas | smh, the-age | `s_642958b5ddd4` | ev_1d3d1fdcabf0, ev_9b8c3ca78596 | legacy right: same-owner/syndicated copies of one story |
| 27 | Kids suffer burns from boat fire in the Murray River near Mulwala | daily-telegraph, herald-sun | `s_bf2ac60bb4c9` | ev_d3fb17e94f2d, ev_35c46516a4ce | legacy right: same-owner/syndicated copies of one story |
| 28 | Victoria braces for 'catastophic' bushfire conditions | smh, the-age | `s_cd81e9392344` | ev_a53b29f9a299, ev_89659d7837ac | legacy right: same-owner/syndicated copies of one story |
| 29 | The Hawks were enjoying their holidays. Then they were summoned for a distressing group call | smh, the-age | `s_21895cd9e4a8` | ev_e0c98ce1e686, ev_d079652753c1 | legacy right: same-owner/syndicated copies of one story |
| 30 | Healthscope landlords win from its breakup, but some hospitals still in limbo | smh, the-age | `s_e91320f9fcbb` | ev_ae3809dd1f80, ev_cc8848b2b37c | legacy right: same-owner/syndicated copies of one story |
| 31 | Family taken to hospital after car runs over tent at Riverland campsite | advertiser, herald-sun | `s_78073bcfb517` | ev_b5f7849b2061, ev_ccd8432957d1, ev_2ec52bbca891 | legacy right: same-owner/syndicated copies of one story |
| 32 | Tribeca LOYAL takes Sydney to Hobart line honours after River Derwent thriller | afr, guardian-au, mercury, smh, the-age, the-australian, the-west-australian | `s_dd559cb40f03` | ev_91324157752f, ev_23d7c3173e75, ev_2ba59f9b80c8, ev_df12edadf8db | legacy right: split headlines share wording (Jaccard 1.00) |
| 33 | MCG prepares for Boxing Day blockbuster | smh, the-age | `s_9f90e4e8527b` | ev_f7f1ff96b4c5, ev_f8f9bd90e730 | legacy right: same-owner/syndicated copies of one story |
| 34 | Hamilton has been a global hit. But it’s not allowed to tour one of the world’s biggest markets | smh, the-age | `s_88cbcd5aec20` | ev_842051376099, ev_e62a5f5ebb21 | legacy right: same-owner/syndicated copies of one story |
| 35 | David Jones collapsed while this 177-year-old retailer is thriving | advertiser, afr | `s_b9e7d1d5ec2e` | ev_077a7b32a094, ev_06cd06433dd3, ev_7eb9e4077dfa | legacy right: split headlines share wording (Jaccard 0.29) |
| 36 | What I Know About: The year’s most-read interviews | smh, the-age | `s_9c52eab16e14` | ev_6c3c03a5fd34, ev_74c428ad09e2 | legacy right: same-owner/syndicated copies of one story |
| 37 | Victorian Coalition fury as One Nation joins with Greens and Labor to thwart bid to rush new bail laws | afr, guardian-au, herald-sun, the-australian | `s_1b436cd0771b` | ev_c477b94e10ec, ev_3a2cd08f0f95, ev_77d0b8bb6b83, ev_ba33fafd38e5, ev_2067d60fb79f | legacy right: audit marks legacy card pure; event2b split a true group |
| 38 | New year, new rules: Thousands at stake in the 2027 shake-up | courier-mail, daily-telegraph | `s_caacf3270cd8` | ev_669a650cc183, ev_63443ad64bfd | legacy right: same-owner/syndicated copies of one story |
| 39 | Sydney’s great income divide: The areas where wages lag across the city | smh, the-age | `s_9de20841a7ef` | ev_ab65b148596f, ev_32d35b4d7282 | legacy right: same-owner/syndicated copies of one story |
| 40 | 2027: The road ahead with AuKing Mining | advertiser, the-australian | `s_4af5f6f1e63a` | ev_aaca055ce303, ev_af1b6f784012 | legacy right: same-owner/syndicated copies of one story |
