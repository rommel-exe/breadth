# Review 25 round 15: controlled widening beside the clique control

Frozen truth SHA-256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (119 same_event, 30 wrong, 14 unclear). All bars, guard limits, card gate, pass marks, truth and round-11 weights/threshold are unchanged.

## Variants

- **C Clique control**: as round 14. A member stays only for a direct clique against every kept member, or direct seed evidence with at least two independent signal families.
- **A Star**: join a member only with direct evidence to the seed (any one signal family) and no field contradiction with any kept member.
- **B One-hop connector cap**: join a member only with direct evidence to one kept member, no field contradiction with any kept member, no kept member acts as connector more than 3 times, and a member with more than 8 direct links that day cannot act as a connector at all.
- **Field contradiction**: disagreeing place, person, day or action class between the candidate and a kept member.
- **No two-hop chain**: every join needs a direct test to a kept member; a member never joins through a middle article only.

Body modes: off (no body), split (body topic disagreement vetoes a pair; no additive score), full (additive body features plus split veto). A missing body never changes the baseline score.

Closest row: **A Star | body-full**; failed bars: coverageTruthMin; blocking numbers: coverage 10/163 (needs >=100).

**Nothing wired.** `allBarsPass=false`, `wired=false`. The bar is coverage >=100/163, strict >=0.95, wrong <=8/163, recall >=34/81, recall68 >=30/68, guard wrong <=4 fresh, component <=40, outlet <=8, card gate 0 bad.

## Setting measurements

| Variant | Body | Truth accepted /163 | Coverage | Strict | same/wrong/unclear | Recall /81 | recall68 /68 | Engine wrong pairs | Transitive wrong remaining | New wrong pairs created | Splits | Component max | Max outlet | Card gate bad | Wired |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A Star | off | 19 | 0.1166 | 1.0000 | 19/0/0 | 34/81 | 31 | 32 | 2 | 0 | 99 | 22 | 8 | 0 | no |
| A Star | body-split | 19 | 0.1166 | 1.0000 | 19/0/0 | 34/81 | 31 | 30 | 2 | 0 | 101 | 22 | 8 | 0 | no |
| A Star | body-full | 10 | 0.0613 | 1.0000 | 10/0/0 | 34/81 | 31 | 4 | 2 | 0 | 119 | 22 | 8 | 0 | no |
| B One-hop connector cap | off | 10 | 0.0613 | 1.0000 | 10/0/0 | 34/81 | 31 | 4 | 2 | 0 | 104 | 22 | 7 | 0 | no |
| B One-hop connector cap | body-split | 10 | 0.0613 | 1.0000 | 10/0/0 | 34/81 | 31 | 4 | 2 | 0 | 105 | 22 | 7 | 0 | no |
| B One-hop connector cap | body-full | 10 | 0.0613 | 1.0000 | 10/0/0 | 33/81 | 30 | 4 | 2 | 0 | 123 | 22 | 7 | 0 | no |
| C Clique control | off | 41 | 0.2515 | 0.9512 | 39/2/0 | 38/81 | 35 | 78 | 18 | 0 | 64 | 35 | 8 | 0 | no |
| C Clique control | body-split | 60 | 0.3681 | 0.9667 | 58/2/0 | 37/81 | 34 | 167 | 22 | 5 | 63 | 38 | 8 | 0 | no |
| C Clique control | body-full | 35 | 0.2147 | 1.0000 | 35/0/0 | 36/81 | 32 | 69 | 27 | 19 | 73 | 36 | 8 | 0 | no |

Baseline reference: official round-12 baseline 91/163 accepted, strict 0.9560, 87/2/2, recall 43/81, recall68 39/68, engine wrong 838. Fresh same-process baseline here: 91 accepted, engine wrong 881, transitive fan-out 624.

Splits = provisional components changed by the variant check. Transitive wrong remaining classifies setting wrong pairs by the direct pair score without body: below threshold = transitive.

Tests: `tests/review25_pairwise_widen.py` passes 4 named cases (weak hub link through a high-degree article refused; field contradiction splits a component; connector cap stops a fourth join by one article; no row requires body text to score).

No source wires anything into the default path; `collect.yml`, `collector/review25_tie.py`, tie sidecar, pass marks and truth file were not touched.
