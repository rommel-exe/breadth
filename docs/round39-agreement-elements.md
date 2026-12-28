# Round 39: agreement elements from all outlet text

An agreement element is one of four kinds:

- **proper name**: a person, place or organisation name, including an isolated single-word name such as `Trump`, `Bunnings` or `KPMG`;
- **number with unit**: for example `56 soldiers`, `$11 million`, `75,000 customers`, `35-run`, `39-year-old`, `25 per cent`;
- **score**: for example `103-96`;
- **dated day**: a month and day, for example `December 28` or `28 December`.

## Text used for each outlet

For a card, one outlet's text is the joined text of:

1. its own headline;
2. its own snippet;
3. every article's headline and snippet.

Matching uses that joined text. A displayed line can be cut from any part of it. The line stays verbatim: it must be an exact substring of the outlet's own text.

## Rare filter

The document frequency of an element is the number of distinct **stories** whose joined text contains it. An element is rare when:

    document frequency / total distinct stories < 0.05

The corpus is all collected stories in the run, not clean cards only and not articles.

## Blocklist

Generic material can never be an element. The blocklist rejects:

- country and state names when used alone;
- capital cities when used alone;
- weekday and month names when used alone;
- public holidays;
- job titles;
- `Mr`, `Ms`, `Mrs`, `Dr`;
- `Police`, `Government`, `Australia`;
- every outlet name and every owner group name.

## Matching key and display

The matching key is normalised. The display is never normalised.

Examples that share one key:

- `$11m` and `$11 million`;
- `75,000 customers` and `75000 customers`;
- `December 28` and `28 December`.

The element chip shows the element as written in the text. Each displayed line is copied from that outlet's own text with its own spelling and punctuation, cut only at a clause boundary.

## Card display

An agreement shows the element chip and two strongest lines from two different owner groups. Lines from the same owner group never count. Same-owner copy, syndicated cards and title follow-ups never count.

If three or more owner groups carry the element, the chip shows the group count. The test proves that every counted group's joined text contains the element before a count can be shown.

## Gate

`tests/round39_agreement_elements.py` checks these rules, the floors (55 clean cards with 1+ element, 30 with 2+ elements, hold-out at or above 60%, zero cards with no detail, zero broken lines), and the number kind. It runs in `.github/workflows/tests.yml` and supports `--deployed-url`.
