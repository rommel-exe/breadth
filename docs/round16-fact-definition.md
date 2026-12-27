# Round 16 fact definition

A shared fact must give the reader a detail that the headline does not already
say. The collector extracts detail phrases from the saved outlet snippets, then
keeps only phrases carried by at least two outlets.

## What counts

A fact counts when it gives at least one of these:

- a quantity with its noun: `21 airstrikes`, `eight fighter jets`, `32,000 customers`, `48-hour Christmas truce`;
- a named person with a role or an act: `Tiakola, French-Congolese artist`, `Gadi Eisenkot, prime minister`, `Hackers stole their card details`;
- a place with an act: `Clashes with police in Tel Aviv on Saturday night local time`, `Story Bridge will be closed for three weeks`;
- a decision, charge, result or ruling: `Dutch court has ordered an immediate ban on the sale of Meta glasses`, `Police have found the bodies of two men missing`.

Dates and numbers only pass when they have a concrete noun or event attached.
Bare durations, bare counts and bare people labels fail.

## What fails

A fact that only names the event, the team, the venue, a country, an outlet, a
social platform or a person fails, however many outlets carry it. Rejected live
examples include `Cameroon concert`, `Tiakola`, `African tour`,
`Australian sporting power`, `Penrith Panthers`, `Instagram`, `Kisses`,
`Israel protests`, `Gadi Eisenkot`, `Story Bridge` and `two men missing`.

Facts are also rejected when all of their meaningful words already appear in the
main card headline, or when the phrase is a fragment, boilerplate or generic
number label.

## Near-duplicates and contradictions

- The same number with a different noun is one fact: `32,000 customers` and
  `32,000 shoppers` collapse to one line.
- Two facts with the same head noun are one fact: `Ukraine exchange strikes`
  and `Russian missile strikes` collapse to one side.
- Incompatible durations or quantities for the same thing keep one side:
  `two-week continuous ceasefire` and `two-day Christmas ceasefire` are a
  contradiction, so only one side can render.
- Whitespace, auxiliary and filler differences between two facts do not make a
  second fact.

## Coverage

On the saved 2026-12-27T20:57:44Z snapshot (1677 articles, 1138 stories):

- Round 15 live gate: 29 of 78 multi-outlet cards = 37.2%, but only 4 of 78
  cards had 2 or more facts that pass this Round 16 definition.
- Round 16 gate: 36 of 78 multi-outlet cards show 2 or more facts that pass this
  definition. The same 78 multi-outlet card ids are kept.
- About shows `Stories with 2 or more shared details: N of M` from the index
  quality fields.

The gate is `tests/round16_fact_quality_check.py`.
