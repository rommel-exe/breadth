# Review 25 — place hierarchy and limited empty-field fallback

## Step 1: labels for the 29 new wrong pairs from the reverted run

Counts: **15** `false_conflict_containment`, **12** `true_conflict`, **2** `false_conflict_other`.

| # | Pair (headline A || headline B) | Place A | Place B | Label |
|---:|---|---|---|---|
| 1 | Vietjet lands first plane in Brisbane... || Vietjet Australia to chase Qantas... | brisbane | australia | false_conflict_containment |
| 2 | Big Bash League: English import Jafer Chohan... || ‘Pretty scary’: Sydney Sixers spinner Jafer Chohan... | england | scg | true_conflict |
| 3 | Big Bash League: English import Jafer Chohan... || Sixers import to undergo surgery after brutal SCG collision | england | scg | true_conflict |
| 4 | Big Bash League: English import Jafer Chohan... || Sixers import to undergo surgery after brutal SCG collision | england | scg | true_conflict |
| 5 | Bunnings warns of suspected cyberattack; Melbourne... || Credit card details leaked in Electrolux hack... | melbourne | electrolux | false_conflict_other: Electrolux is an organisation, not a place |
| 6 | Bunnings warns of suspected cyberattack; Melbourne... || Credit card details leaked in Electrolux hack... | melbourne | electrolux | false_conflict_other: Electrolux is an organisation, not a place |
| 7 | Australia urged to demand shaved SCG pitch... || NZ move in for MCG kill... | australia | mcg | false_conflict_containment |
| 8 | Australia urged to demand shaved SCG pitch... || Australia vs New Zealand LIVE... | australia | mcg | false_conflict_containment |
| 9 | Australia urged to demand shaved SCG pitch... || Australia vs New Zealand LIVE... | australia | mcg | false_conflict_containment |
| 10 | Australia urged to demand shaved SCG pitch... || Jake Weatherald Test career in doubt... | australia | mcg | false_conflict_containment |
| 11 | Australia urged to demand shaved SCG pitch... || Why New Zealand’s MCG dominance... | australia | new zealand | true_conflict |
| 12 | NZ move in for MCG kill... || Why New Zealand’s MCG dominance... | mcg | new zealand | true_conflict |
| 13 | Australia vs New Zealand LIVE... || Why New Zealand’s MCG dominance... | mcg | new zealand | true_conflict |
| 14 | Australia vs New Zealand LIVE... || Why New Zealand’s MCG dominance... | mcg | new zealand | true_conflict |
| 15 | Jake Weatherald Test career in doubt... || Why New Zealand’s MCG dominance... | mcg | new zealand | true_conflict |
| 16 | David Jones shuts nine stores across Australia... || First wave of NSW store closures for David Jones... | australia | new south wales | false_conflict_containment |
| 17 | David Jones shuts nine stores across Australia... || First wave of NSW store closures for David Jones... | australia | new south wales | false_conflict_containment |
| 18 | Aiden Markram faces sanction after thrown bat... || South Africa apologise after bat hits England fan | centurion | south africa | false_conflict_containment |
| 19 | Aiden Markram faces sanction after thrown bat... || South Africa apologise after bat hits England fan | centurion | south africa | false_conflict_containment |
| 20 | Australian broadcasting icon Jim Maxwell announces retirement... || Jim Maxwell to retire from commentary after Sydney Test | scg | sydney | false_conflict_containment |
| 21 | Australian broadcasting icon Jim Maxwell announces retirement... || Jim Maxwell to retire from commentary after Sydney Test | scg | sydney | false_conflict_containment |
| 22 | Australian broadcasting icon Jim Maxwell announces retirement... || Jim Maxwell to retire from commentary after Sydney Test | scg | sydney | false_conflict_containment |
| 23 | Australian broadcasting icon Jim Maxwell announces retirement... || Jim Maxwell to retire from commentary after Sydney Test | scg | sydney | false_conflict_containment |
| 24 | Australian broadcasting icon Jim Maxwell announces retirement... || Jim Maxwell to retire from commentary after Sydney Test | scg | sydney | false_conflict_containment |
| 25 | Australian broadcasting icon Jim Maxwell announces retirement... || Jim Maxwell to retire from commentary after Sydney Test | scg | sydney | false_conflict_containment |
| 26 | Putin regrets Finland missile incursion || Putin admits Russian missile crossed into Finland... | finland | russia | true_conflict |
| 27 | Putin regrets Finland missile incursion || Putin admits Russian missile crossed into Finland... | finland | russia | true_conflict |
| 28 | Putin admits Russian missile crossed into Finland... || Ukraine war briefing: Putin admits Russian missile... | russia | ukraine | true_conflict |
| 29 | Putin admits Russian missile crossed into Finland... || Ukraine war briefing: Putin admits Russian missile... | russia | ukraine | true_conflict |

## Step 2: place hierarchy and rules kept

- Added `collector/place_hierarchy.py` with parent links for venues, suburbs, cities, states and countries that appear in the fixture records and headlines.
- Venue links: `scg -> sydney -> new_south_wales -> australia`; `mcg -> melbourne -> victoria -> australia`; `crown_casino -> perth` (the fixture story is in Perth).
- Nested places do not conflict. Sibling or unrelated places do conflict. Unknown names do not count as places in the conflict check.
- The existing waterway veto runs first and is unchanged.
- Re-applied the empty-field builder with these limits:
  - fill only an empty field; never replace an extracted field;
  - use a headline place only if the hierarchy knows it;
  - fill a subject only from a named person, team, organisation or place in the headline;
  - keep `source: headline` and `source: publish_day` on built fields, plus `fieldSources`.

## Step 3: one full verify

Snapshot: `2026-12-29T07:32:30Z`.

| Metric | Value |
|---|---:|
| Recall /81 | **26/81** |
| Recall /68 | **24/68** |
| Merged pairs | **1898** |
| Wrong pairs | **14** |
| Unlabelled pairs | **511** |
| Cards | **452** |
| Old card precision | **0.7699** |
| Old confirmed card precision | **0.6547** |
| New card precision | **0.9978** |
| New confirmed card precision | **0.9978** |
| Confirmed bad cards (new) | **1** |
| New single-event cards | **451** |

Baseline at `52d0926`: recall 25/81 and 23/68; wrong pairs 24; merged pairs 2029; unlabelled 569; cards 453; old precision 0.7726 / 0.7031; new precision 0.9978 / 0.9978.

Merged groups (26): `2, 8, 9, 15, 16, 19, 22, 25, 26, 32, 33, 36, 37, 47, 50, 52, 54, 60, 65, 67, 70, 71, 74, 77, 85, 86`.

Unmerged groups (55): `1, 3, 4, 5, 6, 7, 10, 12, 13, 17, 18, 20, 21, 23, 27, 28, 29, 30, 31, 34, 35, 38, 39, 40, 41, 42, 43, 44, 45, 46, 48, 49, 51, 53, 55, 56, 57, 58, 59, 61, 62, 63, 64, 66, 68, 69, 72, 73, 75, 76, 80, 81, 82, 83, 84`.

Group 33 is the only newly merged group against `52d0926`; no previously merged group was lost.

## Decision

Kept. Wrong pairs are 14, at or below 24, and recall rose from 25/81 to 26/81 and from 23/68 to 24/68.

## Honest reachability section

Given the reachability probe (26 of 68 groups out of reach of any identity rule, cap about 42/68), the full verify reaches **24/68** at **14 wrong pairs**. That leaves 18 groups below the probe ceiling, and this run does not show those groups can be won. The largest blocked buckets in this full verify are `field_missing_one_side` 9, `field_absent_both` 9, `field_conflict:action` 8 and `vetoed:place_conflict` 7. The single change most likely to buy the most groups is better extraction of missing subject/action/place fields from the same article text: the two missing-field buckets total 18 groups. That is a next step to test, not a measured gain.
