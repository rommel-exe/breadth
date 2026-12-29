# Event2b on the 67 wrong audit merge pairs

Snapshot: 2026-12-29T07:32:30Z. Rows from `docs/event-2b-audit-merge-pairs.json` and appendix.

| Row | Fault | event2b action | event2b reason code |
|---:|---|---|---|
| 30 | Opinion/analysis | blocked | `piece_type_mismatch:live_blog_vs_straight_news` |
| 31 | Opinion/analysis | merged | `ok` |
| 32 | Live blog | blocked | `piece_type_mismatch:live_blog_vs_straight_news` |
| 33 | Live blog | blocked | `piece_type_mismatch:live_blog_vs_straight_news` |
| 34 | Opinion/analysis | blocked | `piece_type_mismatch:analysis_vs_straight_news` |
| 37 | Stage/update | split | `place_mismatch` |
| 45 | Opinion/analysis | blocked | `piece_type_mismatch:analysis_vs_straight_news` |
| 46 | Opinion/analysis | merged | `ok` |
| 47 | Opinion/analysis | merged | `ok` |
| 48 | Different event | blocked | `piece_type_mismatch:analysis_vs_straight_news` |
| 49 | Stage/update | blocked | `piece_type_mismatch:analysis_vs_straight_news` |
| 50 | Opinion/analysis | blocked | `piece_type_mismatch:straight_news_vs_live_blog` |
| 51 | Live blog | blocked | `piece_type_mismatch:straight_news_vs_live_blog` |
| 52 | Stage/update | split | `place_mismatch` |
| 59 | Opinion/analysis | blocked | `piece_type_mismatch:analysis_vs_straight_news` |
| 60 | Stage/update | merged | `ok` |
| 61 | Opinion/analysis | merged | `ok` |
| 62 | Opinion/analysis | merged | `ok` |
| 63 | Stage/update | blocked | `piece_type_mismatch:analysis_vs_straight_news` |
| 64 | Stage/update | merged | `ok` |
| 65 | Stage/update | merged | `ok` |
| 66 | Opinion/analysis | merged | `ok` |
| 67 | Opinion/analysis | merged | `ok` |
| 68 | Opinion/analysis | merged | `ok` |
| 69 | Live blog | blocked | `piece_type_mismatch:straight_news_vs_live_blog` |
| 70 | Live blog | blocked | `piece_type_mismatch:straight_news_vs_live_blog` |
| 71 | Opinion/analysis | merged | `ok` |
| 72 | Stage/update | split | `place_mismatch` |
| 73 | Opinion/analysis | split | `slot_or_grouping_split` |
| 74 | Opinion/analysis | split | `slot_or_grouping_split` |
| 77 | Stage/update | merged | `ok` |
| 79 | Opinion/analysis | blocked | `piece_type_mismatch:opinion_vs_straight_news` |
| 81 | Stage/update | merged | `ok` |
| 82 | Stage/update | split | `place_mismatch` |
| 83 | Stage/update | split | `place_mismatch` |
| 84 | Opinion/analysis | split | `slot_or_grouping_split` |
| 85 | Opinion/analysis | split | `slot_or_grouping_split` |
| 86 | Stage/update | merged | `ok` |
| 87 | Stage/update | merged | `ok` |
| 88 | Stage/update | merged | `ok` |
| 89 | Stage/update | merged | `ok` |
| 90 | Opinion/analysis | blocked | `piece_type_mismatch:opinion_vs_straight_news` |
| 92 | Different event | merged | `ok` |
| 93 | Different event | merged | `ok` |
| 94 | Stage/update | merged | `ok` |
| 95 | Stage/update | merged | `ok` |
| 96 | Different event | merged | `ok` |
| 97 | Opinion/analysis | merged | `ok` |
| 98 | Different event | merged | `ok` |
| 99 | Stage/update | merged | `ok` |
| 100 | Stage/update | merged | `ok` |
| 101 | Stage/update | merged | `ok` |
| 102 | Stage/update | split | `slot_or_grouping_split` |
| 103 | Stage/update | split | `place_mismatch` |
| 105 | Stage/update | split | `place_mismatch` |
| 106 | Different event | split | `slot_or_grouping_split` |
| 107 | Different event | split | `place_mismatch` |
| 108 | Opinion/analysis | split | `slot_or_grouping_split` |
| 109 | Different event | split | `slot_or_grouping_split` |
| 110 | Stage/update | merged | `ok` |
| 121 | Stage/update | blocked | `subject_mismatch:person:jarman_impey_vs_organisation:afl` |
| 129 | Stage/update | merged | `ok` |
| 146 | Different event | blocked | `region_only_subject` |
| 147 | Different event | blocked | `region_only_subject` |
| 148 | Different event | blocked | `region_only_subject` |
| 149 | Different event | blocked | `region_only_subject` |
| 150 | Different event | blocked | `region_only_subject` |

## Totals by fault

| Fault | merged | blocked | split |
|---|---:|---:|---:|
| Different event | 4 | 6 | 3 |
| Live blog | 0 | 5 | 0 |
| Opinion/analysis | 10 | 7 | 5 |
| Stage/update | 16 | 3 | 8 |

## Reason codes on wrong rows

| Reason code | Rows |
|---|---:|
| `ok` | 30 |
| `place_mismatch` | 8 |
| `slot_or_grouping_split` | 8 |
| `piece_type_mismatch:analysis_vs_straight_news` | 6 |
| `region_only_subject` | 5 |
| `piece_type_mismatch:straight_news_vs_live_blog` | 4 |
| `piece_type_mismatch:live_blog_vs_straight_news` | 3 |
| `piece_type_mismatch:opinion_vs_straight_news` | 2 |
| `subject_mismatch:person:jarman_impey_vs_organisation:afl` | 1 |
