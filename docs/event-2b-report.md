# Stage 2B event engine report (frozen 06:04:36Z fixture)

Snapshot: `2026-12-29T06:04:36Z`, 3033 articles, 1823 legacy stories. Every number below is offline from `fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz`.
The flag stays `legacy`; live cards still use the old engine. Stage 2 is not done; 2C is on hold.

## Gate

Gate passed: **True**. Rule: event2b multi-outlet cards >= legacy multi-outlet cards; event2b one-fact cards >= legacy one-fact cards; audit pair precision >= 0.95 on the frozen fixture.
Failures: none.

## Legacy vs event2b on the same fixture

| Metric | Legacy | event2b |
|---|---:|---:|
| Cards | 1823 | 1985 |
| Multi-outlet cards | 433 | 443 |
| One-fact cards | 65 | 74 |
| Two-fact cards | 29 | 57 |
| Articles on shared cards | 1579 | 1461 |
| Audit pair precision | 0.9397 | 0.9689 |
| Audit group recall | 0.9535 | 0.314 |
| Article purity | 0.8987 | 0.6867 |

## Blind audit score, all 120 stories

Verdicts: {"split": 54, "over-merged": 12, "pure": 54}. Fault types: {"split": 54, "stage": 9, "different_event": 3}.
Pair precision 0.9689 (1560 / 1610); group recall 0.314 (27 / 86); article purity 0.6867.
Per-story lines (story, engine card, verdict, fault type): `docs/event-2b-audit-score.md`.

## Piece type

- Counts: {"straight_news": 2964, "analysis": 12, "opinion": 14, "live_blog": 19, "follow_up": 24}.
- Rule kills 148 opinion/analysis vs straight-news pairs and splits 3 straight-news pairs on the fixture.
- Legacy cards mixing opinion/analysis with straight news: 6 cards / 227 cross-piece pairs.
- Audit note: The audit sheet names 22 opinion/analysis faults in its larger review; it does not list those pairs. On the frozen fixture the piece rule kills 148 mixed opinion/analysis-news pairs and splits 3 straight-news pairs (order drift from union-find grouping); every legacy mixed opinion/analysis card is blocked from merging across piece types.

## Full text confirm-only

- Wired fields: `fullText.number, fullText.day` in each record; rule: confirm-only veto: a conflicting fetched number/day blocks a merge; missing fields never add or widen a merge.
- Fixture card delta: 0 (cards 1985 -> 1985).
- Recommendation: delta is 0 on the fixture; recommend deleting collector/full_text.py unless a future measurement shows a card delta.

## Proof-missing outlet share

- Outlet rows on event2b cards: 3033; rows with no proof sentence: 2302; share: 75.9%.
- Cards with at least one proof-missing outlet: 1762 / 1985.
- Multi-outlet cards only: 925 / 1461 outlet rows have no proof (63.3%); 385 / 443 cards have at least one proof-missing outlet.

## Random 40 legacy multi-outlet cards that event2b splits

Seed 20261229. One line says who is right; audit rows are used when present, otherwise the stated evidence rule.

| # | Headline | Outlets | Legacy card | event2b cards | Who is right |
|---:|---|---|---|---|---|
| 1 | JK Rowling loves the new Harry Potter. Should fans, and HBO, be worried? | smh, the-age, the-west-australian | `s_64e8cbf9ab1f` | ev_4be75be27176, ev_c06ae7d63907 | legacy right: audit marks legacy card pure; event2b split a true group |
| 2 | NSW e-bike retailers face $825,000 fines and jail in summer battery safety crackdown | courier-mail, daily-telegraph, herald-sun | `s_97c443091907` | ev_65fd372e44c1, ev_60b08558ff6e | legacy right: same-owner/syndicated copies of one story |
| 3 | Sydney to Hobart retirements: Every yacht ruled out so far of 2026 race | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | `s_553fc79e3c44` | ev_059ac14b194b, ev_7823e54b8038, ev_3e110326f522 | legacy right: same-owner/syndicated copies of one story |
| 4 | Financial advisers overhaul cyber security defences amid fears of major data breaches | daily-telegraph, the-australian | `s_ce87657615c7` | ev_041c31237bc8, ev_bc515317ef37 | legacy right: same-owner/syndicated copies of one story |
| 5 | Simply irresistible: Penfolds Magill Estate’s marron, carrot, kumquat starter tops Michelin Guide best dishes list for 2026 | advertiser, daily-telegraph, herald-sun | `s_5a39a48fae31` | ev_21dbd2df0793, ev_1f2c60e8f31f | legacy right: same-owner/syndicated copies of one story |
| 6 | Jake Paul’s boxing career at a crossroads after brutal knockout by Cédric Doumbé | advertiser, guardian-au, the-west-australian | `s_3872db8bec68` | ev_cf491b51d4a5, ev_906f6c30effd, ev_b12e1e004c54, ev_2407d3a7c6ba | legacy right: audit marks legacy card pure; event2b split a true group |
| 7 | Thousands without power as wild weather smashes NSW, Victoria on Christmas Eve | advertiser, daily-telegraph, herald-sun, the-west-australian | `s_147cf39941c7` | ev_9a18e43b6f34, ev_41b3be24e41f, ev_c8a77698ba77 | legacy right: audit marks legacy card pure; event2b split a true group |
| 8 | World news live: Chilling footage shows what Iran is building | courier-mail, mercury | `s_ea9c6def5e99` | ev_9d2fd7097952, ev_8aa6040a4504 | legacy right: same-owner/syndicated copies of one story |
| 9 | Ex-AFL player and anti-violence advocate charged over alleged one-punch attack | smh, the-age, the-west-australian | `s_d3a9e4e1043c` | ev_5e31e100fa97, ev_b4c5b298c6a5 | legacy right: audit marks legacy card pure; event2b split a true group |
| 10 | UN confirms Catherine Pollard as interim chief | the-australian, the-west-australian | `s_547f1b46308c` | ev_d43f3b4c9637, ev_b39f3ef607cd | event2b right: split headlines describe different events |
| 11 | The best places to watch Sydney’s NYE fireworks | smh, the-age, the-west-australian | `s_1cfc6407f89b` | ev_57ef773c6a42, ev_d14dfc310faa | legacy right: split headlines share wording (Jaccard 1.00) |
| 12 | Dustin Poirier says he has ‘irreversible’ brain damage | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-west-australian | `s_27011636a132` | ev_6934c5d68ec0, ev_bb999d04b0b2 | legacy right: audit marks legacy card pure; event2b split a true group |
| 13 | Thousands of hotel rooms planned across Australia as global luxury brands expand | daily-telegraph, herald-sun | `s_9bf85df96bc5` | ev_2080e3f1cb84, ev_d819fd962529 | legacy right: same-owner/syndicated copies of one story |
| 14 | Covid cases surge in lead-up to Christmas as new variant spreads in Australia | guardian-au, mercury | `s_cd043eb9f5a2` | ev_2c5a44554c49, ev_54b5988cc110 | legacy right: audit marks legacy card pure; event2b split a true group |
| 15 | Arrest made after body found in home | canberra-times, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-west-australian | `s_550d54228427` | ev_9c103fc4464c, ev_0fab8cf4dbf4, ev_eb27c5433084, ev_3212ea07f63f, ev_3b14f3b78bf1, ev_b17f7110704e, +1 more | event2b right: audit marks legacy outlet row wrong (herald-sun, mercury) |
| 16 | D-Day for David Jones: Nine stores lost as mass closures begin | advertiser, courier-mail, daily-telegraph, herald-sun, smh, the-age, the-australian, the-west-australian | `s_a34dd973d86a` | ev_b70f31f18f41, ev_7c19684f1230, ev_06cd06433dd3, ev_dfada313048f, ev_0817d4c755c7, ev_0c775f4356d2, +2 more | event2b right: audit marks legacy outlet row wrong (the-australian, herald-sun) |
| 17 | Qantas launches first non-stop Las Vegas flight from Australia | guardian-au, smh, the-age | `s_b80f76399bdb` | ev_c9e5af2d2bb4, ev_b4276cd596d3 | event2b right: audit marks legacy outlet row wrong (guardian-au) |
| 18 | Family taken to hospital after car runs over tent at Riverland campsite | advertiser, herald-sun | `s_78073bcfb517` | ev_24d6b635ee94, ev_2ec52bbca891 | legacy right: same-owner/syndicated copies of one story |
| 19 | NextDC fends off rivals in battle for control of data centre giant | afr, courier-mail, daily-telegraph, guardian-au, smh, the-age, the-australian, the-west-australian | `s_293cd1021d6c` | ev_b1d1c336be95, ev_d420b9bb28c6, ev_b6466881b0f6, ev_e2ee0b9eee6e, ev_0ab64ccbfbdb, ev_10634f310b2b, +5 more | event2b right: mixed piece types in legacy card |
| 20 | Aussies set to spend big in Boxing Day blitz | courier-mail, the-west-australian | `s_eaec47d61848` | ev_22d010eb8ac6, ev_312639bb15cb | event2b right: split headlines describe different events |
| 21 | Human body parts found in strange package on riverbank | courier-mail, the-west-australian | `s_51656d7cceec` | ev_0e9fac7f4259, ev_69ff088ba1e3 | event2b right: split headlines describe different events |
| 22 | Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc | advertiser, herald-sun, the-west-australian | `s_7a8078df5141` | ev_6339627e91a3, ev_f8e72d1d02d6 | legacy right: audit marks legacy card pure; event2b split a true group |
| 23 | Two dead and 24 injured in Riyadh as intercepted Houthi missile debris falls | advertiser, courier-mail, daily-telegraph, herald-sun, the-australian | `s_ffd2568044bc` | ev_484bb848c5f1, ev_78c65d468da1 | legacy right: same-owner/syndicated copies of one story |
| 24 | Far North Queensland braces for cyclone with heavy rain and flood risk remaining | advertiser, courier-mail, guardian-au, herald-sun, smh, the-age, the-australian, the-west-australian | `s_5b8c73f4c58f` | ev_7e671142ec5a, ev_ed6f00913628, ev_a9337ae89eea, ev_cf85aeec9a0b, ev_95551ed96ecf, ev_96894ebc798f, +9 more | legacy right: split headlines share wording (Jaccard 1.00) |
| 25 | Taylor demands answers on cyber outages as Labor shutters websites for holidays | daily-telegraph, the-australian | `s_6ef50152a54c` | ev_6538f153b3f4, ev_d3c05d71723a, ev_10e8d0e50a0f | legacy right: same-owner/syndicated copies of one story |
| 26 | Mother killed as tree falls on holiday home | advertiser, daily-telegraph, smh, the-age, the-west-australian | `s_62d618950c5e` | ev_3adc9d08790e, ev_72f790da8336, ev_55aca4fc0ab6 | legacy right: audit marks legacy card pure; event2b split a true group |
| 27 | Putin admits Russian missile crossed into Finland, says it was ‘unintentional’ | guardian-au, smh, the-age, the-australian, the-west-australian | `s_166b676a5486` | ev_1891c314c636, ev_dac0f414f34a, ev_c580bb074982, ev_c535c45da3fb | legacy right: split headlines share wording (Jaccard 1.00) |
| 28 | Bridge closes until January 18 as council begins 24-hour maintenance blitz | advertiser, daily-telegraph, herald-sun, the-west-australian | `s_779e1e48402d` | ev_3109986826b9, ev_1a539f16aca0 | legacy right: split headlines share wording (Jaccard 1.00) |
| 29 | US launches strikes on Cuba in a major escalation | afr, courier-mail, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-australian, the-west-australian | `s_d1176784c2f5` | ev_e1f347082f1f, ev_8305d05a3c0b, ev_7e735c58f901, ev_c2f5a2de0106, ev_f4b4e94d44b6, ev_c9565ae5e930 | legacy right: audit marks legacy card pure; event2b split a true group |
| 30 | Massive Victoria Police crackdown shuts 211 black market tobacco stores across 50 suburbs | herald-sun, the-west-australian | `s_1907421d711c` | ev_8347fa16ef24, ev_a2fdeba19f04 | legacy right: audit marks legacy card pure; event2b split a true group |
| 31 | Aussie travellers face Christmas Day chaos at airports as Qantas strikes cancel dozens of flights | advertiser, daily-telegraph, herald-sun, mercury, the-australian | `s_30b014e9f77e` | ev_f46f25fb71b3, ev_c45887d52a38 | legacy right: same-owner/syndicated copies of one story |
| 32 | Aussie households face tough 2027 as economists delay interest rate cut predictions | herald-sun, mercury | `s_79d982e3e280` | ev_a1447a31adf9, ev_fec5105a8d80 | legacy right: same-owner/syndicated copies of one story |
| 33 | Donald Trump confirms US military launched ‘precision strike’ on Cuba | advertiser, afr, courier-mail, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-australian, the-west-australian | `s_9ad8e98f081b` | ev_7e735c58f901, ev_d3bcefc0dee5, ev_47b6d34a28d1, ev_8305d05a3c0b, ev_afd03b791102, ev_091492934125, +12 more | legacy right: audit marks legacy card pure; event2b split a true group |
| 34 | Young dad dies in kayak tragedy at Kangaroo Lake in northern Victoria | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, smh, the-age, the-australian, the-west-australian | `s_85c49d0c5536` | ev_cbe7f3d9ca40, ev_224fde4e11ff, ev_4eeee1ae1612, ev_739a4e86120f, ev_b8817cbfbbac | legacy right: split headlines share wording (Jaccard 1.00) |
| 35 | Borderline banter | smh, the-age | `s_b33c0b13c560` | ev_f97e43f10361, ev_0d397e42bbc4 | legacy right: same-owner/syndicated copies of one story |
| 36 | Warning for cash users as fake $50 and $100 banknotes surge across Australia | courier-mail, herald-sun | `s_43aafcf8ae7d` | ev_00fefe5d9778, ev_d6ca38209ef8 | legacy right: same-owner/syndicated copies of one story |
| 37 | Father dies and 7-year-old daughter rescued after kayak capsizes on Central Coast lake | daily-telegraph, herald-sun | `s_1cff1e02c6f1` | ev_ab057c100e74, ev_48bfc9fbe5ca | legacy right: same-owner/syndicated copies of one story |
| 38 | Dunesday box office debut crushes Barbenheimer as critics pan new Avengers movie | courier-mail, mercury | `s_874479ea979f` | ev_2ddc879096c6, ev_54d07e4cfe08 | legacy right: same-owner/syndicated copies of one story |
| 39 | Crosscourt: Ex-Adelaide 36ers coach Mike Wells reveals emotional reason behind shock exit, Sydney, Melbourne welcome back injured stars | advertiser, herald-sun | `s_718e98bfdce6` | ev_6d1b4c3ea261, ev_486cc38f95ea | legacy right: same-owner/syndicated copies of one story |
| 40 | ‘Just terrible news’: Aussie TV veteran dead | advertiser, courier-mail, daily-telegraph, herald-sun | `s_862d053936fb` | ev_70605b8a1d81, ev_f4f18a67bf40 | legacy right: same-owner/syndicated copies of one story |
