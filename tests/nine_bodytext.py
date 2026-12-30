#!/usr/bin/env python3
"""Offline tests for the Nine template body-text extractor."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))

import bodytext as B  # noqa: E402


class FakeClient:
    def __init__(self, status: int, body: str, url: str):
        self.status = status
        self.body = body
        self.url = url
        self.calls = []

    def get(self, url, headers=None, timeout=B.DEFAULT_TIMEOUT):
        self.calls.append(url)
        return B.Response(self.status, {'content-type': 'text/html; charset=utf-8'}, self.body, self.url)


def main() -> int:
    article_html = (ROOT / 'tests' / 'fixtures' / 'nine_article_sample.html').read_text(encoding='utf-8')
    paywall_html = (ROOT / 'tests' / 'fixtures' / 'nine_paywall_sample.html').read_text(encoding='utf-8')
    checks = []

    body = B.extract_nine_body(article_html)
    checks.append((
        'Nine extractor reads server-rendered body inside paywall wrapper',
        'The first paragraph of the Nine article body' in body
        and 'The second paragraph of the Nine article body' in body
        and 'Updated December 28' not in body
        and 'Save You have reached' not in body
        and 'Subscribe to continue' not in body
        and 'All rights reserved' not in body
        and 'Home News Sport' not in body,
    ))

    jsonld_html = (
        '<html><head><script type="application/ld+json">'
        '{"@context":"https://schema.org","@type":"NewsArticle",'
        '"articleBody":"JSON-LD paragraph one has enough text to be read.\\nJSON-LD paragraph two has enough text too."}'
        '</script></head><body><main><p>tiny</p></main></body></html>'
    )
    json_body = B.extract_nine_body(jsonld_html)
    checks.append((
        'Nine extractor reads JSON-LD articleBody when it holds the text',
        'JSON-LD paragraph one' in json_body and 'JSON-LD paragraph two' in json_body,
    ))

    url = 'https://www.smh.com.au/national/sample-nine-article-20261228-p61p2l.html'
    ok_client = FakeClient(200, article_html, url)
    ok_record = B.BodyTextFetcher(client=ok_client).fetch(url)
    checks.append((
        'Nine ok page returns text and title',
        ok_record['status'] == 'ok'
        and 'first paragraph of the Nine article body' in ok_record['text']
        and ok_record['title'] == 'Sample Nine article',
    ))

    paywall_url = 'https://www.theage.com.au/national/sample-nine-paywall-20261228-p61p2l.html'
    paywall_client = FakeClient(200, paywall_html, paywall_url)
    paywall_record = B.BodyTextFetcher(client=paywall_client).fetch(paywall_url)
    paywall_row = B.sidecar_row(paywall_record)
    checks.append((
        'Nine paywall page returns paywall with no text and offered chars',
        paywall_record['status'] == 'paywall'
        and paywall_record['text'] == ''
        and paywall_record['chars'] == 0
        and paywall_record['teaser_chars'] > 0
        and paywall_row['status'] == 'paywall'
        and paywall_row['text'] == ''
        and paywall_row['textChars'] == 0
        and 'teaser_chars=' in paywall_row['reason'],
    ))

    checks.append((
        'Nine host detection covers the metro mastheads',
        B.is_nine_host('www.smh.com.au')
        and B.is_nine_host('www.theage.com.au')
        and B.is_nine_host('www.brisbanetimes.com.au')
        and B.is_nine_host('www.watoday.com.au')
        and not B.is_nine_host('www.thewest.com.au'),
    ))

    failed = 0
    for index, (name, ok) in enumerate(checks, 1):
        if not ok:
            failed += 1
        print(f"CASE {index} {'PASS' if ok else 'FAIL'} | {name}")
    if failed:
        print(f'NINE_BODYTEXT_FAIL {failed}/{len(checks)}')
        return 1
    print(f'NINE_BODYTEXT_PASS {len(checks)}/{len(checks)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
