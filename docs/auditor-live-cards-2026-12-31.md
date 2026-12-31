# Auditor report: The Mercury bias label and a live card sample

Date: 31 December 2026
Author: Auditor (Breadth)
Branch: `auditor/live-cards-2026-12-31`
Scope: read only. No code, grouping logic, tie rule, frozen truth, pass mark or data was changed.

## 1. The Mercury: Leans right or Split?

Verdict: **keep Leans right, but only at Low confidence. Do not change to Split.**

Reason: The Mercury's own 2025 federal election editorial explicitly backed a Dutton-led Coalition, and the Reuters Institute Digital News Report Australia 2026 (16 June 2026, University of Canberra author) names The Mercury among the outlets that endorsed the right-of-centre Coalition. Those are the two most recent dated sources, and both point right, so Split would wrongly claim the streams conflict. The mixed 1996-2025 record (6 Coalition, 2 Labor, 3 none), Dr Kevin Bonham's 2024 comment that it is "not particularly slanted", and the lack of a recent content-slant study are good reasons to lower confidence to Low; they are not a recent source for a centre or left stance.

Live data check: the live `data/outlets.json` (checked 25 December 2026) still says The Mercury is `Leans right (4 of 5), Medium`. If the team accepts the report, that Medium should become Low. This audit did not edit it.

Nothing in this report supports changing The Mercury to Centre or Leans left.

## 2. Live card sample: multi-outlet cards

Site read: https://rommel-exe.github.io/breadth/ (live data `data/index.json`, updated 2026-12-31T07:46:34Z; 36 story shards, 2,887 stories, 743 cards with more than one outlet). I downloaded the same live shards the page loads and drew a random sample of 26 multi-outlet cards (Python `random.seed(20261231)`). The sample mixes cross-owner cards and same-owner copies (Nine: SMH/Age; News Corp: Advertiser/Courier-Mail/Daily Telegraph/Herald Sun/Mercury/The Australian) that share one URL or headline.

### Summary

- 26 of 26 cards sampled. 2 are wrong merges: both are cross-owner cards that pull in one unrelated outlet article.
- Same-owner copies (SMH/Age, News Corp syndication) are all the same article and are not wrong merges.
- The remaining cross-owner cards are about the same event, including follow-up angles.
- Card-text problems found: 1 card detail that contradicts the headline (#24), 1 date mismatch (#4), and 4 weak or garbled detail/snippet texts (#1, #12, #25, plus #24).

### Wrong merges

1. **Card: "Smith could be Australia's Test saviour once again"** (`s_5ffa85db12b9`)
   - Outlets: **The West Australian** (Steve Smith, Australia v New Zealand Test, chasing a 38th Test century) and **Guardian Australia** ("Cox-Smith job swap went wrong and Bedingham seized his chance: Test match takeaways", England v South Africa).
   - Why wrong: different Test matches, different teams, and "Smith" is a different person (Steve Smith v Cox-Smith). The Guardian article has nothing to do with Australia v New Zealand.

2. **Card: "NextDC snubs Boxing Day wishlist by Goodman, Digital Realty"** (`s_33aa11612f9c`)
   - Outlets: **Guardian Australia** ("Now Trump's gangsters have come for Cuba. But this new shakedown is far riskier than he thinks | Simon Tisdall") plus The Australian, AFR, The West Australian, The Courier-Mail, The Daily Telegraph, SMH, The Age (all NextDC/Goodman/Digital Realty).
   - Why wrong: the Guardian piece is an opinion column about Trump and Cuba, not NextDC. The merge element was probably "Goodman" (it appears in the AFR and West Australian NextDC lines and elsewhere), but the Guardian article does not mention NextDC or Goodman at all.
   - Note: the Guardian outlet also carries a second article "Nicola Jennings on Donald Trump and the attack on Cuba – cartoon". The Australian and AFR outlet rows also list Cuba articles in their extra `articles` (e.g. "China urges US to halt military operations against Cuba", "Albanese calls for de-escalation as DFAT issues Cuba travel ban"). These look like related-link articles picked up next to the real story, not card headlines. Grouper may want to see this pattern.

### Card facts/text vs its own article text

1. **"NextDC snubs Boxing Day wishlist by Goodman, Digital Realty"** (`s_33aa11612f9c`) — **contradicts its own article text.** The card's stated detail (`detail.text`) is "The US president is pursuing another Venezuela-style takeover, ignoring the reality on the ground and his own weakened position..." taken from the Guardian Cuba column. The card headline and every other outlet on the card are about NextDC rejecting Goodman/Digital Realty. The card detail is about a different story.
2. **"Thousands without power as wild weather smashes NSW, Victoria on Christmas Eve"** (`s_147cf39941c7`) — **date mismatch.** The headline says "Christmas Eve"; the article texts under The Advertiser ("...threaten ... on Christmas Day"), Herald Sun ("...colder than London on Christmas Day") and Daily Telegraph ("Christmas chaos") describe Christmas Day. Card published 2026-12-25T02:48:45Z (25 December afternoon AEDT). The West Australian article supports the "Christmas Eve" headline, so the card merges a Christmas Eve story with Christmas Day follow-ups under one date.
3. **"‘Felt like death’: Terrifying footage from one of the world’s tallest waterslides"** (`s_206eb01f02b3`) — the Herald Sun snippet and the card detail are the author bio: "Chloe Kelly is a digital producer and social media specialist at The Australian...". It is not about a waterslide and it names The Australian under a Herald Sun outlet row. Not a factual contradiction, but the card text is wrong content.
4. **"James Corden’s award show outburst sparked co-star feud: ‘I will never speak to you again’"** (`s_cbe3cc2ecdd9`) — the article snippet says "Actress James Corden has revealed a past feud with close friend and co-star James Corden after he embarrassed her...", and the card detail repeats it verbatim. The text names James Corden as both the actress and the co-star. The article text or snippet is garbled; the card does not fix it.
5. **"Southerly buster set to snuff out Sydney’s heatwave"** (`s_6279a9574610`) — card detail is "A 49-year-old man has died after being pulled from the water in Sydney’s east on the second-hottest day of the summer so far." Not a contradiction, but the detail is a separate drowning item, not what the headline says. A reader sees a heatwave headline over a death-in-water detail.

### Cross-owner cards that were the same event

These cross-owner cards were **correct** (same event) in the sample:

- ASX below 9000 points (`s_c8b388a3b809`): Herald Sun, Mercury, The Australian, The West Australian — same market close.
- Serbia presidential vote (`s_827d3facdd46`): The Australian, The West Australian, Guardian — same election; Guardian is post-election analysis, and the Australian entry is a 25 December "Earlier:" video, so the card headline ("tipped to win") is slightly out of date against the West Australian snippet ("has won"). Same event, not a wrong merge.
- Wild weather NSW/Victoria (`s_147cf39941c7`): same weather system, date mismatch noted above.
- Sydney NYE (`s_46890db2346d`): Guardian (what's on guide), West Australian (fans camping), SMH/Age (crowds gathering) — same event.
- Bancroft retired out (`s_bbb1d98a5e64`): Advertiser, The Australian, West Australian, Daily Telegraph, Herald Sun, SMH, Age — same BBL match.
- EV truck battery fire (`s_a7d6dab80b94`): Courier-Mail, Herald Sun, Mercury, Daily Telegraph, The Australian, Advertiser, SMH, Age — same Janus Electric fire; some rows are the Coalition safety-audit follow-up, which is the same event chain.

### Full sample list (26 cards)

| # | Card headline | Outlets | Same event? |
|---|---|---|---|
| 1 | Southerly buster set to snuff out Sydney’s heatwave | SMH, Age | Same owner copy; detail unrelated |
| 2 | How Bob Marley’s resting place changed the way I take travel photos | SMH, Age | Same owner copy |
| 3 | These Australians face Christmas locked up in some of the world’s toughest prisons | Advertiser, Courier-Mail, Daily Telegraph, Herald Sun | Same owner copy |
| 4 | Thousands without power as wild weather smashes NSW, Victoria on Christmas Eve | West Australian, Advertiser, Herald Sun, Daily Telegraph | Same event; date mismatch |
| 5 | ASX falls below 9000 points as US interest rate fears hammer major banks | Herald Sun, Mercury, The Australian, West Australian | Yes |
| 6 | Serbia's Radomir Saicic tipped to win presidential vote | The Australian, West Australian, Guardian | Yes (see note) |
| 7 | Why travelling hurts your back – and the simple habits that protect it | SMH, Age | Same owner copy |
| 8 | ‘Stop being bystanders’: Prominent Australians urge unified fight against anti-Semitism after Bondi | Courier-Mail, Daily Telegraph, Mercury | Same owner copy |
| 9 | Blowtorch turns on Scorchers imports after latest flops | SMH, Age | Same owner copy |
| 10 | Former Wimbledon player and Open coach denies attacking man with tennis racquet | SMH, Age | Same owner copy |
| 11 | What South Australia must leave behind and celebrate as we head into 2027 \| Jess Adamson | Advertiser, Herald Sun, Mercury | Same owner copy |
| 12 | ‘Felt like death’: Terrifying footage from one of the world’s tallest waterslides | Herald Sun, Daily Telegraph | Yes; detail is author bio |
| 13 | New Victorian Premier Jess Wilson recruits multiple TV news reporters | Mercury, Herald Sun | Same owner copy |
| 14 | Smith could be Australia's Test saviour once again | West Australian, Guardian | **Wrong merge** |
| 15 | Crowds gather for Sydney NYE fireworks | Guardian, West Australian, SMH, Age | Yes |
| 16 | ‘Hope those are decoys’: Inside the foiled 40kg ‘Moneyteam’ cocaine plot | SMH, Age | Same owner copy |
| 17 | ‘Not completely happy’: Cameron Bancroft reacts to Sydney Thunder retiring him out | Advertiser, The Australian, West Australian, Daily Telegraph, Herald Sun, SMH, Age | Yes |
| 18 | Police hunt teen gang after man brutally attacked for cowboy hat in Neutral Bay | Daily Telegraph, Courier-Mail, Herald Sun | Same owner copy |
| 19 | Even clothes racks are on sale on David Jones’ last day at Warringah Mall | SMH, Age | Same owner copy |
| 20 | ‘I love that he has troubles of his own’: Bill Hader dons the Cat’s hat | SMH, Age | Same owner copy |
| 21 | Battery blaze grounds EV truck fleet, $28m wiped off shares | Courier-Mail, Herald Sun, Mercury, Daily Telegraph, The Australian, Advertiser, SMH, Age | Yes |
| 22 | Five women taking charge of Queensland’s booming renewable energy sector | Courier-Mail, Mercury | Same owner copy |
| 23 | Cronulla Sharks 2027 NRL season scouting report… | Daily Telegraph, Herald Sun, The Australian | Same owner copy |
| 24 | NextDC snubs Boxing Day wishlist by Goodman, Digital Realty | Guardian, The Australian, AFR, West Australian, Courier-Mail, Daily Telegraph, SMH, Age | **Wrong merge** (Guardian); detail contradicts headline |
| 25 | James Corden’s award show outburst sparked co-star feud… | Advertiser, Herald Sun, Courier-Mail | Same owner copy; garbled snippet |
| 26 | Final preparations for NYE extravaganza on Sydney Harbour | SMH, Age | Same owner copy |

## What I need from other bots

- **FOR Grouper:** look at the two wrong merges (#14 Smith across two different Test matches; #24 Guardian Cuba column on the NextDC card). Both come from cross-owner cards with unrelated articles. Also decide whether related-link articles (Cuba items under The Australian and AFR outlet rows) should be filtered out of `articles`.
- **FOR Fact checker:** card `s_33aa11612f9c` (NextDC) takes its stated detail from the Guardian Cuba column, so the detail contradicts the headline; and card `s_206eb01f02b3` (waterslide) takes an author bio as its detail. The detail picker may be choosing from the wrong outlet/article.
- **FOR Bias researcher:** I agree with the report: The Mercury stays Leans right at Low confidence, not Split. The live `outlets.json` still shows Medium.
