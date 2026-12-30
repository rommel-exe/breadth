# Review 25 removal what-if

What-if only: drop News Corp and AFR cards from pairing in each of the 51 unmerged groups, and keep those cards as single cards. No default rule, guard or frozen truth was changed.

Unreadable outlet ids: `advertiser, afr, courier-mail, daily-telegraph, herald-sun, mercury, the-australian`.
Field source for the selected outcome: **recovered**.

## Aggregate

| Metric | Baseline | What-if |
|---|---:|---:|
| Merged readable subset (of 51) | 0 | 0 (current fields), 1 (recovered fields) |
| Recall /81 (strict) | 29/81 | 29/81 |
| Recall /68 (strict) | 26/68 | 26/68 |
| Wrong corrected | 4 | 4 |
| Wrong raw | 14 | 14 |
| Largest component | 22 | 22 |
| Max outlet | 7 | 7 |
| Card gate bad cards | 0 | 0 |

Outcome counts (current fields): {'still blocked': 29, 'unresolved': 22}
Outcome counts (recovered fields): {'still blocked': 28, 'unresolved': 22, 'merged': 1}

Baseline note: the earlier committed docs measured 31/81 and 28/68. With the full sidecar the current default measures 29/81 and 26/68. The what-if readable subset merges once (G6), but strict recall is unchanged because the-australian stays a single card. If G6 counts as resolved while that card stays single, recall would be 30/81 and 27/68.

## Per-group table

| Group | Unreadable outlets (News Corp/AFR) | Other no-text outlets | Readable cards | Outcome (current) | Blocking field (current) | Outcome (recovered) | Blocking field (recovered) |
|---:|---|---|---:|---|---|---|---|
| G28 | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | none | 15/40 | still blocked | subject, place | still blocked | subject, action |
| G39 | advertiser, courier-mail, daily-telegraph | none | 6/13 | still blocked | subject, action, place | still blocked | action |
| G66 | advertiser, courier-mail, herald-sun | none | 5/8 | still blocked | place | still blocked | place |
| G82 | advertiser, courier-mail, daily-telegraph, mercury | none | 7/15 | still blocked | subject, action, place | still blocked | action |
| G83 | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | none | 15/40 | still blocked | subject, place | still blocked | subject, action |
| G63 | advertiser, afr, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | none | 21/46 | still blocked | action, place | still blocked | action |
| G80 | advertiser, afr, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | none | 53/97 | still blocked | action, place | still blocked | action |
| G84 | afr | smh, the-age | 4/5 | still blocked | day | still blocked | day |
| G35 | advertiser, daily-telegraph, herald-sun | none | 1/4 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G41 | afr, the-australian | none | 11/15 | still blocked | action, place | still blocked | subject, place |
| G45 | afr, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | none | 16/26 | still blocked | place | still blocked | subject, action, place |
| G48 | none | none | 7/7 | still blocked | subject, place | still blocked | subject, place |
| G61 | afr, daily-telegraph, the-australian | none | 3/7 | still blocked | subject, action | still blocked | subject, action |
| G55 | courier-mail, herald-sun, mercury, the-australian | none | 9/14 | still blocked | subject, action, place | still blocked | action |
| G12 | afr, the-australian | none | 2/5 | still blocked | subject | still blocked | subject |
| G30 | advertiser, daily-telegraph | none | 3/5 | still blocked | subject | still blocked | subject |
| G53 | daily-telegraph, herald-sun, mercury, the-australian | none | 9/16 | still blocked | subject | still blocked | subject |
| G76 | the-australian | none | 4/5 | still blocked | subject | still blocked | subject |
| G81 | daily-telegraph, herald-sun, mercury, the-australian | none | 9/16 | still blocked | subject | still blocked | subject |
| G10 | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | none | 1/8 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G69 | afr, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | none | 0/6 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G1 | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | none | 1/7 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G4 | advertiser, afr, daily-telegraph, the-australian | none | 0/4 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G5 | daily-telegraph | none | 7/9 | still blocked | subject, place | still blocked | subject |
| G38 | advertiser, herald-sun, mercury | none | 1/4 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G51 | afr, daily-telegraph, herald-sun | none | 4/8 | still blocked | subject, action, place | still blocked | subject |
| G57 | afr, herald-sun, the-australian | none | 1/5 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G21 | courier-mail | none | 5/6 | still blocked | action, place | still blocked | action, place |
| G31 | advertiser, courier-mail, daily-telegraph, herald-sun, mercury | none | 10/19 | still blocked | action, place | still blocked | action, place |
| G3 | courier-mail, herald-sun | none | 1/3 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G59 | none | none | 2/2 | still blocked | subject, place | still blocked | place |
| G17 | advertiser, courier-mail, herald-sun, mercury, the-australian | smh, the-age | 3/9 | still blocked | subject | still blocked | subject |
| G68 | the-australian | none | 1/2 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G29 | mercury | none | 1/2 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G46 | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | none | 1/7 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G20 | advertiser, courier-mail, herald-sun | none | 1/4 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G42 | advertiser, herald-sun | none | 1/3 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G56 | advertiser, courier-mail, daily-telegraph, herald-sun, mercury, the-australian | none | 1/7 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G73 | advertiser, courier-mail, herald-sun, the-australian | none | 1/5 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G72 | afr | none | 1/2 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G75 | advertiser | none | 3/4 | still blocked | place | still blocked | subject |
| G7 | none | none | 2/2 | still blocked | subject, place | still blocked | subject, action, place |
| G18 | advertiser, courier-mail, daily-telegraph, herald-sun, mercury | none | 1/6 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G44 | advertiser, courier-mail, herald-sun, the-australian | none | 2/7 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G58 | none | none | 3/3 | still blocked | action, place | still blocked | subject |
| G6 | the-australian | none | 3/4 | still blocked | place | merged | none |
| G43 | the-australian | none | 1/3 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G34 | afr, the-australian | none | 0/2 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G64 | advertiser, daily-telegraph | none | 1/3 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |
| G40 | none | smh, the-age | 6/6 | still blocked | place | still blocked | place |
| G23 | the-australian | none | 2/3 | unresolved | too_few_readable_cards | unresolved | too_few_readable_cards |

The JSON file has the exact per-group link lists, outlet sets and field details.

Note: measured before Decision 1 froze the A4 tie input. The frozen default is 31/81 and 28/68. This what-if stays report-only and must not enter the default path.
