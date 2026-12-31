#!/usr/bin/env python3
"""Review 25 round 9: non-event detector report on the 163-pair truth."""
from __future__ import annotations

import collections
import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import digest as D  # noqa: E402
import review25_anchor_merge as AM  # noqa: E402

TRUTH = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.json'
OUT_JSON = ROOT / 'docs' / 'review25-non-events.json'
OUT_MD = ROOT / 'docs' / 'review25-non-events.md'
RULES = ('quiz', 'listicle', 'opinion_analysis', 'digest')


def main():
    body_rows = A.read_bodytexts()
    data = pickle.loads(Path('/tmp/anchor_sweep_base.pkl').read_bytes())
    base_cards = data['base_cards']
    docs = AM.build_documents(base_cards, body_rows)
    scored, meta = D.score_documents(docs)
    truth = json.loads(TRUTH.read_text())
    pairs = truth['pairs']

    rule_rows = {}
    for rule in RULES:
        matched = collections.defaultdict(list)
        for p in pairs:
            links = (p['linkA'], p['linkB'])
            flagged_links = []
            for link in links:
                if rule in ((scored.get(link) or {}).get('nonEventRules') or []):
                    flagged_links.append(link)
            if flagged_links:
                matched[p['verdict']].append({
                    'idx': p['idx'],
                    'titleA': p['titleA'],
                    'titleB': p['titleB'],
                    'ruleLinks': flagged_links,
                })
        rule_rows[rule] = {
            'wrongCount': len(matched['wrong']),
            'wrongIdx': sorted(x['idx'] for x in matched['wrong']),
            'sameEventCount': len(matched['same_event']),
            'sameEventIdx': sorted(x['idx'] for x in matched['same_event']),
            'unclearCount': len(matched['unclear']),
            'unclearIdx': sorted(x['idx'] for x in matched['unclear']),
            'wrongPairs': matched['wrong'],
        }

    any_rule_wrong = sorted({x['idx'] for r in rule_rows.values()
                             for x in r['wrongPairs']})
    any_rule_same = sorted({idx for r in rule_rows.values()
                            for idx in r['sameEventIdx']})
    # Per wrong pair, list every rule that removes it and the matching articles.
    per_wrong = []
    for p in pairs:
        if p['verdict'] != 'wrong':
            continue
        rules = []
        for rule in RULES:
            for side, link in (('A', p['linkA']), ('B', p['linkB'])):
                if rule in ((scored.get(link) or {}).get('nonEventRules') or []):
                    rules.append('%s:%s' % (rule, side))
        per_wrong.append({
            'idx': p['idx'],
            'outletA': p['outletA'],
            'outletB': p['outletB'],
            'titleA': p['titleA'],
            'titleB': p['titleB'],
            'rules': sorted(set(rules)),
        })

    doc = {
        'review': 25, 'round': 9,
        'truthSha256': truth.get('sha256'),
        'counts': truth.get('counts'),
        'detector': {
            'digestCount': meta.get('digestCount'),
            'nonEventCount': meta.get('nonEventCount'),
            'totalArticles': meta.get('totalArticles'),
            'rules': list(RULES),
        },
        'perRule': rule_rows,
        'wrongCoveredByAnyRule': len(any_rule_wrong),
        'wrongCoveredIdx': any_rule_wrong,
        'wrongNotCoveredIdx': sorted(
            p['idx'] for p in pairs
            if p['verdict'] == 'wrong' and p['idx'] not in set(any_rule_wrong)),
        'sameEventCoveredByAnyRule': len(any_rule_same),
        'sameEventCoveredIdx': any_rule_same,
        'perWrongPair': per_wrong,
    }
    OUT_JSON.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    lines = [
        '# Review 25 round 9: non-event detector report', '',
        'Truth: `docs/event-2b-anchor-pairs-truth.csv` sha256 '
        '`%s` (119 same_event, 29 wrong, 15 unclear).' % truth.get('sha256'),
        '',
        'Detector flags **%d** of **%d** articles as non-event (%d digests '
        'from the old detector).' % (
            meta.get('nonEventCount'), meta.get('totalArticles'),
            meta.get('digestCount')),
        '',
        '| Rule | Wrong pairs removed (of 29) | Wrong idx | same_event pairs '
        'lost (of 119) | same_event idx | unclear pairs affected |',
        '|---|---:|---|---:|---|---:|']
    for rule in RULES:
        r = rule_rows[rule]
        lines.append(
            f"| {rule} | {r['wrongCount']} | "
            f"{', '.join(str(x) for x in r['wrongIdx']) or '-'} | "
            f"{r['sameEventCount']} | "
            f"{', '.join(str(x) for x in r['sameEventIdx']) or '-'} | "
            f"{r['unclearCount']} |")
    lines += ['', 'Wrong pairs covered by at least one rule: **%d/29**.'
              % len(any_rule_wrong), '',
              'Wrong idx not covered: '
              + (', '.join(str(x) for x in doc['wrongNotCoveredIdx']) or 'none'),
              '', 'Per wrong pair:', '',
              '| idx | rules | title A | title B |', '|---:|---|---|---|']
    for p in per_wrong:
        lines.append(
            f"| {p['idx']} | {', '.join(p['rules']) or '-'} | "
            f"{p['titleA'][:80]} | {p['titleB'][:80]} |")
    OUT_MD.write_text('\n'.join(lines) + '\n')
    print('NON_EVENT_REPORT', json.dumps({
        'nonEventCount': meta.get('nonEventCount'),
        'digestCount': meta.get('digestCount'),
        'perRule': {k: {'wrong': v['wrongCount'],
                        'sameEvent': v['sameEventCount'],
                        'wrongIdx': v['wrongIdx']}
                    for k, v in rule_rows.items()},
        'covered': len(any_rule_wrong),
    }))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
