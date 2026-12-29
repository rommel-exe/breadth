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

SNAPSHOT = ROOT / 'fixtures' / 'event_2b_pairs_snapshot_2026-12-29T07_32_30Z.json.gz'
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
        legacy_ok = legacy_same if is_correct else not legacy_same
        new_ok = new_same if is_correct else not new_same
        legacy_correct += int(legacy_ok)
        new_correct += int(new_ok)
        action = action_for_pair(row, rec_by_link.get(la), rec_by_link.get(lb), legacy_same, new_same, new_map)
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
            'event2b_correct': new_ok,
            'linkA': la, 'linkB': lb,
        })
    legacy_merged = sum(1 for l in lines if l['legacy'] == 'merged')
    event2b_merged = sum(1 for l in lines if l['event2b'] == 'merged')
    correct_rows_merged_legacy = sum(1 for l in lines if l['verdict'] == 'correct' and l['legacy'] == 'merged')
    correct_rows_merged_event2b = sum(1 for l in lines if l['verdict'] == 'correct' and l['event2b'] == 'merged')
    out = {
        'snapshot': updated, 'rows': len(rows), 'missingLinks': missing,
        'legacyCorrect': legacy_correct, 'event2bCorrect': new_correct,
        'legacyMergedPairs': legacy_merged, 'event2bMergedPairs': event2b_merged,
        'correctRowsMergedLegacy': correct_rows_merged_legacy,
        'correctRowsMergedEvent2b': correct_rows_merged_event2b,
        'labelledCorrectRows': label_map and sum(1 for v, _f in label_map.values() if v == 'correct'),
        'verdictTotals': dict(verdict_totals),
        'faultTotals': {k: dict(v) for k, v in sorted(fault_totals.items())},
    }
    if args.write:
        tsv = ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.tsv'
        header = ['row', 'verdict', 'fault', 'legacy', 'legacy_correct', 'event2b', 'event2b_action', 'event2b_correct']
        text = ['\t'.join(header)]
        for line in lines:
            text.append('\t'.join(str(line[k]) for k in header))
        tsv.write_text('\n'.join(text) + '\n', encoding='utf-8')
        (ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.json').write_text(
            json.dumps({**out, 'rowsDetail': lines}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        wrong_md = [
            '# Event2b on the 67 wrong audit merge pairs', '',
            f"Snapshot: {updated}. Rows from `docs/event-2b-audit-merge-pairs.json` and appendix.", '',
            '| Row | Fault | event2b action |', '|---:|---|---|',
        ]
        for line in lines:
            if line['verdict'] != 'correct':
                wrong_md.append(f"| {line['row']} | {line['fault']} | {line['event2b_action']} |")
        wrong_md += ['', '## Totals by fault', '', '| Fault | merged | blocked | split |', '|---|---:|---:|---:|']
        for fault, counts in sorted(fault_totals.items()):
            wrong_md.append(f"| {fault} | {counts.get('merged', 0)} | {counts.get('blocked', 0)} | {counts.get('split', 0)} |")
        (ROOT / 'docs' / 'event-2b-audit-merge-pairs-wrong.md').write_text('\n'.join(wrong_md) + '\n', encoding='utf-8')
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
