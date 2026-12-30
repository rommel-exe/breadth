#!/usr/bin/env python3
"""Refetch only non-ok rows in an existing body-text sidecar and merge them.

Reads the gzipped JSONL sidecar, selects rows whose status is not "ok" and
that are not standfirst-only paywall rows, fetches those links again with the
existing fetcher, and writes the merged rows back with the same schema and
order. ok rows are not requested again.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))

import bodytext as B  # noqa: E402


def load_rows(path: Path) -> list[dict]:
    rows: list[dict] = []
    with gzip.open(path, 'rt', encoding='utf-8') as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_rows(rows: list[dict], path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix='.bodytext-', suffix='.gz')
    os.close(fd)
    try:
        with gzip.open(tmp_name, 'wt', encoding='utf-8') as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + '\n')
        os.replace(tmp_name, path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
    return len(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Refetch only non-ok sidecar rows and merge them.')
    parser.add_argument('--sidecar', default=str(B.DEFAULT_OUT_DIR / '2026-12-29.jsonl.gz'))
    parser.add_argument('--max-seconds', type=float, default=520.0)
    parser.add_argument('--max-retries', type=int, default=B.MAX_RETRIES)
    parser.add_argument('--timeout', type=float, default=B.DEFAULT_TIMEOUT)
    args = parser.parse_args(argv)

    path = Path(args.sidecar)
    rows = load_rows(path)
    failed = [
        row for row in rows
        if row.get('status') != 'ok' and row.get('textKind') != 'standfirst'
    ]
    articles = [{'link': row.get('link'), 'outlet': row.get('outlet')} for row in failed]
    fetcher = B.BodyTextFetcher(
        max_seconds=args.max_seconds,
        max_retries=args.max_retries,
        timeout=args.timeout,
    )
    records = fetcher.fetch_articles(articles)
    new_by_link = {str(record.get('url') or ''): record for record in records}
    merged = []
    for row in rows:
        record = new_by_link.get(str(row.get('link') or ''))
        merged.append(B.sidecar_row(record) if record is not None else row)
    total_rows = write_rows(merged, path)

    summary = B.summarize(records)
    print(f'bodytext file={path} rows_in_file={total_rows} refetched={summary["total"]} requests={fetcher.requests}')
    print('status ' + ' '.join(f'{key}={summary["by_status"].get(key, 0)}' for key in B.STATUSES))
    for outlet in sorted(summary['by_outlet']):
        row = summary['by_outlet'][outlet]
        print(
            f'outlet {outlet} total={row["total"]} ok={row["ok"]} '
            f'blocked={row["blocked"]} paywall={row["paywall"]} error={row["error"]}'
        )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
