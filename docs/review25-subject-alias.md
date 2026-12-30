# Review 25 subject aliasing rule

Before/after guard numbers:

| Stage | Recall /81 | Recall /68 | Wrong corrected | Wrong raw | Cards | mergedPairs | Largest | Max outlet | Card gate bad | Guard |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Before (frozen default) | 31/81 | 28/68 | 4 | 14 | 466 | 2000 | 22 | 7 | 0 | PASS |
| After 0.7 wired | 32/81 | 29/68 | 4 | 14 | 469 | 2022 | 7 | 1 | 0 | PASS |
| After subject alias | 32/81 | 29/68 | 4 | 14 | 469 | 2022 | 7 | 1 | 0 | PASS |

Guard limits: wrong corrected <= 4, largest component <= 40, max outlet <= 8, card gate bad == 0.

Subject alias guard result: `ok: true`, accepted edges: 0, merged components: 0. The round added no recall. The rule stays in place because every guard limit passes.

## Wrong pair ids (raw 14)

| Pair id | Counts as corrected wrong |
|---|---|
| `('https://www.afr.com/politics/federal/boxing-day-sales-australia-v-new-zealand-cricket-test-at-the-mcg-and-the-sydney-to-hobart-starts-after-wild-weather-20261226-p61ot5', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')` | no |
| `('https://www.smh.com.au/politics/federal/credit-card-details-leaked-in-electrolux-hack-bunnings-buyers-warned-20261227-p61oxu.html', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')` | no |
| `('https://www.theage.com.au/politics/federal/credit-card-details-leaked-in-electrolux-hack-bunnings-buyers-warned-20261227-p61oxu.html', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')` | no |
| `('https://www.theaustralian.com.au/news/bunnings-warns-online-shoppers-data-breach-could-be-worse-than-first-thought/news-story/bc8d6230a3c80179ee3d0ac769cb3eb1', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')` | no |
| `('https://www.theaustralian.com.au/nation/bunnings-warns-online-shoppers-data-breach-could-be-worse-than-first-thought/news-story/bc8d6230a3c80179ee3d0ac769cb3eb1', 'https://www.theguardian.com/australia-news/2026/dec/27/electrolux-online-payments-restored-on-australian-websites-after-malicious-script-discovered-in-cyber-attack')` | no |
| `('https://thewest.com.au/news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan-c-23343789', 'https://www.heraldsun.com.au/news/breaking-news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan/news-story/52b2606b2c4b1d43b534227851f7fa14')` | no |
| `('https://thewest.com.au/news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan-c-23343789', 'https://www.themercury.com.au/news/breaking-news/elderly-woman-fighting-for-life-after-pair-pulled-from-house-fire-in-logan/news-story/52b2606b2c4b1d43b534227851f7fa14')` | no |
| `('https://www.theaustralian.com.au/breaking-news/aiden-markram-faces-sanction-after-thrown-bat-hits-england-fan-in-centurion-crowd/news-story/a2a14d61b80133cb248953db83f2d3c9', 'https://www.theguardian.com/sport/2026/dec/27/south-africa-apologise-aiden-markram-bat-hits-england-fan-second-test-day-two-cricket')` | yes |
| `('https://www.couriermail.com.au/sport/cricket/aiden-markram-faces-sanction-after-thrown-bat-hits-england-fan-in-centurion-crowd/news-story/a2a14d61b80133cb248953db83f2d3c9', 'https://www.theguardian.com/sport/2026/dec/27/south-africa-apologise-aiden-markram-bat-hits-england-fan-second-test-day-two-cricket')` | yes |
| `('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://www.smh.com.au/national/victoria/grave-fears-for-man-missing-after-boat-crash-on-murray-river-20261229-p61p3m.html')` | yes |
| `('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://www.theage.com.au/national/victoria/grave-fears-for-man-missing-after-boat-crash-on-murray-river-20261229-p61p3m.html')` | yes |
| `('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://thewest.com.au/sport/hawthorn-hawks/jarman-impey-police-reportedly-pull-afl-stars-body-from-murray-river-in-tragic-end-to-search--c-23348635')` | no |
| `('https://thewest.com.au/sport/afl/afl-star-jarman-impey-death-hawthorn-draftee-mathew-walker-injured-in-fatal-boat-accident-days-before-wedding-c-23348953', 'https://www.adelaidenow.com.au/news/south-australia/afl-community-rallies-as-hawthorn-star-former-power-player-jarman-impey-goes-missing-on-murray-river/news-story/68ce7c92e2a1b41c3522bc2b90255437')` | no |
| `('https://thewest.com.au/sport/hawthorn-hawks/jarman-impey-afl-stars-emotional-interview-about-dads-death-resurfaces-after-murray-river-boat-accident-c-23349739', 'https://www.dailytelegraph.com.au/sport/afl/three-in-hospital-and-man-believed-to-be-afl-star-missing-after-boat-capsizes/news-story/dfb740d51e00e97bbf66cd05eac9fcfa')` | no |

Corrected wrong pair ids (4):

- `('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://www.smh.com.au/national/victoria/grave-fears-for-man-missing-after-boat-crash-on-murray-river-20261229-p61p3m.html')`
- `('https://thewest.com.au/sport/afl/who-is-jarman-impey-everything-to-know-about-the-hawthorn-afl-player-who-is-missing-in-the-murray-river-c-23348590', 'https://www.theage.com.au/national/victoria/grave-fears-for-man-missing-after-boat-crash-on-murray-river-20261229-p61p3m.html')`
- `('https://www.couriermail.com.au/sport/cricket/aiden-markram-faces-sanction-after-thrown-bat-hits-england-fan-in-centurion-crowd/news-story/a2a14d61b80133cb248953db83f2d3c9', 'https://www.theguardian.com/sport/2026/dec/27/south-africa-apologise-aiden-markram-bat-hits-england-fan-second-test-day-two-cricket')`
- `('https://www.theaustralian.com.au/breaking-news/aiden-markram-faces-sanction-after-thrown-bat-hits-england-fan-in-centurion-crowd/news-story/a2a14d61b80133cb248953db83f2d3c9', 'https://www.theguardian.com/sport/2026/dec/27/south-africa-apologise-aiden-markram-bat-hits-england-fan-second-test-day-two-cricket')`

## Census after 0.7

Unmerged groups: **49**. Refused cross-outlet pair rows: **6,809**.
Largest primary blocking reason: **subject disagree**, 3,478 rows. Next is **place veto**, 1,436 rows.
Only Group 76 would merge if one single field agreed: subject (9 refused pairs).
Census files: `docs/review25-remaining-groups.md` and `docs/review25-remaining-groups.json`.

Stage 2 is not finished. The tie rule input and `collector/review25_tie.py` are unchanged.
