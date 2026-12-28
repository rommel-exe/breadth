# Round 25 section rule table

Sections are assigned by the first matching rule in this order. The table is the single source of truth: `collector/collect.py` stores the same patterns in `_ROUND25_SECTION_RULES`, and `tests/round25_section_check.py` applies the same table to every clean card.

| Order | Section | Topic keywords and reasons |
| --- | --- | --- |
| 1 | Sport | sport, NRL/AFL/big bash/Thunder/Renegades/Scorchers/Australia cricket, Socceroos/football, Premier League, cricket/Test/BBL, NRL/AFL/NBL, Roosters/Dolphins/Bullets/Taipans/Sixers/Scorchers, Sydney to Hobart, UFC/boxing, yacht/horse/motor race, MCG/SCG, cricket, catch, goals/match/captain |
| 2 | Tech | cyber-attack/cyber, data breach, hack/hackers, card details, smart glasses, AI/chips, online services, software, streaming, social media, deepfake, Meta |
| 3 | Business | ASIC, business/businesses, loans, banks, corporate registers, liquidation, investor group, debt/bankrupt, retail/store closures, David Jones, tariffs/trade, iron ore, energy deal, airline/aviation, market/profit/shares/tax/super/wages/economy/million/billion |
| 4 | World | Ukraine/Russia/Kyiv, ceasefire/truce/war, military/strikes/missiles, Gaza/Israel/Lebanon/Hezbollah/Iran, China/Taiwan, Bangladesh/Hasina, Nepal, Serbia, Pope/Vatican, UN, Cuba, Boko Haram/Chad, foreign/presidential race |
| 5 | Politics | NDIS, Labor/Coalition/One Nation/Greens, parliament, election, Newspoll, Albanese/Premier/Minister, Senate/bill/policy, MP/cabinet, protests, council, crackdown, scammers, donations, bail laws |
| 6 | Culture | film/movie/cinema, music/album/song/concert, TV/television/show/series/review, theatre/theater, book/novel/author, festival, Harry Potter/Zelda/Netflix, awards, art/museum/musical/documentary/podcast/trailer |
| 7 | Health | Covid/Covid-19, health, variant, hospital, disease, virus, vaccine, medical, cases |
| 8 | Lifestyle | recipe/food/restaurant, travel/holiday/fashion/garden/home, car/camper/caravan, beach/party, weather, bridge |
| 9 | News | default when no earlier rule matches (local accidents, crime, weather damage, courts, community news) |

Precedence matters: a cyber data breach is Tech before Business (Bunnings, Electrolux, Supre); a business loan or ASIC story is Business before Tech; a Ukraine war or foreign leader story is World before News or Culture; a Newspoll story is Politics before News; a sports match involving a foreign country is Sport before World.

Round 25 moves: Bunnings, Electrolux and Supre data-breach cards to Tech; ASIC business loans to Business; the Ukraine ceasefire and Kyiv strikes to World; the UN interim chief, Serbia presidential race and Pope Leo to World; Newspoll to Politics; Meta smart glasses to Tech.


## Round 26 additions

Round 26 adds pre-rules that run before the ordered table so the words readers see in live headlines get the right section:

- Retail spend: `retail` with `spend`/`spending`/`sales`/`shoppers` goes to Business before Sport.
- Domestic violence court story: `court` with `domestic violence`, `violence`, `assault`, `charges` goes to News before Business.
- Brazil fire: `Brazil` with `fire`/`fires`/`blaze` goes to World before Lifestyle.
- Sport words added to the Sport rule: NRL/AFL/NBL/BBL, cricket, Thunder, Renegades, Scorchers, Sixers, Taipans, Bullets, Dolphins, Roosters, match reports and sport status words (sign, re-sign, injury, deal, contract).
- TV reviews stay in Culture even when they review a football club: `TV review` / `reviews` / `television` goes to Culture before Sport.

## Round 28 supersedes the keyword table for card sections

Card sections are now decided by the section most of the card's outlets published the story in. The headline keyword table above is retired for card sections: no card section may be guessed from headline words. Ties use this fixed written order from `CANONICAL_SECTIONS`:

`News`, `Politics`, `Business`, `World`, `Sport`, `Culture`, `Lifestyle`, `Tech`, `Health`, `Opinion`.

Only an outlet section missing from that list falls back to alphabetical order after the listed sections. `tests/round28_section_majority.py` enforces the majority and tie rule on every clean card and lists any card kept against its outlet majority (currently none).
