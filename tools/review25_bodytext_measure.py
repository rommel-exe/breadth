#!/usr/bin/env python3
"""Review 25: measure body-text fetch and re-run extraction on the probe list.

Reads docs/review25-bodytext-probe-list.json and the latest/selected sidecar at
docs/data/bodytext/YYYY-MM-DD.jsonl.gz. For the 99 probe articles it replaces
the feed summary with the fetched article body text when the record is ok, then
re-runs the existing extraction and card builder for those records only. No
merge rule is changed.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import bodytext as B  # noqa: E402
import event as E  # noqa: E402
import event2b_review10_checker as C  # noqa: E402
import event_2b_audit_score as SCORE  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402


def hand_note(a, b):
    return 'Named hand truth row: both headlines describe the same event; no conflicting action, object state, outcome, place or live-blog page.'


def uniq(vals):
    return sorted({str(v) for v in vals if v not in (None, '', 'none', 'None')})


def diagnosis(records):
    if any(C.signals(r)['live'] for r in records):
        return 'vetoed:piece_live_blog'
    if not any(r.get('action') and r.get('action') not in ('none', 'other') for r in records):
        return 'no_record'
    if not any((r.get('object') or (r.get('objects') or [])) for r in records):
        return 'object_missing'
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            hv = E.hard_veto(records[i], records[j])
            if hv:
                return 'vetoed:' + str(hv.get('type'))
            if not E.within_event_window(records[i], records[j]):
                return 'no_candidate:time_window'
    acts = uniq(r.get('action') for r in records)
    if len(acts) > 1:
        return 'field_conflict:action'
    hasp = [bool(r.get('place') or E.event_fields(r).get('placeLocality') or E.event_fields(r).get('placeRegion') or (r.get('subject') or {}).get('type') == 'place') for r in records]
    if not any(hasp):
        return 'field_absent_both'
    if not all(hasp):
        return 'field_missing_one_side'
    return 'no_candidate:no_shared_identity'


def evaluate(articles, stories, probe_groups):
    _r, cards = E.build_cards(articles)
    for rec in _r:
        E.event_fields(rec)
    cards, _card_splits = SPLIT.split_cards(cards)
    multi = [c for c in cards if len(c.get('outlets') or []) >= 2]
    pt = json.loads((ROOT / 'docs/event-2b-pair-truth.json').read_text())
    hand_map = {
        tuple(sorted((p['linkA'], p['linkB']))): p
        for p in pt.get('pairs', [])
        if p.get('source') != 'review9_full_audit' and p.get('verdict') == 'correct' and p.get('source')
    }
    rows = []
    cards_rows = []
    for card in multi:
        recs = [r for r in card['records'] if r.get('articleLink')]
        bad = False
        for i in range(len(recs)):
            for j in range(i + 1, len(recs)):
                a, b = recs[i], recs[j]
                k = tuple(sorted((a['articleLink'], b['articleLink'])))
                verdict, note, fa, fb = C.pair_verdict(a, b)
                src = 'independent'
                nt = lambda r: ' '.join(re.findall(r'[a-z0-9]+', str(r.get('title') or '').lower()))
                if len(nt(a)) >= 20 and nt(a) == nt(b):
                    verdict = 'correct'
                    src = 'same_headline'
                    note = 'Confirmed: same_headline (identical normalised headline).'
                elif k in hand_map:
                    verdict = 'correct'
                    src = 'hand'
                    note = hand_note(a, b)
                rows.append({
                    'pairId': str(k), 'linkA': a['articleLink'], 'linkB': b['articleLink'],
                    'verdict': verdict, 'verdictSource': src, 'cardId': card['id'],
                })
                if verdict in ('wrong', 'unlabelled'):
                    bad = True
        sig = [C.signals(r) for r in recs]
        days = uniq(s['day'] for s in sig)
        canon = SPLIT.card_fields(recs)
        acts = canon['actions']
        places = canon['places']
        objs = canon['objects']
        conflict = (not SPLIT.actions_compatible(acts) or not SPLIT.objects_related(objs)
                    or not SPLIT.places_share_chain(places) or len(days) > 1)
        single = not bad and not conflict and not any(s['live'] for s in sig)
        cards_rows.append({
            'cardId': card['id'], 'distinctActions': acts, 'distinctObjects': objs,
            'distinctPlaces': places, 'distinctDays': days, 'singleEvent': single,
        })
    hand = [r for r in rows if r['verdictSource'] == 'hand']
    ind = [r for r in rows if r['verdictSource'] == 'independent']
    hw = sum(1 for r in hand if r['verdict'] == 'wrong')
    iw = sum(1 for r in ind if r['verdict'] == 'wrong')
    iu = sum(1 for r in ind if r['verdict'] == 'unlabelled')
    cp = sum(1 for c in cards_rows if c['singleEvent']) / max(1, len(cards_rows))
    sh = [r for r in rows if r['verdictSource'] == 'same_headline']
    cw = sum(1 for r in rows if r['verdict'] == 'wrong')
    confirmed = [r for r in rows if r['verdict'] != 'unlabelled']
    conf_prec = 1.0 - cw / max(1, len(confirmed))
    judged_cards = {r['cardId'] for r in confirmed}
    bad_cards_conf = {
        c['cardId'] for c in cards_rows
        if c['cardId'] in judged_cards and (
            c['distinctActions'] and len(c['distinctActions']) > 1
            or c['distinctPlaces'] and len(c['distinctPlaces']) > 1
            or c['distinctDays'] and len(c['distinctDays']) > 1
            or not c['singleEvent'])
    }
    cp_conf = 1.0 - len(bad_cards_conf) / max(1, len(judged_cards))
    all_sh = sum(1 for c in cards_rows if all(r['verdictSource'] == 'same_headline' for r in rows if r['cardId'] == c['cardId']))
    audit_rows = SCORE.parse_audit((ROOT / 'docs/event-2a-audit.md').read_text())
    for row in audit_rows:
        s = next((x for x in stories if x['id'] == row['id']), None)
        row['outletForLink'] = {}
        if s:
            for o in s.get('outlets') or []:
                for a in o.get('articles') or []:
                    if isinstance(a, dict) and a.get('link'):
                        row['outletForLink'][a['link']] = o.get('outlet')
    _t, eg = SCORE.build_audit_truth(audit_rows, stories)
    labels = {int(g['n']): g for g in json.loads((ROOT / 'docs/event-2b-group-labels.json').read_text())['groups']}
    card_of = {r['articleLink']: c['id'] for c in cards for r in c['records'] if r.get('articleLink')}
    rec_of = {r['articleLink']: r for c in cards for r in c['records'] if r.get('articleLink')}
    from event2b_review10_verify import audit_genuine_group_ids  # noqa: E402
    genuine_ids = audit_genuine_group_ids()
    groups = [g for g in eg.values() if len(g['links']) >= 2]
    grows = []
    diag = Counter()
    for n, g in enumerate(groups, 1):
        if labels.get(n, {}).get('label') != 'news' or n in (11, 14, 24):
            continue
        cids = {card_of.get(link) for link in g['links']}
        merged = len(cids) == 1 and None not in cids
        rl = [rec_of[link] for link in g['links'] if link in rec_of]
        why = 'merged' if merged else diagnosis(rl)
        if not merged:
            diag[why] += 1
        grows.append({'group': n, 'merged': merged, 'diagnosis': why})
    grows68 = [r for r in grows if r['group'] in genuine_ids]
    recalled = sum(1 for r in grows if r['merged'])
    recalled68 = sum(1 for r in grows68 if r['merged'])

    # Blocked-group measure: at least 2 records with an action and a subject.
    rec_by_link = rec_of
    per_group = []
    for group in probe_groups:
        links = group['links']
        typed = 0
        for link in links:
            rec = rec_by_link.get(link)
            if rec and rec.get('action') and (rec.get('subject') or {}).get('key'):
                typed += 1
        per_group.append({'group': group['group'], 'typed': typed, 'articles': len(links), 'ready': typed >= 2})
    return {
        'recall81': recalled, 'recall68': recalled68,
        'wrongMergedPairs': hw + iw, 'unlabelledMergedPairs': iu,
        'handWrongPairs': hw, 'independentWrongPairs': iw,
        'confirmedPrecision': round(conf_prec, 4), 'cardPrecision': round(cp, 4),
        'cardPrecisionConfirmed': round(cp_conf, 4), 'cards': len(cards_rows),
        'singleEventCards': sum(1 for c in cards_rows if c['singleEvent']),
        'sameHeadlinePairs': len(sh), 'mergedPairs': len(rows),
        'confirmedPairs': len(confirmed), 'confirmedWrong': cw,
        'diagnosis': dict(diag),
        'blockedGroupsReady': sum(1 for r in per_group if r['ready']),
        'blockedGroupsTotal': len(per_group),
        'blockedGroupRows': per_group,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--bodytext', default=None, help='Path to gzipped JSONL sidecar.')
    parser.add_argument('--out', default=str(ROOT / 'docs' / 'review25-bodytext-measure.json'))
    args = parser.parse_args(argv)

    probe_path = ROOT / 'docs' / 'review25-bodytext-probe-list.json'
    probe = json.loads(probe_path.read_text(encoding='utf-8'))
    path = Path(args.bodytext) if args.bodytext else B.default_output_path()
    rows = B.load_jsonl_gz(path)
    probe_articles = probe.get('articles') or []
    probe_links = [a['link'] for a in probe_articles]

    records = []
    for article in probe_articles:
        record = rows.get(article['link'])
        if record is None:
            record = B.make_record(article['link'], 'not_attempted', outlet=article.get('outlet'))
        record = dict(record)
        record.setdefault('outlet', article.get('outlet'))
        records.append(record)

    _idx, stories, articles = load_fixture()
    baseline_articles = copy.deepcopy(articles)
    fetched_articles = copy.deepcopy(articles)
    by_link = {a.get('link'): a for a in fetched_articles}
    applied = 0
    missing = []
    for record in records:
        if record.get('status') != 'ok' or not record.get('text'):
            continue
        article = by_link.get(record['url'])
        if article is None:
            missing.append(record['url'])
            continue
        article['summary'] = record['text'][:B.MAX_CHARS]
        article['summarySource'] = 'bodytext'
        applied += 1

    probe_groups = probe.get('groups') or []
    after = evaluate(fetched_articles, stories, probe_groups)
    # Baseline global metrics come from the committed verify output written by
    # tools/event2b_review10_verify.py on the unmodified fixture. Baseline
    # blocked-group readiness is computed directly with the existing extractor.
    audit_path = ROOT / 'docs' / 'event-2b-review10-audit.json'
    audit = json.loads(audit_path.read_text()) if audit_path.exists() else {}
    base_rec_of = {}
    for article in baseline_articles:
        if article.get('link') in set(probe_links):
            base_rec_of[article['link']] = E.extract_record(article)
    base_ready = 0
    for group in probe_groups:
        typed = sum(
            1 for link in group['links']
            if base_rec_of.get(link) and base_rec_of[link].get('action')
            and (base_rec_of[link].get('subject') or {}).get('key')
        )
        if typed >= 2:
            base_ready += 1
    baseline = {
        'recall81': audit.get('recallReal84'),
        'recall68': audit.get('recall68'),
        'wrongMergedPairs': audit.get('wrongMergedPairs'),
        'unlabelledMergedPairs': audit.get('unlabelledMergedPairs'),
        'cards': audit.get('cards'),
        'confirmedPrecision': audit.get('confirmedPrecision'),
        'cardPrecision': audit.get('cardPrecision'),
        'blockedGroupsReady': base_ready,
        'blockedGroupsTotal': len(probe_groups),
    }

    by_outlet = {}
    for record in records:
        outlet = record.get('outlet') or 'unknown'
        row = by_outlet.setdefault(outlet, {'total': 0, 'ok': 0, 'statuses': Counter()})
        row['total'] += 1
        status = record.get('status') or 'error'
        row['statuses'][status] += 1
        if status == 'ok':
            row['ok'] += 1
    outlet_rows = {
        outlet: {
            'total': row['total'], 'ok': row['ok'],
            'read_rate': round(row['ok'] / row['total'], 4) if row['total'] else 0.0,
            'statuses': dict(row['statuses']),
        }
        for outlet, row in sorted(by_outlet.items())
    }
    status_counts = Counter(r.get('status') or 'error' for r in records)
    result = {
        'bodytext_file': str(path),
        'probe_articles': len(probe_articles),
        'bodytext_applied': applied,
        'bodytext_not_found_in_fixture': missing,
        'status_counts': dict(status_counts),
        'outlets': outlet_rows,
        'baseline': baseline,
        'after': after,
    }
    Path(args.out).write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'bodytext file={path} probe_articles={len(probe_articles)} applied={applied} missing={len(missing)}')
    print('status_counts ' + ' '.join(f'{k}={status_counts.get(k, 0)}' for k in B.STATUSES))
    print('outlet_read_rate:')
    for outlet, row in outlet_rows.items():
        print(f"  {outlet}: ok={row['ok']}/{row['total']} rate={row['read_rate']:.3f} statuses={row['statuses']}")
    for label, result_set in (('baseline', baseline), ('after_bodytext', after)):
        print(f"{label}: recall={result_set['recall81']}/81 recall68={result_set['recall68']}/68 "
              f"wrongPairs={result_set['wrongMergedPairs']} unlabelledPairs={result_set['unlabelledMergedPairs']} "
              f"cards={result_set['cards']} precision={result_set['confirmedPrecision']} "
              f"cardPrecision={result_set['cardPrecision']} "
              f"blockedGroupsReady={result_set['blockedGroupsReady']}/{result_set['blockedGroupsTotal']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
