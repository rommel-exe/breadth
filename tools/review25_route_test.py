#!/usr/bin/env python3
"""Review 25: test three routes on 5 real News Corp URLs, in this order.

Routes:
1. normal browser-like header set
2. AMP URL form (?amp)
3. toggled www. host (add www. if absent, otherwise bare host)

No cache, no mirror, no headless browser.
"""
from __future__ import annotations

import json
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))

import bodytext as B  # noqa: E402

NEWS_CORP_OUTLETS = (
    'the-australian', 'herald-sun', 'daily-telegraph',
    'courier-mail', 'advertiser', 'mercury',
)


def amp_url(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    query = parts.query
    if 'amp' not in query.split('&'):
        query = (query + '&amp' if query else 'amp')
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))


def www_toggle(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ''
    port = f':{parts.port}' if parts.port else ''
    if host.startswith('www.'):
        new_host = host[4:]
    else:
        new_host = 'www.' + host
    return urllib.parse.urlunsplit((parts.scheme, new_host + port, parts.path, parts.query, parts.fragment))


def main() -> int:
    probe = json.loads((ROOT / 'docs' / 'review25-bodytext-probe-list.json').read_text(encoding='utf-8'))
    selected = []
    seen_outlets = set()
    for article in probe.get('articles', []):
        outlet = article.get('outlet')
        if outlet in NEWS_CORP_OUTLETS and outlet not in seen_outlets:
            seen_outlets.add(outlet)
            selected.append(article)
        if len(selected) == 5:
            break
    fetcher = B.BodyTextFetcher(max_retries=0, max_seconds=180)
    rows = []
    for article in selected:
        base = article['link']
        routes = [
            ('normal', base),
            ('amp', amp_url(base)),
            ('www_toggle', www_toggle(base)),
        ]
        print(f"URL {article.get('outlet')} {base}")
        for name, target in routes:
            record = fetcher.fetch(target, outlet=article.get('outlet'))
            row = {
                'outlet': article.get('outlet'), 'base_url': base, 'route': name,
                'target_url': target, 'status': record.get('status'),
                'http_status': record.get('http_status'), 'chars': record.get('chars', 0),
                'final_url': record.get('final_url'),
            }
            rows.append(row)
            print(f"  {name:10s} http={record.get('http_status')} status={record.get('status')} chars={record.get('chars', 0)} target={target}")
    out = ROOT / 'docs' / 'review25-bodytext-routes.json'
    out.write_text(json.dumps({'routes': rows}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'wrote {out}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
