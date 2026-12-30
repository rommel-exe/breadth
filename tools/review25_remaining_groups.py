#!/usr/bin/env python3
"""Review 25 remaining-groups census after text-similarity threshold 0.7.

One row per refused cross-outlet pair in each unmerged truth group.  Each row
reports the stored values that refused the join, side by side, with field name
and fieldSource.  This tool does not change any rule.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E  # noqa: E402
import event_2b_audit_score as SCORE  # noqa: E402
import review25_blocking_edges as B  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

OUT_JSON = ROOT / 'docs' / 'review25-remaining-groups.json'
OUT_MD = ROOT / 'docs' / 'review25-remaining-groups.md'

FIELD_FOR = {
    'missing subject': 'subject',
    'subject disagree': 'subject',
    'missing action': 'action',
    'action pair not in the table': 'action',
    'day outside the window': 'day',
    'place veto': 'place',
    'missing place': 'place',
    'other': 'other',
}
ORDER = ['missing subject', 'subject disagree', 'missing action',
         'action pair not in the table', 'day outside the window',
         'place veto', 'missing place', 'other']


def source_for(rec, field):
    rec = rec or {}
    fs = rec.get('fieldSources') or {}
    if field in fs and fs.get(field):
        return fs[field]
    if field == 'subject':
        subj = rec.get('subject') or {}
        if not subj or not subj.get('key'):
            return 'missing'
        return subj.get('source') or 'headline'
    if field == 'action':
        act = rec.get('action')
        if act in (None, '', 'none', 'other'):
            return 'missing'
        return 'headline'
    if field == 'place':
        place = rec.get('place') or {}
        if not place or not (place.get('key') or place.get('text')):
            return 'missing'
        return place.get('source') or 'headline'
    if field == 'day':
        day = rec.get('day') or {}
        if not day.get('iso'):
            return 'missing'
        return day.get('source') or 'publish_day'
    return 'missing'


def raw_value(rec, field):
    rec = rec or {}
    if field == 'subject':
        return rec.get('subject')
    if field == 'action':
        return rec.get('action')
    if field == 'place':
        return rec.get('place')
    if field == 'day':
        return rec.get('day')
    return None


def display_value(rec, field):
    rec = rec or {}
    if field == 'subject':
        subj = rec.get('subject') or {}
        if not subj or not subj.get('key'):
            return '<missing>'
        return '%s:%s' % (subj.get('type') or '?', subj.get('key'))
    if field == 'action':
        act = rec.get('action')
        if act in (None, '', 'none', 'other'):
            return '<missing>'
        return str(act)
    if field == 'place':
        keys = B.place_keys(rec)
        if keys:
            return '/'.join(keys)
        place = rec.get('place') or {}
        if place.get('text') or place.get('key'):
            return str(place.get('text') or place.get('key'))
        return '<missing>'
    if field == 'day':
        day = rec.get('day') or {}
        iso = day.get('iso') or day.get('day')
        return str(iso) if iso else '<missing>'
    return '<missing>'


def make_blocker(rec_a, rec_b, category, raw=None):
    field = FIELD_FOR.get(category, 'other')
    if field == 'other':
        v1 = raw[1] if raw and len(raw) > 1 else None
        v2 = raw[2] if raw and len(raw) > 2 else None
        return {
            'field': 'other',
            'blockingReason': category,
            'valueA': v1,
            'valueB': v2,
            'displayA': v1,
            'displayB': v2,
            'fieldSourceA': 'derived',
            'fieldSourceB': 'derived',
        }
    return {
        'field': field,
        'blockingReason': category,
        'valueA': raw_value(rec_a, field),
        'valueB': raw_value(rec_b, field),
        'displayA': display_value(rec_a, field),
        'displayB': display_value(rec_b, field),
        'fieldSourceA': source_for(rec_a, field),
        'fieldSourceB': source_for(rec_b, field),
    }


def main():
    idx, stories, articles = load_fixture()
    acts = E.load_actions()
    aliases = E.load_aliases()
    ab = {a['id']: a for a in acts}
    by_link = {a.get('link'): a for a in articles}

    records, cards = E.build_cards(articles)
    for r in records:
        E.event_fields(r)
    cards, _splits = SPLIT.split_cards(cards)
    card_of = {r.get('articleLink'): c for c in cards
               for r in c.get('records') or [] if r.get('articleLink')}
    rec_of = {r.get('articleLink'): r for c in cards
              for r in c.get('records') or [] if r.get('articleLink')}

    audit_rows = SCORE.parse_audit((ROOT / 'docs/event-2a-audit.md').read_text())
    for row in audit_rows:
        story = next((s for s in stories if s['id'] == row['id']), None)
        row['outletForLink'] = {}
        if story:
            for out in story.get('outlets') or []:
                for art in out.get('articles') or []:
                    if isinstance(art, dict) and art.get('link'):
                        row['outletForLink'][art['link']] = out.get('outlet')
    _truth, event_groups = SCORE.build_audit_truth(audit_rows, stories)
    labels = {int(g['n']): g for g in json.loads(
        (ROOT / 'docs' / 'event-2b-group-labels.json').read_text())['groups']}
    multi = [g for g in event_groups.values() if len(g['links']) >= 2]
    gmap = {n: g for n, g in enumerate(multi, 1)
            if labels.get(n, {}).get('label') == 'news' and n not in (11, 14, 24)}

    def record_for(link):
        rec = rec_of.get(link)
        if rec is None:
            art = by_link.get(link)
            if art:
                rec = E.extract_record(art, acts, aliases, None)
                E.apply_empty_field_fallback(rec, ab, aliases)
                E.event_fields(rec)
        return rec

    groups_out = []
    pair_rows = []
    for gid in sorted(gmap):
        links = sorted(gmap[gid]['links'])
        card_by_link = {link: (card_of.get(link) or {}).get('id') for link in links}
        cids = {card_by_link.get(link) for link in links}
        merged = len(cids) == 1 and None not in cids
        if merged:
            continue
        rec_by_link = {link: record_for(link) for link in links}
        records_meta = []
        for link in links:
            rec = rec_by_link.get(link) or {}
            art = by_link.get(link) or {}
            records_meta.append({
                'recordId': link,
                'outlet': rec.get('outlet') or art.get('outlet'),
                'cardId': card_by_link.get(link),
                'headline': rec.get('title') or art.get('title') or '',
                'fieldSources': {
                    f: source_for(rec, f)
                    for f in ('subject', 'action', 'place', 'day')
                },
            })
        group_pairs = []
        for i in range(len(links)):
            for j in range(i + 1, len(links)):
                la, lb = links[i], links[j]
                ra, rb = rec_by_link.get(la) or {}, rec_by_link.get(lb) or {}
                oa = ra.get('outlet') or (by_link.get(la) or {}).get('outlet')
                ob = rb.get('outlet') or (by_link.get(lb) or {}).get('outlet')
                if not oa or not ob or oa == ob:
                    continue
                ca, cb = card_by_link.get(la), card_by_link.get(lb)
                if ca is not None and ca == cb:
                    continue
                raw_blockers = B.blockers(ra, rb)
                if not raw_blockers:
                    proof = E.pair_identity_proof(ra, rb)
                    reason = proof.get('reason') or 'cards remain separate after 0.7'
                    raw_blockers = [('other', reason, 'cards separate')]
                cats = {x[0] for x in raw_blockers}
                ordered_cats = sorted(
                    cats, key=lambda c: ORDER.index(c) if c in ORDER else 99)
                blockers = []
                seen_fields = set()
                for cat in ordered_cats:
                    if cat in ('missing subject', 'subject disagree'):
                        field = 'subject'
                    elif cat in ('missing action', 'action pair not in the table'):
                        field = 'action'
                    elif cat == 'day outside the window':
                        field = 'day'
                    elif cat in ('place veto', 'missing place'):
                        field = 'place'
                    else:
                        field = 'other'
                    if field in seen_fields and field != 'other':
                        continue
                    seen_fields.add(field)
                    raw = next((x for x in raw_blockers if x[0] == cat), None)
                    blockers.append(make_blocker(ra, rb, cat, raw))
                primary = ordered_cats[0] if ordered_cats else 'other'
                pair_id = 'G%d-P%02d' % (gid, len(group_pairs) + 1)
                group_pairs.append({
                    'pairId': pair_id,
                    'group': gid,
                    'recordA': la,
                    'recordB': lb,
                    'outletA': oa,
                    'outletB': ob,
                    'cardA': ca,
                    'cardB': cb,
                    'headlineA': ra.get('title') or (by_link.get(la) or {}).get('title') or '',
                    'headlineB': rb.get('title') or (by_link.get(lb) or {}).get('title') or '',
                    'blockingReason': primary,
                    'blockingReasons': ordered_cats,
                    'blockers': blockers,
                })
        pair_rows.extend(group_pairs)
        field_sets = []
        for p in group_pairs:
            fs = {b['field'] for b in p['blockers'] if b['field'] != 'other'}
            field_sets.append(fs)
        union = set().union(*field_sets) if field_sets else set()
        one_field = None
        if field_sets and all(fs for fs in field_sets) and len(union) == 1:
            only = next(iter(union))
            if only in ('subject', 'action', 'place', 'day'):
                one_field = only
        groups_out.append({
            'group': gid,
            'recordIds': links,
            'outlets': sorted({m['outlet'] for m in records_meta if m['outlet']}),
            'records': records_meta,
            'cardIds': sorted({v for v in card_by_link.values() if v}),
            'headlines': sorted({m['headline'] for m in records_meta if m['headline']}),
            'refusedPairCount': len(group_pairs),
            'blockingReasonCounts': dict(collections.Counter(
                p['blockingReason'] for p in group_pairs)),
            'blockerFields': sorted(union),
            'oneFieldAway': one_field,
        })

    rows_by_reason = dict(collections.Counter(p['blockingReason'] for p in pair_rows))
    blocker_occurrences = dict(collections.Counter(
        b['blockingReason'] for p in pair_rows for b in p['blockers']))
    one_field_groups = [
        {'group': g['group'], 'field': g['oneFieldAway'],
         'refusedPairCount': g['refusedPairCount']}
        for g in groups_out if g['oneFieldAway']
    ]
    audit_path = ROOT / 'docs' / 'event-2b-review10-audit.json'
    audit = json.loads(audit_path.read_text()) if audit_path.exists() else {}
    doc = {
        'review': 25,
        'branch': 'review25/best-combo',
        'afterThreshold': 0.7,
        'baselineAfterRule': {
            'recall': f"{audit.get('recallReal84')}/{audit.get('realGroups')}",
            'recall68': f"{audit.get('recall68')}/{audit.get('realGroups68')}",
            'wrongCorrected': audit.get('wrongMergedPairsCorrected'),
            'wrongRaw': audit.get('wrongMergedPairsRaw'),
            'cards': audit.get('cards'),
            'mergedPairs': audit.get('totalMergedPairs'),
        },
        'unmergedGroupCount': len(groups_out),
        'refusedPairRowCount': len(pair_rows),
        'rowsByBlockingReason': {r: rows_by_reason.get(r, 0) for r in ORDER
                                 if rows_by_reason.get(r, 0)},
        'blockerOccurrencesByReason': {r: blocker_occurrences.get(r, 0)
                                       for r in ORDER if blocker_occurrences.get(r, 0)},
        'groupsWithOneFieldAway': len(one_field_groups),
        'oneFieldAwayGroups': one_field_groups,
        'groups': groups_out,
        'rows': pair_rows,
    }
    OUT_JSON.write_text(json.dumps(doc, indent=1, default=str) + '\n', encoding='utf-8')

    lines = [
        '# Review 25 remaining groups after 0.7 text similarity', '',
        f"Threshold **0.7** is in the default path. Baseline after the rule: "
        f"recall **{doc['baselineAfterRule']['recall']}**, recall68 "
        f"**{doc['baselineAfterRule']['recall68']}**, wrong "
        f"**{doc['baselineAfterRule']['wrongCorrected']} corrected / "
        f"{doc['baselineAfterRule']['wrongRaw']} raw**, cards "
        f"**{doc['baselineAfterRule']['cards']}**, mergedPairs "
        f"**{doc['baselineAfterRule']['mergedPairs']}**.", '',
        f"Unmerged news groups: **{len(groups_out)}**. "
        f"Refused cross-outlet pair rows: **{len(pair_rows)}** (one row per pair).", '',
        '## Rows by blocking reason', '',
        '| Blocking reason (primary) | Rows |', '|---|---:|',
    ]
    for reason in ORDER:
        if rows_by_reason.get(reason):
            lines.append(f"| {reason} | {rows_by_reason[reason]} |")
    lines += ['', 'Blocker occurrences (a pair can have more than one blocker):', '',
              '| Blocking reason | Occurrences |', '|---|---:|']
    for reason in ORDER:
        if blocker_occurrences.get(reason):
            lines.append(f"| {reason} | {blocker_occurrences[reason]} |")
    lines += [
        '', '## Groups that would merge if one single field agreed', '',
    ]
    if one_field_groups:
        lines += ['| Group | Field | Refused pairs |', '|---:|---|---:|']
        for g in one_field_groups:
            lines.append(f"| G{g['group']} | {g['field']} | {g['refusedPairCount']} |")
    else:
        lines.append('No group has all refused pairs blocked by one single field.')
    lines += ['', '## Refused pair rows by group', '']
    by_group = collections.defaultdict(list)
    for p in pair_rows:
        by_group[p['group']].append(p)
    for g in groups_out:
        lines += [
            f"### Group {g['group']}", '',
            'Record ids: ' + ', '.join(f"`{rid}`" for rid in g['recordIds']),
            '',
            'Outlet ids: ' + ', '.join(g['outlets']),
            '',
        ]
        if g['oneFieldAway']:
            lines += [f"Would merge if one field agreed: **{g['oneFieldAway']}**.", '']
        if g['blockingReasonCounts']:
            lines += [
                'Blocking reasons: ' + ', '.join(
                    f"{k} ({v})" for k, v in sorted(
                        g['blockingReasonCounts'].items(),
                        key=lambda kv: ORDER.index(kv[0]) if kv[0] in ORDER else 99)),
                '',
            ]
        gp = by_group.get(g['group'], [])
        if not gp:
            lines += ['No refused cross-outlet pair found in this group.', '']
            continue
        lines += [
            '| Pair | Record A (outlet) | Record B (outlet) | Blocking reason | Field | Stored value A (fieldSource) | Stored value B (fieldSource) |',
            '|---|---|---|---|---|---|---|',
        ]
        for p in gp:
            fields = '<br>'.join(b['field'] for b in p['blockers'])
            va = '<br>'.join(
                f"{str(b['displayA']).replace('|', '/')} ({b['fieldSourceA']})"
                for b in p['blockers'])
            vb = '<br>'.join(
                f"{str(b['displayB']).replace('|', '/')} ({b['fieldSourceB']})"
                for b in p['blockers'])
            lines.append(
                f"| {p['pairId']} | `{p['recordA']}` ({p['outletA']}) | "
                f"`{p['recordB']}` ({p['outletB']}) | {p['blockingReason']} | "
                f"{fields} | {va} | {vb} |")
        lines.append('')
    OUT_MD.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('wrote', OUT_JSON.name, OUT_MD.name)
    print(json.dumps({
        'unmergedGroupCount': len(groups_out),
        'refusedPairRowCount': len(pair_rows),
        'rowsByBlockingReason': doc['rowsByBlockingReason'],
        'blockerOccurrencesByReason': doc['blockerOccurrencesByReason'],
        'oneFieldAwayGroups': one_field_groups,
        'largestGroups': sorted(
            [{'group': g['group'], 'rows': g['refusedPairCount']} for g in groups_out],
            key=lambda x: -x['rows'])[:10],
    }, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
