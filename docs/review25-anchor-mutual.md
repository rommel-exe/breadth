# Review 25 round 7: mutual-best anchor sweep

Base metrics (default path, anchors not wired): {"recall": "32/81", "recall81": 32, "groups81": 81, "recall68": 29, "groups68": 68, "wrongCorrected": 4, "wrongRaw": 14, "cards": 469, "mergedPairs": 2022, "largestComponent": 22, "maxOutlet": 7, "cardGateBad": 0}

| minSh | dfCap | Weight | Accepted edges | Refused by merge guard | Title no-content pairs | Recall /81 | Recall /68 | Wrong corrected | Wrong raw | Cards | mergedPairs | Largest | Max outlet | Card gate bad | Guard | Failed limits |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | 10 | on | 95 | 14 | 55 | 34/81 | 31/68 | 14 | 24 | 530 | 2324 | 23 | 7 | 0 | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 2 | 10 | on | 47 | 3 | 21 | 34/81 | 31/68 | 4 | 14 | 495 | 2201 | 23 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 3 | 10 | on | 27 | 2 | 9 | 33/81 | 30/68 | 4 | 14 | 480 | 2150 | 22 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 1 | 10 | off | 63 | 10 | 30 | 34/81 | 31/68 | 9 | 19 | 503 | 2264 | 23 | 7 | 0 | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 2 | 10 | off | 43 | 2 | 18 | 34/81 | 31/68 | 4 | 14 | 492 | 2196 | 23 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 3 | 10 | off | 27 | 2 | 9 | 33/81 | 30/68 | 4 | 14 | 480 | 2150 | 22 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 1 | 20 | on | 99 | 14 | 59 | 34/81 | 31/68 | 14 | 24 | 534 | 2328 | 23 | 7 | 0 | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 2 | 20 | on | 55 | 4 | 27 | 34/81 | 31/68 | 4 | 14 | 500 | 2219 | 23 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 3 | 20 | on | 31 | 2 | 11 | 33/81 | 30/68 | 4 | 14 | 481 | 2177 | 23 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 1 | 20 | off | 58 | 9 | 24 | 34/81 | 31/68 | 9 | 19 | 497 | 2265 | 23 | 7 | 0 | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 2 | 20 | off | 43 | 3 | 16 | 34/81 | 31/68 | 4 | 14 | 489 | 2204 | 23 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 3 | 20 | off | 28 | 2 | 8 | 33/81 | 30/68 | 4 | 14 | 479 | 2171 | 23 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 1 | 40 | on | 98 | 14 | 58 | 34/81 | 31/68 | 14 | 24 | 532 | 2328 | 23 | 7 | 0 | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 2 | 40 | on | 57 | 5 | 29 | 34/81 | 31/68 | 4 | 14 | 502 | 2221 | 23 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 3 | 40 | on | 34 | 2 | 13 | 33/81 | 30/68 | 4 | 14 | 483 | 2181 | 23 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 1 | 40 | off | 54 | 8 | 23 | 34/81 | 31/68 | 5 | 15 | 500 | 2217 | 23 | 7 | 0 | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 2 | 40 | off | 46 | 3 | 20 | 34/81 | 31/68 | 4 | 14 | 493 | 2208 | 23 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |
| 3 | 40 | off | 30 | 2 | 10 | 33/81 | 30/68 | 4 | 14 | 482 | 2174 | 23 | 7 | 0 | FAIL | wrong pair guard > 4, new wrong pairs > 0, last guard not ok |

Selected setting: none

Added pairs under selected setting:

- none

Wrong pairs that appeared under selected setting:

- none
