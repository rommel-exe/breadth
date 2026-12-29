# Stage 2B event engine report (one combined fixture, 2026-12-29T07:32:30Z)

Snapshot: `2026-12-29T07:32:30Z`, 3115 articles, 1884 legacy stories. Every number below is offline from `fixtures/event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz`.
The flag stays `legacy`; live cards still use the old engine. Stage 2 is not done; 2C is on hold.

## Gate

Gate passed: **False**. Rule: event2b real-news recall >= 0.95 on the fixed 84-group file; article purity >= legacy; full fixed 411-pair audit precision >= 0.96, >= 50 correct merges and 0 wrong pairs; link coverage >= 0.6; multi-outlet cards >= legacy multi-outlet cards on the one combined fixture.

Failures: multi-outlet cards 119 < legacy 462, real-news audit group recall on fixed 84-group file 0.2143 (18 / 84) < 0.95 (legacy 0.8721), fixed 84-group recall 18/84 < 40/84, link coverage 0.2212 < 0.6.

Numbers from this one snapshot: full fixed 411-pair audit precision 1.0 (237 correct merges, 0 wrong merges, 92 correct pairs blocked); recall on the fixed 84-group file 0.2143 (18 / 84); link coverage 0.2212 (150 / 678); group recall all 86 0.2093 (18 / 86); article purity 0.773 vs legacy 0.6904; multi-outlet cards 119 vs legacy 462.

### Gate metric trend (reviews 5, 6, 7, current)

| Review | Full pair precision | Correct / total | Wrong pairs | Recall fixed 84 | Link coverage | Multi-outlet cards | Purity | Gate |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 5 | 0.9724 | 953 / 980 | 27 | 16/86 (0.186, fixed-84 not yet defined) | n/a | 138 | 0.7223 | fail |
| 6 | 0.8871 | 338 / 381 | 43 | 22/84 (0.2619) | 0.2271 | 148 | 0.7542 | fail |
| 7 | 0.8005 | 329 / 411 | 82 | 17/84 (0.2024) | 0.1844 | 112 | 0.7448 | fail |
| current (8) | 1.0 | 237 / 411 | 0 | 0.2143 (18 / 84) | 0.2212 | 119 | 0.773 | fail |

Serving refusal: `collector/event.py require_event2b_gate() called by selected_engine() for event2b and event_2b_preview.render()`. Gate passed read: False. CI runs the refusal test always; the gate check fails only when `BREADTH_EVENT_ENGINE=event2b` and the gate fails, so a `legacy` push reports the gate and does not fail.

## Review 5: ceiling, anchor assignment and fact-level proof

- Ceiling table: `docs/event-2b-ceiling-table.md`. Fully typed groups 32 / 86 (max recall 0.3721); reachable groupable groups 26 / 86 (max recall 0.3023); recalled today 18 / 86.

- Anchor assignment before/after on 150 labelled pairs: before merged 92, wrong merged 30 ({"Opinion/analysis": 10, "Stage/update": 16, "Different event": 4}); after merged 32, wrong merged 2 ({"Opinion/analysis": 2}); wrong merges removed 28. Details: `docs/event-2b-anchor-before-after.md`.

- Fact-level proof: cards 2748, outlet rows on cards 3115, agreed facts 73 (with proof 73, without proof 0); cards with an agreed fact 42, with no verbatim sentence 0. Outlets hidden by the proof rule: 0.

## Review 4: root cause, proof, landing table and precision

- Copy subject keys in final cards: 0. Multi-outlet weather/court cards: 0. Rule: weather_event and court_ruling are never groupable; a region-only place/country subject is never groupable.

- Existing sample30 recount (`docs/event-2b-proof-missing-sample30.md`): 28 recovered rows; 26 are exactly the outlet headline, 1 more is a headline sentence, and only 1 is a body/summary sentence (row 28). True recovered after banning headlines: 1 of 30; true proof-missing: 29 of 30.

- Strict proof rule moved to fact level: each agreed fact has one verbatim summary sentence (not the headline) that states subject and action, with its link. Facts without proof: 0; cards with an agreed fact but no sentence: 0; outlets hidden: 0.

- 86-group landing table: `docs/event-2b-audit-landing-table.md`; status counts {"split_across_cards": 68, "recalled_one_card": 18}. Each row shows each expected outlet and the final card it landed on, or no card with reason.

- Typed-record dependency: 54 of 86 audit groups have at least one expected story with no typed record; 16 have none typed; 32 are fully typed. Untyped expected links: 185 / 678; reasons {"action_cue_but_no_typed_subject": 46, "no_action_pattern": 79, "subject_type_rejected": 7, "generic_subject_rejected": 2, "subject_not_in_headline": 45, "role_subject_rejected": 6}. Answer: an untyped article staying single-outlet is safe and correct, but it is not acceptable for shipping while recall is 0.2093; the design needs typed coverage or a different typed model, not more cue patches.

- Precision contradiction: the gate pair precision is the wrong shipping metric. It scores only pairs inside engine cards where both links belong to the 120 audit-story links, and it treats all links in an audit cluster as the same event. On main `3c252c6` the gate reported 0.9667 (2234 / 2311). The 150-row pair audit on the same main code merges 126 rows and marks 51 wrong (75 / 126 = 0.5952; Stage/update 24, Opinion/analysis 15, Different event 12), while legacy merges 2 wrong rows. Scope check: 46 of 60 wrong rows present in the fixture are merged by main; only 19 have both links in audit scope, 13 of those are counted true through an audit cluster, only 1 more is counted false. Pair audit is the decision metric; gate pair precision hides false merges outside audit scope and inside clusters.

- Daily fuel pair admitted by the daily-series rule: same outlet `daily-telegraph`, same title `Where to find the cheapest fuel in Parramatta`, 2026-12-28T13:24:08Z and 2026-12-29T11:37:30Z (gap 22.22 hours), empty summaries, different links. It is one recurring daily fuel-price series, not two unrelated stories. It is also not one news event: two days are two time points, and the old story `s_aa642dc4b21f` also holds Hills Shire and Byron Bay links, a separate grouping bug.

## Legacy vs event2b on the same fixture (final shown cards)

| Metric | Legacy | event2b |
|---|---:|---:|
| Cards | 1884 | 2748 |
| Multi-outlet cards | 462 | 119 |
| Complete multi-outlet cards | 462 | 44 |
| Partial multi-outlet cards | 0 | 72 |
| Unmatched multi-outlet cards | 0 | 3 |
| One-fact cards | 75 | 42 |
| Two-fact cards | 33 | 31 |
| Articles on shared cards | 1799 | 463 |
| Audit pair precision | 0.9507 | 0.9958 |
| Audit group recall | 0.8721 | 0.2093 |
| Article purity | 0.6904 | 0.773 |

A complete multi-outlet card holds every outlet of a true multi-outlet story. A partial card overlaps a true story but misses at least one outlet; that is the number to shrink.

## Blind audit score, all 120 stories (final shown cards)

Verdicts: {"split": 63, "over-merged": 13, "pure": 44}. Fault types: {"split": 63, "stage": 4, "different_event": 9}.
Pair precision 0.9958 (470 / 472); group recall 0.2093 (18 / 86); article purity 0.773.
Per-story lines (story, engine card, verdict, fault type): `docs/event-2b-audit-score.md`.

## Complete vs partial multi-outlet cards

| Stage | Multi-outlet | Complete | Partial | Unmatched | Group recall | Pair precision | Purity |
|---|---:|---:|---:|---:|---:|---:|---:|
| Legacy | 462 | 462 | 0 | 0 | 0.8721 | 0.9507 | 0.6904 |
| event2b before full text (no proof filter) | 111 | 44 | 64 | 3 | 0.2093 | 1.0 | 0.803 |
| event2b with full-text widening (no proof filter) | 119 | 44 | 72 | 3 | 0.2093 | 0.9958 | 0.773 |
| event2b final (proof line required) | 119 | 44 | 72 | 3 | 0.2093 | 0.9958 | 0.773 |

## Full text widening confirm

- Wired fields: `fullText.number`, `fullText.day`, `fullText.places` (place keys extracted from fetched page text using the subject alias table).
- Rule: the pair must already share typed subject type/key and action; a number, a day or a place from either fetched page then confirms the pair when summary fields reject it. Conflicting fetched numbers/days still block.
- Fixture pages fetched: 194 allowed-outlet articles on the split audit stories; stored as extracted fields in `fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json`.
- Before: group recall 0.2093 (18/86), pair precision 1.0 (501/501), article purity 0.803, complete 44, partial 64.
- After: group recall 0.2093 (18/86), pair precision 0.9958 (470/472), article purity 0.773, complete 44, partial 72.
- Split audit stories that come back together: 0. .
- Other verdict changes: none.
- Remaining split stories by fault class (final rows): {"action_but_no_typed_subject": 23, "no_action_pattern": 29, "same_record_fields_different_card_grouping": 3, "different_action": 4, "different_subject_key": 4}. Examples: {"action_but_no_typed_subject": [1, 4, 5, 6, 7, 10, 12, 16, 17, 22, 23, 26, 27, 28, 33, 38, 50, 54, 62, 71, 72, 79, 80], "no_action_pattern": [3, 8, 11, 14, 15, 18, 20, 21, 29, 30, 31, 34, 39, 41, 42, 43, 44, 47, 52, 56, 57, 59, 60, 64, 66, 69, 75, 76, 78], "same_record_fields_different_card_grouping": [13, 32, 82], "different_action": [24, 35, 46, 74], "different_subject_key": [37, 40, 49, 86]}.
- Reason per fault class: full text cannot recover a pair with no typed subject/action or a different action/subject key, because the widening rule requires a shared typed subject and action before a fetched field can confirm. News Corp pages are blocked by the allowlist, so only 194 allowed-outlet pages supplied fields.

## Piece type

- Counts: {"straight_news": 2956, "analysis": 33, "opinion": 85, "live_blog": 19, "follow_up": 22}.
- Rule kills 115 opinion/analysis vs straight-news pairs and splits 4 straight-news pairs now.
- Legacy cards mixing opinion/analysis with straight news: 22 cards / 674 cross-piece pairs.
- The 3 straight-news pairs split in review 2 were Boxing Day Test match_result records where `place` captured "Boxing Day" or "MCG Cummins", so place mismatch blocked a direct merge and only a mixed-piece bridge joined them. Fix: sport place slots must resolve to a place/country alias; these 3 pairs now merge directly.

## Audit merge pairs (150 labelled rows)

Row-by-row output: `docs/event-2b-audit-merge-pairs-scored.tsv`; all 67 wrong rows with action and event2b reason code: `docs/event-2b-audit-merge-pairs-wrong.md`; JSON details: `docs/event-2b-audit-merge-pairs-scored.json`.

Sheet snapshot: 2026-12-29T07:32:30Z. Labels: 83 correct of 150 (55.3%).
Legacy verdict agreement: 126 / 150 (merged 63 pairs: 61 correct rows kept, wrong rows left apart 65 of 67); event2b verdict agreement: 95 / 150 (merged 32 pairs: 30 correct rows kept, 49 of 67 wrong rows blocked).
Wrong rows by fault and event2b action: {"Different event": {"blocked": 9, "split": 4}, "Live blog": {"blocked": 5}, "Opinion/analysis": {"blocked": 19, "merged": 2, "split": 1}, "Stage/update": {"split": 11, "blocked": 16}}.

## Proof-missing at fact level

- Existing sample30 recount: 28 rows had a recovered proof; 26 identical to the headline, 1 more a headline sentence, 1 body/summary; true proof-missing after headline ban 29 / 30. Details: `docs/event-2b-proof-missing-sample30.md`.

- Agreed facts: 73 total, 73 with a verbatim sentence and link, 0 without proof.
- Cards with an agreed fact: 42; cards with an agreed fact but no verbatim sentence: 0.
- Outlets restored: 3115 outlet rows on 2748 cards; proof rule hides 0 outlet rows and 0 cards. An outlet without its own proof line stays on the card; the fact proof comes from one outlet that states subject and action.

## Known broken chip cards

| Element | Card headline | Reason | Outlets it should have had |
|---|---|---|---:|
| Altona Pier | Horror moment young man killed in ute fall caught on camera (`s_46ebbfdc910b`) | known broken on the 11:04Z snapshot: proof lines exist in two owner groups, but the old headline/first-detail rule rejected the chip; collector subject rule now accepts 2+ outlet groups with proof lines, so the next collect should carry it | 10 |

Restored Round 43 expectations in `tests/round43_agreement_elements.py` and `tests/round43_deployed_render.mjs`: Tony Popovic, Socceroos, Altona Pier, Donald Trump, Havana. The deployed render test now asserts by headline/text rules and chip values, not card ids.

## Review 6: identity key, stage ladder, piece gate and link coverage

- Rare entity threshold N = 20 articles in the 24h window. Shared identity now requires one rare shared entity, one typed confirmation and a per-kind time window; action is a veto only.
- Double score: all 86 groups recall 0.2093 (18/86); real-news groups recall 0.2143 (18/84). Excluded non-news: [{'n': 78, 'auditRow': 82, 'event': 'Weather report for Macedon Ranges'}, {'n': 79, 'auditRow': 86, 'event': 'Perth heatwave warning with 41C forecast for 2 January'}]. Note: Fixed denominator file docs/event-2b-group-labels.json has 86 groups: 84 news, 2 listing/weather (#78 weather report, #79 heatwave warning). #82 is the David Jones split cluster, real news, so real-news count is 84, not 81.
- Link coverage on the same fixture: event2b 150/678 = 0.2212; legacy 544/678 = 0.8024.
- Per-pair reason detail for all 150 rows is in `docs/event-2b-audit-merge-pairs-scored.json` and `.tsv`; each row has anchor article, shared entity and count/N, confirmation type/value, action veto and stage veto.
- Cheap 14 table: `docs/event-2b-cheap14.md`. Rules JSON: `docs/event-2b-review6-rules.json`.

## Part 1 workflow gate proof

Branch proof run `52509406870` on `proof/stale-index-gate`: step 6 `Enforce feed health` failed after the branch workflow forced `docs/data/index.json` updated to `2026-12-20T00:00:00Z`.

## Random 40 legacy multi-outlet cards that event2b splits

Seed 20261229. One line says who is right; audit rows are used when present, otherwise the stated evidence rule.

| # | Headline | Outlets | Legacy card | event2b cards | Who is right |
|---:|---|---|---|---|---|
| 1 | Whitby bushfire: ‘Watch and act’ alert issued for blaze burning in WA’s south threatening lives and homes | mercury, the-west-australian | `s_d4d8db483bb8` | ev_fa1698e1d0a4, ev_9eaac94109bf | event2b right: audit marks legacy outlet row wrong (mercury) |
| 2 | Financial advisers overhaul cyber security defences amid fears of major data breaches | daily-telegraph, the-australian | `s_ce87657615c7` | ev_041c31237bc8, ev_bc515317ef37 | legacy right: same-owner/syndicated copies of one story |
| 3 | When this Broadway star comes to lunch, so does his dog | smh, the-age | `s_fc4629052e93` | ev_5151f1ee2de1, ev_65e892671600 | legacy right: same-owner/syndicated copies of one story |
| 4 | The 26 coolest scientific achievements of 2026 | smh, the-age | `s_4217f14d0e8c` | ev_91a34531aa23, ev_bbcba27d9a13 | legacy right: same-owner/syndicated copies of one story |
| 5 | Tony Popovic departs as Socceroos head coach role after two years in charge | advertiser, courier-mail, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-west-australian | `s_6c2cb0e54f84` | ev_593a05b91f2b, ev_1c134fb7714f, ev_cee9f32b3ca3, ev_ddd70997150c, ev_b237afbe7f3c, ev_7c1f3ef29186, +5 more | legacy right: audit marks legacy card pure; event2b split a true group |
| 6 | Bank bosses warn of divided Australian economy as high interest rates batter households | herald-sun, the-australian | `s_358d17cc9402` | ev_56e8c378b7cb, ev_4745a7233f9f | legacy right: same-owner/syndicated copies of one story |
| 7 | Drysdale MP Clinton Howe ends six-year beard streak to raise thousands for Foodbank | courier-mail, herald-sun, mercury | `s_8e0dd88e944c` | ev_43725cdbf7a4, ev_d7fab7490243, ev_f6a4554f8717 | legacy right: same-owner/syndicated copies of one story |
| 8 | Red Mountain Mining sizes up new antimony targets at Oaky Creek | herald-sun, mercury, the-australian | `s_36637f68afdd` | ev_829e8a1fa7ee, ev_857412b11123, ev_3d4a217890fe | legacy right: same-owner/syndicated copies of one story |
| 9 | China threatens retaliation after Trump signs bill restricting chips | afr, daily-telegraph, guardian-au, the-australian, the-west-australian | `s_c845418a238f` | ev_951fdf63fe84, ev_e7589ec8021d, ev_5d47e55585da, ev_0848ef76e314, ev_6f237d321b86, ev_b8c98705b767, +1 more | legacy right: audit marks legacy card pure; event2b split a true group |
| 10 | Man charged over $500,000 Christmas Eve house fire in Perth’s south | smh, the-age, the-west-australian | `s_aec576ae9607` | ev_73871fcbe41d, ev_d905e14d2793, ev_bad4791ffca6 | legacy right: split headlines share wording (Jaccard 1.00) |
| 11 | Labor loses ‘dad vote’ to One Nation while women turn from Coalition to Hanson | smh, the-age | `s_25ade026fdb9` | ev_cb4562ecc262, ev_19f4a18310e3 | legacy right: same-owner/syndicated copies of one story |
| 12 | ‘Two in 200 metres’: Queensland dad allegedly caught speeding twice in seven minutes | daily-telegraph, herald-sun, mercury, the-australian, the-west-australian | `s_dfb55e9559ee` | ev_0df1192410d4, ev_d18cd1f466bf, ev_092f2c09ce73, ev_960124bbf085, ev_da46348b0a00 | legacy right: split headlines share wording (Jaccard 1.00) |
| 13 | Mother killed as tree falls on holiday home | advertiser, daily-telegraph, mercury, smh, the-age, the-west-australian | `s_09e91b4bfc0f` | ev_6ad4a8d85dff, ev_72f790da8336, ev_d1ce067ed3d2, ev_6dcabf84ffff, ev_09f9f8d186b1, ev_c4ea504aeabc | legacy right: split headlines share wording (Jaccard 1.00) |
| 14 | Sydney’s great income divide: The areas where wages lag across the city | smh, the-age | `s_9de20841a7ef` | ev_ab65b148596f, ev_32d35b4d7282 | legacy right: same-owner/syndicated copies of one story |
| 15 | Iran war exposed US weaknesses an adversary like China could exploit, secret military report finds | smh, the-age, the-australian | `s_974cec562884` | ev_7b50da7a9ab7, ev_e498c8bb167e, ev_9aa2185af974 | legacy right: split headlines share wording (Jaccard 1.00) |
| 16 | NFL: These seven Australians are in contention for a rare Super Bowl appearance | herald-sun, mercury, the-australian | `s_3477907d6c20` | ev_a7b7dd8bdeff, ev_50a22bc1c96d, ev_d4c2a9d02573 | legacy right: same-owner/syndicated copies of one story |
| 17 | Borderline banter | smh, the-age | `s_b33c0b13c560` | ev_f97e43f10361, ev_0d397e42bbc4 | legacy right: same-owner/syndicated copies of one story |
| 18 | Is this mascarpone and pancetta number the world’s fanciest cob loaf? | smh, the-age | `s_1025a86023c7` | ev_286a94183f35, ev_f4de56aff9ac | legacy right: same-owner/syndicated copies of one story |
| 19 | Ex-AFL player and anti-violence advocate charged over alleged one-punch attack | smh, the-age, the-west-australian | `s_d3a9e4e1043c` | ev_5e31e100fa97, ev_b4c5b298c6a5 | legacy right: audit marks legacy card pure; event2b split a true group |
| 20 | Woolworths unleashes grocery fire sales as cyber attack losses climb to $1.1bn | the-australian, the-west-australian | `s_18a1fd4a1d9d` | ev_a9555624666e, ev_f028711ac68a | event2b right: audit marks legacy outlet row wrong (the-west-australian) |
| 21 | Take a superhero movie. Add a Jumanji. That’s the winning offering this Boxing Day in cinemas | smh, the-age | `s_bc6f7823d75d` | ev_c5d057e9a4e3, ev_70212bddbe25 | legacy right: same-owner/syndicated copies of one story |
| 22 | Sydney Roosters 2027 scouting report: Best 19, rookies to watch, will mass exodus cloud title defence? | daily-telegraph, herald-sun | `s_6e975d4fb14c` | ev_9bd30602e0f2, ev_fd3323bf0e2a | legacy right: same-owner/syndicated copies of one story |
| 23 | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | advertiser, courier-mail, daily-telegraph, herald-sun, mercury | `s_fa2b600db2bf` | ev_5fb2147cd5f7, ev_6eb2c88a6b2c, ev_5768efcb5bb6, ev_d1247fdf03ae, ev_f6adc3cdc3c5 | legacy right: same-owner/syndicated copies of one story |
| 24 | Australians in Cuba deliver message of condemnation | smh, the-age, the-west-australian | `s_e07d76c1652b` | ev_72134453db0c, ev_453da796cb77, ev_857ea5991994 | legacy right: split headlines share wording (Jaccard 1.00) |
| 25 | Hamilton has been a global hit. But it’s not allowed to tour one of the world’s biggest markets | smh, the-age | `s_88cbcd5aec20` | ev_842051376099, ev_e62a5f5ebb21 | legacy right: same-owner/syndicated copies of one story |
| 26 | Australian sheep farmers plead for Anthony Albanese to intervene over looming US lamb tariffs | afr, the-west-australian | `s_34ed595d863a` | ev_4a13a45b7a46, ev_85e20f13e303 | legacy right: audit marks legacy card pure; event2b split a true group |
| 27 | US launches strikes on Cuba in a major escalation | afr, courier-mail, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-australian, the-west-australian | `s_d1176784c2f5` | ev_5c97da80c672, ev_600afde381b6, ev_f2a49179bb71, ev_a44e155417ff, ev_a4adaa275a73, ev_60cf2285fa64, +8 more | legacy right: audit marks legacy card pure; event2b split a true group |
| 28 | Aiden Markram faces sanction after thrown bat hits England fan in Centurion crowd | courier-mail, guardian-au, the-australian, the-west-australian | `s_706473562a94` | ev_1923ca2ead41, ev_4841b1a69028 | legacy right: audit marks legacy card pure; event2b split a true group |
| 29 | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc | advertiser, herald-sun, the-west-australian | `s_7a8078df5141` | ev_6339627e91a3, ev_f8e72d1d02d6 | legacy right: audit marks legacy card pure; event2b split a true group |
| 30 | Arrest made after body found in home | canberra-times, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-west-australian | `s_550d54228427` | ev_3502b6ef95a2, ev_64e1c19f1d5b, ev_eb27c5433084, ev_3212ea07f63f, ev_3b14f3b78bf1, ev_24d891eafbda, +2 more | event2b right: audit marks legacy outlet row wrong (herald-sun, mercury) |
| 31 | D-Day for David Jones: Nine stores lost as mass closures begin | advertiser, courier-mail, daily-telegraph, herald-sun, smh, the-age, the-australian, the-west-australian | `s_a34dd973d86a` | ev_b70f31f18f41, ev_7c19684f1230, ev_06cd06433dd3, ev_dfada313048f, ev_74f7548bcc29, ev_c8f312ba177e, +7 more | event2b right: audit marks legacy outlet row wrong (the-australian, herald-sun) |
| 32 | They didn’t know many of their neighbours before a fire destroyed their home. Now they have hugged everyone in town | smh, the-age | `s_afd2d422c0bf` | ev_555e7654448b, ev_0ce31a7208ab | legacy right: same-owner/syndicated copies of one story |
| 33 | Why I’ll ignore the Christmas ‘bloat’ warnings and aim to eat 47 roast potatoes | smh, the-age | `s_1c53d745cef4` | ev_611436955784, ev_0678952d62e8 | legacy right: same-owner/syndicated copies of one story |
| 34 | New year, new rules: Thousands at stake in the 2027 shake-up | courier-mail, daily-telegraph | `s_caacf3270cd8` | ev_669a650cc183, ev_63443ad64bfd | legacy right: same-owner/syndicated copies of one story |
| 35 | The Japanese star who moved his life – and dogs – for A League shot | advertiser, mercury | `s_68c48ac3cdbe` | ev_f38694adc48f, ev_2a884ff7d9d6 | legacy right: same-owner/syndicated copies of one story |
| 36 | ‘Not completely happy’: Cameron Bancroft reacts to Sydney Thunder retiring him out | advertiser, daily-telegraph, herald-sun, smh, the-age, the-australian, the-west-australian | `s_bbb1d98a5e64` | ev_3556ad1082aa, ev_0749059ffdd7 | legacy right: split headlines share wording (Jaccard 1.00) |
| 37 | The best places to watch Sydney’s NYE fireworks | daily-telegraph, smh, the-age, the-west-australian | `s_85b284df4d0b` | ev_57ef773c6a42, ev_f75952028548, ev_5d6e7506f908, ev_89219db27aed | legacy right: split headlines share wording (Jaccard 1.00) |
| 38 | Man charged after decorated police officer dies in foot chase | smh, the-age | `s_738be04c9bb7` | ev_c9ba80bd4e3f, ev_ec08983201f9 | legacy right: same-owner/syndicated copies of one story |
| 39 | What I Know About: The year’s most-read interviews | smh, the-age | `s_9c52eab16e14` | ev_6c3c03a5fd34, ev_74c428ad09e2 | legacy right: same-owner/syndicated copies of one story |
| 40 | Organised retail gangs shift tactics to target toys and meat in Christmas surge | advertiser, courier-mail, herald-sun, the-australian | `s_83a8706f1710` | ev_1f528edbc6bd, ev_44cb5cb321f5, ev_85f1aaa9a7e1, ev_c8b10694be6d | legacy right: same-owner/syndicated copies of one story |

## Known broken chips after deployed data refresh (2026-12-29T16:32:45Z)

- Matt Renshaw: known broken for s_f0536a87ff23 (Renshaw to miss Boxing Day Test, replacement locked in) on deployed data; expected valid chip Matt Renshaw is missing; reason: live collection re-grouped the card and the current chip selector returns Pat Cummins and Boxing Day Test; expected outlet count 8.
- Havana: known broken for s_9ad8e98f081b (Donald Trump confirms US military launched precision strike on Cuba) on deployed data; expected valid chip Havana is missing; reason: live collection re-grouped the card and the current chip selector returns Donald Trump and US-Cuba; expected outlet count 11.
- Havana / Donald Trump: known broken subject drift for s_9ad8e98f081b (Donald Trump confirms US military launched precision strike on Cuba) on deployed data; reason: live collection re-grouped the card and the current chip selector returns US-Cuba, not Havana; expected outlet count 11.
- Socceroos / Tony Popovic: known broken subject drift for s_6c2cb0e54f84 (Tony Popovic departs as Socceroos head coach role after two years in charge) on deployed data; reason: live collection re-grouped the card and the current chip selector returns Football Australia and Tony Popovic, not Socceroos; expected outlet count 9.
- Todd Murphy: known broken for s_05f4c9819910 (Boland and Carey bring the MCG to its feet) on deployed data; reason: live collection added a Todd Murphy article to this card and the current chip selector displays Todd Murphy under the Round 45 subject rule; expected outlet count 5.

## Known broken deployed DOM render entries (2026-12-29T16:32:45Z)

- US-Cuba: known broken for s_9ad8e98f081b (Donald Trump confirms US military launched ‘precision strike’ on Cuba) on deployed data; rendered chip is not in headline or first detail line and has fewer than 2 tokens; reason: live main collection data drift, not changed by this branch; expected outlet count 11.
- Jarman Impey: known broken for s_3005130a6961 (AFL star feared missing after boat horror in Murray River) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 9.
- Wellington: known broken for s_b96cc2d34d57 (Ten-man Phoenix beat Victory to go top of A-League Men) on deployed data; rendered chip has fewer than 2 tokens; reason: live main collection data drift, not changed by this branch; expected outlet count 2.
- Anthony Albanese: known broken for s_b57f6e7b449e (US launches strikes on Cuba in a major escalation) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 9.
- Donald Trump: known broken for s_b57f6e7b449e (US launches strikes on Cuba in a major escalation) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 9.
- Riverland: known broken for s_aa0b633ad4f7 (Holiday horror as family run over by Jeep) on deployed data; rendered chip has fewer than 2 tokens and is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 8.
- Football Australia: known broken for s_6c2cb0e54f84 (Tony Popovic departs as Socceroos head coach role after two years in charge) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 9.
- Cooma: known broken for s_4559182043ba (Arrest made after body found in home) on deployed data; rendered chip has fewer than 2 tokens and is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 9.
- Altona Pier: known broken for s_46ebbfdc910b (Horror moment young man killed in ute fall caught on camera) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 10.
- 25 per cent: known broken for s_0f492d6218fe (Women and young voters desert Labor as Newspoll exposes deep Anthony Albanese slide) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 5.
- Todd Murphy: known broken for s_05f4c9819910 (Boland and Carey bring the MCG to its feet) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 5.
- Manchester United: known broken for s_6de5cdaacd12 (Rashford snaps goal drought to lift Man United) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 4.
- Acacia Ridge: known broken for s_ec44630ac263 (Police hunt rider after tunnel escape) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 7.
- Sunnybank Hills: known broken for s_ec44630ac263 (Police hunt rider after tunnel escape) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 7.
- Kyiv Opera House: known broken for s_286b549b59f3 (The theatre was bombed, but Ukraine’s Christmas show will go on) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 3.
- Pat Cummins: known broken for s_f0536a87ff23 (Renshaw to miss Boxing Day Test, replacement locked in) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 8.
- Diggers Rest: known broken for s_b6faba34045a (Alleged Xmas intruder rescued after chase) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 7.
- Anthony Albanese: known broken for s_7231eb426798 (US launches strikes on Cuba in a major escalation) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 9.
- Donald Trump: known broken for s_7231eb426798 (US launches strikes on Cuba in a major escalation) on deployed data; rendered chip is not in card headline or first detail line; reason: live main collection data drift, not changed by this branch; expected outlet count 9.
- Havana / Donald Trump: known broken subject drift for s_7231eb426798 (US launches strikes on Cuba in a major escalation); current chip selector returns Anthony Albanese and Donald Trump, not Havana; reason: live main collection data drift, not changed by this branch; expected outlet count 9.
