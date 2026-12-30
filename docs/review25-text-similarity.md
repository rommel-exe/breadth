# Review 25 text similarity

Standard-library TF-IDF over headline plus stored summary. Used as a candidate generator only; no embeddings service, no network.

Normalisation removes outlet name/id, live/updated/exclusive labels, common feed tails, date words and stop words.

Frozen default baseline: recall **31/81**, recall68 **28/68**, wrong **4 corrected / 14 raw**, largest component **22**, max outlet **7**, card gate **PASS**.

## Refused-pair similarity distribution

Cross-outlet card pairs in the 72h scan window: **1582910**. Field rules refuse pairs with similarity >= 0.35: **547**.

| Threshold | Refused pairs at or above |
|---|---:|
| 0.5 | 80 |
| 0.6 | 47 |
| 0.7 | 27 |
| 0.8 | 19 |

## Threshold sweep (guarded variant)

Selected threshold: **0.7** (Decision 1). It is now wired into the default path behind the unchanged guard. Thresholds 0.6 and 0.7 both pass with recall 32/81 and 29/68, wrong 4/14, largest component 7, max outlet 1 and card gate PASS. Threshold 0.6 accepts 6 more pairs for no gain, so 0.7 is safer. Threshold 0.5 is refused by wrong corrected > 4; threshold 0.8 gives no recall gain.

| Threshold | Accepted pairs | Merged cards | Recall /81 | Recall /68 | Wrong corrected | Wrong raw | Largest | Max outlet | Card gate bad | Guard | Failed limits |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0.5 | 36 | 68 | 33/81 | 30/68 | 21 | 35 | 25 | 6 | 0 | FAIL | wrong corrected > 4 |
| 0.6 | 14 | 28 | 32/81 | 29/68 | 4 | 14 | 7 | 1 | 0 | PASS | none |
| 0.7 | 8 | 16 | 32/81 | 29/68 | 4 | 14 | 7 | 1 | 0 | PASS | none |
| 0.8 | 6 | 12 | 31/81 | 28/68 | 4 | 14 | 3 | 1 | 0 | PASS | none |

## Top 20 refused pairs (hand-read)

All 20 are judged same event. 13 of the top 20 are same-headline copies across outlets; the rest are same-event different-word pairs.

| Rank | Similarity | Outlets | Headline A | Headline B | Verdict |
|---:|---:|---|---|---|---|
| 1 | 1.000 | smh / the-age | ‘Bittersweet’ news for Sydney family after mother’s shock death in Japan | ‘Bittersweet’ news for Sydney family after mother’s shock death in Japan | same event |
| 2 | 1.000 | smh / the-age | ‘Envy of the golf fraternity’: How a club’s fight for survival landed it in the Supreme Court | ‘Envy of the golf fraternity’: How a club’s fight for survival landed it in the Supreme Court | same event |
| 3 | 1.000 | smh / the-age | EgyptAir wants to fly to Australia. The airline’s not as bad as its reputation | EgyptAir wants to fly to Australia. The airline’s not as bad as its reputation | same event |
| 4 | 1.000 | advertiser / courier-mail | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | same event |
| 5 | 1.000 | advertiser / daily-telegraph | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | same event |
| 6 | 1.000 | advertiser / herald-sun | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | same event |
| 7 | 1.000 | courier-mail / daily-telegraph | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | same event |
| 8 | 1.000 | courier-mail / herald-sun | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | same event |
| 9 | 1.000 | daily-telegraph / herald-sun | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | same event |
| 10 | 1.000 | mercury / advertiser | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | same event |
| 11 | 1.000 | mercury / courier-mail | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | same event |
| 12 | 1.000 | mercury / daily-telegraph | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | same event |
| 13 | 1.000 | mercury / herald-sun | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | Emmanuel Macron accuses Iran of cyber attacks as Australian government systems go offline | same event |
| 14 | 0.877 | courier-mail / daily-telegraph | NSW e-bike retailers face $825,000 fines and jail in summer battery safety crackdown | Dodgy e-bike sellers face $825k fines or two years jail | same event |
| 15 | 0.867 | daily-telegraph / advertiser | The Aussie restaurant dish named best in the world | The Adelaide restaurant dish named best in the world | same event |
| 16 | 0.850 | mercury / courier-mail | Dunesday box office debut crushes Barbenheimer as critics pan new Avengers movie | ‘Dunesday’ smashes ‘Barbenheimer’ record | same event |
| 17 | 0.839 | herald-sun / the-australian | ‘Working until I die’: First Guardian collapse victims plead for federal government rescue | ‘Working until I die’: Super collapse ruins thousands | same event |
| 18 | 0.836 | courier-mail / daily-telegraph | Thousands brave wild weather for free Bill Crews Christmas lunch in Ashfield | ‘Institution of kindness’: Bill Crews serves up Christmas cheer | same event |
| 19 | 0.826 | afr / smh | Sam Altman is adding prepper amenities to his house. Should we be worried? | Open AI’s boss is adding prepper amenities to his house. Should we be worried? | same event |
| 20 | 0.796 | advertiser / herald-sun | Thousands without power as storms batter NSW; Thredbo gets a snowy white Christmas | Thousands without power as storms batter NSW, with parts of the state colder than London on Christmas Day | same event |

The JSON file has the top 50 refused pairs with links, merge predicate reason and field-constraint result.
