#!/usr/bin/env python3
"""Score the fixed review-7 411-pair audit on the one combined fixture."""
from __future__ import annotations
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E
from snapshot_fixture import load_fixture


def main():
    idx, stories, articles = load_fixture()
    art_by = {a.get('link'): a for a in articles}
    truth = json.loads((ROOT / 'docs' / 'event-2b-audit-411-truth.json').read_text(encoding='utf-8'))
    pairs = truth['pairs']
    missing = [p['row'] for p in pairs if p['linkA'] not in art_by or p['linkB'] not in art_by]
    if missing:
        raise SystemExit(f'missing fixture links for rows: {missing[:10]}')
    recs, cards = E.build_cards(articles)
    card_of = {}
    rec_of = {}
    for c in cards:
        for r in c['records']:
            link = r.get('articleLink')
            if link:
                card_of[link] = c['id']
                rec_of[link] = r
    detail = []
    counts = collections.Counter()
    reasons = collections.Counter()
    for p in pairs:
        a, b = p['linkA'], p['linkB']
        merged = a in card_of and b in card_of and card_of[a] == card_of[b]
        truth_ok = p['verdict'] == 'correct'
        if merged and truth_ok:
            outcome = 'correct_merge'
        elif merged and not truth_ok:
            outcome = 'wrong_merge'
        elif not merged and truth_ok:
            outcome = 'blocked_correct'
        else:
            outcome = 'blocked_wrong'
        counts[outcome] += 1
        proof = E.pair_identity_proof(rec_of.get(a) or {}, rec_of.get(b) or {}) if a in rec_of and b in rec_of else {}
        reason = proof.get('reason') or proof.get('route') or 'missing_record'
        if not merged:
            reasons[reason] += 1
        detail.append({
            'row': p['row'], 'verdict': p['verdict'], 'outcome': outcome,
            'merged': merged, 'linkA': a, 'linkB': b,
            'titleA': p.get('titleA'), 'titleB': p.get('titleB'),
            'outletA': p.get('outletA'), 'outletB': p.get('outletB'),
            'cardA': card_of.get(a), 'cardB': card_of.get(b),
            'reason': reason,
            'pieceA': (rec_of.get(a) or {}).get('pieceType'),
            'pieceB': (rec_of.get(b) or {}).get('pieceType'),
        })
    merged_total = counts['correct_merge'] + counts['wrong_merge']
    precision = round(counts['correct_merge'] / merged_total, 4) if merged_total else 0.0
    out = {
        'snapshot': idx.get('updated'),
        'fixture': 'fixtures/event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz',
        'pairTotal': len(pairs),
        'fixedAuditRows': len(pairs),
        'correctMerges': counts['correct_merge'],
        'wrongMerges': counts['wrong_merge'],
        'blockedCorrect': counts['blocked_correct'],
        'blockedWrong': counts['blocked_wrong'],
        'mergedTotal': merged_total,
        'pairPrecision': precision,
        'outcomes': dict(counts),
        'blockedReasons': dict(reasons.most_common()),
        'rowsDetail': detail,
    }
    (ROOT / 'docs' / 'event-2b-audit-411-scored.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    wrong = [r for r in detail if r['outcome'] == 'wrong_merge']
    (ROOT / 'docs' / 'event-2b-wrong-pairs.json').write_text(json.dumps({
        'snapshot': idx.get('updated'),
        'engine': 'event2b-review8',
        'pairPrecision': precision,
        'pairTrue': counts['correct_merge'],
        'pairFalse': counts['wrong_merge'],
        'pairTotal': merged_total,
        'fixedAuditRows': len(pairs),
        'wrongPairs': wrong,
    }, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in out.items() if k != 'rowsDetail'}, indent=1))


if __name__ == '__main__':
    main()
