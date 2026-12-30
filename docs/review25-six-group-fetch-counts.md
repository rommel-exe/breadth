# Review 25 six-group fetch counts

Combined sidecar read: 636 unique links from main `2026-12-30` (240 rows) and `fetch/bodytext` `2026-12-29` (194 rows) and `2026-12-30` (202 rows). All 26 links in G30, G38, G42, G56, G72, G73 have a sidecar row. No merge rule was changed.

Definitions: **full text** = status `ok` and textKind `full`; **standfirst** = textKind `standfirst` (paywall `standfirst_only`, weak); **blocked** = status `blocked` with reason `http_403`; **no_article** = status `no_article` (or no sidecar row).

| Group | Links | Full text | Standfirst | Blocked | No article | Still without text |
|---:|---:|---:|---:|---:|---:|---:|
| G30 | 5 | 1 | 2 | 2 | 0 | 4 |
| G38 | 4 | 1 | 0 | 3 | 0 | 3 |
| G42 | 3 | 1 | 0 | 2 | 0 | 2 |
| G56 | 7 | 1 | 0 | 6 | 0 | 6 |
| G72 | 2 | 1 | 1 | 0 | 0 | 1 |
| G73 | 5 | 1 | 0 | 4 | 0 | 4 |
| **Total** | **26** | **6** | **3** | **17** | **0** | **20** |

## Links still without text and their reason

### G30 (5 links; full text 1, standfirst 2, blocked 2, no_article 0)
- [smh] Mother killed as tree falls on holiday home — https://www.smh.com.au/national/mother-killed-as-tree-falls-on-holiday-home-20261228-p61p2n.html — **standfirst**: paywall / standfirst_only (weak standfirst)
- [the-age] Mother killed as tree falls on holiday home — https://www.theage.com.au/national/mother-killed-as-tree-falls-on-holiday-home-20261228-p61p2n.html — **standfirst**: paywall / standfirst_only (weak standfirst)
- [daily-telegraph] Mother of two crushed by falling tree while on holiday with family in regional Victoria — https://www.dailytelegraph.com.au/news/breaking-news/mother-of-two-crushed-by-falling-tree-while-on-holiday-with-family-in-regional-victoria/news-story/70aa53f3aafda82de38d55b3dd5ef2d2 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [advertiser] Woman crushed by tree in horror accident — https://www.adelaidenow.com.au/news/breaking-news/mother-of-two-crushed-by-falling-tree-while-on-holiday-with-family-in-regional-victoria/news-story/70aa53f3aafda82de38d55b3dd5ef2d2 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)

### G38 (4 links; full text 1, standfirst 0, blocked 3, no_article 0)
- [advertiser] 18yo footy star tragically dies in car crash — https://www.adelaidenow.com.au/sport/afl/young-footy-player-boyden-george-tragically-dies-in-car-crash-aged-18/news-story/358e151b0d5650e69dab42fe29d21782 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [herald-sun] Oakleigh Chargers captain and Caulfield Grammar footballer Boyden George dies at age 18 — https://www.heraldsun.com.au/leader/competitions/oakleigh-chargers-captain-and-caulfield-grammar-footballer-boyden-george-dies-at-age-18/news-story/4ed3e14fff43348537bb764c1c058e04 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [mercury] Young footy player Boyden George tragically dies in car crash aged 18 — https://www.themercury.com.au/sport/afl/young-footy-player-boyden-george-tragically-dies-in-car-crash-aged-18/news-story/358e151b0d5650e69dab42fe29d21782 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)

### G42 (3 links; full text 1, standfirst 0, blocked 2, no_article 0)
- [advertiser] Next Starc: Young gun’s freak first-ball habit — https://www.adelaidenow.com.au/sport/cricket/rising-aussie-star-joel-davies-builds-firstover-wicket-reputation-to-rival-mitchell-starc/news-story/060d1d348662ae5250d1eef430071138 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [herald-sun] Rising Aussie star Joel Davies builds first-over wicket reputation to rival Mitchell Starc — https://www.heraldsun.com.au/sport/cricket/rising-aussie-star-joel-davies-builds-firstover-wicket-reputation-to-rival-mitchell-starc/news-story/060d1d348662ae5250d1eef430071138 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)

### G56 (7 links; full text 1, standfirst 0, blocked 6, no_article 0)
- [herald-sun] Holiday horror as family run over by Jeep — https://www.heraldsun.com.au/news/breaking-news/three-injured-after-jeep-drives-over-sleeping-family-on-camping-trip-in-south-australias-riverland-region/news-story/b10978a5a5c057f450ef39d8bd030f48 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [advertiser] Holiday horror as family run over by Jeep — https://www.adelaidenow.com.au/news/breaking-news/three-injured-after-jeep-drives-over-sleeping-family-on-camping-trip-in-south-australias-riverland-region/news-story/b10978a5a5c057f450ef39d8bd030f48 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [daily-telegraph] Holiday horror as family run over by Jeep — https://www.dailytelegraph.com.au/news/breaking-news/three-injured-after-jeep-drives-over-sleeping-family-on-camping-trip-in-south-australias-riverland-region/news-story/b10978a5a5c057f450ef39d8bd030f48 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [courier-mail] Holiday horror as family run over by Jeep — https://www.couriermail.com.au/news/breaking-news/three-injured-after-jeep-drives-over-sleeping-family-on-camping-trip-in-south-australias-riverland-region/news-story/b10978a5a5c057f450ef39d8bd030f48 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [mercury] Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region — https://www.themercury.com.au/news/breaking-news/three-injured-after-jeep-drives-over-sleeping-family-on-camping-trip-in-south-australias-riverland-region/news-story/b10978a5a5c057f450ef39d8bd030f48 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [the-australian] Three injured after Jeep drives over sleeping family on camping trip in South Australia’s Riverland region — https://www.theaustralian.com.au/breaking-news/three-injured-after-jeep-drives-over-sleeping-family-on-camping-trip-in-south-australias-riverland-region/news-story/b10978a5a5c057f450ef39d8bd030f48 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)

### G72 (2 links; full text 1, standfirst 1, blocked 0, no_article 0)
- [afr] Trump trade watchdog urges new tariff hit to Australian lamb — https://www.afr.com/world/north-america/trump-trade-watchdog-urges-new-tariff-hit-to-australian-lamb-20261224-p61ol2 — **standfirst**: paywall / standfirst_only (weak standfirst)

### G73 (5 links; full text 1, standfirst 0, blocked 4, no_article 0)
- [the-australian] Australia faces spin crisis ahead of India tour after another batting collapse — https://www.theaustralian.com.au/sport/cricket/australia-faces-spin-crisis-ahead-of-india-tour-after-another-batting-collapse/news-story/e404613f82b05162e059baf303e5d9c8 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [courier-mail] Australia faces spin crisis ahead of India tour after another batting collapse — https://www.couriermail.com.au/sport/cricket/australia-faces-spin-crisis-ahead-of-india-tour-after-another-batting-collapse/news-story/e404613f82b05162e059baf303e5d9c8 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [herald-sun] Australia faces spin crisis ahead of India tour after another batting collapse — https://www.heraldsun.com.au/sport/cricket/australia-faces-spin-crisis-ahead-of-india-tour-after-another-batting-collapse/news-story/e404613f82b05162e059baf303e5d9c8 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)
- [advertiser] In a spin: Aussies’ issue again exposed — https://www.adelaidenow.com.au/sport/cricket/australia-faces-spin-crisis-ahead-of-india-tour-after-another-batting-collapse/news-story/e404613f82b05162e059baf303e5d9c8 — **blocked**: http_403 (HTTP 403 bot block; sidecar reason=http_403)

Summary: 6 of 26 links have full text; 20 still have no full text: 3 standfirst-only (paywall) and 17 blocked by HTTP 403; 0 no_article.
