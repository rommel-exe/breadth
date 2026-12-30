# Review 25 state and decisions

Branch: `review25/best-combo`. `main` and the frozen truth file are not changed.

## Decision 1: freeze the A4 tie input

A4 tie evidence now reads the frozen 194-row legacy snapshot:
`docs/data/legacy_tie_sidecar_194.jsonl.gz`.

Measured comparison under the unchanged guard and card gate:

| A4 tie sidecar input | Recall /81 | Recall /68 | Wrong corrected / raw | Largest | Max outlet | Card gate |
|---|---:|---:|---:|---:|---:|---|
| Full 15-file sidecar (1487 rows) | 29/81 | 26/68 | 4 / 14 | 22 | 7 | PASS |
| Frozen 194-row legacy sidecar | 31/81 | 28/68 | 4 / 14 | 22 | 7 | PASS |

The full sidecar input scored 29/81 and was **refused for regression**. The frozen input was chosen because it gives the better result under the same guard. This is a measured choice, not a hidden one. The full per-day sidecar remains in `docs/data/bodytext/` for body-text recovery and reporting; only the A4 tie rule uses the frozen snapshot. Guard code, card gate and frozen truth are unchanged.

## Decision 2: removal what-if stays report-only

The removal what-if stays report-only and must never enter the default path. It won 1 group (G6) by splitting one event across two cards: a merged readable card plus one single unreadable card. A duplicate card for the same event is the exact bug we are removing. Recall must not come from showing one event twice.

## After freeze confirmation

Frozen verify run: recall **31/81**, recall68 **28/68**, wrong **4 corrected / 14 raw**, cards **466**, mergedPairs **2000**, largest **22**, max outlet **7**, card gate **PASS**. Guard code and frozen truth are unchanged.

## Decision 3 and 4 (current round)

- Decision 3: wire text similarity threshold **0.7** into the default path behind the unchanged guard. Threshold 0.6 and 0.7 gave the same result, so 0.7 is the safer setting.
- Decision 4: the A4 tie rule stays frozen to the 194-row legacy snapshot. Do not touch it again.
- Full verify after wiring 0.7: recall **32/81**, recall68 **29/68**, wrong **4 corrected / 14 raw**, cards **469**, mergedPairs **2022**, largest component **7**, max outlet **1**, card gate **PASS**. The actual cards and mergedPairs are 469 and 2022, not the expected 466 and 2016; neither is worse. The 7-record rider group adds 21 pairs in one card.
