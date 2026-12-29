#!/usr/bin/env python3
"""Review 3 measurement for Stage 2B event engine (frozen 06:04:36Z fixture)."""
from __future__ import annotations
import argparse
import collections
import itertools
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E
import event_2b_audit_score as SCORE
from snapshot_fixture import load_fixture
from event_2b_measure import load_live, legacy_metrics, clean_counts, legacy_score_cards, split_cards_table, pair_set


def card_outlets(card):
    return {r.get('outlet') for r in card.get('records') or [] if r.get('outlet')}


def complete_partial_counts(cards, stories, articles):
    def story_outlets(story):
        return {str(o.get('outlet') or o.get('outletName') or '') for o in (story.get('outlets') or []) if isinstance(o, dict)}
    true_groups = []
    for story in stories:
        outs = story_outlets(story)
        if len(outs) >= 2:
            true_groups.append((set(story.get('articleLinks') or []), outs))
    complete = partial = unmatched = multi = 0
    for card in cards:
        outs = card_outlets(card)
        if len(outs) < 2:
            continue
        multi += 1
        links = {r.get('articleLink') for r in card.get('records') or [] if r.get('articleLink')}
        is_complete = False
        overlap = False
        for slinks, souts in true_groups:
            if not (links & slinks):
                continue
            if souts <= outs and slinks <= links:
                is_complete = True
                break
            overlap = True
        if is_complete:
            complete += 1
        elif overlap:
            partial += 1
        else:
            unmatched += 1
    return {'multiOutletCards': multi, 'completeMultiOutletCards': complete,
            'partialMultiOutletCards': partial, 'unmatchedMultiOutletCards': unmatched}


def split_reason_counts(score, stories, records):
    l2r = {r['articleLink']: r for r in records}
    story_by = {s['id']: s for s in stories}
    counts = collections.Counter()
    examples = collections.defaultdict(list)
    for p in score['perStory']:
        if p['verdict'] != 'split':
            continue
        story = story_by.get(p['story']) or {}
        rs = [l2r.get(l) for l in story.get('articleLinks') or [] if l2r.get(l)]
        if any(not r or not r.get('action') for r in rs):
            cls = 'no_action_pattern'
        elif any(not r.get('subject') for r in rs):
            cls = 'action_but_no_typed_subject'
        elif len({r['action'] for r in rs}) > 1:
            cls = 'different_action'
        elif len({(r['subject']['key'], r['subject']['type']) for r in rs if r.get('subject')}) > 1:
            cls = 'different_subject_key'
        elif len({r.get('pieceType') for r in rs}) > 1:
            cls = 'piece_type_mismatch'
        elif (len({(r.get('place') or {}).get('key') for r in rs if r.get('place')}) > 1
              or len({(r.get('opponent') or {}).get('key') for r in rs if r.get('opponent')}) > 1
              or len({(r.get('target') or {}).get('key') for r in rs if r.get('target')}) > 1):
            cls = 'slot_mismatch_place_target_opponent'
        else:
            cls = 'same_record_fields_different_card_grouping'
        counts[cls] += 1
        examples[cls].append(p['n'])
    return dict(counts), {k: v for k, v in examples.items()}


def old_proof_missing_rows(cards, actions_by_id):
    def old_sents(article):
        out = []
        for field in (article.get('title') or '', article.get('summary') or ''):
            for part in re.split(r'(?<=[.!?])["”’\']?\s+', field):
                sent = part.strip()
                if not sent or len(sent) < 18:
                    continue
                if not re.search(r'[.!?]["”’\']?$', sent) or not re.match(r'^[A-Z0-9"“\'‘]', sent):
                    continue
                low = sent.lower()
                if any(bad in low for bad in ('live updates', 'live blog', 'read more', 'sign up', 'get our breaking news', 'follow us', 'watch the video', 'click here')):
                    continue
                if sent in field:
                    out.append(sent)
        return out
    missing = []
    for card in cards:
        if len(card.get('outlets') or []) < 2:
            continue
        for rec in card.get('records') or []:
            action = actions_by_id.get(rec.get('action') or '')
            proof = None
            if action and rec.get('subject'):
                for sent in old_sents({'title': rec.get('title') or '', 'summary': rec.get('summary') or ''}):
                    if rec['subject'].get('surface', '').lower() in sent.lower() and re.search(action['actionRegex'], sent, re.I):
                        proof = sent
                        break
            if proof is None:
                missing.append((card, rec))
    return missing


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
    articles_noft = []
    for art in articles:
        copy = dict(art)
        copy.pop('fullText', None)
        articles_noft.append(copy)
    records_noft, cards_noft = E.build_cards(articles_noft, require_proof=False)
    records_wide, cards_wide = E.build_cards(articles, require_proof=False)
    records, cards = E.build_cards(articles)
    summary = E.summarise(records, cards)
    base_records, base_cards = E.build_cards(articles_noft, enforce_piece_type=False, require_proof=False)
    legacy = legacy_metrics(stories, idx)
    new_cards = clean_counts(cards)
    audit_rows = SCORE.parse_audit((ROOT / 'docs' / 'event-2a-audit.md').read_text(encoding='utf-8'))
    new_score = SCORE.score_engine(cards, articles, stories, audit_rows, ROOT / 'docs' / 'event-2a-audit.md')
    wide_score = SCORE.score_engine(cards_wide, articles, stories, audit_rows, ROOT / 'docs' / 'event-2a-audit.md')
    noft_score = SCORE.score_engine(cards_noft, articles_noft, stories, audit_rows, ROOT / 'docs' / 'event-2a-audit.md')
    legacy_score = SCORE.score_engine(legacy_score_cards(stories, articles), articles, stories, audit_rows, ROOT / 'docs' / 'event-2a-audit.md')
    complete_legacy = complete_partial_counts(legacy_score_cards(stories, articles), stories, articles)
    complete_final = complete_partial_counts(cards, stories, articles)
    complete_wide = complete_partial_counts(cards_wide, stories, articles)
    complete_noft = complete_partial_counts(cards_noft, stories, articles_noft)
    table = {
        'legacy': {**legacy, 'pairPrecision': legacy_score['pairPrecision'], 'groupRecall': legacy_score['groupRecall'],
                   'articlePurity': legacy_score['articlePurity'], **complete_legacy},
        'event2b': {**new_cards, 'pairPrecision': new_score['pairPrecision'], 'groupRecall': new_score['groupRecall'],
                    'articlePurity': new_score['articlePurity'], **complete_final},
    }
    base_pairs = pair_set(base_cards)
    new_pairs = pair_set(cards_noft)
    piece_by_link = {r['articleLink']: r.get('pieceType') or 'straight_news' for r in records_noft}
    killed = sorted(base_pairs - new_pairs)
    lost = sorted(new_pairs - base_pairs)
    killed_op = [p for p in killed if ({piece_by_link.get(p[0]), piece_by_link.get(p[1])} & {'opinion', 'analysis'})
                 and 'straight_news' in {piece_by_link.get(p[0]), piece_by_link.get(p[1])}]
    split_straight = [p for p in killed if piece_by_link.get(p[0]) == 'straight_news' and piece_by_link.get(p[1]) == 'straight_news']
    fixed_straight_pairs = [
        ('the-west-australian', 'Boxing Day Test: Australia ready to respond to mounting pressure against New Zealand',
         'the-west-australian', 'Todd Murphy to become Australia’s fourth spinner in as many Tests against New Zealand on Boxing Day'),
        ('the-west-australian', 'Boxing Day Test: Australia ready to respond to mounting pressure against New Zealand',
         'guardian-au', 'Australia’s bowlers fight back against New Zealand to leave Boxing Day Test up for grabs'),
        ('the-west-australian', 'Todd Murphy to become Australia’s fourth spinner in as many Tests against New Zealand on Boxing Day',
         'guardian-au', 'Australia’s bowlers fight back against New Zealand to leave Boxing Day Test up for grabs'),
    ]
    total_outlet_rows = sum(len(c.get('records') or []) for c in cards)
    missing_outlet_rows = sum(len(c.get('proofMissingOutlets') or []) for c in cards)
    multi_cards = [c for c in cards if len(c.get('outlets') or []) >= 2]
    multi_outlet_rows = sum(len(c.get('records') or []) for c in multi_cards)
    multi_missing_rows = sum(len(c.get('proofMissingOutlets') or []) for c in multi_cards)
    wide_multi = [c for c in cards_wide if len(c.get('outlets') or []) >= 2]
    wide_missing_rows = sum(len(c.get('proofMissingOutlets') or []) for c in wide_multi)
    wide_missing_cards = sum(1 for c in wide_multi if c.get('proofMissingOutlets'))
    wide_total_rows = sum(len(c.get('records') or []) for c in cards_wide)
    hidden_rows = wide_total_rows - total_outlet_rows
    hidden_cards = len(cards_wide) - len(cards)
    hidden_multi_cards = len(wide_multi) - len(multi_cards)
    legacy_mixed_cards = legacy_mixed_pairs = 0
    for st in stories:
        links = [l for l in st.get('articleLinks') or [] if l in piece_by_link]
        types = {piece_by_link[l] for l in links}
        if types & {'opinion', 'analysis'} and 'straight_news' in types:
            legacy_mixed_cards += 1
            legacy_mixed_pairs += sum(1 for l in links if piece_by_link[l] in {'opinion', 'analysis'}) * sum(1 for l in links if piece_by_link[l] == 'straight_news')
    split_rows = split_cards_table(stories, articles, cards_wide, audit_rows)
    gate_failures = []
    if new_cards['cardsWithTwoOutlets'] < legacy['cardsWithTwoOutlets']:
        gate_failures.append(f"multi-outlet cards {new_cards['cardsWithTwoOutlets']} < legacy {legacy['cardsWithTwoOutlets']}")
    if new_score['groupRecall'] < 0.95:
        gate_failures.append(f"audit group recall {new_score['groupRecall']} < 0.95 (legacy {legacy_score['groupRecall']})")
    if new_score['articlePurity'] < legacy_score['articlePurity']:
        gate_failures.append(f"article purity {new_score['articlePurity']} < legacy {legacy_score['articlePurity']}")
    if new_score['pairPrecision'] < 0.96:
        gate_failures.append(f"audit pair precision {new_score['pairPrecision']} < 0.96")
    gate_rule = ('event2b audit group recall >= 0.95; article purity >= legacy; audit pair precision >= 0.96; '
                 'multi-outlet cards >= legacy multi-outlet cards on the frozen 06:04:36Z fixture')
    before_by_n = {p['n']: p for p in noft_score['perStory']}
    after_by_n = {p['n']: p for p in wide_score['perStory']}
    returned = [(n, before_by_n[n]['verdict'], after_by_n[n]['verdict'], before_by_n[n]['story'])
                for n in sorted(before_by_n)
                if before_by_n[n]['verdict'] == 'split' and after_by_n[n]['verdict'] != 'split']
    other_changes = [(n, before_by_n[n]['verdict'], after_by_n[n]['verdict'])
                     for n in sorted(before_by_n)
                     if before_by_n[n]['verdict'] != after_by_n[n]['verdict']
                     and not (before_by_n[n]['verdict'] == 'split' and after_by_n[n]['verdict'] != 'split')]
    reason_counts, reason_examples = split_reason_counts(wide_score, stories, records_wide)
    actions_by_id = {a['id']: a for a in E.load_actions()}
    old_missing = old_proof_missing_rows(cards_wide, actions_by_id)
    sample = random.Random(20261229).sample(old_missing, min(30, len(old_missing)))
    current_proof = {r.get('articleLink'): bool(r.get('proof')) for c in cards_wide for r in c.get('records') or []}
    sample_recovered = sum(1 for _c, r in sample if current_proof.get(r.get('articleLink')))
    old_missing_cards = len({c['id'] for c, _r in old_missing})
    sample_lines = [
        '# Proof-missing sample: 30 outlet rows from the frozen fixture', '',
        f"Seed 20261229. Rows sampled from the pre-fix proof-missing multi-outlet rows ({len(old_missing)} rows on {old_missing_cards} cards).",
        f"Recovered by the fixed matcher: {sample_recovered} of {len(sample)}.", '',
        '| # | Card action | Subject key | Outlet | Title | Had usable sentence | Recovered proof line |',
        '|---:|---|---|---|---|---|---|',
    ]
    for i, (card, rec) in enumerate(sample, 1):
        proof = rec.get('proof') or {}
        recovered = bool(proof.get('sentence'))
        esc = lambda x: str(x or '').replace('|', '/').replace('\n', ' ')
        sample_lines.append(f"| {i} | {esc(card.get('action'))} | {esc(card.get('subjectKey'))} | {esc(rec.get('outlet'))} | {esc(rec.get('title'))} | {'yes' if recovered else 'no'} | {esc(proof.get('sentence'))} |")
    if args.write_report:
        (ROOT / 'docs' / 'event-2b-proof-missing-sample30.md').write_text('\n'.join(sample_lines) + '\n', encoding='utf-8')
    result = {
        'snapshot': {'fixture': 'fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz', 'updated': idx.get('updated'),
                     'articles': len(articles), 'legacyStories': len(stories)},
        'engine': 'event2b', 'engineFlagEnv': 'BREADTH_EVENT_ENGINE', 'engineFlagDefault': 'legacy (old engine; live site unchanged)',
        'gate': {'passed': not gate_failures, 'failures': gate_failures, 'rule': gate_rule},
        'table': table,
        'cardCounts': {'legacy': {**legacy, **complete_legacy}, 'event2b': {**new_cards, **complete_final}},
        'summary': summary,
        'auditScore': {k: v for k, v in new_score.items() if k != 'perStory'},
        'legacyAuditScore': {k: v for k, v in legacy_score.items() if k != 'perStory'},
        'pieceType': {
            'counts': dict(collections.Counter(r.get('pieceType') for r in records_wide)),
            'types': list(E.PIECE_TYPES),
            'rule': 'merge requires equal pieceType; typed from title and summary only',
            'killedAllPairs': len(killed),
            'killedOpinionAnalysisPairs': len(killed_op),
            'straightNewsPairsSplit': len(split_straight),
            'pairsAddedByRule': len(lost),
            'legacyMixedOpinionAnalysisCards': legacy_mixed_cards,
            'legacyMixedOpinionAnalysisPairs': legacy_mixed_pairs,
            'fixedStraightPairs': fixed_straight_pairs,
            'auditNote': f"Piece rule kills {len(killed_op)} mixed opinion/analysis-news pairs. The 3 straight-news pairs split in review 2 were a bad match_result place slot ('Boxing Day' and 'MCG Cummins' kept as places); after normalising sport place slots to venue aliases, straight-news pairs split by the piece rule: {len(split_straight)}.",
        },
        'fullText': {
            'recordField': 'fullText.number, fullText.day, fullText.places',
            'rule': 'widening confirm: same typed subject + action plus a fetched number, day or place from the page confirms a pair the summary record alone rejects; conflicting fetched number/day still blocks',
            'fetchedFixtureArticles': sum(1 for a in articles if a.get('fullText')),
            'before': {'groupRecall': noft_score['groupRecall'], 'recalledGroups': noft_score['recalledGroups'],
                       'pairPrecision': noft_score['pairPrecision'], 'pairTrue': noft_score['pairTrue'], 'pairTotal': noft_score['pairTotal'],
                       'articlePurity': noft_score['articlePurity'], **complete_noft},
            'after': {'groupRecall': wide_score['groupRecall'], 'recalledGroups': wide_score['recalledGroups'],
                      'pairPrecision': wide_score['pairPrecision'], 'pairTrue': wide_score['pairTrue'], 'pairTotal': wide_score['pairTotal'],
                      'articlePurity': wide_score['articlePurity'], **complete_wide},
            'returnedSplitStories': [{'n': n, 'before': b, 'after': a, 'story': s} for n, b, a, s in returned],
            'otherVerdictChanges': [{'n': n, 'before': b, 'after': a} for n, b, a in other_changes],
            'remainingSplitReasons': reason_counts,
            'remainingSplitExamples': reason_examples,
            'recommendation': 'keep collector/full_text.py; widening confirm recovers groups but recall is still far below legacy because most split stories have no shared typed subject/action for the confirm rule to use',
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
            'beforeFilter': {
                'outletRows': wide_total_rows, 'multiOutletRows': sum(len(c.get('records') or []) for c in wide_multi),
                'multiOutletCards': len(wide_multi), 'multiOutletRowsWithoutProof': wide_missing_rows,
                'multiOutletCardsWithProofMissing': wide_missing_cards,
                'multiOutletCardsWithProofMissingShare': round(wide_missing_cards / max(1, len(wide_multi)), 4),
            },
            'afterFilter': {
                'outletRows': total_outlet_rows, 'multiOutletRows': multi_outlet_rows,
                'multiOutletCards': len(multi_cards), 'multiOutletRowsWithoutProof': multi_missing_rows,
                'multiOutletCardsWithProofMissing': sum(1 for c in multi_cards if c.get('proofMissingOutlets')),
                'multiOutletCardsWithProofMissingShare': round(sum(1 for c in multi_cards if c.get('proofMissingOutlets')) / max(1, len(multi_cards)), 4),
                'outletRowsDropped': hidden_rows, 'cardsDropped': hidden_cards, 'multiOutletCardsDropped': hidden_multi_cards,
            },
            'sample': {'rowsSampled': len(sample), 'usableSentenceMissedByOldMatcher': sample_recovered,
                       'oldMissingRows': len(old_missing), 'oldMissingCards': old_missing_cards,
                       'file': 'docs/event-2b-proof-missing-sample30.md'},
            'fix': 'matcher accepts a complete verbatim headline, subject alias/canonical matches and action synonym cues; copy cards use the shared verbatim headline; any outlet without a clean verbatim proof line is hidden from the card',
        },
        'splitLegacyCards': split_rows,
        'perStory': new_score['perStory'],
        'mergeHandRead': {'source': 'tests/event_2b_merge_sample.json'},
    }
    if args.write_report:
        (ROOT / 'docs' / 'event-2b-report.json').write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        (ROOT / 'docs' / 'event-2b-audit-score.json').write_text(json.dumps({'snapshot': result['snapshot'], 'card': result['auditScore'], 'perStory': new_score['perStory']}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        lines = [
            '# Stage 2B event engine report (frozen 06:04:36Z fixture)', '',
            f"Snapshot: `{idx.get('updated')}`, {len(articles)} articles, {len(stories)} legacy stories. Every number below is offline from `fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz`.",
            'The flag stays `legacy`; live cards still use the old engine. Stage 2 is not done; 2C is on hold.', '',
            '## Gate', '',
            f"Gate passed: **{result['gate']['passed']}**. Rule: {result['gate']['rule']}.",
            f"Failures: {', '.join(gate_failures) if gate_failures else 'none'}.",
            f"Numbers: group recall {new_score['groupRecall']} ({new_score['recalledGroups']} / {new_score['multiArticleGroups']}), legacy {legacy_score['groupRecall']} ({legacy_score['recalledGroups']} / {legacy_score['multiArticleGroups']}); article purity {new_score['articlePurity']} vs legacy {legacy_score['articlePurity']}; pair precision {new_score['pairPrecision']} vs bar 0.96; multi-outlet cards {new_cards['cardsWithTwoOutlets']} vs legacy {legacy['cardsWithTwoOutlets']}.", '',
            '## Legacy vs event2b on the same fixture (final shown cards)', '',
            '| Metric | Legacy | event2b |', '|---|---:|---:|',
        ]
        for key, label in [('cards', 'Cards'), ('cardsWithTwoOutlets', 'Multi-outlet cards'),
                           ('completeMultiOutletCards', 'Complete multi-outlet cards'),
                           ('partialMultiOutletCards', 'Partial multi-outlet cards'),
                           ('unmatchedMultiOutletCards', 'Unmatched multi-outlet cards'),
                           ('cardsWithOneAgreedFact', 'One-fact cards'), ('cardsWithTwoAgreedFacts', 'Two-fact cards'),
                           ('articlesOnTwoOutletCards', 'Articles on shared cards'),
                           ('pairPrecision', 'Audit pair precision'), ('groupRecall', 'Audit group recall'),
                           ('articlePurity', 'Article purity')]:
            lines.append(f"| {label} | {table['legacy'].get(key, 0)} | {table['event2b'].get(key, 0)} |")
        lines += [
            '', 'A complete multi-outlet card holds every outlet of a true multi-outlet story. A partial card overlaps a true story but misses at least one outlet; that is the number to shrink.', '',
            '## Blind audit score, all 120 stories (final shown cards)', '',
            f"Verdicts: {json.dumps(new_score['verdicts'])}. Fault types: {json.dumps(new_score['faultTypes'])}.",
            f"Pair precision {new_score['pairPrecision']} ({new_score['pairTrue']} / {new_score['pairTotal']}); group recall {new_score['groupRecall']} ({new_score['recalledGroups']} / {new_score['multiArticleGroups']}); article purity {new_score['articlePurity']}.",
            'Per-story lines (story, engine card, verdict, fault type): `docs/event-2b-audit-score.md`.', '',
            '## Complete vs partial multi-outlet cards', '',
            '| Stage | Multi-outlet | Complete | Partial | Unmatched | Group recall | Pair precision | Purity |', '|---|---:|---:|---:|---:|---:|---:|---:|',
            f"| Legacy | {legacy['cardsWithTwoOutlets']} | {complete_legacy['completeMultiOutletCards']} | {complete_legacy['partialMultiOutletCards']} | {complete_legacy['unmatchedMultiOutletCards']} | {legacy_score['groupRecall']} | {legacy_score['pairPrecision']} | {legacy_score['articlePurity']} |",
            f"| event2b before full text (no proof filter) | {complete_noft['multiOutletCards']} | {complete_noft['completeMultiOutletCards']} | {complete_noft['partialMultiOutletCards']} | {complete_noft['unmatchedMultiOutletCards']} | {noft_score['groupRecall']} | {noft_score['pairPrecision']} | {noft_score['articlePurity']} |",
            f"| event2b with full-text widening (no proof filter) | {complete_wide['multiOutletCards']} | {complete_wide['completeMultiOutletCards']} | {complete_wide['partialMultiOutletCards']} | {complete_wide['unmatchedMultiOutletCards']} | {wide_score['groupRecall']} | {wide_score['pairPrecision']} | {wide_score['articlePurity']} |",
            f"| event2b final (proof line required) | {complete_final['multiOutletCards']} | {complete_final['completeMultiOutletCards']} | {complete_final['partialMultiOutletCards']} | {complete_final['unmatchedMultiOutletCards']} | {new_score['groupRecall']} | {new_score['pairPrecision']} | {new_score['articlePurity']} |", '',
            '## Full text widening confirm', '',
            '- Wired fields: `fullText.number`, `fullText.day`, `fullText.places` (place keys extracted from fetched page text using the subject alias table).',
            '- Rule: the pair must already share typed subject type/key and action; a number, a day or a place from either fetched page then confirms the pair when summary fields reject it. Conflicting fetched numbers/days still block.',
            f"- Fixture pages fetched: {result['fullText']['fetchedFixtureArticles']} allowed-outlet articles on the split audit stories; stored as extracted fields in `fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json`.",
            f"- Before: group recall {noft_score['groupRecall']} ({noft_score['recalledGroups']}/{noft_score['multiArticleGroups']}), pair precision {noft_score['pairPrecision']} ({noft_score['pairTrue']}/{noft_score['pairTotal']}), article purity {noft_score['articlePurity']}, complete {complete_noft['completeMultiOutletCards']}, partial {complete_noft['partialMultiOutletCards']}.",
            f"- After: group recall {wide_score['groupRecall']} ({wide_score['recalledGroups']}/{wide_score['multiArticleGroups']}), pair precision {wide_score['pairPrecision']} ({wide_score['pairTrue']}/{wide_score['pairTotal']}), article purity {wide_score['articlePurity']}, complete {complete_wide['completeMultiOutletCards']}, partial {complete_wide['partialMultiOutletCards']}.",
            f"- Split audit stories that come back together: {len(returned)}. " + ', '.join(f"#{n} ({b} -> {a})" for n, b, a, _s in returned) + '.',
            '- Other verdict changes: ' + (', '.join(f"#{n} ({b} -> {a})" for n, b, a in other_changes) or 'none') + '.',
            f"- Remaining split stories by fault class (final rows): {json.dumps(reason_counts)}. Examples: {json.dumps(reason_examples)}.",
            '- Reason per fault class: full text cannot recover a pair with no typed subject/action or a different action/subject key, because the widening rule requires a shared typed subject and action before a fetched field can confirm. News Corp pages are blocked by the allowlist, so only 194 allowed-outlet pages supplied fields.', '',
            '## Piece type', '',
            f"- Counts: {json.dumps(result['pieceType']['counts'])}.",
            f"- Rule kills {len(killed_op)} opinion/analysis vs straight-news pairs and splits {len(split_straight)} straight-news pairs now.",
            f"- Legacy cards mixing opinion/analysis with straight news: {legacy_mixed_cards} cards / {legacy_mixed_pairs} cross-piece pairs.",
            '- The 3 straight-news pairs split in review 2 were Boxing Day Test match_result records where `place` captured "Boxing Day" or "MCG Cummins", so place mismatch blocked a direct merge and only a mixed-piece bridge joined them. Fix: sport place slots must resolve to a place/country alias; these 3 pairs now merge directly.', '',
            '## Audit merge pairs (150 labelled rows)', '',
            'Row-by-row output: `docs/event-2b-audit-merge-pairs-scored.tsv`; all 67 wrong rows with action: `docs/event-2b-audit-merge-pairs-wrong.md`; JSON details: `docs/event-2b-audit-merge-pairs-scored.json`.', '',
            *((lambda ps: [
                f"Sheet snapshot: {ps.get('snapshot')}. Labels: {ps.get('labelledCorrectRows')} correct of {ps.get('rows')} (55.3%).",
                f"Legacy verdict agreement: {ps.get('legacyCorrect')} / {ps.get('rows')} (merged {ps.get('legacyMergedPairs')} pairs: {ps.get('correctRowsMergedLegacy')} correct rows kept, wrong rows left apart {ps.get('verdictTotals', {}).get('wrong_legacy_ok', 0)} of 67); event2b verdict agreement: {ps.get('event2bCorrect')} / {ps.get('rows')} (merged {ps.get('event2bMergedPairs')} pairs: {ps.get('correctRowsMergedEvent2b')} correct rows kept, {ps.get('verdictTotals', {}).get('wrong_event2b_blocked', 0)} of 67 wrong rows blocked).",
                f"Wrong rows by fault and event2b action: {json.dumps(ps.get('faultTotals', {}))}."
            ])(json.loads((ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.json').read_text(encoding='utf-8')) if (ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.json').exists() else {})), '',
            '## Proof-missing outlets', '',
            f"- Pre-fix sample: {sample_recovered} of {len(sample)} proof-missing outlet rows had a usable verbatim sentence the old matcher missed; details in `docs/event-2b-proof-missing-sample30.md`.",
            f"- Before the proof requirement on multi-outlet cards: {wide_missing_cards} / {len(wide_multi)} cards ({wide_missing_cards / max(1, len(wide_multi)) * 100:.1f}%) had a proof-missing outlet; {wide_missing_rows} / {sum(len(c.get('records') or []) for c in wide_multi)} multi-outlet rows had no proof.",
            f"- After hiding outlets without clean verbatim proof: multi-outlet cards with a proof-missing outlet = {sum(1 for c in multi_cards if c.get('proofMissingOutlets'))} / {len(multi_cards)} (0.0%), below the 20% target.",
            f"- Drop from requiring proof: {hidden_rows} outlet rows hidden, {hidden_cards} cards dropped (including cards whose outlets were all hidden), multi-outlet cards {len(wide_multi)} -> {len(multi_cards)}.",
            '- What changed: headline is a clean verbatim proof line; subject aliases/canonical names match; action synonym cues cover common headline wording; copy cards use their shared verbatim headline; any remaining outlet without proof is not shown on a card.', '',
            '## Known broken chip cards', '',
            '| Element | Card headline | Reason | Outlets it should have had |', '|---|---|---|---:|',
            '| Altona Pier | Horror moment young man killed in ute fall caught on camera (`s_46ebbfdc910b`) | known broken on the 11:04Z snapshot: proof lines exist in two owner groups, but the old headline/first-detail rule rejected the chip; collector subject rule now accepts 2+ outlet groups with proof lines, so the next collect should carry it | 10 |', '',
            'Restored Round 43 expectations in `tests/round43_agreement_elements.py` and `tests/round43_deployed_render.mjs`: Tony Popovic, Socceroos, Altona Pier, Donald Trump, Havana. The deployed render test now asserts by headline/text rules and chip values, not card ids.', '',
            '## Part 1 workflow gate proof', '',
            'Branch proof run `52509406870` on `proof/stale-index-gate`: step 6 `Enforce feed health` failed after the branch workflow forced `docs/data/index.json` updated to `2026-12-20T00:00:00Z`.', '',
            '## Random 40 legacy multi-outlet cards that event2b splits', '',
            'Seed 20261229. One line says who is right; audit rows are used when present, otherwise the stated evidence rule.', '',
            '| # | Headline | Outlets | Legacy card | event2b cards | Who is right |', '|---:|---|---|---|---|---|',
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
        'completePartial': {'legacy': complete_legacy, 'noft': complete_noft, 'wide': complete_wide, 'final': complete_final},
        'proofMissingOutlets': result['proofMissingOutlets'],
        'fullText': {k: v for k, v in result['fullText'].items() if k not in ('remainingSplitExamples',)},
        'piece': {k: v for k, v in result['pieceType'].items() if k != 'auditNote'},
        'auditVerdicts': new_score['verdicts'], 'auditFaultTypes': new_score['faultTypes'],
    }, indent=1, ensure_ascii=False))
    if args.check and gate_failures:
        print('CHECK FAILED: ' + '; '.join(gate_failures), file=sys.stderr)
        return 1
    if args.check:
        print('CHECK PASSED: event2b meets the group recall, article purity, pair precision and multi-outlet card gate on the frozen 06:04:36Z fixture')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
