# Review 25 round 13: body text and third-article triad evidence

Frozen truth SHA-256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (119 same_event, 30 wrong, 14 unclear). All bars, guard limits, card gate, pass marks, truth and round-11 weights/threshold are unchanged.

## Source 1: body availability (sidecar rows, 1,070 ok bodies)

| Pair set | Both bodies | One body | Neither | Total |
|---|---:|---:|---:|---:|
| Truth pairs | 69 | 82 | 12 | 163 |
| Unreached pairs | 34 | 35 | 3 | 72 |

Unreached by class: `{"no_evidence": {"both": 3, "one": 2, "neither": 0}, "evidence_conflict": {"both": 19, "one": 21, "neither": 3}, "model_shape": {"both": 12, "one": 12, "neither": 0}}`.

Body extraction uses proper-noun entities, places, people, organisations and numbers with units from the body via the `docs/data/bodytext/*.jsonl.gz` sidecar. Body evidence is additive only: with no body on either side (or only one side) the pair feature vector and score are byte-identical to round 11. When both bodies exist, shared person/place/proper/number evidence adds to the existing positive features and body TF-IDF similarity can raise `text_similarity`. If both bodies are present and first-three-sentence topic places conflict, topic people are disjoint, or topic numbers with units are disjoint, the pair is split and cannot join even if its headline/lede score clears threshold.

## Source 2: third-article triad evidence

A triad uses three distinct articles from three distinct base cards/outlets, one shared evidence key across all three (anchor, person, organisation, place; body keys when +body is on), and one hop only: support is computed from base articles and never fed back into another triad. Any digest/non-event article or card is refused as the third article. Component <=40, outlet <=8 and card gate are still enforced.

Model_shape reach: **22 of 24** model_shape truth pairs are reached by a triad (`supportedCardPairs=28124`, `triadKeys=4749`).

Transitive fan-out wrong pairs: Round 12 reported **584** transitive of 838 wrong. Triad evidence measured on the fresh same-process baseline: **269 of 666 transitive fan-out wrong pairs removed/repaired** (397 still wrong); 24 direct wrong pairs removed; **878 new wrong pairs** added, net wrong **1509** (baseline 924).

## Setting measurements

| Setting | Truth accepted /163 | Coverage | Strict | same/wrong/unclear | Recall /81 | recall68 /68 | Engine wrong pairs | Component max | Max outlet | Card gate bad | Wired |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| round 11 baseline | 91 | 0.5583 | 0.9560 | 87/2/2 | 43/81 | 39 | 838 | 40 | 8 | 0 | no |
| +body only | 99 | 0.6074 | 0.9293 | 92/4/3 | 41/81 | 37 | 1191 | 40 | 8 | 0 | no |
| +triad only | 95 | 0.5828 | 0.9368 | 89/3/3 | 43/81 | 39 | 1509 | 40 | 8 | 0 | no |
| +both | 99 | 0.6074 | 0.9192 | 91/4/4 | 42/81 | 38 | 1752 | 40 | 8 | 0 | no |
| +both with cluster support (triangles or two families) | 98 | 0.6012 | 0.9184 | 90/4/4 | 40/81 | 36 | 1764 | 40 | 8 | 0 | no |

Bar for wiring (all must hold): coverage >=100/163, strict >=0.95, wrong <=8/163, recall >=34/81, recall68 >=30/68, engine wrong <=4, component <=40, outlet <=8, card gate 0 bad. Threshold was not moved.

**Nothing wired.** `allBarsPass=false`, `wired=false`. Best row by failed-bar count: **round 11 baseline**; blocking numbers: coverage **91/163** (needs >=100) and engine wrong **838** (needs <=4). The best new row is +body only with coverage 99/163, strict 0.9293 and engine wrong 1191; it fails three bars.

Baseline note: the round-11 baseline row uses the official round-12 manifest baseline (91 accepted, strict 0.9560, same/wrong/unclear 87/2/2, recall 43/81, recall68 39/68, engine wrong 838, component 40, outlet 8, gate 0). A same-process baseline rerun here gives engine wrong 924; all new settings are measured in this same process.

Tests: `tests/review25_new_evidence.py` passes 4 named cases (body never required / no-body identical score; triad refuses digest third article; triad cannot chain past one hop; body topic disagreement splits a pair the score would join).

No source wires anything into the default path; `collect.yml`, `collector/review25_tie.py`, tie sidecar, pass marks and truth file were not touched.
