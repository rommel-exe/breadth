#!/usr/bin/env python3
"""Offline test for the stored body-text sidecar writer."""
from __future__ import annotations

import gzip
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))

import bodytext as B  # noqa: E402


def main() -> int:
    records = [
        B.make_record(
            'https://example.test/ok', 'ok', http_status=200,
            fetched_at='2026-12-29T00:00:00Z', chars=5, text='hello',
            outlet='guardian-au', title='An OK story', text_kind='full',
        ),
        B.make_record(
            'https://example.test/blocked', 'blocked_bot', http_status=403,
            fetched_at='2026-12-29T00:00:01Z', error='http_403',
            outlet='smh', title='Blocked title',
        ),
        B.make_record(
            'https://example.test/paywall', 'paywall', http_status=200,
            fetched_at='2026-12-29T00:00:02Z', outlet='afr',
        ),
        B.make_record(
            'https://example.test/empty', 'empty', http_status=200,
            fetched_at='2026-12-29T00:00:03Z', outlet='the-age',
        ),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / '2026-12-29.jsonl.gz'
        rows = B.write_sidecar(records, path)
        with gzip.open(path, 'rt', encoding='utf-8') as handle:
            lines = [json.loads(line) for line in handle if line.strip()]
        by_link = {row['link']: row for row in lines}
        required = {'link', 'outlet', 'status', 'httpStatus', 'fetchedAt', 'title', 'textKind', 'text', 'textChars'}
        checks = [
            ('row count', rows == 4 and len(lines) == 4),
            ('required keys on every row', all(required <= set(row) for row in lines)),
            ('textKind is full, standfirst or none on every row', all(row['textKind'] in ('full', 'standfirst', 'none') for row in lines)),
            ('no zero-text row carries textKind=full', all(row['textChars'] > 0 or row['textKind'] != 'full' for row in lines)),
            ('no-text rows use textKind=none', by_link['https://example.test/blocked']['textKind'] == 'none'
             and by_link['https://example.test/paywall']['textKind'] == 'none'
             and by_link['https://example.test/empty']['textKind'] == 'none'),
            ('ok row keeps title and text', by_link['https://example.test/ok']['status'] == 'ok'
             and by_link['https://example.test/ok']['textKind'] == 'full'
             and by_link['https://example.test/ok']['title'] == 'An OK story'
             and by_link['https://example.test/ok']['text'] == 'hello'
             and by_link['https://example.test/ok']['textChars'] == 5),
            ('blocked row maps to blocked with reason', by_link['https://example.test/blocked']['status'] == 'blocked'
             and by_link['https://example.test/blocked']['reason'] == 'http_403'
             and by_link['https://example.test/blocked']['httpStatus'] == 403
             and by_link['https://example.test/blocked']['text'] == ''),
            ('paywall row has no text', by_link['https://example.test/paywall']['status'] == 'paywall'
             and by_link['https://example.test/paywall']['text'] == ''
             and by_link['https://example.test/paywall']['textChars'] == 0),
            ('empty row maps to error', by_link['https://example.test/empty']['status'] == 'error'
             and by_link['https://example.test/empty']['text'] == ''),
            ('old zero-text full row normalises to none and no_article for a gallery',
             B.normalize_sidecar_row({
                 'link': 'https://www.theguardian.com/news/gallery/2026/dec/30/sample',
                 'status': 'error', 'reason': 'empty', 'textKind': 'full',
                 'text': '', 'textChars': 0, 'title': '',
             })['textKind'] == 'none'
             and B.normalize_sidecar_row({
                 'link': 'https://www.theguardian.com/news/gallery/2026/dec/30/sample',
                 'status': 'error', 'reason': 'empty', 'textKind': 'full',
                 'text': '', 'textChars': 0, 'title': '',
             })['reason'] == 'no_article'
             and B.normalize_sidecar_row({
                 'link': 'https://www.theguardian.com/news/gallery/2026/dec/30/sample',
                 'status': 'error', 'reason': 'empty', 'textKind': 'full',
                 'text': '', 'textChars': 0, 'title': '',
             })['status'] == 'no_article'
             and B.normalize_sidecar_row({
                 'link': 'https://example.test/error', 'status': 'error',
                 'reason': 'http_404', 'textKind': 'full', 'text': '',
                 'textChars': 0, 'title': '',
             })['textKind'] == 'none'
             and B.normalize_sidecar_row({
                 'link': 'https://example.test/error', 'status': 'error',
                 'reason': 'http_404', 'textKind': 'full', 'text': '',
                 'textChars': 0, 'title': '',
             })['status'] == 'error'),
        ]
        failed = 0
        for index, (name, ok) in enumerate(checks, 1):
            if not ok:
                failed += 1
            print(f"CASE {index} {'PASS' if ok else 'FAIL'} | {name}")
        if failed:
            print(f'BODYTEXT_SIDECAR_FAIL {failed}/{len(checks)}')
            return 1
        print(f'BODYTEXT_SIDECAR_PASS {len(checks)}/{len(checks)}')
        return 0


if __name__ == '__main__':
    raise SystemExit(main())
