# Review 25 round 9: prominence and non-event anchor sweep

Rows: 108 = min shared 1/2/3 x df cap 10/20/40 x weight on/off x prominence 0/300/600 x non-event exclusion off/on; specific-place veto fixed on.

Guard: wrong corrected <= 4, component <= 40, outlet <= 8, card gate bad 0. Truth: precision >= 0.95 and wrong <= 8 of 163.

Rows passing guard: **78**; passing truth: **7**; passing both: **4**.

| minSh | dfCap | Weight | Prominence | Non-event off/on | Accepted | Non-event vetoes | Recall /81 | Wrong corrected | Cards | mergedPairs | Largest | Max outlet | Card gate bad | Truth matched | Truth same | Truth wrong | Truth unclear | Truth precision | Guard | Truth pass | Both pass | Failed limits | Truth wrong IDs |
|---:|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|---|---|
| 1 | 10 | on | title_only | off/off | 37 | 0 | 34/81 | 5 | 496 | 2095 | 22 | 7 | 0 | 10 | 4 | 2 | 4 | 0.6667 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 1 | 10 | on | title_only | off/on | 36 | 135 | 34/81 | 5 | 499 | 2085 | 22 | 7 | 0 | 8 | 4 | 2 | 2 | 0.6667 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 10 | on | title_only | off/off | 5 | 0 | 32/81 | 4 | 473 | 2031 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 2 | 10 | on | title_only | off/on | 5 | 1 | 32/81 | 4 | 473 | 2031 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 10 | on | title_only | off/off | 0 | 0 | 32/81 | 4 | 469 | 2022 | 22 | 7 | 0 | 0 | 0 | 0 | 0 | 0.0 | PASS | FAIL | FAIL | none | none |
| 3 | 10 | on | title_only | off/on | 0 | 0 | 32/81 | 4 | 469 | 2022 | 22 | 7 | 0 | 0 | 0 | 0 | 0 | 0.0 | PASS | FAIL | FAIL | none | none |
| 1 | 10 | off | title_only | off/off | 34 | 0 | 34/81 | 4 | 494 | 2091 | 22 | 7 | 0 | 10 | 4 | 2 | 4 | 0.6667 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 10 | off | title_only | off/on | 34 | 135 | 34/81 | 4 | 497 | 2083 | 22 | 7 | 0 | 8 | 4 | 2 | 2 | 0.6667 | PASS | FAIL | FAIL | none | 135,142 |
| 2 | 10 | off | title_only | off/off | 5 | 0 | 32/81 | 4 | 473 | 2031 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 2 | 10 | off | title_only | off/on | 5 | 1 | 32/81 | 4 | 473 | 2031 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 10 | off | title_only | off/off | 0 | 0 | 32/81 | 4 | 469 | 2022 | 22 | 7 | 0 | 0 | 0 | 0 | 0 | 0.0 | PASS | FAIL | FAIL | none | none |
| 3 | 10 | off | title_only | off/on | 0 | 0 | 32/81 | 4 | 469 | 2022 | 22 | 7 | 0 | 0 | 0 | 0 | 0 | 0.0 | PASS | FAIL | FAIL | none | none |
| 1 | 20 | on | title_only | off/off | 38 | 0 | 34/81 | 5 | 497 | 2096 | 22 | 7 | 0 | 10 | 4 | 2 | 4 | 0.6667 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 1 | 20 | on | title_only | off/on | 37 | 371 | 34/81 | 5 | 500 | 2086 | 22 | 7 | 0 | 8 | 4 | 2 | 2 | 0.6667 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 20 | on | title_only | off/off | 5 | 0 | 32/81 | 4 | 473 | 2031 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 2 | 20 | on | title_only | off/on | 5 | 25 | 32/81 | 4 | 473 | 2031 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 20 | on | title_only | off/off | 1 | 0 | 32/81 | 4 | 469 | 2027 | 22 | 7 | 0 | 5 | 3 | 2 | 0 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 20 | on | title_only | off/on | 1 | 0 | 32/81 | 4 | 469 | 2027 | 22 | 7 | 0 | 5 | 3 | 2 | 0 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 20 | off | title_only | off/off | 33 | 0 | 34/81 | 4 | 493 | 2090 | 22 | 7 | 0 | 10 | 4 | 2 | 4 | 0.6667 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 20 | off | title_only | off/on | 33 | 371 | 34/81 | 4 | 496 | 2082 | 22 | 7 | 0 | 8 | 4 | 2 | 2 | 0.6667 | PASS | FAIL | FAIL | none | 135,142 |
| 2 | 20 | off | title_only | off/off | 5 | 0 | 32/81 | 4 | 473 | 2031 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 2 | 20 | off | title_only | off/on | 5 | 25 | 32/81 | 4 | 473 | 2031 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 20 | off | title_only | off/off | 1 | 0 | 32/81 | 4 | 469 | 2027 | 22 | 7 | 0 | 5 | 3 | 2 | 0 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 20 | off | title_only | off/on | 1 | 0 | 32/81 | 4 | 469 | 2027 | 22 | 7 | 0 | 5 | 3 | 2 | 0 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 40 | on | title_only | off/off | 38 | 0 | 34/81 | 5 | 497 | 2096 | 22 | 7 | 0 | 10 | 4 | 2 | 4 | 0.6667 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 1 | 40 | on | title_only | off/on | 37 | 835 | 34/81 | 5 | 500 | 2086 | 22 | 7 | 0 | 8 | 4 | 2 | 2 | 0.6667 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 40 | on | title_only | off/off | 8 | 0 | 32/81 | 4 | 471 | 2069 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 2 | 40 | on | title_only | off/on | 5 | 41 | 32/81 | 4 | 473 | 2031 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 40 | on | title_only | off/off | 3 | 0 | 32/81 | 4 | 468 | 2047 | 22 | 7 | 0 | 5 | 3 | 2 | 0 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 40 | on | title_only | off/on | 1 | 2 | 32/81 | 4 | 469 | 2027 | 22 | 7 | 0 | 5 | 3 | 2 | 0 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 40 | off | title_only | off/off | 35 | 0 | 34/81 | 4 | 492 | 2120 | 22 | 7 | 0 | 10 | 4 | 2 | 4 | 0.6667 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 40 | off | title_only | off/on | 33 | 835 | 34/81 | 4 | 496 | 2082 | 22 | 7 | 0 | 8 | 4 | 2 | 2 | 0.6667 | PASS | FAIL | FAIL | none | 135,142 |
| 2 | 40 | off | title_only | off/off | 8 | 0 | 32/81 | 4 | 471 | 2069 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 2 | 40 | off | title_only | off/on | 5 | 41 | 32/81 | 4 | 473 | 2031 | 22 | 7 | 0 | 6 | 3 | 2 | 1 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 40 | off | title_only | off/off | 3 | 0 | 32/81 | 4 | 468 | 2047 | 22 | 7 | 0 | 5 | 3 | 2 | 0 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 40 | off | title_only | off/on | 1 | 2 | 32/81 | 4 | 469 | 2027 | 22 | 7 | 0 | 5 | 3 | 2 | 0 | 0.6 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 10 | on | title_plus_300 | off/off | 50 | 0 | 35/81 | 10 | 499 | 2183 | 23 | 7 | 0 | 60 | 43 | 8 | 9 | 0.8431 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 118,119,120,133,135,140,142,145 |
| 1 | 10 | on | title_plus_300 | off/on | 47 | 232 | 35/81 | 10 | 502 | 2162 | 23 | 7 | 0 | 45 | 40 | 2 | 3 | 0.9524 | FAIL | PASS | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 10 | on | title_plus_300 | off/off | 12 | 0 | 32/81 | 4 | 475 | 2057 | 22 | 7 | 0 | 30 | 17 | 8 | 5 | 0.68 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 2 | 10 | on | title_plus_300 | off/on | 10 | 24 | 32/81 | 4 | 476 | 2044 | 22 | 7 | 0 | 17 | 14 | 2 | 1 | 0.875 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 10 | on | title_plus_300 | off/off | 3 | 0 | 32/81 | 4 | 469 | 2036 | 22 | 7 | 0 | 14 | 4 | 6 | 4 | 0.4 | PASS | FAIL | FAIL | none | 118,119,120,133,140,145 |
| 3 | 10 | on | title_plus_300 | off/on | 1 | 7 | 32/81 | 4 | 470 | 2023 | 22 | 7 | 0 | 1 | 1 | 0 | 0 | 1.0 | PASS | PASS | PASS | none | none |
| 1 | 10 | off | title_plus_300 | off/off | 38 | 0 | 34/81 | 10 | 489 | 2167 | 23 | 7 | 0 | 55 | 38 | 8 | 9 | 0.8261 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 118,119,120,133,135,140,142,145 |
| 1 | 10 | off | title_plus_300 | off/on | 37 | 232 | 34/81 | 10 | 493 | 2149 | 23 | 7 | 0 | 40 | 35 | 2 | 3 | 0.9459 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 10 | off | title_plus_300 | off/off | 10 | 0 | 32/81 | 4 | 473 | 2055 | 22 | 7 | 0 | 29 | 16 | 8 | 5 | 0.6667 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 2 | 10 | off | title_plus_300 | off/on | 9 | 24 | 32/81 | 4 | 475 | 2043 | 22 | 7 | 0 | 16 | 13 | 2 | 1 | 0.8667 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 10 | off | title_plus_300 | off/off | 3 | 0 | 32/81 | 4 | 469 | 2036 | 22 | 7 | 0 | 14 | 4 | 6 | 4 | 0.4 | PASS | FAIL | FAIL | none | 118,119,120,133,140,145 |
| 3 | 10 | off | title_plus_300 | off/on | 1 | 7 | 32/81 | 4 | 470 | 2023 | 22 | 7 | 0 | 1 | 1 | 0 | 0 | 1.0 | PASS | PASS | PASS | none | none |
| 1 | 20 | on | title_plus_300 | off/off | 53 | 0 | 35/81 | 10 | 502 | 2186 | 23 | 7 | 0 | 61 | 44 | 8 | 9 | 0.8462 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 118,119,120,133,135,140,142,145 |
| 1 | 20 | on | title_plus_300 | off/on | 51 | 553 | 35/81 | 10 | 505 | 2168 | 23 | 7 | 0 | 46 | 41 | 2 | 3 | 0.9535 | FAIL | PASS | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 20 | on | title_plus_300 | off/off | 14 | 0 | 32/81 | 4 | 477 | 2059 | 22 | 7 | 0 | 31 | 18 | 8 | 5 | 0.6923 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 2 | 20 | on | title_plus_300 | off/on | 13 | 96 | 32/81 | 4 | 478 | 2049 | 22 | 7 | 0 | 18 | 15 | 2 | 1 | 0.8824 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 20 | on | title_plus_300 | off/off | 4 | 0 | 32/81 | 4 | 469 | 2041 | 22 | 7 | 0 | 19 | 7 | 8 | 4 | 0.4667 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 3 | 20 | on | title_plus_300 | off/on | 2 | 15 | 32/81 | 4 | 470 | 2028 | 22 | 7 | 0 | 6 | 4 | 2 | 0 | 0.6667 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 20 | off | title_plus_300 | off/off | 37 | 0 | 34/81 | 10 | 490 | 2158 | 23 | 7 | 0 | 47 | 30 | 8 | 9 | 0.7895 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 118,119,120,133,135,140,142,145 |
| 1 | 20 | off | title_plus_300 | off/on | 35 | 553 | 34/81 | 10 | 494 | 2137 | 23 | 7 | 0 | 32 | 27 | 2 | 3 | 0.931 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 20 | off | title_plus_300 | off/off | 11 | 0 | 32/81 | 4 | 476 | 2048 | 22 | 7 | 0 | 21 | 8 | 8 | 5 | 0.5 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 2 | 20 | off | title_plus_300 | off/on | 10 | 96 | 32/81 | 4 | 478 | 2036 | 22 | 7 | 0 | 8 | 5 | 2 | 1 | 0.7143 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 20 | off | title_plus_300 | off/off | 4 | 0 | 32/81 | 4 | 469 | 2041 | 22 | 7 | 0 | 19 | 7 | 8 | 4 | 0.4667 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 3 | 20 | off | title_plus_300 | off/on | 2 | 15 | 32/81 | 4 | 470 | 2028 | 22 | 7 | 0 | 6 | 4 | 2 | 0 | 0.6667 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 40 | on | title_plus_300 | off/off | 55 | 0 | 35/81 | 10 | 501 | 2216 | 23 | 7 | 0 | 61 | 44 | 8 | 9 | 0.8462 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 118,119,120,133,135,140,142,145 |
| 1 | 40 | on | title_plus_300 | off/on | 51 | 1187 | 35/81 | 10 | 505 | 2168 | 23 | 7 | 0 | 46 | 41 | 2 | 3 | 0.9535 | FAIL | PASS | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 40 | on | title_plus_300 | off/off | 17 | 0 | 32/81 | 4 | 476 | 2082 | 22 | 7 | 0 | 31 | 18 | 8 | 5 | 0.6923 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 2 | 40 | on | title_plus_300 | off/on | 14 | 115 | 32/81 | 4 | 478 | 2052 | 22 | 7 | 0 | 18 | 15 | 2 | 1 | 0.8824 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 40 | on | title_plus_300 | off/off | 6 | 0 | 32/81 | 4 | 468 | 2061 | 22 | 7 | 0 | 19 | 7 | 8 | 4 | 0.4667 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 3 | 40 | on | title_plus_300 | off/on | 2 | 20 | 32/81 | 4 | 470 | 2028 | 22 | 7 | 0 | 6 | 4 | 2 | 0 | 0.6667 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 40 | off | title_plus_300 | off/off | 39 | 0 | 34/81 | 10 | 488 | 2190 | 23 | 7 | 0 | 47 | 30 | 8 | 9 | 0.7895 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 118,119,120,133,135,140,142,145 |
| 1 | 40 | off | title_plus_300 | off/on | 35 | 1187 | 34/81 | 10 | 493 | 2139 | 23 | 7 | 0 | 32 | 27 | 2 | 3 | 0.931 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 40 | off | title_plus_300 | off/off | 14 | 0 | 32/81 | 4 | 475 | 2071 | 22 | 7 | 0 | 21 | 8 | 8 | 5 | 0.5 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 2 | 40 | off | title_plus_300 | off/on | 11 | 115 | 32/81 | 4 | 478 | 2039 | 22 | 7 | 0 | 8 | 5 | 2 | 1 | 0.7143 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 40 | off | title_plus_300 | off/off | 6 | 0 | 32/81 | 4 | 468 | 2061 | 22 | 7 | 0 | 19 | 7 | 8 | 4 | 0.4667 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 3 | 40 | off | title_plus_300 | off/on | 2 | 20 | 32/81 | 4 | 470 | 2028 | 22 | 7 | 0 | 6 | 4 | 2 | 0 | 0.6667 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 10 | on | title_plus_600 | off/off | 70 | 0 | 34/81 | 9 | 515 | 2164 | 22 | 7 | 0 | 56 | 32 | 13 | 11 | 0.7111 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 1,48,118,119,120,124,129,133,135,140,142,145,146 |
| 1 | 10 | on | title_plus_600 | off/on | 63 | 355 | 34/81 | 9 | 516 | 2129 | 22 | 7 | 0 | 37 | 29 | 3 | 5 | 0.9062 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 48,135,142 |
| 2 | 10 | on | title_plus_600 | off/off | 20 | 0 | 33/81 | 4 | 479 | 2078 | 22 | 7 | 0 | 47 | 28 | 12 | 7 | 0.7 | PASS | FAIL | FAIL | none | 1,118,119,120,124,129,133,135,140,142,145,146 |
| 2 | 10 | on | title_plus_600 | off/on | 16 | 49 | 33/81 | 4 | 479 | 2060 | 22 | 7 | 0 | 30 | 25 | 2 | 3 | 0.9259 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 10 | on | title_plus_600 | off/off | 11 | 0 | 33/81 | 4 | 474 | 2054 | 22 | 7 | 0 | 27 | 15 | 6 | 6 | 0.7143 | PASS | FAIL | FAIL | none | 118,119,120,133,140,145 |
| 3 | 10 | on | title_plus_600 | off/on | 9 | 19 | 33/81 | 4 | 475 | 2041 | 22 | 7 | 0 | 14 | 12 | 0 | 2 | 1.0 | PASS | PASS | PASS | none | none |
| 1 | 10 | off | title_plus_600 | off/off | 52 | 0 | 33/81 | 9 | 502 | 2130 | 22 | 7 | 0 | 40 | 18 | 12 | 10 | 0.6 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 1,118,119,120,124,129,133,135,140,142,145,146 |
| 1 | 10 | off | title_plus_600 | off/on | 47 | 355 | 33/81 | 9 | 505 | 2097 | 22 | 7 | 0 | 21 | 15 | 2 | 4 | 0.8824 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 10 | off | title_plus_600 | off/off | 17 | 0 | 33/81 | 4 | 478 | 2067 | 22 | 7 | 0 | 37 | 18 | 12 | 7 | 0.6 | PASS | FAIL | FAIL | none | 1,118,119,120,124,129,133,135,140,142,145,146 |
| 2 | 10 | off | title_plus_600 | off/on | 14 | 49 | 33/81 | 4 | 479 | 2050 | 22 | 7 | 0 | 20 | 15 | 2 | 3 | 0.8824 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 10 | off | title_plus_600 | off/off | 10 | 0 | 33/81 | 4 | 473 | 2053 | 22 | 7 | 0 | 26 | 14 | 6 | 6 | 0.7 | PASS | FAIL | FAIL | none | 118,119,120,133,140,145 |
| 3 | 10 | off | title_plus_600 | off/on | 8 | 19 | 33/81 | 4 | 474 | 2040 | 22 | 7 | 0 | 13 | 11 | 0 | 2 | 1.0 | PASS | PASS | PASS | none | none |
| 1 | 20 | on | title_plus_600 | off/off | 72 | 0 | 34/81 | 9 | 517 | 2166 | 22 | 7 | 0 | 56 | 32 | 13 | 11 | 0.7111 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 1,48,118,119,120,124,129,133,135,140,142,145,146 |
| 1 | 20 | on | title_plus_600 | off/on | 65 | 745 | 34/81 | 9 | 518 | 2131 | 22 | 7 | 0 | 37 | 29 | 3 | 5 | 0.9062 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 48,135,142 |
| 2 | 20 | on | title_plus_600 | off/off | 22 | 0 | 33/81 | 4 | 481 | 2080 | 22 | 7 | 0 | 47 | 28 | 12 | 7 | 0.7 | PASS | FAIL | FAIL | none | 1,118,119,120,124,129,133,135,140,142,145,146 |
| 2 | 20 | on | title_plus_600 | off/on | 18 | 143 | 33/81 | 4 | 481 | 2062 | 22 | 7 | 0 | 30 | 25 | 2 | 3 | 0.9259 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 20 | on | title_plus_600 | off/off | 14 | 0 | 33/81 | 4 | 474 | 2069 | 22 | 7 | 0 | 42 | 28 | 8 | 6 | 0.7778 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 3 | 20 | on | title_plus_600 | off/on | 12 | 39 | 33/81 | 4 | 475 | 2056 | 22 | 7 | 0 | 29 | 25 | 2 | 2 | 0.9259 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 20 | off | title_plus_600 | off/off | 50 | 0 | 33/81 | 9 | 499 | 2134 | 22 | 7 | 0 | 49 | 27 | 12 | 10 | 0.6923 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 1,118,119,120,124,129,133,135,140,142,145,146 |
| 1 | 20 | off | title_plus_600 | off/on | 45 | 745 | 33/81 | 9 | 502 | 2101 | 22 | 7 | 0 | 30 | 24 | 2 | 4 | 0.9231 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 20 | off | title_plus_600 | off/off | 19 | 0 | 33/81 | 4 | 478 | 2077 | 22 | 7 | 0 | 46 | 27 | 12 | 7 | 0.6923 | PASS | FAIL | FAIL | none | 1,118,119,120,124,129,133,135,140,142,145,146 |
| 2 | 20 | off | title_plus_600 | off/on | 16 | 143 | 33/81 | 4 | 479 | 2060 | 22 | 7 | 0 | 29 | 24 | 2 | 3 | 0.9231 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 20 | off | title_plus_600 | off/off | 13 | 0 | 33/81 | 4 | 473 | 2068 | 22 | 7 | 0 | 41 | 27 | 8 | 6 | 0.7714 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 3 | 20 | off | title_plus_600 | off/on | 11 | 39 | 33/81 | 4 | 474 | 2055 | 22 | 7 | 0 | 28 | 24 | 2 | 2 | 0.9231 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 40 | on | title_plus_600 | off/off | 72 | 0 | 34/81 | 9 | 517 | 2166 | 22 | 7 | 0 | 56 | 32 | 13 | 11 | 0.7111 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 1,48,118,119,120,124,129,133,135,140,142,145,146 |
| 1 | 40 | on | title_plus_600 | off/on | 65 | 1252 | 34/81 | 9 | 518 | 2131 | 22 | 7 | 0 | 37 | 29 | 3 | 5 | 0.9062 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 48,135,142 |
| 2 | 40 | on | title_plus_600 | off/off | 22 | 0 | 33/81 | 4 | 481 | 2080 | 22 | 7 | 0 | 47 | 28 | 12 | 7 | 0.7 | PASS | FAIL | FAIL | none | 1,118,119,120,124,129,133,135,140,142,145,146 |
| 2 | 40 | on | title_plus_600 | off/on | 18 | 174 | 33/81 | 4 | 481 | 2062 | 22 | 7 | 0 | 30 | 25 | 2 | 3 | 0.9259 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 40 | on | title_plus_600 | off/off | 14 | 0 | 33/81 | 4 | 474 | 2069 | 22 | 7 | 0 | 42 | 28 | 8 | 6 | 0.7778 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 3 | 40 | on | title_plus_600 | off/on | 12 | 42 | 33/81 | 4 | 475 | 2056 | 22 | 7 | 0 | 29 | 25 | 2 | 2 | 0.9259 | PASS | FAIL | FAIL | none | 135,142 |
| 1 | 40 | off | title_plus_600 | off/off | 48 | 0 | 33/81 | 9 | 497 | 2132 | 22 | 7 | 0 | 49 | 27 | 12 | 10 | 0.6923 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 1,118,119,120,124,129,133,135,140,142,145,146 |
| 1 | 40 | off | title_plus_600 | off/on | 43 | 1252 | 33/81 | 9 | 500 | 2099 | 22 | 7 | 0 | 30 | 24 | 2 | 4 | 0.9231 | FAIL | FAIL | FAIL | wrong corrected > 4, wrong pair guard > 4, new wrong pairs > 0, last guard not ok | 135,142 |
| 2 | 40 | off | title_plus_600 | off/off | 19 | 0 | 33/81 | 4 | 478 | 2077 | 22 | 7 | 0 | 46 | 27 | 12 | 7 | 0.6923 | PASS | FAIL | FAIL | none | 1,118,119,120,124,129,133,135,140,142,145,146 |
| 2 | 40 | off | title_plus_600 | off/on | 16 | 174 | 33/81 | 4 | 479 | 2060 | 22 | 7 | 0 | 29 | 24 | 2 | 3 | 0.9231 | PASS | FAIL | FAIL | none | 135,142 |
| 3 | 40 | off | title_plus_600 | off/off | 13 | 0 | 33/81 | 4 | 473 | 2068 | 22 | 7 | 0 | 41 | 27 | 8 | 6 | 0.7714 | PASS | FAIL | FAIL | none | 118,119,120,133,135,140,142,145 |
| 3 | 40 | off | title_plus_600 | off/on | 11 | 42 | 33/81 | 4 | 474 | 2055 | 22 | 7 | 0 | 28 | 24 | 2 | 2 | 0.9231 | PASS | FAIL | FAIL | none | 135,142 |

## Prominence measurement at round-8 candidate setting

Setting: minSh 2, dfCap 10, weight off, place veto on.

| Prominence | Non-event exclusion | Recall /81 | Guard | Truth matched | Truth same | Truth wrong | Truth unclear | Precision | Truth pass | Wrong IDs |
|---|---|---:|---|---:|---:|---:|---:|---:|---|---|
| title_only | off | 32/81 | PASS | 6 | 3 | 2 | 1 | 0.6 | FAIL | 135,142 |
| title_only | on | 32/81 | PASS | 6 | 3 | 2 | 1 | 0.6 | FAIL | 135,142 |
| title_plus_300 | off | 32/81 | PASS | 29 | 16 | 8 | 5 | 0.6667 | FAIL | 118,119,120,133,135,140,142,145 |
| title_plus_300 | on | 32/81 | PASS | 16 | 13 | 2 | 1 | 0.8667 | FAIL | 135,142 |
| title_plus_600 | off | 33/81 | PASS | 37 | 18 | 12 | 7 | 0.6 | FAIL | 1,118,119,120,124,129,133,135,140,142,145,146 |
| title_plus_600 | on | 33/81 | PASS | 20 | 15 | 2 | 3 | 0.8824 | FAIL | 135,142 |

## Selected setting passing both

{"minSharedAnchors": 3, "dfCap": 10, "weightAnchors": false, "prominenceChars": 600, "prominenceName": "title_plus_600", "excludeNonEvents": true, "specificPlaceVeto": true}

Best guard-only row: {"minSharedAnchors": 1, "dfCap": 20, "weightAnchors": false, "prominenceChars": 0, "excludeNonEvents": true, "truthPrecision": 0.6667, "truthWrongCount": 2, "recall": "34/81"}

Best truth-only row: {"minSharedAnchors": 1, "dfCap": 20, "weightAnchors": true, "prominenceChars": 300, "excludeNonEvents": true, "truthPrecision": 0.9535, "truthWrongCount": 2, "recall": "35/81"}
