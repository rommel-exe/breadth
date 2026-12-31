# Review 25 round 12: model-shape candidates

Frozen truth SHA-256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (119 same_event, 30 wrong, 14 unclear). Weights, bias and threshold are the round-11 all-truth fit; no threshold tuning was done this round.

Bar: coverage >=100/163, strict precision >=0.95, wrong truth <=8, recall >=34/81, recall68 >=30/68, engine wrong <=4, component <=40, outlet <=8, card gate bad 0.

| Model | Truth accepted | Coverage | Strict | same/wrong/unclear | Recall /81 | Recall /68 | Wrong corrected | Component | Outlet | Card gate bad | Bar pass | Failed checks |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|
| baseline_round11 | 91 | 0.5583 | 0.9560 | 87/2/2 | 43/81 | 39 | 838 | 40 | 8 | 0 | false | coverageTruthMin, guardWrongMax |
| cluster_triangles_only | 66 | 0.4049 | 0.9697 | 64/2/0 | 38/81 | 34 | 615 | 40 | 8 | 0 | false | coverageTruthMin, guardWrongMax |
| cluster_triangles_or_families | 70 | 0.4294 | 0.9571 | 67/2/1 | 41/81 | 37 | 628 | 40 | 8 | 0 | false | coverageTruthMin, guardWrongMax |
| group_scoring | 93 | 0.5706 | 0.9355 | 87/4/2 | 46/81 | 42 | 1332 | 40 | 8 | 0 | false | coverageTruthMin, strictPrecisionMin, guardWrongMax |

## Method notes

### baseline_round11

Truth wrong idx: `[3, 110]`; unclear idx: `[16, 76]`.
Info: `{"note": "round-11 pairwise rule"}`.

### cluster_triangles_only

Truth wrong idx: `[3, 110]`; unclear idx: `[]`.
Info: `{"acceptedEdges": 1196, "mergedComponents": 74, "droppedCards": 548, "refusedByComponentGuard": 2134, "refusedByCardGate": 1174, "mode": "triangles_only", "clusterSupport": {"thresholdEdges": 4945, "trianglesSupported": 4504, "familiesSupported": 2770, "bothSupported": 2625, "refusedLone": 441}, "threshold": 1.792251243959037}`.

### cluster_triangles_or_families

Truth wrong idx: `[3, 110]`; unclear idx: `[76]`.
Info: `{"acceptedEdges": 1257, "mergedComponents": 100, "droppedCards": 638, "refusedByComponentGuard": 2136, "refusedByCardGate": 1256, "mode": "triangles_or_families", "clusterSupport": {"thresholdEdges": 4945, "trianglesSupported": 4504, "familiesSupported": 2770, "bothSupported": 2625, "refusedLone": 296}, "threshold": 1.792251243959037}`.

### group_scoring

Truth wrong idx: `[3, 39, 48, 110]`; unclear idx: `[76, 83]`.
Info: `{"keptGroups": 122, "keptGroupSizes": [7, 24, 8, 14, 13, 6, 4, 6, 3, 3, 13, 7, 2, 6, 9, 4, 16, 6, 23, 6, 22, 26, 7, 12, 11, 6, 15, 5, 7, 16, 10, 5, 9, 18, 7, 10, 6, 6, 6, 26, 8, 7, 6, 10, 18, 13, 20, 7, 21, 25, 5, 2, 20, 22, 15, 4, 24, 4, 6, 12, 11, 26, 3, 9, 16, 23, 22, 7, 24, 4, 23, 13, 15, 4, 12, 8, 8, 7, 12, 12, 8, 6, 17, 2, 5, 11, 3, 8, 5, 3, 9, 2, 14, 3, 5, 3, 16, 8, 28, 4, 5, 17, 5, 10, 23, 17, 8, 3, 13, 7, 3, 10, 11, 7, 4, 4, 4, 2, 2, 13, 2, 11], "permissiveThreshold": 1.0, "supportBonus": 0.2, "groupScoring": {"permissiveEdges": 38288, "candidateGroups": 177, "groupsWithConflict": 34346, "splitByConflict": 34346, "splitByScore": 64, "splitByGuard": 1158, "refusedByConflictAtGroup": 34346, "refusedByGuardAtGroup": 1158, "keptGroups": 122, "singletonsFromSplit": 119}, "threshold": 1.792251243959037}`.

## Conclusion

Nothing wired: at least one fixed bar fails.

No wire, no threshold change and no special case for one pair.
