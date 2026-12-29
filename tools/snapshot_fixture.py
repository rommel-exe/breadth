"""Load the one frozen 06:04:36Z audit snapshot fixture offline."""
from __future__ import annotations
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / 'fixtures' / 'event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz'
FULLTEXT_SIDECAR = ROOT / 'fixtures' / 'event_2b_fulltext_2026-12-29T06_04_36Z.json'
EXPECTED_UPDATED = '2026-12-29T07:32:30Z'


def load_fixture(path=None):
    target = Path(FIXTURE if path is None else path)
    with gzip.open(target, 'rt', encoding='utf-8') as handle:
        doc = json.load(handle)
    if 'index' in doc:
        idx = doc['index']
        stories, articles = [], []
        for shard in idx['shards']:
            data = doc['shards'][shard['file']]
            stories.extend(data.get('stories') or [])
            articles.extend(data.get('articles') or [])
    else:
        idx = {'updated': doc.get('updated'), 'shards': []}
        stories, articles = doc.get('stories') or [], doc.get('articles') or []
    if FULLTEXT_SIDECAR.exists():
        rows = (json.loads(FULLTEXT_SIDECAR.read_text(encoding='utf-8')) or {}).get('articles') or {}
        for article in articles:
            if article.get('fullText'):
                continue
            row = rows.get(article.get('link'))
            if isinstance(row, dict):
                article['fullText'] = row
    return idx, stories, articles
