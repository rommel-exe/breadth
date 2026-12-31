# Review 25 round 10: subject prominence sweep

Truth file scored: `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b`

Attachment SHA-256: `fd6d728aaa3e1526a150137e465796bf8fcebf62d74dad83744534c8da262ff2`

Counts: same_event 119, wrong 30, unclear 14.

Truth label note: Round 10: idx 85 relabelled unclear -> wrong per user instruction; attachment line 85 reads unclear.

Fixed wiring bar: coverage >= 100/163; strict precision >= 0.95 (same_event / accepted, unclear not proven); wrong <= 8; recall >= 34/81; recall68 >= 30/68; guard wrong <= 4, component <= 40, outlet <= 8, card gate bad 0.

Rows: 72. Guard pass 72; truth bar pass 0; recall bar pass 2; coverage bar pass 0; **all-bar pass 0**.

Selected: none

Component scoring at minSh 2 / dfCap 10 / weight off (place veto and non-event exclusion on):

| Component | Accepted /163 | Coverage | same_event | wrong | unclear | Strict precision | Whole-set strict | Wrong refused | same_event cost | Recall /81 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| headline | 1 | 0.0061 | 0 | 0 | 1 | 0.0 | 0.0 | 30 | 119 | 32/81 |
| lede_head | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 |
| repeated | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 33/81 |
| subject_any | 5 | 0.0307 | 4 | 0 | 1 | 0.8 | 0.0245 | 30 | 115 | 33/81 |

Best coverage row per component:

| Component | Setting | Accepted /163 | Strict precision | Whole-set strict | wrong | unclear | wrong refused | same_event cost | Recall /81 | recall68 | Guard |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| headline | min1 cap40 weighton | 29 | 0.8621 | 0.1534 | 2 | 2 | 28 | 94 | 34/81 | 31/68 | PASS |
| lede_head | min1 cap20 weighton | 10 | 1.0 | 0.0613 | 0 | 0 | 30 | 109 | 32/81 | 29/68 | PASS |
| repeated | min1 cap40 weightoff | 43 | 0.8837 | 0.2331 | 4 | 1 | 26 | 81 | 33/81 | 30/68 | PASS |
| subject_any | min1 cap10 weighton | 43 | 0.8605 | 0.227 | 2 | 4 | 28 | 82 | 33/81 | 30/68 | PASS |

All rows:

| Mode | minSh | dfCap | Weight | Accepted truth | Coverage | same | wrong | unclear | Strict | Whole strict | Wrong refused | same cost | Recall /81 | Recall /68 | Guard wrong/comp/outlet/card | Guard | Truth bar | Recall bar | Bar |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|---|---|
| headline | 1 | 10 | on | 8 | 0.0491 | 4 | 2 | 2 | 0.5 | 0.0245 | 28 | 115 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 2 | 10 | on | 1 | 0.0061 | 0 | 0 | 1 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 3 | 10 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 1 | 10 | off | 8 | 0.0491 | 4 | 2 | 2 | 0.5 | 0.0245 | 28 | 115 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 2 | 10 | off | 1 | 0.0061 | 0 | 0 | 1 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 3 | 10 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 1 | 20 | on | 8 | 0.0491 | 4 | 2 | 2 | 0.5 | 0.0245 | 28 | 115 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 2 | 20 | on | 6 | 0.0368 | 3 | 2 | 1 | 0.5 | 0.0184 | 28 | 116 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 3 | 20 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 1 | 20 | off | 8 | 0.0491 | 4 | 2 | 2 | 0.5 | 0.0245 | 28 | 115 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 2 | 20 | off | 6 | 0.0368 | 3 | 2 | 1 | 0.5 | 0.0184 | 28 | 116 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 3 | 20 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 1 | 40 | on | 29 | 0.1779 | 25 | 2 | 2 | 0.8621 | 0.1534 | 28 | 94 | 34/81 | 31/68 | 4/22/7/0 | PASS | FAIL | PASS | FAIL |
| headline | 2 | 40 | on | 6 | 0.0368 | 3 | 2 | 1 | 0.5 | 0.0184 | 28 | 116 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 3 | 40 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 1 | 40 | off | 29 | 0.1779 | 25 | 2 | 2 | 0.8621 | 0.1534 | 28 | 94 | 34/81 | 31/68 | 4/22/7/0 | PASS | FAIL | PASS | FAIL |
| headline | 2 | 40 | off | 6 | 0.0368 | 3 | 2 | 1 | 0.5 | 0.0184 | 28 | 116 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| headline | 3 | 40 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 1 | 10 | on | 9 | 0.0552 | 9 | 0 | 0 | 1.0 | 0.0552 | 30 | 110 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 2 | 10 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 3 | 10 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 1 | 10 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 2 | 10 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 3 | 10 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 1 | 20 | on | 10 | 0.0613 | 10 | 0 | 0 | 1.0 | 0.0613 | 30 | 109 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 2 | 20 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 3 | 20 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 1 | 20 | off | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 2 | 20 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 3 | 20 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 1 | 40 | on | 10 | 0.0613 | 10 | 0 | 0 | 1.0 | 0.0613 | 30 | 109 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 2 | 40 | on | 9 | 0.0552 | 9 | 0 | 0 | 1.0 | 0.0552 | 30 | 110 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 3 | 40 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 1 | 40 | off | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 2 | 40 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| lede_head | 3 | 40 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 1 | 10 | on | 22 | 0.135 | 17 | 4 | 1 | 0.7727 | 0.1043 | 26 | 102 | 33/81 | 30/68 | 4/24/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 2 | 10 | on | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 3 | 10 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 1 | 10 | off | 22 | 0.135 | 17 | 4 | 1 | 0.7727 | 0.1043 | 26 | 102 | 33/81 | 30/68 | 4/24/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 2 | 10 | off | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 3 | 10 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 1 | 20 | on | 22 | 0.135 | 17 | 4 | 1 | 0.7727 | 0.1043 | 26 | 102 | 33/81 | 30/68 | 4/24/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 2 | 20 | on | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 3 | 20 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 1 | 20 | off | 22 | 0.135 | 17 | 4 | 1 | 0.7727 | 0.1043 | 26 | 102 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 2 | 20 | off | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 3 | 20 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 1 | 40 | on | 43 | 0.2638 | 38 | 4 | 1 | 0.8837 | 0.2331 | 26 | 81 | 33/81 | 30/68 | 4/24/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 2 | 40 | on | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 3 | 40 | on | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 1 | 40 | off | 43 | 0.2638 | 38 | 4 | 1 | 0.8837 | 0.2331 | 26 | 81 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 2 | 40 | off | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| repeated | 3 | 40 | off | 0 | 0.0 | 0 | 0 | 0 | 0.0 | 0.0 | 30 | 119 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 1 | 10 | on | 43 | 0.2638 | 37 | 2 | 4 | 0.8605 | 0.227 | 28 | 82 | 33/81 | 30/68 | 4/24/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 2 | 10 | on | 6 | 0.0368 | 5 | 0 | 1 | 0.8333 | 0.0307 | 30 | 114 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 3 | 10 | on | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 1 | 10 | off | 37 | 0.227 | 33 | 0 | 4 | 0.8919 | 0.2025 | 30 | 86 | 33/81 | 30/68 | 4/24/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 2 | 10 | off | 5 | 0.0307 | 4 | 0 | 1 | 0.8 | 0.0245 | 30 | 115 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 3 | 10 | off | 1 | 0.0061 | 1 | 0 | 0 | 1.0 | 0.0061 | 30 | 118 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 1 | 20 | on | 43 | 0.2638 | 37 | 2 | 4 | 0.8605 | 0.227 | 28 | 82 | 33/81 | 30/68 | 4/24/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 2 | 20 | on | 21 | 0.1288 | 17 | 2 | 2 | 0.8095 | 0.1043 | 28 | 102 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 3 | 20 | on | 11 | 0.0675 | 11 | 0 | 0 | 1.0 | 0.0675 | 30 | 108 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 1 | 20 | off | 23 | 0.1411 | 17 | 2 | 4 | 0.7391 | 0.1043 | 28 | 102 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 2 | 20 | off | 20 | 0.1227 | 16 | 2 | 2 | 0.8 | 0.0982 | 28 | 103 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 3 | 20 | off | 10 | 0.0613 | 10 | 0 | 0 | 1.0 | 0.0613 | 30 | 109 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 1 | 40 | on | 43 | 0.2638 | 37 | 2 | 4 | 0.8605 | 0.227 | 28 | 82 | 33/81 | 30/68 | 4/24/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 2 | 40 | on | 21 | 0.1288 | 17 | 2 | 2 | 0.8095 | 0.1043 | 28 | 102 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 3 | 40 | on | 11 | 0.0675 | 11 | 0 | 0 | 1.0 | 0.0675 | 30 | 108 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 1 | 40 | off | 23 | 0.1411 | 17 | 2 | 4 | 0.7391 | 0.1043 | 28 | 102 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 2 | 40 | off | 20 | 0.1227 | 16 | 2 | 2 | 0.8 | 0.0982 | 28 | 103 | 33/81 | 30/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
| subject_any | 3 | 40 | off | 10 | 0.0613 | 10 | 0 | 0 | 1.0 | 0.0613 | 30 | 109 | 32/81 | 29/68 | 4/22/7/0 | PASS | FAIL | FAIL | FAIL |
