# Review 25 round 14: pairwise verification of components

Frozen truth SHA-256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (119 same_event, 30 wrong, 14 unclear). All bars, guard limits, card gate, pass marks, truth and round-11 weights/threshold are unchanged.

## Pairwise component check

Union-find builds provisional components from threshold edges. Before commit, each component is verified member by member (members are base cards; splitting restores original base cards):

- seed = lowest-id member of the component;
- a member stays if it passes the direct pair test against every kept member (clique), or if it directly passes the seed with its own independent evidence (at least 2 independent signal families: anchor, text, person, place);
- members surviving only through a middle article are split out;
- component <=40 records, one outlet <=8 and card gate are rechecked after the split; split-out cards pass the gate and keep card gate bad at 0 in this run.

Body modes: unused; split-only (body topic disagreement vetoes a pair, no additive score); full (additive body features plus split veto). Body is never required: a missing body leaves the baseline score exactly unchanged.

## Fan-out breakdown with and without the check (fresh same-process baseline)

| Metric | Count |
|---|---:|
| Baseline wrong pairs (fresh) | 858 |
| Baseline transitive fan-out wrong pairs | 600 |
| Baseline direct-edge wrong pairs | 258 |
| Transitive fan-out wrong pairs removed by check | 582 |
| Baseline transitive fan-out wrong pairs still wrong | 18 |
| Direct-edge wrong pairs removed by check | 198 |
| New wrong pairs created by splits | 0 |
| New wrong pairs: transitive | 0 |
| New wrong pairs: direct | 0 |
| Pairwise setting wrong pairs | 78 |
| Net wrong-pair change | -780 |

Round 12 reported 838 engine wrong pairs and 584 transitive fan-out. The fresh same-process baseline here is 858 wrong pairs (600 transitive). The pairwise check removes 582 of those transitive wrong pairs and creates 0 new wrong pairs from splits (net -780).

## Setting measurements

| Setting | Truth accepted /163 | Coverage | Strict | same/wrong/unclear | Recall /81 | recall68 /68 | Engine wrong pairs | Component max | Max outlet | Card gate bad | Components split by check | Wired |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
| baseline | 91 | 0.5583 | 0.9560 | 87/2/2 | 43/81 | 39 | 838 | 40 | 8 | 0 | 0 | no |
| baseline + pairwise check | 41 | 0.2515 | 0.9512 | 39/2/0 | 38/81 | 35 | 78 | 35 | 8 | 0 | 64 | no |
| baseline + pairwise + body-split | 60 | 0.3681 | 0.9667 | 58/2/0 | 37/81 | 34 | 167 | 38 | 8 | 0 | 63 | no |
| baseline + pairwise + body-full | 35 | 0.2147 | 1.0000 | 35/0/0 | 36/81 | 32 | 69 | 36 | 8 | 0 | 73 | no |

Bar for wiring (all must hold): coverage >=100/163, strict >=0.95, wrong <=8/163, recall >=34/81, recall68 >=30/68, guard wrong <=4 fresh, component <=40 records, one outlet <=8, card gate 0 bad. Threshold was not moved.

**Nothing wired.** `allBarsPass=false`, `wired=false`. Best row by failed-bar count: **baseline**; blocking numbers: coverage **91/163** (needs >=100), engine wrong **838** (needs <=4). Best new row is baseline + pairwise + body-split with coverage 60/163, strict 0.9667, engine wrong 167, components split 63; failed bars: coverageTruthMin, guardWrongMax.

Baseline note: the baseline row uses the official round-12 manifest baseline (91 accepted, strict 0.9560, 87/2/2, recall 43/81, recall68 39/68, engine wrong 838, component 40, outlet 8, gate 0). A fresh same-process baseline here gives engine wrong 858.

Tests: `tests/review25_pairwise_check.py` passes 4 named cases (clique rejects a pair that only chains through a middle article; clique refuses a two-hop chain; body split signal is never required for a pair to score; split components keep card gate at 0 bad).

No source wires anything into the default path; `collect.yml`, `collector/review25_tie.py`, tie sidecar, pass marks and truth file were not touched.
