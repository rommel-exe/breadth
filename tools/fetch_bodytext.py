#!/usr/bin/env python3
"""Fetch article pages and store readable body text in a gzipped JSONL sidecar.

Examples:
    python tools/fetch_bodytext.py --limit 20
    python tools/fetch_bodytext.py --input docs/review25-bodytext-probe-list.json
    python tools/fetch_bodytext.py --out docs/data/bodytext/2026-12-30.jsonl.gz

Default input is the current collected articles from docs/data. Body text is
stored only in docs/data/bodytext/YYYY-MM-DD.jsonl.gz, never in index.json or
the story shards. One run stops at --max-seconds (default 210 seconds).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))

import bodytext as B  # noqa: E402


def load_articles(input_path: str | None) -> list[dict]:
    if input_path:
        doc = json.loads(Path(input_path).read_text(encoding='utf-8'))
        if isinstance(doc, dict):
            articles = doc.get('articles') or doc.get('records') or []
            if isinstance(articles, dict):
                # Fixture form: {link: {link, outlet, ...}}.
                articles = list(articles.values())
        else:
            articles = doc
        out = []
        for item in articles:
            if isinstance(item, str):
                out.append({'link': item})
            elif isinstance(item, dict):
                out.append({
                    'link': item.get('link') or item.get('url') or '',
                    'outlet': item.get('outlet'),
                    'title': item.get('title'),
                })
        return out
    # Default: live collected articles from the shard index.
    import collect as C  # noqa: E402
    data = C.load_existing()
    return list(data.get('articles') or [])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Fetch article body text into a gzipped JSONL sidecar.')
    parser.add_argument('--input', help='JSON file with articles (or {"articles": [...]}). Default: live shards.')
    parser.add_argument('--limit', type=int, default=None, help='Maximum number of URLs to fetch in this run (default off).')
    parser.add_argument('--out', help='Output .jsonl.gz path. Default: docs/data/bodytext/YYYY-MM-DD.jsonl.gz')
    parser.add_argument('--max-seconds', type=float, default=B.DEFAULT_MAX_SECONDS,
                        help='Wall-clock cap for one run, in seconds (default 210).')
    parser.add_argument('--max-retries', type=int, default=B.MAX_RETRIES,
                        help='Retries per URL for transient failures (default 2, max 2).')
    parser.add_argument('--timeout', type=float, default=B.DEFAULT_TIMEOUT,
                        help='HTTP timeout per request in seconds (default 10).')
    parser.add_argument('--quiet', action='store_true', help='Do not print the per-outlet report.')
    args = parser.parse_args(argv)

    articles = load_articles(args.input)
    out_path = Path(args.out) if args.out else B.default_output_path()
    fetcher = B.BodyTextFetcher(
        max_seconds=args.max_seconds,
        max_retries=args.max_retries,
        timeout=args.timeout,
    )
    records = fetcher.fetch_articles(articles, limit=args.limit)
    rows = B.write_sidecar(records, out_path)
    summary = B.summarize(records)
    print(f'bodytext file={out_path} rows_in_file={rows} fetched={summary["total"]} requests={fetcher.requests}')
    print('status ' + ' '.join(f'{key}={summary["by_status"].get(key, 0)}' for key in B.STATUSES))
    if not args.quiet:
        for outlet in sorted(summary['by_outlet']):
            row = summary['by_outlet'][outlet]
            print(
                f'outlet {outlet} total={row["total"]} ok={row["ok"]} '
                f'blocked={row["blocked"]} paywall={row["paywall"]} error={row["error"]}'
            )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
