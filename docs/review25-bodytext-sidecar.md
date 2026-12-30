# Review 25 body-text sidecar for the 194-article snapshot

Branch: `fetch/bodytext`
Input: `fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json` (194 links)
Output: `docs/data/bodytext/2026-12-29.jsonl.gz` (194 rows, 172,393 bytes gzipped)

## Result

**121 of 194 articles are readable** (`ok`). 73 are not readable (`error`, reason `empty`).

The run used the existing fetcher as written, with a normal browser User-Agent, a per-host delay of at least 1 second, a 10 second timeout, one request per URL, and no retries on HTTP 403 or 429. It made 194 requests. No paywall, login or robots rule was bypassed. No text was invented or reconstructed. No text was stored for non-`ok` rows.

Command:

```
python3 tools/fetch_bodytext.py \
  --input fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json \
  --out docs/data/bodytext/2026-12-29.jsonl.gz \
  --max-seconds 520
```

The gzipped file is far below 30 MB, so the 4,000-character trim was not needed. The fetcher's existing 8,000-character cap applies; readable texts are 571 to 8,000 characters (mean 3,608).

## Per-outlet counts

| Outlet | Total | ok | blocked | paywall | error |
|---|---:|---:|---:|---:|---:|
| the-west-australian | 76 | 76 | 0 | 0 | 0 |
| guardian-au | 44 | 44 | 0 | 0 | 0 |
| canberra-times | 1 | 1 | 0 | 0 | 0 |
| smh | 36 | 0 | 0 | 0 | 36 |
| the-age | 37 | 0 | 0 | 0 | 37 |
| **Total** | **194** | **121** | **0** | **0** | **73** |

All 73 `error` rows are HTTP 200 pages with no extractable body text (`reason: "empty"`). The fixture contains no links from the News Corp outlets.

## Sidecar row schema

One JSON object per line, gzipped:

- `link`: article URL
- `outlet`: outlet slug from the fixture
- `status`: `ok`, `blocked`, `paywall` or `error`
- `reason`: raw fetch reason (`ok`, `empty`, `http_403`, ...)
- `httpStatus`: HTTP status code
- `fetchedAt`: UTC fetch time
- `title`: page title (`og:title`, then `<title>`, then `<h1>`) for `ok` rows; empty otherwise
- `text`: cleaned article body plain text for `ok` rows; empty otherwise
- `textChars`: length of `text`

Status mapping from the fetcher: `ok` to `ok`, `paywall` to `paywall`, `blocked_bot` to `blocked`, and `empty`/`error`/`not_attempted` to `error` with the reason kept.

## Outlets we cannot read at A$0

- **smh**: 0/36 readable. HTTP 200 but no extractable body text (`empty`).
- **the-age**: 0/37 readable. HTTP 200 but no extractable body text (`empty`).
- **News Corp outlets** (`theaustralian.com.au`, `heraldsun.com.au`, `dailytelegraph.com.au`, `couriermail.com.au`, `advertiser.com.au`, `themercury.com.au`): listed in the fixture's `blockedDomains`; none of the 194 links are from these outlets. The earlier route test on this branch found HTTP 403 `blocked_bot` for all tested News Corp URLs, including normal, AMP and host-toggle forms.

At A$0 with this fetcher, the readable outlets are the-west-australian, guardian-au and canberra-times. SMH and The Age are not readable. News Corp is not readable.

## Tests

- `python3 tests/fetch_bodytext.py` -> `FETCH_BODYTEXT_PASS 8/8`
- `python3 tests/bodytext_sidecar.py` -> `BODYTEXT_SIDECAR_PASS 6/6`

The fetcher's request and status behaviour is not changed. This branch adds title extraction to `ok` records, the sidecar row writer, fixture input support in `tools/fetch_bodytext.py`, and the sidecar writer test.
