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


def fetch_row(html_body: str, url: str) -> dict:
    record = B.BodyTextFetcher(client=FakeClient(200, html_body, url)).fetch(url)
    return B.sidecar_row(record)


def main() -> int:
    article_html = (ROOT / 'tests' / 'fixtures' / 'nine_article_sample.html').read_text(encoding='utf-8')
    paywall_html = (ROOT / 'tests' / 'fixtures' / 'nine_paywall_sample.html').read_text(encoding='utf-8')
    standfirst_html = (ROOT / 'tests' / 'fixtures' / 'nine_standfirst_sample.html').read_text(encoding='utf-8')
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

    ok_url = 'https://www.smh.com.au/national/sample-nine-article-20261228-p61p2l.html'
    ok_record = B.BodyTextFetcher(client=FakeClient(200, article_html, ok_url)).fetch(ok_url)
    ok_row = B.sidecar_row(ok_record)
    checks.append((
        'Real Nine article comes back full with textKind=full',
        ok_row['status'] == 'ok'
        and ok_row['textKind'] == 'full'
        and 'first paragraph of the Nine article body' in ok_row['text']
        and ok_row['title'] == 'Sample Nine article',
    ))

    paywall_url = 'https://www.theage.com.au/national/sample-nine-paywall-20261228-p61p2l.html'
    paywall_row = fetch_row(paywall_html, paywall_url)
    checks.append((
        'Nine teaser plus subscribe prompt comes back paywall with textKind=standfirst and text kept',
        paywall_row['status'] == 'paywall'
        and paywall_row['textKind'] == 'standfirst'
        and paywall_row['reason'] == 'standfirst_only'
        and 'body was found in a home' in paywall_row['text']
        and paywall_row['textChars'] == len(paywall_row['text'])
        and paywall_row['textChars'] > 0,
    ))

    standfirst_url = 'https://www.smh.com.au/national/sample-nine-standfirst-20261228-p61p2l.html'
    standfirst_row = fetch_row(standfirst_html, standfirst_url)
    checks.append((
        'Standfirst-only page comes back paywall with textKind=standfirst and text kept',
        standfirst_row['status'] == 'paywall'
        and standfirst_row['textKind'] == 'standfirst'
        and standfirst_row['reason'] == 'standfirst_only'
        and 'boat crash on the Murray River' in standfirst_row['text']
        and standfirst_row['textChars'] == len(standfirst_row['text']),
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
