#!/usr/bin/env python3
"""Round 14 tests: pairwise component check, body split and card gate."""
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
import split_mixed_cards as SPLIT  # noqa: E402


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


def chain_cards():
    a = make_rec(
        'ca', 'smh', 'Alice Jones speaks after inquiry',
        'Alice Jones gave evidence today.', ents=[
            ('person', 'alice_jones')])
    b = make_rec(
        'cb', 'theage', 'Alice Jones and Bob Brown respond',
        'Alice Jones and Bob Brown spoke today.', ents=[
            ('person', 'alice_jones'), ('person', 'bob_brown')])
    c = make_rec(
        'cc', 'heraldsun', 'Bob Brown leaves hearing',
        'Bob Brown left the hearing today.', ents=[
            ('person', 'bob_brown')])
    cards = [make_card('a', [a]), make_card('b', [b]), make_card('c', [c])]
    ctx = ES.prepare_context(cards, {})
    feats, _ = ES.build_candidate_pairs(ctx)
    ce, _ = PW.card_edges_for_mode(
        ctx, cards, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD, body_mode='none')
    return cards, ctx, feats, ce


def test_clique_rejects_pair_that_only_chains_through_middle_article():
    cards, ctx, feats, ce = chain_cards()
    w, b, th = ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS, ES.ROUND11_THRESHOLD
    assert ce[(0, 1)]['score'] >= th, ce.get((0, 1))
    assert ce[(1, 2)]['score'] >= th, ce.get((1, 2))
    ac = ce.get((0, 2))
    assert ac is None or ac['score'] < th, ac
    kept, split, st = PW.verify_component(
        [0, 1, 2], ce, th, base_cards=cards, enforce_card_gate=True)
    assert split, st
    assert not (0 in kept and 2 in kept), (kept, split, st)
    assert st['seed'] == 0, st
    assert 2 in split, st


def test_clique_refuses_two_hop_chain():
    a = make_rec(
        'ha', 'smh', 'Alice Jones speaks after inquiry',
        'Alice Jones gave evidence today.', ents=[
            ('person', 'alice_jones')])
    b = make_rec(
        'hb', 'theage', 'Alice Jones and Bob Brown respond',
        'Alice Jones and Bob Brown spoke today.', ents=[
            ('person', 'alice_jones'), ('person', 'bob_brown')])
    c = make_rec(
        'hc', 'heraldsun', 'Bob Brown and Carol White appear',
        'Bob Brown and Carol White spoke today.', ents=[
            ('person', 'bob_brown'), ('person', 'carol_white')])
    d = make_rec(
        'hd', 'courier', 'Carol White leaves hearing',
        'Carol White left the hearing today.', ents=[
            ('person', 'carol_white')])
    cards = [make_card(str(i), [r]) for i, r in enumerate((a, b, c, d))]
    ctx = ES.prepare_context(cards, {})
    feats, _ = ES.build_candidate_pairs(ctx)
    ce, _ = PW.card_edges_for_mode(
        ctx, cards, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD, body_mode='none')
    th = ES.ROUND11_THRESHOLD
    assert ce[(0, 1)]['score'] >= th, ce.get((0, 1))
    assert ce[(1, 2)]['score'] >= th, ce.get((1, 2))
    assert ce[(2, 3)]['score'] >= th, ce.get((2, 3))
    for skip in ((0, 2), (0, 3), (1, 3)):
        row = ce.get(skip)
        assert row is None or row['score'] < th, (skip, row)
    kept, split, st = PW.verify_component(
        [0, 1, 2, 3], ce, th, base_cards=cards, enforce_card_gate=True)
    assert split, st
    assert len(kept) <= 2, (kept, split, st)
    assert not (0 in kept and 3 in kept), (kept, split, st)
    assert kept == [0, 1], (kept, split, st)
    assert 2 in split and 3 in split, (kept, split, st)


def test_body_split_signal_is_never_required_for_pair_to_score():
    a = make_rec(
        'bs1', 'smh',
        'Data breach exposes customer records at hardware retailer',
        'The breach affected customers in Sydney.',
        place='sydney', action='data_breach')
    b = make_rec(
        'bs2', 'theage',
        'Customer records exposed in data breach at hardware retailer',
        'Customers in Sydney had records exposed in the breach.',
        place='sydney', action='data_breach')
    cards = [make_card('a', [a]), make_card('b', [b])]
    ctx = ES.prepare_context(cards, {})
    feats, _ = ES.build_candidate_pairs(ctx)
    w, bias, th = ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS, ES.ROUND11_THRESHOLD
    base = PW.pair_with_body_mode(
        ctx, feats, 'bs1', 'bs2', w, bias, body_ctx=None,
        body_mode='none')
    assert base['score'] >= th, base
    empty_ctx = NB.prepare_body_context(ctx, {})
    for mode in ('split', 'full'):
        res = PW.pair_with_body_mode(
            ctx, feats, 'bs1', 'bs2', w, bias, body_ctx=empty_ctx,
            body_mode=mode)
        assert res['blockedByBodySplit'] is False, res
        assert res['score'] == base['score'], (mode, res, base)
        assert PW.direct_pair_test(
            ctx, feats, 'bs1', 'bs2', w, bias, th,
            body_ctx=empty_ctx, body_mode=mode) is True


def test_split_components_keep_card_gate_at_zero_bad():
    cards, ctx, feats, _ce = chain_cards()
    merged, info = PW.merge_round14(
        cards, ctx, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD, body_mode='none', pairwise=True)
    assert info['componentsSplit'] >= 1, info
    bad = 0
    for card in merged:
        recs = [r for r in (card.get('records') or [])
                if r.get('articleLink')]
        if len(recs) < 2:
            continue
        cf = SPLIT.card_fields(recs)
        if (not SPLIT.actions_compatible(cf['actions'])
                or not SPLIT.objects_related(cf['objects'])
                or not SPLIT.places_share_chain(cf['places'])):
            bad += 1
    assert bad == 0, (bad, merged)
    assert len({r['articleLink'] for c in merged
                for r in c.get('records') or []}) == 3


def main():
    test_clique_rejects_pair_that_only_chains_through_middle_article()
    test_clique_refuses_two_hop_chain()
    test_body_split_signal_is_never_required_for_pair_to_score()
    test_split_components_keep_card_gate_at_zero_bad()
    print('REVIEW25_PAIRWISE_CHECK_PASS 4 cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
