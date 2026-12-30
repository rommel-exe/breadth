#!/usr/bin/env python3
"""Review 25 default text-similarity merge behind the unchanged guard.

Decision 1: threshold 0.7.  The rule only handles card pairs that the field
rules refused.  It merges when TF-IDF cosine similarity over headline plus
stored summary is at least 0.7, subject/action/place agree where both sides
have a value, the day is within the event window, and both sides are cross
outlet.  The guard is unchanged: wrong corrected <= 4, largest component <= 40,
max outlet <= 8, card gate bad cards == 0.  On a guard failure the original
cards are returned.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THRESHOLD = 0.7
WINDOW_HOURS = 72.0
MAX_WRONG = 4
MAX_COMPONENT_RECORDS = 40
MAX_OUTLET_RECORDS = 8
LAST_GUARD = {}

if str(ROOT / 'collector') not in sys.path:
    sys.path.insert(0, str(ROOT / 'collector'))
if str(ROOT / 'tools') not in sys.path:
    sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
import text_similarity as TS  # noqa: E402

ACTION_COMPAT = set(E.ACTION_COMPAT_PAIRS) | set(E.STAGE_AFTERMATH_PAIRS)
OUTLET_NAMES = {
    'advertiser': 'The Advertiser',
    'afr': 'Australian Financial Review',
    'canberra-times': 'The Canberra Times',
    'courier-mail': 'The Courier-Mail',
    'daily-telegraph': 'The Daily Telegraph',
    'guardian-au': 'Guardian Australia',
    'herald-sun': 'Herald Sun',
    'mercury': 'The Mercury',
    'smh': 'The Sydney Morning Herald',
    'the-age': 'The Age',
    'the-australian': 'The Australian',
    'the-west-australian': 'The West Australian',
}


def _field_constraint(a, b):
    if not E.within_event_window(a, b):
        return False
    sa, sb = a.get('subject') or {}, b.get('subject') or {}
    ka = (sa.get('type'), sa.get('key')) if sa.get('key') else None
    kb = (sb.get('type'), sb.get('key')) if sb.get('key') else None
    if ka and kb and ka != kb:
        return False
    aa = a.get('action') if a.get('action') not in ('', None, 'none', 'other') else None
    bb = b.get('action') if b.get('action') not in ('', None, 'none', 'other') else None
    if aa and bb and aa != bb and tuple(sorted((aa, bb))) not in ACTION_COMPAT:
        return False
    pa = sorted(set(SPLIT.record_place_keys(a)))
    pb = sorted(set(SPLIT.record_place_keys(b)))
    if pa and pb and not SPLIT.places_share_chain(sorted(set(pa) | set(pb))):
        return False
    return True


def _card_rows(cards):
    # Articles map is not available here.  The stored record has the fields
    # that the scan used: title, summary, outlet.  outletName is not needed
    # for the outlet-id normalisation done in text_similarity.
    rows = []
    for ci, card in enumerate(cards):
        recs = sorted(
            [r for r in card.get('records') or [] if r.get('articleLink')],
            key=lambda r: (str(r.get('published') or ''),
                           str(r.get('articleLink') or '')))
        if not recs:
            continue
        tokens = []
        outlets = []
        for rec in recs:
            title = str(rec.get('title') or '')
            summary = str(rec.get('summary') or '')
            outlet = rec.get('outlet')
            outlet_name = str(rec.get('outletName') or '')
            if not outlet_name:
                outlet_name = OUTLET_NAMES.get(str(outlet or ''), str(outlet or '').replace('-', ' ').title())
            tokens.extend(TS.normalize_text(title + ' ' + summary, outlet, outlet_name))
            outlets.append(outlet)
        rows.append({
            'cardIndex': ci, 'rep': recs[0], 'tokens': tokens,
            'outlets': sorted({o for o in outlets if o}),
            'outlet': recs[0].get('outlet'),
            'published': E._published_dt(recs[0]),
        })
    return rows


def _similarity_pairs(rows):
    if len(rows) < 2:
        return []
    model = TS.TfidfModel([r['tokens'] for r in rows])
    for i, row in enumerate(rows):
        row['vector'] = model.vectors[i]
        row['norm'] = model.norms[i]
    ordered = sorted(
        rows,
        key=lambda r: (r['published'] or dt.datetime.min.replace(
            tzinfo=dt.timezone.utc), str(r['rep'].get('articleLink') or '')))
    found = []
    seen = set()
    for i in range(len(ordered)):
        a = ordered[i]
        pa = a['published']
        for j in range(i + 1, len(ordered)):
            b = ordered[j]
            pb = b['published']
            if pa and pb and abs((pb - pa).total_seconds()) / 3600.0 > WINDOW_HOURS:
                break
            if not pa or not pb:
                continue
            if a['outlet'] == b['outlet']:
                continue
            if not a['norm'] or not b['norm']:
                continue
            va, vb = a['vector'], b['vector']
            if len(va) > len(vb):
                va, vb = vb, va
            dot = sum(w * vb.get(tok, 0.0) for tok, w in va.items())
            sim = dot / (a['norm'] * b['norm'])
            if sim < THRESHOLD:
                continue
            rep_a, rep_b = a['rep'], b['rep']
            if not E.within_event_window(rep_a, rep_b):
                continue
            mp = E.merge_predicate(rep_a, rep_b)
            if mp.get('decision') == 'merge':
                continue
            if not _field_constraint(rep_a, rep_b):
                continue
            left, right = sorted((a['cardIndex'], b['cardIndex']))
            key = (left, right)
            if key in seen:
                continue
            seen.add(key)
            found.append((sim, a, b))
    found.sort(key=lambda x: (-x[0], str(x[1]['rep'].get('articleLink')),
                              str(x[2]['rep'].get('articleLink'))))
    return found


def _load_truth():
    import review25_missing_field as R25M
    tp = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
    truth, hand_map = {}, set()
    if tp.exists():
        for p in json.loads(tp.read_text()).get('pairs', []):
            if p.get('linkA') and p.get('linkB'):
                key = tuple(sorted((p['linkA'], p['linkB'])))
                truth[key] = p.get('verdict')
                if (p.get('source') != 'review9_full_audit'
                        and p.get('verdict') == 'correct' and p.get('source')):
                    hand_map.add(key)
    return R25M, truth, hand_map


def _card_gate_bad(cards):
    bad = 0
    for card in cards:
        recs = [r for r in card.get('records') or [] if r.get('articleLink')]
        if len({str(r.get('outlet') or '') for r in recs}) < 2:
            continue
        cf = SPLIT.card_fields(recs)
        if (not SPLIT.actions_compatible(cf['actions'])
                or not SPLIT.objects_related(cf['objects'])
                or not SPLIT.places_share_chain(cf['places'])):
            bad += 1
    return bad


def _largest_and_outlet(cards):
    largest = 0
    max_out = 0
    for c in cards:
        recs = [r for r in c.get('records') or [] if r.get('articleLink')]
        if not recs:
            continue
        outs = Counter(str(r.get('outlet') or '') for r in recs)
        if len(outs) < 2:
            continue
        links = {r['articleLink'] for r in recs}
        largest = max(largest, len(links))
        max_out = max(max_out, max(outs.values()))
    return largest, max_out


def merge_cards_text_similarity(cards, enforce_guard=True, threshold=THRESHOLD):
    if not cards:
        return cards
    rows = _card_rows(cards)
    if len(rows) < 2:
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'acceptedEdges': 0, 'mergedComponents': 0})
        return cards
    accepted = _similarity_pairs(rows)
    if not accepted:
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'acceptedEdges': 0, 'mergedComponents': 0,
                           'threshold': threshold})
        return cards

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
    dropped = set()
    new_cards = []
    for root, members in sorted(comps.items(), key=lambda kv: min(kv[1])):
        if len(members) < 2:
            continue
        recs = []
        template = None
        for ci in sorted(members):
            card = cards[ci]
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
    if not new_cards:
        LAST_GUARD.clear()
        LAST_GUARD.update({'ok': True, 'acceptedEdges': 0, 'mergedComponents': 0,
                           'threshold': threshold})
        return cards
    merged_cards = [c for ci, c in enumerate(cards) if ci not in dropped]
    merged_cards.extend(new_cards)

    R25M, truth, hand_map = _load_truth()
    before = R25M._wrong_pairs(cards, truth, hand_map)
    after = R25M._wrong_pairs(merged_cards, truth, hand_map)
    new_wrong = sorted(after - before)
    largest, max_out = _largest_and_outlet(merged_cards)
    gate_bad = _card_gate_bad(merged_cards)
    ok = (len(after) <= MAX_WRONG and not new_wrong
          and largest <= MAX_COMPONENT_RECORDS
          and max_out <= MAX_OUTLET_RECORDS
          and gate_bad == 0)
    LAST_GUARD.clear()
    LAST_GUARD.update({
        'ok': bool(ok), 'threshold': threshold,
        'candidatePairs': len(accepted),
        'acceptedEdges': len(accepted),
        'mergedComponents': len(new_cards),
        'wrongBefore': len(before), 'wrongAfter': len(after),
        'newWrongPairs': new_wrong,
        'largestComponent': largest, 'maxOutletRecords': max_out,
        'cardGateBad': gate_bad,
        'limitWrong': MAX_WRONG,
        'limitLargestComponent': MAX_COMPONENT_RECORDS,
        'limitMaxOutletRecords': MAX_OUTLET_RECORDS,
    })
    if enforce_guard and not ok:
        return cards
    return merged_cards
