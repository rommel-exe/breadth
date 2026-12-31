#!/usr/bin/env python3
"""Review 25 shared rare-anchor tests: 30+ named-verdict cases."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
import anchors as A  # noqa: E402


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
    assert len(cases) >= 30, len(cases)
    print('REVIEW25_ANCHORS_PASS', len(cases), 'cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
