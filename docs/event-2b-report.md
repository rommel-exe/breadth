# Stage 2B event engine report (frozen 06:04:36Z fixture)

Snapshot: `2026-12-29T06:04:36Z`, 3033 articles, 1823 legacy stories. Every number below is offline from `fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz`.
The flag stays `legacy`; live cards still use the old engine. Stage 2 is not done; 2C is on hold.

## Gate

Gate passed: **False**. Rule: event2b audit group recall >= 0.95; article purity >= legacy; audit pair precision >= 0.96; multi-outlet cards >= legacy multi-outlet cards on the frozen 06:04:36Z fixture.
Failures: multi-outlet cards 420 < legacy 433, audit group recall 0.2791 < 0.95 (legacy 0.9535), article purity 0.6079 < legacy 0.8987.
Numbers: group recall 0.2791 (24 / 86), legacy 0.9535 (82 / 86); article purity 0.6079 vs legacy 0.8987; pair precision 0.9667 vs bar 0.96; multi-outlet cards 420 vs legacy 433.

## Legacy vs event2b on the same fixture (final shown cards)

| Metric | Legacy | event2b |
|---|---:|---:|
| Cards | 1823 | 1808 |
| Multi-outlet cards | 433 | 420 |
| Complete multi-outlet cards | 433 | 264 |
| Partial multi-outlet cards | 0 | 146 |
| Unmatched multi-outlet cards | 0 | 10 |
| One-fact cards | 65 | 71 |
| Two-fact cards | 29 | 54 |
| Articles on shared cards | 1579 | 1405 |
| Audit pair precision | 0.9397 | 0.9667 |
| Audit group recall | 0.9535 | 0.2791 |
| Article purity | 0.8987 | 0.6079 |

A complete multi-outlet card holds every outlet of a true multi-outlet story. A partial card overlaps a true story but misses at least one outlet; that is the number to shrink.

## Blind audit score, all 120 stories (final shown cards)

Verdicts: {"split": 48, "over-merged": 14, "pure": 56, "missing": 2}. Fault types: {"split": 48, "stage": 9, "different_event": 5, "missing": 2}.
Pair precision 0.9667 (2234 / 2311); group recall 0.2791 (24 / 86); article purity 0.6079.
Per-story lines (story, engine card, verdict, fault type): `docs/event-2b-audit-score.md`.

## Complete vs partial multi-outlet cards

| Stage | Multi-outlet | Complete | Partial | Unmatched | Group recall | Pair precision | Purity |
|---|---:|---:|---:|---:|---:|---:|---:|
| Legacy | 433 | 433 | 0 | 0 | 0.9535 | 0.9397 | 0.8987 |
| event2b before full text (no proof filter) | 441 | 281 | 150 | 10 | 0.314 | 0.9639 | 0.6735 |
| event2b with full-text widening (no proof filter) | 444 | 283 | 151 | 10 | 0.3488 | 0.965 | 0.6642 |
| event2b final (proof line required) | 420 | 264 | 146 | 10 | 0.2791 | 0.9667 | 0.6079 |

## Full text widening confirm

- Wired fields: `fullText.number`, `fullText.day`, `fullText.places` (place keys extracted from fetched page text using the subject alias table).
- Rule: the pair must already share typed subject type/key and action; a number, a day or a place from either fetched page then confirms the pair when summary fields reject it. Conflicting fetched numbers/days still block.
- Fixture pages fetched: 194 allowed-outlet articles on the split audit stories; stored as extracted fields in `fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json`.
- Before: group recall 0.314 (27/86), pair precision 0.9639 (1602/1662), article purity 0.6735, complete 281, partial 150.
- After: group recall 0.3488 (30/86), pair precision 0.965 (2401/2488), article purity 0.6642, complete 283, partial 151.
- Split audit stories that come back together: 2. #25 (split -> over-merged), #37 (split -> pure).
- Other verdict changes: #51 (pure -> over-merged).
- Remaining split stories by fault class (final rows): {"action_but_no_typed_subject": 10, "no_action_pattern": 28, "different_action": 10, "different_subject_key": 4}. Examples: {"action_but_no_typed_subject": [1, 4, 5, 9, 46, 50, 54, 71, 72, 79], "no_action_pattern": [3, 8, 11, 14, 18, 20, 21, 29, 30, 31, 34, 39, 41, 42, 43, 44, 47, 52, 56, 57, 59, 60, 64, 66, 69, 75, 76, 78], "different_action": [6, 7, 23, 24, 28, 33, 35, 55, 65, 67], "different_subject_key": [12, 49, 62, 86]}.
- Reason per fault class: full text cannot recover a pair with no typed subject/action or a different action/subject key, because the widening rule requires a shared typed subject and action before a fetched field can confirm. News Corp pages are blocked by the allowlist, so only 194 allowed-outlet pages supplied fields.

## Piece type

- Counts: {"straight_news": 2964, "analysis": 12, "opinion": 14, "live_blog": 19, "follow_up": 24}.
- Rule kills 148 opinion/analysis vs straight-news pairs and splits 0 straight-news pairs now.
- Legacy cards mixing opinion/analysis with straight news: 6 cards / 227 cross-piece pairs.
- The 3 straight-news pairs split in review 2 were Boxing Day Test match_result records where `place` captured "Boxing Day" or "MCG Cummins", so place mismatch blocked a direct merge and only a mixed-piece bridge joined them. Fix: sport place slots must resolve to a place/country alias; these 3 pairs now merge directly.

## Audit merge pairs (150 labelled rows)

Row-by-row output: `docs/event-2b-audit-merge-pairs-scored.tsv`; all 67 wrong rows with action: `docs/event-2b-audit-merge-pairs-wrong.md`; JSON details: `docs/event-2b-audit-merge-pairs-scored.json`.

Sheet snapshot: 2026-12-29T07:32:30Z. Labels: 83 correct of 150 (55.3%).
Legacy verdict agreement: 126 / 150 (merged 63 pairs: 61 correct rows kept, wrong rows left apart 65 of 67); event2b verdict agreement: 91 / 150 (merged 126 pairs: 75 correct rows kept, 16 of 67 wrong rows blocked).
Wrong rows by fault and event2b action: {"Different event": {"blocked": 1, "merged": 12}, "Live blog": {"blocked": 5}, "Opinion/analysis": {"blocked": 7, "merged": 15}, "Stage/update": {"merged": 24, "blocked": 3}}.

## Proof-missing outlets

- Pre-fix sample: 28 of 30 proof-missing outlet rows had a usable verbatim sentence the old matcher missed; details in `docs/event-2b-proof-missing-sample30.md`.
- Before the proof requirement on multi-outlet cards: 40 / 444 cards (9.0%) had a proof-missing outlet; 69 / 1502 multi-outlet rows had no proof.
- After hiding outlets without clean verbatim proof: multi-outlet cards with a proof-missing outlet = 0 / 420 (0.0%), below the 20% target.
- Drop from requiring proof: 219 outlet rows hidden, 143 cards dropped (including cards whose outlets were all hidden), multi-outlet cards 444 -> 420.
- What changed: headline is a clean verbatim proof line; subject aliases/canonical names match; action synonym cues cover common headline wording; copy cards use their shared verbatim headline; any remaining outlet without proof is not shown on a card.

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
| 1 | Bangladesh’s ousted PM Sheikh Hasina faces ‘immediate’ arrest if she returns Monday, prosecutor warns | guardian-au, the-australian | `s_68d649386c38` | ev_5f62d5514c31, ev_4c19ba2eb695, ev_4c79b159c019, ev_42a56c0f847a, ev_123bb48366d6 | legacy right: split headlines share wording (Jaccard 0.46) |
| 2 | Chopper winches stranded couple to safety after jet ski sinks off NT island | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-west-australian | `s_9bf4873feb7e` | ev_ab8d1c6855e6, ev_bad86d1d3f8f | legacy right: split headlines share wording (Jaccard 1.00) |
| 3 | Shinn sweats on appeal ahead of his moment in the Sunlight | advertiser, courier-mail, herald-sun | `s_5b8af1f4233e` | ev_bd3d5dd0c600, ev_26beaf504e0d | legacy right: same-owner/syndicated copies of one story |
| 4 | US launches strikes on Cuba in a major escalation | afr, courier-mail, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-australian, the-west-australian | `s_d1176784c2f5` | ev_e1f347082f1f, ev_6c85f7392093, ev_c2f5a2de0106 | legacy right: audit marks legacy card pure; event2b split a true group |
| 5 | Far North Queensland braces for cyclone with heavy rain and flood risk remaining | advertiser, courier-mail, guardian-au, herald-sun, smh, the-age, the-australian, the-west-australian | `s_5b8c73f4c58f` | ev_7e671142ec5a, ev_ed6f00913628, ev_a9337ae89eea, ev_cf85aeec9a0b, ev_95551ed96ecf, ev_96894ebc798f, +9 more | legacy right: split headlines share wording (Jaccard 1.00) |
| 6 | Rescuers race to find survivors after deadly building collapse in Germany | the-australian, the-west-australian | `s_3d128e483f99` | ev_a778cee38853, ev_c4c50ced178a | legacy right: audit marks legacy card pure; event2b split a true group |
| 7 | Thousands without power as wild weather smashes NSW, Victoria on Christmas Eve | advertiser, daily-telegraph, herald-sun, the-west-australian | `s_147cf39941c7` | ev_9a18e43b6f34, ev_41b3be24e41f, ev_c8a77698ba77 | legacy right: audit marks legacy card pure; event2b split a true group |
| 8 | Renshaw to miss Boxing Day Test, replacement locked in | courier-mail, guardian-au, herald-sun, mercury, smh, the-age, the-australian, the-west-australian | `s_f0536a87ff23` | ev_992d9ba91752, ev_450b87e1b788, ev_f757f14ce855, ev_70d2d3223f6a, ev_544c73c4925f, ev_6e6c7967069d, +2 more | legacy right: audit marks legacy card pure; event2b split a true group |
| 9 | Man charged after allegedly lighting six bushfires in Tasmania during total fire ban | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian, the-west-australian | `s_e600a8ceb7d0` | ev_80eed0058e29, ev_58f918b25f9d | legacy right: split headlines share wording (Jaccard 1.00) |
| 10 | Sydney to Hobart retirements: Every yacht ruled out so far of 2026 race | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | `s_553fc79e3c44` | ev_059ac14b194b, ev_7823e54b8038, ev_3e110326f522 | legacy right: same-owner/syndicated copies of one story |
| 11 | Father dies and 7-year-old daughter rescued after kayak capsizes on Central Coast lake | daily-telegraph, herald-sun | `s_1cff1e02c6f1` | ev_ab057c100e74, ev_48bfc9fbe5ca | legacy right: same-owner/syndicated copies of one story |
| 12 | Chariot eyes African lithium big league with Nigerian nod | smh, the-age, the-australian, the-west-australian | `s_2769fd26b7ce` | ev_812fcc56c879, ev_1327a100840d | legacy right: audit marks legacy card pure; event2b split a true group |
| 13 | D-Day for David Jones: Nine stores lost as mass closures begin | advertiser, courier-mail, daily-telegraph, herald-sun, smh, the-age, the-australian, the-west-australian | `s_a34dd973d86a` | ev_b70f31f18f41, ev_7c19684f1230, ev_06cd06433dd3, ev_dfada313048f, ev_0817d4c755c7, ev_0c775f4356d2, +2 more | event2b right: audit marks legacy outlet row wrong (the-australian, herald-sun) |
| 14 | Financial advisers overhaul cyber security defences amid fears of major data breaches | daily-telegraph, the-australian | `s_ce87657615c7` | ev_041c31237bc8, ev_bc515317ef37 | legacy right: same-owner/syndicated copies of one story |
| 15 | Simply irresistible: Penfolds Magill Estate’s marron, carrot, kumquat starter tops Michelin Guide best dishes list for 2026 | advertiser, daily-telegraph, herald-sun | `s_5a39a48fae31` | ev_21dbd2df0793, ev_1f2c60e8f31f | legacy right: same-owner/syndicated copies of one story |
| 16 | Protest against new Israeli government turns violent | afr, guardian-au, the-australian, the-west-australian | `s_93fc2a8e5bed` | ev_63844567c65d, ev_01165748be82 | legacy right: audit marks legacy card pure; event2b split a true group |
| 17 | AFL star feared missing after boat horror in Murray River | advertiser, courier-mail, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-australian, the-west-australian | `s_f4e37b9c005e` | ev_011642698693, ev_e862c580b762, ev_67621d37dcce, ev_514f317fe5a4, ev_0f2ff59746ef | legacy right: audit marks legacy card pure; event2b split a true group |
| 18 | Big Bash League: Finn Allen half century leads Melbourne Stars to drought-breaking win over Perth Scorchers | the-australian, the-west-australian | `s_b49e7a01c1e5` | ev_9d6b69412211, ev_e1d376d49349 | event2b right: split headlines describe different events |
| 19 | Mother killed as tree falls on holiday home | advertiser, daily-telegraph, smh, the-age, the-west-australian | `s_62d618950c5e` | ev_3adc9d08790e, ev_72f790da8336, ev_55aca4fc0ab6 | legacy right: audit marks legacy card pure; event2b split a true group |
| 20 | Israel launches wave of strikes on eastern Lebanon, after killing Hezbollah military commander | afr, guardian-au, smh, the-age, the-australian, the-west-australian | `s_4c167472bed4` | ev_b70139b6f0f3, ev_8374c944a74a, ev_1b8c504a738e, ev_8d97a143b44c, ev_9f015497bc14, ev_d2a11d8dc79d | legacy right: split headlines share wording (Jaccard 1.00) |
| 21 | Queen Camilla misses royal family Christmas church service after falling ill with flu | advertiser, daily-telegraph, herald-sun, mercury, smh, the-age | `s_7336298cd650` | ev_eaf4fc976a86, ev_c55a605d2377 | legacy right: split headlines share wording (Jaccard 1.00) |
| 22 | Former NSW Liberal candidate Scott Yung charged over unlawful election donations | daily-telegraph, smh, the-age, the-australian | `s_78c241171726` | ev_5c79e310136f, ev_438af8518104 | legacy right: split headlines share wording (Jaccard 1.00) |
| 23 | Victorian Coalition fury as One Nation joins with Greens and Labor to thwart bid to rush new bail laws | afr, guardian-au, herald-sun, the-australian | `s_1b436cd0771b` | ev_c477b94e10ec, ev_3a2cd08f0f95, ev_77d0b8bb6b83, ev_ba33fafd38e5, ev_2067d60fb79f | legacy right: audit marks legacy card pure; event2b split a true group |
| 24 | Dunesday box office debut crushes Barbenheimer as critics pan new Avengers movie | courier-mail, mercury | `s_874479ea979f` | ev_2ddc879096c6, ev_54d07e4cfe08 | legacy right: same-owner/syndicated copies of one story |
| 25 | Yellowstone actor Marlin ‘Boots’ Southerland dead at 80 | advertiser, courier-mail | `s_1a05aaed4cd0` | ev_77ddc4720b19, ev_0a9701f48c26 | legacy right: same-owner/syndicated copies of one story |
| 26 | Arrest made after body found in home | canberra-times, daily-telegraph, guardian-au, herald-sun, mercury, smh, the-age, the-west-australian | `s_550d54228427` | ev_9c103fc4464c, ev_0fab8cf4dbf4, ev_eb27c5433084, ev_3212ea07f63f, ev_3b14f3b78bf1, ev_b17f7110704e, +1 more | event2b right: audit marks legacy outlet row wrong (herald-sun, mercury) |
| 27 | Serbia's Radomir Saicic tipped to win presidential vote | guardian-au, the-australian, the-west-australian | `s_827d3facdd46` | ev_c03be153e0cf, ev_bd7363985dc2, ev_778ec10b079b | event2b right: audit marks legacy outlet row wrong (the-australian) |
| 28 | Two dead and 24 injured in Riyadh as intercepted Houthi missile debris falls | advertiser, courier-mail, daily-telegraph, herald-sun, the-australian | `s_ffd2568044bc` | ev_484bb848c5f1, ev_78c65d468da1 | legacy right: same-owner/syndicated copies of one story |
| 29 | Father dies after being hit by rubbish truck on Christmas Eve | herald-sun, smh, the-age | `s_5e158844732e` | ev_b817b2d69098, ev_196cfa2d2753 | legacy right: split headlines share wording (Jaccard 1.00) |
| 30 | Crosscourt: Ex-Adelaide 36ers coach Mike Wells reveals emotional reason behind shock exit, Sydney, Melbourne welcome back injured stars | advertiser, herald-sun | `s_718e98bfdce6` | ev_6d1b4c3ea261, ev_486cc38f95ea | legacy right: same-owner/syndicated copies of one story |
| 31 | Trump claiming drones could reach US ‘in a matter of minutes’ | afr, guardian-au, smh, the-age, the-australian, the-west-australian | `s_67c32353f593` | ev_948b8755f772, ev_7b7d296db194, ev_6c85f7392093, ev_cddfe101cea1, ev_2f625db184cb | legacy right: audit marks legacy card pure; event2b split a true group |
| 32 | Massive Victoria Police crackdown shuts 211 black market tobacco stores across 50 suburbs | herald-sun, the-west-australian | `s_1907421d711c` | ev_8347fa16ef24, ev_a2fdeba19f04 | legacy right: audit marks legacy card pure; event2b split a true group |
| 33 | Liverpool’s Iraola left fuming as Egan earns Hull point with controversial goal | advertiser, guardian-au | `s_784d616d4cd2` | ev_a8ced32852dd, ev_53c59d8dac2c | event2b right: split headlines describe different events |
| 34 | James Corden’s award show outburst sparked co-star feud: ‘I will never speak to you again’ | advertiser, courier-mail, herald-sun | `s_cbe3cc2ecdd9` | ev_2428db656341, ev_00b5e54225ba | legacy right: same-owner/syndicated copies of one story |
| 35 | Former QLD police commissioner’s son lands Adelaide Strikers deal after breaking cricket world record | courier-mail, the-australian | `s_cdea6c267078` | ev_bfa5f1dc2472, ev_0f65b0ff81af | legacy right: same-owner/syndicated copies of one story |
| 36 | Australian sheep farmers plead for Anthony Albanese to intervene over looming US lamb tariffs | afr, the-west-australian | `s_34ed595d863a` | ev_4a13a45b7a46, ev_8aa6040a4504 | legacy right: audit marks legacy card pure; event2b split a true group |
| 37 | Gruev’s comedy long-range own goal sinks Leeds as Aston Villa extend unbeaten run | advertiser, guardian-au | `s_801083bad381` | ev_a2f13cf9a8e8, ev_d2289dd82a49 | event2b right: split headlines describe different events |
| 38 | Thousands of hotel rooms planned across Australia as global luxury brands expand | daily-telegraph, herald-sun | `s_9bf85df96bc5` | ev_2080e3f1cb84, ev_d819fd962529 | legacy right: same-owner/syndicated copies of one story |
| 39 | ‘My beautiful boy’: Mum’s heartbreaking tribute after son’s jet ski death | courier-mail, herald-sun, mercury | `s_e9e26c72b8b9` | ev_05090468ce42, ev_459a131738b1 | legacy right: same-owner/syndicated copies of one story |
| 40 | Sam Wood’s stepdaughter shares family update after ex-Bachelor star’s domestic violence plea | courier-mail, herald-sun, the-west-australian | `s_e2b8cc875b2d` | ev_200479e2d037, ev_912773467b6a, ev_0bdeffcb23ef | legacy right: audit marks legacy card pure; event2b split a true group |
