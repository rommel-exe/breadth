# Stage 2A measurement and ceiling

Snapshot: live data `updated=2026-12-29T06:04:36Z`, 1823 stories, 3033 unique articles, 118 clean multi-outlet cards. Read-only; no live data was changed and nothing was deployed.

## Labelled sample

- Seed: `20261229`.
- 100 clean multi-outlet cards: the 100 newest clean multi-outlet cards in the live corpus (`outletCount>=2`, not `sameOwnerCopy`, not syndicated, not `nonNews`, `copyCount>=2`). This covers shards `2026-12.json` through `2026-12-17.json` fully plus the newest such card in `2026-12-18.json`.
- 100 single-outlet cards: `random.Random(20261229).sample` from the sorted ids of all 1390 single-outlet cards in the live corpus.
- 835 articles across the 200 cards. Hand read of stored article text (title plus feed summary) grouped the articles into 190 real events; 93 groups have two or more articles. Label file: `tests/event_2a_labelled.json`.

## Current live grouping against hand labels

| Measure | Result |
|---|---|
| True same-event groups (all) | 190 |
| True groups with 2+ articles | 93 |
| True groups split across more than one live card | 7 |
| Group recall (kept in one card) | 86/93 = 0.9247 |
| Articles in split groups | 264 of 835 |
| Cards with articles from more than one true event | 10 |
| Articles placed in the wrong event inside an impure card | 22 of 835 |
| Article purity | 813/835 = 0.9737 |
| Pair precision (same-event pairs inside cards) | 4714/4938 = 0.9546 |

Split examples (true group -> live card ids):

- `CUBA` (105 articles, 10 cards): `s_9ad8e98f081b`, `s_d1176784c2f5`, `s_67c32353f593` and 7 more.
- `IMPEY` (55 articles, 2 cards): `s_f4e37b9c005e`, `s_cd10b37f5124`.
- `TEST` (44 articles, 8 cards): `s_05f4c9819910`, `s_2f4b56229a6d`, `s_3699eba6bffd` and 5 more.

Precision examples (card -> true groups in it):

- `s_5b8c73f4c58f` (19 articles): `CYCLONE` 12, `FIREDANGER` 5, `QHEATWAVE` 2 -> 7 wrong articles.
- `s_ac0bd25be41c` (4 articles): four different incidents, one article each -> 3 wrong articles.
- `s_46ebbfdc910b` (23 articles): `ALTONA` 20, `G_M026_UTEFALL` 2, `TREE` 1 -> 3 wrong articles.

## Closed action list

30 actions are in `collector/actions.json`. Cue reach counts unique live articles matched by the action's simple cue regex in title + summary. Labelled groups counts the hand-labelled groups whose assigned action is that action.

| Action | Cue reach | Labelled groups |
|---|---:|---:|
| ceasefire | 27 | 1 |
| military_strike | 170 | 6 |
| death | 252 | 11 |
| missing_person | 74 | 1 |
| injury | 86 | 8 |
| crash | 88 | 3 |
| fire | 109 | 8 |
| weather_event | 84 | 5 |
| assault_attack | 134 | 3 |
| arrest | 42 | 4 |
| charge | 99 | 10 |
| sentence | 40 | 1 |
| court_ruling | 72 | 3 |
| election_vote | 34 | 5 |
| resignation_appointment | 45 | 4 |
| match_result | 250 | 11 |
| transfer | 34 | 0 |
| award | 30 | 0 |
| cyber_breach | 30 | 2 |
| outbreak | 9 | 1 |
| recall | 4 | 0 |
| accident_at_work | 11 | 0 |
| protest | 40 | 1 |
| closure | 71 | 5 |
| rescue | 51 | 3 |
| approval_licence | 31 | 2 |
| business_result | 77 | 9 |
| price_rate | 126 | 0 |
| strike_dispute | 159 | 0 |
| announcement | 200 | 38 |

(Labelled action counts sum to 145 groups; the 45 groups with action `none` are non-news or advice items with no single event action.)

## Ceiling of the planned patterns

Measured with `tools/event_2a_measure.py`, which applies the patterns in `collector/actions.json` to the stored title + summary text. "Covered" means a record with action and typed subject exists. "Proof ok" means one verbatim sentence holds the subject and action cue. A predicted card requires records from at least two distinct outlets. One agreed fact requires a shared action+subject with a proof sentence; two agreed facts also require a shared number/unit, place or day with a proof sentence.

| Measure | Labelled set | Newest live corpus |
|---|---:|---:|
| Articles | 835 | 3033 |
| Articles covered by a pattern | 272 (32.57%) | 485 (15.99%) |
| Records with a valid proof sentence | n/a | 456 |
| Multi-outlet groups/cards | 91 | 118 |
| Multi-outlet groups with at least one article covered | 58 (63.7%) | 78 (66.1%) |
| Multi-outlet groups with every article covered | 10 (11.0%) | 13 (11.0%) |
| Multi-outlet groups with every article covered and one key | 6 (6.6%) | 7 (5.9%) |
| Predicted stories grouped | 53 | 77 |
| Predicted cards with at least one agreed fact | 50 | 74 |
| Predicted cards with two agreed facts | 47 | 68 |
| Predicted multi-outlet groups that are pure against hand labels | 50/53 = 94.34% | n/a |
| Article purity of predicted multi-outlet groups | 78.92% | n/a |

Unmatched live articles: 1220 have no action pattern, 1328 have an action cue but no typed subject, and 29 have a record without a valid proof sentence. On the labelled set, 111 of 190 groups have no covered article: 66 are news groups and 45 are non-news/advice/opinion items with no event action. The largest uncovered labelled action buckets are announcement (25), death (7), charge (5), match_result (4), business_result (4), weather_event (3), assault_attack (3), arrest (3).

## What the forecast leaves uncovered

- Non-events and soft content: recipes, weather reports, court lists, traffic lists, opinion, reviews, lifestyle, previews and general advice (45 of the 190 labelled groups, and a large share of the 1220 no-pattern articles).
- Soft announcement stories where no typed actor plus action pair is present; announcement is the largest uncovered action bucket.
- Sports analysis and live blogs where the headline has no `<Team> beat <Team> <score>` or `wins <event>` pattern.
- Stories with several actions in one article: one record covers one action only; the other actions in the same article are not recorded.
- Mixed cards in the live data: `s_5b8c73f4c58f`, `s_ac0bd25be41c`, `s_46ebbfdc910b` and 7 more cards contain different real events. The patterns can only split them when each article gets its own record; articles that miss a pattern stay uncovered.
- Subject aliasing: plain folded subject keys split the same Cuba event into `US`, `US military` and `Donald Trump`, and the coarse `US` + military_strike key produces a 37-article predicted group. The 77 grouped stories and 68 two-fact live cards are therefore an upper bound; part 2B needs canonical subject typing before these numbers can be treated as card output.
