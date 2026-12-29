#!/usr/bin/env python3
"""Blind per-story score of an engine against the independent 120-story audit."""
from __future__ import annotations
import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
import event as E

AUDIT_ROW = re.compile(r'^\|\s*(\d+)\s*\|\s*(multi|single)\s*\|\s*`([^`]+)`\s*\|\s*(.*?)\s*\|\s*(yes|no)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*$')
AUDIT_CLUSTERS = {
    'CUBA': ['s_9ad8e98f081b', 's_d1176784c2f5', 's_67c32353f593', 's_a3e4716499ef', 's_61caa9fff815'],
    'ALTONA': ['s_46ebbfdc910b', 's_173697e7bc5f', 's_ff20d186cabc', 's_84ce1d65c222', 's_9739fcd833e4', 's_e9e26c72b8b9'],
    'DJONES': ['s_af19cd22b3b0', 's_a34dd973d86a'],
    'IMPEY': ['s_f4e37b9c005e', 's_cd10b37f5124'],
    'VIETJET': ['s_c6d042620744', 's_b80f76399bdb'],
    'UKRAINE_TRUCE': ['s_003542e5f19c', 's_58c1648ca185'],
    'BUNNINGS': ['s_777f8c5773f4', 's_c29af9678bc5', 's_0076fbef9b40'],
    'WOOLWORTHS': ['s_18a1fd4a1d9d', 's_864a5e3314ac'],
}


def parse_audit(text: str):
    rows = []
    for line in text.splitlines():
        m = AUDIT_ROW.match(line)
        if not m:
            continue
        rows.append({
            'n': int(m.group(1)), 'kind': m.group(2), 'id': m.group(3),
            'event': m.group(4), 'same': m.group(5),
            'wrongOutlets': [] if m.group(6).strip() == '-' else [x.strip() for x in m.group(6).split(',')],
            'action': m.group(7),
        })
    if len(rows) != 120:
        raise ValueError(f'expected 120 audit rows, got {len(rows)}')
    return rows


def build_audit_truth(audit_rows, legacy_stories):
    legacy_by_id = {s['id']: s for s in legacy_stories}
    story_truth = {}
    cluster_members = collections.defaultdict(list)
    for cname, ids in AUDIT_CLUSTERS.items():
        for sid in ids:
            cluster_members[sid].append(cname)
    for row in audit_rows:
        s = legacy_by_id.get(row['id'])
        if not s:
            continue
        links = list(s.get('articleLinks') or [])
        wrong_links = []
        true_links = []
        for link in links:
            outlet = None
            for o in s.get('outlets') or []:
                if link in (o.get('articles') and [x.get('link') for x in o.get('articles')] or []) or link in (o.get('articleLinks') or []):
                    outlet = o.get('outlet')
                    break
            if outlet is None:
                # derive outlet from stored article map later
                outlet = row['outletForLink'].get(link) if row.get('outletForLink') else None
            if outlet in row['wrongOutlets']:
                wrong_links.append(link)
            else:
                true_links.append(link)
        story_truth[row['id']] = {
            'row': row, 'allLinks': set(links), 'wrongLinks': set(wrong_links),
            'trueLinks': set(true_links), 'clusters': cluster_members.get(row['id'], []),
        }
    # Group audit events: each row plus each audit-named split cluster as one true event group.
    event_groups = {}
    for row in audit_rows:
        t = story_truth.get(row['id'])
        if not t:
            continue
        event_groups[f"story:{row['id']}"] = {'row': row, 'links': set(t['trueLinks']), 'storyIds': [row['id']]}
    for cname, ids in AUDIT_CLUSTERS.items():
        links = set()
        for sid in ids:
            t = story_truth.get(sid)
            if t:
                links |= t['trueLinks']
        if len(links) >= 2:
            event_groups[f'cluster:{cname}'] = {'row': None, 'links': links, 'storyIds': ids}
    return story_truth, event_groups


def score_engine(cards, articles, legacy_stories, audit_rows, audit_text_path):
    # Article outlet map from snapshot.
    outlet_by_link = {a.get('link'): a.get('outlet') for a in articles}
    # Fill row outlet map for truth builder (stored on rows for convenience).
    for row in audit_rows:
        s = next((x for x in legacy_stories if x['id'] == row['id']), None)
        row['outletForLink'] = {}
        if s:
            for o in s.get('outlets') or []:
                for a in o.get('articles') or []:
                    if isinstance(a, dict) and a.get('link'):
                        row['outletForLink'][a['link']] = o.get('outlet')
    story_truth, event_groups = build_audit_truth(audit_rows, legacy_stories)
    link_to_card = {}
    card_links = {}
    for c in cards:
        links = {r.get('articleLink') for r in c['records'] if r.get('articleLink')}
        card_links[c['id']] = links
        for l in links:
            link_to_card[l] = c
    per_story = []
    for row in audit_rows:
        t = story_truth.get(row['id'])
        if not t:
            per_story.append({'n': row['n'], 'story': row['id'], 'engineCard': None, 'verdict': 'missing', 'faultType': 'missing'})
            continue
        true_links = t['trueLinks']
        cards_for_links = []
        seen = set()
        for l in sorted(true_links):
            c = link_to_card.get(l)
            if c and c['id'] not in seen:
                seen.add(c['id']); cards_for_links.append(c)
        if not cards_for_links:
            verdict, fault = 'missing', 'missing'
            engine_card = None
        elif len(cards_for_links) > 1:
            verdict, fault = 'split', 'split'
            engine_card = cards_for_links[0]['id']
        else:
            c = cards_for_links[0]
            engine_card = c['id']
            card_set = card_links[c['id']]
            wrong_included = bool(card_set & t['wrongLinks'])
            # Any extra article from an outlet outside this audit story's expected outlets.
            expected_outlets = {outlet_by_link.get(l) for l in true_links if outlet_by_link.get(l)}
            extra_outlets = {outlet_by_link.get(l) for l in card_set if outlet_by_link.get(l)} - expected_outlets
            # Extra links that are outside this story but inside its audit split cluster are same event.
            cluster_links = set()
            for cname in t['clusters']:
                for sid in AUDIT_CLUSTERS[cname]:
                    st = story_truth.get(sid)
                    if st:
                        cluster_links |= st['trueLinks']
            extra_bad = [l for l in card_set if l not in t['trueLinks'] and l not in cluster_links and l not in t['wrongLinks']]
            if wrong_included or extra_outlets or extra_bad:
                verdict = 'over-merged'
                extra_links = (card_set - true_links - cluster_links) or (card_set & t['wrongLinks'])
                extra_records = [rr for l in extra_links for rr in c['records'] if rr.get('articleLink') == l]
                true_records = [rr for l in true_links for rr in c['records'] if rr.get('articleLink') == l]
                extra_titles = ' '.join(str(rr.get('title') or '').lower() for rr in extra_records)
                extra_pieces = {rr.get('pieceType') or 'straight_news' for rr in extra_records}
                true_pieces = {rr.get('pieceType') or 'straight_news' for rr in true_records}
                extra_dates = {str(rr.get('published') or '')[:10] for rr in extra_records}
                true_dates = {str(rr.get('published') or '')[:10] for rr in true_records}
                extra_actions = {rr.get('action') for rr in extra_records}
                true_actions = {rr.get('action') for rr in true_records}
                if extra_pieces & {'opinion', 'analysis'} and 'straight_news' in true_pieces:
                    fault = 'opinion_analysis'
                elif 'live_blog' in extra_pieces or any(w in extra_titles for w in ('live updates', 'live blog', 'live: ', 'rolling coverage')):
                    fault = 'live_blog'
                elif ('follow_up' in extra_pieces
                      or (extra_dates and true_dates and max(extra_dates) > max(true_dates))):
                    fault = 'stage'
                else:
                    fault = 'different_event'
            else:
                verdict, fault = 'pure', None
        per_story.append({
            'n': row['n'], 'story': row['id'], 'engineCard': engine_card,
            'verdict': verdict, 'faultType': fault, 'auditKind': row['kind'],
            'auditLabel': row['same'], 'wrongOutlets': row['wrongOutlets'],
        })
    # Pair precision, group recall, article purity on audit truth.
    true_pairs = set(); false_pairs = set()
    audit_links = set()
    for t in story_truth.values():
        audit_links |= t['allLinks']
    for links_set, key in ((None, None),):
        pass
    # Build pair truth by event group.
    group_of_link = {}
    for gname, g in event_groups.items():
        for l in g['links']:
            group_of_link.setdefault(l, set()).add(gname)
    # A pair is true if both links share at least one audit event group.
    # Only pairs where both links belong to some audit story (including wrong links) are scored.
    pair_total = pair_true = pair_false = 0
    wrong_pairs = []
    article_by_link = {a.get('link'): a for a in articles}
    for c in cards:
        links = sorted(l for l in card_links[c['id']] if l in audit_links)
        for i in range(len(links)):
            for j in range(i + 1, len(links)):
                a, b = links[i], links[j]
                if outlet_by_link.get(a) == outlet_by_link.get(b):
                    continue
                pair_total += 1
                ga, gb = group_of_link.get(a, set()), group_of_link.get(b, set())
                if ga & gb:
                    pair_true += 1
                else:
                    pair_false += 1
                    aa, ab = article_by_link.get(a, {}), article_by_link.get(b, {})
                    wrong_pairs.append({
                        'cardId': c['id'], 'linkA': a, 'titleA': aa.get('title'), 'outletA': outlet_by_link.get(a),
                        'linkB': b, 'titleB': ab.get('title'), 'outletB': outlet_by_link.get(b),
                        'reason': 'pair links do not share an audit event group',
                    })
    pair_precision = pair_true / pair_total if pair_total else 0.0
    # Group recall: audit event groups with >=2 links, all in one engine card.
    multi_groups = [g for g in event_groups.values() if len(g['links']) >= 2]
    recalled = 0; split_groups = 0
    for g in multi_groups:
        missing_link = any(l not in link_to_card for l in g['links'])
        card_ids = {link_to_card[l]['id'] for l in g['links'] if l in link_to_card}
        if not missing_link and len(card_ids) == 1:
            recalled += 1
        else:
            split_groups += 1
    group_recall = recalled / len(multi_groups) if multi_groups else 0.0
    # Article purity: audit true article is pure if its engine card has no wrong link or other-event audit link.
    pure_articles = 0; wrong_articles = 0
    for row in audit_rows:
        t = story_truth.get(row['id'])
        if not t:
            continue
        for l in t['trueLinks']:
            c = link_to_card.get(l)
            if not c:
                wrong_articles += 1; continue
            card_set = card_links[c['id']]
            bad = False
            for other in card_set:
                if other in t['trueLinks']:
                    continue
                # Same audit event group (including split cluster) is allowed.
                allowed = any(other in g['links'] and any(l in g['links'] for g in []) for g in event_groups.values())  # placeholder
                gnames = group_of_link.get(l, set())
                if any(other in event_groups[gn]['links'] for gn in gnames):
                    continue
                bad = True; break
            if bad:
                wrong_articles += 1
            else:
                pure_articles += 1
    purity = pure_articles / (pure_articles + wrong_articles) if pure_articles + wrong_articles else 0.0
    counts = collections.Counter(f['verdict'] for f in per_story)
    faults = collections.Counter(f['faultType'] for f in per_story if f['faultType'])
    return {
        'stories': 120,
        'verdicts': dict(counts),
        'faultTypes': dict(faults),
        'pairPrecision': round(pair_precision, 4),
        'pairTrue': pair_true, 'pairFalse': pair_false, 'pairTotal': pair_total,
        'groupRecall': round(group_recall, 4), 'recalledGroups': recalled,
        'multiArticleGroups': len(multi_groups), 'splitGroups': split_groups,
        'articlePurity': round(purity, 4), 'pureArticles': pure_articles, 'wrongArticles': wrong_articles,
        'perStory': per_story,
        'wrongPairs': wrong_pairs,
    }


def main():
    sys.path.insert(0, str(ROOT / 'tools'))
    from snapshot_fixture import load_fixture
    idx, stories, articles = load_fixture()
    rows = parse_audit((ROOT / 'docs' / 'event-2a-audit.md').read_text(encoding='utf-8'))
    _, cards = E.build_cards(articles)
    out = score_engine(cards, articles, stories, rows, ROOT / 'docs' / 'event-2a-audit.md')
    print(json.dumps({k: v for k, v in out.items() if k != 'perStory'}, indent=1))
    for p in sorted(out['perStory'], key=lambda x: x['n']):
        print(f"{p['n']:3d} {p['story']} {p['engineCard']} {p['verdict']} {p['faultType'] or '-'}")


if __name__ == '__main__':
    main()
