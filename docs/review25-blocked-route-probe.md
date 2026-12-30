# Review 25 blocked-route probe

Read-only experiment on a fixed-seed sample of 60 News Corp links. No cookies, no login, no fake crawler identity, no comment posts, and no paywall bypass. All routes tested are free (A$0).

Sample: `docs/review25-blocked-route-sample.json`; seed `20261230`; snapshot `185df71`; 4,415 stored links and 2,237 News Corp links at that snapshot. The repo lists six News Corp outlet ids (`the-australian`, `herald-sun`, `daily-telegraph`, `courier-mail`, `advertiser`, `mercury`); the sample takes 10 links per outlet = 60 links. All 60 are in the current `main` data too.

Definitions: **body** = extracted article text of at least 600 characters; **standfirst** = teaser text of 20–599 characters; **none** = no article text returned. Median body chars is over full bodies returned; if no body was returned, it is `—`. Key entity = first named entity candidate in the headline (headline phrase fallback when no proper name is present); a body matches when all key-entity tokens appear in the returned text.

## Per-route results

| Route | Links tried | Bodies returned | Median body chars | Bodies with key entity | Standfirst returned | Median standfirst chars |
|---|---:|---:|---:|---:|---:|---:|
| Plain URL (desktop UA) | 60 | 0 | — | 0 | 0 | — |
| AMP URL (4 patterns) | 60 | 0 | — | 0 | 0 | — |
| Publisher RSS item | 60 | 0 | — | 0 | 0 | — |
| Google News RSS description | 60 | 0 | — | 0 | 33 | 65 |
| r.jina.ai reader | 60 | 0 | — | 0 | 0 | — |

**Best route:** none. No route returned an article body in this sample (0/60); reach of the 2,237 News Corp links is **0%** (0/2,237).

**A$0 answer:** No free route returned an article body in this sample. More of the same routes will not fix the blocked links.

## Route notes observed in this sample

- **Plain URL:** 60/60 returned HTTP 403 `Access Denied`; 0 bodies and 0 standfirst.
- **AMP URL:** all four patterns were tried on all 60 links (240 requests); every request returned HTTP 403. AMP did not change the block; 0 bodies and 0 standfirst.
- **Publisher RSS item:** no RSS item was found for any sampled link. On the six outlet domains, `/feed/`, `/feed`, and `/news/feed/` returned HTTP 403; `/rss` returned an empty XML body (HTTP 200, 0 bytes) for Courier-Mail, Daily Telegraph, Herald Sun, and Mercury, HTTP 403 for The Australian, and an HTML “Top stories” content-feed page (not RSS) for The Advertiser. 0 bodies and 0 standfirst.
- **Google News RSS description:** 60/60 searches returned HTTP 200; 33/60 matched an entry. All 33 descriptions were only headline plus outlet name (37–133 chars, median 65), not article text. All 33 contain the headline key entity, but 0 full bodies; these count as standfirst only.
- **r.jina.ai reader:** 60/60 returned HTTP 200 from the reader, but the extracted content was the target `Access Denied` 403 error page, not an article; 0 bodies and 0 standfirst.

## Per-link records

| # | Outlet | Headline | Key entity | Plain | AMP | Publisher RSS | Google News RSS | r.jina.ai |
|---:|---|---|---|---|---|---|---|---|
| 1 | advertiser | Macaulay Culkin ‘lost touch’ with Catherine O’Hara before emotional reunion | Macaulay Culkin | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 92 ch | none (target 403, HTTP 200) |
| 2 | advertiser | Worrying new footage of Katie Price goes viral | Katie Price | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 3 | advertiser | Weather report for Gawler | Gawler | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 38 ch | none (target 403, HTTP 200) |
| 4 | advertiser | Weather report for Gawler | Gawler | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 38 ch | none (target 403, HTTP 200) |
| 5 | advertiser | Weather report for Noarlunga | Noarlunga | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 41 ch | none (target 403, HTTP 200) |
| 6 | advertiser | Salvaged wreck holds key in Jarman Impey fatal boat crash investigation | Jarman Impey | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 90 ch | none (target 403, HTTP 200) |
| 7 | advertiser | Cummins’ Khawaja feud blamed for slump as generational change looms | Cummins’ Khawaja | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 84 ch | none (target 403, HTTP 200) |
| 8 | advertiser | Crash Craddock’s analysis after Boxing Day Test between Australia and New Zealand ends in draw | Crash Craddock | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 9 | advertiser | ‘Jim’s had a stroke’: The moment Australian commentator legend Maxwell fell silent | Jim | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 10 | advertiser | Steve Smith retirement rumour swirls as struggling Aussies fuel ‘end of an era’ claim | Steve Smith | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 11 | courier-mail | Bureau of Meteorology monitors two new tropical lows forming off northern Australia | Bureau of Meteorology | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 12 | courier-mail | Teen charged after Boxing Day crime spree that ended with inferno | Boxing Day | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 82 ch | none (target 403, HTTP 200) |
| 13 | courier-mail | Brisbane driver charged after allegedly speeding at 156km/h while three times legal alcohol limit | Brisbane driver | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 14 | courier-mail | Woman weeps in watchhouse as bail denied over alleged Bundaberg park commotion | Bundaberg | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 15 | courier-mail | ‘Fought for so long’: Beloved business owner and mum dies on Christmas Eve | Christmas Eve | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 91 ch | none (target 403, HTTP 200) |
| 16 | courier-mail | Family reveals plans to open homegrown ice cream shop in Noosa hinterland town | Noosa | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 17 | courier-mail | Victoria’s horror death toll: 11 lives lost in state’s waterways in just 10 days | Victoria horror | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 92 ch | none (target 403, HTTP 200) |
| 18 | courier-mail | Weather report for Maryborough | Maryborough | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 47 ch | none (target 403, HTTP 200) |
| 19 | courier-mail | Zerafa promises Tszyu title shot if he wins World Tittle | World Tittle | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 67 ch | none (target 403, HTTP 200) |
| 20 | courier-mail | Revealed: Gym owners’ next move after drive-by shooting tragedy | Gym | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 80 ch | none (target 403, HTTP 200) |
| 21 | daily-telegraph | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 22 | daily-telegraph | Pinned on the taxpayer: Bowen’s $1358 badge bill | Bowen | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 68 ch | none (target 403, HTTP 200) |
| 23 | daily-telegraph | Qantas’ Sydney to Las Vegas direct flight touches down for the first time | Qantas’ Sydney | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 24 | daily-telegraph | Altona beach jet ski victim Fulu Pualasi Tonuia remembered as ‘beautiful angel’ | Fulu Pualasi Tonuia | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 25 | daily-telegraph | Japan snow sparks Aussie ski holiday fears | Aussie | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 62 ch | none (target 403, HTTP 200) |
| 26 | daily-telegraph | Weather report for Fairfield | Fairfield | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 27 | daily-telegraph | ‘Confronting’: Duck cruelly hooked on fishing line sparks lake fury | Confronting | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 28 | daily-telegraph | Weather report for Manly | Manly | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 44 ch | none (target 403, HTTP 200) |
| 29 | daily-telegraph | ‘Hi, this is my fiance’: Nathan Cleary and Mary Fowler announce engagement with snowy European photos | Nathan Cleary and Mary Fowler | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 118 ch | none (target 403, HTTP 200) |
| 30 | daily-telegraph | Australia warned over nightmare device | Australia warned | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 50 ch | none (target 403, HTTP 200) |
| 31 | herald-sun | 2027: The road ahead with Black Canyon | Black Canyon | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 53 ch | none (target 403, HTTP 200) |
| 32 | herald-sun | Frank Ocean posts cryptic message as rumours explode | Frank Ocean | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 33 | herald-sun | Beyond the Valley revellers queue overnight on highway despite warnings after heat cancellations | Beyond the Valley | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 34 | herald-sun | Weather report for Sale | Sale | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 35 | herald-sun | Everybody appearing at Victorian County Crime and Appeals Court, Wednesday 30 December, 2026 | Victorian County Crime and Appeals Court | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 103 ch | none (target 403, HTTP 200) |
| 36 | herald-sun | Weather report for Wyndham | Wyndham | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 37 ch | none (target 403, HTTP 200) |
| 37 | herald-sun | Consumer watchdog issues urgent recall for five Meta smart glasses models over facial burn fears | Meta | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 38 | herald-sun | Police hunt rider after tunnel escape | Police hunt | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 58 ch | none (target 403, HTTP 200) |
| 39 | herald-sun | Lights out as two-car crash halts busy intersection | Lights two-car | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 68 ch | none (target 403, HTTP 200) |
| 40 | herald-sun | Victoria’s horror death toll: 11 lives lost in state’s waterways in just 10 days | Victoria horror | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 92 ch | none (target 403, HTTP 200) |
| 41 | mercury | Multibillion-dollar deals put silver back on the radar | Multibillion-dollar deals | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 64 ch | none (target 403, HTTP 200) |
| 42 | mercury | Seth Rogen’s mum defends him over Joyce Carol Oates’ ‘thoroughly unattractive’ diss | Seth Rogen | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 43 | mercury | Dunesday box office debut crushes Barbenheimer as critics pan new Avengers movie | Barbenheimer | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 44 | mercury | Nine suspects aged between 13 and 19 were arrested after alleged incidents in Berrimah and Yarrawonga | Berrimah and Yarrawonga | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 45 | mercury | Devonport Magistrates Court list, Monday, December 28 | Devonport Magistrates Court | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 65 ch | none (target 403, HTTP 200) |
| 46 | mercury | Weather report for Devonport | Devonport | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 40 ch | none (target 403, HTTP 200) |
| 47 | mercury | Brandy, beers and TikTok dads: Why family festive rituals, old and new, are worth saving in 2026 | TikTok | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 48 | mercury | Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | Jarman Impey | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 49 | mercury | ‘Pretty scary’: Sydney Sixers spinner Jafer Chohan suffers facial fracture after sickening SCG collision with teammate | Sydney Sixers | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 133 ch | none (target 403, HTTP 200) |
| 50 | mercury | Hacker steals code for Google’s newest Gemini AI models in Christmas cyber attack | Gemini AI | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 51 | the-australian | Brothers named as victims of boat tragedy | Brothers named | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 62 ch | none (target 403, HTTP 200) |
| 52 | the-australian | 2027: The road ahead with Black Canyon | Black Canyon | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 53 ch | none (target 403, HTTP 200) |
| 53 | the-australian | Trump is weighing military strikes in Cuba as top advisers urge caution | Cuba | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 57 ch | none (target 403, HTTP 200) |
| 54 | the-australian | ‘Left me in bits’: Four must-see shows before the end of the year | Four | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 80 ch | none (target 403, HTTP 200) |
| 55 | the-australian | Labor warns of push by stung China after Pacific security tilt | China | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 56 | the-australian | Sydney shivers through coldest Christmas in years as wild storms lash NSW | NSW | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 57 | the-australian | Truck crash kills at least 41 in Nigeria | Nigeria | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 48 ch | none (target 403, HTTP 200) |
| 58 | the-australian | Tributes flow for AFL star Jarman Impey after tragic boating accident on Murray River | Jarman Impey | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
| 59 | the-australian | Starc: “We’ve shown glimpses of our best in Melbourne” | We’ve | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | standfirst 66 ch | none (target 403, HTTP 200) |
| 60 | the-australian | Trump says Cuba was ‘direct threat,’ attack on military history was ‘phase one’ | Cuba | none (HTTP 403) | none (HTTP 403) | none (no RSS item) | none (no item, HTTP 200) | none (target 403, HTTP 200) |
