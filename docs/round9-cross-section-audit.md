# Round 9 cross-section audit

Live snapshot: 2026-12-27T12:40:35Z. Articles: 1423. Stories: 1025.

## Rule

- Only the section pair News + Sport may cross sections. Every other cross-section pair is rejected before anchors (Sport vs Politics included).
- News and Sport join only on a strong event anchor: an exact normalised headline (6+ words) with a shared named/number anchor, or a shared event phrase plus shared people/places/boats or score, with no split signal and no outlet on both sides.
- Same-outlet articles in different sections never join (outlet sets must be disjoint across the cross-section merge).

## Every newly joined News + Sport outlet pair

Cross-section stories: 5. Newly joined News x Sport outlet pairs: 10.

| # | News outlet | Sport outlet | Story headline | Anchor |
|---:|---|---|---|---|
| 1 | The West Australian | Herald Sun | Australia faces spin crisis ahead of India tour after another batting collapse | shared event anchors: herald-sun, the-australian, the-west-australian |
| 2 | The West Australian | The Australian | Australia faces spin crisis ahead of India tour after another batting collapse | shared event anchors: herald-sun, the-australian, the-west-australian |
| 3 | The Sydney Morning Herald | The West Australian | Composed Cotton leads revived 36ers past Wildcats in Christmas Eve clash | shared event anchors: smh, the-age, the-west-australian |
| 4 | The Age | The West Australian | Composed Cotton leads revived 36ers past Wildcats in Christmas Eve clash | shared event anchors: smh, the-age, the-west-australian |
| 5 | The Advertiser | The Daily Telegraph | From boardroom to Bass Strait: Phil Waugh’s tumultuous end to 2026 | shared event anchors: advertiser, daily-telegraph, mercury |
| 6 | The Mercury | The Daily Telegraph | From boardroom to Bass Strait: Phil Waugh’s tumultuous end to 2026 | shared event anchors: advertiser, daily-telegraph, mercury |
| 7 | The Australian | The Mercury | Sydney to Hobart 2026: Tribeca LOYAL takes control as two boats retire | shared event anchors: mercury, the-australian, the-west-australian |
| 8 | The West Australian | The Mercury | Sydney to Hobart 2026: Tribeca LOYAL takes control as two boats retire | shared event anchors: mercury, the-australian, the-west-australian |
| 9 | The Advertiser | The Daily Telegraph | Sydney to Hobart forecast favours small double-handed yachts for potential overall upset | shared event anchors: advertiser, daily-telegraph, herald-sun |
| 10 | Herald Sun | The Daily Telegraph | Sydney to Hobart forecast favours small double-handed yachts for potential overall upset | shared event anchors: advertiser, daily-telegraph, herald-sun |

## Why a Sport vs Politics pair cannot join

| Negative check | Result |
|---|---|
| Sport vs Politics, identical headline, shared India anchor | kept as 2 single-outlet stories |
| Sport vs Culture, identical headline, shared person/place | kept as 2 single-outlet stories |
| Sport vs Business, shared team/score headline | kept as 2 single-outlet stories |

Live snapshot check: no saved story crosses into Politics, Culture, Business or any section outside News + Sport.

## Sydney to Hobart search

Cards whose story or outlet headline mentions `Sydney to Hobart`: **14**.

| Card headline | Outlets | Sections |
|---|---|---|
| Sydney to Hobart Yacht Race updates: Light winds hurting Tribeca LOYAL as Monday evening finish looms | The Sydney Morning Herald (Sport), The Age (Sport) | Sport |
| 'Anyone's game' ahead of tricky Sydney to Hobart finish | The West Australian (Sport), Guardian Australia (Sport) | Sport |
| Sydney to Hobart 2026: Tribeca LOYAL takes control as two boats retire | The Mercury (Sport), The Australian (News), The West Australian (News) | News, Sport |
| Loyal leads Sydney to Hobart into Bass Strait | Australian Financial Review (Politics) | Politics |
| Sydney to Hobart retirements: Every yacht ruled out so far of 2026 race | The Advertiser (Sport), Herald Sun (Sport), The Mercury (Sport), The Australian (Sport) | Sport |
| Seasickness and sleep deprivation won’t deter Sydney to Hobart odd couple | The Sydney Morning Herald (Sport), The Age (Sport), The Advertiser (Sport), Guardian Australia (Sport), The Daily Telegraph (Sport), The West Australian (Sport) | Sport |
| Sydney to Hobart yacht race overall handicap chase: URM hoping it’s third time lucky | The Daily Telegraph (News), Herald Sun (News), The Mercury (News) | News |
| America’s Cup coach Mike Fletcher honoured in Sydney to Hobart on day of lightning and damage | The Daily Telegraph (Sport) | Sport |
| Sydney to Hobart forecast favours small double-handed yachts for potential overall upset | The Advertiser (News), The Daily Telegraph (Sport), Herald Sun (News) | News, Sport |
| Supermaxis eye Sydney to Hobart glory as brutal history warns favourites face greatest peril | The Mercury (News), The Daily Telegraph (News), The Australian (News) | News |
| Sydney to Hobart 2026: The most asked questions answered | The Daily Telegraph (News) | News |
| Garbage men brothers sailing for Sydney to Hobart glory | The West Australian (Sport) | Sport |
| How survival forged Richard Grant’s Sydney to Hobart bid | The Mercury (Sport) | Sport |
| Chaotic conditions level the field for Sydney to Hobart | The West Australian (Sport) | Sport |
