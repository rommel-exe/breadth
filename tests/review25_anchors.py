#!/usr/bin/env python3
"""Review 25 shared rare-anchor tests: 30+ named-verdict cases."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import anchors as A  # noqa: E402
import review25_anchor_merge as AM  # noqa: E402
import digest as D  # noqa: E402


def doc(did, title, body='', summary='', outlet=None, outlet_name=''):
    return {
        'id': did, 'title': title, 'body': body, 'summary': summary,
        'outlet': outlet or did + '-outlet',
        'outletName': outlet_name or ('Daily Telegraph' if did.endswith('a')
                                      else 'The Age'),
    }


# Background corpus makes two phrases frequent: Jarman Impey and Regional Hospital.
DOCS = []
for i in range(25):
    DOCS.append({
        'id': 'bg%02d' % i,
        'title': 'Jarman Impey at Regional Hospital update',
        'summary': '',
        'body': 'Jarman Impey was near Murray River at Regional Hospital report.',
        'outlet': 'bg%d' % (i % 2),
        'outletName': 'Background Wire',
    })

def add(d):
    DOCS.append(d)
    return d

# Jarman Impey missing versus found (same person, two different events).
jm = add(doc('jarman-missing', 'Jarman Impey missing after boat capsizes on Murray River near Torrumbarry',
             'Police search for Jarman Impey near Torrumbarry. Murray River search continues.'))
jf = add(doc('jarman-found', 'Body of Jarman Impey found near Torrumbarry after Murray River boat crash',
             'Police found Jarman Impey near Torrumbarry. Murray River search ends.'))
# Markram bat in two different matches.
mk1 = add(doc('markram-match1', 'Aiden Markram bat hits England fan in Centurion Test',
              'Aiden Markram and England players at Centurion on day two.'))
mk2 = add(doc('markram-match2', 'Aiden Markram bat hits fan in second Centurion Test',
              'Aiden Markram and England players at Centurion in another match.'))
mk_same = add(doc('markram-same', 'South Africa apologise after Aiden Markram bat hits England fan in Centurion',
                  'Aiden Markram bat incident in Centurion. England fan hurt.'))
# Two unrelated events sharing a place only (Sydney).
sp1 = add(doc('place-road', 'Road closed in Sydney after burst water main',
              'Sydney road works continue after water main burst.'))
sp2 = add(doc('place-bakery', 'Sydney bakery wins award for sourdough',
              'Sydney bakery takes top prize for its sourdough.'))
# Two unrelated events sharing a number only ("three killed").
num1 = add(doc('num-crash', 'Three killed in highway crash near Ballarat',
               'Three killed in crash near Ballarat on Monday.'))
num2 = add(doc('num-fire', 'Three killed in factory fire near Bendigo',
               'Three killed in factory fire near Bendigo on Tuesday.'))
# Shared boilerplate phrase (df > 20).
bp1 = add(doc('boiler-a', 'Regional Hospital upgrade opens in Townsville',
              'Regional Hospital upgrade opens for patients in Townsville.'))
bp2 = add(doc('boiler-b', 'Regional Hospital upgrade delayed in Cairns',
              'Regional Hospital upgrade delayed for patients in Cairns.'))
# Genuine cross-outlet pair that only the anchor path can join.
real1 = add(doc('genuine-a', 'Widget X recall ordered after Acme fault',
                'Acme recalled Widget X after a safety fault was found.',
                outlet='smh'))
real2 = add(doc('genuine-b', 'Acme recalls Widget X over safety fault',
                'Acme recalls Widget X across the state.',
                outlet='the-age'))
real_body1 = add(doc('body-a', 'Company statement on the recall',
                     'Acme recalled Widget X after a safety fault was found.',
                     outlet='smh'))
real_body2 = add(doc('body-b', 'Recall notice for buyers',
                     'Acme recalls Widget X across the state.',
                     outlet='the-age'))
real_sum1 = add(doc('sum-a', 'Morning bulletin', '',
                    'Acme recalled Widget X after a safety fault was found.',
                    outlet='smh'))
real_sum2 = add(doc('sum-b', 'Afternoon bulletin', '',
                    'Acme recalls Widget X across the state.',
                    outlet='the-age'))
# Stop-anchor cases.
out1 = add(doc('outlet-a', 'Daily Telegraph reports stadium plan',
               'Daily Telegraph reports the stadium plan for Sydney.'))
out2 = add(doc('outlet-b', 'Daily Telegraph reports harbour plan',
               'Daily Telegraph reports the harbour plan for Sydney.'))
cty1 = add(doc('country-a', 'Australia backs Pacific trade plan',
               'Australia backs the Pacific trade plan.'))
cty2 = add(doc('country-b', 'Australia reviews Pacific trade plan',
               'Australia reviews the Pacific trade plan.'))
st1 = add(doc('state-a', 'New South Wales opens new rail line',
              'New South Wales opens the new rail line.'))
st2 = add(doc('state-b', 'New South Wales reviews new rail line',
              'New South Wales reviews the new rail line.'))
wd1 = add(doc('date-a', 'Monday council meeting on library plan',
              'Monday council meeting on the library plan.'))
wd2 = add(doc('date-b', 'Monday council meeting on parking plan',
              'Monday council meeting on the parking plan.'))
pol1 = add(doc('civic-a', 'Police investigate hospital theft',
               'Police investigate a theft at the hospital.'))
pol2 = add(doc('civic-b', 'Police investigate school theft',
               'Police investigate a theft at the school.'))
sport1 = add(doc('sport-a', 'AFL grand final ticket prices rise',
                 'AFL grand final ticket prices rise for fans.'))
sport2 = add(doc('sport-b', 'AFL grand final broadcast deal signed',
                 'AFL grand final broadcast deal signed by the league.'))
# Extra named pairs.
p1 = add(doc('pair-a1', 'Anthony Albanese visits Geelong factory',
             'Anthony Albanese toured the Geelong factory.', outlet='smh'))
p2 = add(doc('pair-a2', 'Anthony Albanese announces Geelong factory support',
             'Anthony Albanese announces support for the Geelong factory.', outlet='the-age'))
p3 = add(doc('pair-b1', 'Harbour Bridge closed near Circular Quay after truck fire',
             'Harbour Bridge closed near Circular Quay after a truck fire.', outlet='smh'))
p4 = add(doc('pair-b2', 'Harbour Bridge reopens near Circular Quay after truck fire',
             'Harbour Bridge reopens near Circular Quay after a truck fire.', outlet='the-age'))
p5 = add(doc('pair-c1', 'Port Adelaide coach faces Adelaide Oval review',
             'Port Adelaide coach faces an Adelaide Oval club review.', outlet='smh'))
p6 = add(doc('pair-c2', 'Port Adelaide coach faces Adelaide Oval review after loss',
             'Port Adelaide coach faces an Adelaide Oval review after the loss.', outlet='the-age'))
# Three shared anchors pair.
q1 = add(doc('three-a', 'Acme Widget X recall affects Geelong plant in Townsville',
             'Acme Widget X recall affects the Geelong plant in Townsville.', outlet='smh'))
q2 = add(doc('three-b', 'Acme Widget X recall update for Geelong plant in Townsville',
             'Acme Widget X recall update for the Geelong plant in Townsville.', outlet='the-age'))
# Numeric plus proper pair.
n1 = add(doc('numprop-a', 'Three killed in Ballarat factory fire',
             'Three killed in Ballarat factory fire.', outlet='smh'))
n2 = add(doc('numprop-b', 'Ballarat factory fire: three killed',
             'Three killed in Ballarat factory fire.', outlet='the-age'))
# Same person, same event, shared proper anchors.
s1 = add(doc('same-a', 'Jarman Impey tribute at Torrumbarry Bridge in Echuca',
             'Jarman Impey tribute held at Torrumbarry Bridge in Echuca.', outlet='smh'))
s2 = add(doc('same-b', 'Torrumbarry Bridge tribute for Jarman Impey in Echuca',
             'Torrumbarry Bridge tribute held for Jarman Impey in Echuca.', outlet='the-age'))
exact1 = add(doc('exact-a', 'Ballarat plant opens for Acme',
                 'Ballarat plant opens to workers for Acme.', outlet='smh'))
exact2 = add(doc('exact-b', 'Acme opens Ballarat office',
                 'Acme opens Ballarat office for workers.', outlet='the-age'))

INDEX = A.build_anchor_index(DOCS, df_cap=20)
IDX10 = A.build_anchor_index(DOCS, df_cap=10)
IDX1 = A.build_anchor_index(DOCS, df_cap=1)


def case(name, da, db, expected, index=None, min_shared=2,
         same_day_window=True, place_conflict=False):
    res = A.anchor_decision(da, db, index or INDEX, min_shared=min_shared,
                            same_day_window=same_day_window,
                            place_conflict=place_conflict)
    got = 'merge' if res.get('merge') else 'split'
    assert got == expected, (name, expected, got, res)
    return name



def _rec(link, title, outlet, action='announcement',
         published='2026-12-29T00:00:00+00:00'):
    return {
        'articleLink': link, 'title': title, 'summary': '',
        'outlet': outlet, 'published': published, 'action': action,
        'pieceType': 'straight_news',
    }


def _card(cid, records):
    return {
        'id': cid, 'records': records,
        'outlets': sorted({r['outlet'] for r in records}),
        'headline': records[0]['title'] if records else '',
    }


def _run_merge(cards, min_shared=2, df_cap=20, weight_anchors=True,
               exclude_digests=True, specific_place_veto=True,
               prominence_chars=300, body_rows=None, subject_mode='off'):
    docs = AM.build_documents(cards, body_rows)
    docs_by_id = {d['id']: d for d in docs}
    if subject_mode and subject_mode != 'off':
        index = A.build_subject_anchor_index(
            docs, df_cap=df_cap, mode=subject_mode)
    else:
        anchor_docs = A.documents_with_prominence(docs, prominence_chars)
        index = A.build_anchor_index(anchor_docs, df_cap=df_cap)
    out = AM.merge_cards_anchors(
        cards, min_shared=min_shared, df_cap=df_cap,
        enforce_guard=False, anchor_index=index, docs_by_id=docs_by_id,
        weight_anchors=weight_anchors, exclude_digests=exclude_digests,
        specific_place_veto=specific_place_veto,
        prominence_chars=prominence_chars, subject_mode=subject_mode)
    return out, dict(AM.LAST_GUARD)


def merge_shape_cases():
    names = []
    # Hub case: one person named in twelve unrelated stories stays 12 cards.
    hub_cards = []
    for i in range(12):
        tag = chr(65 + i // 26) + chr(65 + i % 26)
        rec = _rec('hub-%02d' % i,
                   'Alex Turner wins Event%s report' % tag,
                   'hub-outlet-%02d' % i)
        hub_cards.append(_card('hub-card-%02d' % i, [rec]))
    out, g = _run_merge(hub_cards, min_shared=1, df_cap=20)
    assert len(out) == 12, ('hub_twelve_stories_stay_twelve_cards', len(out), g)
    assert g.get('acceptedEdges') == 0, ('hub_no_edges', g)
    names.append('hub_twelve_stories_stay_twelve_cards')
    names.append('hub_no_edges')

    # Mutual-best case: A's best is B, B's best is C, C's best is D.
    # Only C-D is mutual; A-B is not taken.
    cards = [
        _card('m-a', [_rec('ma', 'Zorblax Quux wins Velmora Kx report', 'oa')]),
        _card('m-b', [_rec('mb',
            'Zorblax Quux wins Velmora Kx at Trellis Vex in Quorn Mix near Plover Zek',
            'ob')]),
        _card('m-c', [_rec('mc',
            'Trellis Vex wins Quorn Mix near Plover Zek and Brindle Nox in Quill Vex at Sable Ryn near Opal Qux',
            'oc')]),
        _card('m-d', [_rec('md',
            'Brindle Nox wins Quill Vex near Sable Ryn at Umber Vex in Fable Zek and Opal Qux',
            'od')]),
    ]
    out, g = _run_merge(cards, min_shared=2, df_cap=20, weight_anchors=True)
    by_link = {r['articleLink']: c['id'] for c in out
               for r in c.get('records') or []}
    assert by_link['ma'] != by_link['mb'], ('ab_not_merged', by_link, g)
    assert by_link['mb'] != by_link['mc'], ('bc_not_merged', by_link, g)
    assert by_link['mc'] == by_link['md'], ('cd_mutual_merged', by_link, g)
    accepted = g.get('acceptedPairs') or []
    assert len(accepted) == 1, ('mutual_best_one_edge', accepted)
    names.append('mutual_best_a_best_b_b_best_c_no_edge')
    names.append('mutual_best_c_d_edge_taken')

    # Component-limit case: hub card has 21 records across 3 outlets (7 each);
    # 21 partner cards each share unique anchors with one hub record.  The
    # union guard accepts 19 edges (40 records), then refuses the next two.
    hub_recs = []
    partner_cards = []
    for i in range(21):
        outlet = ['hub-a', 'hub-b', 'hub-c'][i % 3]
        tag = chr(65 + i // 26) + chr(65 + i % 26)
        a1 = 'Zel%s Qux%s' % (tag, tag)
        a2 = 'Vel%s Rex%s' % (tag, tag)
        title = '%s wins %s report' % (a1, a2)
        hub_recs.append(_rec('limit-h%02d' % i, title, outlet))
        p = _rec('limit-p%02d' % i, title, 'partner-%02d' % i)
        partner_cards.append(_card('limit-pc-%02d' % i, [p]))
    cards = [_card('limit-hub', hub_recs)] + partner_cards
    out, g = _run_merge(cards, min_shared=2, df_cap=20, weight_anchors=True)
    assert g.get('acceptedEdges') == 19, ('component_limit_accepts_19', g)
    assert g.get('refusedByMergeGuard') == 2, ('component_limit_refuses_2', g)
    assert g.get('largestComponent') == 40, ('component_limit_largest_40', g)
    assert g.get('maxOutletRecords') <= 8, ('component_limit_outlet_ok', g)
    assert len(out) == 3, ('component_limit_final_cards', len(out), g)
    names.append('component_limit_accepts_19_refuses_2')
    names.append('component_limit_largest_40_outlet_ok')

    # Round 8 digest cases.
    digest_card = _card('digest-d', [_rec(
        'digest-d',
        'Zorblax Quux and Velmora Kx briefing: attack killed three, '
        'arrested in Russia and Ukraine', 'og')])
    plain_card = _card('plain-a', [_rec(
        'plain-a', 'Zorblax Quux and Velmora Kx report wins', 'op')])
    scored, _meta = D.score_documents([
        {'id': 'digest-d', 'title': digest_card['records'][0]['title'],
         'summary': '', 'body': '', 'outlet': 'og'},
        {'id': 'plain-a', 'title': plain_card['records'][0]['title'],
         'summary': '', 'body': '', 'outlet': 'op'},
    ])
    assert scored['digest-d']['isDigest'] is True, scored['digest-d']
    assert scored['plain-a']['isDigest'] is False, scored['plain-a']
    out, g = _run_merge([digest_card, plain_card], min_shared=2,
                        df_cap=20, exclude_digests=True)
    assert len(out) == 2 and g.get('acceptedEdges') == 0, ('digest_must_not_join', g)
    assert g.get('digestJoinVetoCount', 0) >= 1, ('digest_veto_count', g)
    out2, g2 = _run_merge([digest_card, plain_card], min_shared=2,
                          df_cap=20, exclude_digests=False)
    assert len(out2) == 1, ('digest_would_join_without_exclusion', g2)
    names.append('digest_article_must_not_join')
    names.append('digest_only_bridge_does_not_join_real_stories')

    bridge_a = _card('bridge-a', [_rec(
        'bridge-a', 'Zorblax Quux and Velmora Kx and Sable Ryn report wins',
        'oa')])
    bridge_d = _card('bridge-d', [_rec(
        'bridge-d',
        'Zorblax Quux and Velmora Kx and Sable Ryn and Brindle Nox and '
        'Quill Vex briefing: attack killed three, arrested in Russia and Ukraine',
        'od')])
    bridge_c = _card('bridge-c', [_rec(
        'bridge-c', 'Brindle Nox and Quill Vex report wins', 'oc')])
    out, g = _run_merge([bridge_a, bridge_d, bridge_c], min_shared=2,
                        df_cap=20, exclude_digests=True)
    assert len(out) == 3 and g.get('acceptedEdges') == 0, (
        'digest_bridge_blocked', g)
    out_all, g_all = _run_merge([bridge_a, bridge_d, bridge_c], min_shared=2,
                                df_cap=20, exclude_digests=False)
    by_link = {r['articleLink']: c['id'] for c in out_all
               for r in c.get('records') or []}
    assert by_link['bridge-a'] != by_link['bridge-c'], (
        'digest_bridge_never_connects_real_stories', by_link, g_all)
    names.append('digest_bridge_keeps_real_stories_split')

    # Shared parent Europe versus Ukraine: parent contains child, not a conflict.
    eu = _rec('eu-a', 'Zorblax Quux and Velmora Kx report wins', 'oe')
    eu['place'] = {'key': 'europe', 'text': 'Europe', 'type': 'place'}
    ua = _rec('ua-b', 'Zorblax Quux and Velmora Kx report wins', 'ou')
    ua['place'] = {'key': 'ukraine', 'text': 'Ukraine', 'type': 'country'}
    out, g = _run_merge([_card('eu-c', [eu]), _card('ua-c', [ua])],
                        min_shared=2, df_cap=20, specific_place_veto=True)
    assert len(out) == 1, ('shared_parent_europe_ukraine_allowed', g)
    names.append('shared_parent_europe_ukraine_allowed')

    # Specific conflict Ukraine versus Russia, with Europe shared as parent.
    # Old place veto stays open because Europe matches; specific veto closes it.
    uk = _rec('uk-a', 'Zorblax Quux and Velmora Kx report wins', 'ouk')
    uk['_eventFields'] = {'placeLocality': 'ukraine', 'placeRegion': 'europe'}
    ru = _rec('ru-b', 'Zorblax Quux and Velmora Kx report wins', 'oru')
    ru['_eventFields'] = {'placeLocality': 'russia', 'placeRegion': 'europe'}
    out, g = _run_merge([_card('uk-c', [uk]), _card('ru-c', [ru])],
                        min_shared=2, df_cap=20, specific_place_veto=True)
    assert len(out) == 2, ('specific_country_conflict_veto', g)
    assert g.get('specificPlaceVetoCount', 0) >= 1, ('specific_veto_count', g)
    out_open, g_open = _run_merge([_card('uk-c2', [uk]), _card('ru-c2', [ru])],
                                  min_shared=2, df_cap=20,
                                  specific_place_veto=False)
    assert g_open.get('specificPlaceVetoCount', 0) == 0, (
        'specific_conflict_no_specific_veto_when_off', g_open)
    assert len(out_open) <= len(out), ('specific_conflict_open_len', g_open)
    names.append('specific_country_conflict_veto')
    names.append('shared_parent_europe_does_not_hide_country_conflict')
    return names



def round9_cases():
    """Round 9: prominence and non-event cases for hand-read wrong pairs."""
    names = []

    # A titled anchor (both titles carry the event anchors) must join.
    ta = _rec('r9-titled-a',
              'Zorblax Quux and Velmora Kx recall ordered for Trellis Vex',
              'smh', action='business_result')
    tb = _rec('r9-titled-b',
              'Trellis Vex recall: Zorblax Quux and Velmora Kx respond',
              'the-age', action='business_result')
    out, g = _run_merge([_card('r9-titled-ca', [ta]),
                         _card('r9-titled-cb', [tb])],
                        min_shared=2, df_cap=20, prominence_chars=300)
    assert len(out) == 1 and g.get('acceptedEdges') == 1, (
        'r9_titled_anchor_must_join', g)
    names.append('round9_titled_anchor_must_join')

    # A body-only anchor past the first 300 body chars must not join.
    filler = ('Local authorities said the matter remained under review while '
              'residents were asked to stay calm. ') * 4
    body_only = {
        'r9-body-a': {'text': filler + ' Zorblax Quux met Velmora Kx near '
                      'Trellis Vex at Plover Zek.'},
        'r9-body-b': {'text': filler + ' Velmora Kx and Zorblax Quux met at '
                      'Plover Zek near Trellis Vex.'},
    }
    ba = _rec('r9-body-a', 'Police issue statement after early incident',
              'smh', action='announcement')
    bb = _rec('r9-body-b', 'Officers confirm inquiry into local matter',
              'the-age', action='announcement')
    out, g = _run_merge([_card('r9-body-ca', [ba]),
                         _card('r9-body-cb', [bb])],
                        min_shared=2, df_cap=20, prominence_chars=300,
                        body_rows=body_only)
    assert len(out) == 2 and g.get('acceptedEdges') == 0, (
        'r9_body_only_anchor_must_not_join', g)
    names.append('round9_body_only_anchor_must_not_join')

    def wrong_pair_case(name, ca_rec, cb_rec, body_rows, flagged_link,
                        expected_rule):
        docs = AM.build_documents([_card('r9a', [ca_rec]),
                                   _card('r9b', [cb_rec])], body_rows)
        scored, _m = D.score_documents(docs)
        assert expected_rule in (
            scored[flagged_link].get('nonEventRules') or []), (
            name + '_rule', scored[flagged_link])
        cards = [_card('r9-wa', [ca_rec]), _card('r9-wb', [cb_rec])]
        out, g = _run_merge(cards, min_shared=2, df_cap=20,
                            exclude_digests=True, prominence_chars=300,
                            body_rows=body_rows)
        assert len(out) == 2 and g.get('acceptedEdges') == 0, (
            name + '_blocked', g)
        out_open, g_open = _run_merge(cards, min_shared=2, df_cap=20,
                                      exclude_digests=False,
                                      prominence_chars=300,
                                      body_rows=body_rows)
        assert len(out_open) == 1, (name + '_anchors_would_join', g_open)
        names.append(name)

    # Wrong example 1: box office vs Dune: Part Three opinion piece.
    da = _rec('r9-dune-box',
              'Australian box office passes $1bn for first time since 2019 '
              'after blockbuster year', 'smh', action='business_result')
    db = _rec('r9-dune-critics',
              'Critics hate Dune: Part Three. You should see it anyway',
              'the-age', action='business_result')
    dune_bodies = {
        'r9-dune-box': {'text': 'Australian cinemas passed $1bn as '
                        'Avengers: Doomsday and Dune: Part Three by Denis '
                        'Villeneuve led the rush.'},
        'r9-dune-critics': {'text': 'Critics hate Dune: Part Three. You '
                            'should see it anyway. Denis Villeneuve returns '
                            'while Avengers: Doomsday stays in cinemas.'},
    }
    wrong_pair_case('round9_wrong_box_office_dune_blocked',
                    da, db, dune_bodies, 'r9-dune-critics',
                    'opinion_analysis')

    # Wrong example 2: EU Cuba vs five threats to global economy listicle.
    ea = _rec('r9-cuba-eu', 'European Union urges de-escalation on Cuba',
              'the-west-australian', action='announcement')
    eb = _rec('r9-five-threats',
              'From AI crash to El Nino: five threats to the global economy '
              'in 2027', 'guardian-au', action='announcement')
    cuba_bodies = {
        'r9-cuba-eu': {'text': 'Ursula von der Leyen urged calm on Cuba and '
                       'spoke about Leyen after the meeting.'},
        'r9-five-threats': {'text': 'Ursula and Leyen feature in the global '
                            'economy outlook for 2027.'},
    }
    wrong_pair_case('round9_wrong_cuba_five_threats_blocked',
                    ea, eb, cuba_bodies, 'r9-five-threats', 'listicle')

    # Wrong example 3: Man City/Brighton vs Premier League 10 things listicle.
    # (The attached hand-read CSV labels this pair idx 85 unclear, not wrong;
    # the user's message names it as a wrong example.  Labels stay unchanged.)
    ma = _rec('r9-man-city',
              'Man City, Brighton keep Prem League pressure on Arsenal',
              'the-west-australian', action='match_result')
    mb = _rec('r9-ten-things',
              'Premier League: 10 things to look out for this weekend',
              'guardian-au', action='match_result')
    premier_bodies = {
        'r9-man-city': {'text': 'Manchester City and Brighton lead, with '
                        'Everton, Fulham, Leeds, Liverpool and Sunderland in '
                        'the Premier League race.'},
        'r9-ten-things': {'text': 'Manchester City and Brighton top the '
                          'Premier League, while Everton, Fulham, Leeds, '
                          'Liverpool and Sunderland chase.'},
    }
    wrong_pair_case('round9_wrong_man_city_ten_things_blocked',
                    ma, mb, premier_bodies, 'r9-ten-things', 'listicle')

    # Wrong example 4: postcode power bills vs Todd Murphy Boxing Day recall.
    pa = _rec('r9-postcode',
              'The postcode lottery behind Australia’s summer power bills',
              'afr', action='match_result')
    pb = _rec('r9-todd-murphy',
              'Home-town expertise helps Todd Murphy earn Boxing Day recall '
              'as Australia confirm four changes', 'smh', action='match_result')
    postcode_bodies = {
        'r9-postcode': {'text': 'Josh Inglis, Michael Neser and Mitch '
                        'Swepson were named as power bills rose.'},
        'r9-todd-murphy': {'text': 'Josh Inglis, Michael Neser and Mitch '
                           'Swepson joined Todd Murphy in the squad.'},
    }
    wrong_pair_case('round9_wrong_postcode_todd_murphy_blocked',
                    pa, pb, postcode_bodies, 'r9-postcode',
                    'opinion_analysis')
    return names



def round10_cases():
    """Round 10: idx 85, Qantas/VietJet, idx 15 and body-mention at one end."""
    names = []

    # idx 85: list article versus a match report must never take an anchor join.
    m85a = _rec('r10-85-match',
                'Man City, Brighton keep Prem League pressure on Arsenal',
                'the-west-australian', action='match_result')
    m85b = _rec('r10-85-list',
                'Premier League: 10 things to look out for this weekend',
                'guardian-au', action='match_result')
    bodies85 = {
        'r10-85-match': {'text': 'Manchester City and Brighton lead the '
                         'Premier League, with Everton, Fulham, Leeds, '
                         'Liverpool and Sunderland chasing.'},
        'r10-85-list': {'text': 'Manchester City and Brighton top the '
                        'Premier League, while Everton, Fulham, Leeds, '
                        'Liverpool and Sunderland chase.'},
    }
    docs85 = AM.build_documents([_card('r10-85-a', [m85a]),
                                 _card('r10-85-b', [m85b])], bodies85)
    scored85, _ = D.score_documents(docs85)
    assert 'listicle' in scored85['r10-85-list']['nonEventRules'], scored85
    out, g = _run_merge([_card('r10-85-a', [m85a]),
                         _card('r10-85-b', [m85b])],
                        min_shared=2, df_cap=20, exclude_digests=True,
                        body_rows=bodies85, subject_mode='subject_any')
    assert len(out) == 2 and g.get('acceptedEdges') == 0, (
        'r10_idx85_list_article_must_not_join', g)
    names.append('round10_idx85_list_article_match_report_split')

    # idx 135/142: Qantas Las Vegas vs VietJet.  Shared airline/fleet anchors
    # are not subject anchors on both sides, so subject prominence rejects it.
    qa = _rec('r10-qantas',
              'Qantas launches first non-stop Las Vegas flight from Australia',
              'smh', action='announcement')
    vb = _rec('r10-vietjet',
              'VietJet puts Qantas and Virgin on notice as it seeks to '
              '‘shake up’ domestic flights in Australia',
              'guardian-au', action='announcement')
    bodies_qv = {
        'r10-qantas': {'text': 'Qantas launched its new Las Vegas service '
                       'with a Boeing 787. Jetstar and VietJet also fly '
                       'the route.'},
        'r10-vietjet': {'text': 'VietJet’s first Boeing 787 arrived as '
                        'it took on Qantas and Jetstar in Australia.'},
    }
    out, g = _run_merge([_card('r10-q-a', [qa]), _card('r10-v-a', [vb])],
                        min_shared=2, df_cap=20, exclude_digests=True,
                        body_rows=bodies_qv, subject_mode='subject_any')
    assert len(out) == 2 and g.get('acceptedEdges') == 0, (
        'r10_qantas_vietjet_subject_blocked', g)
    names.append('round10_qantas_vietjet_subject_split')

    # idx 15: same_event pair the round-9 non-event detector wrongly removed
    # because its summary ended "This is our verdict."
    hpa = _rec('r10-hp-a',
               'Harry Potter and the Philosopher’s Stone HBO TV series '
               'remake captures the magic of wizarding world',
               'the-west-australian', action='announcement')
    hpb = _rec('r10-hp-b',
               'Harry Potter and the Philosopher’s Stone review – '
               'the most magical TV imaginable', 'guardian-au',
               action='announcement')
    hp_docs = [
        {'id': 'r10-hp-a', 'title': hpa['title'],
         'summary': 'Millions and millions have been spent, the excitement '
                    'has been building, as has the controversy. Finally, '
                    'the new Harry Potter series is here. This is our verdict.',
         'body': '', 'outlet': 'the-west-australian'},
        {'id': 'r10-hp-b', 'title': hpb['title'],
         'summary': 'Bigger, better and far more fun than the films, the '
                    'new series about The Boy Who Lived casts a spell.',
         'body': '', 'outlet': 'guardian-au'},
    ]
    scored_hp, _ = D.score_documents(hp_docs)
    assert not scored_hp['r10-hp-a']['nonEventRules'], scored_hp['r10-hp-a']
    assert not scored_hp['r10-hp-b']['nonEventRules'], scored_hp['r10-hp-b']
    hp_bodies = {
        'r10-hp-a': {'text': 'Daniel Radcliffe, Dumbledore and Hagrid return '
                     'to Hogwarts. Dumbledore and Hagrid lead the remake.'},
        'r10-hp-b': {'text': 'Daniel Radcliffe, Dumbledore and Hagrid return '
                     'to Hogwarts. Dumbledore and Hagrid lead the series.'},
    }
    out, g = _run_merge([_card('r10-hp-ca', [hpa]),
                         _card('r10-hp-cb', [hpb])],
                        min_shared=2, df_cap=20, exclude_digests=True,
                        body_rows=hp_bodies, prominence_chars=10000)
    assert len(out) == 1, ('r10_idx15_same_event_not_removed_by_non_event', g)
    names.append('round10_idx15_same_event_not_non_event')

    # Anchor is headline subject in one article and only a body mention in
    # the other: subject prominence at both ends rejects the join.
    ba = _rec('r10-one-headline',
              'Zorblax Quux leads regional talks in Havana',
              'smh', action='announcement')
    bb = _rec('r10-one-body',
              'Officials meet in Havana on regional trade',
              'the-age', action='announcement')
    bodies_one = {
        'r10-one-body': {'text': 'Officials met in Havana on Monday. '
                         'Delegates included Zorblax Quux and Velmora Kx.'},
    }
    out, g = _run_merge([_card('r10-one-a', [ba]),
                         _card('r10-one-b', [bb])],
                        min_shared=2, df_cap=20, exclude_digests=True,
                        body_rows=bodies_one, subject_mode='subject_any')
    assert len(out) == 2 and g.get('acceptedEdges') == 0, (
        'r10_headline_vs_body_mention_must_split', g)
    names.append('round10_headline_one_side_body_other_splits')
    return names


def main():
    cases = []
    cases.append(case('genuine_anchor_pair_merges', real1, real2, 'merge'))
    cases.append(case('anchors_only_in_body_merge', real_body1, real_body2, 'merge'))
    cases.append(case('anchors_only_in_summary_merge', real_sum1, real_sum2, 'merge'))
    cases.append(case('same_day_window_false_splits', real1, real2, 'split',
                      same_day_window=False))
    cases.append(case('place_veto_applied_first', real1, real2, 'split',
                      place_conflict=True))
    cases.append(case('same_outlet_splits',
                      add(doc('sameout-a', 'Acme recalls Widget X today',
                              'Acme recalled Widget X today.')),
                      add(doc('sameout-b', 'Acme recalls Widget X now',
                              'Acme recalled Widget X now.')),
                      'split'))
    cases.append(case('min_shared_3_splits_two_anchors', exact1, exact2, 'split',
                      min_shared=3))
    cases.append(case('min_shared_3_merges_three_anchors', q1, q2, 'merge',
                      min_shared=3))
    cases.append(case('min_shared_1_merges_one_proper', p1, p2, 'merge',
                      min_shared=1))
    cases.append(case('jarman_impey_missing_vs_found_splits', jm, jf, 'split'))
    cases.append(case('jarman_missing_vs_found_place_veto_splits', jm, jf, 'split',
                      place_conflict=True))
    cases.append(case('markram_bat_two_matches_split', mk1, mk2, 'split',
                      same_day_window=False))
    cases.append(case('markram_same_match_merges', mk1, mk_same, 'merge'))
    cases.append(case('unrelated_events_share_place_only_split', sp1, sp2, 'split'))
    cases.append(case('unrelated_events_share_number_only_split', num1, num2, 'split'))
    cases.append(case('number_only_split_even_at_threshold_1', num1, num2, 'split',
                      min_shared=1))
    cases.append(case('shared_boilerplate_df_cap_splits', bp1, bp2, 'split'))
    cases.append(case('shared_outlet_masthead_stop_splits', out1, out2, 'split'))
    cases.append(case('shared_country_stop_splits', cty1, cty2, 'split'))
    cases.append(case('shared_state_stop_splits', st1, st2, 'split'))
    cases.append(case('shared_weekday_stop_splits', wd1, wd2, 'split'))
    cases.append(case('shared_police_stop_splits', pol1, pol2, 'split'))
    cases.append(case('shared_sport_league_stop_splits', sport1, sport2, 'split'))
    cases.append(case('number_plus_proper_merges', n1, n2, 'merge'))
    cases.append(case('two_shared_anchors_albanese_merge', p1, p2, 'merge'))
    cases.append(case('two_shared_anchors_harbour_fire_merge', p3, p4, 'merge'))
    cases.append(case('two_shared_anchors_port_adelaide_merge', p5, p6, 'merge'))
    cases.append(case('same_person_one_shared_anchor_split',
                      add(doc('one-a', 'Albanese visits Geelong today',
                              'Albanese visits Geelong today.')),
                      add(doc('one-b', 'Albanese opens Sydney office',
                              'Albanese opens Sydney office.')),
                      'split'))
    cases.append(case('rare_anchor_df_cap_1_splits', real1, real2, 'split',
                      index=IDX1))
    cases.append(case('rare_anchor_df_cap_10_merges', real1, real2, 'merge',
                      index=IDX10))
    cases.append(case('same_person_two_events_place_veto', p1, p2, 'split',
                      place_conflict=True))
    cases.append(case('same_day_false_harbour_split', p3, p4, 'split',
                      same_day_window=False))
    cases.append(case('sport_two_shared_anchors_still_merge_or_split',
                      sport1, sport2, 'split'))

    # Extraction and metadata checks.
    entries = {d['id']: {e['anchor']: e for e in INDEX.get(d['id'], [])}
               for d in DOCS}
    assert 'acme' in entries['genuine-a'] and 'widget x' in entries['genuine-a']
    assert entries['genuine-a']['acme']['fieldSource'] == 'title'
    assert entries['body-a']['acme']['fieldSource'] == 'body'
    assert entries['sum-a']['acme']['fieldSource'] == 'summary'
    assert 'jarman impey' not in entries['jarman-missing'], 'df cap must drop frequent anchor'
    assert 'regional hospital' not in entries['boiler-a'], 'df cap must drop boilerplate'
    assert not any(a.startswith('num:') for a in entries['jarman-missing'])
    assert any(a.startswith('num:') for a in entries['num-crash'])
    assert 'police' not in entries['civic-a']
    assert 'australia' not in entries['country-a']
    assert 'new south wales' not in entries['state-a']
    assert 'daily telegraph' not in entries['outlet-a']
    shape_names = merge_shape_cases()
    cases.extend(shape_names)
    r9_names = round9_cases()
    cases.extend(r9_names)
    r10_names = round10_cases()
    cases.extend(r10_names)
    assert len(cases) >= 30, len(cases)
    print('REVIEW25_ANCHORS_PASS', len(cases), 'cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
