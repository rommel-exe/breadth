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


def legacy_metrics(stories, idx):
    """Card-level output of the live (old-engine) data on the same snapshot."""
    def distinct_outlets(story):
        return {str(o.get('outlet') or o.get('outletName') or '') for o in (story.get('outlets') or []) if isinstance(o, dict)}

    multi = [s for s in stories if len(distinct_outlets(s)) >= 2]
    with_fact = [s for s in stories if len(s.get('agreements') or []) >= 1]
    with_two = [s for s in stories if len(s.get('agreements') or []) >= 2]
    return {
        'cards': len(stories),
        'cardsWithTwoOutlets': len(multi),
        'cardsWithOneAgreedFact': len(with_fact),
        'cardsWithTwoAgreedFacts': len(with_two),
        'articlesOnTwoOutletCards': sum(len(s.get('articleLinks') or []) for s in multi),
        'cleanMultiOutletCards': (idx.get('quality') or {}).get('cleanMultiOutletCards'),
        'cleanMultiOutletStories': (idx.get('quality') or {}).get('genuineMultiOutletStories'),
    }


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
    legacy = legacy_metrics(stories, idx)
    new_cards = {
        'cards': len(cards),
        'cardsWithTwoOutlets': summary['cardsWithTwoOutlets'],
        'cardsWithOneAgreedFact': summary['cardsWithOneFact'],
        'cardsWithTwoAgreedFacts': summary['cardsWithTwoFacts'],
        'articlesOnTwoOutletCards': summary['articlesOnTwoOutletCards'],
    }
    card_table = {'legacy': legacy, 'event2b': new_cards}
    worse_on_fact = new_cards['cardsWithOneAgreedFact'] < legacy['cardsWithOneAgreedFact']
    worse = {
        'cardsWithOneAgreedFact': worse_on_fact,
        'cardsWithTwoAgreedFacts': new_cards['cardsWithTwoAgreedFacts'] < legacy['cardsWithTwoAgreedFacts'],
        'cardsWithTwoOutlets': new_cards['cardsWithTwoOutlets'] < legacy['cardsWithTwoOutlets'],
        'articlesOnTwoOutletCards': new_cards['articlesOnTwoOutletCards'] < legacy['articlesOnTwoOutletCards'],
    }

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
        'detail': ('read-only audit sheet present; reconciled per story in docs/event-2a-reconciliation.md; 9 disagreements, corrected pair precision 0.9633, group recall 0.8684, article purity 0.9675 on 120 stories'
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
            'multiOwnerGroup': summary['cardsWithTwoOwnerGroups'],
            'withChip': summary['cardsWithChip'],
            'withOneAgreedFact': summary['cardsWithOneFact'],
            'withTwoAgreedFacts': summary['cardsWithTwoFacts'],
            'withProofMissing': summary['cardsWithProofMissing'],
            'articlesOnTwoOutletCards': summary['articlesOnTwoOutletCards'],
        },
        'cardTable': card_table,
        'event2bWorseThanLegacy': worse,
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
            (f"**WARNING (top line): event2b is worse than legacy on cards with an agreed fact on this snapshot: event2b {new_cards['cardsWithOneAgreedFact']} vs legacy {legacy['cardsWithOneAgreedFact']}.**"
             if worse_on_fact else
             f"Card-level result: event2b has {new_cards['cardsWithOneAgreedFact']} cards with 1+ agreed fact vs legacy {legacy['cardsWithOneAgreedFact']}."),
            '',
            f"Live snapshot: `{idx.get('updated')}`, {len(stories)} legacy stories, {len(articles)} articles.",
            '',
            '## Card-level output: legacy live vs event2b (same snapshot)',
            '',
            '| Metric | Legacy live (old engine) | Event2b (new engine) | Event2b minus legacy |',
            '|---|---:|---:|---:|',
            f"| Cards | {legacy['cards']} | {new_cards['cards']} | {new_cards['cards'] - legacy['cards']:+d} |",
            f"| Cards with 2+ outlets | {legacy['cardsWithTwoOutlets']} | {new_cards['cardsWithTwoOutlets']} | {new_cards['cardsWithTwoOutlets'] - legacy['cardsWithTwoOutlets']:+d} |",
            f"| Cards with 1+ agreed fact | {legacy['cardsWithOneAgreedFact']} | {new_cards['cardsWithOneAgreedFact']} | {new_cards['cardsWithOneAgreedFact'] - legacy['cardsWithOneAgreedFact']:+d} |",
            f"| Cards with 2+ agreed facts | {legacy['cardsWithTwoAgreedFacts']} | {new_cards['cardsWithTwoAgreedFacts']} | {new_cards['cardsWithTwoAgreedFacts'] - legacy['cardsWithTwoAgreedFacts']:+d} |",
            f"| Articles on a 2+ outlet card | {legacy['articlesOnTwoOutletCards']} | {new_cards['articlesOnTwoOutletCards']} | {new_cards['articlesOnTwoOutletCards'] - legacy['articlesOnTwoOutletCards']:+d} |",
            '',
            f"Legacy quality counters for reference: cleanMultiOutletCards={legacy.get('cleanMultiOutletCards')}, genuineMultiOutletStories={legacy.get('cleanMultiOutletStories')}. Legacy cards with 1+ agreed fact use `agreements`; event2b uses agreed facts from slots shared by 2+ owner groups. This snapshot is live data, not edited by this run.",
            '',
            '## Supporting record-level counts (not the floor)',
            '',
            f"- Full records (subject and action): {summary['fullRecords']} / {len(records)} = {summary['fullRecordRate'] * 100:.2f}%; without broad-place singles: {(summary['fullRecords'] - summary['recordReasonCounts'].get('broad_place_single', 0)) / max(1, len(records)) * 100:.2f}%.",
            f"- Groupable records: {summary['groupableRecords']} / {len(records)} = {summary['groupableRecords'] / max(1, len(records)) * 100:.2f}% (merge on record equality; proof is display only).",
            f"- Records with no verbatim proof sentence (kept and marked proof_missing): {summary['proofMissingRecords']}.",
            f"- Cards: {summary['cards']} total, {summary['cardsWithTwoOutlets']} multi-outlet, {summary['cardsWithTwoOwnerGroups']} across 2+ owner groups, {summary['cardsWithChip']} with chip, {summary['cardsWithOneFact']} with one agreed fact, {summary['cardsWithTwoFacts']} with two, {summary['cardsWithProofMissing']} with at least one proof_missing outlet.",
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
            '## Full-text fetch (five allowed outlets only)',
            '',
            '- Fetcher: `collector/full_text.py`; allowlist Guardian Australia, Canberra Times, The West Australian, The Age, SMH; six News Corp domains hard-blocked and never requested; robots.txt checked; >=1 request/second; browser User-Agent; Retry-After honoured; stop on 403/429; no paywall bypass; extracted number/day fields only, never body/HTML; request and wall caps.',
            '- Latest measurement: `docs/event-2b-fulltext-measure.md` (40 articles, 8 per allowed outlet, all fetched ok). Report there gives before/after number/day coverage. Card grouping does not change because full text supplies only extracted number/day fields, not a subject or action.',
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
            "- Independent audit (`docs/event-2a-audit.md`): " + ('present; reconciled in `docs/event-2a-reconciliation.md`. 9 disagreements (7 purity, 2 split-list omissions). Corrected on the 120 audit stories: pair precision 0.9633, group recall 0.8684, article purity 0.9675.' if audit_path.exists() else 'BLOCKED: file not present on origin/main (HTTP 404).'),
            '',
            '## Still blocking 2C',
            '',
            '- Flag not flipped; live cards still come from the old engine.',
            '- Card-level recall is still below legacy on cards with an agreed fact and on multi-outlet cards; report does not hide it.',
            '- Actions with weak pattern reach are listed above.',
            '- Full-text day from article metadata mostly matches the feed published day; it does not add a new event day on the sample.',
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
        # Floors are card-level, never record-level proxies.
        if new_cards['cardsWithOneAgreedFact'] < 50:
            failures.append(f"cards with 1+ agreed fact {new_cards['cardsWithOneAgreedFact']} < 50")
        if new_cards['cardsWithTwoAgreedFacts'] < 25:
            failures.append(f"cards with 2+ agreed facts {new_cards['cardsWithTwoAgreedFacts']} < 25")
        if new_cards['cardsWithTwoOutlets'] < 100:
            failures.append(f"cards with 2+ outlets {new_cards['cardsWithTwoOutlets']} < 100")
        if new_cards['articlesOnTwoOutletCards'] < 400:
            failures.append(f"articles on 2+ outlet cards {new_cards['articlesOnTwoOutletCards']} < 400")
        if hand_precision < 0.95:
            failures.append(f"merge hand-read precision {hand_precision} < 0.95")
        if bad_key_pairs:
            failures.append(f"empty/generic key merges: {bad_key_pairs}")
        if failures:
            print('CHECK FAILED: ' + '; '.join(failures), file=sys.stderr)
            return 1
        print('CHECK PASSED: card-level floors (>=50 one-fact, >=25 two-fact, >=100 multi-outlet, >=400 articles on multi-outlet), hand-read merge precision >= 95%, zero empty/generic key merges')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
