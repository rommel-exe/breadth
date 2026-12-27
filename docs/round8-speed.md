# Round 8 speed test

Articles regrouped per run: 1375. Runs: 10. Output stories each run: [999].

| Run | Seconds |
|---:|---:|
| 1 | 7.05 |
| 2 | 7.37 |
| 3 | 7.49 |
| 4 | 7.61 |
| 5 | 7.58 |
| 6 | 7.54 |
| 7 | 7.51 |
| 8 | 7.46 |
| 9 | 7.60 |
| 10 | 7.45 |

Total: 74.65 s. Average: 7.47 s per regrouping. Slowest: 7.61 s.

Workflow timeout-minutes values: [('apply-round8.yml', 10), ('collect.yml', 10), ('link-check.yml', 15), ('tests.yml', 15)].
One live run is the single regrouping time above, plus feed fetch time. Even the slowest single run above is far inside the workflow limit.
