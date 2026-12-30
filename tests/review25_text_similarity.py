#!/usr/bin/env python3
"""Review 25 test: TF-IDF text similarity must separate hard pairs by threshold."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
import text_similarity as TS  # noqa: E402


def sim(a, b, background, outlet_a, outlet_name_a, outlet_b, outlet_name_b):
    return TS.similarity_pair(
        a, b, background=background,
        outlet_a=outlet_a, outlet_b=outlet_b,
        outlet_name_a=outlet_name_a, outlet_name_b=outlet_name_b)


def main():
    # Outlet, date and label boilerplate is removed before tokenisation.
    tokens = TS.normalize_text(
        'Herald Sun live updated exclusive: Fire breaks out on 29 December 2026. Continue reading',
        outlet='herald-sun', outlet_name='Herald Sun')
    joined = ' '.join(tokens)
    assert 'herald' not in tokens and 'sun' not in tokens, tokens
    assert 'live' not in tokens and 'updated' not in tokens and 'exclusive' not in tokens, tokens
    assert 'december' not in tokens and '2026' not in tokens and '29' not in tokens, tokens
    assert 'continue' not in tokens and 'reading' not in tokens, tokens
    assert 'fire' in tokens and 'breaks' in tokens, tokens

    threshold = TS.SELECTED_THRESHOLD
    assert threshold == 0.7, threshold

    # Same event in different words: must score at or above the selected threshold.
    same_background = [
        'Firefighters battle blaze at Ballarat factory',
        'Man charged over theft in Geelong court',
        'Worker injured in Melbourne factory fire',
        'Police investigate warehouse fire in Geelong',
        'Man charged after Geelong incident',
    ]
    same_score = sim(
        'Herald Sun updated: Police charge man over Geelong warehouse fire that injured worker, exclusive',
        'The Age live: Geelong warehouse fire: man charged, worker injured, police say, updated',
        same_background, 'herald-sun', 'Herald Sun', 'the-age', 'The Age')
    assert same_score >= threshold, (same_score, threshold)

    # Same person, different event: shares the person name, outlet and date boilerplate.
    person_background = [
        'John Smith arrives at Melbourne court on assault charge',
        'John Smith wins Melbourne golf title after final round',
        'John Smith opens bakery in Sydney',
        'Melbourne golf title final round report',
        'Sydney bakery opening news',
    ]
    person_score = sim(
        'Herald Sun updated: John Smith wins Melbourne golf title after final round on 29 December 2026',
        'Herald Sun exclusive: John Smith opens new bakery in Sydney on 29 December 2026',
        person_background, 'herald-sun', 'Herald Sun', 'herald-sun', 'Herald Sun')
    assert person_score < threshold, (person_score, threshold)

    # Different event that shares many content words and boilerplate.
    diff_background = [
        'Queensland flood damage closes roads',
        'New post office opens in Brisbane',
        'Australia post office branch hours',
        'Flood damage in Queensland',
        'Post office branch opens in Queensland',
    ]
    diff_score = sim(
        'Courier Mail live: Australia post office closes after flood damage in Queensland on 29 December 2026',
        'Courier Mail updated: Australia post office opens new branch in Queensland on 29 December 2026',
        diff_background, 'courier-mail', 'Courier Mail', 'courier-mail', 'Courier Mail')
    assert diff_score < threshold, (diff_score, threshold)
    assert same_score > diff_score > person_score, (same_score, diff_score, person_score)

    print('REVIEW25_TEXT_SIMILARITY_PASS',
          f'same={same_score:.3f} diff_words={diff_score:.3f} '
          f'same_person_diff_event={person_score:.3f} threshold={threshold}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
