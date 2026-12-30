# Review 25 body-text sidecar for the 194-article snapshot

Branch: `fetch/bodytext`
Input: `fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json` (194 links)
Output: `docs/data/bodytext/2026-12-29.jsonl.gz` (194 rows, 213,563 bytes gzipped)

## Result

- **Full body text: 163 of 194.**
- **Standfirst only: 31 of 194.**
- **Not read: 0 of 194.**

The earlier 194/194 "readable" result was wrong. 31 rows marked `ok` held only
the standfirst (63 to 187 characters), the one or two sentence summary under the
headline. Those pages serve the intro and then a subscribe wall. They are now
labelled separately so no downstream user mistakes them for full article text.
This correction did not fetch any page: the existing sidecar was relabelled
from stored rows and the page evidence already recorded from the earlier run.

## Per-outlet counts

| Outlet | Total | Full body text | Standfirst only | Not read |
|---|---:|---:|---:|---:|
| the-west-australian | 76 | 76 | 0 | 0 |
| guardian-au | 44 | 44 | 0 | 0 |
| canberra-times | 1 | 1 | 0 | 0 |
| smh | 36 | 21 | 15 | 0 |
| the-age | 37 | 21 | 16 | 0 |
| **Total** | **194** | **163** | **31** | **0** |

There is no single "readable" number. Use the three counts above.

## Standfirst-only rows

All 31 rows are from Nine metro mastheads (`smh` 15, `the-age` 16). Each now
has:

- `status`: `"paywall"`
- `reason`: `"standfirst_only"`
- `textKind`: `"standfirst"`
- `text`: the standfirst, kept unchanged (63 to 187 characters)
- `textChars`: the length of the kept standfirst

The page evidence was recorded on the earlier run: on those pages the article
wrapper or article header held only the article-intro paragraph
(`<p data-testid="article-intro">`) and no body paragraphs, and the page then
showed the subscribe wall. The fetcher does not bypass that wall. The standfirst
is kept because downstream may use it when it knows what it is.

A row is marked `textKind=standfirst` when the extracted text is the page
standfirst or description (matching meta description, `og:description` or
JSON-LD `description`, for bodies up to 1,200 characters), or when the Nine
template has only the article-intro paragraph in its article header/wrapper, or
when a short body comes with a subscribe prompt. Otherwise it is `textKind=full`.
Non-standfirst `paywall`, blocked and error rows keep empty `text` and
`textChars=0`.

## Check of the other 163 rows for cut-short-at-intro

Checked: **all 163 full-body-text rows**, from the stored sidecar only (no new
fetch). This check looks for the opposite error: a row cut short at the intro
while the page serves more text.

Findings:

- Length range is 571 to 8,000 characters, mean 4,047.
- Length groups: 3 rows at 401-800, 15 at 801-1500, 68 at 1501-4000, 77 above
  4000. 12 rows hit the fetcher's 8,000-character cap; those are long, not cut
  at the intro.
- The 42 full Nine rows (`smh` 21, `the-age` 21) are 2,448 to 8,000 characters.
  The 121 rows from other outlets are 571 to 8,000 characters.
- None of the 163 rows matches the short standfirst/description pattern that
  flagged the 31 rows.
- None contains a subscribe/paywall prompt string inside the stored body text.
- None equals its title.
- The 8 rows under 1,000 characters are complete short articles or pieces ending
  with helpline/contact lines, not intro-only snippets.
- 35 rows end without sentence punctuation, mostly because they end on
  helpline/contact lines or were cut at the 8,000-character cap; none shows an
  intro-only body pattern.

Conclusion: **no cut-short-at-intro error found among the 163 checked rows.**
This check uses stored text only. Stored text alone cannot prove that a page
serves no more text; proving that would need fetching the pages again, which
this correction did not do.

## Sidecar schema

Every row has `textKind` with value `full` or `standfirst`, in addition to
`link`, `outlet`, `status`, `reason`, `httpStatus`, `fetchedAt`, `title`,
`text` and `textChars`. `ok` rows are full body text. The 31 `paywall` rows are
standfirst only, with the standfirst kept.

## Nine template findings

The earlier run found that the Nine metro mastheads (`smh.com.au`,
`theage.com.au`, `brisbanetimes.com.au`, `watoday.com.au`) share one
server-rendered template. The extractor reads JSON-LD `articleBody` and the
server-rendered body markup, keeps the longer one, and drops site chrome and
prompts. The `article paywall` class can sit on a wrapper that holds full free
text, so the class alone does not mean the page is paywalled; the page is
paywalled when it serves only the intro/standfirst and then the subscribe wall.

The first run read 121 of 194. The 73 failures were all `smh` (36) and
`the-age` (37), both HTTP 200 with no extracted body. That was an extractor
miss on the Nine template, not a block and not a paywall. Only failed rows were
refetched with `tools/refetch_bodytext_failed.py`; the 121 `ok` rows were not
requested again. The fetcher uses a normal browser User-Agent, a per-host delay
of at least 1 second, a 10 second timeout, one request per URL, and no retries
on HTTP 403 or 429. No paywall, login or robots rule was bypassed.

## Outlets we cannot read at A$0

News Corp outlets (`theaustralian.com.au`, `heraldsun.com.au`,
`dailytelegraph.com.au`, `couriermail.com.au`, `advertiser.com.au`,
`themercury.com.au`) remain unreadable at A$0: the fixture lists them in
`blockedDomains`, none of the 194 links are from these outlets, and the earlier
route test found HTTP 403 `blocked_bot` for normal, AMP and host-toggle forms.

## Tests

- `python3 tests/fetch_bodytext.py` -> `FETCH_BODYTEXT_PASS 8/8`
- `python3 tests/bodytext_sidecar.py` -> `BODYTEXT_SIDECAR_PASS 7/7`
- `python3 tests/nine_bodytext.py` -> `NINE_BODYTEXT_PASS 6/6`

The Nine tests include a real article returning `status=ok` with
`textKind=full`, a standfirst-only page returning `status=paywall` with
`textKind=standfirst` and the standfirst text kept, and a teaser plus subscribe
prompt returning `paywall` with `textKind=standfirst` and `reason=standfirst_only`.

## Relabel tool

`tools/relabel_bodytext_sidecar.py` relabels the stored sidecar without fetching:
Nine rows with text up to 400 characters become `status=paywall`,
`reason=standfirst_only`, `textKind=standfirst`; all other rows get
`textKind=full`. It was run on the runner against the sidecar.
