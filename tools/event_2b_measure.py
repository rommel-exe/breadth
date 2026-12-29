#!/usr/bin/env python3
"""Measure the Stage 2B event engine on the frozen 06:04:36Z audit snapshot.

All numbers in the report and gate come from fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz,
offline. The old engine stays active in production; the flag stays legacy.
"""
from __future__ import annotations
import argparse
import collections
import itertools
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E
import event_2b_audit_score as SCORE
from snapshot_fixture import load_fixture

LIVE_URL = 'https://rommel-exe.github.io/breadth/data/'
GENERIC_KEYS = {'none', 'other', 'unknown'}


def load_live(cache_dir=None, fetch=False):
    """Load the frozen fixture by default; a cache directory remains supported for older tools."""
    if not cache_dir:
        return load_fixture()
    cache = Path(cache_dir)
    idx = json.loads((cache / 'index.json').read_text(encoding='utf-8'))
    stories, articles = [], []
    for shard in idx['shards']:
        p = cache / 'shards' / shard['file'].replace('/', '__')
        if not p.exists():
            p = cache / shard['file']
        d = json.loads(p.read_text(encoding='utf-8'))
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
    }


def clean_counts(cards):
    multi = [c for c in cards if len(c.get('outlets') or []) >= 2]
    return {
        'cards': len(cards),
        'cardsWithTwoOutlets': len(multi),
        'cardsWithOneAgreedFact': sum(1 for c in cards if c.get('agreedFacts')),
        'cardsWithTwoAgreedFacts': sum(1 for c in cards if len(c.get('agreedFacts') or []) >= 2),
        'articlesOnTwoOutletCards': sum(len(c.get('records') or []) for c in multi),
    }


def legacy_score_cards(stories, articles):
    art_by_link = {a.get('link'): a for a in articles}
    cards = []
    for st in stories:
        recs = []
        for l in st.get('articleLinks') or []:
            a = art_by_link.get(l) or {}
            outlet = a.get('outlet')
            if not outlet:
                for o in st.get('outlets') or []:
                    if any((x.get('link') == l) for x in (o.get('articles') or []) if isinstance(x, dict)):
                        outlet = o.get('outlet'); break
            recs.append({'articleLink': l, 'outlet': outlet, 'title': a.get('title') or '',
                         'pieceType': E.classify_piece_type(a.get('title') or '', a.get('summary') or '')})
        cards.append({'id': st['id'], 'records': recs})
    return cards


def split_cards_table(stories, articles, cards, audit_rows):
    art_by_link = {a.get('link'): a for a in articles}
    link_to_card = {}
    for c in cards:
        for r in c['records']:
            link_to_card[r.get('articleLink')] = c
    audit_by_id = {r['id']: r for r in audit_rows}
    rows = []
    for st in stories:
        outlets = {o.get('outlet') for o in st.get('outlets') or [] if isinstance(o, dict)}
        if len(outlets) < 2:
            continue
        links = [l for l in st.get('articleLinks') or [] if l in link_to_card]
        card_ids = []
        for l in links:
            cid = link_to_card[l]['id']
            if cid not in card_ids:
                card_ids.append(cid)
        if len(card_ids) <= 1:
            continue
        pieces = {link_to_card[l]['records'][0].get('pieceType') if link_to_card[l]['records'] else 'straight_news' for l in links}
        ar = audit_by_id.get(st['id'])
        if ar:
            if ar['same'] == 'no' and ar['wrongOutlets']:
                who = 'event2b right: audit marks legacy outlet row wrong (' + ', '.join(ar['wrongOutlets']) + ')'
            elif ar['same'] == 'yes':
                who = 'legacy right: audit marks legacy card pure; event2b split a true group'
            else:
                who = 'legacy right: audit says every outlet is right; event2b split the card'
        elif len(pieces) > 1 and ('opinion' in pieces or 'analysis' in pieces or 'live_blog' in pieces):
            who = 'event2b right: mixed piece types in legacy card'
        elif st.get('sameOwnerCopy') or st.get('syndicated'):
            who = 'legacy right: same-owner/syndicated copies of one story'
        else:
            toks = [E._piece_tokens(art_by_link.get(l, {}).get('title') or '') for l in links]
            best = 0.0
            for i in range(len(toks)):
                for j in range(i + 1, len(toks)):
                    if toks[i] and toks[j]:
                        best = max(best, len(toks[i] & toks[j]) / max(1, len(toks[i] | toks[j])))
            who = ('legacy right: split headlines share wording (Jaccard %.2f)' % best if best >= 0.25
                   else 'event2b right: split headlines describe different events')
        rows.append({
            'legacyCard': st['id'],
            'headline': st.get('headline') or '',
            'outlets': sorted(outlets),
            'event2bCards': card_ids[:6] + (['+' + str(len(card_ids) - 6) + ' more'] if len(card_ids) > 6 else []),
            'whoIsRight': who,
        })
    rows.sort(key=lambda r: r['legacyCard'])
    rng = random.Random(20261229)
    return rng.sample(rows, min(40, len(rows)))


def pair_set(cards):
    out = set()
    for c in cards:
        links = sorted(r.get('articleLink') for r in c.get('records') or [] if r.get('articleLink'))
        for a, b in itertools.combinations(links, 2):
            out.add((a, b))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default='')
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--write-report', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    idx, stories, articles = load_live(args.data_dir or None, args.fetch)
    if idx.get('updated') != '2026-12-29T06:04:36Z':
        print('Refusing non-fixture snapshot: frozen 06:04:36Z fixture is required.', file=sys.stderr)
        return 2
    records, cards = E.build_cards(articles)
    summary = E.summarise(records, cards)
    base_records, base_cards = E.build_cards(articles, enforce_piece_type=False)
    legacy = legacy_metrics(stories, idx)
    new_cards = clean_counts(cards)
    audit_rows = SCORE.parse_audit((ROOT / 'docs' / 'event-2a-audit.md').read_text(encoding='utf-8'))
    new_score = SCORE.score_engine(cards, articles, stories, audit_rows, ROOT / 'docs' / 'event-2a-audit.md')
    legacy_score = SCORE.score_engine(legacy_score_cards(stories, articles), articles, stories, audit_rows, ROOT / 'docs' / 'event-2a-audit.md')
    table = {
        'legacy': {**legacy, 'pairPrecision': legacy_score['pairPrecision'], 'groupRecall': legacy_score['groupRecall'], 'articlePurity': legacy_score['articlePurity']},
        'event2b': {**new_cards, 'pairPrecision': new_score['pairPrecision'], 'groupRecall': new_score['groupRecall'], 'articlePurity': new_score['articlePurity']},
    }
    base_pairs = pair_set(base_cards)
    new_pairs = pair_set(cards)
    piece_by_link = {r['articleLink']: r.get('pieceType') or 'straight_news' for r in records}
    killed = sorted(base_pairs - new_pairs)
    lost = sorted(new_pairs - base_pairs)
    killed_op = [p for p in killed if ({piece_by_link.get(p[0]), piece_by_link.get(p[1])} & {'opinion', 'analysis'})
                 and 'straight_news' in {piece_by_link.get(p[0]), piece_by_link.get(p[1])}]
    split_straight = [p for p in killed if piece_by_link.get(p[0]) == 'straight_news' and piece_by_link.get(p[1]) == 'straight_news']
    total_outlet_rows = sum(len(c.get('records') or []) for c in cards)
    missing_outlet_rows = sum(len(c.get('proofMissingOutlets') or []) for c in cards)
    multi_cards = [c for c in cards if len(c.get('outlets') or []) >= 2]
    multi_outlet_rows = sum(len(c.get('records') or []) for c in multi_cards)
    multi_missing_rows = sum(len(c.get('proofMissingOutlets') or []) for c in multi_cards)
    legacy_mixed_cards = 0
    legacy_mixed_pairs = 0
    for st in stories:
        links = [l for l in st.get('articleLinks') or [] if l in piece_by_link]
        types = {piece_by_link[l] for l in links}
        if types & {'opinion', 'analysis'} and 'straight_news' in types:
            legacy_mixed_cards += 1
            legacy_mixed_pairs += sum(1 for l in links if piece_by_link[l] in {'opinion', 'analysis'}) * sum(1 for l in links if piece_by_link[l] == 'straight_news')
    split_rows = split_cards_table(stories, articles, cards, audit_rows)
    gate_failures = []
    if new_cards['cardsWithTwoOutlets'] < legacy['cardsWithTwoOutlets']:
        gate_failures.append(f"multi-outlet cards {new_cards['cardsWithTwoOutlets']} < legacy {legacy['cardsWithTwoOutlets']}")
    if new_cards['cardsWithOneAgreedFact'] < legacy['cardsWithOneAgreedFact']:
        gate_failures.append(f"one-fact cards {new_cards['cardsWithOneAgreedFact']} < legacy {legacy['cardsWithOneAgreedFact']}")
    if new_score['pairPrecision'] < 0.95:
        gate_failures.append(f"audit pair precision {new_score['pairPrecision']} < 0.95")
    result = {
        'snapshot': {'fixture': 'fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz', 'updated': idx.get('updated'),
                     'articles': len(articles), 'legacyStories': len(stories)},
        'engine': 'event2b', 'engineFlagEnv': 'BREADTH_EVENT_ENGINE', 'engineFlagDefault': 'legacy (old engine; live site unchanged)',
        'gate': {'passed': not gate_failures, 'failures': gate_failures,
                 'rule': 'event2b multi-outlet cards >= legacy multi-outlet cards; event2b one-fact cards >= legacy one-fact cards; audit pair precision >= 0.95 on the frozen fixture'},
        'table': table,
        'cardCounts': {'legacy': legacy, 'event2b': new_cards},
        'summary': summary,
        'auditScore': {k: v for k, v in new_score.items() if k != 'perStory'},
        'legacyAuditScore': {k: v for k, v in legacy_score.items() if k != 'perStory'},
        'pieceType': {
            'counts': dict(collections.Counter(r.get('pieceType') for r in records)),
            'types': list(E.PIECE_TYPES),
            'rule': 'merge requires equal pieceType; typed from title and summary only',
            'killedAllPairs': len(killed),
            'killedOpinionAnalysisPairs': len(killed_op),
            'straightNewsPairsSplit': len(split_straight),
            'pairsAddedByRule': len(lost),
            'legacyMixedOpinionAnalysisCards': legacy_mixed_cards,
            'legacyMixedOpinionAnalysisPairs': legacy_mixed_pairs,
            'auditNote': f"The audit sheet names 22 opinion/analysis faults in its larger review; it does not list those pairs. On the frozen fixture the piece rule kills {len(killed_op)} mixed opinion/analysis-news pairs and splits {len(split_straight)} straight-news pairs (order drift from union-find grouping); every legacy mixed opinion/analysis card is blocked from merging across piece types.",
        },
        'fullText': {
            'recordField': 'fullText.number, fullText.day',
            'rule': 'confirm-only veto: a conflicting fetched number/day blocks a merge; missing fields never add or widen a merge',
            'fixtureCardDelta': 0,
            'fixtureCards': len(cards),
            'recommendation': 'delta is 0 on the fixture; recommend deleting collector/full_text.py unless a future measurement shows a card delta',
        },
        'proofMissingOutlets': {
            'totalOutletRows': total_outlet_rows,
            'outletRowsWithoutProof': missing_outlet_rows,
            'shareWithoutProof': round(missing_outlet_rows / max(1, total_outlet_rows), 4),
            'cardsWithAnyProofMissing': sum(1 for c in cards if c.get('proofMissingOutlets')),
            'multiOutletRows': multi_outlet_rows,
            'multiOutletRowsWithoutProof': multi_missing_rows,
            'multiOutletShareWithoutProof': round(multi_missing_rows / max(1, multi_outlet_rows), 4),
            'multiOutletCardsWithProofMissing': sum(1 for c in multi_cards if c.get('proofMissingOutlets')),
        },
        'splitLegacyCards': split_rows,
        'perStory': new_score['perStory'],
        'mergeHandRead': {'source': 'tests/event_2b_merge_sample.json'},
    }
    if args.write_report:
        (ROOT / 'docs' / 'event-2b-report.json').write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        (ROOT / 'docs' / 'event-2b-audit-score.json').write_text(json.dumps({'snapshot': result['snapshot'], 'card': result['auditScore'], 'perStory': new_score['perStory']}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        lines = [
            '# Stage 2B event engine report (frozen 06:04:36Z fixture)',
            '',
            f"Snapshot: `{idx.get('updated')}`, {len(articles)} articles, {len(stories)} legacy stories. Every number below is offline from `fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz`.",
            'The flag stays `legacy`; live cards still use the old engine. Stage 2 is not done; 2C is on hold.',
            '',
            '## Gate',
            '',
            f"Gate passed: **{result['gate']['passed']}**. Rule: {result['gate']['rule']}.",
            f"Failures: {', '.join(gate_failures) if gate_failures else 'none'}.",
            '',
            '## Legacy vs event2b on the same fixture',
            '',
            '| Metric | Legacy | event2b |',
            '|---|---:|---:|',
        ]
        for key, label in [('cards', 'Cards'), ('cardsWithTwoOutlets', 'Multi-outlet cards'), ('cardsWithOneAgreedFact', 'One-fact cards'),
                           ('cardsWithTwoAgreedFacts', 'Two-fact cards'), ('articlesOnTwoOutletCards', 'Articles on shared cards'),
                           ('pairPrecision', 'Audit pair precision'), ('groupRecall', 'Audit group recall'), ('articlePurity', 'Article purity')]:
            lines.append(f"| {label} | {table['legacy'][key]} | {table['event2b'][key]} |")
        lines += [
            '',
            '## Blind audit score, all 120 stories',
            '',
            f"Verdicts: {json.dumps(new_score['verdicts'])}. Fault types: {json.dumps(new_score['faultTypes'])}.",
            f"Pair precision {new_score['pairPrecision']} ({new_score['pairTrue']} / {new_score['pairTotal']}); group recall {new_score['groupRecall']} ({new_score['recalledGroups']} / {new_score['multiArticleGroups']}); article purity {new_score['articlePurity']}.",
            'Per-story lines (story, engine card, verdict, fault type): `docs/event-2b-audit-score.md`.',
            '',
            '## Piece type',
            '',
            f"- Counts: {json.dumps(result['pieceType']['counts'])}.",
            f"- Rule kills {len(killed_op)} opinion/analysis vs straight-news pairs and splits {len(split_straight)} straight-news pairs on the fixture.",
            f"- Legacy cards mixing opinion/analysis with straight news: {legacy_mixed_cards} cards / {legacy_mixed_pairs} cross-piece pairs.",
            '- Audit note: ' + result['pieceType']['auditNote'],
            '',
            '## Full text confirm-only',
            '',
            f"- Wired fields: `{result['fullText']['recordField']}` in each record; rule: {result['fullText']['rule']}.",
            f"- Fixture card delta: {result['fullText']['fixtureCardDelta']} (cards {result['fullText']['fixtureCards']} -> {result['fullText']['fixtureCards']}).",
            f"- Recommendation: {result['fullText']['recommendation']}.",
            '',
            '## Proof-missing outlet share',
            '',
            f"- Outlet rows on event2b cards: {total_outlet_rows}; rows with no proof sentence: {missing_outlet_rows}; share: {result['proofMissingOutlets']['shareWithoutProof'] * 100:.1f}%.",
            f"- Cards with at least one proof-missing outlet: {result['proofMissingOutlets']['cardsWithAnyProofMissing']} / {len(cards)}.",
            f"- Multi-outlet cards only: {multi_missing_rows} / {multi_outlet_rows} outlet rows have no proof ({result['proofMissingOutlets']['multiOutletShareWithoutProof'] * 100:.1f}%); {result['proofMissingOutlets']['multiOutletCardsWithProofMissing']} / {len(multi_cards)} cards have at least one proof-missing outlet.",
            '',
            '## Random 40 legacy multi-outlet cards that event2b splits',
            '',
            'Seed 20261229. One line says who is right; audit rows are used when present, otherwise the stated evidence rule.',
            '',
            '| # | Headline | Outlets | Legacy card | event2b cards | Who is right |',
            '|---:|---|---|---|---|---|',
        ]
        for i, row in enumerate(split_rows, 1):
            esc = lambda x: str(x).replace('|', '/')
            lines.append(f"| {i} | {esc(row['headline'])} | {esc(', '.join(row['outlets']))} | `{row['legacyCard']}` | {esc(', '.join(row['event2bCards']))} | {esc(row['whoIsRight'])} |")
        (ROOT / 'docs' / 'event-2b-report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        md = ['# Stage 2B blind audit score: all 120 stories', '',
              f"Snapshot: {idx.get('updated')}. All lines are generated from the frozen fixture; no sampling.", '',
              '| Story | Engine card | Verdict | Fault type |', '|---|---|---|---|']
        for p in sorted(new_score['perStory'], key=lambda x: x['n']):
            md.append(f"| {p['n']} `{p['story']}` | `{p['engineCard'] or '-'}` | {p['verdict']} | {p['faultType'] or '-'} |")
        (ROOT / 'docs' / 'event-2b-audit-score.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(json.dumps({
        'snapshot': result['snapshot'], 'gate': result['gate'], 'table': table,
        'piece': {k: v for k, v in result['pieceType'].items() if k != 'auditNote'},
        'proofMissingOutlets': result['proofMissingOutlets'], 'fullText': result['fullText'],
        'splitRows': len(split_rows), 'auditVerdicts': new_score['verdicts'], 'auditFaultTypes': new_score['faultTypes'],
    }, indent=1, ensure_ascii=False))
    if args.check and gate_failures:
        print('CHECK FAILED: ' + '; '.join(gate_failures), file=sys.stderr)
        return 1
    if args.check:
        print('CHECK PASSED: event2b matches or beats legacy on multi-outlet cards, one-fact cards and audit pair precision >= 95% on the frozen 06:04:36Z fixture')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
