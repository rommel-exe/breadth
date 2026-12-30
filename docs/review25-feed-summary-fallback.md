# Review 25 feed-summary fallback

The collector already stores the RSS description. `collector/collect.py` lines 15029-15030 trim `<description>` into `article["summary"]` and set `summarySource="feed"`. The fixture and `docs/data/stories/*.json` keep these fields.

News Corp stored summary availability: {"advertiser": "113/225", "courier-mail": "135/256", "daily-telegraph": "120/237", "herald-sun": "161/295", "mercury": "121/185", "the-australian": "233/340", "total": "883/1538"}

Fallback rows built for News Corp cards with no readable body text: **883** rows (`sourceField=summary`, `textKind=feed_summary`). Test: `tests/review25_feed_summary_fallback.py` PASS.

| Metric | Current baseline | Feed-summary variant |
|---|---:|---:|
| Recall /81 | 29/81 | 28/81 |
| Recall /68 | 26/68 | 26/68 |
| Wrong corrected | 4 | 4 |
| Wrong raw | 14 | 14 |
| Largest component | 22 | 22 |
| Max outlet | 7 | 6 |
| Card gate | PASS cards=455 bad=0 | PASS cards=458 bad=0 |

**Result: not adopted.** The stored feed summary works as a source, but all numeric guard limits pass and recall /81 falls from 29 to 28. Recall /68 is unchanged. No wrong pairs are removed. No hard guard limit refused it; it was refused because it gives no recall gain and loses 1 on recall /81.

Verify NEW single-event check had 1 day-bad card; card gate passed.
