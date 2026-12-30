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
    ok_empty_record = B.make_record(
        'https://example.test/ok-empty', 'ok', http_status=200,
        fetched_at='2026-12-29T00:00:04Z', chars=0, text='',
        outlet='guardian-au', title='An empty ok story', text_kind='full',
    )
    ok_empty_row = B.sidecar_row(ok_empty_record)
    legacy_ok_empty = B.normalize_sidecar_row({
        'link': 'https://example.test/legacy-ok-empty', 'status': 'ok',
        'reason': '', 'textKind': 'full', 'text': '   ', 'textChars': 0,
        'title': 'Legacy empty ok story',
    })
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
            ('ok with empty text becomes error, never stored as ok',
             ok_empty_record['status'] == 'error' and ok_empty_record['error'] == 'empty'
             and ok_empty_row['status'] == 'error' and ok_empty_row['reason'] == 'empty'
             and ok_empty_row['textKind'] == 'none' and ok_empty_row['textChars'] == 0
             and ok_empty_row['text'] == ''),
            ('legacy ok with empty text normalises to error and none',
             legacy_ok_empty['status'] == 'error' and legacy_ok_empty['reason'] == 'empty'
             and legacy_ok_empty['textKind'] == 'none' and legacy_ok_empty['textChars'] == 0
             and legacy_ok_empty['text'] == ''),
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
        stored_dir = ROOT / 'docs' / 'data' / 'bodytext'
        stored_ok_empty = []
        for stored_path in sorted(stored_dir.glob('*.jsonl.gz')):
            with gzip.open(stored_path, 'rt', encoding='utf-8') as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    row = json.loads(line)
                    if row.get('status') == 'ok' and not str(row.get('text') or '').strip():
                        stored_ok_empty.append((stored_path.name, row.get('link')))
        checks.append((
            'no stored sidecar row claims ok with an empty text body',
            not stored_ok_empty,
        ))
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
