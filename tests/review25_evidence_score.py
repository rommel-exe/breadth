#!/usr/bin/env python3
"""Round 11 evidence-score behaviour tests (not wired; report only)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import review25_evidence_score as ES  # noqa: E402


def make_rec(link, outlet, title, summary, *, place=None, ents=None,
             action='data_breach', pub='2026-12-29T00:00:00Z'):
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


def merged_links(cards, ctx, feats):
    merged = ES.merge_cards_evidence(
        cards=cards, ctx=ctx, candidate_feats=feats,
        weights=ES.ROUND11_WEIGHTS, bias=ES.ROUND11_BIAS,
        threshold=ES.ROUND11_THRESHOLD)
    return [[r.get('articleLink') for r in c.get('records') or []]
            for c in merged]


def report_card():
    return make_card('report', [make_rec(
        'rep1', 'smh',
        'Bunnings data breach affects Sydney customers',
        'Bunnings said customer records were exposed in a data breach in Sydney.',
        place='sydney', action='data_breach')])


def test_list_articles_never_join_report():
    # "10 things", "time capsule" and "quiz" are all non-event list items.
    list_titles = [
        '10 things to know about the Bunnings data breach',
        'Time capsule: the Bunnings data breach in Sydney',
        'Quiz: how much do you know about the Bunnings data breach?',
    ]
    for i, title in enumerate(list_titles):
        lr = make_rec(
            'list%d' % i, 'newscomau', title,
            'Bunnings said customer records were exposed in a data breach in Sydney.',
            place='sydney', action='data_breach')
        cards = [report_card(), make_card('list%d' % i, [lr])]
        ctx = ES.prepare_context(cards, {})
        assert lr['articleLink'] in ctx['non_event'], title
        feats, _stats = ES.build_candidate_pairs(ctx)
        assert not feats, (title, feats)
        links = merged_links(cards, ctx, feats)
        assert len(links) == 2 and all(len(x) == 1 for x in links), title


def test_box_office_story_never_joins_film_review_same_studio():
    # Bunnings is a known organisation alias used here as the shared studio.
    box = make_rec(
        'box1', 'smh',
        'Box office: Bunnings studio tops the Australian chart',
        'Bunnings studio led the weekend box office with a new release.',
        action='business')
    review = make_rec(
        'rev1', 'theage',
        'Film review: Bunnings studio delivers a dull drama',
        'A film review of the new Bunnings studio drama now in cinemas.',
        action='business')
    cards = [make_card('box', [box]), make_card('review', [review])]
    ctx = ES.prepare_context(cards, {})
    feats, _stats = ES.build_candidate_pairs(ctx)
    # It is either a non-event veto or a below-threshold score; never a join.
    for key, f in feats.items():
        if key == ('box1', 'rev1') or key == ('rev1', 'box1'):
            assert f['shared_organisation'] == 1.0, f
        score = ES.score_feature_dict(
            f, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS)
        assert score < ES.ROUND11_THRESHOLD, (key, f, score)
    links = merged_links(cards, ctx, feats)
    assert len(links) == 2 and all(len(x) == 1 for x in links), links


def test_prominent_name_different_specific_places_never_join():
    e = [('person', 'john_smith')]
    a = make_rec(
        'p1', 'smh', 'John Smith wins Sydney open final',
        'John Smith won the Sydney open final in straight sets.',
        place='sydney', ents=e, action='win')
    b = make_rec(
        'p2', 'theage', 'John Smith wins Melbourne open final',
        'John Smith won the Melbourne open final in straight sets.',
        place='melbourne', ents=e, action='win')
    cards = [make_card('c1', [a]), make_card('c2', [b])]
    ctx = ES.prepare_context(cards, {})
    f, flags = ES.pair_feature_dict(ctx, 'p1', 'p2')
    assert flags['specificPlaceConflict'] is True, (f, flags)
    assert f['shared_named_person'] == 1.0, f
    feats, _stats = ES.build_candidate_pairs(ctx)
    assert ('p1', 'p2') not in feats and ('p2', 'p1') not in feats
    links = merged_links(cards, ctx, feats)
    assert len(links) == 2 and all(len(x) == 1 for x in links), links


def test_weak_anchor_strong_text_same_place_joins():
    a = make_rec(
        'j1', 'smh',
        'Data breach exposes customer records at hardware retailer',
        'The breach affected customers in Sydney.',
        place='sydney', action='data_breach')
    b = make_rec(
        'j2', 'theage',
        'Customer records exposed in data breach at hardware retailer',
        'Customers in Sydney had records exposed in the breach.',
        place='sydney', action='data_breach')
    cards = [make_card('c1', [a]), make_card('c2', [b])]
    ctx = ES.prepare_context(cards, {})
    feats, _stats = ES.build_candidate_pairs(ctx)
    f = feats[('j1', 'j2')]
    assert (f['anchor_headline'] == 0 and f['anchor_lede_subject'] == 0
            and f['anchor_repeated'] == 0), f
    assert f['text_similarity'] >= 0.5, f
    assert f['shared_specific_place'] == 1.0, f
    score = ES.score_feature_dict(f, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS)
    assert score >= ES.ROUND11_THRESHOLD, (f, score)
    links = merged_links(cards, ctx, feats)
    assert len(links) == 1 and sorted(links[0]) == ['j1', 'j2'], links


def main():
    test_list_articles_never_join_report()
    test_box_office_story_never_joins_film_review_same_studio()
    test_prominent_name_different_specific_places_never_join()
    test_weak_anchor_strong_text_same_place_joins()
    print('REVIEW25_EVIDENCE_SCORE_PASS 4 cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
