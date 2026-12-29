# Stage 2B review 7

Snapshot report: `2026-12-29T06:04:36Z` (3033 articles, 1823 legacy stories). Branch `review4/event2b`.

## Review-5 baseline vs today (150 hand-labelled merge-pair audit, snapshot 07:32:30Z)

| Engine | Merged pairs | Correct rows merged | Wrong merged | Wrong by fault | Merged pair precision |
|---|---:|---:|---:|---|---:|
| Review 5 (c2c10ac, docs/event-2b-review5-cards.json) | 92 | 62 | 30 | Opinion/analysis 10, Stage/update 16, Different event 4 | 0.6739 |
| Review 7 today | 35 | 35 | 0 | none | 1.0 |

Demand 2 target: >=50 correct merged of 83 with 0 wrong. Result: **35 correct, 0 wrong** (not met).

## Unnamed-event identity path

Merged rows: `merged_by_unnamed_region_value` 9, `merged_by_identity` 26.

| Audit row | Reason code | Confirmation | Anchor headline |
|---:|---|---|---|
| 111 | `merged_by_unnamed_region_value` | number:four | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby |
| 115 | `merged_by_unnamed_region_value` | victim_role:man | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby |
| 116 | `merged_by_unnamed_region_value` | number:four | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby |
| 118 | `merged_by_unnamed_region_value` | victim_role:afl star | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby |
| 123 | `merged_by_unnamed_region_value` | victim_role:man | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby |
| 124 | `merged_by_unnamed_region_value` | victim_role:afl star | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby |
| 126 | `merged_by_unnamed_region_value` | victim_role:afl player | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby |
| 131 | `merged_by_unnamed_region_value` | victim_role:afl star | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby |
| 132 | `merged_by_unnamed_region_value` | victim_role:man | ‘Heartbreak of losing you’: Tributes flow for Melbourne man Adrian Blanksby |

Not recalled by unnamed path: #38 (headline has no named subject, "18yo footy star tragically dies in car crash"), #42 (feature/no action), #49 (headline names no actor), #17 (one Logan fire; death/injury rows stay split), #28 partly recalled (Jarman/boat rows merged; missing-to-found-dead links split by anchor order).

## Subject rules

Subjects not found in headline: **0** out of 1151 subjects. Roles with no name are rejected; person names are not canonicalised to countries. Remaining wrong-subject fact: "Wall St drops on China bill jitters, Cuba strikes" still gets subject `china` because the verb syntax is not parsed correctly.

## Piece classifier labels

Hand-labelled 60 headlines: straight_news 20, analysis 20, opinion 20, all 22 Opinion/analysis wrong rows covered. Accuracy **0.9833** (59/60); target 0.95 met. One miss: "Support for Labor plunges..." classified straight_news. "Trump’s latest blunder an affront to the whole world" is now opinion.

## Gate (report snapshot)

Passed: **False**. Failures: multi-outlet cards 112 < legacy 433; real-news audit group recall 0.2024 (17 / 84) < 0.95 (legacy 0.9535); article purity 0.7448 < legacy 0.8987; audit pair precision 0.8005 < 0.96.

| Metric | Value |
|---|---:|
| Multi-outlet cards | 112 (legacy 433) |
| Real-news recall (84 groups) | 17/84 = 0.2024 |
| All-86 recall | 17/86 = 0.1977 |
| Article purity | 0.7448 (legacy 0.8987) |
| Audit pair precision | 0.8005 = 329/411 (82 wrong pairs) |
| Link coverage | 0.1844 = 125/678 vs legacy 0.8024 |

## Partial cards and link coverage

Partial multi-outlet cards: 64. Primary blocker counts: grouped_elsewhere_or_identity_block 43, subject_type_rejected 2, action_cue_but_no_typed_subject 5, no_action_pattern 9, subject_not_in_headline 3, region_only_subject 1, role_subject_rejected 1.
Biggest cause: `grouped_elsewhere_or_identity_block` (567 missing link rows). Rule change with the most coverage impact: allow unnamed-event identity matching for already-typed records (upper bound coverage 1.0).

## Wrong pairs files

- Review 6 exact 43 wrong pairs behind 0.8871 (338/381): `docs/event-2b-review6-wrong-pairs.json` / `.md` (count 43).
- Review 7 current wrong pairs: `docs/event-2b-wrong-pairs.json` / `.md` (count 82, precision 0.8005).
- Pair-truth table: `docs/event-2b-pair-truth.json` (150 hand-150 rows plus every other merged pair, total 1022 rows; merged pairs 907).

## Group labels

Fixed denominator `docs/event-2b-group-labels.json`: 86 groups (84 news, 2 listing/weather: #78 weather report, #79 heatwave warning). #82 is news: David Jones store closures, legacy stories `s_af19cd22b3b0` + `s_a34dd973d86a`, 15 links, 7 outlets.

## One snapshot note

Demand 9 not met: the report/gate uses 06:04:36Z (3033 articles) while the pair audit hand labels use 07:32:30Z (3114 articles). The 06 fixture lacks 8 of the 150 pair links; the 07 fixture lacks 11 audit story IDs. Tools accept `--snapshot`, but no single committed fixture has all 150 pair links and all 120 audit stories.

## CI

Local checks: `event_2b_test.py` 17 tests pass, `event_2b_fixture_stability.py` pass, `event_2b_fulltext_test.py` 7 tests pass. Branch CI result is checked after push.
