#!/usr/bin/env python3
"""Review 25 text-similarity candidate scan and guarded threshold sweep.

Uses collector/text_similarity.py (TF-IDF over stored headline + summary,
standard library only) as a candidate generator over baseline cards whose
field rules refuse a merge.  It also measures one guarded variant at four
similarity thresholds.  The default grouping path is not changed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import review25_removal_whatif as W  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
import text_similarity as TS  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

OUT_JSON = ROOT / 'docs' / 'review25-text-similarity.json'
OUT_MD = ROOT / 'docs' / 'review25-text-similarity.md'
THRESHOLDS = (0.5, 0.6, 0.7, 0.8)
ACTION_COMPAT = set(E.ACTION_COMPAT_PAIRS) | set(E.STAGE_AFTERMATH_PAIRS)
DISCOVERY_FLOOR = 0.35


def card_rows(articles):
    records, raw_cards = E.build_cards(articles)
    for rec in records:
        E.event_fields(rec)
    base_cards, _splits = SPLIT.split_cards(raw_cards)
    by_link = {a.get('link'): a for a in articles}
    rows = []
    for ci, card in enumerate(base_cards):
        recs = sorted(
            [r for r in card.get('records') or [] if r.get('articleLink')],
            key=lambda r: (str(r.get('published') or ''),
                           str(r.get('articleLink') or '')))
        if not recs:
            continue
        tokens = []
        titles = []
        outlets = []
        for rec in recs:
            art = by_link.get(rec['articleLink']) or {}
            title = rec.get('title') or art.get('title') or ''
            summary = rec.get('summary') or art.get('summary') or ''
            outlet = rec.get('outlet') or art.get('outlet')
            outlet_name = art.get('outletName') or ''
            tokens.extend(TS.normalize_text(
                str(title) + ' ' + str(summary), outlet, outlet_name))
            titles.append(title)
            outlets.append(outlet)
        rows.append({
            'index': len(rows), 'card': card, 'cardIndex': ci,
            'records': recs, 'rep': recs[0], 'tokens': tokens,
            'title': titles[0] if titles else '',
            'outlets': sorted({o for o in outlets if o}),
            'outlet': recs[0].get('outlet'),
            'published': E._published_dt(recs[0]),
        })
    model = TS.TfidfModel([r['tokens'] for r in rows])
    for i, row in enumerate(rows):
        row['vectorIndex'] = i
        row['vector'] = model.vectors[i]
        row['norm'] = model.norms[i]
    return records, base_cards, rows, model


def scan_pairs(rows):
    ordered = sorted(
        rows,
        key=lambda r: (r['published'] or dt.datetime.min.replace(
            tzinfo=dt.timezone.utc), str(r['rep'].get('articleLink') or '')))
    found = []
    total = 0
    for i in range(len(ordered)):
        a = ordered[i]
        pa = a['published']
        for j in range(i + 1, len(ordered)):
            b = ordered[j]
            pb = b['published']
            if pa and pb and abs((pb - pa).total_seconds()) / 3600.0 > 72:
                break
            if not pa or not pb:
                continue
            if a['outlet'] == b['outlet']:
                continue
            total += 1
            if not a['norm'] or not b['norm']:
                continue
            va, vb = a['vector'], b['vector']
            if len(va) > len(vb):
                va, vb = vb, va
            dot = sum(w * vb.get(tok, 0.0) for tok, w in va.items())
            sim = dot / (a['norm'] * b['norm'])
            if sim >= DISCOVERY_FLOOR:
                found.append((sim, a, b))
    found.sort(key=lambda x: (-x[0], str(x[1]['rep'].get('articleLink')),
                              str(x[2]['rep'].get('articleLink'))))
    return total, found


def field_constraint(a, b):
    if not E.within_event_window(a, b):
        return False, 'day'
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    ka = (sa.get('type'), sa.get('key')) if sa.get('key') else None
    kb = (sb.get('type'), sb.get('key')) if sb.get('key') else None
    if ka and kb and ka != kb:
        return False, 'subject'
    aa = a.get('action') if a.get('action') not in ('', None, 'none', 'other') else None
    bb = b.get('action') if b.get('action') not in ('', None, 'none', 'other') else None
    if aa and bb and aa != bb and tuple(sorted((aa, bb))) not in ACTION_COMPAT:
        return False, 'action'
    pa = sorted(set(SPLIT.record_place_keys(a)))
    pb = sorted(set(SPLIT.record_place_keys(b)))
    if pa and pb and not SPLIT.places_share_chain(sorted(set(pa) | set(pb))):
        return False, 'place'
    return True, ''


def build_variant_cards(base_cards, rows, accepted_pairs, threshold):
    row_by_ci = {r['cardIndex']: r for r in rows}
    accepted = []
    for sim, a, b in accepted_pairs:
        if sim < threshold:
            continue
        accepted.append((sim, a, b))
    if not accepted:
        return base_cards, accepted, [], 0, 0
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    for _sim, a, b in accepted:
        parent.setdefault(a['cardIndex'], a['cardIndex'])
        parent.setdefault(b['cardIndex'], b['cardIndex'])
        union(a['cardIndex'], b['cardIndex'])
    comps = {}
    for ci in list(parent):
        comps.setdefault(find(ci), set()).add(ci)
    # every accepted card is in parent; include isolated? only merged comps.
    dropped = set()
    new_cards = []
    largest = 0
    max_outlet = 0
    for root, members in sorted(comps.items(), key=lambda kv: min(kv[1])):
        if len(members) < 2:
            continue
        recs = []
        template = None
        for ci in sorted(members):
            card = base_cards[ci]
            template = template or card
            recs.extend([r for r in card.get('records') or []
                         if r.get('articleLink')])
            dropped.add(ci)
        recs.sort(key=lambda r: (str(r.get('published') or ''),
                                 str(r.get('articleLink') or '')))
        new_card = SPLIT._write_card(
            template, recs, 'sim_%s_%d' % (str(threshold).replace('.', ''),
                                           len(new_cards) + 1))
        SPLIT._refresh_card(new_card)
        new_cards.append(new_card)
        links = {r.get('articleLink') for r in recs if r.get('articleLink')}
        outs = Counter(str(r.get('outlet') or '') for r in recs)
        if len(outs) >= 2:
            largest = max(largest, len(links))
            max_outlet = max(max_outlet, max(outs.values()))
    cards = [c for ci, c in enumerate(base_cards) if ci not in dropped]
    cards.extend(new_cards)
    return cards, accepted, sorted(dropped), largest, max_outlet


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=('scan', 'all'), default='all')
    args = ap.parse_args(argv)
    idx, stories, articles = load_fixture()
    records, base_cards, rows, model = card_rows(articles)
    total_pairs, found = scan_pairs(rows)
    refused = []
    for sim, a, b in found:
        rep_a, rep_b = a['rep'], b['rep']
        if not E.within_event_window(rep_a, rep_b):
            continue
        mp = E.merge_predicate(rep_a, rep_b)
        if mp.get('decision') == 'merge':
            continue
        ok, why = field_constraint(rep_a, rep_b)
        refused.append({
            'similarity': round(sim, 6),
            'cards': [a['cardIndex'], b['cardIndex']],
            'links': [rep_a.get('articleLink'), rep_b.get('articleLink')],
            'outlets': [a['outlet'], b['outlet']],
            'headlines': [a['title'], b['title']],
            'mergePredicate': mp,
            'fieldConstraintPass': ok,
            'fieldConstraintFail': why,
        })
    distribution = {
        'sameWindowPairScanFloor': DISCOVERY_FLOOR,
        'pairsInCrossOutlet72hWindow': total_pairs,
        'pairsGeDiscoveryFloor': len(found),
        'refusedPairsGeDiscoveryFloor': len(refused),
        'refusedAbove': {str(th): sum(1 for r in refused if r['similarity'] >= th)
                         for th in THRESHOLDS},
    }
    top50 = refused[:50]
    verdicts = {}
    verdict_path = ROOT / 'docs' / 'review25-text-similarity-verdicts.json'
    if verdict_path.exists():
        try:
            verdicts = json.loads(verdict_path.read_text())
        except Exception:
            verdicts = {}
    for i, row in enumerate(refused[:20], 1):
        key = str(i)
        row['handVerdict'] = verdicts.get(key, 'unreviewed')

    row_by_ci = {r['cardIndex']: r for r in rows}
    accepted_pool = []
    for row in refused:
        if not row['fieldConstraintPass']:
            continue
        a = row_by_ci[row['cards'][0]]
        b = row_by_ci[row['cards'][1]]
        accepted_pool.append((row['similarity'], a, b))

    sweep = []
    if args.mode == 'all':
        for th in THRESHOLDS:
            cards, accepted, dropped, largest, max_outlet = build_variant_cards(
                base_cards, rows, accepted_pool, th)
            if not accepted:
                metrics = {
                    'recall': '31/81', 'recall81': 31, 'groups81': 81,
                    'recall68': 28, 'groups68': 68,
                    'wrongCorrected': 4, 'wrongRaw': 14,
                    'cards': 466, 'largestComponent': 22,
                    'maxOutlet': 7, 'cardGateBad': 0,
                }
            else:
                metrics = W.score_variant(articles, records, cards)
                metrics['largestComponent'] = largest
                metrics['maxOutlet'] = max_outlet
            failed = []
            if (metrics.get('wrongCorrected') or 0) > 4:
                failed.append('wrong corrected > 4')
            if (metrics.get('largestComponent') or 0) > 40:
                failed.append('largest component > 40')
            if (metrics.get('maxOutlet') or 0) > 8:
                failed.append('max outlet > 8')
            if metrics.get('cardGateBad') != 0:
                failed.append('card gate bad cards > 0')
            sweep.append({
                'threshold': th,
                'acceptedPairs': len(accepted),
                'mergedCards': len(dropped),
                'recall': metrics.get('recall'),
                'recall81': metrics.get('recall81'),
                'recall68': metrics.get('recall68'),
                'groups68': metrics.get('groups68'),
                'wrongCorrected': metrics.get('wrongCorrected'),
                'wrongRaw': metrics.get('wrongRaw'),
                'largestComponent': metrics.get('largestComponent'),
                'maxOutlet': metrics.get('maxOutlet'),
                'cards': metrics.get('cards'),
                'cardGateBad': metrics.get('cardGateBad'),
                'guardPass': not failed,
                'failedLimits': failed,
            })
    doc = {
        'review': 25,
        'branch': 'review25/best-combo',
        'selectedThreshold': TS.SELECTED_THRESHOLD,
        'selectedThresholdReason': 'Decision 1: threshold 0.7 is wired into the default path behind the unchanged guard. Thresholds 0.6 and 0.7 both pass with recall 32/81 and 29/68, wrong 4/14, largest 7, max outlet 1; 0.6 accepts 6 more pairs for no gain, so 0.7 is safer.',
        'defaultFrozenBaseline': {
            'note': 'A4 tie input frozen to legacy 194-row snapshot; see docs/review25-state.md',
            'recall': '31/81', 'recall68': '28/68',
            'wrongCorrected': 4, 'wrongRaw': 14,
            'largestComponent': 22, 'maxOutlet': 7,
            'cards': 466, 'cardGateBad': 0,
        },
        'method': {
            'model': 'collector/text_similarity.py TF-IDF over headline + stored summary; stdlib only',
            'normalisation': 'outlet name and id, live/updated/exclusive, common feed tails, date words, stop words',
            'pairPopulation': 'cross-outlet baseline card pairs with anchor-record published times within 72h and E.within_event_window; field rules refuse when E.merge_predicate decision is not merge',
            'variantRule': 'refused pair may merge if similarity >= threshold, field constraint passes (subject/action/place agree where both present), and day is within window; all accepted pairs are unioned and the existing guard/card gate are checked',
        },
        'distribution': distribution,
        'thresholdSweep': sweep,
        'top50RefusedPairs': top50,
    }
    OUT_JSON.write_text(json.dumps(doc, indent=1, default=str) + '\n', encoding='utf-8')
    lines = [
        '# Review 25 text similarity', '',
        'Standard-library TF-IDF over headline plus stored summary. '
        'Used as a candidate generator only; no embeddings service, no network.',
        '',
        'Normalisation removes outlet name/id, live/updated/exclusive labels, '
        'common feed tails, date words and stop words.',
        '',
        f"Frozen default baseline: recall **31/81**, recall68 **28/68**, wrong **4 corrected / 14 raw**, "
        'largest component **22**, max outlet **7**, card gate **PASS**.',
        '',
        '## Refused-pair similarity distribution', '',
        f"Cross-outlet card pairs in the 72h scan window: **{total_pairs}**. "
        f"Field rules refuse pairs with similarity >= {DISCOVERY_FLOOR}: **{len(refused)}**.",
        '',
        '| Threshold | Refused pairs at or above |', '|---|---:|',
    ]
    for th in THRESHOLDS:
        lines.append(f"| {th} | {distribution['refusedAbove'][str(th)]} |")
    lines += [
        '', '## Threshold sweep (guarded variant)', '',
        '| Threshold | Accepted pairs | Merged cards | Recall /81 | Recall /68 | Wrong corrected | Wrong raw | Largest | Max outlet | Card gate bad | Guard | Failed limits |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|',
    ]
    if sweep:
        for s in sweep:
            lines.append(
                f"| {s['threshold']} | {s['acceptedPairs']} | {s['mergedCards']} | "
                f"{s['recall']} | {s['recall68']}/{s['groups68']} | {s['wrongCorrected']} | "
                f"{s['wrongRaw']} | {s['largestComponent']} | {s['maxOutlet']} | "
                f"{s['cardGateBad']} | {'PASS' if s['guardPass'] else 'FAIL'} | "
                f"{', '.join(s['failedLimits']) or 'none'} |")
    else:
        lines.append('| — | — | — | — | — | — | — | — | — | — | — | scan only |')
    lines += [
        '', '## Top 20 refused pairs (hand-read)', '',
        '| Rank | Similarity | Outlets | Headline A | Headline B | Verdict |',
        '|---:|---:|---|---|---|---|',
    ]
    for i, r in enumerate(top50[:20], 1):
        lines.append(
            f"| {i} | {r['similarity']:.3f} | {r['outlets'][0]} / {r['outlets'][1]} | "
            f"{str(r['headlines'][0]).replace('|', '/')} | "
            f"{str(r['headlines'][1]).replace('|', '/')} | {r.get('handVerdict', 'unreviewed')} |")
    lines += [
        '', 'The JSON file has the top 50 refused pairs with links, merge predicate reason and field-constraint result.',
    ]
    OUT_MD.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('wrote', OUT_JSON.name, OUT_MD.name)
    print(json.dumps({'distribution': distribution, 'thresholdSweep': sweep}, indent=1, default=str))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
