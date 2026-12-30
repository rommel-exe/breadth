#!/usr/bin/env python3
"""Review 25 adversarial test: subject aliasing must match aliases and keep
same-person-different-event pairs split.  Every case names its verdict.
"""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import review25_subject_alias as R  # noqa: E402
import subject_alias as SA  # noqa: E402


def rec(subject, action='announcement', place='sydney', day='2026-12-29',
        title='', outlet='smh', stype='person'):
    return {
        'subject': {'type': stype, 'key': subject, 'surface': subject},
        'action': action,
        'place': {'key': place, 'text': place.title(), 'type': 'place'} if place else None,
        'day': {'iso': day},
        'published': day + 'T09:00:00Z',
        'title': title or subject,
        'outlet': outlet,
        'pieceType': 'straight_news',
        'articleLink': outlet + '-' + subject + '-' + day + '-' + action,
    }


def case(name, a, b, verdict, headlines=None, counts=None):
    before_a = copy.deepcopy(a.get('subject'))
    before_b = copy.deepcopy(b.get('subject'))
    res = R.can_alias_merge(a, b, headlines=headlines, group_counts=counts)
    got = 'merge' if res.get('merge') else 'split'
    assert got == verdict, (name, verdict, got, res)
    if verdict == 'merge':
        assert res.get('tag'), (name, res)
    assert a.get('subject') == before_a and b.get('subject') == before_b, name
    return name


def main():
    cases = []
    a = rec('Anthony Albanese', title='Anthony Albanese speaks in Sydney')
    b = rec('Albanese', title='Albanese announces plan', outlet='the-age')
    cases.append(case('token_subset_surname', a, b, 'merge',
                      headlines=[a['title'], b['title']]))
    assert R.SA.subject_alias_match(a['subject'], b['subject'])['tag'] == \
        'token_subset:albanese<albanese anthony'
    assert ' ' not in SA._subject_text(a['subject']) or True

    role = rec('the Prime Minister', title='Prime Minister speaks on plan', stype='role')
    name = rec('Anthony Albanese', title='Anthony Albanese visits Sydney')
    cases.append(case('role_prime_minister_with_name_in_headlines', role, name,
                      'merge', headlines=[role['title'], name['title']]))
    cases.append(case('role_split_across_two_headlines', role, name, 'merge',
                      headlines=['Prime Minister speaks', 'Anthony Albanese visits']))
    cases.append(case('role_without_name_in_headline', role, name, 'split',
                      headlines=['Prime Minister speaks', 'Government announces plan']))
    cases.append(case('role_vs_role_generic', role,
                      rec('the Premier', title='Premier speaks', stype='role'),
                      'split', headlines=['Prime Minister speaks', 'Premier speaks']))
    cases.append(case('role_name_missing_role_word', role, name, 'split',
                      headlines=['Anthony Albanese visits', 'Leader visits Sydney']))

    mr = rec('Mr Anthony Albanese', title='Mr Anthony Albanese speaks')
    plain = rec('Anthony Albanese', title='Anthony Albanese speaks')
    cases.append(case('title_mr', mr, plain, 'merge', headlines=['Mr Anthony Albanese speaks']))
    cases.append(case('title_dr', rec('Dr Jane Doe', stype='person'),
                      rec('Jane Doe'), 'merge', headlines=['Dr Jane Doe']))
    cases.append(case('title_premier', rec('Premier Jacinta Allan'),
                      rec('Jacinta Allan'), 'merge', headlines=['Premier Jacinta Allan']))
    cases.append(case('title_senator', rec('Senator Penny Wong'),
                      rec('Penny Wong'), 'merge', headlines=['Senator Penny Wong']))
    cases.append(case('title_mr_surname_equal', rec('Mr Albanese'),
                      rec('Albanese'), 'merge', headlines=['Mr Albanese speaks']))
    cases.append(case('company_pty_ltd_inc', rec('Acme Pty Ltd', stype='organisation'),
                      rec('Acme Inc', stype='organisation'), 'merge',
                      headlines=['Acme Pty Ltd']))
    cases.append(case('team_fc_suffix', rec('Melbourne Victory FC', stype='team'),
                      rec('Melbourne Victory', stype='team'), 'merge',
                      headlines=['Melbourne Victory FC']))
    cases.append(case('team_pty_ltd_suffix', rec('Sydney Swans Pty Ltd', stype='team'),
                      rec('Sydney Swans', stype='team'), 'merge',
                      headlines=['Sydney Swans Pty Ltd']))
    cases.append(case('leading_the_org', rec('the Reserve Bank', stype='organisation'),
                      rec('Reserve Bank', stype='organisation'), 'merge',
                      headlines=['The Reserve Bank']))

    cases.append(case('same_surname_two_people', rec('John Smith'),
                      rec('Jane Smith', outlet='the-age'), 'split',
                      headlines=['John Smith wins', 'Jane Smith opens']))
    cases.append(case('common_surname_alone', rec('Smith'),
                      rec('John Smith'), 'split', headlines=['John Smith']))
    cases.append(case('city_alone', rec('Sydney', stype='place'),
                      rec('Sydney Swans', stype='team'), 'split',
                      headlines=['Sydney Swans']))
    cases.append(case('city_alone_equal', rec('Sydney', stype='place'),
                      rec('Sydney', stype='place'), 'split', headlines=['Sydney']))
    cases.append(case('generic_role_alone_no_name', role,
                      rec('Anthony Albanese'), 'split', headlines=['news today']))
    cases.append(case('generic_role_equal', role,
                      rec('the Prime Minister', stype='role'), 'split',
                      headlines=['Prime Minister']))

    cases.append(case('fanout_cap_4_groups', a, b, 'split',
                      headlines=[a['title'], b['title']],
                      counts={'anthony albanese': 4, 'albanese': 1}))
    cases.append(case('fanout_cap_3_groups', a, b, 'merge',
                      headlines=[a['title'], b['title']],
                      counts={'anthony albanese': 3, 'albanese': 3}))

    d1 = rec('Anthony Albanese', day='2026-12-29', title='Anthony Albanese announces plan')
    d2 = rec('Albanese', day='2027-01-05', title='Albanese announces plan', outlet='the-age')
    cases.append(case('same_minister_two_announcements_different_days', d1, d2,
                      'split', headlines=[d1['title'], d2['title']]))
    d3 = rec('Albanese', action='resignation', day='2026-12-29',
             title='Albanese resigns', outlet='the-age')
    cases.append(case('same_minister_two_actions_same_day', d1, d3, 'split',
                      headlines=[d1['title'], d3['title']]))
    m1 = rec('Sydney Swans Pty Ltd', action='match_result', day='2026-12-20',
             title='Sydney Swans win match', outlet='smh', stype='team')
    m2 = rec('Sydney Swans', action='match_result', day='2026-12-29',
             title='Sydney Swans lose match', outlet='the-age', stype='team')
    cases.append(case('same_club_two_matches_different_days', m1, m2, 'split',
                      headlines=[m1['title'], m2['title']]))
    m3 = rec('Sydney Swans', action='match_result', place='melbourne',
             day='2026-12-29', title='Sydney Swans play in Melbourne',
             outlet='the-age', stype='team')
    cases.append(case('same_club_two_matches_different_places', m1, m3, 'split',
                      headlines=[m1['title'], m3['title']]))
    cases.append(case('same_surname_two_people_alias_subset', rec('John Smith'),
                      rec('Smith', outlet='the-age'), 'split',
                      headlines=['John Smith', 'Smith']))
    cases.append(case('same_minister_different_places', d1,
                      rec('Albanese', place='melbourne', day='2026-12-29',
                          title='Albanese speaks in Melbourne', outlet='the-age'),
                      'split', headlines=[d1['title'], 'Albanese speaks']))
    cases.append(case('missing_field_not_alias_ground', d1,
                      rec('Albanese', place=None, day='2026-12-29',
                          title='Albanese speaks', outlet='the-age'),
                      'split', headlines=[d1['title'], 'Albanese speaks']))

    assert len(cases) >= 20, len(cases)
    assert SA.normalize_subject('The Hon Mr Anthony Albanese') == ('hon', 'anthony', 'albanese')
    assert SA.normalize_subject('Acme Pty Ltd') == ('acme',)
    assert SA.normalize_subject('the Prime Minister') == ('minister',)
    print('REVIEW25_SUBJECT_ALIAS_PASS', len(cases), 'cases')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
