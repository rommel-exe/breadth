#!/usr/bin/env python3
"""Measure the coverage change from full-text extracted fields alone.

The fetcher stores only extracted fields (numbers with units and a day); the
article body is never stored or written. Base records come from the current
collector/event.py. Overlay records add the fetched number/day fields but do not
change subject/action/proof; this isolates the full-text field effect.
"""
from __future__ import annotations

import argparse
import collections
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
import event as E
import full_text as FT
from event_2b_measure import load_live


def pick_sample(articles, per_outlet=12):
    """Deterministic latest-first balanced sample across the five allowed outlets."""
    by_outlet = collections.defaultdict(list)
    for art in articles:
        outlet = str(art.get('outlet') or '')
        if outlet in FT.ALLOWED_OUTLETS and FT.domain_allowed(art.get('link') or '', outlet):
            by_outlet[outlet].append(art)
    sample = []
    for outlet in sorted(FT.ALLOWED_OUTLETS):
        rows = sorted(by_outlet.get(outlet, []), key=lambda a: (str(a.get('published') or ''), str(a.get('link') or '')), reverse=True)
        sample.extend(rows[:per_outlet])
    return sample


def overlay_record(rec, field):
    """Return a copy of rec with fetched number/day fields filled when missing."""
    out = copy.deepcopy(rec)
    if field.get('status') != 'ok':
        return out
    if not out.get('number') and field.get('number'):
        n = field['number']
        out['number'] = {'value': n.get('value'), 'unit': n.get('unit'), 'raw': n.get('raw'), 'source': 'fulltext'}
    if field.get('day') and not ((out.get('day') or {}).get('source') == 'text'):
        out['day'] = {'iso': field['day'], 'source': 'fulltext'}
    return out


def card_summary(records, actions, aliases):
    actions_by_id = {a['id']: a for a in actions}
    groups = E.group_records(records)
    cards = []
    for g in groups:
        chip = E.pick_chip(g)
        facts, proofs = E.pick_agreed_facts(g, actions_by_id)
        reason = E.reason_code_for_card(g, chip, facts)
        cards.append({'id': g['id'], 'action': g['action'], 'chip': chip, 'agreedFacts': facts,
                      'proofsByOutlet': proofs, 'reasonCode': reason,
                      'outlets': sorted({r.get('outlet') for r in g['records'] if r.get('outlet')})})
    return {
        'cards': len(cards),
        'multiOutlet': sum(1 for c in cards if len(c['outlets']) >= 2),
        'withOneAgreedFact': sum(1 for c in cards if len(c['agreedFacts']) >= 1),
        'withTwoAgreedFacts': sum(1 for c in cards if len(c['agreedFacts']) >= 2),
    }


def measure(articles, actions, aliases, cache_by_link, sample_links):
    base_records, _base_cards = E.build_cards(articles, actions, aliases)
    enriched_articles = []
    for art in articles:
        row = dict(art)
        link = art.get('link')
        if link in cache_by_link and cache_by_link[link].get('status') == 'ok':
            row['fullText'] = cache_by_link[link]
        enriched_articles.append(row)
    overlay_records, _overlay_cards = E.build_cards(enriched_articles, actions, aliases)

    def rec_stats(records):
        return {
            'records': len(records),
            'fullRecords': sum(1 for r in records if r.get('subject') and r.get('action') and (r.get('subject') or {}).get('key')),
            'withNumber': sum(1 for r in records if r.get('number')),
            'withDayText': sum(1 for r in records if (r.get('day') or {}).get('source') in ('text', 'fulltext')),
            'withNumberOrDayText': sum(1 for r in records if r.get('number') or (r.get('day') or {}).get('source') in ('text', 'fulltext')),
            'withNumberAndDayText': sum(1 for r in records if r.get('number') and (r.get('day') or {}).get('source') in ('text', 'fulltext')),
        }

    eligible_before = rec_stats([r for a, r in zip(articles, base_records) if a.get('link') in sample_links])
    eligible_after = rec_stats([r for a, r in zip(articles, overlay_records) if a.get('link') in sample_links])
    all_before = rec_stats(base_records)
    all_after = rec_stats(overlay_records)
    sb = E.summarise(base_records, _base_cards)
    sa = E.summarise(overlay_records, _overlay_cards)
    cards_before = {
        'cards': sb['cards'], 'multiOutlet': sb['cardsWithTwoOutlets'],
        'withOneAgreedFact': sb['cardsWithOneFact'], 'withTwoAgreedFacts': sb['cardsWithTwoFacts'],
    }
    cards_after = {
        'cards': sa['cards'], 'multiOutlet': sa['cardsWithTwoOutlets'],
        'withOneAgreedFact': sa['cardsWithOneFact'], 'withTwoAgreedFacts': sa['cardsWithTwoFacts'],
    }
    return {
        'sampleBefore': eligible_before,
        'sampleAfter': eligible_after,
        'allArticlesBefore': all_before,
        'allArticlesAfter': all_after,
        'cardsBefore': cards_before,
        'cardsAfter': cards_after,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default='/tmp/live2')
    ap.add_argument('--cache', default='/tmp/event_2b_fulltext_cache.json')
    ap.add_argument('--per-outlet', type=int, default=12)
    ap.add_argument('--max-seconds', type=float, default=480)
    ap.add_argument('--reuse-cache', action='store_true')
    ap.add_argument('--out-json', default=str(ROOT / 'docs' / 'event-2b-fulltext-measure.json'))
    ap.add_argument('--out-md', default=str(ROOT / 'docs' / 'event-2b-fulltext-measure.md'))
    args = ap.parse_args()
    idx, _stories, articles = load_live(args.data_dir, fetch=False)
    sample = pick_sample(articles, args.per_outlet)
    cache_path = Path(args.cache)
    if args.reuse_cache and cache_path.exists():
        cache = json.load(open(cache_path, encoding='utf-8'))
        results = list((cache.get('articles') or {}).values())
    else:
        fetcher = FT.FullTextFetcher(max_articles=len(sample), max_seconds=args.max_seconds)
        results = fetcher.fetch_many(sample)
        cache = FT.write_cache(results, cache_path)
    cache_by_link = cache.get('articles') or {}
    sample_links = {a.get('link') for a in sample}
    actions = E.load_actions()
    aliases = E.load_aliases()
    measured = measure(articles, actions, aliases, cache_by_link, sample_links)
    status_counts = collections.Counter(r.get('status') for r in results)
    outlet_breakdown = {}
    for outlet in sorted(FT.ALLOWED_OUTLETS):
        rows = [r for r in results if r.get('outlet') == outlet]
        outlet_breakdown[outlet] = {
            'sampled': sum(1 for a in sample if a.get('outlet') == outlet),
            'fetched': sum(1 for r in rows if r.get('status') == 'ok'),
            'withNumber': sum(1 for r in rows if r.get('number')),
            'withDay': sum(1 for r in rows if r.get('day')),
            'statuses': dict(collections.Counter(r.get('status') for r in rows)),
        }
    full = {
        'generatedAt': FT._utc_now(),
        'snapshot': idx.get('updated'),
        'sampleSize': len(sample),
        'perOutlet': args.per_outlet,
        'cache': str(cache_path),
        'statusCounts': dict(status_counts),
        'outletBreakdown': outlet_breakdown,
        'measure': measured,
        'sampleFields': [
            {'link': r['link'], 'outlet': r.get('outlet'), 'status': r.get('status'),
             'number': r.get('number'), 'day': r.get('day'), 'daySource': r.get('daySource')}
            for r in sorted(results, key=lambda x: str(x.get('link')))
        ],
    }
    Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_json).write_text(json.dumps(full, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    sb, sa = measured['sampleBefore'], measured['sampleAfter']
    lines = [
        '# Stage 2B full-text field measurement',
        '',
        f'Snapshot: `{idx.get("updated")}`. Sample: {len(sample)} articles across the five allowed outlets ({args.per_outlet} per outlet).',
        'Only extracted fields (number with unit, day) were stored. No article body or HTML was stored.',
        '',
        '## Fetch status',
        '',
    ]
    for outlet, info in outlet_breakdown.items():
        lines.append(f'- {outlet}: sampled {info["sampled"]}, fetched {info["fetched"]}, number {info["withNumber"]}, day {info["withDay"]}, statuses {info["statuses"]}')
    lines += [
        '',
        '## Coverage change on the fetched sample (before -> after full-text fields alone)',
        '',
        '| Metric | Before | After | Change |',
        '|---|---:|---:|---:|',
    ]
    for key in ('fullRecords', 'withNumber', 'withDayText', 'withNumberOrDayText', 'withNumberAndDayText'):
        lines.append(f'| {key} | {sb[key]} | {sa[key]} | {sa[key] - sb[key]:+d} |')
    cb, ca = measured['cardsBefore'], measured['cardsAfter']
    lines += [
        '',
        '## Whole-snapshot record fields and current-engine cards',
        '',
        f'- Records with number: {measured["allArticlesBefore"]["withNumber"]} -> {measured["allArticlesAfter"]["withNumber"]}',
        f'- Records with day from text/fulltext: {measured["allArticlesBefore"]["withDayText"]} -> {measured["allArticlesAfter"]["withDayText"]}',
        f'- Cards: {cb["cards"]} -> {ca["cards"]}; multi-outlet {cb["multiOutlet"]} -> {ca["multiOutlet"]}',
        f'- Cards with 1+ agreed fact (integrated engine): {cb["withOneAgreedFact"]} -> {ca["withOneAgreedFact"]}',
        f'- Cards with 2+ agreed facts (integrated engine): {cb["withTwoAgreedFacts"]} -> {ca["withTwoAgreedFacts"]}',
        '',
        'Note: full text supplies only extracted number/day fields; it does not change subject/action typing or merge decisions. The main change is number/day field coverage and any extra second agreed fact that a shared day or number unlocks.',
        '',
        '## Per-outlet fetch details',
        '',
    ]
    for outlet, info in outlet_breakdown.items():
        lines.append(f'- {outlet}: {info["fetched"]}/{info["sampled"]} fetched, {info["withNumber"]} with number, {info["withDay"]} with day')
    Path(args.out_md).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(json.dumps({'sample': len(sample), 'statusCounts': dict(status_counts),
                      'sampleBefore': sb, 'sampleAfter': sa,
                      'cardsBefore': cb, 'cardsAfter': ca}, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
