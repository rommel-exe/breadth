#!/usr/bin/env python3
"""Offline tests for the collector body-text pipeline.

Covers: resumable sidecar skip, per-run cap, age window skip, dry-run output,
standfirst retention and a failing text step that leaves stored articles intact.
"""
from __future__ import annotations

import gzip
import importlib
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))

import bodytext as B  # noqa: E402
import bodytext_pipeline as P  # noqa: E402

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=timezone.utc)


def article(link: str, outlet: str, published: datetime) -> dict:
    stamp = published.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    return {
        'link': link,
        'outlet': outlet,
        'title': f'Title for {link}',
        'published': stamp,
        'firstSeen': stamp,
    }


class FakeFetcher:
    def __init__(self, standfirst_link: str | None = None):
        self.calls: list[tuple[str, str | None]] = []
        self.standfirst_link = standfirst_link

    def fetch(self, url: str, outlet: str | None = None) -> dict:
        self.calls.append((url, outlet))
        kind = 'standfirst' if url == self.standfirst_link else 'full'
        status = 'paywall' if kind == 'standfirst' else 'ok'
        text = 'Short standfirst sentence.' if kind == 'standfirst' else 'Full article body text for ' + url
        return B.make_record(
            url, status, http_status=200, fetched_at='2026-12-30T12:00:00Z',
            chars=len(text), text=text, outlet=outlet, title='Test title',
            error='standfirst_only' if kind == 'standfirst' else None,
            text_kind=kind,
        )


def sidecar_rows(path: Path) -> list[dict]:
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        return [json.loads(line) for line in handle if line.strip()]


def main() -> int:
    checks: list[tuple[str, bool]] = []

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        sidecar_dir = root / 'docs' / 'data' / 'bodytext'
        report = root / 'docs' / 'review25-bodytext-pipeline.md'
        fresh1 = article('https://www.smh.com.au/national/story-one-20261230-p1.html', 'smh', NOW - timedelta(hours=1))
        fresh2 = article('https://www.theage.com.au/national/story-two-20261230-p1.html', 'the-age', NOW - timedelta(hours=2))

        # 1. Resumable: second run skips links already stored in any sidecar.
        fetcher1 = FakeFetcher(standfirst_link=fresh1['link'])
        first = P.run_pipeline(
            [fresh1, fresh2], now=NOW, sidecar_dir=sidecar_dir, report_path=report,
            fetcher=fetcher1,
        )
        day_file = sidecar_dir / '2026-12-30.jsonl.gz'
        rows = sidecar_rows(day_file)
        by_link = {row['link']: row for row in rows}
        fetcher2 = FakeFetcher()
        second = P.run_pipeline(
            [fresh1, fresh2], now=NOW, sidecar_dir=sidecar_dir, report_path=report,
            fetcher=fetcher2,
        )
        checks.append((
            'resumable: second run fetches nothing already stored',
            first['fetched'] == 2 and len(fetcher1.calls) == 2
            and second['fetched'] == 0 and second['already_done'] == 2
            and len(fetcher2.calls) == 0
            and len(rows) == 2
            and all(row.get('textKind') in ('full', 'standfirst') for row in rows)
            and by_link[fresh1['link']]['status'] == 'paywall'
            and by_link[fresh1['link']]['textKind'] == 'standfirst'
            and by_link[fresh1['link']]['reason'] == 'standfirst_only'
            and bool(by_link[fresh1['link']]['text'])
            and by_link[fresh2['link']]['status'] == 'ok'
            and by_link[fresh2['link']]['textKind'] == 'full',
        ))

        # 2. Per-run cap holds at 120 and the rest drains on a later run.
        cap_dir = root / 'cap' / 'bodytext'
        cap_report = root / 'cap' / 'summary.md'
        cap_articles = [
            article(f'https://www.smh.com.au/national/cap-{i}-20261230-p1.html', 'smh', NOW - timedelta(minutes=i))
            for i in range(125)
        ]
        cap_fetcher = FakeFetcher()
        cap_first = P.run_pipeline(
            cap_articles, now=NOW, sidecar_dir=cap_dir, report_path=cap_report,
            fetcher=cap_fetcher,
        )
        cap_rows_first = sidecar_rows(cap_dir / '2026-12-30.jsonl.gz')
        cap_fetcher2 = FakeFetcher()
        cap_second = P.run_pipeline(
            cap_articles, now=NOW, sidecar_dir=cap_dir, report_path=cap_report,
            fetcher=cap_fetcher2,
        )
        cap_rows_second = sidecar_rows(cap_dir / '2026-12-30.jsonl.gz')
        checks.append((
            'per-run cap holds at 120 and backlog drains next run',
            cap_first['fetched'] == 120 and len(cap_fetcher.calls) == 120
            and cap_first['skipped_cap'] == 5 and len(cap_rows_first) == 120
            and cap_second['fetched'] == 5 and cap_second['already_done'] == 120
            and len(cap_fetcher2.calls) == 5 and len(cap_rows_second) == 125
            and len({row['link'] for row in cap_rows_second}) == 125,
        ))

        # 3. Out-of-window links are skipped by age.
        age_dir = root / 'age' / 'bodytext'
        age_report = root / 'age' / 'summary.md'
        old = article('https://www.thewest.com.au/news/old-story-20261228', 'the-west-australian', NOW - timedelta(hours=49))
        fresh = article('https://www.thewest.com.au/news/fresh-story-20261230', 'the-west-australian', NOW - timedelta(hours=1))
        age_fetcher = FakeFetcher()
        age_summary = P.run_pipeline(
            [old, fresh], now=NOW, sidecar_dir=age_dir, report_path=age_report,
            fetcher=age_fetcher,
        )
        age_rows = sidecar_rows(age_dir / '2026-12-30.jsonl.gz')
        checks.append((
            'out-of-window link is skipped by age',
            age_summary['links_seen'] == 2 and age_summary['fetched'] == 1
            and age_summary['skipped_age'] == 1
            and len(age_fetcher.calls) == 1 and age_fetcher.calls[0][0] == fresh['link']
            and [row['link'] for row in age_rows] == [fresh['link']]
            and B.DEFAULT_MAX_AGE_HOURS == 48,
        ))

        # 4. Dry-run lists links and count but does not fetch or write sidecar.
        dry_dir = root / 'dry' / 'bodytext'
        dry_report = root / 'dry' / 'summary.md'
        dry_fetcher = FakeFetcher()
        dry_summary = P.run_pipeline(
            [old, fresh], now=NOW, dry_run=True, sidecar_dir=dry_dir,
            report_path=dry_report, fetcher=dry_fetcher,
        )
        dry_text = dry_report.read_text(encoding='utf-8')
        checks.append((
            'dry-run lists would-fetch links and writes summary without fetching',
            dry_summary['fetched'] == 0 and dry_summary['would_fetch'] == 1
            and dry_summary['skipped_age'] == 1 and len(dry_fetcher.calls) == 0
            and not (dry_dir / '2026-12-30.jsonl.gz').exists()
            and fresh['link'] in dry_text
            and 'Links seen: 2' in dry_text
            and 'Already done: 0' in dry_text
            and 'Skipped by age: 1' in dry_text
            and '## Per-outlet windows' in dry_text,
        ))

        # 5. A failing text step leaves the stored articles intact and the run
        # still returns success.
        work = root / 'collect-run'
        data_dir = work / 'docs' / 'data'
        data_dir.mkdir(parents=True)
        feeds = [{
            'outlet': 'herald-sun', 'name': 'Herald Sun', 'type': 'direct',
            'url': 'https://example.com/feed.xml', 'domain': 'heraldsun.com.au',
        }]
        (work / 'feeds.json').write_text(json.dumps({'feeds': feeds}), encoding='utf-8')
        import collect as C  # noqa: E402

        old_paths = (C.DATA_PATH, C.HEALTH_PATH, C.RUNS_PATH, C.FEEDS_PATH, C.OUTLETS_PATH)
        old_fetch, old_page, old_sleep, old_broken = C.fetch, C.fetch_page_section, C.time.sleep, C.remove_broken_links
        old_runtime_error = P.run_pipeline
        try:
            C.DATA_PATH = data_dir / 'index.json'
            C.HEALTH_PATH = data_dir / 'health.json'
            C.RUNS_PATH = data_dir / 'runs.json'
            C.FEEDS_PATH = work / 'feeds.json'
            C.OUTLETS_PATH = ROOT / 'docs' / 'data' / 'outlets.json'

            def fake_fetch(url):
                import email.utils
                pub = email.utils.format_datetime(NOW - timedelta(hours=1), usegmt=True)
                items = ''
                for i in range(2):
                    items += (
                        f'<item><title>Fresh story {i}</title>'
                        f'<link>https://www.heraldsun.com.au/news/fresh-{i}/news-story/fresh-{i}</link>'
                        f'<pubDate>{pub}</pubDate>'
                        f'<description>Fresh summary sentence {i}.</description></item>'
                    )
                return f'<rss version="2.0"><channel>{items}</channel></rss>'.encode('utf-8')

            def crashing_pipeline(*args, **kwargs):
                raise RuntimeError('injected body text failure')

            C.fetch = fake_fetch
            C.fetch_page_section = lambda url: ''
            C.time.sleep = lambda seconds: None
            C.remove_broken_links = lambda articles, run_dt: (articles, [])
            P.run_pipeline = crashing_pipeline
            rc = C.main([])
            index = json.loads(C.DATA_PATH.read_text(encoding='utf-8'))
            stored = []
            for shard in index.get('shards', []):
                doc = json.loads((C.DATA_PATH.parent / shard['file']).read_text(encoding='utf-8'))
                stored.extend(doc.get('articles') or [])
            checks.append((
                'failing text step leaves stored articles intact and run green',
                rc == 0 and len(stored) == 2
                and all('Fresh story' in row.get('title', '') for row in stored)
                and index.get('total') == 2,
            ))
        finally:
            P.run_pipeline = old_runtime_error
            C.DATA_PATH, C.HEALTH_PATH, C.RUNS_PATH, C.FEEDS_PATH, C.OUTLETS_PATH = old_paths
            C.fetch, C.fetch_page_section, C.time.sleep, C.remove_broken_links = old_fetch, old_page, old_sleep, old_broken

    failed = 0
    for index, (name, ok) in enumerate(checks, 1):
        if not ok:
            failed += 1
        print(f"CASE {index} {'PASS' if ok else 'FAIL'} | {name}")
    if failed:
        print(f'BODYTEXT_PIPELINE_FAIL {failed}/{len(checks)}')
        return 1
    print(f'BODYTEXT_PIPELINE_PASS {len(checks)}/{len(checks)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
