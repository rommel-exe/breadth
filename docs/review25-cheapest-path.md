# Review 25: cheapest honest path from 30 to 40

Base: `197f110` on `review25/conflict` (30/81, 28/68). Blocking-edge table: [review25-blocking-edge-table.md](review25-blocking-edge-table.md).

## Blocking causes (51 unmerged groups)

| Cause | Groups | Fixability |
|---|---:|---|
| missing subject | 27 | data |
| subject disagree | 5 | data |
| missing action | 3 | data |
| action pair not in the table | 3 | rule |
| day outside the window | 1 | rule |
| place veto | 5 | data |
| missing place | 7 | rule |
| other | 0 | data/layout |

## Rule attempts (one change per branch)

| Attempt | Branch | Candidate pairs | Accepted edges | Merged comps | Groups won | New wrong | Wrong at head | Largest comp | Max outlet | Guard | Decision |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| Day window +1 day | `review25/day-window-plus1` | 33 | 20 | 10 | 1 (G84) | 0 | 4 | 22 | 7 | PASS | KEPT |
| Missing place unknown when subject and action agree | `review25/missing-place-unknown` | 219 | 53 | 8 | 0 (none) | 104 | 108 | 48 | 16 | FAIL | REFUSED |
| Action table + announcement/match_result | `review25/action-pair-announcement-match-result` | 11 | 5 | 3 | 0 (none) | 0 | 4 | 22 | 7 | FAIL card gate | REFUSED |

### Attempt notes

- **Day window +1 day**: All guard limits pass. Kept in the best combination.
- **Missing place unknown when subject and action agree**: Fails wrong <=4 (108), largest <=40 (48) and outlet <=8 (16). With the existing rare-subject cap 5 it makes 0 candidate pairs. Caps 10 and 15 merge one component but win 0 groups; cap 20 already fails wrong <=4. No setting wins a group.
- **Action table + announcement/match_result**: The three numeric limits pass, but the project card gate fails on 3 action-mixed cards. Groups won: 0. The other observed pairs were screened: announcement/death 0 pairs, announcement/military_strike 0 pairs, match_result/resignation_appointment 0 pairs; assault_attack/military_strike 66 pairs, 5 edges, 1 component, max outlet 10, 0 groups won.

## Best honest combination

- Branch: `review25/best-combo` (from `review25/conflict`).
- Kept change: widen the event window by 24 hours only when subject, action and place agree exactly (G84).
- Not stacked: missing place unknown (guard FAIL); action table announcement/match_result (card gate FAIL, 0 groups won).
- Projected recall: **31/81** and **28/68**.
- Frozen wrong at head: **4 corrected, 14 raw**. Largest component **22**; max outlet records **7**. Card gate passes (466 multi-outlet cards, bad 0).
- It does not reach 40. The binding limit is the guard plus missing field data: the other 50 groups are not unlocked by any tested safe rule.

New-pair disputes are in [review25-new-labels.json](review25-new-labels.json) as advice only. They are not truth labels and the frozen truth file is unchanged.
