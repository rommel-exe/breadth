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

## Round 25: headline-only state and no data rewind

When outlets share only the headline and no complete shared fact is supported by at least half of the outlets, the card is in the **headline-only** state (`headlineOnly: true`). The card must say this plainly in the UI: "Headline agreement only: outlets share this headline, but no shared fact is supported yet." If one outlet gives a usable sentence, it stays a single-outlet detail and is labelled as coming from that outlet; it is never presented as a shared fact. No fact is invented from the headline.

On the newest collected data used for the final build (`2026-12-28T09:33:47Z`) there were 107 clean cards and 29 cards with no shared fact. Round 25 applies the weak NDIS split (one fewer clean card, and one fewer zero-fact card), then promotes 3 cards to shared facts only where a complete sentence from the outlets has at least half-outlet support and passes every existing fact and source-truth rule. The Nepal flood fact was left out because its "four months" wording conflicts with the three-month outlet detail; the ballet future-tense fact and the Covid fact ending in "weeks" were left out because existing source-truth/text gates reject them. After the fixes the 106 clean cards contain 26 zero-fact cards in the honest headline-only state. The ASIC card loses its fact because its only live sentence fails the strict fact gate, and the fire and KPMG cards drop outlet details because the display gate rejects the existing detail text. Round 25 also forbids any rebuild from lowering `updated`, `total` or `storyCount`; `tests/round25_no_data_rewind.py` checks this against `tests/round25_data_baseline.json`.

## Round 28: fresh facts and separate-report support

A shared fact is written fresh by Breadth; it is never a copied outlet sentence. No fact may share more than 6 consecutive words with any outlet headline or snippet. Support is counted by separate reports (distinct non-empty snippets), not by masthead; a single report cannot make a shared fact. A one-report line stays a named single-outlet detail. Outlet rows with an empty snippet show `Headline only` and never support a fact or count in a support number. See `docs/round28-rules.md`.
