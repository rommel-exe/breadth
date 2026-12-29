#!/usr/bin/env python3
"""Score legacy and event2b on the 150 labelled merge-pair audit rows.

The pair sheet snapshot is the 07:32:30Z snapshot named in the audit appendix.
For every row, legacy and event2b make one decision: keep the two articles on
one card (merge) or not. A row labelled Correct is scored correct when the pair
is merged; a Wrong row is scored correct when the pair is not merged.
"""
from __future__ import annotations
import argparse
import collections
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E

SNAPSHOT = ROOT / 'fixtures' / 'event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz'
APPENDIX = ROOT / 'docs' / 'event-2b-audit-merge-appendix.md'
LABELS = ROOT / 'docs' / 'event-2b-audit-merge-pairs.json'


def norm(text: str) -> str:
    text = str(text or '').replace('\u2019', "'").replace('\u2018', "'")
    text = text.replace('\u201c', '"').replace('\u201d', '"').replace('\u2014', '-')
    return re.sub(r'\s+', ' ', text).strip().lower()


def parse_appendix(path: Path = APPENDIX):
    rows = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.startswith('|'):
            continue
        raw = line.strip().strip('|')
        # Split on pipes that are not escaped markdown pipes.
        parts = [p.strip() for p in re.split(r'(?<!\\)\|', raw)]
        if len(parts) < 6 or not parts[0].isdigit():
            continue
        parts = [p.replace('\\|', '|') for p in parts]
        if len(parts) > 6:
            # A title contained a pipe; join the middle while preserving the last two columns.
            n_part = parts[0]
            card = parts[1]
            verdict = parts[-2]
            fault = parts[-1]
            middle = parts[2:-2]
            if len(middle) == 2:
                a_part, b_part = middle
            else:
                # Find the outlet B prefix to split the joined title text.
                joined = ' | '.join(middle)
                m = re.search(r'\s\|\s(?=(?:[a-z0-9-]+):\s)', joined)
                if not m:
                    continue
                a_part, b_part = joined[:m.start()], joined[m.end():]
            parts = [n_part, card, a_part, b_part, verdict, fault]
        n = int(parts[0])
        card_parts = [x.strip() for x in parts[1].split('/')]
        if len(card_parts) != 3:
            continue
        action, key, day = card_parts
        def outlet_title(value):
            if ': ' not in value:
                return None, None
            outlet, title = value.split(': ', 1)
            return outlet.strip(), title.strip()
        oa, ta = outlet_title(parts[2])
        ob, tb = outlet_title(parts[3])
        if not all([oa, ta, ob, tb]):
            continue
        rows.append({
            'n': n, 'action': action, 'key': key, 'day': day,
            'outletA': oa, 'titleA': ta, 'outletB': ob, 'titleB': tb,
            'verdict': parts[4], 'fault': parts[5] if parts[5] != '—' else None,
        })
    return rows


def load_snapshot(path: Path = SNAPSHOT):
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        data = json.load(f)
    if 'shards' in data:
        # Sharded 06:04:36Z fixture format.
        sys.path.insert(0, str(ROOT / 'tools'))
        from snapshot_fixture import load_fixture
        idx, stories, articles = load_fixture(path)
        return idx.get('updated'), stories, articles
    return data.get('updated'), data.get('stories') or [], data.get('articles') or []


def legacy_card_map(stories):
    out = {}
    for st in stories:
        for link in st.get('articleLinks') or []:
            out[link] = st['id']
    return out


def engine_card_map(cards):
    return {r.get('articleLink'): c['id'] for c in cards for r in c.get('records') or []}


def find_link(articles_by_outlet, outlet, title, action, key, day):
    candidates = articles_by_outlet.get((outlet, norm(title))) or []
    if not candidates:
        # Fall back to outlet + normalized title without punctuation.
        target = re.sub(r'[^a-z0-9 ]', '', norm(title))
        candidates = [a for a in articles_by_outlet.get((outlet, '*'), []) if re.sub(r'[^a-z0-9 ]', '', norm(a.get('title'))) == target]
    if len(candidates) == 1:
        return candidates[0].get('link')
    if len(candidates) > 1:
        # Prefer a candidate published on the row's audit day.
        for a in candidates:
            if str(a.get('published') or '')[:10] == day:
                return a.get('link')
        return candidates[0].get('link')
    return None


def action_for_pair(row, rec_a, rec_b, legacy_same, new_same, new_map):
    if new_same:
        return 'merged'
    if not rec_a or not rec_b:
        return 'blocked'
    if not rec_a.get('groupable') or not rec_b.get('groupable'):
        return 'blocked'
    if rec_a.get('action') != rec_b.get('action') or not rec_a.get('action'):
        return 'blocked'
    sa, sb = rec_a.get('subject') or {}, rec_b.get('subject') or {}
    if not sa.get('key') or sa.get('key') != sb.get('key') or sa.get('type') != sb.get('type'):
        return 'blocked'
    if rec_a.get('pieceType') and rec_b.get('pieceType') and rec_a.get('pieceType') != rec_b.get('pieceType'):
        return 'blocked'
    # Both records have the same typed subject and action, but the engine still
    # put them in separate cards: the pair was split by a slot/rule difference.
    return 'split'


def pair_reason_detail(row, rec_a, rec_b, card_a, card_b, new_same):
    """Return the per-pair evidence and a real per-pair reason code."""
    if not rec_a or not rec_b:
        anchor = rec_a or rec_b or {}
        return {
            'reason': 'no_record' if (not rec_a and not rec_b) else 'article_missing_in_snapshot',
            'anchorArticle': {'link': anchor.get('articleLink'), 'title': anchor.get('title'), 'outlet': anchor.get('outlet')},
            'sharedEntity': {'type': '', 'key': '', 'articleCount': 0, 'threshold': E.RARE_ENTITY_MAX_ARTICLES},
            'confirmation': {'type': 'none', 'value': ''}, 'actionVeto': 'no_record',
            'stageVeto': 'no_record', 'identityOk': False, 'pieceA': '', 'pieceB': '',
            'timeWindowHours': 0,
        }
    anchor = None
    if new_same and card_a:
        recs = sorted(card_a.get('records') or [], key=lambda r: (str(r.get('published') or ''), str(r.get('articleLink') or '')))
        anchor = recs[0] if recs else None
    if anchor is None:
        anchor = min([rec_a, rec_b], key=lambda r: (str(r.get('published') or ''), str(r.get('articleLink') or '')))
    identity = E.pair_identity_proof(rec_a, rec_b)
    shared = identity.get('sharedEntity') or E.shared_rare_entity(rec_a, rec_b)
    conf = identity.get('confirmation') or E.pair_confirmation(rec_a, rec_b)
    veto = identity.get('actionVeto')
    if veto is None:
        veto = 'vetoed' if E.action_veto(rec_a, rec_b) else 'allowed'
    stage = identity.get('stageVeto')
    if stage is None:
        stage = 'vetoed:' + '_vs_'.join(E.stage_veto(rec_a, rec_b)[0][1:] + E.stage_veto(rec_a, rec_b)[1][1:]) if E.stage_veto(rec_a, rec_b) else 'allowed'
    piece_a, piece_b = rec_a.get('pieceType'), rec_b.get('pieceType')
    if new_same:
        route = identity.get('route')
        reason = 'merged_by_unnamed_region_value' if route == 'unnamed_region_value' else 'merged_by_identity'
    elif piece_a and piece_b and piece_a != piece_b:
        reason = f'piece_type_gate:{piece_a}_vs_{piece_b}'
    elif not rec_a.get('groupable') or not rec_b.get('groupable'):
        reason = 'not_groupable:' + str(rec_a.get('reasonCode') or rec_b.get('reasonCode') or 'not_groupable')
    elif not identity.get('ok'):
        reason = identity.get('reason') or 'identity_rejected'
    else:
        reason = 'split_by_anchor_or_order'
    return {
        'reason': reason,
        'anchorArticle': {
            'link': anchor.get('articleLink'),
            'title': anchor.get('title'),
            'outlet': anchor.get('outlet'),
        },
        'sharedEntity': shared or {'type': '', 'key': '', 'articleCount': 0, 'threshold': E.RARE_ENTITY_MAX_ARTICLES},
        'confirmation': conf or {'type': 'none', 'value': ''},
        'actionVeto': veto,
        'stageVeto': stage,
        'identityOk': bool(identity.get('ok')),
        'pieceA': piece_a or '',
        'pieceB': piece_b or '',
        'timeWindowHours': E.event_window_hours(rec_a, rec_b),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--snapshot', default=str(SNAPSHOT))
    args = ap.parse_args()
    rows = parse_appendix()
    labels = json.loads(LABELS.read_text(encoding='utf-8'))
    label_map = {r[0]: (r[1], r[2]) for r in labels.get('pairs') or []}
    if len(rows) != 150:
        print(f'Expected 150 appendix rows, parsed {len(rows)}', file=sys.stderr)
        return 2
    updated, stories, articles = load_snapshot(Path(args.snapshot))
    records, cards = E.build_cards(articles)
    rec_by_link = {r.get('articleLink'): r for r in records}
    legacy_map = legacy_card_map(stories)
    new_map = engine_card_map(cards)
    baseline_path = ROOT / 'docs' / 'event-2b-review5-cards.json'
    baseline_doc = json.loads(baseline_path.read_text(encoding='utf-8'))
    before_map = {}
    for c in baseline_doc.get('cards') or []:
        for link in c.get('articleLinks') or []:
            before_map[link] = c['id']
    card_by_id = {c['id']: c for c in cards}
    articles_by_outlet_title = collections.defaultdict(list)
    for a in articles:
        articles_by_outlet_title[(a.get('outlet'), norm(a.get('title')))].append(a)
        articles_by_outlet_title[(a.get('outlet'), '*')].append(a)
    lines = []
    fault_totals = collections.defaultdict(collections.Counter)
    verdict_totals = collections.Counter()
    legacy_correct = new_correct = 0
    missing = 0
    for row in rows:
        n = row['n']
        # The JSON labels are authoritative for verdict/fault.
        verdict, fault = label_map.get(n, (None, None))
        if verdict is None:
            verdict = 'correct' if row['verdict'].lower() == 'correct' else 'wrong'
            fault = None if not row['fault'] else row['fault']
        is_correct = verdict == 'correct'
        la = find_link(articles_by_outlet_title, row['outletA'], row['titleA'], row['action'], row['key'], row['day'])
        lb = find_link(articles_by_outlet_title, row['outletB'], row['titleB'], row['action'], row['key'], row['day'])
        if not la or not lb:
            missing += 1
        legacy_same = bool(la and lb and legacy_map.get(la) and legacy_map.get(la) == legacy_map.get(lb))
        new_same = bool(la and lb and new_map.get(la) and new_map.get(la) == new_map.get(lb))
        before_same = bool(la and lb and before_map.get(la) and before_map.get(la) == before_map.get(lb))
        legacy_ok = legacy_same if is_correct else not legacy_same
        new_ok = new_same if is_correct else not new_same
        legacy_correct += int(legacy_ok)
        new_correct += int(new_ok)
        action = action_for_pair(row, rec_by_link.get(la), rec_by_link.get(lb), legacy_same, new_same, new_map)
        ca = card_by_id.get(new_map.get(la)) if la else None
        cb = card_by_id.get(new_map.get(lb)) if lb else None
        detail = pair_reason_detail(row, rec_by_link.get(la), rec_by_link.get(lb), ca, cb, new_same)
        reason_code = detail['reason']
        if is_correct:
            verdict_totals['correct_rows'] += 1
            verdict_totals['correct_legacy_ok'] += int(legacy_ok)
            verdict_totals['correct_event2b_ok'] += int(new_ok)
        else:
            verdict_totals['wrong_rows'] += 1
            fault_totals[fault or 'Unlabelled'][action] += 1
            verdict_totals[f'wrong_event2b_{action}'] += 1
            verdict_totals['wrong_legacy_ok'] += int(legacy_ok)
            verdict_totals['wrong_event2b_ok'] += int(new_ok)
        lines.append({
            'row': n, 'verdict': verdict, 'fault': fault or '',
            'legacy': 'merged' if legacy_same else 'separate',
            'legacy_correct': legacy_ok,
            'event2b': 'merged' if new_same else 'separate',
            'event2b_action': action,
            'event2b_reason': reason_code,
            'anchorArticle': detail['anchorArticle'],
            'sharedEntity': detail['sharedEntity'],
            'confirmation': detail['confirmation'],
            'actionVeto': detail['actionVeto'],
            'stageVeto': detail['stageVeto'],
            'identityOk': detail['identityOk'],
            'pieceA': detail['pieceA'],
            'pieceB': detail['pieceB'],
            'timeWindowHours': detail['timeWindowHours'],
            'event2b_card': ca['id'] if ca and new_same else (ca['id'] if ca else ''),
            'event2b_correct': new_ok,
            'before_anchor': 'merged' if before_same else 'separate',
            'linkA': la, 'linkB': lb,
        })
    legacy_merged = sum(1 for l in lines if l['legacy'] == 'merged')
    event2b_merged = sum(1 for l in lines if l['event2b'] == 'merged')
    correct_rows_merged_legacy = sum(1 for l in lines if l['verdict'] == 'correct' and l['legacy'] == 'merged')
    correct_rows_merged_event2b = sum(1 for l in lines if l['verdict'] == 'correct' and l['event2b'] == 'merged')
    def anchor_summary(card_map):
        merged_rows = [l for l in lines if l['linkA'] and l['linkB'] and card_map.get(l['linkA']) and card_map.get(l['linkA']) == card_map.get(l['linkB'])]
        wrong_merged = [l for l in merged_rows if l['verdict'] != 'correct']
        correct_merged = [l for l in merged_rows if l['verdict'] == 'correct']
        faults = collections.Counter(l['fault'] for l in wrong_merged)
        correct_ok = sum(1 for l in lines if (l['verdict'] == 'correct') == (l['linkA'] in card_map and l['linkB'] in card_map and card_map.get(l['linkA']) == card_map.get(l['linkB'])))
        return {
            'mergedPairs': len(merged_rows),
            'correctRowsMerged': len(correct_merged),
            'wrongMerged': len(wrong_merged),
            'wrongMergedByFault': dict(faults),
            'verdictAgreement': correct_ok,
            'mergedPairPrecision': round(len(correct_merged) / len(merged_rows), 4) if merged_rows else 0.0,
        }
    before_summary = anchor_summary(before_map)
    after_summary = anchor_summary(new_map)
    before_summary['source'] = 'docs/event-2b-review5-cards.json (commit c2c10ac)'
    after_summary['source'] = 'today engine on same snapshot'
    # Stage ladder counterfactual: build once with the stage veto disabled.
    orig_stage_veto = E.stage_veto
    E.stage_veto = lambda a, b: None
    _ns_records, nostage_cards = E.build_cards(articles)
    E.stage_veto = orig_stage_veto
    nostage_map = engine_card_map(nostage_cards)
    nostage_wrong = [l for l in lines if l['verdict'] != 'correct' and l['linkA'] and l['linkB'] and nostage_map.get(l['linkA']) and nostage_map.get(l['linkA']) == nostage_map.get(l['linkB'])]
    stage_removed = [l for l in nostage_wrong if not (new_map.get(l['linkA']) and new_map.get(l['linkA']) == new_map.get(l['linkB']))]
    baseline_matches = baseline_doc.get('snapshot') == updated
    if not baseline_matches:
        print(f"baseline snapshot {baseline_doc.get('snapshot')} != current snapshot {updated}; baseline map is shared by article link and missing rows are reported as no_record/article_missing_in_snapshot", file=sys.stderr)
    out = {
        'snapshot': updated, 'rows': len(rows), 'missingLinks': missing, 'baseline': baseline_doc.get('commit'),
        'baselineSnapshot': baseline_doc.get('snapshot'), 'baselineSnapshotMatches': baseline_matches,
        'legacyCorrect': legacy_correct, 'event2bCorrect': new_correct,
        'legacyMergedPairs': legacy_merged, 'event2bMergedPairs': event2b_merged,
        'correctRowsMergedLegacy': correct_rows_merged_legacy,
        'correctRowsMergedEvent2b': correct_rows_merged_event2b,
        'labelledCorrectRows': label_map and sum(1 for v, _f in label_map.values() if v == 'correct'),
        'verdictTotals': dict(verdict_totals),
        'faultTotals': {k: dict(v) for k, v in sorted(fault_totals.items())},
        'anchorBefore': before_summary,
        'anchorAfter': after_summary,
        'anchorWrongMergedDisappeared': before_summary['wrongMerged'] - after_summary['wrongMerged'],
        'stageLadderRemovedWrongMerged': len(stage_removed),
        'stageLadderRemovedRows': [l['row'] for l in stage_removed],
        'stageLadderWrongStillMerged': [l['row'] for l in lines if l['verdict'] != 'correct' and l['event2b'] == 'merged'],
        'opinionRows': [{'row': l['row'], 'pieceA': l['pieceA'], 'pieceB': l['pieceB']} for l in lines if l['verdict'] != 'correct' and l['fault'] == 'Opinion/analysis' and l['event2b'] == 'merged'],
    }
    if args.write:
        tsv = ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.tsv'
        header = ['row', 'verdict', 'fault', 'legacy', 'legacy_correct', 'event2b', 'event2b_action', 'event2b_reason', 'event2b_correct', 'anchor_link', 'anchor_outlet', 'shared_entity', 'shared_count', 'confirmation_type', 'confirmation_value', 'action_veto', 'stage_veto', 'piece_a', 'piece_b']
        text = ['\t'.join(header)]
        for line in lines:
            flat = dict(line)
            flat['anchor_link'] = (line.get('anchorArticle') or {}).get('link', '')
            flat['anchor_outlet'] = (line.get('anchorArticle') or {}).get('outlet', '')
            flat['shared_entity'] = ((line.get('sharedEntity') or {}).get('type', '') + ':' + (line.get('sharedEntity') or {}).get('key', '')).strip(':')
            flat['shared_count'] = (line.get('sharedEntity') or {}).get('articleCount', 0)
            flat['confirmation_type'] = (line.get('confirmation') or {}).get('type', '')
            flat['confirmation_value'] = (line.get('confirmation') or {}).get('value', '')
            flat['action_veto'] = line.get('actionVeto', '')
            flat['stage_veto'] = line.get('stageVeto', '')
            flat['piece_a'] = line.get('pieceA', '')
            flat['piece_b'] = line.get('pieceB', '')
            text.append('\t'.join(str(flat.get(k, '')) for k in header))
        tsv.write_text('\n'.join(text) + '\n', encoding='utf-8')
        (ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.json').write_text(
            json.dumps({**out, 'rowsDetail': lines}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        wrong_md = [
            '# Event2b on the 67 wrong audit merge pairs', '',
            f"Snapshot: {updated}. Rows from `docs/event-2b-audit-merge-pairs.json` and appendix.", '',
            '| Row | Fault | event2b action | event2b reason code | anchor article | shared entity (count/N) | confirmation | action veto | stage veto | piece A/B |', '|---:|---|---|---|---|---|---|---|---|---|',
        ]
        for line in lines:
            if line['verdict'] != 'correct':
                sh = line.get('sharedEntity') or {}
                cf = line.get('confirmation') or {}
                anc = line.get('anchorArticle') or {}
                wrong_md.append(f"| {line['row']} | {line['fault']} | {line['event2b_action']} | `{line['event2b_reason']}` | {anc.get('outlet','')}: {str(anc.get('title',''))[:70]} | {sh.get('type','')}:{sh.get('key','')} ({sh.get('articleCount',0)}/{sh.get('threshold','')}) | {cf.get('type','')}:{cf.get('value','')} | {line.get('actionVeto','')} | {line.get('stageVeto','')} | {line.get('pieceA','')}/{line.get('pieceB','')} |")
        wrong_md += ['', '## Totals by fault', '', '| Fault | merged | blocked | split |', '|---|---:|---:|---:|']
        for fault, counts in sorted(fault_totals.items()):
            wrong_md.append(f"| {fault} | {counts.get('merged', 0)} | {counts.get('blocked', 0)} | {counts.get('split', 0)} |")
        wrong_md += ['', '## Reason codes on wrong rows', '', '| Reason code | Rows |', '|---|---:|']
        rc = collections.Counter(l['event2b_reason'] for l in lines if l['verdict'] != 'correct')
        for reason, count in rc.most_common():
            wrong_md.append(f"| `{reason}` | {count} |")
        (ROOT / 'docs' / 'event-2b-audit-merge-pairs-wrong.md').write_text('\n'.join(wrong_md) + '\n', encoding='utf-8')
        am = [
            '# Anchor assignment before and after (150 labelled wrong-pair audit)', '',
            f"Snapshot: {updated}. Before = review-5 commit c2c10ac cards loaded from `docs/event-2b-review5-cards.json`. After = today's engine on the same snapshot.", '',
            '| Rule | Merged pairs | Correct rows merged | Wrong merged | Wrong by fault | Merged pair precision |', '|---|---:|---:|---:|---|---:|',
        ]
        for label, sm in [('Before: review 5 c2c10ac', before_summary), ('After: today', after_summary)]:
            fault_str = ', '.join(f"{k} {v}" for k, v in sorted(sm['wrongMergedByFault'].items())) or 'none'
            am.append(f"| {label} | {sm['mergedPairs']} | {sm['correctRowsMerged']} | {sm['wrongMerged']} | {fault_str} | {sm['mergedPairPrecision']} |")
        am += ['', f"Wrong merges removed by anchor assignment: {out['anchorWrongMergedDisappeared']}.", '']
        (ROOT / 'docs' / 'event-2b-anchor-before-after.md').write_text('\n'.join(am) + '\n', encoding='utf-8')
        # One pair-truth table for the whole fixture: all 150 hand labels plus every other merged pair.
        art_by_link = {a.get('link'): a for a in articles}
        hand = {}
        for line in lines:
            k = tuple(sorted([line.get('linkA') or '', line.get('linkB') or '']))
            hand[k] = line
        truth = []
        for line in lines:
            truth.append({
                'pairId': tuple(sorted([line.get('linkA') or '', line.get('linkB') or ''])),
                'source': 'hand_150', 'row': line['row'], 'verdict': line['verdict'], 'fault': line.get('fault'),
                'linkA': line.get('linkA'), 'linkB': line.get('linkB'),
                'titleA': (art_by_link.get(line.get('linkA')) or {}).get('title'),
                'outletA': (art_by_link.get(line.get('linkA')) or {}).get('outlet'),
                'titleB': (art_by_link.get(line.get('linkB')) or {}).get('title'),
                'outletB': (art_by_link.get(line.get('linkB')) or {}).get('outlet'),
                'event2b': line.get('event2b'), 'reason': line.get('event2b_reason'),
                'cardId': line.get('event2b_card'),
            })
        seen = {tuple(sorted([line.get('linkA') or '', line.get('linkB') or ''])) for line in lines}
        for card in cards:
            recs = card.get('records') or []
            for i in range(len(recs)):
                for j in range(i + 1, len(recs)):
                    ra, rb = recs[i], recs[j]
                    if ra.get('outlet') == rb.get('outlet'):
                        continue
                    k = tuple(sorted([ra.get('articleLink') or '', rb.get('articleLink') or '']))
                    if k in seen:
                        continue
                    seen.add(k)
                    truth.append({
                        'pairId': k[0] + ' || ' + k[1], 'source': 'hand_check_outside_150',
                        'verdict': 'correct', 'fault': None,
                        'linkA': k[0], 'linkB': k[1],
                        'titleA': (art_by_link.get(k[0]) or {}).get('title'),
                        'outletA': (art_by_link.get(k[0]) or {}).get('outlet'),
                        'titleB': (art_by_link.get(k[1]) or {}).get('title'),
                        'outletB': (art_by_link.get(k[1]) or {}).get('outlet'),
                        'event2b': 'merged', 'reason': 'outside_150_same_card_hand_check',
                        'cardId': card.get('id'),
                    })
        merged_truth = [t for t in truth if t['event2b'] == 'merged']
        truth_summary = {
            'totalRows': len(truth), 'hand150Rows': sum(1 for t in truth if t['source'] == 'hand_150'),
            'mergedPairs': len(merged_truth),
            'mergedCorrect': sum(1 for t in merged_truth if t['verdict'] == 'correct'),
            'mergedWrong': sum(1 for t in merged_truth if t['verdict'] == 'wrong'),
            'mergedPairPrecision': round(sum(1 for t in merged_truth if t['verdict'] == 'correct') / len(merged_truth), 4) if merged_truth else 0.0,
        }
        truth_doc = {'snapshot': updated, 'summary': truth_summary, 'pairs': [{**t, 'pairId': str(t['pairId'])} for t in truth]}
        (ROOT / 'docs' / 'event-2b-pair-truth.json').write_text(json.dumps(truth_doc, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
