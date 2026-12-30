#!/usr/bin/env python3
"""Review 25 story-key probe: reachability, field disagreements and six candidate identity rules.

Read-only probe. It imports the current engine to extract records and form current
cards, but changes no engine code, collector code, tests or other docs. It writes
only docs/review25-story-key-probe.md and prints the six-rule comparison table.

Run from the repo root with:
    python tools/storykey_probe.py
"""
from __future__ import annotations

import collections
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E
from snapshot_fixture import load_fixture
import event_2b_audit_score as SCORE

OUT_PATH = ROOT / 'docs' / 'review25-story-key-probe.md'
PAIR_TRUTH_PATH = ROOT / 'docs' / 'event-2b-pair-truth.json'
AUDIT_PATH = ROOT / 'docs' / 'event-2a-audit.md'
GROUP_LABELS_PATH = ROOT / 'docs' / 'event-2b-group-labels.json'

# docs/event-2b-independent-audit-r14.md (commit 91ad178, review 14 hand audit)
# has 81 audited rows from the 86 recorded groups: 71 same_event and 10
# different_event. Rows 83, 85 and 86 are duplicate rows for groups 28, 70 and
# 52, so there are 68 distinct genuine one-event groups. The r14 file is not
# present on this branch at 902178cd, so the 68 group numbers are kept here.
R14_GENUINE_GROUPS = [
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22,
    23, 25, 26, 27, 28, 29, 30, 31, 32, 33, 35, 36, 37, 38, 40, 42, 43, 44,
    46, 47, 48, 49, 50, 51, 52, 54, 55, 56, 57, 58, 59, 60, 61, 62, 64, 65,
    66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77,
]
R14_DUPLICATE_ROWS = {83: 28, 85: 70, 86: 52}
VETO_PIECE_TYPES = {'live_blog', 'opinion', 'analysis'}

# Hand verdicts for the 20 pairs selected deterministically below. The order
# matches the selection order in select_hand_check_pairs().
HAND_VERDICTS = [
    ('wrong', 'Analysis column about the same match; vetoed piece class (analysis), not straight news.'),
    ('wrong', 'Analysis column about the same match; vetoed piece class (analysis), not straight news.'),
    ('right', 'Same Premier League match: match report vs live match page; pair truth says correct.'),
    ('right', 'Same Premier League match: match report vs live match page; pair truth says correct.'),
    ('right', 'Same second Test, day one report from two outlets.'),
    ('right', 'Same second Test: day one report vs day two over-by-over live page.'),
    ('right', 'Same second Test: day-three report vs day-two report.'),
    ('right', 'Same second Test: day-three report vs day-three live page.'),
    ('right', 'Same Steve Smith retirement report; pair truth says correct.'),
    ('right', 'Same Steve Smith retirement report; pair truth says correct.'),
    ('wrong', 'Cuba strike reaction/protest follow-up; pair truth says wrong (Stage/update).'),
    ('wrong', 'Cuba strike explosion follow-up; pair truth says wrong (Stage/update).'),
    ('wrong', 'Cuba strike march follow-up; pair truth says wrong (Stage/update).'),
    ('wrong', 'US invasion threat vs Australia breaking with US; pair truth says wrong (Different event).'),
    ('wrong', 'US invasion threat vs European protests; pair truth says wrong (Different event).'),
    ('wrong', 'Strike confirmation vs Trump/protests follow-up; stage/update inside the Cuba mega-cluster.'),
    ('wrong', 'Jarman Impey tribute/obituary vs life-profile and house-sale feature; different story.'),
    ('wrong', 'Boxing Day Test selection news vs day-four live Test page; different stage and live page.'),
    ('wrong', 'Ukraine Christmas ceasefire vs Ukraine war briefing on Finland missile and strikes; different events.'),
    ('right', 'Same second Test, day-three report vs day-three highlights video.'),
]


def clean_text(text) -> str:
    return re.sub(r'\s+', ' ', str(text or '')).strip()


def md_escape(text) -> str:
    return clean_text(text).replace('|', '/')


def fmt_values(value) -> str:
    return value if value else '(missing)'


def build_groups(stories: list[dict], articles: list[dict]) -> dict[int, list[str]]:
    """Return group number -> fixture article links, matching event2b_review10_verify."""
    rows = SCORE.parse_audit(AUDIT_PATH.read_text(encoding='utf-8'))
    for row in rows:
        story = next((s for s in stories if s.get('id') == row['id']), None)
        row['outletForLink'] = {}
        if story:
            for outlet in story.get('outlets') or []:
                for art in outlet.get('articles') or []:
                    if isinstance(art, dict) and art.get('link'):
                        row['outletForLink'][art['link']] = outlet.get('outlet')
    _story_truth, event_groups = SCORE.build_audit_truth(rows, stories)
    multi = [g for g in event_groups.values() if len(g['links']) >= 2]
    present = {a.get('link') for a in articles}
    out = {}
    for n, group in enumerate(multi, 1):
        out[n] = sorted(l for l in group['links'] if l in present)
    return out


def record_fields(rec: dict) -> dict:
    action = rec.get('action') or ''
    if action in ('none', 'other'):
        action = ''
    subject = rec.get('subject') or {}
    obj = rec.get('object') or ''
    if not isinstance(obj, str):
        obj = str(obj)
    if obj.lower() == 'none':
        obj = ''
    place = rec.get('place') or {}
    day = rec.get('day') or {}
    return {
        'action': action,
        'subject': subject.get('key') or '',
        'subject_type': subject.get('type') or '',
        'object': obj,
        'place': place.get('key') or '' if isinstance(place, dict) else str(place or ''),
        'day': day.get('iso') or '' if isinstance(day, dict) else str(day or ''),
        # The record stores action, not event_kind. event_kind here is the
        # engine's EVENT_FAMILY class of the action.
        'event_kind': E.EVENT_FAMILY.get(action, action) if action else '',
        'piece': rec.get('pieceType') or 'straight_news',
        'groupable': bool(rec.get('groupable')),
        'reason': rec.get('reasonCode') or 'ok',
    }


def split_sentences(text: str) -> list[str]:
    text = clean_text(text)
    return [p for p in re.split(r'(?<=[.!?])\s+', text) if p.strip()]


def sentence_entity_pairs(rec: dict, aliases) -> set:
    """Unordered pairs of (type, key): typed subject plus another named entity in the same sentence."""
    subject = rec.get('subject') or {}
    skey = subject.get('key')
    stype = subject.get('type') or ''
    if not skey or stype not in ('person', 'organisation', 'team', 'place', 'country'):
        return set()
    surface = str(subject.get('surface') or '').lower()
    text = str(rec.get('title') or '') + '. ' + str(rec.get('summary') or '')
    out = set()
    for sentence in split_sentences(text):
        entities = set()
        for match in aliases.scan(sentence):
            key = match.get('canonical')
            typ = match.get('type')
            if not key or key in E.GENERIC_SUBJECTS or key in E.TEMPORAL_NON_ENTITIES:
                continue
            if typ not in ('person', 'organisation', 'team', 'place', 'country'):
                continue
            entities.add((typ, key))
        has_subject = (surface and surface in sentence.lower()) or any(k == skey for _, k in entities)
        if has_subject:
            entities.add((stype, skey))
        for ent in entities:
            if ent[1] != skey:
                a, b = sorted([(stype, skey), ent])
                out.add((a, b))
    return out


class UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def roots_for_rule(mode: str, fields: list[dict]) -> list[int]:
    uf = UnionFind(len(fields))
    if mode in ('D', 'F'):
        buckets = collections.defaultdict(list)
        for i, f in enumerate(fields):
            if not f['epairs'] or not f['day']:
                continue
            for pair in f['epairs']:
                buckets[pair].append((f['day'], i))
        for _pair, items in buckets.items():
            by_day = collections.defaultdict(list)
            for day, i in items:
                by_day[day].append(i)
            days = sorted(by_day)
            for day in days:
                base = by_day[day][0]
                for i in by_day[day][1:]:
                    uf.union(base, i)
            if mode == 'F':
                for x in range(len(days)):
                    dx = datetime.date.fromisoformat(days[x])
                    for y in range(x + 1, len(days)):
                        dy = datetime.date.fromisoformat(days[y])
                        if (dy - dx).days > 1:
                            break
                        uf.union(by_day[days[x]][0], by_day[days[y]][0])
        return [uf.find(i) for i in range(len(fields))]

    def key(f):
        if mode == 'A':
            vals = [f['action'], f['subject'], f['object'], f['place'], f['day']]
        elif mode == 'B':
            vals = [f['subject'], f['object'], f['place'], f['day']]
        elif mode == 'C':
            vals = [f['subject'], f['action'], f['place'], f['day']]
        elif mode == 'E':
            vals = [f['event_kind'], f['day'], f['subject'], f['place']]
        else:
            raise ValueError(mode)
        return tuple(vals) if all(vals) else None

    buckets = collections.defaultdict(list)
    for i, f in enumerate(fields):
        k = key(f)
        if k is not None:
            buckets[k].append(i)
    for _k, idxs in buckets.items():
        for j in idxs[1:]:
            uf.union(idxs[0], j)
    return [uf.find(i) for i in range(len(fields))]


def select_hand_check_pairs(roots, fields, groups, genuine, link2card, by_link, truth_map, merged_groups):
    """Deterministic selection of 20 refused F pairs: 10 inside merged groups, 10 outside."""
    idx_by_link = {f['link']: i for i, f in enumerate(fields)}
    clusters = collections.defaultdict(list)
    for i, root in enumerate(roots):
        clusters[root].append(i)
    merged_links = {l for n in merged_groups for l in groups[n]}
    refused = []
    for root, idxs in clusters.items():
        if len(idxs) < 2:
            continue
        for a in range(len(idxs)):
            for b in range(a + 1, len(idxs)):
                i, j = idxs[a], idxs[b]
                li, lj = fields[i]['link'], fields[j]['link']
                if link2card.get(li) == link2card.get(lj):
                    continue
                refused.append((li, lj, root))

    def sorted_pairs_for_group(n):
        links = groups[n]
        out = []
        for a in range(len(links)):
            for b in range(a + 1, len(links)):
                li, lj = links[a], links[b]
                if link2card.get(li) == link2card.get(lj):
                    continue
                if by_link[li].get('outlet') == by_link[lj].get('outlet'):
                    continue
                out.append((li, lj))
        return sorted(out)

    chosen = []
    for n, k in [(40, 4), (48, 4), (64, 2)]:
        pairs = sorted_pairs_for_group(n)
        for idx in [round(x * (len(pairs) - 1) / (k - 1)) for x in range(k)]:
            cand = (n,) + pairs[idx]
            if cand not in chosen:
                chosen.append(cand)

    outside = [(li, lj, root) for li, lj, root in refused
               if not (li in merged_links and lj in merged_links)]
    wrong_out = sorted(
        [p for p in outside if truth_map.get(tuple(sorted((p[0], p[1]))), {}).get('verdict') == 'wrong'],
        key=lambda p: (p[0], p[1]),
    )
    wchosen = wrong_out[:5]

    by_root = collections.defaultdict(list)
    for li, lj, root in outside:
        if tuple(sorted((li, lj))) in truth_map:
            continue
        if by_link[li].get('outlet') == by_link[lj].get('outlet'):
            continue
        by_root[root].append((li, lj))
    top = sorted(by_root.items(), key=lambda kv: (-len(clusters[kv[0]]), min(kv[1])))
    uchosen = []
    for root, pairs in top:
        if len(uchosen) >= 5:
            break
        pairs = sorted(pairs)
        uchosen.append((pairs[len(pairs) // 4][0], pairs[len(pairs) // 4][1], root))

    all_chosen = chosen + [(None, li, lj) for li, lj, _root in wchosen] + \
                 [(None, li, lj) for li, lj, _root in uchosen]
    return all_chosen, clusters


def main() -> int:
    idx, stories, articles = load_fixture()
    aliases = E._default_aliases()
    _records, cards = E.build_cards(articles)
    records = [r for c in cards for r in c['records']]
    link2card = {r['articleLink']: c['id'] for c in cards for r in c['records'] if r.get('articleLink')}
    by_link = {a['link']: a for a in articles}
    rec_by_link = {r['articleLink']: r for r in records}

    groups_all = build_groups(stories, articles)
    genuine = [n for n in R14_GENUINE_GROUPS if n in groups_all]
    groups = {n: groups_all[n] for n in genuine}
    groups = {n: groups[n] for n in sorted(genuine)}
    assert len(genuine) == 68, len(genuine)

    group_labels = {}
    if GROUP_LABELS_PATH.exists():
        group_labels = {int(g['n']): g.get('event', '') for g in json.loads(GROUP_LABELS_PATH.read_text())['groups']}

    fields = []
    for rec in records:
        f = record_fields(rec)
        f['link'] = rec.get('articleLink')
        f['title'] = rec.get('title') or ''
        f['outlet'] = rec.get('outlet') or ''
        f['summary'] = rec.get('summary') or ''
        f['epairs'] = sentence_entity_pairs(rec, aliases)
        fields.append(f)
    by_field_link = {f['link']: f for f in fields}
    idx_by_link = {f['link']: i for i, f in enumerate(fields)}

    # Current engine groups merged.
    current_merged = []
    for n in genuine:
        links = groups[n]
        card_ids = {link2card.get(l) for l in links}
        if len(links) >= 2 and len(card_ids) == 1 and None not in card_ids:
            current_merged.append(n)
    current_merged_set = set(current_merged)

    # Reachability per genuine group.
    reach_rows = []
    out_of_reach = []
    for n in genuine:
        links = groups[n]
        recs = [by_field_link[l] for l in links]
        typed = sum(1 for f in recs if f['action'] and f['subject'])
        groupable = sum(1 for f in recs if f['groupable'])
        pieces = sorted({f['piece'] for f in recs})
        piece_counts = collections.Counter(f['piece'] for f in recs)
        all_veto = bool(recs) and set(pieces) <= VETO_PIECE_TYPES
        reasons = []
        if typed == 0:
            reasons.append('no fetchable typed record')
        elif typed == 1:
            reasons.append('only one fetchable typed record')
        if all_veto:
            reasons.append('all records vetoed by piece type (' + ', '.join(pieces) + ')')
        if reasons:
            out_of_reach.append(n)
        reach_rows.append({
            'n': n, 'links': len(links), 'typed': typed, 'groupable': groupable,
            'pieces': ', '.join(f'{k}:{v}' for k, v in sorted(piece_counts.items())),
            'reasons': '; '.join(reasons), 'merged': n in current_merged_set,
        })

    # Six candidate rules.
    truth_doc = json.loads(PAIR_TRUTH_PATH.read_text())
    truth_pairs = []
    truth_map = {}
    for p in truth_doc.get('pairs', []):
        key = tuple(sorted((p['linkA'], p['linkB'])))
        truth_pairs.append((key, p.get('verdict')))
        truth_map[key] = p
    truth_total = len(truth_pairs)
    truth_wrong_total = sum(1 for _k, v in truth_pairs if v == 'wrong')
    truth_correct_total = sum(1 for _k, v in truth_pairs if v == 'correct')

    roots_by_mode = {}
    rules = {}
    rule_desc = {
        'A': 'today: action, subject, object, place, day all agree',
        'B': 'drop action: subject, object, place, day agree',
        'C': 'drop object: subject, action, place, day agree',
        'D': 'shared subject + second sentence entity, same day',
        'E': 'same event_kind, day, subject, place',
        'F': 'same as D, day may differ by one',
    }
    for mode in 'ABCDEF':
        roots = roots_for_rule(mode, fields)
        roots_by_mode[mode] = roots
        sizes = collections.Counter(roots)
        merged_pairs_total = sum(n * (n - 1) // 2 for n in sizes.values())
        wrong = correct = 0
        for key, verdict in truth_pairs:
            i, j = idx_by_link.get(key[0]), idx_by_link.get(key[1])
            if i is not None and j is not None and roots[i] == roots[j]:
                if verdict == 'wrong':
                    wrong += 1
                elif verdict == 'correct':
                    correct += 1
        predicted_in_truth = wrong + correct
        unlabelled = merged_pairs_total - predicted_in_truth
        merged_groups = []
        for n in genuine:
            links = groups[n]
            if len(links) >= 2 and len({roots[idx_by_link[l]] for l in links}) == 1:
                merged_groups.append(n)
        rules[mode] = {
            'desc': rule_desc[mode], 'merged_groups': merged_groups, 'merged_pairs': merged_pairs_total,
            'wrong': wrong, 'correct': correct, 'unlabelled': unlabelled,
            'truth_not_merged': truth_total - predicted_in_truth,
            'truth_correct_missed': truth_correct_total - correct,
            'largest_cluster': max(sizes.values()) if sizes else 0,
        }

    winner = max(rules, key=lambda m: (len(rules[m]['merged_groups']), -rules[m]['wrong'], -rules[m]['merged_pairs']))
    win = rules[winner]

    # Hand check for the winning rule (F).
    hand_pairs, winner_clusters = select_hand_check_pairs(
        roots_by_mode[winner], fields, groups, genuine, link2card, by_link, truth_map,
        win['merged_groups'],
    )
    assert len(hand_pairs) == 20, len(hand_pairs)
    assert len(HAND_VERDICTS) == 20

    lines = []
    add = lines.append
    add('# Review 25 story-key probe')
    add('')
    add(f'Snapshot `{idx.get("updated")}` · fixture `fixtures/event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz` '
        f'({len(articles)} articles, {len(stories)} stories) · base `902178cd` · read-only probe.')
    add('')
    add('Inputs: the fixture records, `docs/event-2b-review10-groups.json` / the audit truth groups, '
        '`docs/event-2b-pair-truth.json` (1,819 labelled pairs: 1,752 correct, 67 wrong) and the 68 distinct '
        'genuine groups from `docs/event-2b-independent-audit-r14.md` (71 same_event rows less duplicate rows '
        '83=28, 85=70, 86=52). The r14 file is not on branch `probe/storykey` at 902178cd; its 68 group numbers '
        'are kept in `tools/storykey_probe.py`.')
    add('')
    add('Definitions used below:')
    add('')
    add('- **fetchable typed record**: a record with a typed `action` and `subject.key` (the 1,200 full records; '
        'all also have `day`). Records with no action or subject are blocked records.')
    add('- **event_kind**: the record does not store this field, so it is the engine `EVENT_FAMILY` class of '
        '`action` (for example death/injury -> emergency, match_result -> sport, military_strike -> other/public).')
    add('- **object** is the record primary `object` string; **place** is `place.key`; **day** is `day.iso`; '
        '**subject** is `subject.key`. A field agrees only when both sides have a non-empty equal value.')
    add('- **rule D/F entity pair**: the typed subject plus a second named entity (person/organisation/team/place/country '
        'from the engine alias scan) in the same sentence of title or summary. F allows the two days to differ by at most one '
        'calendar day.')
    add('- Rules are applied standalone to all 3,115 records, with no current hard-veto, stage gate or piece-type gate. '
        '**Group merges** means every fixture link of the group lands in one predicted cluster (groups have 2+ links). '
        '**Unlabelled pairs** are pairs the rule merges that have no verdict in the pair truth. '
        '**Truth pairs not merged** is the other reading of left unlabelled: labelled truth pairs the rule does not merge.')
    add('')
    add('## 1. Reachability of the 68 genuine groups')
    add('')
    merged_now = len(current_merged)
    unmerged = [n for n in genuine if n not in current_merged_set]
    add(f'- Current engine merges **{merged_now}/68** genuine groups (unmerged {len(unmerged)}): '
        + ', '.join(str(n) for n in current_merged) + '.')
    zero_n = [r['n'] for r in reach_rows if r['typed'] == 0]
    one_n = [r['n'] for r in reach_rows if r['typed'] == 1]
    veto_n = [r['n'] for r in reach_rows if 'vetoed by piece type' in r['reasons']]
    add(f'- Groups with **no fetchable typed record**: **{len(zero_n)}** — ' + ', '.join(map(str, zero_n)) + '.')
    add(f'- Groups with **only one fetchable typed record**: **{len(one_n)}** — ' + ', '.join(map(str, one_n)) + '.')
    add(f'- Groups whose **only records are vetoed by piece type** (live blog / opinion / analysis): **{len(veto_n)}** — '
        + ', '.join(map(str, veto_n)) + '.')
    add(f'- **Out of reach without a rule change (union): {len(out_of_reach)} of 68.** '
        'Five of them (15, 16, 22, 26, 77) are already joined today by the same-title-same-day fallback, not by an identity '
        'field. The other 21 are unmerged: ' + ', '.join(str(n) for n in out_of_reach if n not in current_merged_set) + '.')
    add('')
    add('### Records held for every genuine group (one line per article)')
    add('')
    add('Fields in each line, in order: outlet | headline | action | subject | object | place | day | event_kind. '
        '`-` means missing.')
    add('')
    for n in genuine:
        recs = [by_field_link[l] for l in groups[n]]
        typed = sum(1 for f in recs if f['action'] and f['subject'])
        marker = ''
        reason_row = next(r for r in reach_rows if r['n'] == n)
        if reason_row['reasons']:
            marker = ' — **OUT OF REACH**: ' + reason_row['reasons']
        add(f"### G{n} · {'merged' if n in current_merged_set else 'unmerged'} · held {len(recs)} · "
            f"typed {typed} · groupable {reason_row['groupable']} · pieces {reason_row['pieces']}{marker}")
        add('')
        for rec_no, f in enumerate(sorted(recs, key=lambda x: (x['outlet'], x['title'])), 1):
            sv = lambda v: v if v else '-'
            add(f"{rec_no}. {f['outlet']} | {md_escape(f['title'])} | {sv(f['action'])} | "
                f"{sv(f['subject'])} | {sv(f['object'])} | {sv(f['place'])} | "
                f"{sv(f['day'])} | {sv(f['event_kind'])}")
        add('')

    add('## 2. Field disagreements for every pair inside each unmerged group')
    add('')
    add('Unmerged groups are the 45 genuine groups the current engine does not join. Records are numbered in the '
        'order listed in section 1. Field keys: a=action, s=subject, o=object, p=place, d=day, k=event_kind. '
        'A field is listed only when it differs (one side missing counts as a difference; both missing does not).')
    add('')
    add('|G|Pair|Fields|')
    add('|---:|---|---|')
    pair_row_count = 0
    for n in unmerged:
        recs = sorted([by_field_link[l] for l in groups[n]], key=lambda x: (x['outlet'], x['title']))
        for i in range(len(recs)):
            for j in range(i + 1, len(recs)):
                a, b = recs[i], recs[j]
                diffs = []
                for fld, short in (('action', 'a'), ('subject', 's'), ('object', 'o'),
                                   ('place', 'p'), ('day', 'd'), ('event_kind', 'k')):
                    if a[fld] != b[fld]:
                        diffs.append(short)
                diff_text = ''.join(diffs) if diffs else 'none'
                add(f"|{n}|{i + 1}-{j + 1}|{diff_text}|")
                pair_row_count += 1
    add('')
    add(f'Total pair rows: {pair_row_count}.')
    add('')

    add('## 3. Six candidate identity rules across all 3,115 articles')
    add('')
    add('| Rule | Identity requirement | Groups merged (of 68) | Merged pairs | Wrong pairs (truth) | Unlabelled merged pairs | Truth pairs not merged | Truth-correct hit (of 1,752) |')
    add('|---|---|---:|---:|---:|---:|---:|---:|')
    for mode in 'ABCDEF':
        r = rules[mode]
        add(f"| {mode} | {r['desc']} | {len(r['merged_groups'])} | {r['merged_pairs']} | {r['wrong']} | "
            f"{r['unlabelled']} | {r['truth_not_merged']} | {r['correct']} |")
    add('')
    add('Merged groups per rule:')
    add('')
    for mode in 'ABCDEF':
        r = rules[mode]
        add(f"- **{mode}** ({len(r['merged_groups'])}): " + (', '.join(map(str, r['merged_groups'])) or 'none'))
    add('')
    add(f'Winner by groups merged: **{winner}** ({len(win["merged_groups"])} groups).')

    add('')
    add('## 4. Winning rule hand-check')
    add('')
    add(f"### Groups rule {winner} merges ({len(win['merged_groups'])})")
    add('')
    add('| Group | Current engine | Records | Event |')
    add('|---:|---|---:|---|')
    for n in win['merged_groups']:
        event = group_labels.get(n) or (by_field_link[groups[n][0]]['title'] if groups[n] else '')
        recs = [by_field_link[l] for l in groups[n]]
        typed = sum(1 for f in recs if f['action'] and f['subject'])
        add(f"| {n} | {'merged' if n in current_merged_set else 'NOT merged'} | {len(recs)} (typed {typed}) | "
            f"{md_escape(event)} |")
    add('')
    newly = [n for n in win['merged_groups'] if n not in current_merged_set]
    add(f"Rule {winner} adds **{len(newly)}** groups over the current engine's 23: "
        + (', '.join(map(str, newly)) or 'none') + f" (union {len(set(current_merged) | set(win['merged_groups']))}/68).")
    add('')
    right_count = sum(1 for v, _r in HAND_VERDICTS if v == 'right')
    wrong_count = sum(1 for v, _r in HAND_VERDICTS if v == 'wrong')
    add(f'### 20 pairs rule {winner} creates that the current rule refuses (hand-checked: {right_count} right, '
        f'{wrong_count} wrong)')
    add('')
    add('| # | Group / context | Outlet A · headline A | Outlet B · headline B | Pair truth | Hand verdict | Why |')
    add('|---:|---|---|---|---|---|---|')
    for k, (n, li, lj) in enumerate(hand_pairs, 1):
        a, b = by_link[li], by_link[lj]
        tp = truth_map.get(tuple(sorted((li, lj))), {})
        truth_label = tp.get('verdict') or 'unlabelled'
        if tp.get('fault'):
            truth_label += f" ({tp['fault']})"
        verdict, why = HAND_VERDICTS[k - 1]
        context = f'G{n}' if n is not None else f'cluster {len(winner_clusters[roots_by_mode[winner][idx_by_link[li]]])} records'
        add(f"| {k} | {context} | `{a.get('outlet')}` · {md_escape(a.get('title'))} | "
            f"`{b.get('outlet')}` · {md_escape(b.get('title'))} | {truth_label} | **{verdict}** | {md_escape(why)} |")
    add('')
    add('## 5. Recommendation')
    add('')
    add('No single candidate identity rule reaches the pass mark of 40: the best is F with 15 of 68 groups, and F '
        'adds only 3 groups (40, 48, 64) to today\'s 23 (union 26), while creating 10,722 pairs the current engine '
        'refuses, 57 wrong pairs against the pair truth and 10,720 unlabelled pairs; 11 of 20 hand-checked pairs '
        'are wrong. I would not build F as-is. If one narrow rule is built, I would build **D** (the same-day '
        'subject plus second-sentence-entity pair) rather than F: the extra day in F buys 4 groups (9, 25, 48, 64) '
        'for roughly double the pairs and double the wrong pairs (27 -> 57), and D still adds only group 40 over '
        'the current engine. The bigger finding is the reachability wall: 26 of 68 genuine groups cannot be won by '
        'an identity rule at all without changing record extraction or piece-type rules.')
    add('')

    OUT_PATH.write_text('\n'.join(lines), encoding='utf-8')

    print(f"snapshot={idx.get('updated')} articles={len(articles)} genuineGroups={len(genuine)} "
          f"currentMerged={len(current_merged)} outOfReach={len(out_of_reach)} "
          f"(noTyped={len(zero_n)} oneTyped={len(one_n)} allVeto={len(veto_n)})")
    print('| Rule | Groups merged (of 68) | Merged pairs | Wrong pairs (truth) | Unlabelled merged pairs | Truth pairs not merged | Truth-correct hit |')
    print('|---|---:|---:|---:|---:|---:|---:|')
    for mode in 'ABCDEF':
        r = rules[mode]
        print(f"| {mode} | {len(r['merged_groups'])} | {r['merged_pairs']} | {r['wrong']} | "
              f"{r['unlabelled']} | {r['truth_not_merged']} | {r['correct']} |")
    print(f"winner={winner} groups={len(win['merged_groups'])} newlyOverCurrent={len(newly)} "
          f"handRight={right_count}/20 handWrong={wrong_count}/20")
    print(f'wrote {OUT_PATH.relative_to(ROOT)} ({OUT_PATH.stat().st_size} bytes)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
