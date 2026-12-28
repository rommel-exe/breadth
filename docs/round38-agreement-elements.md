# Round 38 agreement elements

## Definition

An agreement element is one of these four kinds, taken word for word from an outlet's own text:

1. **Number with unit**: a number with its unit, for example `56 soldiers`, `$11 million`, or `75,000 customers`.
2. **Score**: a score such as `103-96`.
3. **Proper name**: a two-word or longer proper name of a person, company, or place, for example `Nathan Cleary` or `Bondi Junction`.
4. **Dated day**: a dated day such as `Monday` or `December 28`.

## Rare filter

An element is kept only when it is rare. The collector measures document frequency over all collected articles in the run. An element is kept only when it appears in **under 2%** of those articles. Generic words such as `Australia`, `police`, `the government`, and outlet names are removed by this filter.

## Agreement rule

An element is an agreement element when the same element appears in the text of two outlets from different owner groups on the same card. Same owner, syndicated, and title follow-up outlets never count as a second outlet.

## Display

For a card with an agreement element, show the element as a short chip. Under it, show each named outlet's own line that contains the element. Each line is attributed, verbatim, and cut only at a clause boundary. Never add a joining sentence that claims more agreement than the chip.

If a card has no element in two outlets, show one outlet's line as before and nothing else. Do not pad it.

## Proof

`tests/round38_agreement_elements.py` runs against local data or with `--deployed-url https://rommel-exe.github.io/breadth/`. It checks:

- the element's words appear in the text of both named outlets;
- every displayed line is an exact substring of that outlet's own text for that card;
- no displayed sentence is composed and fails the substring test against its named outlet;
- same owner groups and syndicated sources never form a pair;
- the frequency filter is applied and a generic word cannot become an element.
