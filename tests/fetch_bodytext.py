#!/usr/bin/env python3
"""Offline tests for collector/bodytext.py and tools/fetch_bodytext.py."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))

import bodytext as B  # noqa: E402

SAMPLE = ROOT / 'tests' / 'fixtures' / 'bodytext_sample.html'


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def get(self, url, headers=None, timeout=B.DEFAULT_TIMEOUT):
        self.calls.append({'url': url, 'headers': headers or {}, 'timeout': timeout})
        if not self.responses:
            return B.Response(None, {}, '', url, 'no_fake_response')
        answer = self.responses.pop(0)
        if isinstance(answer, B.Response):
            return answer
        if callable(answer):
            return answer(url)
        status, body, headers, final = answer
        return B.Response(status, headers or {'content-type': 'text/html; charset=utf-8'}, body, final or url)


def page(body: str) -> str:
    return f'<!doctype html><html><head><title>Test</title></head><body>{body}</body></html>'


def main() -> int:
    failed = 0
    total = 0

    def check(name: str, condition: bool, detail: str = '') -> None:
        nonlocal failed, total
        total += 1
        if not condition:
            failed += 1
        print(f"CASE {total} {'PASS' if condition else 'FAIL'} | {name}" + (f' | {detail}' if detail else ''))

    # 1. Extraction from a saved sample page.
    html = SAMPLE.read_text(encoding='utf-8')
    body = B.extract_body(html)
    check(
        'extraction from saved sample page',
        'council voted on Tuesday to fund road repairs' in body
        and 'Works will start on Monday' in body
        and 'Share on Facebook' not in body
        and 'not part of the article body' not in body
        and 'another story that should not appear' not in body
        and 'pageView' not in body
        and 'All rights reserved' not in body,
        f'chars={len(body)}',
    )

    # 2. Paywall detection: short body plus a subscription string is standfirst only.
    paywall_html = page(
        '<article><p>This story is available to subscribers only.</p>'
        '<p>Subscribe to continue reading this article.</p></article>'
    )
    paywall_body = B.extract_body(paywall_html)
    client = FakeClient([(200, paywall_html, {'content-type': 'text/html'}, 'https://example.test/paywalled')])
    record = B.BodyTextFetcher(client=client).fetch('https://example.test/paywalled')
    paywall_row = B.sidecar_row(record)
    check(
        'paywall detection',
        B.is_paywall(paywall_body, paywall_html) and record['status'] == 'paywall'
        and paywall_row['status'] == 'paywall'
        and paywall_row['textKind'] == 'standfirst'
        and 'subscribers only' in paywall_row['text']
        and paywall_row['textChars'] == len(paywall_row['text']),
        f"status={record['status']}",
    )

    # 3. Blocked detection: 403 and 429 are blocked_bot, never ok, no text.
    blocked_records = []
    for code in (403, 429):
        client = FakeClient([(code, '<html><body><p>Access denied by bot wall</p></body></html>',
                              {'content-type': 'text/html'}, 'https://example.test/blocked')])
        blocked_records.append(B.BodyTextFetcher(client=client).fetch('https://example.test/blocked'))
    check(
        'blocked detection',
        all(r['status'] == 'blocked_bot' and r['text'] == '' and r['chars'] == 0 for r in blocked_records)
        and [r['http_status'] for r in blocked_records] == [403, 429],
        f"statuses={[r['status'] for r in blocked_records]} codes={[r['http_status'] for r in blocked_records]}",
    )

    # 4. Empty body: 200 with only script/style has no readable text.
    empty_html = page('<script>var x = "not article text";</script><style>.x{}</style>')
    client = FakeClient([(200, empty_html, {'content-type': 'text/html'}, 'https://example.test/empty')])
    record = B.BodyTextFetcher(client=client).fetch('https://example.test/empty')
    empty_row = B.sidecar_row(record)
    check(
        'empty body',
        B.extract_body(empty_html) == '' and record['status'] == 'empty'
        and record['text'] == '' and record['chars'] == 0
        and empty_row['status'] == 'error' and empty_row['textKind'] == 'none'
        and empty_row['textChars'] == 0,
        f"status={record['status']}",
    )

    # 5. HTML with no <p>: fall back to visible text blocks.
    nop_html = page(
        '<nav>Home News Sport</nav><div class="article-body">'
        '<div>Fire crews worked through the night to contain the blaze.</div>'
        '<div>The blaze destroyed two sheds but no homes were damaged.</div></div>'
    )
    nop_body = B.extract_body(nop_html)
    check(
        'HTML with no <p>',
        'Fire crews worked through the night' in nop_body
        and 'no homes were damaged' in nop_body
        and 'Home News Sport' not in nop_body,
        f'chars={len(nop_body)}',
    )

    # 6. Length cap: first 8000 characters and chars == 8000.
    long_text = 'word ' * 4000  # 20,000 chars
    long_html = page(f'<article><p>{long_text}</p></article>')
    client = FakeClient([(200, long_html, {'content-type': 'text/html'}, 'https://example.test/long')])
    record = B.BodyTextFetcher(client=client, max_chars=B.MAX_CHARS).fetch('https://example.test/long')
    check(
        'length cap',
        len(record['text']) == B.MAX_CHARS and record['chars'] == B.MAX_CHARS and record['status'] == 'ok',
        f"len={len(record['text'])} chars={record['chars']}",
    )

    # 7. Hard cap: one URL job per URL per run, with browser headers.
    client = FakeClient([
        (200, page('<article><p>' + 'Readable article sentence. ' * 5 + '</p></article>'),
         {'content-type': 'text/html'}, 'https://example.test/once'),
        (200, page('<article><p>Second response must not be requested.</p></article>'),
         {'content-type': 'text/html'}, 'https://example.test/once'),
    ])
    fetcher = B.BodyTextFetcher(client=client)
    first = fetcher.fetch('https://example.test/once')
    second = fetcher.fetch('https://example.test/once')
    headers = client.calls[0]['headers'] if client.calls else {}
    check(
        'one request per URL per run and browser headers',
        len(client.calls) == 1 and first['status'] == 'ok' and second['url'] == first['url']
        and 'Mozilla/5.0' in headers.get('User-Agent', '')
        and 'text/html' in headers.get('Accept', '')
        and 'en-AU' in headers.get('Accept-Language', ''),
        f'requests={len(client.calls)}',
    )

    # 8. Never store text for an HTTP error, and retry transient errors at most 2 times.
    client = FakeClient([
        (503, 'temporary', {'content-type': 'text/html'}, 'https://example.test/retry'),
        (503, 'temporary', {'content-type': 'text/html'}, 'https://example.test/retry'),
        (503, 'temporary', {'content-type': 'text/html'}, 'https://example.test/retry'),
        (503, 'extra response must not be used', {'content-type': 'text/html'}, 'https://example.test/retry'),
    ])
    fetcher = B.BodyTextFetcher(client=client, max_retries=B.MAX_RETRIES, sleeper=lambda _s: None)
    record = fetcher.fetch('https://example.test/retry')
    check(
        'max 2 retries and no text on error',
        len(client.calls) == 3 and record['status'] == 'error'
        and record['text'] == '' and record['http_status'] == 503,
        f"requests={len(client.calls)} status={record['status']}",
    )

    # 9. A gallery page with no body text is no_article, not a failed article
    # and never textKind=full with zero characters.
    gallery_url = 'https://www.theguardian.com/news/gallery/2026/dec/30/sample-photos-of-the-day'
    gallery_html = page(
        '<title>Photos of the day</title>'
        '<div class="gallery" data-component="gallery"><div class="gallery-item">'
        '<img src="photo.jpg" alt="A photo"></div></div>'
    )
    client = FakeClient([(200, gallery_html, {'content-type': 'text/html'}, gallery_url)])
    record = B.BodyTextFetcher(client=client).fetch(gallery_url)
    row = B.sidecar_row(record)
    check(
        'gallery page comes back no_article with textKind=none',
        record['status'] == 'no_article' and row['status'] == 'no_article'
        and row['reason'] == 'no_article' and row['textKind'] == 'none'
        and row['text'] == '' and row['textChars'] == 0,
        f"status={row['status']} reason={row['reason']} kind={row['textKind']}",
    )
    check(
        'no zero-text row can carry textKind=full',
        not (row['textChars'] == 0 and row['textKind'] == 'full')
        and not (empty_row['textChars'] == 0 and empty_row['textKind'] == 'full')
        and not (paywall_row['textChars'] == 0 and paywall_row['textKind'] == 'full'),
    )

    if failed:
        print(f'FETCH_BODYTEXT_FAIL {failed}/{total}')
        return 1
    print(f'FETCH_BODYTEXT_PASS {total}/{total}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
