# Anchor assignment before and after (150 labelled wrong-pair audit)

Snapshot: 2026-12-29T07:32:30Z. Before = review-5 commit c2c10ac cards loaded from `docs/event-2b-review5-cards.json`. After = today's engine on the same snapshot.

| Rule | Merged pairs | Correct rows merged | Wrong merged | Wrong by fault | Merged pair precision |
|---|---:|---:|---:|---|---:|
| Before: review 5 c2c10ac | 92 | 62 | 30 | Different event 4, Opinion/analysis 10, Stage/update 16 | 0.6739 |
| After: today | 32 | 30 | 2 | Opinion/analysis 2 | 0.9375 |

Wrong merges removed by anchor assignment: 28.

