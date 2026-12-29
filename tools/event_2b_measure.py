#!/usr/bin/env python3
"""Measure the Stage 2B event engine on live data.

Reads collector/actions.json, collector/subject_aliases.json, tests/event_2a_labelled.json
and tests/event_2b_merge_sample.json. Fetches the newest live snapshot unless a local
snapshot directory is given. Writes docs/event-2b-report.json and .md.

The old engine stays active in production. This script only measures the new engine.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
import event as E

LIVE_URL = 'https://rommel-exe.github.io/breadth/data/'
GENERIC_KEYS = {'none', 'other', 'unknown'}


def load_live(cache_dir, fetch=False):
    cache = Path(cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    idx_path = cache / 'index.json'
    if fetch or not idx_path.exists():
        urllib.request.urlretrieve(LIVE_URL + 'index.json', idx_path)
    idx = json.load(open(idx_path, encoding='utf-8'))
    shard_dir = cache / 'shards'
    shard_dir.mkdir(parents=True, exist_ok=True)

    def get(s):
        p = shard_dir / s['file'].replace('/', '__')
        if fetch or not p.exists():
            urllib.request.urlretrieve(LIVE_URL + s['file'], p)
        return p

    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        list(ex.map(get, idx['shards']))
    stories, articles = [], []
    for s in idx['shards']:
        d = json.load(open(shard_dir / s['file'].replace('/', '__'), encoding='utf-8'))
        stories.extend(d.get('stories') or [])
        articles.extend(d.get('articles') or [])
    return idx, stories, articles


def is_bad_key(rec_or_pair, subject_type=None, key=None):
    if isinstance(rec_or_pair, dict) and 'subject' in rec_or_pair:
        subj = rec_or_pair.get('subject') or {}
        key = subj.get('key') or ''
        subject_type = subj.get('type') or ''
    return (not key or key in GENERIC_KEYS or key in E.GENERIC_SUBJECTS
            or key in E.TEMPORAL_NON_ENTITIES or subject_type not in E.SUBJECT_TYPES)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default='')
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--write-report', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if args.data_dir:
        cache_dir = args.data_dir
    else:
        cache_dir = '/tmp/live2' if Path('/tmp/live2/index.json').exists() else '/tmp/live_2b'
    idx, stories, articles = load_live(cache_dir, args.fetch)
    records, cards = E.build_cards(articles)
    summary = E.summarise(records, cards)

    # Hand-read proposed merges.
    merge_data = json.load(open(ROOT / 'tests' / 'event_2b_merge_sample.json', encoding='utf-8'))
    merge_pairs = merge_data['pairs']
    hand_by_action = collections.defaultdict(lambda: {'pairs': 0, 'correct': 0, 'wrong': []})
    bad_key_pairs = []
    for p in merge_pairs:
        action = p.get('action') or 'none'
        h = hand_by_action[action]
        h['pairs'] += 1
        if p.get('label') == 'correct':
            h['correct'] += 1
        else:
            h['wrong'].append(p['pairId'])
        if is_bad_key(None, p.get('subjectType'), p.get('subjectKey')) or p.get('emptyOrGenericKey'):
            bad_key_pairs.append(p['pairId'])
    hand_total = len(merge_pairs)
    hand_correct = sum(1 for p in merge_pairs if p.get('label') == 'correct')
    hand_precision = round(hand_correct / max(1, hand_total), 4)

    # Recall per action against the 2A hand labels (same-event groups).
    lab = json.load(open(ROOT / 'tests' / 'event_2a_labelled.json', encoding='utf-8'))
    art_by_link = {a['link']: a for a in articles}
    link_to_card = {}
    for c in cards:
        for r in c['records']:
            link_to_card[r.get('articleLink')] = c['id']
    recall_by_action = collections.defaultdict(lambda: {'groups': 0, 'articlePairs': 0, 'recalledPairs': 0, 'recoveredGroups': 0, 'groupsWithRecords': 0})
    for g in lab.get('groups') or []:
        action = g.get('action') or 'none'
        if action in ('none', 'other'):
            continue
        links = [l for l in g.get('articleLinks') or [] if l in art_by_link]
        if len(links) < 2:
            continue
        rstat = recall_by_action[action]
        rstat['groups'] += 1
        with_records = [l for l in links if l in link_to_card]
        if with_records:
            rstat['groupsWithRecords'] += 1
        # Count true within-group article pairs, across distinct outlets when possible.
        pairs = []
        for i, a in enumerate(links):
            for b in links[i + 1:]:
                oa = art_by_link.get(a, {}).get('outlet')
                ob = art_by_link.get(b, {}).get('outlet')
                if oa and ob and oa == ob:
                    continue
                pairs.append((a, b))
        if not pairs:
            for i, a in enumerate(links):
                for b in links[i + 1:]:
                    pairs.append((a, b))
        recalled = 0
        for a, b in pairs:
            if a in link_to_card and b in link_to_card and link_to_card[a] == link_to_card[b]:
                recalled += 1
        rstat['articlePairs'] += len(pairs)
        rstat['recalledPairs'] += recalled
        if recalled:
            rstat['recoveredGroups'] += 1

    # Coverage and reason breakdown per action.
    rec_by_action = collections.defaultdict(list)
    for r in records:
        rec_by_action[r.get('action') or 'none'].append(r)
    cards_by_action = collections.defaultdict(list)
    for c in cards:
        cards_by_action[c.get('action') or 'none'].append(c)
    per_action = {}
    for a in E.load_actions():
        aid = a['id']
        rs = rec_by_action.get(aid, [])
        cs = cards_by_action.get(aid, [])
        full = sum(1 for r in rs if r.get('subject') and r.get('action'))
        groupable = sum(1 for r in rs if r.get('groupable'))
        multi = [c for c in cs if len(c.get('outlets') or []) >= 2]
        h = hand_by_action.get(aid, {'pairs': 0, 'correct': 0, 'wrong': []})
        rstat = recall_by_action.get(aid, {'groups': 0, 'articlePairs': 0, 'recalledPairs': 0, 'recoveredGroups': 0, 'groupsWithRecords': 0})
        per_action[aid] = {
            'cueArticles': sum(v for k, v in collections.Counter(r.get('reasonCode') or 'ok' for r in rs).items()),
            'fullRecords': full,
            'groupableRecords': groupable,
            'singleOutletCards': sum(1 for c in cs if len(c.get('outlets') or []) < 2),
            'multiOutletCards': len(multi),
            'agreedFactCards': sum(1 for c in multi if c.get('agreedFacts')),
            'twoFactCards': sum(1 for c in multi if len(c.get('agreedFacts') or []) >= 2),
            'handReadPairs': h['pairs'],
            'handReadCorrect': h['correct'],
            'handReadPrecision': round(h['correct'] / h['pairs'], 4) if h['pairs'] else None,
            'handReadWrongPairIds': h['wrong'],
            'labelledGroups': rstat['groups'],
            'labelledArticlePairs': rstat['articlePairs'],
            'labelledRecalledPairs': rstat['recalledPairs'],
            'labelledRecall': round(rstat['recalledPairs'] / rstat['articlePairs'], 4) if rstat['articlePairs'] else None,
            'labelledRecoveredGroups': rstat['recoveredGroups'],
            'recordReasonCounts': dict(collections.Counter(r.get('reasonCode') or 'ok' for r in rs)),
        }

    # Actions the patterns cannot carry well: no multi-outlet merges or very low full records.
    cannot_carry = []
    for aid, s in per_action.items():
        reasons = s['recordReasonCounts']
        main_reason = max(reasons, key=reasons.get) if reasons else 'no_cue'
        if s['fullRecords'] == 0:
            cannot_carry.append({'action': aid, 'why': f"no full record; main reason {main_reason}"})
        elif s['multiOutletCards'] == 0:
            cannot_carry.append({'action': aid, 'why': f"no multi-outlet merge; {s['fullRecords']} full records, main reason {main_reason}"})

    own_2a = {}
    ceiling_path = ROOT / 'docs' / 'event-2a-ceiling.json'
    if ceiling_path.exists():
        c2 = json.load(open(ceiling_path, encoding='utf-8'))
        own_2a = {
            'source': 'docs/event-2a-ceiling.json',
            'liveUpdated': c2.get('liveUpdated'),
            'groupingScore': c2.get('groupingScore'),
        }
    audit_path = ROOT / 'docs' / 'event-2a-audit.md'
    audit = {
        'path': 'docs/event-2a-audit.md',
        'present': audit_path.exists(),
        'status': 'present' if audit_path.exists() else 'blocked_missing',
        'detail': ('read-only audit sheet present; reconciliation still needs hand read of disagreements'
                   if audit_path.exists() else
                   'docs/event-2a-audit.md was not on origin/main (HTTP 404) at measurement time; '
                   'the independent 120-story audit sheet could not be read or reconciled in this run'),
    }
    result = {
        'engine': 'event2b',
        'engineFlagEnv': 'BREADTH_EVENT_ENGINE',
        'engineFlagDefault': 'legacy (old engine; live site unchanged)',
        'liveUpdated': idx.get('updated'),
        'liveStoryCount': len(stories),
        'liveArticleCount': len(articles),
        'summary': summary,
        'coverage': {
            'fullRecords': summary['fullRecords'],
            'fullRecordRate': summary['fullRecordRate'],
            'fullRecordRateWithoutBroadSingle': round(
                (summary['fullRecords'] - summary['recordReasonCounts'].get('broad_place_single', 0)) / max(1, len(records)), 4),
            'groupableRecords': summary['groupableRecords'],
            'groupableRecordRate': round(summary['groupableRecords'] / max(1, len(records)), 4),
            'recordReasonCounts': summary['recordReasonCounts'],
            'cardReasonCounts': summary['cardReasonCounts'],
        },
        'cards': {
            'total': summary['cards'],
            'multiOutlet': summary['cardsWithTwoOutlets'],
            'withChip': summary['cardsWithChip'],
            'withOneAgreedFact': summary['cardsWithOneFact'],
            'withTwoAgreedFacts': summary['cardsWithTwoFacts'],
        },
        'mergeHandRead': {
            'source': 'tests/event_2b_merge_sample.json',
            'method': merge_data.get('method'),
            'pairs': hand_total,
            'correct': hand_correct,
            'wrong': hand_total - hand_correct,
            'precision': hand_precision,
            'emptyOrGenericKeyMerges': len(bad_key_pairs),
            'emptyOrGenericKeyPairIds': bad_key_pairs,
        },
        'perAction': per_action,
        'actionsCannotCarry': cannot_carry,
        'twoA': {
            'own': own_2a,
            'audit': audit,
        },
    }
    if args.write_report:
        open(ROOT / 'docs' / 'event-2b-report.json', 'w', encoding='utf-8').write(json.dumps(result, indent=1, ensure_ascii=False) + '\n')
        lines = [
            '# Stage 2B event engine report',
            '',
            'Status: new engine built beside the old engine. `BREADTH_EVENT_ENGINE` defaults to `legacy`, so the live site still uses the old engine. No flag was flipped, no new card was deployed and no old rule was deleted. Stage 2 is not done.',
            '',
            f"Live snapshot: `{idx.get('updated')}`, {len(stories)} stories, {len(articles)} articles.",
            '',
            '## Coverage of full records (subject and action)',
            '',
            f"- Full records: {summary['fullRecords']} / {len(records)} = {summary['fullRecordRate'] * 100:.2f}% (target 40%).",
            f"- Without the 46 broad-place single records: {(summary['fullRecords'] - summary['recordReasonCounts'].get('broad_place_single', 0)) / max(1, len(records)) * 100:.2f}%.",
            f"- Groupable records for merging: {summary['groupableRecords']} / {len(records)} = {summary['groupableRecords'] / max(1, len(records)) * 100:.2f}% (conservative; requires a verbatim proof sentence and a non-ambiguous key).",
            f"- Cards: {summary['cards']} total, {summary['cardsWithTwoOutlets']} multi-outlet, {summary['cardsWithChip']} with chip, {summary['cardsWithOneFact']} with one agreed fact, {summary['cardsWithTwoFacts']} with two agreed facts.",
            '',
            'Reason codes on records:',
            '',
        ]
        for k, v in sorted(summary['recordReasonCounts'].items(), key=lambda kv: -kv[1]):
            lines.append(f'- `{k}`: {v}')
        lines += ['', 'Reason codes on cards:', '']
        for k, v in sorted(summary['cardReasonCounts'].items(), key=lambda kv: -kv[1]):
            lines.append(f'- `{k}`: {v}')
        lines += [
            '',
            '## Hand-read proposed merges (100 pairs)',
            '',
            f"- Sample: {hand_total} pairs from {merge_data.get('summary', {}).get('pairs', hand_total)} proposed cross-outlet pairs; read both stored titles and summaries.",
            f"- Correct: {hand_correct} / {hand_total} = {hand_precision * 100:.1f}% (target 95%).",
            f"- Merges on empty or generic keys: {len(bad_key_pairs)} (target 0).",
            '',
            '| Action | Hand-read pairs | Correct | Precision | 2A labelled pairs | Recalled | Recall |',
            '|---|---:|---:|---:|---:|---:|---:|',
        ]
        for aid in sorted(per_action):
            s = per_action[aid]
            if not s['handReadPairs'] and not s['labelledArticlePairs'] and not s['fullRecords']:
                continue
            prec = f"{s['handReadPrecision'] * 100:.1f}%" if s['handReadPrecision'] is not None else '—'
            rec = f"{s['labelledRecall'] * 100:.1f}%" if s['labelledRecall'] is not None else '—'
            lines.append(f"| {aid} | {s['handReadPairs']} | {s['handReadCorrect']} | {prec} | {s['labelledArticlePairs']} | {s['labelledRecalledPairs']} | {rec} |")
        lines += [
            '',
            '## Actions the patterns cannot carry (no multi-outlet merge or no full record)',
            '',
        ]
        if cannot_carry:
            for x in cannot_carry:
                lines.append(f"- `{x['action']}`: {x['why']}")
        else:
            lines.append('- None.')
        lines += [
            '',
            '## 2A label sets side by side',
            '',
            f"- Own 2A labels (`tests/event_2a_labelled.json`): live {own_2a.get('liveUpdated')}; group recall {own_2a.get('groupingScore', {}).get('recallGroups')}; pair precision {own_2a.get('groupingScore', {}).get('precisionPairs')}.",
            "- Independent audit (`docs/event-2a-audit.md`): " + ('present; disagreement reconciliation pending.' if audit_path.exists() else 'BLOCKED: file not present on origin/main (HTTP 404) when this run was measured, so its 120-story sheet could not be read or reconciled. The audit figures reported by the user (11/80 multi-outlet cards with a wrong-event article; 14/120 stories with a same-event counterpart in another card) are noted but cannot be turned into per-story disagreements without the sheet.'),
            '',
            '## Still blocking 2C',
            '',
            '- Flag not flipped; live cards still come from the old engine.',
            '- Groupable full-record rate is conservative (proof sentence + unambiguous key needed).',
            '- Actions with weak pattern reach are listed above.',
            '- Audit reconciliation is blocked until `docs/event-2a-audit.md` is in the repo.',
        ]
        open(ROOT / 'docs' / 'event-2b-report.md', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

    print(json.dumps({
        'liveUpdated': result['liveUpdated'],
        'fullRecords': summary['fullRecords'], 'fullRecordRate': summary['fullRecordRate'],
        'fullRecordRateWithoutBroadSingle': result['coverage']['fullRecordRateWithoutBroadSingle'],
        'groupableRecords': summary['groupableRecords'],
        'cards': result['cards'],
        'mergeHandRead': result['mergeHandRead'],
        'perAction': {k: {kk: vv for kk, vv in v.items() if kk in ('handReadPairs', 'handReadCorrect', 'handReadPrecision', 'labelledRecall')} for k, v in per_action.items() if v['fullRecords'] or v['handReadPairs']},
        'actionsCannotCarry': cannot_carry,
        'audit': audit,
    }, indent=1, ensure_ascii=False))

    if args.check:
        failures = []
        if summary['fullRecordRate'] < 0.40:
            failures.append(f"full record rate {summary['fullRecordRate']} < 0.40")
        if hand_precision < 0.95:
            failures.append(f"merge hand-read precision {hand_precision} < 0.95")
        if bad_key_pairs:
            failures.append(f"empty/generic key merges: {bad_key_pairs}")
        if failures:
            print('CHECK FAILED: ' + '; '.join(failures), file=sys.stderr)
            return 1
        print('CHECK PASSED: coverage >= 40%, hand-read merge precision >= 95%, zero empty/generic key merges')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
