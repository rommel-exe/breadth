#!/usr/bin/env python3
"""Review 23: diagnose the 68 genuine groups that do not merge."""
from __future__ import annotations
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E
import event2b_review10_checker as C
from snapshot_fixture import load_fixture
import event_2b_audit_score as SCORE
from event2b_review10_verify import diagnosis


def genuine_groups():
    text = ''
    for ref in ('origin/main', 'main'):
        try:
            text = subprocess.check_output(
                ['git', 'show', ref + ':docs/event-2b-independent-audit-r14.md'],
                cwd=ROOT, text=True)
            if text:
                break
        except Exception:
            continue
    if not text:
        path = ROOT / 'docs' / 'event-2b-independent-audit-r14.md'
        if path.exists():
            text = path.read_text(encoding='utf-8')
    same, diff = [], set()
    for m in re.finditer(r'^\|\s*(\d+)\s*\|\s*(same_event|different_event)\s*\|', text, re.M):
        n = int(m.group(1))
        if m.group(2) == 'same_event':
            same.append(n)
        else:
            diff.add(n)
    if not same:
        raise SystemExit('cannot read review 14 audit verdicts')
    # Duplicate rows named in the audit: G83=G28, G85=G70, G86=G52.
    return sorted(n for n in same if n not in (83, 85, 86))


def is_missing(v):
    return v in (None, '', [], {})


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
    card_of = {r['articleLink']: c['id'] for c in cards for r in c['records'] if r.get('articleLink')}
    rec_of = {r['articleLink']: r for c in cards for r in c['records'] if r.get('articleLink')}
    groups = [g for g in eg.values() if len(g['links']) >= 2]
    genuine = set(genuine_groups())
    all_links = {l for g in groups for l in g['links']}
    draws = {}
    for n, g in enumerate(groups, 1):
        if labels.get(n, {}).get('label') != 'news' or n in (11, 14, 24):
            continue
        cids = {card_of.get(l) for l in g['links']}
        merged = len(cids) == 1 and None not in cids
        rl = [rec_of[l] for l in g['links'] if l in rec_of]
        reason = 'merged' if merged else diagnosis(rl)
        if n in genuine and not merged:
            draws[n] = {'group': n, 'reason': reason, 'records': rl,
                        'headlines': sorted({(r.get('title') or '') for r in rl}),
                        'cardIds': sorted(c for c in cids if c)}

    fields = ['subject', 'number', 'place', 'day', 'object', 'outcomes']
    by_reason = {}
    for n in sorted(draws):
        by_reason.setdefault(draws[n]['reason'], []).append(draws[n])

    print(f'snapshot={idx["updated"]} genuine_groups={len(genuine)} unmerged={len(draws)}')
    for reason in sorted(by_reason):
        print(f'\n=== {reason} ({len(by_reason[reason])} groups) ===')
        for row in by_reason[reason]:
            print(f"\nGroup {row['group']} | reason={reason} | cards={','.join(row['cardIds'])}")
            print('  Title | action | subject | number | place | day | object | outcomes | missing')
            for r in row['records']:
                vals = {
                    'subject': r.get('subject'),
                    'number': r.get('number'),
                    'place': r.get('place'),
                    'day': r.get('day'),
                    'object': r.get('object'),
                    'outcomes': r.get('outcomes'),
                }
                missing = [f for f in fields if is_missing(vals[f])]
                print('  {} | {} | {} | {} | {} | {} | {} | {} | {}'.format(
                    (r.get('title') or '').replace('|', '/'),
                    r.get('action'), vals['subject'], vals['number'], vals['place'],
                    vals['day'], vals['object'], vals['outcomes'], ','.join(missing) or 'none'))

    absent = [row for row in draws.values() if row['reason'] == 'field_absent_both']
    rec_counter = Counter()
    group_counter = Counter()
    for row in absent:
        for f in fields:
            if all(is_missing((r.get(f) if f != 'object' else r.get('object'))) for r in row['records']):
                group_counter[f] += 1
        for r in row['records']:
            for f in fields:
                v = r.get(f)
                if is_missing(v):
                    rec_counter[f] += 1
    print(f'\n=== field_absent_both missing-field count ({len(absent)} groups) ===')
    print('by_record_missing:', dict(rec_counter.most_common()))
    print('by_group_all_records_missing:', dict(group_counter.most_common()))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
