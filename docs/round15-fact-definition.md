# Round 15 shared fact definition

A shared fact shown on a card is a real detail that meets all of these rules.

1. It is a name, a number with its noun, a place or a date. A bare duration, ordinal or number with no noun is not a fact. Examples that fail: `six weeks`, `15 years old`, `five people`, `first goal`, `nine within a year`. Examples that pass: `44-year-old father`, `Milton Carranza, 44`, `three weeks of roadworks on Story Bridge`, `16-point victory`.
2. At least **2 outlets** carry the fact. The card shows the outlet count, for example `Tiakola (4 of 8)`. A fact with support below 2 is dropped from both `sharedFacts` and `sharedFactSupport`.
3. It is not a headline word or a fragment of a headline.
4. It is not repeated by a near-duplicate fact on the same card. Equality, subset and number-to-word equivalence count as the same detail: `500,000 damage` equals `half a million dollars`, and `Harry Potter series` equals `Harry Potter TV`. The card keeps one.
5. It does not contradict another fact on the same card. Missing/found dead, alive/dead and died/injured pairs are contradictions. The card keeps the stronger side and drops the weaker side.

If a card has fewer than 2 facts after these rules, `sharedFactsFew` is `true`.

## Coverage

Honest coverage is the number of multi-outlet cards with 2 or more facts that pass this definition, divided by all multi-outlet cards excluding `sameOwnerCopy` cards. Syndicated cards are included in the denominator. The deployed gate and the report use the same definition and the same deployed data.
