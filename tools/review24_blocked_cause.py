#!/usr/bin/env python3
"""Review 24: list blocked records in the 68 genuine groups, grouped by cause."""
from __future__ import annotations
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E
from snapshot_fixture import load_fixture
import event_2b_audit_score as SCORE
from review23_recall_diagnose import genuine_groups


def first_sentence(text: str) -> str:
    text = re.sub(r'\s+', ' ', str(text or '').strip())
    if not text:
        return ''
    m = re.match(r'.+?[.!?](?:\s|$)', text)
    return (m.group(0) if m else text).strip()


def blocked_cause(rec: dict) -> str:
    piece = rec.get('pieceType') or 'straight_news'
    if piece in ('live_blog', 'opinion', 'analysis'):
        return 'piece_' + piece
    action = rec.get('action')
    subject = rec.get('subject') or {}
    reason = rec.get('reasonCode') or 'none'
    if not action:
        return 'no_action:' + reason
    if not subject or not subject.get('key'):
        return 'no_subject:' + reason
    if not rec.get('groupable'):
        return 'groupable_false:' + reason
    return 'blocked_unknown:' + reason


def main():
    idx, stories, articles = load_fixture()
    _receipts, cards = E.build_cards(articles)
    audit_rows = SCORE.parse_audit((ROOT / 'docs' / 'event-2a-audit.md').read_text(encoding='utf-8'))
    for row in audit_rows:
        s = next((x for x in stories if x['id'] == row['id']), None)
        row['outletForLink'] = {}
        if s:
            for o in s.get('outlets') or []:
                for a in o.get('articles') or []:
                    if isinstance(a, dict) and a.get('link'):
                        row['outletForLink'][a['link']] = o.get('outlet')
    _t, eg = SCORE.build_audit_truth(audit_rows, stories)
    labels = {int(g['n']): g for g in json.loads((ROOT / 'docs' / 'event-2b-group-labels.json').read_text())['groups']}
    rec_of = {r['articleLink']: r for c in cards for r in c['records'] if r.get('articleLink')}
    groups = [g for g in eg.values() if len(g['links']) >= 2]
    genuine = set(genuine_groups())
    rows = {}
    seen_links = set()
    for n, g in enumerate(groups, 1):
        if labels.get(n, {}).get('label') != 'news' or n in (11, 14, 24):
            continue
        if n not in genuine:
            continue
        for l in g['links']:
            r = rec_of.get(l)
            if not r or l in seen_links:
                continue
            seen_links.add(l)
            if (r.get('groupable') and r.get('action') and (r.get('subject') or {}).get('key')):
                continue
            cause = blocked_cause(r)
            rows.setdefault(cause, []).append((n, r))
    total = sum(len(v) for v in rows.values())
    print(f'snapshot={idx["updated"]} blocked_records={total} causes={len(rows)}')
    print('\n=== CAUSE TABLE ===')
    for cause, items in sorted(rows.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        print(f'{len(items):3d}  {cause}')
    for cause, items in sorted(rows.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        print(f'\n=== {cause} ({len(items)} records) ===')
        for n, r in items:
            subj = r.get('subject') or {}
            print(f"G{n} | {r.get('outlet')} | {r.get('title')}")
            print(f"  summary: {first_sentence(r.get('summary') or '')}")
            print(f"  action={r.get('action')} patternId={r.get('patternId')} subject={subj.get('key')} "
                  f"groupable={r.get('groupable')} reason={r.get('reasonCode')} piece={r.get('pieceType')}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
