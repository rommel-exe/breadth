#!/usr/bin/env python3
"""Round 13 tests: body evidence additive/split and one-hop triad support."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import review25_evidence_score as ES  # noqa: E402
import review25_new_evidence as NB  # noqa: E402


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


def merged_groups(cards):
    return [[r.get('articleLink') for r in c.get('records') or []]
            for c in cards]


def test_body_evidence_is_never_required_no_body_scores_identically():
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
    cards = [make_card('c1', [a]), make_card('c2', [b])]
    ctx = ES.prepare_context(cards, {})
    feats, _ = ES.build_candidate_pairs(ctx)
    key = ES._keypair('nb1', 'nb2')
    f = feats[key]
    # One side has a body, the other side has none: still no body evidence.
    rows = {'nb2': {
        'link': 'nb2', 'status': 'ok',
        'text': 'The data breach in Sydney exposed customer records. '
                'Investigators in Sydney are examining the system. '
                'The breach affected Sydney customers.'}}
    bctx = NB.prepare_body_context(ctx, rows)
    ev = NB.body_pair_evidence(ctx, bctx, 'nb1', 'nb2')
    assert ev['bothBodies'] is False, ev
    assert ev['split'] is None, ev
    f2 = NB.enhanced_feature_dict(f, ev)
    assert f2 == f, (f, f2)
    s0 = ES.score_feature_dict(f, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS)
    s1 = ES.score_feature_dict(f2, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS)
    assert s0 == s1, (s0, s1)
    assert s0 >= ES.ROUND11_THRESHOLD, (s0, f)
    base, _ = NB.merge_round13(
        ctx, cards, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD)
    with_body, _ = NB.merge_round13(
        ctx, cards, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD, body_ctx=bctx, use_body=True)
    assert merged_groups(base) == [['nb1', 'nb2']], merged_groups(base)
    assert merged_groups(with_body) == [['nb1', 'nb2']], \
        merged_groups(with_body)


def test_triad_refuses_when_third_article_is_digest():
    ents = [('person', 'john_smith'), ('organisation', 'bunnings')]
    a = make_rec(
        'da', 'smh', 'John Smith charged after inquiry',
        'Prosecutors charged John Smith over the Bunnings inquiry.',
        ents=ents, action='business')
    b = make_rec(
        'db', 'theage', 'Club signs John Smith deal',
        'Bunnings confirmed John Smith signed the contract.',
        ents=ents, action='business')
    digest_c = make_rec(
        'dc', 'heraldsun',
        '10 things to know about John Smith and Bunnings',
        'John Smith and Bunnings feature in this list of ten items.',
        ents=ents, action='business')
    normal_c = make_rec(
        'dn', 'heraldsun', 'John Smith leaves Bunnings board',
        'Bunnings said John Smith left the board this week.',
        ents=ents, action='business')
    for c, expect_non_event in ((digest_c, True), (normal_c, False)):
        cards = [make_card('a', [a]), make_card('b', [b]),
                 make_card('c', [c])]
        ctx = ES.prepare_context(cards, {})
        feats, _ = ES.build_candidate_pairs(ctx)
        f = feats.get(ES._keypair('da', 'db'))
        if f is not None:
            s = ES.score_feature_dict(
                f, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS)
            assert s < ES.ROUND11_THRESHOLD, (s, f)
        is_non_event = ('dc' if c is digest_c else 'dn') in ctx['non_event']
        assert is_non_event is expect_non_event, (
            c['articleLink'], ctx['non_event'])
        bctx = NB.prepare_body_context(ctx, {})
        support, info = NB.triad_support_map(ctx, body_ctx=bctx)
        pair = (0, 1)
        if expect_non_event:
            assert pair not in support, (pair, support, info)
            merged, minfo = NB.merge_round13(
                ctx, cards, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
                ES.ROUND11_THRESHOLD, use_triad=True)
            groups = merged_groups(merged)
            assert all(len(g) == 1 for g in groups), groups
        else:
            assert pair in support, (pair, support, info)
            assert support[pair]['linkC'] == 'dn', support[pair]
            assert support[pair]['outletC'] == 'heraldsun', support[pair]


def test_triad_cannot_chain_past_one_hop():
    # Key a: cards 0,1,2; key b: cards 1,2,3.  Triads 0-1 and 1-3 exist,
    # but 0-3 shares no key with any third article, so triad evidence is one
    # hop only and does not support 0-3.
    a = make_rec('ca', 'smh', 'Alice Jones speaks after inquiry',
                 'Alice Jones gave evidence today.', ents=[
                     ('person', 'alice_jones')])
    b = make_rec('cb', 'theage', 'Alice Jones and Bob Brown named',
                 'Alice Jones and Bob Brown appeared today.', ents=[
                     ('person', 'alice_jones'), ('person', 'bob_brown')])
    c = make_rec('cc', 'heraldsun', 'Alice Jones and Bob Brown respond',
                 'Alice Jones and Bob Brown spoke today.', ents=[
                     ('person', 'alice_jones'), ('person', 'bob_brown')])
    d = make_rec('cd', 'courier', 'Bob Brown leaves hearing',
                 'Bob Brown left the hearing today.', ents=[
                     ('person', 'bob_brown')])
    cards = [make_card('0', [a]), make_card('1', [b]),
             make_card('2', [c]), make_card('3', [d])]
    ctx = ES.prepare_context(cards, {})
    bctx = NB.prepare_body_context(ctx, {})
    support, info = NB.triad_support_map(ctx, body_ctx=bctx)
    assert (0, 1) in support, (support, info)
    assert (1, 3) in support, (support, info)
    assert (0, 3) not in support, (support.get((0, 3)), info)
    # Every support example is a genuine three-article triad from three
    # distinct cards/outlets; no support example for 0-3 exists to chain on.
    for pair, sup in support.items():
        assert sup['linkA'] != sup['linkB'] != sup['linkC'], sup
        assert len({sup['outletA'], sup['outletB'], sup['outletC']}) == 3, \
            sup
        assert sup['outletC'] not in (sup['outletA'], sup['outletB']), sup


def test_body_topic_disagreement_splits_pair_score_would_join():
    a = make_rec(
        'ba', 'smh',
        'Data breach exposes customer records at hardware retailer',
        'The breach affected customers in Sydney.',
        place='sydney', action='data_breach')
    b = make_rec(
        'bb', 'theage',
        'Customer records exposed in data breach at hardware retailer',
        'Customers in Sydney had records exposed in the breach.',
        place='sydney', action='data_breach')
    cards = [make_card('a', [a]), make_card('b', [b])]
    ctx = ES.prepare_context(cards, {})
    feats, _ = ES.build_candidate_pairs(ctx)
    key = ES._keypair('ba', 'bb')
    s = ES.score_feature_dict(
        feats[key], ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS)
    assert s >= ES.ROUND11_THRESHOLD, (s, feats[key])
    base, _ = NB.merge_round13(
        ctx, cards, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD)
    assert merged_groups(base) == [['ba', 'bb']], merged_groups(base)
    rows = {
        'ba': {
            'link': 'ba', 'status': 'ok',
            'text': 'The data breach in Sydney exposed customer records. '
                    'Investigators in Sydney are examining the system. '
                    'The breach affected Sydney customers.'},
        'bb': {
            'link': 'bb', 'status': 'ok',
            'text': 'The data breach in Melbourne exposed customer records. '
                    'Investigators in Melbourne are examining the system. '
                    'The breach affected Melbourne customers.'},
    }
    bctx = NB.prepare_body_context(ctx, rows)
    ev = NB.body_pair_evidence(ctx, bctx, 'ba', 'bb')
    assert ev['bothBodies'] is True, ev
    assert ev['split'] == 'topic_place_conflict', ev
    merged, info = NB.merge_round13(
        ctx, cards, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD, body_ctx=bctx, use_body=True)
    groups = merged_groups(merged)
    assert all(len(g) == 1 for g in groups), (groups, info)
    assert info['blockedByBodySplit'] >= 1, info


def main():
    test_body_evidence_is_never_required_no_body_scores_identically()
    test_triad_refuses_when_third_article_is_digest()
    test_triad_cannot_chain_past_one_hop()
    test_body_topic_disagreement_splits_pair_score_would_join()
    print('REVIEW25_NEW_EVIDENCE_PASS 4 cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
