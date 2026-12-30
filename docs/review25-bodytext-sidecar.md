# Review 25 body-text sidecar for the 194-article snapshot

Branch: `fetch/bodytext`
Input: `fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json` (194 links)
Output: `docs/data/bodytext/2026-12-29.jsonl.gz` (194 rows, 213,037 bytes gzipped)

## Result

**194 of 194 articles are readable (`ok`). 0 of 194 are genuinely paywalled.**

The first run read 121 of 194. The 73 failures were all `smh` (36) and `the-age` (37), both HTTP 200 with no extracted body. That was an extractor miss on the Nine template, not a block and not a paywall.

The sidecar was built with the existing fetcher, with a normal browser User-Agent, a per-host delay of at least 1 second, a 10 second timeout, one request per URL, and no retries on HTTP 403 or 429. No paywall, login or robots rule was bypassed. No text was invented or reconstructed. No text was stored for non-`ok` rows.

## Nine template findings

Three failing links checked before the fix:

| Outlet and link | HTTP | Page bytes | Old extractor result | Where the text sits |
|---|---:|---:|---|---|
| smh, `/national/arrest-made-after-body-found-in-home-20261228-p61p2l.html` | 200 | 190,728 | `extract_body` 0 chars, JSON-LD `articleBody` 0 | `<p data-testid="article-intro">` inside the article `<header>` in `<main>`; full articles add `<p>` tags inside `<div class="sc-... article paywall">` |
| the-age, `/national/arrest-made-after-body-found-in-home-20261228-p61p2l.html` | 200 | 270,790 | `extract_body` 0 chars, JSON-LD `articleBody` 0 | Same Nine template: article intro `<p>` inside `<header>` in `<main>` |
| the-age, `/business/companies/chariot-eyes-african-lithium-big-league-with-nigerian-nod-20261229-p61p6z.html` | 200 | 289,554 | `extract_body` 0 chars, JSON-LD `articleBody` 0 | 16 body `<p>` tags inside `<div class="sc-... article paywall">` |

The old extractor skipped the text for two reasons. The wrapper class contains `paywall`, which was in the generic skip list. The intro paragraph also sits inside a `<header>` element inside `<main>`, and `header` was a skip tag. The `article paywall` class is on the body wrapper even when the full free text is served; the class alone does not mean the page is paywalled.

### Site extractor

`collector/bodytext.py` now has a Nine extractor for `smh.com.au`, `theage.com.au`, `brisbanetimes.com.au` and `watoday.com.au`.

- Reads JSON-LD `articleBody` and the server-rendered body markup, and keeps the longer one. No text comes from login, archive copies or another site.
- Keeps the article `<header>` inside `<main>` and `<p>` tags inside the article wrapper. It drops `.noPrint`, prompt, share, nav, footer and other site chrome, plus chat prompts such as "Save You have reached" and "Updated ..." timestamp lines.
- A page is marked `paywall` only when the extracted body is short (under 1,200 characters) and the page shows a subscribe prompt. The row then has `status: "paywall"`, empty `text`, and `reason: "paywall:teaser_chars=N"` with the number of teaser characters offered. No text is stored for a paywall row.

In this snapshot no Nine page served only a teaser plus a subscribe prompt, so no row is `paywall`.

## New per-outlet counts

| Outlet | Total | ok | blocked | paywall | genuinely paywalled | error |
|---|---:|---:|---:|---:|---:|---:|
| the-west-australian | 76 | 76 | 0 | 0 | 0 | 0 |
| guardian-au | 44 | 44 | 0 | 0 | 0 | 0 |
| canberra-times | 1 | 1 | 0 | 0 | 0 | 0 |
| smh | 36 | 36 | 0 | 0 | 0 | 0 |
| the-age | 37 | 37 | 0 | 0 | 0 | 0 |
| **Total** | **194** | **194** | **0** | **0** | **0** | **0** |

Text lengths for `ok` rows are 63 to 8,000 characters (mean 3,418). The gzipped file is far below 30 MB, so the 4,000-character trim was not needed. The fetcher's existing 8,000-character cap applies.

## Refetch and merge

Only the failed rows were refetched with `tools/refetch_bodytext_failed.py`. The 121 rows that were already `ok` were not requested again.

- First refetch: 73 failed rows. 42 became `ok`; 31 stayed `error` because their intro text sits in the article `<header>`.
- Second refetch after keeping the `<header>` intro: the remaining 31 failed rows all became `ok`.

The merged sidecar keeps the same 194 rows, row order and schema. A `paywall` row, if one occurs in a future run, carries the teaser count in `reason`; `text` stays empty and `textChars` is 0.

## Outlets we cannot read at A$0

In this 194-article snapshot, **all five outlets are readable**: the-west-australian, guardian-au, canberra-times, smh and the-age. No outlet in the snapshot is blocked or paywalled.

News Corp outlets (`theaustralian.com.au`, `heraldsun.com.au`, `dailytelegraph.com.au`, `couriermail.com.au`, `advertiser.com.au`, `themercury.com.au`) remain unreadable at A$0: the fixture lists them in `blockedDomains`, none of the 194 links are from these outlets, and the earlier route test found HTTP 403 `blocked_bot` for normal, AMP and host-toggle forms.

## Tests

- `python3 tests/fetch_bodytext.py` -> `FETCH_BODYTEXT_PASS 8/8`
- `python3 tests/bodytext_sidecar.py` -> `BODYTEXT_SIDECAR_PASS 6/6`
- `python3 tests/nine_bodytext.py` -> `NINE_BODYTEXT_PASS 5/5`

The Nine test covers a saved sample page with body text inside the `article paywall` wrapper and article `<header>`, JSON-LD `articleBody`, and a saved sample page with only a teaser plus a subscribe prompt that returns `paywall` with no text and an offered-character count.
