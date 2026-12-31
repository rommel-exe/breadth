#!/usr/bin/env python3
"""Round 15 tests: star, connector cap, field contradiction, body not required."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import review25_evidence_score as ES  # noqa: E402
import review25_new_evidence as NB  # noqa: E402
import review25_pairwise_check as PW  # noqa: E402
import review25_pairwise_widen as W15  # noqa: E402


def make_rec(link, outlet, title, summary, *, place=None, ents=None,
             action='business', pub='2026-12-29T00:00:00Z'):
    fields = E.extract_event_fields(title, summary, pub)
    rec = {
        'articleLink': link,
        'outlet': outlet,
        'outletName': outlet,
        'title': title,
        'summary': summary,
        'published': pub,
        'action': action,
        'pieceType': 'straight_news',
        '_eventFields': fields,
        '_identityEntities': list(ents or []),
    }
    if place:
        rec['place'] = {'type': 'place', 'key': place,
                        'text': place.replace('_', ' ').title()}
    return rec


def make_card(cid, recs):
    return {
        'id': cid,
        'records': recs,
        'outlets': sorted({r['outlet'] for r in recs}),
        'articleCount': len(recs),
        'action': recs[0].get('action'),
        'headline': recs[0].get('title'),
    }


def test_weak_hub_link_through_high_degree_article_is_refused():
    names = ['Alice Alpha', 'Bob Beta', 'Carol Gamma', 'David Delta',
             'Emma Epsilon', 'Frank Zeta', 'Grace Eta', 'Henry Theta',
             'Ivy Iota', 'Jack Kappa']
    hub = make_rec(
        'hub', 'smh', 'Inquiry hears ten separate witnesses',
        'Witnesses ' + ', '.join(names) + ' gave evidence today.')
    cards = [make_card('hub', [hub])]
    for i, name in enumerate(names):
        leaf = make_rec(
            'leaf%d' % i, 'theage' if i % 2 else 'heraldsun',
            '%s gives evidence' % name,
            '%s spoke today.' % name)
        cards.append(make_card('leaf%d' % i, [leaf]))
    ctx = ES.prepare_context(cards, {})
    feats, _ = ES.build_candidate_pairs(ctx)
    merged, info = W15.merge_round15(
        cards, ctx, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD, variant='B_connector', body_mode='none')
    links = [[r['articleLink'] for r in c.get('records') or []]
             for c in merged]
    assert info['hubCards'] >= 1, info
    assert info['componentsSplit'] >= 1, info
    assert info['hubConnectorRefusals'] >= 1, info
    assert all(len(g) == 1 for g in links), links


def test_field_contradiction_splits_component():
    a = make_rec(
        'fa', 'smh', 'Data breach affects Sydney customers',
        'Alice Jones said customer records were exposed in a data breach in Sydney.',
        place='sydney', action='data_breach')
    b = make_rec(
        'fb', 'theage', 'Data breach affects Sydney customers',
        'Bob Brown said customer records were exposed in a data breach in Sydney.',
        place='sydney', action='data_breach')
    cards = [make_card('a', [a]), make_card('b', [b])]
    ctx = ES.prepare_context(cards, {})
    fields = W15.card_field_sets(cards, ctx)
    reasons = W15.field_contradiction_reasons(0, 1, fields)
    assert 'person' in reasons, (reasons, fields)
    feats, _ = ES.build_candidate_pairs(ctx)
    merged, info = W15.merge_round15(
        cards, ctx, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD, variant='A_star', body_mode='none')
    links = [[r['articleLink'] for r in c.get('records') or []]
             for c in merged]
    assert info['fieldContradictionSplits'] >= 1, info
    assert all(len(g) == 1 for g in links), links


def test_connector_cap_stops_fourth_join_by_one_article():
    card0 = make_card('0', [make_rec(
        'c0', 'smh', 'Seed report on the inquiry',
        'The inquiry continued today.')])
    cards = [card0]
    for i in range(1, 5):
        cards.append(make_card(str(i), [make_rec(
            'c%d' % i, 'theage', 'Leaf report %d on inquiry' % i,
            'Report %d on the inquiry today.' % i)]))
    ce = {}
    for i in range(1, 5):
        ce[(0, i)] = {
            'score': 2.5, 'la': 'c0', 'lb': 'c%d' % i,
            'features': {}, 'families': {'anchor'}, 'body': None,
        }
    fields = [{'places': set(), 'persons': set(), 'days': set(),
               'actions': set()} for _ in cards]
    kept, split, st = W15.verify_component_widened(
        [0, 1, 2, 3, 4], ce, ES.ROUND11_THRESHOLD, fields, set(),
        cards, 'B_connector', enforce_card_gate=True)
    assert kept == [0, 1, 2, 3], (kept, split, st)
    assert split == [4], (kept, split, st)
    assert st['connectorCapRefusals'] == 1, st
    assert st['connectorUsed'] == {'0': 3}, st


def test_no_row_requires_body_text_to_score():
    a = make_rec(
        'nb1', 'smh',
        'Data breach exposes customer records at hardware retailer',
        'The breach affected customers in Sydney.',
        place='sydney', action='data_breach')
    b = make_rec(
        'nb2', 'theage',
        'Customer records exposed in data breach at hardware retailer',
        'Customers in Sydney had records exposed in the breach.',
        place='sydney', action='data_breach')
    cards = [make_card('a', [a]), make_card('b', [b])]
    ctx = ES.prepare_context(cards, {})
    feats, _ = ES.build_candidate_pairs(ctx)
    w, bias, th = ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS, ES.ROUND11_THRESHOLD
    base = PW.pair_with_body_mode(
        ctx, feats, 'nb1', 'nb2', w, bias, body_ctx=None,
        body_mode='none')
    assert base['score'] >= th, base
    empty_ctx = NB.prepare_body_context(ctx, {})
    for mode in ('split', 'full'):
        res = PW.pair_with_body_mode(
            ctx, feats, 'nb1', 'nb2', w, bias, body_ctx=empty_ctx,
            body_mode=mode)
        assert res['blockedByBodySplit'] is False, res
        assert res['score'] == base['score'], (mode, res, base)
    for variant in ('A_star', 'B_connector', 'C_clique'):
        m_off, _ = W15.merge_round15(
            cards, ctx, feats, w, bias, th, variant=variant,
            body_mode='none')
        m_full, _ = W15.merge_round15(
            cards, ctx, feats, w, bias, th, variant=variant,
            body_ctx=empty_ctx, body_mode='full')
        g_off = sorted(sorted(r['articleLink'] for r in c.get('records') or [])
                       for c in m_off)
        g_full = sorted(sorted(r['articleLink'] for r in c.get('records') or [])
                        for c in m_full)
        assert g_off == g_full == [['nb1', 'nb2']], (
            variant, g_off, g_full)


def main():
    test_weak_hub_link_through_high_degree_article_is_refused()
    test_field_contradiction_splits_component()
    test_connector_cap_stops_fourth_join_by_one_article()
    test_no_row_requires_body_text_to_score()
    print('REVIEW25_PAIRWISE_WIDEN_PASS 4 cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
