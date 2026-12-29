# Stage 2B event engine report (frozen 06:04:36Z fixture)

Snapshot: `2026-12-29T06:04:36Z`, 3033 articles, 1823 legacy stories. Every number below is offline from `fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz`.
The flag stays `legacy`; live cards still use the old engine. Stage 2 is not done; 2C is on hold.

## Gate

Gate passed: **False**. Rule: event2b real-news audit group recall >= 0.95 (all 86 groups minus non-news listing/weather pages); article purity >= legacy; audit pair precision >= 0.96; multi-outlet cards >= legacy multi-outlet cards on the frozen 06:04:36Z fixture.
Failures: multi-outlet cards 112 < legacy 433, real-news audit group recall 0.2024 (17 / 84) < 0.95 (legacy 0.9535), article purity 0.7448 < legacy 0.8987, audit pair precision 0.8005 < 0.96.
Numbers: group recall 0.1977 (17 / 86), legacy 0.9535 (82 / 86); article purity 0.7448 vs legacy 0.8987; pair precision 0.8005 vs bar 0.96; multi-outlet cards 112 vs legacy 433.

Serving refusal: `collector/event.py require_event2b_gate() called by selected_engine() for event2b and event_2b_preview.render()`. Gate passed read: False. CI runs the refusal test always; the gate check fails only when `BREADTH_EVENT_ENGINE=event2b` and the gate fails, so a `legacy` push reports the gate and does not fail.

## Review 5: ceiling, anchor assignment and fact-level proof

- Ceiling table: `docs/event-2b-ceiling-table.md`. Fully typed groups 32 / 86 (max recall 0.3721); reachable groupable groups 26 / 86 (max recall 0.3023); recalled today 17 / 86.

- Anchor assignment before/after on 150 labelled pairs: before merged 92, wrong merged 30 ({"Opinion/analysis": 10, "Stage/update": 16, "Different event": 4}); after merged 35, wrong merged 0 ({}); wrong merges removed 30. Details: `docs/event-2b-anchor-before-after.md`.

- Fact-level proof: cards 2669, outlet rows on cards 3033, agreed facts 68 (with proof 68, without proof 0); cards with an agreed fact 38, with no verbatim sentence 0. Outlets hidden by the proof rule: 0.

## Review 4: root cause, proof, landing table and precision

- Copy subject keys in final cards: 0. Multi-outlet weather/court cards: 0. Rule: weather_event and court_ruling are never groupable; a region-only place/country subject is never groupable.

- Existing sample30 recount (`docs/event-2b-proof-missing-sample30.md`): 28 recovered rows; 26 are exactly the outlet headline, 1 more is a headline sentence, and only 1 is a body/summary sentence (row 28). True recovered after banning headlines: 1 of 30; true proof-missing: 29 of 30.

- Strict proof rule moved to fact level: each agreed fact has one verbatim summary sentence (not the headline) that states subject and action, with its link. Facts without proof: 0; cards with an agreed fact but no sentence: 0; outlets hidden: 0.

- 86-group landing table: `docs/event-2b-audit-landing-table.md`; status counts {"split_across_cards": 69, "recalled_one_card": 17}. Each row shows each expected outlet and the final card it landed on, or no card with reason.

- Typed-record dependency: 54 of 86 audit groups have at least one expected story with no typed record; 16 have none typed; 32 are fully typed. Untyped expected links: 181 / 678; reasons {"action_cue_but_no_typed_subject": 46, "no_action_pattern": 72, "subject_type_rejected": 7, "generic_subject_rejected": 2, "subject_not_in_headline": 48, "role_subject_rejected": 6}. Answer: an untyped article staying single-outlet is safe and correct, but it is not acceptable for shipping while recall is 0.1977; the design needs typed coverage or a different typed model, not more cue patches.

- Precision contradiction: the gate pair precision is the wrong shipping metric. It scores only pairs inside engine cards where both links belong to the 120 audit-story links, and it treats all links in an audit cluster as the same event. On main `3c252c6` the gate reported 0.9667 (2234 / 2311). The 150-row pair audit on the same main code merges 126 rows and marks 51 wrong (75 / 126 = 0.5952; Stage/update 24, Opinion/analysis 15, Different event 12), while legacy merges 2 wrong rows. Scope check: 46 of 60 wrong rows present in the fixture are merged by main; only 19 have both links in audit scope, 13 of those are counted true through an audit cluster, only 1 more is counted false. Pair audit is the decision metric; gate pair precision hides false merges outside audit scope and inside clusters.

- Daily fuel pair admitted by the daily-series rule: same outlet `daily-telegraph`, same title `Where to find the cheapest fuel in Parramatta`, 2026-12-28T13:24:08Z and 2026-12-29T11:37:30Z (gap 22.22 hours), empty summaries, different links. It is one recurring daily fuel-price series, not two unrelated stories. It is also not one news event: two days are two time points, and the old story `s_aa642dc4b21f` also holds Hills Shire and Byron Bay links, a separate grouping bug.

## Legacy vs event2b on the same fixture (final shown cards)

| Metric | Legacy | event2b |
|---|---:|---:|
| Cards | 1823 | 2669 |
| Multi-outlet cards | 433 | 112 |
| Complete multi-outlet cards | 433 | 45 |
| Partial multi-outlet cards | 0 | 64 |
| Unmatched multi-outlet cards | 0 | 3 |
| One-fact cards | 65 | 38 |
| Two-fact cards | 29 | 30 |
| Articles on shared cards | 1579 | 453 |
| Audit pair precision | 0.9397 | 0.8005 |
| Audit group recall | 0.9535 | 0.1977 |
| Article purity | 0.8987 | 0.7448 |

A complete multi-outlet card holds every outlet of a true multi-outlet story. A partial card overlaps a true story but misses at least one outlet; that is the number to shrink.

## Blind audit score, all 120 stories (final shown cards)

Verdicts: {"split": 63, "over-merged": 12, "pure": 45}. Fault types: {"split": 63, "stage": 4, "different_event": 8}.
Pair precision 0.8005 (329 / 411); group recall 0.1977 (17 / 86); article purity 0.7448.
Per-story lines (story, engine card, verdict, fault type): `docs/event-2b-audit-score.md`.

## Complete vs partial multi-outlet cards

| Stage | Multi-outlet | Complete | Partial | Unmatched | Group recall | Pair precision | Purity |
|---|---:|---:|---:|---:|---:|---:|---:|
| Legacy | 433 | 433 | 0 | 0 | 0.9535 | 0.9397 | 0.8987 |
| event2b before full text (no proof filter) | 105 | 45 | 57 | 3 | 0.1977 | 0.8357 | 0.7824 |
| event2b with full-text widening (no proof filter) | 112 | 45 | 64 | 3 | 0.1977 | 0.8005 | 0.7448 |
| event2b final (proof line required) | 112 | 45 | 64 | 3 | 0.1977 | 0.8005 | 0.7448 |

## Full text widening confirm

- Wired fields: `fullText.number`, `fullText.day`, `fullText.places` (place keys extracted from fetched page text using the subject alias table).
- Rule: the pair must already share typed subject type/key and action; a number, a day or a place from either fetched page then confirms the pair when summary fields reject it. Conflicting fetched numbers/days still block.
- Fixture pages fetched: 194 allowed-outlet articles on the split audit stories; stored as extracted fields in `fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json`.
- Before: group recall 0.1977 (17/86), pair precision 0.8357 (351/420), article purity 0.7824, complete 45, partial 57.
- After: group recall 0.1977 (17/86), pair precision 0.8005 (329/411), article purity 0.7448, complete 45, partial 64.
- Split audit stories that come back together: 0. .
- Other verdict changes: none.
- Remaining split stories by fault class (final rows): {"action_but_no_typed_subject": 24, "no_action_pattern": 27, "same_record_fields_different_card_grouping": 4, "different_action": 3, "piece_type_mismatch": 1, "different_subject_key": 3, "slot_mismatch_place_target_opponent": 1}. Examples: {"action_but_no_typed_subject": [1, 4, 5, 6, 7, 10, 12, 15, 16, 17, 22, 23, 26, 27, 28, 33, 38, 50, 54, 62, 71, 72, 79, 80], "no_action_pattern": [3, 8, 14, 18, 20, 21, 29, 30, 31, 34, 39, 41, 42, 43, 44, 47, 52, 56, 57, 59, 60, 64, 66, 69, 75, 76, 78], "same_record_fields_different_card_grouping": [13, 32, 68, 82], "different_action": [24, 35, 74], "piece_type_mismatch": [40], "different_subject_key": [46, 49, 86], "slot_mismatch_place_target_opponent": [73]}.
- Reason per fault class: full text cannot recover a pair with no typed subject/action or a different action/subject key, because the widening rule requires a shared typed subject and action before a fetched field can confirm. News Corp pages are blocked by the allowlist, so only 194 allowed-outlet pages supplied fields.

## Piece type

- Counts: {"straight_news": 2876, "analysis": 33, "opinion": 83, "live_blog": 19, "follow_up": 22}.
- Rule kills 55 opinion/analysis vs straight-news pairs and splits 0 straight-news pairs now.
- Legacy cards mixing opinion/analysis with straight news: 16 cards / 574 cross-piece pairs.
- The 3 straight-news pairs split in review 2 were Boxing Day Test match_result records where `place` captured "Boxing Day" or "MCG Cummins", so place mismatch blocked a direct merge and only a mixed-piece bridge joined them. Fix: sport place slots must resolve to a place/country alias; these 3 pairs now merge directly.

## Audit merge pairs (150 labelled rows)

Row-by-row output: `docs/event-2b-audit-merge-pairs-scored.tsv`; all 67 wrong rows with action and event2b reason code: `docs/event-2b-audit-merge-pairs-wrong.md`; JSON details: `docs/event-2b-audit-merge-pairs-scored.json`.

Sheet snapshot: 2026-12-29T07:32:30Z. Labels: 83 correct of 150 (55.3%).
Legacy verdict agreement: 126 / 150 (merged 63 pairs: 61 correct rows kept, wrong rows left apart 65 of 67); event2b verdict agreement: 102 / 150 (merged 35 pairs: 35 correct rows kept, 45 of 67 wrong rows blocked).
Wrong rows by fault and event2b action: {"Different event": {"blocked": 8, "split": 5}, "Live blog": {"blocked": 5}, "Opinion/analysis": {"blocked": 19, "split": 3}, "Stage/update": {"split": 14, "blocked": 13}}.

## Proof-missing at fact level

- Existing sample30 recount: 28 rows had a recovered proof; 26 identical to the headline, 1 more a headline sentence, 1 body/summary; true proof-missing after headline ban 29 / 30. Details: `docs/event-2b-proof-missing-sample30.md`.

- Agreed facts: 68 total, 68 with a verbatim sentence and link, 0 without proof.
- Cards with an agreed fact: 38; cards with an agreed fact but no verbatim sentence: 0.
- Outlets restored: 3033 outlet rows on 2669 cards; proof rule hides 0 outlet rows and 0 cards. An outlet without its own proof line stays on the card; the fact proof comes from one outlet that states subject and action.

## Known broken chip cards

| Element | Card headline | Reason | Outlets it should have had |
|---|---|---|---:|
| Altona Pier | Horror moment young man killed in ute fall caught on camera (`s_46ebbfdc910b`) | known broken on the 11:04Z snapshot: proof lines exist in two owner groups, but the old headline/first-detail rule rejected the chip; collector subject rule now accepts 2+ outlet groups with proof lines, so the next collect should carry it | 10 |

Restored Round 43 expectations in `tests/round43_agreement_elements.py` and `tests/round43_deployed_render.mjs`: Tony Popovic, Socceroos, Altona Pier, Donald Trump, Havana. The deployed render test now asserts by headline/text rules and chip values, not card ids.

## Review 6: identity key, stage ladder, piece gate and link coverage

- Rare entity threshold N = 20 articles in the 24h window. Shared identity now requires one rare shared entity, one typed confirmation and a per-kind time window; action is a veto only.
- Double score: all 86 groups recall 0.1977 (17/86); real-news groups recall 0.2024 (17/84). Excluded non-news: [{'n': 78, 'auditRow': 82, 'event': 'Weather report for Macedon Ranges'}, {'n': 79, 'auditRow': 86, 'event': 'Perth heatwave warning with 41C forecast for 2 January'}]. Note: Fixed denominator file docs/event-2b-group-labels.json has 86 groups: 84 news, 2 listing/weather (#78 weather report, #79 heatwave warning). #82 is the David Jones split cluster, real news, so real-news count is 84, not 81.
- Link coverage on the same fixture: event2b 125/678 = 0.1844; legacy 544/678 = 0.8024.
- Per-pair reason detail for all 150 rows is in `docs/event-2b-audit-merge-pairs-scored.json` and `.tsv`; each row has anchor article, shared entity and count/N, confirmation type/value, action veto and stage veto.
- Cheap 14 table: `docs/event-2b-cheap14.md`. Rules JSON: `docs/event-2b-review6-rules.json`.

## Part 1 workflow gate proof

Branch proof run `52509406870` on `proof/stale-index-gate`: step 6 `Enforce feed health` failed after the branch workflow forced `docs/data/index.json` updated to `2026-12-20T00:00:00Z`.

## Random 40 legacy multi-outlet cards that event2b splits

Seed 20261229. One line says who is right; audit rows are used when present, otherwise the stated evidence rule.

| # | Headline | Outlets | Legacy card | event2b cards | Who is right |
|---:|---|---|---|---|---|
| 1 | Man charged after allegedly lighting six bushfires in Tasmania during total fire ban | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian, the-west-australian | `s_e600a8ceb7d0` | ev_358ad1764568, ev_b7b1f7e5bd31, ev_aa7db2af3823, ev_f38d6c71278e, ev_9fde6fefd51f, ev_1d89f22a2815, +3 more | legacy right: split headlines share wording (Jaccard 1.00) |
| 2 | Festival partially cancelled amid fire warning | smh, the-age | `s_de8ed58fffdd` | ev_b48b39d483f2, ev_37c632a91b15 | legacy right: same-owner/syndicated copies of one story |
| 3 | Horror moment young man killed in ute fall caught on camera | advertiser, courier-mail, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-australian, the-west-australian | `s_46ebbfdc910b` | ev_d6008179c0b7, ev_34d8a72fea4e, ev_a8974f68fcdd, ev_8f3dd908e253, ev_400286cfffbe, ev_21df02abf947, +10 more | event2b right: audit marks legacy outlet row wrong (advertiser, courier-mail) |
| 4 | Forget social media. We need to stop AI chatbots coming for our kids | advertiser, daily-telegraph, mercury | `s_70af69062540` | ev_ee52ce10b66c, ev_641cb6771ed2, ev_d6efe7e44db2 | event2b right: mixed piece types in legacy card |
| 5 | Jake Paul’s boxing career at a crossroads after brutal knockout by Cédric Doumbé | advertiser, guardian-au, the-west-australian | `s_3872db8bec68` | ev_cf491b51d4a5, ev_906f6c30effd, ev_5bb367f5eef9 | legacy right: audit marks legacy card pure; event2b split a true group |
| 6 | Murphy claims first wicket on home soil | smh, the-age | `s_994de6f3baa0` | ev_dc896a9ab721, ev_d535aec1b5f5 | legacy right: same-owner/syndicated copies of one story |
| 7 | ‘Working until I die’: First Guardian collapse victims plead for federal government rescue | herald-sun, the-australian | `s_398d29a79239` | ev_5bbcaf857243, ev_974b876a04d9 | legacy right: same-owner/syndicated copies of one story |
| 8 | Whitby bushfire: ‘Watch and act’ alert issued for blaze burning in WA’s south threatening lives and homes | mercury, the-west-australian | `s_d4d8db483bb8` | ev_fa1698e1d0a4, ev_9eaac94109bf | event2b right: audit marks legacy outlet row wrong (mercury) |
| 9 | David Jones collapsed while this 177-year-old retailer is thriving | advertiser, afr | `s_b9e7d1d5ec2e` | ev_077a7b32a094, ev_06cd06433dd3, ev_7eb9e4077dfa | legacy right: split headlines share wording (Jaccard 0.29) |
| 10 | ‘Feed your microbes’: Geelong professor shares top diet tips to boost brain health | daily-telegraph, herald-sun | `s_279521e1a00c` | ev_ac8bb6ba8d00, ev_0389bded7474 | legacy right: same-owner/syndicated copies of one story |
| 11 | Big things, little packages: Top small cars for 2027 | advertiser, daily-telegraph, herald-sun | `s_f1e17744f91c` | ev_3a17777dc5f5, ev_8178f8f1d76a, ev_dd08bfc35e57 | legacy right: same-owner/syndicated copies of one story |
| 12 | Trump has embarked on a bout of old-fashioned gunboat diplomacy – but to what end? | smh, the-age | `s_0a24605b530a` | ev_05bf71593a5e, ev_9a8eafdebfc9 | legacy right: same-owner/syndicated copies of one story |
| 13 | Summer in stockings: My first job as a ‘lady in black’ at DJs | smh, the-age | `s_aaa14b1e4c42` | ev_769d94abac30, ev_70db0460f341 | legacy right: same-owner/syndicated copies of one story |
| 14 | Among the ashes, Craig still hopes his best mate will come home | smh, the-age | `s_9d7b3781b768` | ev_11c7fa65f0dc, ev_863dc511d61d | legacy right: same-owner/syndicated copies of one story |
| 15 | Marilee Fiebig breaks silence on Andrew Shue marriage after their famous exes’ romance scandal | advertiser, mercury | `s_36430bfcf956` | ev_75e50d763fec, ev_aae0d4ca7d28 | legacy right: same-owner/syndicated copies of one story |
| 16 | ‘Envy of the golf fraternity’: How a club’s fight for survival landed it in the Supreme Court | smh, the-age | `s_bc2757dad58e` | ev_45e92449f906, ev_3bfa5fd96248 | legacy right: same-owner/syndicated copies of one story |
| 17 | Thousands without power as wild weather smashes NSW, Victoria on Christmas Eve | advertiser, daily-telegraph, herald-sun, the-west-australian | `s_147cf39941c7` | ev_9a18e43b6f34, ev_0e8397c87296, ev_c8a77698ba77, ev_1276c8a47799 | legacy right: audit marks legacy card pure; event2b split a true group |
| 18 | The best Boxing Day sales to shop in 2026 | smh, the-age | `s_e380279988a4` | ev_84051d56623b, ev_5e422459f37f | legacy right: same-owner/syndicated copies of one story |
| 19 | Dutch court bans sale of Meta smart glasses over personal privacy concerns | guardian-au, the-west-australian | `s_1aae61323d75` | ev_89cfd8e0867b, ev_4d3e17ecbcd2 | legacy right: audit marks legacy card pure; event2b split a true group |
| 20 | AFL star Jarman Impey dies in boat crash months after welcoming baby boy | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, smh, the-age, the-west-australian | `s_cd10b37f5124` | ev_661daf910c44, ev_ee3c695af2d0, ev_af03df155b2d, ev_9aa5bc6adbfe, ev_31d88671da5b, ev_9783efe3ace3 | legacy right: split headlines share wording (Jaccard 1.00) |
| 21 | Queen Camilla misses royal family Christmas church service after falling ill with flu | advertiser, daily-telegraph, herald-sun, mercury, smh, the-age | `s_7336298cd650` | ev_eaf4fc976a86, ev_39d0f8f64911, ev_53b00fb26be3 | legacy right: split headlines share wording (Jaccard 1.00) |
| 22 | Bodies of two men found after Tasmania boat accident as death toll rises to five | advertiser, courier-mail, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-australian, the-west-australian | `s_f3e9db0b5437` | ev_513b2ec0d21b, ev_daa4e539660e, ev_0dd3f9941dad, ev_d8c976b91847, ev_4cb624522897, ev_da69d059dfb0, +5 more | legacy right: split headlines share wording (Jaccard 1.00) |
| 23 | Sydney cancer crisis, patients forced to wait months | smh, the-age | `s_975d8eacc359` | ev_dcb3d8ce22bc, ev_fb839d63e335 | legacy right: same-owner/syndicated copies of one story |
| 24 | Red Mountain Mining sizes up new antimony targets at Oaky Creek | herald-sun, mercury, the-australian | `s_36637f68afdd` | ev_829e8a1fa7ee, ev_857412b11123, ev_3d4a217890fe | legacy right: same-owner/syndicated copies of one story |
| 25 | Sam Wood’s stepdaughter shares family update after ex-Bachelor star’s domestic violence plea | courier-mail, herald-sun, the-west-australian | `s_e2b8cc875b2d` | ev_200479e2d037, ev_912773467b6a, ev_0bdeffcb23ef | legacy right: audit marks legacy card pure; event2b split a true group |
| 26 | Superquiz, Monday, December 28 | smh, the-age | `s_7617294f966e` | ev_178f058e149a, ev_2a3765382f9c, ev_792d10702b47, ev_b2b64945b072 | legacy right: same-owner/syndicated copies of one story |
| 27 | ‘Vandalism’: How Mosman will be transformed by $1b apartment frenzy | smh, the-age | `s_8508daa8be3f` | ev_ae2911b8f914, ev_2d1a25b9e7fb | legacy right: same-owner/syndicated copies of one story |
| 28 | Simply irresistible: Penfolds Magill Estate’s marron, carrot, kumquat starter tops Michelin Guide best dishes list for 2026 | advertiser, daily-telegraph, herald-sun | `s_5a39a48fae31` | ev_6246218daa52, ev_6dfce543d89f, ev_1f2c60e8f31f | legacy right: same-owner/syndicated copies of one story |
| 29 | Borderline banter | smh, the-age | `s_b33c0b13c560` | ev_f97e43f10361, ev_0d397e42bbc4 | legacy right: same-owner/syndicated copies of one story |
| 30 | Timing of US attack ‘very questionable’ | smh, the-age | `s_bba286ce3812` | ev_2f861770c25b, ev_56245ac7b39c | legacy right: same-owner/syndicated copies of one story |
| 31 | Share your tributes and memories of Clint Eastwood | guardian-au, the-australian, the-west-australian | `s_1dbb17058bec` | ev_75b17a56c724, ev_5a2f2b4813a4, ev_ee180779cd24, ev_f92d3869d082, ev_94ebff238dc8, ev_cca8067e56d1 | event2b right: mixed piece types in legacy card |
| 32 | Ratepayers to help foot the bill for councillor security overhaul | daily-telegraph, herald-sun | `s_d6bd480da369` | ev_f16b9dfc2157, ev_94075e8b4a14 | legacy right: same-owner/syndicated copies of one story |
| 33 | Vaughany gets behind the VERY expensive tools! | mercury, the-australian | `s_6e4db2b348eb` | ev_e8c8b88d3c77, ev_33e9012e13ff | legacy right: same-owner/syndicated copies of one story |
| 34 | James Corden’s award show outburst sparked co-star feud: ‘I will never speak to you again’ | advertiser, courier-mail, herald-sun | `s_cbe3cc2ecdd9` | ev_2428db656341, ev_00b5e54225ba | legacy right: same-owner/syndicated copies of one story |
| 35 | Calls for transparency over South Australia death in custody | smh, the-age | `s_93f5784b0ebf` | ev_f12536da7573, ev_077d0de47efb | legacy right: same-owner/syndicated copies of one story |
| 36 | Australian holidaymakers face travel chaos as heavy snow grounds flights across Japan | courier-mail, daily-telegraph | `s_79ca467252d4` | ev_00d3823d6987, ev_469fd4404c3c | legacy right: same-owner/syndicated copies of one story |
| 37 | Card details stolen in major hack on popular label | afr, daily-telegraph, guardian-au, herald-sun, smh, the-age, the-west-australian | `s_a7e4be438ebe` | ev_07b956b992a7, ev_20a72c364560, ev_ace4de35f74d, ev_262c5b1205e4, ev_e50e31edc344, ev_31dca58a0544, +2 more | legacy right: audit marks legacy card pure; event2b split a true group |
| 38 | Holiday horror as family run over by Jeep | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian, the-west-australian | `s_8d458bae0d8e` | ev_ea9212e7f64d, ev_72e7e15a0b72, ev_dba76db4a7ea, ev_e9f4e615baf1, ev_e7723a7362f4 | legacy right: audit marks legacy card pure; event2b split a true group |
| 39 | Massive Victoria Police crackdown shuts 211 black market tobacco stores across 50 suburbs | herald-sun, the-west-australian | `s_1907421d711c` | ev_8347fa16ef24, ev_1373e5a9a68e | legacy right: audit marks legacy card pure; event2b split a true group |
| 40 | North Queensland truck driver given three months to live saved by brother’s stem cells | courier-mail, herald-sun | `s_b7af8ed3e9a9` | ev_ea1789f3b264, ev_e084546f8930 | legacy right: same-owner/syndicated copies of one story |
