# Review 25 round 11: one evidence score

Truth file: `docs/event-2b-anchor-pairs-truth.csv` SHA-256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (matches frozen expected: True). Labels: 119 same_event, 30 wrong, 14 unclear. Frozen note: `docs/event-2b-anchor-pairs-truth-frozen.md`. No label changed this round.

Truth hard vetoes: {"allTruthPairs": 163, "nonEventVeto": {"wrong": 20, "same_event": 3, "unclear": 6}, "cardNonEventVeto": {"wrong": 20, "same_event": 3, "unclear": 6}, "specificPlaceConflictVeto": {}, "hardVetoAny": {"wrong": 20, "same_event": 3, "unclear": 6}, "nonEventCardPairsVeto": 29}.

Candidate pairs: {"afterAnchorPairs": 8863, "afterperson_map": 13512, "afterorg_map": 14622, "afterPlacePairs": 296027, "textScanPairs": 2730501, "textOnlyPairsAdded": 24824, "beforeFinalVetoPairs": 320851, "candidatePairs": 134563}.

Bar: coverage >= 100/163; strict precision over joined truth pairs >= 0.95; wrong truth pairs <= 8; recall >= 34/81; recall68 >= 30/68; guard wrong <= 4, component <= 40, outlet <= 8, card gate bad 0. Held-out half bar is scaled to coverage >= 50, strict >= 0.95, wrong <= 4, plus the same guard limits.

All held-out halves and whole-set bar pass: **False**. Nothing wired: the fixed bar does not pass on the whole set and both held-out halves.

## Model: evenTrain

Train parity: 0; train rows: 61 {"same_event": 52, "unclear": 4, "wrong": 5}.

Weights: `{"anchor_headline": 0.831781, "anchor_lede_subject": 1.193642, "anchor_repeated": 0.357106, "text_similarity": 1.137349, "shared_specific_place": 0.582258, "shared_named_person": 1.043062, "shared_organisation": -1.67546, "day_gap_days": 0.155619, "action_same": 0.656979, "action_compatible": -0.195176, "action_incompatible": 0.0, "action_unknown": -0.772118}`; intercept `0.355117`.

Max zero-content score at text floor: 1.1258; selected threshold above it: True.

Best strict>=0.95 edge-guarded sweep: `{"whole": {"accepted": 88, "same_event": 84, "wrong": 2, "unclear": 2, "strictPrecision": 0.9545, "threshold": 1.6117301641685726}, "0": {"accepted": 47, "same_event": 45, "wrong": 1, "unclear": 1, "strictPrecision": 0.9574, "threshold": 1.6255647104849351}, "1": {"accepted": 41, "same_event": 39, "wrong": 1, "unclear": 1, "strictPrecision": 0.9512, "threshold": 1.6117301641685726}}`.

Best unfiltered edge-guarded sweep: `{"whole": {"accepted": 92, "same_event": 84, "wrong": 4, "unclear": 4, "strictPrecision": 0.913, "threshold": 1.3690144219668872}, "0": {"accepted": 49, "same_event": 45, "wrong": 2, "unclear": 2, "strictPrecision": 0.9184, "threshold": 1.4101564991339128}, "1": {"accepted": 43, "same_event": 39, "wrong": 2, "unclear": 2, "strictPrecision": 0.907, "threshold": 1.3690144219668872}}`.

Selected threshold (train-half tuned): `1.6255647104849351`. Whole truth: `{"accepted": 87, "same_event": 84, "wrong": 2, "unclear": 1, "strictPrecision": 0.9655, "wholeSetStrict": 0.5153, "wrongIds": [3, 110], "unclearIds": [76]}`. Held-out/train half: `{"accepted": 40, "same_event": 39, "wrong": 1, "unclear": 0, "strictPrecision": 0.975, "wholeSetStrict": 0.2393, "wrongIds": [3], "unclearIds": []}` / `{"accepted": 47, "same_event": 45, "wrong": 1, "unclear": 1, "strictPrecision": 0.9574, "wholeSetStrict": 0.2761, "wrongIds": [110], "unclearIds": [76]}`.

Engine at selected threshold: `{"recall": "41/81", "recall81": 41, "groups81": 81, "recall68": 38, "groups68": 68, "wrongCorrected": 1153, "wrongRaw": 1165, "cards": 362, "mergedPairs": 13158, "largestComponent": 40, "maxOutlet": 8, "cardGateBad": 0, "guardPass": false}`.

Whole bar: `{"pass": false, "checks": {"coverageTruthMin": false, "strictPrecisionMin": true, "wrongAcceptedMax": true, "recall81Min": true, "recall68Min": true, "guardWrongMax": false, "guardComponentMax": true, "guardOutletMax": true, "guardCardGateBadMax": true}, "failed": ["coverageTruthMin", "guardWrongMax"]}`.

Held-out half bar: `{"pass": false, "checks": {"coverageTruthMin": false, "strictPrecisionMin": true, "wrongAcceptedMax": true, "guardWrongMax": false, "guardComponentMax": true, "guardOutletMax": true, "guardCardGateBadMax": true}, "failed": ["coverageTruthMin", "guardWrongMax"]}`.

Best whole truth coverage at strict>=0.95 (threshold `1.6117301641685726`): truth `{"accepted": 88, "same_event": 84, "wrong": 2, "unclear": 2, "strictPrecision": 0.9545, "wholeSetStrict": 0.5153, "wrongIds": [3, 110], "unclearIds": [43, 76]}`; engine `{"recall": "41/81", "recall81": 41, "groups81": 81, "recall68": 38, "groups68": 68, "wrongCorrected": 1167, "wrongRaw": 1179, "cards": 362, "mergedPairs": 13371, "largestComponent": 40, "maxOutlet": 8, "cardGateBad": 0, "guardPass": false}`; bar `{"pass": false, "checks": {"coverageTruthMin": false, "strictPrecisionMin": true, "wrongAcceptedMax": true, "recall81Min": true, "recall68Min": true, "guardWrongMax": false, "guardComponentMax": true, "guardOutletMax": true, "guardCardGateBadMax": true}, "failed": ["coverageTruthMin", "guardWrongMax"]}`.

## Model: oddTrain

Train parity: 1; train rows: 64 {"wrong": 5, "same_event": 55, "unclear": 4}.

Weights: `{"anchor_headline": 0.943634, "anchor_lede_subject": 0.644016, "anchor_repeated": 1.434601, "text_similarity": 1.178888, "shared_specific_place": 0.600699, "shared_named_person": 0.742248, "shared_organisation": -2.205707, "day_gap_days": 0.113099, "action_same": 0.285029, "action_compatible": -1.119689, "action_incompatible": 0.0, "action_unknown": -0.072253}`; intercept `0.888476`.

Max zero-content score at text floor: 1.2914; selected threshold above it: True.

Best strict>=0.95 edge-guarded sweep: `{"whole": {"accepted": 91, "same_event": 87, "wrong": 2, "unclear": 2, "strictPrecision": 0.956, "threshold": 1.8797641540886363}, "0": {"accepted": 46, "same_event": 44, "wrong": 1, "unclear": 1, "strictPrecision": 0.9565, "threshold": 2.6457613235241584}, "1": {"accepted": 44, "same_event": 42, "wrong": 2, "unclear": 0, "strictPrecision": 0.9545, "threshold": 1.585779168195932}}`.

Best unfiltered edge-guarded sweep: `{"whole": {"accepted": 97, "same_event": 90, "wrong": 4, "unclear": 3, "strictPrecision": 0.9278, "threshold": 1.3339002244541969}, "0": {"accepted": 51, "same_event": 47, "wrong": 2, "unclear": 2, "strictPrecision": 0.9216, "threshold": 1.5915372694359275}, "1": {"accepted": 46, "same_event": 43, "wrong": 2, "unclear": 1, "strictPrecision": 0.9348, "threshold": 1.3339002244541969}}`.

Selected threshold (train-half tuned): `1.585779168195932`. Whole truth: `{"accepted": 95, "same_event": 89, "wrong": 4, "unclear": 2, "strictPrecision": 0.9368, "wholeSetStrict": 0.546, "wrongIds": [3, 39, 48, 110], "unclearIds": [16, 76]}`. Held-out/train half: `{"accepted": 51, "same_event": 47, "wrong": 2, "unclear": 2, "strictPrecision": 0.9216, "wholeSetStrict": 0.2883, "wrongIds": [48, 110], "unclearIds": [16, 76]}` / `{"accepted": 44, "same_event": 42, "wrong": 2, "unclear": 0, "strictPrecision": 0.9545, "wholeSetStrict": 0.2577, "wrongIds": [3, 39], "unclearIds": []}`.

Engine at selected threshold: `{"recall": "46/81", "recall81": 46, "groups81": 81, "recall68": 42, "groups68": 68, "wrongCorrected": 1145, "wrongRaw": 1152, "cards": 302, "mergedPairs": 22937, "largestComponent": 40, "maxOutlet": 8, "cardGateBad": 0, "guardPass": false}`.

Whole bar: `{"pass": false, "checks": {"coverageTruthMin": false, "strictPrecisionMin": false, "wrongAcceptedMax": true, "recall81Min": true, "recall68Min": true, "guardWrongMax": false, "guardComponentMax": true, "guardOutletMax": true, "guardCardGateBadMax": true}, "failed": ["coverageTruthMin", "strictPrecisionMin", "guardWrongMax"]}`.

Held-out half bar: `{"pass": false, "checks": {"coverageTruthMin": true, "strictPrecisionMin": false, "wrongAcceptedMax": true, "guardWrongMax": false, "guardComponentMax": true, "guardOutletMax": true, "guardCardGateBadMax": true}, "failed": ["strictPrecisionMin", "guardWrongMax"]}`.

Best whole truth coverage at strict>=0.95 (threshold `1.8797641540886363`): truth `{"accepted": 91, "same_event": 87, "wrong": 2, "unclear": 2, "strictPrecision": 0.956, "wholeSetStrict": 0.5337, "wrongIds": [3, 110], "unclearIds": [16, 76]}`; engine `{"recall": "45/81", "recall81": 45, "groups81": 81, "recall68": 41, "groups68": 68, "wrongCorrected": 777, "wrongRaw": 784, "cards": 346, "mergedPairs": 15237, "largestComponent": 40, "maxOutlet": 8, "cardGateBad": 0, "guardPass": false}`; bar `{"pass": false, "checks": {"coverageTruthMin": false, "strictPrecisionMin": true, "wrongAcceptedMax": true, "recall81Min": true, "recall68Min": true, "guardWrongMax": false, "guardComponentMax": true, "guardOutletMax": true, "guardCardGateBadMax": true}, "failed": ["coverageTruthMin", "guardWrongMax"]}`.

## Model: allTruth

Train parity: None; train rows: 125 {"same_event": 107, "wrong": 10, "unclear": 8}.

Weights: `{"anchor_headline": 0.855478, "anchor_lede_subject": 0.908834, "anchor_repeated": 0.846292, "text_similarity": 1.13201, "shared_specific_place": 0.572806, "shared_named_person": 0.908168, "shared_organisation": -1.988724, "day_gap_days": 0.157491, "action_same": 0.458525, "action_compatible": -0.514536, "action_incompatible": 0.0, "action_unknown": -0.398223}`; intercept `0.638882`.

Max zero-content score at text floor: 1.2106; selected threshold above it: True.

Best strict>=0.95 edge-guarded sweep: `{"whole": {"accepted": 91, "same_event": 87, "wrong": 2, "unclear": 2, "strictPrecision": 0.956, "threshold": 1.792251243959037}, "0": {"accepted": 46, "same_event": 44, "wrong": 1, "unclear": 1, "strictPrecision": 0.9565, "threshold": 2.285541690342943}, "1": {"accepted": 44, "same_event": 42, "wrong": 2, "unclear": 0, "strictPrecision": 0.9545, "threshold": 1.5905560671070011}}`.

Best unfiltered edge-guarded sweep: `{"whole": {"accepted": 95, "same_event": 88, "wrong": 4, "unclear": 3, "strictPrecision": 0.9263, "threshold": 1.4527177819008474}, "0": {"accepted": 50, "same_event": 46, "wrong": 2, "unclear": 2, "strictPrecision": 0.92, "threshold": 1.5720997244880226}, "1": {"accepted": 45, "same_event": 42, "wrong": 2, "unclear": 1, "strictPrecision": 0.9333, "threshold": 1.4527177819008474}}`.

Selected threshold (train-half tuned): `1.792251243959037`. Whole truth: `{"accepted": 91, "same_event": 87, "wrong": 2, "unclear": 2, "strictPrecision": 0.956, "wholeSetStrict": 0.5337, "wrongIds": [3, 110], "unclearIds": [16, 76]}`. Held-out/train half: `null` / `{"accepted": 91, "same_event": 87, "wrong": 2, "unclear": 2, "strictPrecision": 0.956, "wholeSetStrict": 0.5337, "wrongIds": [3, 110], "unclearIds": [16, 76]}`.

Engine at selected threshold: `{"recall": "43/81", "recall81": 43, "groups81": 81, "recall68": 39, "groups68": 68, "wrongCorrected": 923, "wrongRaw": 934, "cards": 352, "mergedPairs": 14174, "largestComponent": 40, "maxOutlet": 8, "cardGateBad": 0, "guardPass": false}`.

Whole bar: `{"pass": false, "checks": {"coverageTruthMin": false, "strictPrecisionMin": true, "wrongAcceptedMax": true, "recall81Min": true, "recall68Min": true, "guardWrongMax": false, "guardComponentMax": true, "guardOutletMax": true, "guardCardGateBadMax": true}, "failed": ["coverageTruthMin", "guardWrongMax"]}`.

Held-out half bar: `null`.

Best whole truth coverage at strict>=0.95 (threshold `1.792251243959037`): truth `{"accepted": 91, "same_event": 87, "wrong": 2, "unclear": 2, "strictPrecision": 0.956, "wholeSetStrict": 0.5337, "wrongIds": [3, 110], "unclearIds": [16, 76]}`; engine `{"recall": "43/81", "recall81": 43, "groups81": 81, "recall68": 39, "groups68": 68, "wrongCorrected": 923, "wrongRaw": 934, "cards": 352, "mergedPairs": 14174, "largestComponent": 40, "maxOutlet": 8, "cardGateBad": 0, "guardPass": false}`; bar `{"pass": false, "checks": {"coverageTruthMin": false, "strictPrecisionMin": true, "wrongAcceptedMax": true, "recall81Min": true, "recall68Min": true, "guardWrongMax": false, "guardComponentMax": true, "guardOutletMax": true, "guardCardGateBadMax": true}, "failed": ["coverageTruthMin", "guardWrongMax"]}`.

## Feature contributions (final all-truth model)

| Feature | Weight | Active same | Active wrong/unclear | Mean contribution same | Mean contribution wrong/unclear | Gap |
|---|---:|---:|---:|---:|---:|---:|
| anchor_headline | 0.8555 | 62 | 5 | 0.4957 | 0.2376 | 0.2581 |
| anchor_lede_subject | 0.9088 | 9 | 0 | 0.0764 | 0.0000 | 0.0764 |
| anchor_repeated | 0.8463 | 19 | 1 | 0.1503 | 0.0470 | 0.1033 |
| text_similarity | 1.1320 | 105 | 15 | 0.2749 | 0.2028 | 0.0721 |
| shared_specific_place | 0.5728 | 30 | 2 | 0.1606 | 0.0636 | 0.0969 |
| shared_named_person | 0.9082 | 49 | 2 | 0.4159 | 0.1009 | 0.3150 |
| shared_organisation | -1.9887 | 7 | 7 | -0.1301 | -0.7734 | 0.6433 |
| day_gap_days | 0.1575 | 107 | 18 | 0.0709 | 0.0857 | -0.0148 |
| action_same | 0.4585 | 89 | 13 | 0.3814 | 0.3312 | 0.0502 |
| action_compatible | -0.5145 | 3 | 2 | -0.0144 | -0.0572 | 0.0427 |
| action_incompatible | 0.0000 | 0 | 0 | 0.0000 | 0.0000 | 0.0000 |
| action_unknown | -0.3982 | 15 | 3 | -0.0558 | -0.0664 | 0.0105 |

Intercept: `{"weight": 0.638882, "meanContributionSameEvent": 0.638882, "meanContributionWrongUnclear": 0.638882}`.

## Conclusion

Nothing wired: the fixed bar does not pass on the whole set and both held-out halves.

No threshold, feature rule, or special case for one pair was added to force the bar.  Every number above comes from the same frozen truth file and the real engine scorer.

## Real gate at end

`python3 tools/event_2b_measure.py` completed (exit 0) on this head; gate
**passed false**: real-news audit group recall **0.3333 (28/84)** < 0.95;
full 411-pair audit precision **0.9304 (815/876, 61 wrong pairs)** < 0.96;
full audit wrong pairs **61** != 0; link coverage **0.2994 (203/678)** < 0.6.
Same four numbers as round 10 because nothing was wired.
