#!/usr/bin/env python3
"""Offline tests for the Stage 2B full-text field fetcher."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
import full_text as FT


class FakeClock:
    def __init__(self):
        self.t = 1000.0
        self.sleeps = []

    def now(self):
        return self.t

    def sleep(self, seconds):
        self.sleeps.append(round(float(seconds), 6))
        self.t += float(seconds)


class FakeClient:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def get(self, url, headers=None, timeout=15):
        self.calls.append({'url': url, 'headers': dict(headers or {}), 'timeout': timeout})
        for needle, resp in self.routes.items():
            if needle in url:
                if callable(resp):
                    return resp(url)
                return resp
        return FT.Response(404, {}, 'not found', url)

    def requested_hosts(self):
        return {FT._host_of(c['url']) for c in self.calls}

    def requested_urls(self):
        return [c['url'] for c in self.calls]


def article(link, outlet, title='Story title'):
    return {'link': link, 'outlet': outlet, 'title': title, 'summary': 'Summary text.'}


def test_news_corp_domains_never_requested():
    domains = (
        'theaustralian.com.au', 'heraldsun.com.au', 'dailytelegraph.com.au',
        'couriermail.com.au', 'advertiser.com.au', 'themercury.com.au',
    )
    assert set(FT.NEWS_CORP_BLOCKED_DOMAINS) == set(domains)
    client = FakeClient({})
    clock = FakeClock()
    fetcher = FT.FullTextFetcher(client=client, clock=clock.now, sleeper=clock.sleep)
    # Even if the outlet id is one of the five allowed outlets, these domains must be blocked.
    for domain in domains:
        for outlet in ('guardian-au', 'canberra-times', 'the-west-australian', 'the-age', 'smh', None):
            art = article(f'https://www.{domain}/news/story', outlet) if outlet else article(f'https://www.{domain}/news/story', 'unknown')
            rec = fetcher.fetch_article(art)
            assert rec['status'] in ('blocked_domain', 'blocked_outlet'), (domain, outlet, rec['status'])
    assert client.calls == [], f'News Corp domains were requested: {client.requested_urls()}'
    # fetch_many skips them too, including their live outlet ids.
    news_articles = [
        article('https://www.theaustralian.com.au/national/story', 'the-australian'),
        article('https://www.heraldsun.com.au/news/story', 'herald-sun'),
        article('https://www.dailytelegraph.com.au/news/story', 'daily-telegraph'),
        article('https://www.couriermail.com.au/news/story', 'courier-mail'),
        article('https://www.advertiser.com.au/news/story', 'advertiser'),
        article('https://www.themercury.com.au/news/story', 'mercury'),
    ]
    assert fetcher.fetch_many(news_articles) == []
    assert client.calls == []


def test_allowlist_five_outlets_and_browser_user_agent():
    assert set(FT.ALLOWED_OUTLETS) == {
        'guardian-au', 'canberra-times', 'the-west-australian', 'the-age', 'smh',
    }
    for outlet, link in [
        ('guardian-au', 'https://www.theguardian.com/australia-news/2026/dec/29/story'),
        ('canberra-times', 'https://www.canberratimes.com.au/story/123/story'),
        ('the-west-australian', 'https://thewest.com.au/news/story'),
        ('the-age', 'https://www.theage.com.au/national/story-20261229-p1.html'),
        ('smh', 'https://www.smh.com.au/national/story-20261229-p1.html'),
    ]:
        assert FT.domain_allowed(link, outlet), (outlet, link)
        assert FT.domain_allowed(link), (outlet, link)
    assert not FT.domain_allowed('https://example.com/news/story', 'smh')
    client = FakeClient({'robots.txt': FT.Response(404, {}, '', 'robots')})
    clock = FakeClock()
    fetcher = FT.FullTextFetcher(client=client, clock=clock.now, sleeper=clock.sleep)
    rec = fetcher.fetch_article(article('https://www.smh.com.au/national/story', 'smh'))
    assert rec['status'] == 'http_error'
    assert client.calls
    assert 'Mozilla/5.0' in client.calls[0]['headers']['User-Agent']
    assert 'Chrome/' in client.calls[0]['headers']['User-Agent']


def test_rate_limit_one_request_per_second_including_robots():
    page = FT.Response(200, {}, '<html><body><p>Story details</p></body></html>', 'page')
    client = FakeClient({
        'robots.txt': FT.Response(404, {}, '', 'robots'),
        'smh.com.au/national': page,
        'theage.com.au/national': page,
    })
    clock = FakeClock()
    fetcher = FT.FullTextFetcher(client=client, clock=clock.now, sleeper=clock.sleep, min_interval=1.0)
    recs = fetcher.fetch_many([
        article('https://www.smh.com.au/national/a', 'smh'),
        article('https://www.theage.com.au/national/b', 'the-age'),
    ])
    assert all(r['status'] == 'ok' for r in recs)
    times = [r['at'] for r in fetcher.requests]
    assert len(times) == 4, fetcher.requests
    for a, b in zip(times, times[1:]):
        assert b - a >= 1.0 - 1e-6, times
    assert all(s >= 1.0 - 1e-6 for s in clock.sleeps if s > 0), clock.sleeps


def test_robots_disallow_respected():
    robots = FT.Response(200, {}, 'User-agent: *\nDisallow: /private\n', 'robots')
    client = FakeClient({'robots.txt': robots})
    clock = FakeClock()
    fetcher = FT.FullTextFetcher(client=client, clock=clock.now, sleeper=clock.sleep)
    rec = fetcher.fetch_article(article('https://www.canberratimes.com.au/private/story', 'canberra-times'))
    assert rec['status'] == 'robots_disallowed'
    assert len(client.calls) == 1
    assert client.calls[0]['url'].endswith('/robots.txt')
    # robots cache means a second article on the same host does not refetch robots.txt
    rec2 = fetcher.fetch_article(article('https://www.canberratimes.com.au/public/story', 'canberra-times'))
    assert rec2['status'] == 'http_error'
    assert sum(1 for c in client.calls if c['url'].endswith('/robots.txt')) == 1


def test_retry_after_honoured_and_503_retry_once():
    calls = {'n': 0}

    def page(url):
        calls['n'] += 1
        if calls['n'] == 1:
            return FT.Response(503, {'Retry-After': '2'}, 'busy', url)
        return FT.Response(200, {}, '<html><body><p>The fire destroyed 12 homes on 27 December 2026. Damage was $2.5 million, about 40 per cent of the total.</p></body></html>', url)

    client = FakeClient({
        'robots.txt': FT.Response(404, {}, '', 'robots'),
        'smh.com.au/national': page,
    })
    clock = FakeClock()
    fetcher = FT.FullTextFetcher(client=client, clock=clock.now, sleeper=clock.sleep, min_interval=1.0)
    rec = fetcher.fetch_article(article('https://www.smh.com.au/national/story', 'smh'))
    assert rec['status'] == 'ok', rec
    assert 2.0 in clock.sleeps, clock.sleeps
    assert calls['n'] == 2
    kinds = {n['kind'] for n in rec['numbers']}
    assert {'currency', 'percent', 'count'} <= kinds, rec['numbers']
    currency = next(n for n in rec['numbers'] if n['kind'] == 'currency')
    assert currency['value'] == '2500000'
    assert currency['unit'] == 'dollars'
    assert rec['day'] == '2026-12-27'
    assert rec['daySource'] == 'visible'


def test_stop_on_403_and_429_and_cap():
    for status, expected in ((403, 'forbidden_403'), (429, 'rate_limited_429')):
        client = FakeClient({
            'robots.txt': FT.Response(404, {}, '', 'robots'),
            'smh.com.au/national': FT.Response(status, {'Retry-After': '5'}, 'stop', 'page'),
        })
        clock = FakeClock()
        fetcher = FT.FullTextFetcher(client=client, clock=clock.now, sleeper=clock.sleep, max_articles=10)
        recs = fetcher.fetch_many([
            article('https://www.smh.com.au/national/a', 'smh'),
            article('https://www.smh.com.au/national/b', 'smh'),
        ])
        assert recs[0]['status'] == expected, recs
        assert len(recs) == 1, recs
        assert fetcher.stopped_reason == expected
        assert sum(1 for c in client.calls if '/national/' in c['url']) == 1
        if status == 429:
            assert recs[0]['retryAfter'] == 5.0
    # cap respected
    page = FT.Response(200, {}, '<html><body><p>Cap story</p></body></html>', 'page')
    client = FakeClient({'robots.txt': FT.Response(404, {}, '', 'robots'), 'smh.com.au/national': page})
    clock = FakeClock()
    fetcher = FT.FullTextFetcher(client=client, clock=clock.now, sleeper=clock.sleep, max_articles=2)
    rows = [fetcher.fetch_article(article(f'https://www.smh.com.au/national/{i}', 'smh')) for i in range(4)]
    assert [r['status'] for r in rows] == ['ok', 'ok', 'skipped_cap', 'skipped_cap']
    assert sum(1 for c in client.calls if '/national/' in c['url']) == 2


def test_no_body_or_html_is_stored_and_paywall_not_bypassed():
    secret = 'SECRET_BODY_SENTENCE_THAT_MUST_NOT_BE_STORED'
    html = f'''<!doctype html><html><head>
    <script type="application/ld+json">{{"@type":"NewsArticle","datePublished":"2026-12-28T01:02:03Z","isAccessibleForFree":true}}</script>
    </head><body><article><p>{secret}. Police said 3 people were hurt and 5 homes were damaged.</p></article></body></html>'''
    parsed = FT.extract_fields_from_html(html)
    blob = json.dumps(parsed, ensure_ascii=False)
    assert secret not in blob
    assert parsed['day'] == '2026-12-28'
    assert parsed['daySource'] == 'jsonld'
    assert parsed['number']['kind'] == 'count'
    assert set(parsed) == {'paywalled', 'fields', 'numbers', 'number', 'day', 'daySource', 'places'}
    assert isinstance(parsed['places'], list)
    assert not any(k in parsed for k in ('body', 'html', 'articleBody', 'text', 'content'))
    client = FakeClient({
        'robots.txt': FT.Response(404, {}, '', 'robots'),
        'smh.com.au/national': FT.Response(200, {}, html, 'page'),
    })
    clock = FakeClock()
    fetcher = FT.FullTextFetcher(client=client, clock=clock.now, sleeper=clock.sleep)
    rec = fetcher.fetch_article(article('https://www.smh.com.au/national/story', 'smh'))
    assert rec['status'] == 'ok'
    assert secret not in json.dumps(rec)
    assert not any(k in rec for k in ('body', 'html', 'articleBody', 'text', 'content'))
    # Paywall markers stop parsing and do not trigger any alternate fetch.
    paywalled = '<html><body><p>Subscribe to continue reading this story.</p></body></html>'
    client2 = FakeClient({
        'robots.txt': FT.Response(404, {}, '', 'robots'),
        'smh.com.au/national': FT.Response(200, {}, paywalled, 'page'),
    })
    clock2 = FakeClock()
    fetcher2 = FT.FullTextFetcher(client=client2, clock=clock2.now, sleeper=clock2.sleep)
    rec2 = fetcher2.fetch_article(article('https://www.smh.com.au/national/paywalled', 'smh'))
    assert rec2['status'] == 'paywalled'
    assert sum(1 for c in client2.calls if '/national/' in c['url']) == 1
    assert rec2['number'] is None and rec2['day'] is None


if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_') and callable(v)]
    for fn in tests:
        fn()
        print(f'PASS {fn.__name__}')
    print(f'PASS event_2b_fulltext_test ({len(tests)} tests)')
