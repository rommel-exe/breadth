# Independent audit of the Stage 2B event engine (read-only)

Date: 2026-12-29. Auditor: independent read-only check. No repo edit, no commit, no push, no flag flip on the live site. I cloned `rommel-exe/breadth` into a separate scratch folder and wrote scratch output only. I set `BREADTH_EVENT_ENGINE=event2b` for the preview run, pointed its output at scratch, and read the resulting cards. I did not write any report into the repo clone.

Snapshot used: live `index.json` at `2026-12-29T07:32:30Z`, 1,856 live story cards, 3,114 articles across the shards. This is newer than the snapshot in `docs/event-2b-report.md` (`2026-12-29T06:34:35Z`, 1,836 stories, 3,068 articles). All numbers below are from the 07:32 snapshot unless stated.

The engine's own report is treated as a claim, not as evidence. Its hand-read merge sample was graded by the engine author; my samples were graded separately.

## 1. Running the new engine and reading its cards

The new engine produced:

- 3,114 article records.
- 1,300 full records (subject + action): 1,300 / 3,114 = **41.75%**.
- 355 groupable records: **11.40%**.
- 191 cards total: 130 single-outlet cards, **61 multi-outlet cards** (distinct outlet IDs).
- 16 cards with at least one agreed fact; 11 with two agreed facts.
- 355 articles appear in a card at all. **2,759 articles get no card** in `build_cards` output. The engine only emits cards for records that are groupable; non-groupable articles are not even single-outlet cards in this output.

Record reason codes on the 3,114 records:

| Reason code | Count |
|---|---:|
| `no_action_pattern` | 1,204 |
| `proof_sentence_missing` | 714 |
| `action_cue_but_no_typed_subject` | 519 |
| `ok` | 355 |
| `match_opponent_missing` | 154 |
| `subject_type_rejected` | 71 |
| `broad_place_single` | 47 |
| `election_person_ambiguous` | 27 |
| `generic_subject_rejected` | 20 |
| `strike_target_missing` | 3 |

Card-level reason codes: `single_outlet_no_group` 175, `ok` 16. Note that 45 of the 61 multi-outlet cards are same-owner copies (for example SMH and The Age carrying the same Nine article); only 16 multi-outlet cards have two or more owner groups, and those are exactly the 16 cards with agreed facts.

## 2. Hand-read proposed multi-outlet merges (150 pairs)

Sample: 150 cross-outlet pairs drawn randomly (seed 20261229) from all 536 cross-outlet pairs inside the engine's 61 multi-outlet cards. Each pair was read from stored titles and summaries. The sample is pair-weighted, so a large card contributes many pairs; that is the fair test of "proposed multi-outlet merges", because every proposed merge should be right.

Result: **83 correct, 67 wrong. Pair precision = 55.3%**. The engine's report claimed 100 / 100 = 100% on its own sample; I could not reproduce that. Its method took one pair per card per pass, so large or bad cards were under-sampled.

Wrong pairs by fault:

| Fault | Pairs | Share of 150 |
|---|---:|---:|
| Same event but different stage or update | 27 | 18.0% |
| Opinion or analysis piece merged with news (including explainer/colour/comment) | 22 | 14.7% |
| Different event | 13 | 8.7% |
| Live blog or rolling coverage mixed with a single report | 5 | 3.3% |
| Two unrelated people or places sharing a name | 0 | 0.0% |

The 67 wrong pairs are concentrated in only four cards: the two US-strike-on-Cuba cards (59 wrong pairs), the Sydney Christmas weather card (5), and the `missing_person/afl` card (3). The remaining sampled pairs in other cards were 40 / 40 correct, so the fault is not uniform: most cards are clean in this sample, while a few large anchor cards are badly over-merged.

Examples with quoted titles (all in the appendix):

- **Different stage/update:** `"Timing of US attack 'very questionable'"` (SMH) with `"Flight-Tracking Data Shows US Military Buildup Ahead of Reported Strikes on Cuba"` (The Australian); `"AFL star feared missing after boat horror in Murray River"` with `"Jarman Impey: Career-best year ends in tragedy as Hawthorn and AFL world lose inspiring leader"` (missing stage vs death/tribute stage).
- **Opinion/analysis merged with news:** `"US strikes on Cuba are yet another test for Australia's relations with an apparently indispensable ally | Donald Rothwell"` (Guardian) with `"New video shows moment of US strikes"` (The Age); `"WSJ Opinion: Calling It 'Phase One,' Donald Trump Orders a Military Strike on Cuba"` (The Australian) with `"'We're not finished': Trump warns Cuba against retaliating after US attack"` (SMH); `"Australian gas buyers face surprise geopolitical risk after Cuba strikes by Trump"` with `"What we know about the US strikes on Cuba"`.
- **Different event:** `"What we know about the US strikes on Cuba"` with `"ASX 200 climbs 51 points as banks and tech drive post-Christmas rally"` (The West Australian); `"Sydney shivers through coldest Christmas in 14 years as storms spark flash floods"` with `"Chaotic conditions level the field for Sydney to Hobart"` (The West Australian); `"Controversial 'Orphans Christmas' parties canned by wild weather..."` with `"Wild scenes as beachgoers lashed by massive wave at popular Sydney beach"`.
- **Live blog mixed with single report:** `"World news live blog: US strikes Cuban military and naval base"` (Herald Sun) with `"Australians in Cuba deliver message of condemnation"` (SMH); the same live blog with `"Explosions heard in Havana after US strike"`; `"World news live blog: US strikes Cuban military and naval base"` with `"Anthony Albanese breaks with Trump on Cuba in biggest foreign policy split in years"`.

Full verdict list with both titles is in Appendix A.

## 3. Hand-read recall: 150 live multi-outlet clusters

I read candidate multi-outlet clusters from the raw live shards and hand-verified the member titles. I excluded non-news duplicate content (lifestyle, sponsored, columns, previews) and old-engine cards that mixed unrelated events, so this test is generous to the new engine. I built a verified pool of 180 clean news clusters and took 150 (seed 150) from that pool. Each cluster has two or more outlets reporting the same happening.

Result on 150 clusters:

- **14 / 150 fully on one multi-outlet card** = 9.3% full recall.
- **136 / 150 split** = 90.7% split.
- 22 clusters were partially merged (at least two member articles on one card, other articles split off); 114 clusters got no multi-outlet card at all.
- Only 93 of the 574 articles in these clusters landed on the cluster's multi-outlet card.

For scale on all 443 old live multi-outlet story cards (not hand-verified, so not the audit sample): only 23 / 443 (5.2%) are fully on one new multi-outlet card; 68 / 443 (15.3%) have at least two member articles on a new multi-outlet card; 375 / 443 (84.7%) have no new multi-outlet card coverage.

Cluster-level primary split reason (engine reason codes where the engine gives one):

| Split reason | Clusters |
|---|---:|
| `no_action_pattern` | 41 |
| `proof_sentence_missing` | 38 |
| `action_cue_but_no_typed_subject` | 32 |
| `record_conflict` (groupable but different subject key / target / place / action; no engine reason code) | 8 |
| `subject_type_rejected` | 5 |
| `generic_subject_rejected` | 3 |
| `match_opponent_missing` | 3 |
| `broad_place_single` | 3 |
| `election_person_ambiguous` | 3 |

Article-level non-merged reasons across the 136 split clusters: `proof_sentence_missing` 153, `no_action_pattern` 135, `action_cue_but_no_typed_subject` 98, record conflicts 27, `match_opponent_missing` 20, `subject_type_rejected` 13, `broad_place_single` 12, `election_person_ambiguous` 11, `generic_subject_rejected` 6.

Representative split clusters (quoted):
- `no_action_pattern`: `"Fraser-McGurk unleashes another six-hitting blitz in Renegades win"` (5 outlets, 0 merged); `"Murphy strikes on home soil at the MCG"` (2 outlets, 0 merged); `"Composed Cotton leads revived 36ers past Wildcats in Christmas Eve clash"` (primary `proof_sentence_missing`, with matched action but no typed subject/opponent).
- `proof_sentence_missing`: `"Master Builders warns of deepening housing crisis amid massive shortfall"` (3 outlets, 0 merged); `"Dog slashed with machete during wild brawl in Orange, NSW"` (4 outlets, 0 merged); `"VietJet Australia's first plane arrives to take on Qantas and Virgin"` (3 outlets, 0 merged).
- `action_cue_but_no_typed_subject`: `"Fraser-McGurk unleashes another six-hitting blitz in Renegades win"`; `"Credit card details of more than 18,000 Electrolux customers stolen"` (2 outlets, 0 merged); `"Christmas Day king tide inundates Brisbane bayside and coastal streets"` (2 outlets, 0 merged).
- `record_conflict`: `"Protest against new Israeli government turns violent"` (0 / 5; The Australian records Benjamin Netanyahu while others do not, key/alias conflict); `"Battery blaze grounds EV truck fleet, $28m wiped off shares"` (4 / 9; `fire/sydney` vs `fire/moorebank`); `"Aussie travellers face Christmas Day chaos at airports as Qantas strikes cancel dozens of flights"` (3 / 6; same `strike_dispute/qantas` but split by day/place/other front) ; `"'Pretty scary': Sydney Sixers spinner Jafer Chohan suffers facial fracture after sickening SCG collision with teammate"` (2 / 9; `injury/jafer_chohan` vs `crash/jafer_chohan` vs `crash/bbl`).
- `subject_type_rejected`: `"Liverpool's Iraola left fuming as Egan earns Hull point with controversial goal"` (0 / 2); `"Police officers allegedly assaulted, tasered and hit by a stolen car..."` (0 / 2); `"NSW cracks down on driver's licence demerit point scammers"` (0 / 2).

Full list of the 150 clusters with merged/total and primary reason is in Appendix B.

## 4. Hostile cases

All five probes failed on live data and/or on direct `event.py` probes:

1. **Same event with no shared nouns.** Live example: `"EV truck catches fire after firm scores $26.1m taxpayer grant"` (Advertiser) and `"EV company Janus pulls trucks off the road after 'thermal event'"` (AFR) are the same Janus Electric battery-fire event, but the first gets `action_cue_but_no_typed_subject` and the second lands on `fire/moorebank`; they never merge. Synthetic probe: `"Man dies after tree falls on holiday home near Daylesford."` (death/Daylesford) and `"Mother killed when gum tree crashes onto weekend house."` (`action_cue_but_no_typed_subject`) split. The engine requires the same canonical subject key, so paraphrase with no shared entity key cannot merge.

2. **A person named two ways (full name, surname, role).** Live example: the 23-article Nathan Cleary / Mary Fowler engagement cluster split into `announcement/mary_fowler` and `announcement/nathan_cleary` cards; titles include `"Mary Fowler, Nathan Cleary engagement: Aussie sporting power couple announce happy news"` and `"Sports royalty Cleary and Fowler announce engagement"`, with 0 / 23 on one multi-outlet card. Jarman Impey splits across `missing_person/afl`, `missing_person/jarman_impey`, `death/jarman_impey` and `protest/jarman_impey`. Synthetic probe: `"Sarah Jones charged over assault at Bondi."` gives `charge/sarah_jones`, while `"Jones charged over assault at Bondi."` is parsed as `"Bondi.. Jones"` and fails with `proof_sentence_missing`; `"Prime Minister unveils energy package."` fails with `generic_subject_rejected`. Only people already in `subject_aliases.json` get surname matching.

3. **A place named two ways (city vs state vs country).** Live example: the Sydney Christmas weather cluster splits into `weather_event/sydney`, `closure/sydney` (wrong action on `"Sydney hit by wild Christmas Day weather"`), and `broad_place_single` for `"Damaging winds and flood alerts hit NSW coast during wild Christmas storm"`. The Altona jet-ski cluster has `"Two dead after jet ski strikes group of swimmers in Victoria"` rejected (`action_cue_but_no_typed_subject`) while `"Man and child killed after jetski hits swimmers near Melbourne's Altona Pier"` is on `death/altona`. Synthetic probe: `"Sydney storm floods streets."` gives `weather_event/sydney`, `"NSW storm floods streets."` gives `broad_place_single` (`new_south_wales`), so city and state never merge.

4. **A number written as a word vs a digit.** The engine's `numberRegex` is case-sensitive, so `"Three people killed in Woolworths truck crash in Ballina."` gets `number=None` while `"3 people were killed in Woolworths truck crash in Ballina."` gets `number={'value': '3', 'unit': 'people'}`; both still merge because `compatible()` does not compare the number slot at all, and the card has no agreed number fact. Live example: `"Drug 8 times stronger than MDMA hits streets"` and `"Warnings over powerful new 'Happy Water' drug cocktail"` mention the same "eight / 8 times" claim, but neither produces a number slot because the unit is not in the action's unit list. So number words vs digits can both lose facts and can merge despite different numbers.

5. **A headline-only article.** There are 651 live articles with an empty summary. Every one has `groupable=False`; 0 are on any card. Reason counts: `no_action_pattern` 318, `proof_sentence_missing` 181, `action_cue_but_no_typed_subject` 128, `subject_type_rejected` 13, `match_opponent_missing` 7, `broad_place_single` 3, `election_person_ambiguous` 1. Examples: `"Weather report for Moreton"` gets subject Moreton and `proof_sentence_missing`; `"One dead, six injured in horror three-vehicle crash"` gets `action_cue_but_no_typed_subject`. The old live data has 729 headline-only story cards. A synthetic title that is a full sentence with a full stop and an alias subject (`"Woolworths worker killed in crash at Ballina."`) did become groupable, so the miss is mostly because live headlines lack sentence punctuation, not a complete ban.

## 5. Same-snapshot comparison with the live site (old engine)

Snapshot: 1,856 old live cards, 3,114 articles. "Agreed fact" for the old engine is the live site's agreement-element UI (`agreements` with at least two outlets); the old `sharedFacts` field is empty (0 cards). For the new engine it is `agreedFacts` (16 cards).

| Measure | Old engine (live site) | New engine (event2b) |
|---|---:|---:|
| Cards total | **1,856** | **191** |
| Cards showing 2+ outlets | **443** | **61** |
| Cards showing at least one agreed fact | **68** (agreement elements; 0 `sharedFacts`) | **16** |
| Articles on a 2+ outlet card | **1,635** | **221** |

Additional breakdown that matters for the comparison:
- Old multi-outlet 443: 137 have 2+ owner groups, 306 are same-owner copies. New multi-outlet 61: 16 have 2+ owner groups, 45 are same-owner copies.
- Old cards cover all 3,114 articles; new cards cover only 355 articles (221 on multi-outlet cards).
- Old agreed-fact cards have 99 agreement elements in total on 68 cards; new cards have 16 agreed-fact cards, 11 of them with two facts.
- New cards: 191/191 have a chip; 0 have an empty subject key or `none/other` action in the hand sample.

The only fair headline comparison is the four-row table: the new engine is far more conservative on volume (191 cards vs 1,856; 61 multi-outlet vs 443; 221 articles on multi-outlet cards vs 1,635) and has more cards with agreed facts than the old `sharedFacts` field but fewer than the old agreement-element UI (16 vs 68).

## 6. What the new engine does better, and worse

**Better (with counts):**
- Typed article records with explicit reason codes: 3,114 records, 1,300 full subject+action records (41.75%), 355 groupable records; every record and card has a reason code. The old engine exposes no per-article record or reason code.
- Proof-backed agreed facts: 16 multi-outlet cards have at least one agreed fact, 11 have two; each fact is tied to verbatim proof sentences and two owner groups. This is a stronger audit trail than the old engine's agreement lines (68 cards, 99 elements) even though the new count is lower.
- No empty/generic-key merges in the 150-pair sample (0 / 150), and the 40 sampled pairs outside the four problematic cards were 40 / 40 correct. The engine avoided the kind of old-engine mixed card seen in live data (for example the old Altona card that mixed jet-ski deaths with `"Horror moment young man killed in ute fall caught on camera"` and a tree-fall tribute).
- Much lower over-merge volume than the old engine (61 multi-outlet cards vs 443; 221 articles on multi-outlet cards vs 1,635), although this is also the recall problem.

**Worse (with counts):**
- Recall/coverage: 14 / 150 clean clusters fully merged (9.3%); 136 / 150 split (90.7%); 355 / 3,114 articles get any card; only 221 articles land on a multi-outlet card vs 1,635 old; 191 cards vs 1,856 old.
- Merge precision on pair-weighted sample: 83 / 150 correct (55.3%), 67 / 150 wrong; the author's 100 / 100 claim did not hold. The two US-strike-on-Cuba cards alone supplied 59 of 67 wrong pairs.
- Opinion/analysis/live-blog mixing is still present in the largest cards: 22 opinion/analysis pairs + 5 live-blog pairs in the 150 sample; none of this appears in the engine's own report.
- Agreed-fact cards: 16 vs 68 old agreement-element cards (though 0 old `sharedFacts` cards); 11 of the 16 have two facts.
- Hostile cases all miss: 651 empty-summary articles give 0 groupable records and 0 cards; city/state place variants, role/surname people, number word/digit, and no-shared-noun paraphrases split or lose facts (Section 4).
- Cards only cover groupable records, so 2,759 of 3,114 articles are absent from the new engine's card output. Single-outlet cards exist only for the groupable subset (130).

## 7. Three things I would fix first

1. **Stop large anchor cards from swallowing opinions, analyses, live blogs and later-stage reactions.** Split or filter by article type and stage before grouping. The two Cuba strike cards accounted for 59 / 67 wrong sampled pairs; the Sydney weather card 5 / 5 and the AFL missing card 3 / 3. Add a stage/update slot and exclude live-blog/opinion/analysis/explainer/colour pieces from straight-news cards.
2. **Raise recall for ordinary straight-news clusters, especially `proof_sentence_missing`, `no_action_pattern` and `action_cue_but_no_typed_subject`.** These were the primary reason for 111 / 136 splits (38 + 41 + 32). Emit cards for non-groupable articles too, and accept headline-only articles as their own evidence instead of dropping all 651 of them.
3. **Normalise names, places and numbers before comparing or forming facts.** Add surname/role aliases for people not in the alias table, map city/state/country for the same place, make number regex case-insensitive and normalise word/digit numbers, and use the number slot in `compatible()` and fact matching. This directly fixes the engagement and Jarman Impey splits, Sydney vs NSW/`broad_place_single`, and the word-vs-digit probe.

## Appendices

Appendix A (150 hand-read proposed merges with quoted titles) is in `docs/event-2b-audit-merge-appendix.md`.

Appendix B (150 hand-verified live multi-outlet clusters with quoted headlines and split reasons) is in `docs/event-2b-audit-recall-appendix.md`.

Compact row-indexed data files are `docs/event-2b-audit-merge-pairs.json` and `docs/event-2b-audit-recall-clusters.json`.
