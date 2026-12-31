#!/usr/bin/env python3
"""Rerun the Review 25 hand-read fact truth sample and score the extractor.

The sample is deterministic: every record with full body text in the last two
sidebar days (2026-12-29 and 2026-12-30), deduplicated by link, then 120 records
chosen with random seed 20261230 and sorted by link.  The hand-read truth lives
in docs/review25-fact-truth-sample.json.  This script never changes the sample
labels; it recomputes stored fields with the current extractor and reports the
before/after score per field.
"""
from __future__ import annotations

import collections
import gzip
import io
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))

import event as E  # noqa: E402
import review25_facts as RF  # noqa: E402

SEED = 20261230
SAMPLE_SIZE = 120
FIELDS = ['subject', 'day', 'action', 'place', 'victim_count']


def _git(args):
    return subprocess.run(['git'] + args, cwd=ROOT, capture_output=True)


def load_articles():
    arts = {}
    for p in sorted((ROOT / 'docs' / 'data' / 'stories').glob('*.json')):
        try:
            data = json.loads(p.read_text())
        except Exception:
            continue
        for a in data.get('articles') or []:
            if a.get('link'):
                arts[a['link']] = a
    names = _git(['ls-tree', '-r', '--name-only', 'origin/main', 'docs/data/stories']).stdout.decode().split()
    for f in names:
        if not f.endswith('.json'):
            continue
        r = _git(['show', 'origin/main:' + f])
        if r.returncode:
            continue
        try:
            data = json.loads(r.stdout)
        except Exception:
            continue
        for a in data.get('articles') or []:
            if a.get('link'):
                arts[a['link']] = a
    return arts


def load_full_rows():
    rows = {}
    sources = [
        ('origin/main', '2026-12-30'),
        ('origin/fetch/bodytext', '2026-12-29'),
        ('origin/fetch/bodytext', '2026-12-30'),
        ('fetch/bodytext', '2026-12-29'),
        ('fetch/bodytext', '2026-12-30'),
    ]
    for ref, day in sources:
        r = _git(['show', f'{ref}:docs/data/bodytext/{day}.jsonl.gz'])
        if r.returncode:
            p = ROOT / 'docs' / 'data' / 'bodytext' / f'{day}.jsonl.gz'
            if p.exists():
                raw = p.read_bytes()
            else:
                continue
        else:
            raw = r.stdout
        with gzip.open(io.BytesIO(raw), 'rt', encoding='utf-8') as fh:
            for line in fh:
                if not line.strip():
                    continue
                row = json.loads(line)
                link = row.get('link')
                if not link:
                    continue
                score = (row.get('status') == 'ok' and row.get('textKind') == 'full', len(row.get('text') or ''), ref)
                if link not in rows or score > rows[link][0]:
                    rows[link] = (score, row, ref, day)
    return rows


def build_pool(expected_links):
    """Load the frozen sample links from the current body-text pool.

    The truth sample is fixed (seed 20261230, 120 links).  The live pool grows
    as the collector runs, so select the sample links by link instead of
    requiring the old 529-record pool size.
    """
    arts = load_articles()
    rows = load_full_rows()
    full = {}
    for link, (score, row, ref, day) in sorted(rows.items()):
        if (row.get('status') == 'ok' and row.get('textKind') == 'full'
                and (row.get('text') or '').strip() and link in arts):
            full[link] = (link, row, arts[link], ref, day)
    missing = sorted(set(expected_links) - set(full))
    if missing:
        raise SystemExit(f'missing {len(missing)} hand-read sample links from current pool: {missing[:3]}')
    sample = [full[link] for link in sorted(expected_links)]
    return sample, len(full)


def current_fields(article, row, actions, aliases):
    return RF.record_fields(article, row, actions, aliases)


def norm_value(field, value):
    return RF.norm_value(field, value)


def score(truth, getter):
    stats = {f: {'stated': 0, 'exact': 0, 'wrong': 0, 'extra': 0, 'blank': 0} for f in FIELDS}
    examples = {f: [] for f in FIELDS}
    for i in range(1, SAMPLE_SIZE + 1):
        for f in FIELDS:
            stored = norm_value(f, getter(i, f))
            correct = norm_value(f, truth[i][f])
            if correct is not None:
                stats[f]['stated'] += 1
            if stored == correct:
                stats[f]['exact'] += 1
            elif stored is not None and correct is None:
                stats[f]['extra'] += 1
                examples[f].append({'record_id': i, 'kind': 'extra', 'stored': stored, 'correct': 'none'})
            elif stored is None and correct is not None:
                stats[f]['blank'] += 1
                examples[f].append({'record_id': i, 'kind': 'blank', 'stored': 'none', 'correct': correct})
            else:
                stats[f]['wrong'] += 1
                examples[f].append({'record_id': i, 'kind': 'wrong', 'stored': stored, 'correct': correct})
    return stats, examples


def main():
    doc = json.loads((ROOT / 'docs' / 'review25-fact-truth-sample.json').read_text())
    truth = collections.defaultdict(dict)
    before = collections.defaultdict(dict)
    link_to_id = {}
    for row in doc['rows']:
        truth[row['record_id']][row['field']] = row['correct']
        before[row['record_id']][row['field']] = row['stored']
        link_to_id[row['link']] = row['record_id']
    sample, pool_current = build_pool(link_to_id.keys())
    # Verify the rerun selects the exact same records as the hand-read sample.
    sample_links = {x[0] for x in sample}
    truth_links = {r['link'] for r in doc['rows']}
    if sample_links != truth_links:
        raise SystemExit('rerun sample does not match the hand-read sample links')
    actions = E.load_actions()
    aliases = E.load_aliases()
    after = {}
    for link, row, art, ref, day in sample:
        after[link_to_id[link]] = current_fields(art, row, actions, aliases)
    bstats, bex = score(truth, lambda i, f: before[i][f])
    astats, aex = score(truth, lambda i, f: after[i][f])
    out = {
        'sample': 'docs/review25-fact-truth-sample.json',
        'seed': SEED,
        'sample_size': SAMPLE_SIZE,
        'pool_size_at_sample': 529,
        'pool_size_current': pool_current,
        'definition': {
            'exact': 'stored value equals the hand-labelled body truth',
            'wrong': 'body states a value and stored is a different non-blank value',
            'extra': 'body states none and stored is non-blank',
            'blank': 'body states a value and stored is blank (missed fact)',
        },
        'before': bstats,
        'after': astats,
        'after_examples': aex,
    }
    (ROOT / 'docs' / 'review25-fact-truth-score.json').write_text(
        json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    for f in FIELDS:
        b, a = bstats[f], astats[f]
        print(f"{f:12s} before exact={b['exact']:3d} wrong={b['wrong']:2d} extra={b['extra']:2d} blank={b['blank']:2d} | "
              f"after exact={a['exact']:3d} wrong={a['wrong']:2d} extra={a['extra']:2d} blank={a['blank']:2d}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
