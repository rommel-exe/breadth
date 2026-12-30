#!/usr/bin/env python3
"""Review 25 test: stored feed-summary fallback rows and field recovery."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import bodytext_fields as B  # noqa: E402
import bodytext_recovery as R  # noqa: E402
import feed_summary_fallback as F  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402


def main():
    articles = [
        {
            'link': 'https://example.test/news/geelong-fire',
            'outlet': 'herald-sun',
            'title': 'Geelong warehouse fire',
            'published': '2026-12-29T01:00:00Z',
            'summary': 'Firefighters were called to a warehouse fire in Geelong on 29 December 2026. One person was injured.',
            'summarySource': 'feed',
        },
        {
            'link': 'https://example.test/news/no-summary',
            'outlet': 'herald-sun',
            'title': 'No summary',
            'published': '2026-12-29T02:00:00Z',
            'summary': '',
            'summarySource': 'none',
        },
        {
            'link': 'https://example.test/news/body-text',
            'outlet': 'guardian-au',
            'title': 'Body text item',
            'published': '2026-12-29T03:00:00Z',
            'summary': 'Feed copy for body text item.',
            'summarySource': 'feed',
        },
    ]
    sidecar = {
        'https://example.test/news/body-text': {
            'link': 'https://example.test/news/body-text', 'outlet': 'guardian-au',
            'status': 'ok', 'text': 'Full body text.', 'textKind': 'full',
        },
    }
    rows = F.build_feed_summary_rows(articles, sidecar=sidecar)
    assert 'https://example.test/news/geelong-fire' in rows, rows
    assert 'https://example.test/news/no-summary' not in rows
    assert 'https://example.test/news/body-text' not in rows
    row = rows['https://example.test/news/geelong-fire']
    assert row['sourceField'] == 'summary'
    assert row['textKind'] == 'feed_summary'
    assert row['text'] == articles[0]['summary']
    assert row['textChars'] == len(row['text'])
    assert B.is_weak(row) is False

    only_news = F.build_feed_summary_rows(
        articles, sidecar=sidecar, outlets={'herald-sun'})
    assert set(only_news) == {'https://example.test/news/geelong-fire'}

    # Recovery can fill a field the record lacks from the stored summary row.
    record = {
        'articleLink': row['link'], 'outlet': 'herald-sun',
        'title': row['title'], 'published': row['published'],
        'subject': None, 'action': None, 'place': None, 'day': None,
    }
    new_rec, evidence = R.recover_fields(
        record, row, allow_weak=False)
    assert evidence, 'feed summary should recover at least one field'
    assert new_rec is not record
    assert any(k in evidence for k in ('subject', 'action', 'place', 'day'))
    assert all(ev['sidecar']['textKind'] == 'feed_summary'
               for ev in evidence.values())

    idx, stories, fixture_articles = load_fixture()
    fixture_rows = F.build_feed_summary_rows(fixture_articles, sidecar={})
    assert fixture_rows, 'fixture articles should have stored feed summaries'
    sample = next(iter(fixture_rows.values()))
    assert sample['sourceField'] == 'summary' and sample['text'].strip()
    print('REVIEW25_FEED_SUMMARY_FALLBACK_PASS',
          f'synthetic_rows={len(rows)} fixture_rows={len(fixture_rows)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
