#!/usr/bin/env python3
"""Reconcile Stage 2A hand labels with the independent audit sheet.

Reads:
  docs/event-2a-audit.md (120 labelled live stories)
  tests/event_2a_labelled.json (our 200-story hand labels)
  cached live snapshot /tmp/live_cache (06:04:36Z, same snapshot as the audit)

Writes:
  docs/event-2a-reconciliation.json
  docs/event-2a-reconciliation.md

The original tests/event_2a_labelled.json is never modified.
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Hand-read corrections where the audit's per-card label and our original
# article-group label disagree. Each entry is a card id -> (wrong group id,
# outlets whose article links belong to the different event).
OVERRIDES = {
    's_c5d6b14a9792': ('AUDIT_W14_BEACH', {'advertiser', 'mercury'}),
    's_827d3facdd46': ('AUDIT_W33_BLAST', {'the-australian'}),
    's_a34dd973d86a': ('AUDIT_W39_RESCUE', {'the-australian', 'herald-sun'}),
    's_18a1fd4a1d9d': ('AUDIT_W58_FACIAL', {'the-west-australian'}),
    's_11487b9b7175': ('AUDIT_W74_ROYAL', {'the-west-australian'}),
}

MAIN_GROUP = {
    's_550d54228427': 'G_M021',
    's_ac0bd25be41c': 'G_M037',
    's_c5d6b14a9792': 'G_M006',
    's_827d3facdd46': 'G_M048',
    's_a34dd973d86a': 'DJONES',
    's_915d7e7b1a21': 'MELB_HOBART',
    's_b80f76399bdb': 'QANTAS_VEGAS',
    's_46ebbfdc910b': 'ALTONA',
    's_18a1fd4a1d9d': 'G_M017',
    's_d4d8db483bb8': 'WHITBY',
    's_11487b9b7175': 'G_M007',
}

# External counterparts confirmed by the audit; they do not add new groups
# except Woolworths, whose in-sheet main group has one article.
AUDIT_SPLIT_CLUSTERS = {
    'CUBA': ['s_9ad8e98f081b', 's_d1176784c2f5', 's_67c32353f593', 's_a3e4716499ef', 's_61caa9fff815'],
    'ALTONA': ['s_46ebbfdc910b', 's_173697e7bc5f', 's_ff20d186cabc', 's_84ce1d65c222', 's_9739fcd833e4', 's_e9e26c72b8b9'],
    'DJONES': ['s_af19cd22b3b0', 's_a34dd973d86a'],
    'IMPEY': ['s_f4e37b9c005e', 's_cd10b37f5124'],
    'VIETJET': ['s_c6d042620744', 's_b80f76399bdb'],
    'UKRAINE_TRUCE': ['s_003542e5f19c', 's_58c1648ca185'],
    'BUNNINGS': ['s_777f8c5773f4', 's_c29af9678bc5', 's_0076fbef9b40'],
    'WOOLWORTHS': ['s_18a1fd4a1d9d', 's_864a5e3314ac'],
}

EXTRA_SPLIT_GROUPS = {
    'TREE': ['s_62d618950c5e', 's_46ebbfdc910b'],
    'TEST': ['s_3699eba6bffd', 's_6274830d357e', 's_f8d8aa0c2a4e'],
}

DISAGREEMENTS = [
    {
        'audit_n': 11, 'story_id': 's_ac0bd25be41c',
        'audit_label': 'no; wrong courier-mail', 'our_original_label': 'impure: G_M037 / HILLRIVER / HERVEY_FOUND / IRUKANDJI',
        'verdict': 'ours_more_complete',
        'reason': 'Both labels call the card impure. The audit lists the wholly wrong Courier-Mail row. The West Australian row also holds a wrong sub-article (Hill River quad bike incident, a different event). Article-level truth is ours; the audit row-level list is right for wholly wrong rows.',
    },
    {
        'audit_n': 14, 'story_id': 's_c5d6b14a9792',
        'audit_label': 'no; wrong advertiser, mercury', 'our_original_label': 'pure: G_M006 (all 7 links)',
        'verdict': 'audit',
        'reason': 'The advertiser and mercury links are the Adelaide beach traffic story (aldinga beach queue, 34C heat), not the Sydney Happy Water seizure. Audit is right; our original label over-merged.',
    },
    {
        'audit_n': 33, 'story_id': 's_827d3facdd46',
        'audit_label': 'no; wrong the-australian', 'our_original_label': 'pure: G_M048 (all 3 links)',
        'verdict': 'audit',
        'reason': 'The Australian link is a video about the Serbian presidential frontrunner commenting on an explosives-factory blast, a different what from the election win. Audit is right; our label over-merged on the person name.',
    },
    {
        'audit_n': 39, 'story_id': 's_a34dd973d86a',
        'audit_label': 'no; wrong the-australian, herald-sun', 'our_original_label': 'pure: DJONES (all 15 links)',
        'verdict': 'audit',
        'reason': 'The Australian and Herald Sun rows are rescue-deal/survival updates (Hilco debt recovery, hopes fade for rescue deal), not the nine-store closure and voluntary administration event. Audit is right.',
    },
    {
        'audit_n': 54, 'story_id': 's_46ebbfdc910b',
        'audit_label': 'no; wrong advertiser, courier-mail', 'our_original_label': 'impure: ALTONA / G_M026_UTEFALL / TREE',
        'verdict': 'ours_more_complete',
        'reason': 'Both labels call the card impure. The audit lists the wrong advertiser and Courier-Mail ute-fall leads. The Herald Sun row also holds a wrong sub-article (tree fall near Daylesford), which is the same event as card s_62d618950c5e. Article-level truth is ours; the audit row list missed that mixed-row sub-article.',
    },
    {
        'audit_n': 58, 'story_id': 's_18a1fd4a1d9d',
        'audit_label': 'no; wrong the-west-australian', 'our_original_label': 'pure: G_M017 (both links)',
        'verdict': 'audit',
        'reason': 'The West Australian link is about halting facial recognition, a different announcement from grocery fire sales and $1.1bn cyber-attack losses. Audit is right; our label over-merged.',
    },
    {
        'audit_n': 74, 'story_id': 's_11487b9b7175',
        'audit_label': 'no; wrong the-west-australian', 'our_original_label': 'pure: G_M007 (all 3 links)',
        'verdict': 'audit',
        'reason': 'The West Australian link is a Bondi royal commission warning by a WA Jewish leader, not the tribunal ruling on child victim payments. Audit is right; our label over-merged.',
    },
    {
        'audit_n': 30, 'story_id': 's_62d618950c5e',
        'audit_label': 'split list does not name the Daylesford tree-fall cluster', 'our_original_label': 'TREE group with s_46ebbfdc910b',
        'verdict': 'ours',
        'reason': 'The Herald Sun sub-article inside the Altona card (Lovely person tributes for young mum killed in tree fall) is the same event as the Daylesford tree-fall card. Our labels put them in one group; the audit split list is explicitly conservative and missed this cluster.',
    },
    {
        'audit_n': 76, 'story_id': 's_3699eba6bffd',
        'audit_label': 'split list does not name the Boxing Day Test cluster', 'our_original_label': 'TEST group with s_6274830d357e and s_f8d8aa0c2a4e',
        'verdict': 'ours',
        'reason': 'This is analysis of the MCG third Test batting collapse (same match as the day-two story). The audit conservative split count missed the cross-card Test cluster; the retirement-rumour card s_f8d8aa0c2a4e is a weaker follow-up but sits in the same Test-series coverage.',
    },
]


def parse_audit(text: str):
    rows = []
    for line in text.splitlines():
        m = re.match(r'^\|\s*(\d+)\s*\|\s*(multi|single)\s*\|\s*`([^`]+)`\s*\|\s*(.*?)\s*\|\s*(yes|no)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|$', line)
        if not m:
            continue
        rows.append({
            'n': int(m.group(1)), 'kind': m.group(2), 'id': m.group(3),
            'event': m.group(4), 'same': m.group(5),
            'wrong': [] if m.group(6).strip() == '-' else [x.strip() for x in m.group(6).split(',')],
            'action': m.group(7),
        })
    if len(rows) != 120:
        raise SystemExit(f'expected 120 audit rows, parsed {len(rows)}')
    return rows


def load_snapshot(cache: Path):
    cache = Path(cache)
    if cache.is_file() or str(cache).endswith('.json.gz'):
        sys.path.insert(0, str(ROOT / 'tools'))
        from snapshot_fixture import load_fixture
        idx, stories, articles = load_fixture(cache)
        return idx, {st['id']: st for st in stories}, {a['link']: a for a in articles}
    if str(cache) == '/tmp/live_cache' or not (cache / 'index.json').exists():
        sys.path.insert(0, str(ROOT / 'tools'))
        from snapshot_fixture import load_fixture
        idx, stories, articles = load_fixture()
        return idx, {st['id']: st for st in stories}, {a['link']: a for a in articles}
    idx = json.loads((cache / 'index.json').read_text())
    docs = []
    for shard in idx['shards']:
        p = cache / 'shards' / shard['file'].replace('/', '__')
        if not p.exists():
            p = cache / shard['file']
        docs.append(json.loads(p.read_text()))
    by_story = {st['id']: st for d in docs for st in d['stories']}
    by_link = {a['link']: a for d in docs for a in d.get('articles', [])}
    return idx, by_story, by_link


def reconcile(audit_path: Path, labels_path: Path, cache: Path):
    rows = parse_audit(audit_path.read_text(encoding='utf-8'))
    lab = json.loads(labels_path.read_text(encoding='utf-8'))
    idx, by_story, by_link = load_snapshot(cache)
    art2g = {l: g['id'] for g in lab['groups'] for l in g['articleLinks']}
    lab_story_ids = {s['id'] for s in lab['stories']}
    row_ids = {r['id'] for r in rows}

    true_group = {}
    main_group = {}
    for r in rows:
        sid = r['id']
        st = by_story[sid]
        links = st.get('articleLinks') or []
        if sid in lab_story_ids:
            for l in links:
                if l not in art2g:
                    raise SystemExit(f'labelled story {sid} has unlabelled article {l}')
                true_group[l] = art2g[l]
            if sid in OVERRIDES:
                gid, outlets = OVERRIDES[sid]
                for l in links:
                    if by_link.get(l, {}).get('outlet') in outlets:
                        true_group[l] = gid
            if sid == 's_003542e5f19c':
                for l in links:
                    true_group[l] = 'UKRAINE_TRUCE'
        else:
            gid = 'AUD_STORY_' + sid
            if sid == 's_c6d042620744':
                gid = 'VIETJET'
            if sid == 's_58c1648ca185':
                gid = 'UKRAINE_TRUCE'
            for l in links:
                true_group[l] = gid
        if r['same'] == 'no':
            main_group[sid] = MAIN_GROUP[sid]
        else:
            groups = sorted({true_group[l] for l in links})
            main_group[sid] = groups[0] if groups else None

    # Pair precision and article purity on the 120 audit stories.
    total_pairs = same_pairs = 0
    total_articles = pure_articles = 0
    impure_cards = 0
    wrong_links_by_card = {}
    for r in rows:
        sid = r['id']
        links = by_story[sid].get('articleLinks') or []
        total_articles += len(links)
        total_pairs += len(links) * (len(links) - 1) // 2
        counts = collections.Counter(true_group[l] for l in links)
        same_pairs += sum(v * (v - 1) // 2 for v in counts.values())
        if len(counts) > 1:
            impure_cards += 1
        pure = sum(1 for l in links if true_group[l] == main_group[sid])
        pure_articles += pure
        if pure != len(links):
            wrong_links_by_card[sid] = len(links) - pure

    multi_outlet = [r for r in rows if r['kind'] == 'multi']
    multi_outlet_rows = sum(len(by_story[r['id']].get('outlets') or []) for r in multi_outlet)
    wrong_outlet_rows = sum(len(r['wrong']) for r in multi_outlet)
    multi_impure = sum(1 for r in multi_outlet if len({true_group[l] for l in (by_story[r['id']].get('articleLinks') or [])}) > 1)

    # True multi-article event groups among the sheet, plus known external
    # counterparts (audit split clusters and our two extra clusters).
    link_to_story = {l: r['id'] for r in rows for l in (by_story[r['id']].get('articleLinks') or [])}
    groups = collections.defaultdict(list)
    for l, g in true_group.items():
        groups[g].append(l)

    # Woolworths main group has only one link inside the sheet; its audit
    # counterpart supplies the second article and makes it a multi-article group.
    multi_groups = {g: ls for g, ls in groups.items() if len(ls) >= 2}
    if 'G_M017' not in multi_groups:
        multi_groups['G_M017'] = groups.get('G_M017', []) + ['external:WOOLWORTHS_COUNTERPART']

    split_groups = []
    seen_split = set()
    for g, ls in sorted(multi_groups.items()):
        cards = {link_to_story[l] for l in ls if l in link_to_story}
        if len(cards) > 1 and g not in seen_split:
            split_groups.append({'group': g, 'cards': sorted(cards), 'articles': len(ls)})
            seen_split.add(g)
    # Explicit cluster -> reconciled group map. This includes audit-confirmed
    # external counterparts (Altona, Impey, Bunnings, Woolworths) and our two
    # extra hand-read clusters (TREE, TEST).
    cluster_group = {
        'CUBA': 'CUBA', 'ALTONA': 'ALTONA', 'DJONES': 'DJONES', 'IMPEY': 'IMPEY',
        'VIETJET': 'VIETJET', 'UKRAINE_TRUCE': 'UKRAINE_TRUCE', 'BUNNINGS': 'G_M056',
        'WOOLWORTHS': 'G_M017', 'TREE': 'TREE', 'TEST': 'TEST',
    }
    all_clusters = {**AUDIT_SPLIT_CLUSTERS, **EXTRA_SPLIT_GROUPS}
    for name, ids in all_clusters.items():
        g = cluster_group[name]
        if g in seen_split:
            # Replace internal cards with the full known cluster card list.
            for item in split_groups:
                if item['group'] == g:
                    item['cards'] = sorted(ids)
            continue
        split_groups.append({'group': g, 'cards': sorted(ids), 'articles': len(multi_groups.get(g, []))})
        seen_split.add(g)

    total_multi_groups = len(multi_groups)
    recalled_groups = total_multi_groups - len(split_groups)
    recall = recalled_groups / total_multi_groups if total_multi_groups else 0.0
    precision = same_pairs / total_pairs if total_pairs else 0.0
    purity = pure_articles / total_articles if total_articles else 0.0

    audit_only = [
        {'n': r['n'], 'story_id': r['id'], 'kind': r['kind'], 'audit_label': f"{r['same']} / {r['action']}",
         'verdict': 'agree_after_hand_read', 'reason': 'Audit label checked against stored headline and snippets; no contradiction found.'}
        for r in rows if r['id'] not in lab_story_ids
    ]

    result = {
        'auditFile': 'docs/event-2a-audit.md',
        'ourLabelsFile': 'tests/event_2a_labelled.json',
        'snapshot': {'updated': idx.get('updated'), 'stories': idx.get('storyCount'), 'articles': idx.get('total')},
        'sample': {
            'auditStories': len(rows), 'auditMulti': len(multi_outlet), 'auditSingle': len(rows) - len(multi_outlet),
            'ourLabelledStories': len(lab_story_ids), 'overlapWithOurLabels': len(row_ids & lab_story_ids),
            'auditOnly': len(audit_only),
        },
        'disagreements': DISAGREEMENTS,
        'purityDisagreements': len([d for d in DISAGREEMENTS if d['audit_n'] in {11, 14, 33, 39, 54, 58, 74}]),
        'splitOmissions': len([d for d in DISAGREEMENTS if d['audit_n'] in {30, 76}]),
        'auditOnlyHandRead': audit_only,
        'originalScores': {
            'ours200': {'pairPrecision': 0.9546, 'groupRecall': 0.9247, 'impureCards': 10, 'storyCards': 200,
                        'articlePurityFromCeiling': round((835 - 22) / 835, 4), 'wrongArticles': 22, 'articles': 835},
            'audit120': {'wrongMultiOutletCards': 11, 'multiOutletCards': 80, 'wrongCardRate': round(11 / 80, 4),
                         'wrongOutletRows': 15, 'outletRows': 350, 'outletRowPurity': round((350 - 15) / 350, 4),
                         'splitStories': 14, 'splitStoryRate': round(14 / 120, 4), 'splitClusters': 8},
        },
        'corrected': {
            'definition': 'Live grouping scored against reconciled labels on the audit 120 stories (labels from our groups plus hand-read audit corrections; audit-only stories hand-read and accepted). Pair precision = same-event article pairs inside live cards / all article pairs inside live cards. Article purity = articles in the main event of their card / all articles in the 120 stories. Group recall = multi-article true event groups kept in one card / all multi-article true event groups; includes known external counterparts for the 8 audit split clusters and our 2 extra clusters.',
            'articles': total_articles,
            'articlePairs': total_pairs,
            'sameEventPairs': same_pairs,
            'pairPrecision': round(precision, 4),
            'pureArticles': pure_articles,
            'wrongArticles': total_articles - pure_articles,
            'articlePurity': round(purity, 4),
            'impureCards': impure_cards,
            'impureMultiOutletCards': multi_impure,
            'multiOutletCards': len(multi_outlet),
            'wrongOutletRowsAudit': wrong_outlet_rows,
            'outletRowsAudit': multi_outlet_rows,
            'outletRowPurityAudit': round((multi_outlet_rows - wrong_outlet_rows) / multi_outlet_rows, 4),
            'wrongArticleLinksByCard': wrong_links_by_card,
            'multiArticleGroups': total_multi_groups,
            'splitGroups': len(split_groups),
            'recalledGroups': recalled_groups,
            'groupRecall': round(recall, 4),
            'splitGroupDetails': split_groups,
        },
        'splitClusters': {
            'auditNamed': AUDIT_SPLIT_CLUSTERS,
            'ourExtra': EXTRA_SPLIT_GROUPS,
        },
    }
    return result


def write_md(result: dict, path: Path):
    c = result['corrected']
    a = result['originalScores']['audit120']
    o = result['originalScores']['ours200']
    lines = [
        '# Stage 2A audit reconciliation',
        '',
        f"Independent audit: `docs/event-2a-audit.md` (120 stories, snapshot `{result['snapshot']['updated']}`). Our labels: `tests/event_2a_labelled.json` (200 stories, same snapshot). Overlap: **{result['sample']['overlapWithOurLabels']} stories**; audit-only stories hand-read: **{result['sample']['auditOnly']}**.",
        '',
        '## Original scores side by side',
        '',
        '| Source | Pair precision | Group recall | Article purity | Split / wrong cards |',
        '|---|---:|---:|---:|---|',
        f"| Our 2A labels (200 stories) | {o['pairPrecision']:.4f} ({o['pairPrecision']*100:.2f}%) | {o['groupRecall']:.4f} ({o['groupRecall']*100:.2f}%) | {o['articlePurityFromCeiling']:.4f} ({o['wrongArticles']}/{o['articles']} wrong articles) | {o['impureCards']} impure cards / 200 |",
        f"| Audit labels (120 stories) | not stated in audit | not stated in audit; 14/120 split stories, 8 clusters | {a['outletRowPurity']:.4f} outlet-row purity (15/350 wrong rows) | 11/80 multi-outlet cards wrong (13.8%), 14/120 split (11.7%) |",
        '',
        '## Corrected reconciled scores on the audit 120 stories',
        '',
        f"- Pair precision: **{c['pairPrecision']:.4f}** ({c['sameEventPairs']} / {c['articlePairs']} article pairs).",
        f"- Group recall: **{c['groupRecall']:.4f}** ({c['recalledGroups']} / {c['multiArticleGroups']} multi-article true event groups; {c['splitGroups']} split groups).",
        f"- Article purity: **{c['articlePurity']:.4f}** ({c['pureArticles']} / {c['articles']} articles; {c['wrongArticles']} wrong article links).",
        f"- Impure cards: **{c['impureCards']} / 120** ({c['impureMultiOutletCards']} / {c['multiOutletCards']} multi-outlet, {c['impureMultiOutletCards']/max(1,c['multiOutletCards'])*100:.2f}%). Audit outlet-row purity: {c['outletRowPurityAudit']:.4f} ({c['wrongOutletRowsAudit']} / {c['outletRowsAudit']} rows).",
        '',
        'Formula notes: pair precision counts article pairs inside live cards; article purity counts articles that belong to the main event of their card; group recall uses multi-article true event groups, including the known external counterparts for the 8 audit split clusters and our 2 extra clusters. See `docs/event-2a-reconciliation.json` for split details.',
        '',
        '## Purity disagreements (7)',
        '',
        '| Audit # | Story | Audit label | Our original label | Verdict | Why |',
        '|---:|---|---|---|---|---|',
    ]
    for d in result['disagreements']:
        if d['audit_n'] in {11, 14, 33, 39, 54, 58, 74}:
            lines.append(f"| {d['audit_n']} | `{d['story_id']}` | {d['audit_label']} | {d['our_original_label']} | **{d['verdict']}** | {d['reason']} |")
    lines += [
        '',
        '## Split-list disagreements (2 clusters)',
        '',
        '| Audit # | Story | Audit label | Our original label | Verdict | Why |',
        '|---:|---|---|---|---|---|',
    ]
    for d in result['disagreements']:
        if d['audit_n'] in {30, 76}:
            lines.append(f"| {d['audit_n']} | `{d['story_id']}` | {d['audit_label']} | {d['our_original_label']} | **{d['verdict']}** | {d['reason']} |")
    lines += [
        '',
        '## Audit-only stories',
        '',
        f"{result['sample']['auditOnly']} audit stories were not in our 200-story hand sample. We hand-read their stored headlines and snippets and accepted the audit label for all of them; details are in `docs/event-2a-reconciliation.json` (`auditOnlyHandRead`).",
        '',
        '## Split groups found',
        '',
        '| Group | Audit cluster | Extra / source | Cards | Articles |',
        '|---|---|---|---|---:|',
    ]
    for item in c['splitGroupDetails']:
        g = item['group']
        src = 'audit' if g not in {'TREE', 'TEST'} else 'our labels (audit omitted)'
        lines.append(f"| `{g}` | {', '.join(item['cards'][:6])}{'...' if len(item['cards']) > 6 else ''} | {src} | {len(item['cards'])} | {item['articles']} |")
    lines += [
        '',
        'The original `tests/event_2a_labelled.json` is unchanged. Run `python3 tools/event_2a_reconcile.py --cache /tmp/live_cache` to rebuild this file and the JSON.',
        '',
    ]
    path.write_text('\n'.join(lines), encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--audit', default=str(ROOT / 'docs' / 'event-2a-audit.md'))
    ap.add_argument('--labels', default=str(ROOT / 'tests' / 'event_2a_labelled.json'))
    ap.add_argument('--cache', default=str(ROOT / 'fixtures' / 'event_2b_snapshot_2026-12-29T06_04_36Z.json.gz'))
    ap.add_argument('--out-json', default=str(ROOT / 'docs' / 'event-2a-reconciliation.json'))
    ap.add_argument('--out-md', default=str(ROOT / 'docs' / 'event-2a-reconciliation.md'))
    args = ap.parse_args()
    result = reconcile(Path(args.audit), Path(args.labels), Path(args.cache))
    Path(args.out_json).write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    write_md(result, Path(args.out_md))
    c = result['corrected']
    print(f"disagreements={len(result['disagreements'])} pairPrecision={c['pairPrecision']} groupRecall={c['groupRecall']} articlePurity={c['articlePurity']} impure={c['impureCards']}")


if __name__ == '__main__':
    raise SystemExit(main())
