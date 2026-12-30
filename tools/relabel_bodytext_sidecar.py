#!/usr/bin/env python3
"""Relabel an existing body-text sidecar with textKind and standfirst status.

Does not fetch anything. Rows from Nine mastheads whose stored text is a short
article-intro standfirst (63-187 chars in the 194 snapshot) become
status=paywall, reason=standfirst_only, textKind=standfirst, with the standfirst
text kept. All other rows get textKind=full.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import tempfile
from collections import Counter
from pathlib import Path

NINE_OUTLETS = {'smh', 'the-age'}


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


def is_standfirst_row(row: dict, max_chars: int) -> bool:
    if row.get('textKind') == 'standfirst':
        return True
    text = str(row.get('text') or '')
    if not text:
        return False
    if row.get('outlet') in NINE_OUTLETS and len(text) <= max_chars:
        return True
    return False


def relabel_row(row: dict, max_chars: int) -> dict:
    out = {}
    source = dict(row)
    if is_standfirst_row(row, max_chars):
        source['status'] = 'paywall'
        source['reason'] = 'standfirst_only'
        source['textKind'] = 'standfirst'
    else:
        source['textKind'] = 'full'
    for key in ('link', 'outlet', 'status', 'reason', 'httpStatus', 'fetchedAt', 'title', 'textKind', 'text', 'textChars'):
        out[key] = source.get(key)
    for key, value in source.items():
        if key not in out:
            out[key] = value
    out['textChars'] = len(str(out.get('text') or ''))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Relabel sidecar rows with textKind without fetching.')
    parser.add_argument('--sidecar', default='docs/data/bodytext/2026-12-29.jsonl.gz')
    parser.add_argument('--nine-standfirst-max-chars', type=int, default=400)
    args = parser.parse_args(argv)

    path = Path(args.sidecar)
    rows = load_rows(path)
    relabeled = [relabel_row(row, args.nine_standfirst_max_chars) for row in rows]
    total = write_rows(relabeled, path)

    by_outlet: dict[str, Counter] = {}
    for row in relabeled:
        outlet = str(row.get('outlet') or 'unknown')
        counts = by_outlet.setdefault(outlet, Counter())
        text = str(row.get('text') or '')
        if not text:
            counts['not_read'] += 1
        elif row.get('textKind') == 'standfirst':
            counts['standfirst'] += 1
        else:
            counts['full'] += 1
    print(f'bodytext file={path} rows_in_file={total}')
    for outlet in sorted(by_outlet):
        c = by_outlet[outlet]
        print(
            f'outlet {outlet} full={c["full"]} standfirst={c["standfirst"]} '
            f'not_read={c["not_read"]}'
        )
    print(
        f'total full={sum(c["full"] for c in by_outlet.values())} '
        f'standfirst={sum(c["standfirst"] for c in by_outlet.values())} '
        f'not_read={sum(c["not_read"] for c in by_outlet.values())}'
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
