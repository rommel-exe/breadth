#!/usr/bin/env python3
"""Offline test: backfill is resumable and writes the live sidecar schema."""
from __future__ import annotations

import gzip
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import bodytext as B  # noqa: E402
import bodytext_backfill as BF  # noqa: E402


class FakeFetcher:
    def __init__(self):
        self.calls = []

    def fetch(self, url, outlet=None):
        self.calls.append((url, outlet))
        text = ('Council voted on Tuesday to fund road repairs. ' * 8).strip()
        return B.make_record(url, 'ok', http_status=200, chars=len(text),
                             text=text, outlet=outlet)


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class ClockFetcher(FakeFetcher):
    def __init__(self, clock):
        super().__init__()
        self.clock = clock

    def fetch(self, url, outlet=None):
        self.clock.now += 6.0
        return super().fetch(url, outlet)


def load_rows(path):
    rows = []
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def main():
    links = [
        {'link': 'https://example.test/a', 'outlet': 'smh',
         'title': 'Test A', 'date': '2026-12-27'},
        {'link': 'https://example.test/b', 'outlet': 'guardian-au',
         'title': 'Test B', 'date': '2026-12-27'},
        {'link': 'https://example.test/c', 'outlet': 'the-age',
         'title': 'Test C', 'date': '2026-12-28'},
    ]
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp) / 'bodytext'
        fetcher = FakeFetcher()
        first = BF.run_backfill(links, '2026-12-27', '2026-12-28', out_dir, fetcher,
                                max_fetches=10, max_seconds=60, skip_outlets={})
        assert first['cap']['fetchesAttempted'] == 3, first['cap']
        assert len(fetcher.calls) == 3
        day27 = load_rows(out_dir / '2026-12-27.jsonl.gz')
        day28 = load_rows(out_dir / '2026-12-28.jsonl.gz')
        assert [r['link'] for r in day27] == [
            'https://example.test/a', 'https://example.test/b'], day27
        assert [r['link'] for r in day28] == ['https://example.test/c'], day28
        for row in day27 + day28:
            assert set(row) == {'link', 'outlet', 'status', 'httpStatus', 'title',
                                'text', 'textChars', 'textKind', 'reason'}, row
            assert row['status'] == 'ok' and row['httpStatus'] == 200
            assert row['textKind'] == 'full' and row['reason'] == 'ok'
            assert row['textChars'] == len(row['text']) >= 250

        # Second run over the same days: no duplicate and no refetch.
        fetcher.calls.clear()
        second = BF.run_backfill(links, '2026-12-27', '2026-12-28', out_dir, fetcher,
                                 max_fetches=10, max_seconds=60, skip_outlets={})
        assert fetcher.calls == [], fetcher.calls
        assert second['cap']['fetchesAttempted'] == 0, second['cap']
        assert second['skipped']['alreadyInSidecar'] == 3
        rows27 = load_rows(out_dir / '2026-12-27.jsonl.gz')
        assert len(rows27) == 2 and len({r['link'] for r in rows27}) == 2
        assert len(load_rows(out_dir / '2026-12-28.jsonl.gz')) == 1

        # Cap stops cleanly and leaves links for a later run.
        out2 = Path(tmp) / 'cap'
        fetcher2 = FakeFetcher()
        capped = BF.run_backfill(links, '2026-12-27', '2026-12-28', out2, fetcher2,
                                 max_fetches=1, max_seconds=60, skip_outlets={})
        assert len(fetcher2.calls) == 1, fetcher2.calls
        assert capped['cap']['stoppedReason'] == 'max_fetches', capped['cap']
        assert capped['cap']['fetchesAttempted'] == 1
        assert (out2 / '2026-12-27.jsonl.gz').exists()

        # Time cap stops cleanly before a later fetch and keeps earlier rows.
        out3 = Path(tmp) / 'time'
        clock = FakeClock()
        f3 = ClockFetcher(clock)
        timed = BF.run_backfill(links, '2026-12-27', '2026-12-28', out3, f3,
                                max_fetches=10, max_seconds=10, time_margin=2,
                                clock=clock, skip_outlets={})
        assert timed['cap']['stoppedReason'] == 'max_seconds', timed['cap']
        assert timed['cap']['fetchesAttempted'] == 2, timed['cap']
        assert len(f3.calls) == 2, f3.calls
        assert len(load_rows(out3 / '2026-12-27.jsonl.gz')) == 2

    print('REVIEW25_BODYTEXT_BACKFILL_PASS')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
