# Review 25 round 9: non-event detector report

Truth: `docs/event-2b-anchor-pairs-truth.csv` sha256 `a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b` (119 same_event, 29 wrong, 15 unclear).

Detector flags **234** of **3109** articles as non-event (34 digests from the old detector).

| Rule | Wrong pairs removed (of 29) | Wrong idx | same_event pairs lost (of 119) | same_event idx | unclear pairs affected |
|---|---:|---|---:|---|---:|
| quiz | 1 | 75 | 0 | - | 0 |
| listicle | 5 | 2, 17, 82, 85, 98 | 0 | - | 0 |
| opinion_analysis | 14 | 1, 52, 101, 102, 118, 119, 120, 124, 129, 133, 140, 145, 146, 160 | 0 | - | 6 |
| digest | 0 | - | 0 | - | 0 |

Wrong pairs covered by at least one rule: **20/29**.

Wrong idx not covered: 3, 39, 42, 48, 99, 100, 110, 125, 135, 142

Per wrong pair:

| idx | rules | title A | title B |
|---:|---|---|---|
| 1 | opinion_analysis:B | Australian box office passes $1bn for first time since 2019 after blockbuster ye | Critics hate Dune: Part Three. You should see it anyway |
| 2 | listicle:A | An AI attack on a central bank and UBS in Miami? One bank’s 10 wild predictions  | How snacks are attempting a healthy makeover with a protein injection |
| 3 | - | Credit card details of more than 18,000 Electrolux customers stolen | Bunnings warns of suspected cyberattack; Melbourne to Hobart yacht race cancelle |
| 17 | listicle:B | European Union urges de-escalation on Cuba | From AI crash to El Niño: five threats to the global economy in 2027 |
| 39 | - | Police appeals after homicide, second suspicious death | Townsville police launch investigation after man found dead with neck wound |
| 42 | - | ‘Insane’: Furious music fans stranded after Beyond The Valley issues late cancel | Extreme heat and catastrophic fire danger forecast in parts of Australia with Me |
| 48 | - | Crossbow near-miss for police officer during arrests | Nine suspects aged between 13 and 19 were arrested after alleged incidents in Be |
| 52 | opinion_analysis:B | Trump to allow China AI chip export bill to become law | Cash for cachet: tech bros are buying their way into fashion and film |
| 75 | quiz:B | Bulls complete Miami revenge mission, Hawks bounce back | Around the world in 50 cities: the big Christmas travel quiz |
| 82 | listicle:B | Shorter PSL season, family time lured Marsh out of IPL | Jello, leeks and 9 more food trends set to define 2027, according to top chefs a |
| 85 | listicle:B | Man City, Brighton keep Prem League pressure on Arsenal | Premier League: 10 things to look out for this weekend |
| 98 | listicle:B | Barty trait tennis great believes can help Demon | The 2026 sports time capsule: 20 stories we want to remember |
| 99 | - | Rising star just getting started after breakout year | Aryna Sabalenka arrives at Brisbane International Airport |
| 100 | - | Rising star just getting started after breakout year | Superstars Aryna Sabalenka and Iga Swiatek arrive ahead of Brisbane Internationa |
| 101 | opinion_analysis:B | United Cup: Ben Shelton, Coco Gauff, Flavio Cobolli and the matches to watch in  | Nostalgia is in – but constantly hankering for the past has made me miserable |
| 102 | opinion_analysis:B | United Cup: Coco Gauff lands in Perth with tournament win and Australian Open pr | Nostalgia is in – but constantly hankering for the past has made me miserable |
| 110 | - | Credit card details of more than 18,000 Electrolux customers stolen | Bunnings warns of suspected cyberattack; Melbourne to Hobart yacht race cancelle |
| 118 | opinion_analysis:A | The postcode lottery behind Australia’s summer power bills | Home-town expertise helps Todd Murphy earn Boxing Day recall as Australia confir |
| 119 | opinion_analysis:A | The postcode lottery behind Australia’s summer power bills | Home-town expertise helps Todd Murphy earn Boxing Day recall as Australia confir |
| 120 | opinion_analysis:A | The postcode lottery behind Australia’s summer power bills | Australia make four changes for Boxing Day Test, with Pat Cummins back as captai |
| 124 | opinion_analysis:B | Australian box office passes $1bn for first time since 2019 after blockbuster ye | Critics hate Dune: Part Three. You should see it anyway |
| 125 | - | ‘Insane’: Furious music fans stranded after Beyond The Valley issues late cancel | Extreme heat and catastrophic fire danger forecast in parts of Australia with Me |
| 129 | opinion_analysis:B | Australian box office passes $1bn for first time since 2019 after blockbuster ye | Critics hate Dune: Part Three. You should see it anyway |
| 133 | opinion_analysis:B | Home-town expertise helps Todd Murphy earn Boxing Day recall as Australia confir | How Australia won the Pacific Islands contest – for now |
| 135 | - | Qantas launches first non-stop Las Vegas flight from Australia | VietJet puts Qantas and Virgin on notice as it seeks to ‘shake up’ domestic flig |
| 140 | opinion_analysis:B | Home-town expertise helps Todd Murphy earn Boxing Day recall as Australia confir | How Australia won the Pacific Islands contest – for now |
| 142 | - | Qantas launches first non-stop Las Vegas flight from Australia | VietJet puts Qantas and Virgin on notice as it seeks to ‘shake up’ domestic flig |
| 145 | opinion_analysis:A | How Australia won the Pacific Islands contest – for now | Australia make four changes for Boxing Day Test, with Pat Cummins back as captai |
| 146 | opinion_analysis:A | Critics hate Dune: Part Three. You should see it anyway | Australian box office passes $1bn for first time since 2019 after blockbuster ye |
| 160 | opinion_analysis:A | Cash for cachet: tech bros are buying their way into fashion and film | Trump says he will not veto bill to toughen controls on AI chip exports |
