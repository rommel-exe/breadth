# Round 17 shared-fact definition

A shared fact is a complete clause copied from the article summary, trimmed to a full
sentence shape: a subject, a finite verb, and an object or detail. It ends on a word that
finishes the idea. A fact that ends after a preposition, conjunction, article or possessive
is dropped, and so is any sentence that ends with an ellipsis or other truncation marker.
When no clean complete clause exists in two or more outlets, the card shows no fact.

Rejected outright:

- bare role labels of the form `Name, role`, unless the clause also carries an action or detail;
- two clauses mashed together with no joining word or punctuation;
- a role or title attached to a person without the article's own wording for that person;
- facts that contradict the headline or another fact on the card on category number,
  duration, dead count, missing count, monetary amount or day of week;
- duplicate details and near-identical restatements of the same detail;
- truncated fragments and junk lines.

`tests/round17_hand_check.json` lists all 78 multi-outlet card ids, the facts expected for
each card and a pass/fail verdict. `tests/round17_fact_quality_check.py` reads that file and
fails on any hand-marked regression, any rule violation, any missing support outlet, or any
inconsistency in the About quality counts. The About page renders the exact line
`Stories with 2 or more shared details: N of M` from `docs/data/index.json`.

The honest hand-checked count under this rule is 21 of 78 cards with two or more clean
shared facts. Every earlier invariant remains: the same 78 ids, recall 76/76, wrong-merge
6/6, stage 2 pass 104 fail 0, adversarial pass 566 fail 0, `titleDuplicateGroups` 0 and
`duplicateLinks` 0.
