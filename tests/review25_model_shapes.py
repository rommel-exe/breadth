#!/usr/bin/env python3
"""Round 12 model-shape tests: cluster support, group split, org-only, audit."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import review25_evidence_score as ES  # noqa: E402
import review25_model_shapes as MS  # noqa: E402


def make_rec(link, outlet, title, summary, *, place=None, action='data_breach',
             pub='2026-12-29T00:00:00Z', extra_places=None):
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
        '_identityEntities': [],
    }
    if place:
        rec['place'] = {'type': 'place', 'key': place,
                        'text': place.replace('_', ' ').title()}
    if extra_places:
        # record_place_keys reads _eventFields placeLocality/placeRegion.
        rec['_eventFields'] = dict(fields)
        rec['_eventFields']['placeLocality'] = extra_places[0]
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


def merged_links(cards):
    return [[r.get('articleLink') for r in c.get('records') or []]
            for c in cards]


def test_cluster_support_refuses_lone_edge():
    # Strong shared headline anchor only: one signal family and no triangle.
    a = make_rec(
        'lone1', 'smh', 'Lumina faces union vote at sites',
        'Workers will ballot on a pay offer.', action='business')
    b = make_rec(
        'lone2', 'theage', 'Lumina names new chair for board',
        'Directors picked a new leader this week.', action='business')
    cards = [make_card('c1', [a]), make_card('c2', [b])]
    ctx = ES.prepare_context(cards, {})
    feats, _stats = ES.build_candidate_pairs(ctx)
    key = ('lone1', 'lone2')
    f = feats.get(key)
    assert f is not None, feats
    families = MS.signal_families(f)
    assert families == {'anchor'}, (families, f)
    score = ES.score_feature_dict(f, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS)
    assert score >= ES.ROUND11_THRESHOLD, (score, f)
    # The old pairwise rule would accept the lone edge.
    pairwise = ES.merge_cards_evidence(
        cards=cards, ctx=ctx, candidate_feats=feats,
        weights=ES.ROUND11_WEIGHTS, bias=ES.ROUND11_BIAS,
        threshold=ES.ROUND11_THRESHOLD)
    assert len(pairwise) == 1, merged_links(pairwise)
    # Cluster support refuses it: no third card/triangle and only one family.
    merged, info = MS.cluster_support_merge(
        cards, ctx, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD, mode='triangles_or_families')
    assert len(merged) == 2, merged_links(merged)
    assert info['clusterSupport']['refusedLone'] >= 1, info


def test_group_scoring_splits_group_with_one_conflicting_place():
    # A is Sydney only; B carries Sydney and Melbourne; C is Melbourne only.
    # A-B and B-C are individually compatible, but A-C conflict by place.
    a = make_rec(
        'ga', 'smh', 'Harbour ferry strike disrupts Sydney commuters',
        'Ferry workers in Sydney stopped services during the morning peak.',
        place='sydney', action='transport')
    b = make_rec(
        'gb', 'theage', 'Ferry strike disrupts Sydney commuters',
        'Ferry workers in Sydney stopped services during the morning peak.',
        place='sydney', action='transport', extra_places=['melbourne'])
    c = make_rec(
        'gc', 'heraldsun', 'Ferry strike disrupts Melbourne commuters',
        'Ferry workers in Melbourne stopped services during the morning peak.',
        place='melbourne', action='transport')
    cards = [make_card('a', [a]), make_card('b', [b]), make_card('c', [c])]
    ctx = ES.prepare_context(cards, {})
    # Check the setup: Sydney-Melbourne conflict across A and C, compatible
    # edges A-B and B-C.
    f_ab, fl_ab = ES.pair_feature_dict(ctx, 'ga', 'gb')
    f_bc, fl_bc = ES.pair_feature_dict(ctx, 'gb', 'gc')
    f_ac, fl_ac = ES.pair_feature_dict(ctx, 'ga', 'gc')
    assert fl_ab['specificPlaceConflict'] is False, (f_ab, fl_ab)
    assert fl_bc['specificPlaceConflict'] is False, (f_bc, fl_bc)
    assert fl_ac['specificPlaceConflict'] is True, (f_ac, fl_ac)
    merged, info = MS.group_score_merge(
        cards, ctx, ES.build_candidate_pairs(ctx)[0],
        ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS, ES.ROUND11_THRESHOLD)
    groups = merged_links(merged)
    assert any('ga' in g and 'gc' in g for g in groups) is False, groups
    assert info['groupScoring']['splitByConflict'] >= 1, info


def test_organisation_only_pair_refused():
    # Round 12 found 0 colour-pure org-only wrong pairs (all shared-org wrong
    # pairs also had person/place/anchor evidence).  The org-only shape is
    # still refused because shared_organisation has weight -1.989.
    a = make_rec(
        'org1', 'smh', 'Retailer faces union vote at stores',
        'Bunnings workers will vote on a pay deal.', action='business')
    b = make_rec(
        'org2', 'theage', 'Company names new chair for board',
        'Bunnings has appointed a new chair this week.', action='business')
    cards = [make_card('c1', [a]), make_card('c2', [b])]
    ctx = ES.prepare_context(cards, {})
    feats, _stats = ES.build_candidate_pairs(ctx)
    f = feats.get(('org1', 'org2'))
    assert f is not None, feats
    assert f['shared_organisation'] == 1.0, f
    assert f['shared_named_person'] == 0.0, f
    assert f['shared_specific_place'] == 0.0, f
    score = ES.score_feature_dict(f, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS)
    assert score < ES.ROUND11_THRESHOLD, (score, f)
    merged = ES.merge_cards_evidence(
        cards=cards, ctx=ctx, candidate_feats=feats,
        weights=ES.ROUND11_WEIGHTS, bias=ES.ROUND11_BIAS,
        threshold=ES.ROUND11_THRESHOLD)
    assert len(merged) == 2, merged_links(merged)
    cm, _info = MS.cluster_support_merge(
        cards, ctx, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD)
    gm, _ginfo = MS.group_score_merge(
        cards, ctx, feats, ES.ROUND11_WEIGHTS, ES.ROUND11_BIAS,
        ES.ROUND11_THRESHOLD)
    assert len(cm) == 2 and len(gm) == 2, (merged_links(cm),
                                            merged_links(gm))


def test_unreached_no_evidence_pair_reported_and_kept_in_denominator():
    path = ROOT / 'docs' / 'review25-unreached-pairs.json'
    assert path.exists(), path
    doc = json.loads(path.read_text())
    assert doc['truthTotal'] == 163, doc['truthTotal']
    assert doc['unreachedCount'] == 72, doc['unreachedCount']
    assert doc['acceptedByBestModel'] + doc['unreachedCount'] == 163
    counts = doc['classCounts']
    assert sum(counts.values()) == 72, counts
    assert counts['no_evidence'] >= 1, counts
    ne = [r for r in doc['rows'] if r['class'] == 'no_evidence']
    assert len(ne) == counts['no_evidence'], (len(ne), counts)
    row40 = [r for r in doc['rows'] if r['idx'] == 40]
    assert len(row40) == 1, row40
    r = row40[0]
    assert r['class'] == 'no_evidence', r
    assert r['neededField'] and 'fieldExistsInRepo' in r, r
    assert r['truthLabel'] == 'same_event', r
    # The report keeps the denominator explicit, not dropping unknown rows.
    md = (ROOT / 'docs' / 'review25-unreached-pairs.md').read_text()
    assert 'unreached denominator = 72' in md, md[:500]


def main():
    test_cluster_support_refuses_lone_edge()
    test_group_scoring_splits_group_with_one_conflicting_place()
    test_organisation_only_pair_refused()
    test_unreached_no_evidence_pair_reported_and_kept_in_denominator()
    print('REVIEW25_MODEL_SHAPES_PASS 4 cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
