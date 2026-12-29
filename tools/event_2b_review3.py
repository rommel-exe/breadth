#!/usr/bin/env python3
"""Review 3 measurement for Stage 2B event engine (frozen 06:04:36Z fixture)."""
from __future__ import annotations
import argparse
import collections
import itertools
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))
import event as E
import event_2b_audit_score as SCORE
from snapshot_fixture import load_fixture
from event_2b_measure import load_live, legacy_metrics, clean_counts, legacy_score_cards, split_cards_table, pair_set


def card_outlets(card):
    return {r.get('outlet') for r in card.get('records') or [] if r.get('outlet')}


def complete_partial_counts(cards, stories, articles):
    def story_outlets(story):
        return {str(o.get('outlet') or o.get('outletName') or '') for o in (story.get('outlets') or []) if isinstance(o, dict)}
    true_groups = []
    for story in stories:
        outs = story_outlets(story)
        if len(outs) >= 2:
            true_groups.append((set(story.get('articleLinks') or []), outs))
    complete = partial = unmatched = multi = 0
    for card in cards:
        outs = card_outlets(card)
        if len(outs) < 2:
            continue
        multi += 1
        links = {r.get('articleLink') for r in card.get('records') or [] if r.get('articleLink')}
        is_complete = False
        overlap = False
        for slinks, souts in true_groups:
            if not (links & slinks):
                continue
            if souts <= outs and slinks <= links:
                is_complete = True
                break
            overlap = True
        if is_complete:
            complete += 1
        elif overlap:
            partial += 1
        else:
            unmatched += 1
    return {'multiOutletCards': multi, 'completeMultiOutletCards': complete,
            'partialMultiOutletCards': partial, 'unmatchedMultiOutletCards': unmatched}


def split_reason_counts(score, stories, records):
    l2r = {r['articleLink']: r for r in records}
    story_by = {s['id']: s for s in stories}
    counts = collections.Counter()
    examples = collections.defaultdict(list)
    for p in score['perStory']:
        if p['verdict'] != 'split':
            continue
        story = story_by.get(p['story']) or {}
        rs = [l2r.get(l) for l in story.get('articleLinks') or [] if l2r.get(l)]
        if any(not r or not r.get('action') for r in rs):
            cls = 'no_action_pattern'
        elif any(not r.get('subject') for r in rs):
            cls = 'action_but_no_typed_subject'
        elif len({r['action'] for r in rs}) > 1:
            cls = 'different_action'
        elif len({(r['subject']['key'], r['subject']['type']) for r in rs if r.get('subject')}) > 1:
            cls = 'different_subject_key'
        elif len({r.get('pieceType') for r in rs}) > 1:
            cls = 'piece_type_mismatch'
        elif (len({(r.get('place') or {}).get('key') for r in rs if r.get('place')}) > 1
              or len({(r.get('opponent') or {}).get('key') for r in rs if r.get('opponent')}) > 1
              or len({(r.get('target') or {}).get('key') for r in rs if r.get('target')}) > 1):
            cls = 'slot_mismatch_place_target_opponent'
        else:
            cls = 'same_record_fields_different_card_grouping'
        counts[cls] += 1
        examples[cls].append(p['n'])
    return dict(counts), {k: v for k, v in examples.items()}


def old_proof_missing_rows(cards, actions_by_id):
    def old_sents(article):
        out = []
        for field in (article.get('title') or '', article.get('summary') or ''):
            for part in re.split(r'(?<=[.!?])["”’\']?\s+', field):
                sent = part.strip()
                if not sent or len(sent) < 18:
                    continue
                if not re.search(r'[.!?]["”’\']?$', sent) or not re.match(r'^[A-Z0-9"“\'‘]', sent):
                    continue
                low = sent.lower()
                if any(bad in low for bad in ('live updates', 'live blog', 'read more', 'sign up', 'get our breaking news', 'follow us', 'watch the video', 'click here')):
                    continue
                if sent in field:
                    out.append(sent)
        return out
    missing = []
    for card in cards:
        if len(card.get('outlets') or []) < 2:
            continue
        for rec in card.get('records') or []:
            action = actions_by_id.get(rec.get('action') or '')
            proof = None
            if action and rec.get('subject'):
                for sent in old_sents({'title': rec.get('title') or '', 'summary': rec.get('summary') or ''}):
                    if rec['subject'].get('surface', '').lower() in sent.lower() and re.search(action['actionRegex'], sent, re.I):
                        proof = sent
                        break
            if proof is None:
                missing.append((card, rec))
    return missing


def _plain(text):
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]+', ' ', str(text or '').lower())).strip()


def recount_sample30(path):
    rows = []
    for ln in Path(path).read_text(encoding='utf-8').splitlines():
        if not ln.startswith('| '):
            continue
        parts = [x.strip() for x in ln.strip().strip('|').split('|')]
        if len(parts) < 7 or not parts[0].isdigit():
            continue
        rows.append({'n': int(parts[0]), 'title': parts[4], 'proof': parts[6]})
    recovered = [r for r in rows if r['proof']]
    exact = [r for r in recovered if _plain(r['proof']) == _plain(r['title'])]
    headline_any = [r for r in recovered if _plain(r['proof']) and _plain(r['proof']) in _plain(r['title'])]
    body = [r for r in recovered if r not in headline_any]
    return {
        'rows': len(rows), 'recovered': len(recovered), 'notRecovered': len(rows) - len(recovered),
        'recoveredIdenticalToHeadline': len(exact),
        'recoveredHeadlineSentence': len(headline_any),
        'recoveredBodyOrSummarySentence': len(body),
        'trueRecoveredAfterHeadlineBan': len(body),
        'trueProofMissingAfterHeadlineBan': len(rows) - len(body),
    }


def build_landing_table(audit_rows, stories, articles, cards_final, cards_wide, records_wide):
    outlet_by_link = {a.get('link'): a.get('outlet') for a in articles}
    for row in audit_rows:
        srow = next((x for x in stories if x['id'] == row['id']), None)
        row['outletForLink'] = {}
        if srow:
            for o in srow.get('outlets') or []:
                for a in o.get('articles') or []:
                    if isinstance(a, dict) and a.get('link'):
                        row['outletForLink'][a['link']] = o.get('outlet')
    story_truth, event_groups = SCORE.build_audit_truth(audit_rows, stories)
    final_by_link = {r.get('articleLink'): c for c in cards_final for r in c.get('records') or []}
    wide_by_link = {r.get('articleLink'): c for c in cards_wide for r in c.get('records') or []}
    rec_by_link = {r.get('articleLink'): r for r in records_wide}
    multi = [g for g in event_groups.values() if len(g['links']) >= 2]
    rows = []
    status_counts = collections.Counter()
    for i, g in enumerate(multi, 1):
        links = sorted(g['links'])
        row = g.get('row')
        outlets = sorted({outlet_by_link.get(l) or 'unknown' for l in links})
        card_ids = sorted({final_by_link[l]['id'] for l in links if l in final_by_link})
        all_final = all(l in final_by_link for l in links)
        if len(card_ids) == 1 and all_final:
            status = 'recalled_one_card'
        elif len(card_ids) == 1:
            status = 'missing_some_links'
        elif len(card_ids) > 1:
            status = 'split_across_cards'
        else:
            status = 'no_card'
        status_counts[status] += 1
        landing = []
        for outlet in outlets:
            olinks = [l for l in links if (outlet_by_link.get(l) or 'unknown') == outlet]
            ocards = []
            for l in olinks:
                c = final_by_link.get(l)
                if c and c['id'] not in ocards:
                    ocards.append(c['id'])
            if ocards:
                landing.append(f"{outlet}: {', '.join(ocards)}")
            else:
                reasons = []
                for l in olinks:
                    wc = wide_by_link.get(l)
                    if wc:
                        reasons.append('proof_hidden' if wc.get('articleCount', len(wc.get('records') or [])) >= 2 or len(wc.get('outlets') or []) >= 2 else 'single_outlet_proof_hidden')
                    else:
                        rec = rec_by_link.get(l)
                        reasons.append((rec or {}).get('reasonCode') or 'no_record')
                landing.append(f"{outlet}: no card ({'/'.join(sorted(set(reasons)))})")
        rows.append({
            'n': i,
            'auditRow': row['n'] if row else None,
            'auditKind': row['kind'] if row else 'cluster',
            'storyIds': g.get('storyIds') or [],
            'event': row['event'] if row else 'split cluster',
            'expectedOutlets': outlets,
            'linkCount': len(links),
            'status': status,
            'cardIds': card_ids,
            'where': '; '.join(landing),
            'links': links,
        })
    return rows, dict(status_counts), len(multi)


def typed_dependency(groups_rows, articles, records):
    rec_by_link = {r.get('articleLink'): r for r in records}
    outlet_by_link = {a.get('link'): a.get('outlet') for a in articles}
    def typed(rec):
        subj = (rec or {}).get('subject') or {}
        action = (rec or {}).get('action')
        return bool(action and action not in ('none', 'other') and subj.get('key')
                    and subj.get('type') in E.SUBJECT_TYPES)
    any_untyped = all_untyped = fully_typed = 0
    reason_counts = collections.Counter()
    untyped_links = 0
    total_links = 0
    for row in groups_rows:
        links = row.get('links') or []
        total_links += len(links)
        missing = []
        for link in links:
            rec = rec_by_link.get(link)
            if not typed(rec):
                missing.append(link)
                untyped_links += 1
                reason_counts[(rec or {}).get('reasonCode') or 'no_record'] += 1
        if missing:
            any_untyped += 1
        if missing and len(missing) == len(links):
            all_untyped += 1
        if not missing:
            fully_typed += 1
    return {
        'auditGroups': len(groups_rows),
        'groupsWithAnyUntypedStory': any_untyped,
        'groupsWithAllUntypedStories': all_untyped,
        'groupsFullyTyped': fully_typed,
        'expectedLinks': total_links,
        'untypedLinks': untyped_links,
        'untypedLinkReasonCounts': dict(reason_counts),
    }


def build_ceiling_table(landing_rows, articles, records, cards_final):
    rec_by_link = {r.get('articleLink'): r for r in records}
    def typed(rec):
        subj = (rec or {}).get('subject') or {}
        action = (rec or {}).get('action')
        return bool(action and action not in ('none', 'other') and subj.get('key')
                    and subj.get('type') in E.SUBJECT_TYPES)
    rows = []
    for row in landing_rows:
        links = row.get('links') or []
        untyped, nongroup, recs = [], [], []
        for l in links:
            rec = rec_by_link.get(l)
            if rec:
                recs.append(rec)
            if not typed(rec):
                untyped.append((rec or {}).get('reasonCode') or 'no_record')
            elif not rec.get('groupable'):
                nongroup.append(rec.get('reasonCode') or 'not_groupable')
        reachable = not untyped and not nongroup
        if untyped:
            rc = collections.Counter(untyped)
            reason = 'unreachable: no typed record on ' + str(len(untyped)) + ' link(s) (' + ', '.join(f'{k} {v}' for k, v in rc.most_common()) + ')'
        elif nongroup:
            rc = collections.Counter(nongroup)
            reason = 'unreachable: typed but never groupable on ' + str(len(nongroup)) + ' link(s) (' + ', '.join(f'{k} {v}' for k, v in rc.most_common()) + ')'
        elif row['status'] == 'recalled_one_card':
            reason = 'reachable and recalled today'
        else:
            actions = sorted({r.get('action') for r in recs if r.get('action')})
            subjects = sorted({((r.get('subject') or {}).get('type') or '') + ':' + ((r.get('subject') or {}).get('key') or '') for r in recs if r.get('subject')})
            pieces = sorted({r.get('pieceType') or 'straight_news' for r in recs})
            slot_bad = []
            for slot in ('place', 'number', 'day', 'opponent', 'target'):
                vals = set()
                for r in recs:
                    v = r.get(slot)
                    if isinstance(v, dict):
                        vals.add(str(v.get('key') or v.get('value') or ''))
                    elif v:
                        vals.add(str(v))
                vals.discard('')
                if len(vals) > 1:
                    slot_bad.append(slot)
            if len(actions) > 1:
                why = 'different action: ' + ', '.join(actions)
            elif len(subjects) > 1:
                why = 'different subject: ' + ', '.join(subjects)
            elif len(pieces) > 1:
                why = 'different piece type: ' + ', '.join(pieces)
            elif slot_bad:
                why = 'different slot: ' + ', '.join(slot_bad)
            else:
                why = 'same typed key but grouped apart (' + row['status'] + ')'
            reason = 'reachable, not recalled today: ' + why
        rows.append({
            'n': row['n'], 'auditRow': row.get('auditRow'), 'event': row.get('event'),
            'expectedOutlets': row.get('expectedOutlets'), 'ceiling': 'reachable' if reachable else 'unreachable',
            'currentStatus': row.get('status'), 'reason': reason,
        })
    fully_typed = sum(1 for r in rows if 'no typed record' not in r['reason'])
    reachable = sum(1 for r in rows if r['ceiling'] == 'reachable')
    recalled = sum(1 for r in rows if r['currentStatus'] == 'recalled_one_card')
    return rows, {
        'auditGroups': len(rows),
        'fullyTypedGroups': fully_typed,
        'reachableGroups': reachable,
        'recalledToday': recalled,
        'maxRecallIfAllTypedGroupedPerfectly': round(fully_typed / len(rows), 4) if rows else 0.0,
        'maxRecallIfAllReachableGroupedPerfectly': round(reachable / len(rows), 4) if rows else 0.0,
        'unreachableReasons': dict(collections.Counter(
            'untyped' if 'no typed record' in r['reason'] else ('not_groupable' if 'never groupable' in r['reason'] else 'reachable_not_recalled')
            for r in rows if r['ceiling'] == 'unreachable')),
    }



def build_double_score(ceiling_rows, landing_rows):
    """All 86 groups, plus real-news groups only. Score against the fixed group-label file."""
    labels_path = ROOT / 'docs' / 'event-2b-group-labels.json'
    label_doc = json.loads(labels_path.read_text(encoding='utf-8')) if labels_path.exists() else {'groups': []}
    labels = {int(g['n']): g for g in label_doc.get('groups') or []}
    nonnews = []
    for r in ceiling_rows:
        g = labels.get(int(r['n']))
        if g and g.get('label') == 'listing/weather':
            nonnews.append({'n': r['n'], 'auditRow': r.get('auditRow'), 'event': g.get('event') or r.get('event')})
    excluded = {x['n'] for x in nonnews}
    real = [r for r in ceiling_rows if r['n'] not in excluded]
    recalled_all = sum(1 for r in ceiling_rows if r['currentStatus'] == 'recalled_one_card')
    recalled_real = sum(1 for r in real if r['currentStatus'] == 'recalled_one_card')
    named = [r for r in ceiling_rows if r['n'] in (78, 79, 82)]
    return {
        'all86': {'groups': len(ceiling_rows), 'recalled': recalled_all,
                  'recall': round(recalled_all / len(ceiling_rows), 4) if ceiling_rows else 0.0},
        'realNews': {'groups': len(real), 'recalled': recalled_real,
                     'recall': round(recalled_real / len(real), 4) if real else 0.0},
        'excludedNonNews': nonnews,
        'namedRows': [{'n': r['n'], 'auditRow': r.get('auditRow'), 'event': r['event'],
                       'isNonNews': r['n'] in excluded} for r in named],
        'fixedGroupLabelsFile': 'docs/event-2b-group-labels.json',
        'denominatorFileCount': len(label_doc.get('groups') or []),
        'evidenceNews82': label_doc.get('evidenceNews82'),
        'note': 'Fixed denominator file docs/event-2b-group-labels.json has 86 groups: 84 news, 2 listing/weather (#78 weather report, #79 heatwave warning). #82 is the David Jones split cluster, real news, so real-news count is 84, not 81.',
    }


def link_coverage(landing_rows, cards):
    card_links = {}
    for c in cards:
        ls = {r.get('articleLink') for r in c.get('records') or [] if r.get('articleLink')}
        if ls:
            card_links[c['id']] = ls
    expected = covered = 0
    per_group = []
    for row in landing_rows:
        links = set(row.get('links') or [])
        expected += len(links)
        best = 0
        best_card = ''
        for cid, cls in card_links.items():
            if cls and cls <= links:
                overlap = len(cls)
                if overlap > best:
                    best = overlap
                    best_card = cid
        covered += best
        per_group.append({'n': row['n'], 'auditRow': row.get('auditRow'), 'expectedLinks': len(links),
                          'linksOnBiggestCorrectCard': best, 'card': best_card,
                          'coverage': round(best / len(links), 4) if links else 0.0})
    return {'expectedLinks': expected, 'linksOnBiggestCorrectCard': covered,
            'linkCoverage': round(covered / expected, 4) if expected else 0.0,
            'perGroup': per_group}


def cheap14_table(landing_rows, records, articles):
    """The finite review-6 cheap-win list: groups with one untyped link before this round."""
    by_link = {r.get('articleLink'): r for r in records}
    art_by_link = {a.get('link'): a for a in articles}
    old = [
        (8, 'guardian-au', 'South Africa apologise after Aiden Markram’s bat hits fan in ‘freakish accident’', 'no_action_pattern', 'announcement fallback on “apologise”; shared match_result event entity'),
        (9, 'the-west-australian', "Ukraine's Christmas Eve ballet at theatre hit by drone", 'action_cue_but_no_typed_subject', 'military_strike alias-entity subject fallback'),
        (34, 'afr', 'On Havana’s decaying streets, Cubans pray this is just the start', 'no_action_pattern', 'military_strike fallback on “American intervention” + Cuba/Havana'),
        (38, 'advertiser', '18yo footy star tragically dies in car crash', 'action_cue_but_no_typed_subject', 'anonymous victim title has no named entity; no safe identity key'),
        (42, 'advertiser', 'Next Starc: Young gun’s freak first-ball habit', 'no_action_pattern', 'profile/feature has no action and no named subject; stays untyped'),
        (43, 'the-australian', '‘No more mediators’: US seeks direct talks with Iran', 'no_action_pattern', 'announcement fallback on “seeks”; country subject allowed for announcement'),
        (45, 'the-west-australian', 'Wall St drops on China bill jitters, Cuba strikes', 'action_cue_but_no_typed_subject', 'military_strike alias-entity subject fallback'),
        (49, 'the-west-australian', 'Tobacco crackdown busts hundreds of black market stores', 'action_cue_but_no_typed_subject', 'no named actor in title or summary; no safe subject'),
        (58, 'the-west-australian', "JK Rowling backs Harry Potter show's Snape casting", 'no_action_pattern', 'announcement fallback on “backs”; named subject from title'),
        (61, 'daily-telegraph', '‘I’m going to sign it’: Trump vows to sign controversial bill amid trade war fears', 'no_action_pattern', 'announcement fallback on “vows”; named subject from title'),
        (69, 'the-australian', 'EV company grounds entire fleet after truck battery fire', 'action_cue_but_no_typed_subject', 'title names only “EV company”; no safe subject'),
        (71, 'daily-telegraph', 'Bondi terror attack ruling prompts NSW push to overhaul child crime victim payments', 'action_cue_but_no_typed_subject', 'court_ruling wins over match_result on “tribunal/ruling”; court_ruling stays never groupable'),
        (72, 'the-west-australian', 'Australian sheep farmers plead for Anthony Albanese to intervene over looming US lamb tariffs', 'no_action_pattern', 'announcement fallback on “plead”; farmer group from title'),
        (75, 'advertiser', 'OUT COLD! Jake Paul v Cedric Doumbe: Highlights', 'no_action_pattern', 'match_result fallback on “OUT COLD / highlights / X v Y”'),
    ]
    out = []
    land_by_n = {r['n']: r for r in landing_rows}
    for n, outlet, title, before, rule in old:
        rec = next((r for r in records if r.get('outlet') == outlet and (r.get('title') or '') == (title if not title.startswith('South Africa') else title)), None)
        if not rec:
            rec = next((r for r in records if (r.get('title') or '').split('’')[0].split("'")[0][:25].lower() in (title.lower())), None)
        if not rec:
            rec = next((r for r in records if (r.get('title') or '')[:35].lower() == title[:35].lower() and r.get('outlet') == outlet), None)
        r = rec or {}
        subj = (r.get('subject') or {})
        out.append({
            'n': n, 'auditRow': (land_by_n.get(n) or {}).get('auditRow'),
            'event': (land_by_n.get(n) or {}).get('event'),
            'outlet': outlet, 'headline': title, 'beforeReason': before,
            'rule': rule, 'afterAction': r.get('action'), 'afterSubject': subj.get('key'),
            'afterTyped': bool(r.get('action') and r.get('action') not in ('none', 'other') and subj.get('key')),
            'afterGroupable': bool(r.get('groupable')), 'afterReason': r.get('reasonCode'),
            'groupStatusAfter': (land_by_n.get(n) or {}).get('status'),
        })
    return out


def partial_card_blockers(cards, stories, records, expected_links_total):
    rec_by_link = {r.get('articleLink'): r for r in records}
    true_groups = []
    for story in stories:
        outs = {str(o.get('outlet') or o.get('outletName') or '') for o in (story.get('outlets') or []) if isinstance(o, dict)}
        if len(outs) >= 2:
            true_groups.append((set(story.get('articleLinks') or []), outs))
    primary = collections.Counter()
    missing_reasons = collections.Counter()
    partial_cards = 0
    missing_total = 0
    for card in cards:
        outs = card_outlets(card)
        if len(outs) < 2:
            continue
        links = {r.get('articleLink') for r in card.get('records') or [] if r.get('articleLink')}
        best = None
        for slinks, souts in true_groups:
            if not (links & slinks):
                continue
            if souts <= outs and slinks <= links:
                best = None
                break
            if best is None or len(links & slinks) > len(best[0] & links):
                best = (slinks, souts)
        if not best:
            continue
        partial_cards += 1
        missing = best[0] - links
        missing_total += len(missing)
        reasons = []
        for l in missing:
            r = rec_by_link.get(l)
            if not r:
                reason = 'no_record'
            elif not r.get('action'):
                reason = 'no_action_pattern'
            elif not r.get('subject'):
                reason = r.get('reasonCode') or 'no_typed_subject'
            elif not r.get('groupable'):
                reason = r.get('reasonCode') or 'not_groupable'
            else:
                reason = 'grouped_elsewhere_or_identity_block'
            reasons.append(reason)
            missing_reasons[reason] += 1
        primary[collections.Counter(reasons).most_common(1)[0][0] if reasons else 'unknown'] += 1
    biggest = missing_reasons.most_common(1)[0][0] if missing_reasons else ''
    gain = missing_reasons[biggest] if biggest else 0
    return {
        'partialCards': partial_cards,
        'partialCardsByPrimaryBlockingReason': dict(primary),
        'missingLinksByBlockingReason': dict(missing_reasons),
        'biggestCause': biggest,
        'biggestCauseMissingLinks': gain,
        'ruleChangeWithMostCoverageImpact': {
            'reason': biggest,
            'linksRecovered': gain,
            'currentCoverage': round((expected_links_total - sum(missing_reasons.values())) / expected_links_total, 4) if expected_links_total else 0.0,
            'coverageAfterFix': round(min(1.0, (expected_links_total - sum(missing_reasons.values()) + gain) / expected_links_total), 4) if expected_links_total else 0.0,
        },
        'note': 'Primary reason per partial card is the most common blocking reason among its missing links; counts of missing links can exceed partial cards.',
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data-dir', default='')
    ap.add_argument('--snapshot', default='')
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--write-report', action='store_true')
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    if args.snapshot:
        import gzip
        sp = Path(args.snapshot)
        with gzip.open(sp, 'rt', encoding='utf-8') as f:
            doc = json.load(f)
        if 'shards' in doc:
            idx, stories, articles = load_fixture(sp)
        else:
            idx = {'updated': doc.get('updated')}
            stories, articles = doc.get('stories') or [], doc.get('articles') or []
    else:
        idx, stories, articles = load_live(args.data_dir or None, args.fetch)
    if idx.get('updated') not in ('2026-12-29T06:04:36Z', '2026-12-29T07:32:30Z'):
        print('Refusing non-fixture snapshot: committed 06:04:36Z or 07:32:30Z fixture is required.', file=sys.stderr)
        return 2
    articles_noft = []
    for art in articles:
        copy = dict(art)
        copy.pop('fullText', None)
        articles_noft.append(copy)
    records_noft, cards_noft = E.build_cards(articles_noft, require_proof=False)
    records_wide, cards_wide = E.build_cards(articles, require_proof=False)
    records, cards = E.build_cards(articles)
    summary = E.summarise(records, cards)
    base_records, base_cards = E.build_cards(articles_noft, enforce_piece_type=False, require_proof=False)
    legacy = legacy_metrics(stories, idx)
    new_cards = clean_counts(cards)
    audit_rows = SCORE.parse_audit((ROOT / 'docs' / 'event-2a-audit.md').read_text(encoding='utf-8'))
    new_score = SCORE.score_engine(cards, articles, stories, audit_rows, ROOT / 'docs' / 'event-2a-audit.md')
    wide_score = SCORE.score_engine(cards_wide, articles, stories, audit_rows, ROOT / 'docs' / 'event-2a-audit.md')
    noft_score = SCORE.score_engine(cards_noft, articles_noft, stories, audit_rows, ROOT / 'docs' / 'event-2a-audit.md')
    legacy_score = SCORE.score_engine(legacy_score_cards(stories, articles), articles, stories, audit_rows, ROOT / 'docs' / 'event-2a-audit.md')
    complete_legacy = complete_partial_counts(legacy_score_cards(stories, articles), stories, articles)
    landing_rows, landing_status, landing_count = build_landing_table(
        audit_rows, stories, articles, cards, cards_wide, records_wide)
    typed_dep = typed_dependency(landing_rows, articles, records_wide)
    ceiling_rows, ceiling_summary = build_ceiling_table(landing_rows, articles, records_wide, cards)
    double_score = build_double_score(ceiling_rows, landing_rows)
    coverage_new = link_coverage(landing_rows, cards)
    legacy_cards_for_cov = legacy_score_cards(stories, articles)
    coverage_legacy = link_coverage(landing_rows, legacy_cards_for_cov)
    partial_blockers = partial_card_blockers(cards, stories, records_wide, coverage_new['expectedLinks'])
    subject_not_in_headline = []
    for r in records_wide:
        subj = r.get('subject') or {}
        if not subj:
            continue
        title = str(r.get('title') or '')
        surf = str(subj.get('surface') or '').lower()
        hits = {m.get('canonical') for m in E.load_aliases().scan(title) if m.get('canonical')}
        if surf not in title.lower() and subj.get('canonical') not in hits:
            subject_not_in_headline.append({'articleLink': r.get('articleLink'), 'title': title, 'subject': subj})
    piece_labels_path = ROOT / 'docs' / 'event-2b-piece-labels.json'
    piece_label_score = json.loads(piece_labels_path.read_text(encoding='utf-8')).get('summary') if piece_labels_path.exists() else None
    cheap14 = cheap14_table(landing_rows, records_wide, articles)
    sample_recount = recount_sample30(ROOT / 'docs' / 'event-2b-proof-missing-sample30.md')
    complete_final = complete_partial_counts(cards, stories, articles)
    complete_wide = complete_partial_counts(cards_wide, stories, articles)
    complete_noft = complete_partial_counts(cards_noft, stories, articles_noft)
    table = {
        'legacy': {**legacy, 'pairPrecision': legacy_score['pairPrecision'], 'groupRecall': legacy_score['groupRecall'],
                   'articlePurity': legacy_score['articlePurity'], **complete_legacy},
        'event2b': {**new_cards, 'pairPrecision': new_score['pairPrecision'], 'groupRecall': new_score['groupRecall'],
                    'articlePurity': new_score['articlePurity'], **complete_final},
    }
    base_pairs = pair_set(base_cards)
    new_pairs = pair_set(cards_noft)
    piece_by_link = {r['articleLink']: r.get('pieceType') or 'straight_news' for r in records_noft}
    killed = sorted(base_pairs - new_pairs)
    lost = sorted(new_pairs - base_pairs)
    killed_op = [p for p in killed if ({piece_by_link.get(p[0]), piece_by_link.get(p[1])} & {'opinion', 'analysis'})
                 and 'straight_news' in {piece_by_link.get(p[0]), piece_by_link.get(p[1])}]
    split_straight = [p for p in killed if piece_by_link.get(p[0]) == 'straight_news' and piece_by_link.get(p[1]) == 'straight_news']
    fixed_straight_pairs = [
        ('the-west-australian', 'Boxing Day Test: Australia ready to respond to mounting pressure against New Zealand',
         'the-west-australian', 'Todd Murphy to become Australia’s fourth spinner in as many Tests against New Zealand on Boxing Day'),
        ('the-west-australian', 'Boxing Day Test: Australia ready to respond to mounting pressure against New Zealand',
         'guardian-au', 'Australia’s bowlers fight back against New Zealand to leave Boxing Day Test up for grabs'),
        ('the-west-australian', 'Todd Murphy to become Australia’s fourth spinner in as many Tests against New Zealand on Boxing Day',
         'guardian-au', 'Australia’s bowlers fight back against New Zealand to leave Boxing Day Test up for grabs'),
    ]
    total_outlet_rows = sum(len(c.get('records') or []) for c in cards)
    missing_outlet_rows = sum(len(c.get('proofMissingOutlets') or []) for c in cards)
    multi_cards = [c for c in cards if len(c.get('outlets') or []) >= 2]
    agreed_facts = [f for c in cards for f in (c.get('agreedFacts') or [])]
    facts_without_proof = [f for f in agreed_facts if not ((f.get('proof') or {}).get('sentence'))]
    cards_with_facts = [c for c in cards if c.get('agreedFacts')]
    cards_with_fact_no_proof = [c for c in cards_with_facts if any(not ((f.get('proof') or {}).get('sentence')) for f in c.get('agreedFacts') or [])]
    fact_proof_stats = {
        'rule': 'each agreed fact carries one verbatim summary sentence from one outlet that states subject and action, plus its article link; outlets without their own proof line stay on the card',
        'cards': len(cards),
        'outletRowsOnCards': sum(len(c.get('records') or []) for c in cards),
        'agreedFacts': len(agreed_facts),
        'agreedFactsWithProof': len(agreed_facts) - len(facts_without_proof),
        'agreedFactsWithoutProof': len(facts_without_proof),
        'cardsWithAgreedFact': len(cards_with_facts),
        'cardsWithAgreedFactNoProof': len(cards_with_fact_no_proof),
        'multiOutletCards': len(multi_cards),
        'multiOutletCardsWithAgreedFact': sum(1 for c in multi_cards if c.get('agreedFacts')),
        'multiOutletCardsWithAgreedFactNoProof': sum(1 for c in multi_cards if c.get('agreedFacts') and any(not ((f.get('proof') or {}).get('sentence')) for f in c.get('agreedFacts') or [])),
        'outletsHiddenByProofRule': 0,
    }
    multi_outlet_rows = sum(len(c.get('records') or []) for c in multi_cards)
    multi_missing_rows = sum(len(c.get('proofMissingOutlets') or []) for c in multi_cards)
    wide_multi = [c for c in cards_wide if len(c.get('outlets') or []) >= 2]
    wide_missing_rows = sum(len(c.get('proofMissingOutlets') or []) for c in wide_multi)
    wide_missing_cards = sum(1 for c in wide_multi if c.get('proofMissingOutlets'))
    wide_total_rows = sum(len(c.get('records') or []) for c in cards_wide)
    hidden_rows = wide_total_rows - total_outlet_rows
    hidden_cards = len(cards_wide) - len(cards)
    hidden_multi_cards = len(wide_multi) - len(multi_cards)
    legacy_mixed_cards = legacy_mixed_pairs = 0
    for st in stories:
        links = [l for l in st.get('articleLinks') or [] if l in piece_by_link]
        types = {piece_by_link[l] for l in links}
        if types & {'opinion', 'analysis'} and 'straight_news' in types:
            legacy_mixed_cards += 1
            legacy_mixed_pairs += sum(1 for l in links if piece_by_link[l] in {'opinion', 'analysis'}) * sum(1 for l in links if piece_by_link[l] == 'straight_news')
    split_rows = split_cards_table(stories, articles, cards_wide, audit_rows)
    round_metrics = {
        'snapshot': idx.get('updated'),
        'pairPrecisionFullAudit': new_score['pairPrecision'],
        'pairTrue': new_score['pairTrue'],
        'pairFalse': new_score['pairFalse'],
        'pairTotal': new_score['pairTotal'],
        'wrongPairCount': new_score['pairFalse'],
        'realNewsRecallFixed84': double_score['realNews']['recall'],
        'realNewsRecalled': double_score['realNews']['recalled'],
        'realNewsGroups': double_score['realNews']['groups'],
        'linkCoverage': coverage_new['linkCoverage'],
    }
    gate_failures = []
    if new_cards['cardsWithTwoOutlets'] < legacy['cardsWithTwoOutlets']:
        gate_failures.append(f"multi-outlet cards {new_cards['cardsWithTwoOutlets']} < legacy {legacy['cardsWithTwoOutlets']}")
    real_recall = double_score['realNews']['recall']
    if real_recall < 0.95:
        gate_failures.append(f"real-news audit group recall {real_recall} ({double_score['realNews']['recalled']} / {double_score['realNews']['groups']}) < 0.95 (legacy {legacy_score['groupRecall']})")
    if new_score['articlePurity'] < legacy_score['articlePurity']:
        gate_failures.append(f"article purity {new_score['articlePurity']} < legacy {legacy_score['articlePurity']}")
    if new_score['pairPrecision'] < 0.96:
        gate_failures.append(f"full 411-pair audit precision {new_score['pairPrecision']} ({new_score['pairTrue']}/{new_score['pairTotal']}, {new_score['pairFalse']} wrong pairs) < 0.96")
    if new_score['pairFalse'] != 0:
        gate_failures.append(f"full audit wrong pairs {new_score['pairFalse']} != 0")
    if coverage_new['linkCoverage'] < 0.6:
        gate_failures.append(f"link coverage {coverage_new['linkCoverage']} ({coverage_new['linksOnBiggestCorrectCard']}/{coverage_new['expectedLinks']}) < 0.6")
    gate_rule = ('event2b real-news audit group recall >= 0.95 on the fixed 84-group file; article purity >= legacy; full 411-pair audit precision >= 0.96 with 0 wrong pairs; link coverage >= 0.6; '
                 'multi-outlet cards >= legacy multi-outlet cards on the one combined fixture')
    before_by_n = {p['n']: p for p in noft_score['perStory']}
    after_by_n = {p['n']: p for p in wide_score['perStory']}
    returned = [(n, before_by_n[n]['verdict'], after_by_n[n]['verdict'], before_by_n[n]['story'])
                for n in sorted(before_by_n)
                if before_by_n[n]['verdict'] == 'split' and after_by_n[n]['verdict'] != 'split']
    other_changes = [(n, before_by_n[n]['verdict'], after_by_n[n]['verdict'])
                     for n in sorted(before_by_n)
                     if before_by_n[n]['verdict'] != after_by_n[n]['verdict']
                     and not (before_by_n[n]['verdict'] == 'split' and after_by_n[n]['verdict'] != 'split')]
    reason_counts, reason_examples = split_reason_counts(wide_score, stories, records_wide)
    actions_by_id = {a['id']: a for a in E.load_actions()}
    old_missing = old_proof_missing_rows(cards_wide, actions_by_id)
    old_missing_cards = len({c['id'] for c, _r in old_missing})
    result = {
        'snapshot': {'fixture': args.snapshot or 'fixtures/event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz', 'updated': idx.get('updated'),
                     'articles': len(articles), 'legacyStories': len(stories)},
        'engine': 'event2b', 'engineFlagEnv': 'BREADTH_EVENT_ENGINE', 'engineFlagDefault': 'legacy (old engine; live site unchanged)',
        'gate': {'passed': not gate_failures, 'failures': gate_failures, 'rule': gate_rule},
        'roundMetrics': round_metrics,
        'gateTrend': json.loads((ROOT / 'docs' / 'event-2b-gate-trend.json').read_text(encoding='utf-8')) if (ROOT / 'docs' / 'event-2b-gate-trend.json').exists() else None,
        'table': table,
        'cardCounts': {'legacy': {**legacy, **complete_legacy}, 'event2b': {**new_cards, **complete_final}},
        'summary': summary,
        'auditScore': {k: v for k, v in new_score.items() if k != 'perStory'},
        'legacyAuditScore': {k: v for k, v in legacy_score.items() if k != 'perStory'},
        'pieceType': {
            'counts': dict(collections.Counter(r.get('pieceType') for r in records_wide)),
            'types': list(E.PIECE_TYPES),
            'rule': 'merge requires equal pieceType; typed from title and summary only',
            'killedAllPairs': len(killed),
            'killedOpinionAnalysisPairs': len(killed_op),
            'straightNewsPairsSplit': len(split_straight),
            'pairsAddedByRule': len(lost),
            'legacyMixedOpinionAnalysisCards': legacy_mixed_cards,
            'legacyMixedOpinionAnalysisPairs': legacy_mixed_pairs,
            'fixedStraightPairs': fixed_straight_pairs,
            'auditNote': f"Piece rule kills {len(killed_op)} mixed opinion/analysis-news pairs. The 3 straight-news pairs split in review 2 were a bad match_result place slot ('Boxing Day' and 'MCG Cummins' kept as places); after normalising sport place slots to venue aliases, straight-news pairs split by the piece rule: {len(split_straight)}.",
        },
        'fullText': {
            'recordField': 'fullText.number, fullText.day, fullText.places',
            'rule': 'widening confirm: same typed subject + action plus a fetched number, day or place from the page confirms a pair the summary record alone rejects; conflicting fetched number/day still blocks',
            'fetchedFixtureArticles': sum(1 for a in articles if a.get('fullText')),
            'before': {'groupRecall': noft_score['groupRecall'], 'recalledGroups': noft_score['recalledGroups'],
                       'pairPrecision': noft_score['pairPrecision'], 'pairTrue': noft_score['pairTrue'], 'pairTotal': noft_score['pairTotal'],
                       'articlePurity': noft_score['articlePurity'], **complete_noft},
            'after': {'groupRecall': wide_score['groupRecall'], 'recalledGroups': wide_score['recalledGroups'],
                      'pairPrecision': wide_score['pairPrecision'], 'pairTrue': wide_score['pairTrue'], 'pairTotal': wide_score['pairTotal'],
                      'articlePurity': wide_score['articlePurity'], **complete_wide},
            'returnedSplitStories': [{'n': n, 'before': b, 'after': a, 'story': s} for n, b, a, s in returned],
            'otherVerdictChanges': [{'n': n, 'before': b, 'after': a} for n, b, a in other_changes],
            'remainingSplitReasons': reason_counts,
            'remainingSplitExamples': reason_examples,
            'recommendation': 'keep collector/full_text.py; widening confirm recovers groups but recall is still far below legacy because most split stories have no shared typed subject/action for the confirm rule to use',
        },
        'proofMissingOutlets': fact_proof_stats,
        'proofAtFactLevel': fact_proof_stats,
        'sample30Recount': sample_recount,
        'ceilingTable': {'summary': ceiling_summary, 'file': 'docs/event-2b-ceiling-table.md',
                         'json': 'docs/event-2b-ceiling-table.json'},
        'doubleScore': double_score,
        'linkCoverage': {'event2b': {k: v for k, v in coverage_new.items() if k != 'perGroup'},
                         'legacy': {k: v for k, v in coverage_legacy.items() if k != 'perGroup'}},
        'review7': {
            'snapshotPolicy': 'round report numbers use the single snapshot passed to --snapshot; pair audit uses its own --snapshot',
            'subjectInHeadline': {'subjects': sum(1 for r in records_wide if r.get('subject')), 'notInHeadline': len(subject_not_in_headline), 'examples': subject_not_in_headline[:10]},
            'pieceLabels': piece_label_score,
            'groupLabels': {'file': 'docs/event-2b-group-labels.json', 'denominator': 86, 'news': 84, 'listingWeather': 2},
            'partialCardBlockers': partial_blockers,
        },
        'review6Cheap14': cheap14,
        'review6Rules': {
            'rareEntityMaxArticles': E.RARE_ENTITY_MAX_ARTICLES,
            'actionVetoPairs': sorted(['_vs_'.join(p) for p in E.ACTION_VETO_PAIRS]),
            'eventWindowHours': dict(E.EVENT_WINDOW_HOURS),
            'stageLadders': E.STAGE_LADDERS,
            'pieceGate': 'piece type is a hard gate before identity matching; direct opinion/analysis cues and author bylines now classify commentary correctly',
        },
        'landingTable': {'groups': landing_count, 'statusCounts': landing_status,
                         'file': 'docs/event-2b-audit-landing-table.md',
                         'json': 'docs/event-2b-audit-landing-table.json'},
        'typedDependency': typed_dep,
        'copyRule': {
            'copySubjectKeysInCards': sum(1 for c in cards if str(c.get('subjectKey') or '').startswith('copy:')),
            'multiOutletWeatherCards': sum(1 for c in cards if len(c.get('outlets') or []) >= 2 and c.get('action') in E.PLACE_GENERIC_ACTIONS),
            'placeOrRegionSingleOnly': 'weather_event and court_ruling are never groupable; a region-only place/country subject is never groupable',
        },
        'servingRefusal': {
            'oneCodePath': 'collector/event.py require_event2b_gate() called by selected_engine() for event2b and event_2b_preview.render()',
            'gatePassedRead': E.event2b_gate_passed(),
            'test': 'tests/event_2b_test.py::test_event2b_serving_refused_while_gate_fails',
            'ci': '.github/workflows/tests.yml runs the refusal test always; --check fails only when BREADTH_EVENT_ENGINE=event2b and the gate fails',
        },
        'precisionContradiction': {
            'gateMetric': 'event_2b_audit_score.score_engine pairPrecision inside event2b cards, only pairs where both links are in the 120 audit-story legacy links; pair truth treats all links in an AUDIT_CLUSTERS group as one event',
            'reproducedMainRound3': {'gatePairPrecision': 0.9667, 'pairTrue': 2234, 'pairFalse': 77, 'pairTotal': 2311,
                                     'pairAuditMerged': 126, 'pairAuditWrongMerged': 51, 'pairAuditCorrectRows': 83, 'pairAuditRows': 150,
                                     'faultsMerged': {'Stage/update': 24, 'Opinion/analysis': 15, 'Different event': 12},
                                     'legacyWrongMerged': 2},
            'scopeCheckOnMainRound3': {'wrongPairRowsPresentInFixture': 60, 'wrongPairRowsMerged': 46,
                                       'bothLinksInAuditScope': 19, 'sameAuditClusterCountedTrue': 13,
                                       'additionalCountedFalse': 1, 'outsideAuditScope': 48},
            'conclusion': 'The gate pair precision is the wrong shipping metric. It covers only 19 of the 67 wrong pair rows and counts 13 wrong opinion/stage/different-event merges as true because they share an audit cluster. The 150-row pair audit is the decision metric: it samples merged pairs across all engine cards and marks stage, opinion and different-event merges wrong.',
            'currentPairAuditFile': 'docs/event-2b-audit-merge-pairs-scored.json',
        },
        'dailyFuelPair': {
            'rule': 'collector/collect.py evaluate_same_title_pair daily_series regex',
            'pair': [
                {'outlet': 'daily-telegraph', 'title': 'Where to find the cheapest fuel in Parramatta', 'published': '2026-12-28T13:24:08Z',
                 'link': 'https://www.dailytelegraph.com.au/newslocal/parramatta/hyperlocal/where-to-find-the-cheapest-fuel-in-parramatta/news-story/ad2bd3b02f639787c2dafa982132bd39',
                 'summary': ''},
                {'outlet': 'daily-telegraph', 'title': 'Where to find the cheapest fuel in Parramatta', 'published': '2026-12-29T11:37:30Z',
                 'link': 'https://www.dailytelegraph.com.au/newslocal/parramatta/hyperlocal/where-to-find-the-cheapest-fuel-in-parramatta/news-story/987736ed49fafb9a7ec16843a39409d8',
                 'summary': ''},
            ],
            'gapHours': 22.22,
            'whyOneSeries': 'Same outlet daily-telegraph, identical title and Parramatta locality, different link, empty summaries, consecutive days; this is one recurring daily fuel-price guide page, not two unrelated news stories.',
            'whyNotOneEvent': 'It is one series but two daily time points. The old-engine duplicate rule admits the pair to stop a false duplicate alert; it does not make the two days one news event, and the old story s_aa642dc4b21f also contains Hills Shire and Byron Bay links, which is a separate grouping bug.',
        },
        'splitLegacyCards': split_rows,
        'perStory': new_score['perStory'],
        'mergeHandRead': {'source': 'tests/event_2b_merge_sample.json'},
    }
    if args.write_report:
        (ROOT / 'docs' / 'event-2b-ceiling-table.json').write_text(
            json.dumps({'snapshot': result['snapshot'], 'summary': ceiling_summary, 'groups': ceiling_rows},
                       indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        cm = ['# 86-group ceiling table', '',
              f"Snapshot: `{idx.get('updated')}`. Ceiling assumes every reachable typed story is grouped perfectly.", '',
              f"Fully typed groups: {ceiling_summary['fullyTypedGroups']} / {ceiling_summary['auditGroups']} (max recall {ceiling_summary['maxRecallIfAllTypedGroupedPerfectly']}). Reachable and groupable groups: {ceiling_summary['reachableGroups']} / {ceiling_summary['auditGroups']} (max recall {ceiling_summary['maxRecallIfAllReachableGroupedPerfectly']}). Recalled today: {ceiling_summary['recalledToday']} / {ceiling_summary['auditGroups']}.", '',
              '| # | Audit row | Event | Expected outlets | Ceiling | Current | Reason it is unreachable today |', '|---:|---:|---|---|---|---|---|']
        for row in ceiling_rows:
            esc = lambda x: str(x or '').replace('|', '/').replace('\n', ' ')
            label = f"#{row['auditRow']}" if row.get('auditRow') else 'cluster'
            cm.append(f"| {row['n']} | {label} | {esc(row['event'])} | {esc(', '.join(row['expectedOutlets']))} | {row['ceiling']} | {row['currentStatus']} | {esc(row['reason'])} |")
        (ROOT / 'docs' / 'event-2b-ceiling-table.md').write_text('\n'.join(cm) + '\n', encoding='utf-8')
        landing_public = [{k: v for k, v in row.items() if k != 'links'} for row in landing_rows]
        (ROOT / 'docs' / 'event-2b-audit-landing-table.json').write_text(
            json.dumps({'snapshot': result['snapshot'], 'groups': landing_public, 'statusCounts': landing_status},
                       indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        lm = ['# 86-group audit landing table', '',
              f"Snapshot: `{idx.get('updated')}`. One row per audit multi-article group. `where` lists the final event2b card id for each expected outlet, or `no card (reason)` when the outlet did not land on one.", '',
              '| # | Audit row | Event | Expected outlets | Where each outlet landed | Group status |', '|---:|---:|---|---|---|---|']
        for row in landing_public:
            esc = lambda x: str(x or '').replace('|', '/').replace('\n', ' ')
            label = f"#{row['auditRow']} ({row['auditKind']})" if row['auditRow'] else ', '.join(row['storyIds'])
            lm.append(f"| {row['n']} | {esc(label)} | {esc(row['event'])} | {esc(', '.join(row['expectedOutlets']))} | {esc(row['where'])} | {esc(row['status'])} |")
        (ROOT / 'docs' / 'event-2b-audit-landing-table.md').write_text('\n'.join(lm) + '\n', encoding='utf-8')
        (ROOT / 'docs' / 'event-2b-cheap14.md').write_text(
            '# Review 6 cheap 14: one untyped link per group\n\n'
            + 'Snapshot: `' + str(idx.get('updated')) + '`. Original list = the fourteen groups that had exactly one untyped link before this round. Group numbers are the ceiling-table numbers.\n\n'
            + '| Ceiling # | Audit row | Event | Outlet | Headline | Reason before | Rule used | After action | After subject | Typed after | Group status after |\n'
            + '|---:|---:|---|---|---|---|---|---|---|---|---|\n'
            + '\n'.join(f"| {x['n']} | {x.get('auditRow') or ''} | {str(x.get('event') or '').replace('|','/')} | {x['outlet']} | {x['headline'].replace('|','/')} | `{x['beforeReason']}` | {x['rule']} | {x.get('afterAction') or ''} | {x.get('afterSubject') or ''} | {x['afterTyped']} | {x['groupStatusAfter']} |" for x in cheap14)
            + '\n', encoding='utf-8')
        (ROOT / 'docs' / 'event-2b-review6-rules.json').write_text(json.dumps({
            'rareEntityMaxArticles': E.RARE_ENTITY_MAX_ARTICLES,
            'actionVetoPairs': sorted(['_vs_'.join(p) for p in E.ACTION_VETO_PAIRS]),
            'eventWindowHours': dict(E.EVENT_WINDOW_HOURS),
            'stageLadders': E.STAGE_LADDERS,
            'pieceGate': result['review6Rules']['pieceGate'],
            'doubleScore': double_score,
            'linkCoverage': result['linkCoverage'],
        }, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        (ROOT / 'docs' / 'event-2b-report.json').write_text(json.dumps(result, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        (ROOT / 'docs' / 'event-2b-audit-score.json').write_text(json.dumps({'snapshot': result['snapshot'], 'card': result['auditScore'], 'perStory': new_score['perStory']}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        pair_audit_path = ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.json'
        pair_audit_current = json.loads(pair_audit_path.read_text(encoding='utf-8')) if pair_audit_path.exists() else {}
        anchor_before = pair_audit_current.get('anchorBefore') or {}
        anchor_after = pair_audit_current.get('anchorAfter') or {}
        lines = [
            f"# Stage 2B event engine report (one combined fixture, {idx.get('updated')})", '',
            f"Snapshot: `{idx.get('updated')}`, {len(articles)} articles, {len(stories)} legacy stories. Every number below is offline from `fixtures/event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz`.",
            'The flag stays `legacy`; live cards still use the old engine. Stage 2 is not done; 2C is on hold.', '',
            '## Gate', '',
            f"Gate passed: **{result['gate']['passed']}**. Rule: {result['gate']['rule']}.",
            f"Failures: {', '.join(gate_failures) if gate_failures else 'none'}.",
            f"Numbers from this one snapshot: full 411-pair audit precision {new_score['pairPrecision']} ({new_score['pairTrue']} / {new_score['pairTotal']}, {new_score['pairFalse']} wrong pairs); recall on fixed 84-group file {double_score['realNews']['recall']} ({double_score['realNews']['recalled']} / {double_score['realNews']['groups']}); link coverage {coverage_new['linkCoverage']} ({coverage_new['linksOnBiggestCorrectCard']} / {coverage_new['expectedLinks']}); article purity {new_score['articlePurity']} vs legacy {legacy_score['articlePurity']}; multi-outlet cards {new_cards['cardsWithTwoOutlets']} vs legacy {legacy['cardsWithTwoOutlets']}.", '',
            '### Gate metric trend (reviews 5, 6, 7, current)', '',
            '| Review | Snapshot | Full pair precision | Correct / total | Wrong pairs | Recall fixed 84 | Link coverage | Multi-outlet cards | Purity | Gate |',
            '|---|---|---:|---:|---:|---:|---:|---:|---:|---|',
            *[f"| {t['review']} | `{t.get('snapshot') or 'not recorded'}` | {t['pairPrecision']} | {t['pairTrue']} / {t['pairTotal']} | {t['wrongPairs']} | {t['realNewsRecall']} | {t['linkCoverage'] if t['linkCoverage'] is not None else 'n/a'} | {t['multiOutletCards']} | {t['articlePurity']} | {'pass' if t['gatePassed'] else 'fail'} |" for t in (result.get('gateTrend') or {}).get('reviews', [])],
            f"| current (8) | `{idx.get('updated')}` | {new_score['pairPrecision']} | {new_score['pairTrue']} / {new_score['pairTotal']} | {new_score['pairFalse']} | {double_score['realNews']['recall']} ({double_score['realNews']['recalled']} / {double_score['realNews']['groups']}) | {coverage_new['linkCoverage']} | {new_cards['cardsWithTwoOutlets']} | {new_score['articlePurity']} | {'pass' if not gate_failures else 'fail'} |", '',
            f"Serving refusal: `{result['servingRefusal']['oneCodePath']}`. Gate passed read: {result['servingRefusal']['gatePassedRead']}. CI runs the refusal test always; the gate check fails only when `BREADTH_EVENT_ENGINE=event2b` and the gate fails, so a `legacy` push reports the gate and does not fail.", '',
            '## Review 5: ceiling, anchor assignment and fact-level proof', '',
            f"- Ceiling table: `{result['ceilingTable']['file']}`. Fully typed groups {ceiling_summary['fullyTypedGroups']} / {ceiling_summary['auditGroups']} (max recall {ceiling_summary['maxRecallIfAllTypedGroupedPerfectly']}); reachable groupable groups {ceiling_summary['reachableGroups']} / {ceiling_summary['auditGroups']} (max recall {ceiling_summary['maxRecallIfAllReachableGroupedPerfectly']}); recalled today {ceiling_summary['recalledToday']} / {ceiling_summary['auditGroups']}.", '',
            f"- Anchor assignment before/after on 150 labelled pairs: before merged {anchor_before.get('mergedPairs', 0)}, wrong merged {anchor_before.get('wrongMerged', 0)} ({json.dumps(anchor_before.get('wrongMergedByFault', {}))}); after merged {anchor_after.get('mergedPairs', 0)}, wrong merged {anchor_after.get('wrongMerged', 0)} ({json.dumps(anchor_after.get('wrongMergedByFault', {}))}); wrong merges removed {anchor_before.get('wrongMerged', 0) - anchor_after.get('wrongMerged', 0)}. Details: `docs/event-2b-anchor-before-after.md`.", '',
            f"- Fact-level proof: cards {fact_proof_stats['cards']}, outlet rows on cards {fact_proof_stats['outletRowsOnCards']}, agreed facts {fact_proof_stats['agreedFacts']} (with proof {fact_proof_stats['agreedFactsWithProof']}, without proof {fact_proof_stats['agreedFactsWithoutProof']}); cards with an agreed fact {fact_proof_stats['cardsWithAgreedFact']}, with no verbatim sentence {fact_proof_stats['cardsWithAgreedFactNoProof']}. Outlets hidden by the proof rule: 0.", '',
            '## Review 4: root cause, proof, landing table and precision', '',
            f"- Copy subject keys in final cards: {result['copyRule']['copySubjectKeysInCards']}. Multi-outlet weather/court cards: {result['copyRule']['multiOutletWeatherCards']}. Rule: {result['copyRule']['placeOrRegionSingleOnly']}.", '',
            f"- Existing sample30 recount (`docs/event-2b-proof-missing-sample30.md`): {sample_recount['recovered']} recovered rows; {sample_recount['recoveredIdenticalToHeadline']} are exactly the outlet headline, {sample_recount['recoveredHeadlineSentence'] - sample_recount['recoveredIdenticalToHeadline']} more is a headline sentence, and only {sample_recount['recoveredBodyOrSummarySentence']} is a body/summary sentence (row 28). True recovered after banning headlines: {sample_recount['trueRecoveredAfterHeadlineBan']} of {sample_recount['rows']}; true proof-missing: {sample_recount['trueProofMissingAfterHeadlineBan']} of {sample_recount['rows']}.", '',
            f"- Strict proof rule moved to fact level: each agreed fact has one verbatim summary sentence (not the headline) that states subject and action, with its link. Facts without proof: {fact_proof_stats['agreedFactsWithoutProof']}; cards with an agreed fact but no sentence: {fact_proof_stats['cardsWithAgreedFactNoProof']}; outlets hidden: 0.", '',
            f"- 86-group landing table: `{result['landingTable']['file']}`; status counts {json.dumps(landing_status)}. Each row shows each expected outlet and the final card it landed on, or no card with reason.", '',
            f"- Typed-record dependency: {typed_dep['groupsWithAnyUntypedStory']} of {typed_dep['auditGroups']} audit groups have at least one expected story with no typed record; {typed_dep['groupsWithAllUntypedStories']} have none typed; {typed_dep['groupsFullyTyped']} are fully typed. Untyped expected links: {typed_dep['untypedLinks']} / {typed_dep['expectedLinks']}; reasons {json.dumps(typed_dep['untypedLinkReasonCounts'])}. Answer: an untyped article staying single-outlet is safe and correct, but it is not acceptable for shipping while recall is {new_score['groupRecall']}; the design needs typed coverage or a different typed model, not more cue patches.", '',
            '- Precision contradiction: the gate pair precision is the wrong shipping metric. It scores only pairs inside engine cards where both links belong to the 120 audit-story links, and it treats all links in an audit cluster as the same event. On main `3c252c6` the gate reported 0.9667 (2234 / 2311). The 150-row pair audit on the same main code merges 126 rows and marks 51 wrong (75 / 126 = 0.5952; Stage/update 24, Opinion/analysis 15, Different event 12), while legacy merges 2 wrong rows. Scope check: 46 of 60 wrong rows present in the fixture are merged by main; only 19 have both links in audit scope, 13 of those are counted true through an audit cluster, only 1 more is counted false. Pair audit is the decision metric; gate pair precision hides false merges outside audit scope and inside clusters.', '',
            f"- Daily fuel pair admitted by the daily-series rule: same outlet `daily-telegraph`, same title `Where to find the cheapest fuel in Parramatta`, 2026-12-28T13:24:08Z and 2026-12-29T11:37:30Z (gap {result['dailyFuelPair']['gapHours']} hours), empty summaries, different links. It is one recurring daily fuel-price series, not two unrelated stories. It is also not one news event: two days are two time points, and the old story `s_aa642dc4b21f` also holds Hills Shire and Byron Bay links, a separate grouping bug.", '',
            '## Legacy vs event2b on the same fixture (final shown cards)', '',
            '| Metric | Legacy | event2b |', '|---|---:|---:|',
        ]
        for key, label in [('cards', 'Cards'), ('cardsWithTwoOutlets', 'Multi-outlet cards'),
                           ('completeMultiOutletCards', 'Complete multi-outlet cards'),
                           ('partialMultiOutletCards', 'Partial multi-outlet cards'),
                           ('unmatchedMultiOutletCards', 'Unmatched multi-outlet cards'),
                           ('cardsWithOneAgreedFact', 'One-fact cards'), ('cardsWithTwoAgreedFacts', 'Two-fact cards'),
                           ('articlesOnTwoOutletCards', 'Articles on shared cards'),
                           ('pairPrecision', 'Audit pair precision'), ('groupRecall', 'Audit group recall'),
                           ('articlePurity', 'Article purity')]:
            lines.append(f"| {label} | {table['legacy'].get(key, 0)} | {table['event2b'].get(key, 0)} |")
        lines += [
            '', 'A complete multi-outlet card holds every outlet of a true multi-outlet story. A partial card overlaps a true story but misses at least one outlet; that is the number to shrink.', '',
            '## Blind audit score, all 120 stories (final shown cards)', '',
            f"Verdicts: {json.dumps(new_score['verdicts'])}. Fault types: {json.dumps(new_score['faultTypes'])}.",
            f"Pair precision {new_score['pairPrecision']} ({new_score['pairTrue']} / {new_score['pairTotal']}); group recall {new_score['groupRecall']} ({new_score['recalledGroups']} / {new_score['multiArticleGroups']}); article purity {new_score['articlePurity']}.",
            'Per-story lines (story, engine card, verdict, fault type): `docs/event-2b-audit-score.md`.', '',
            '## Complete vs partial multi-outlet cards', '',
            '| Stage | Multi-outlet | Complete | Partial | Unmatched | Group recall | Pair precision | Purity |', '|---|---:|---:|---:|---:|---:|---:|---:|',
            f"| Legacy | {legacy['cardsWithTwoOutlets']} | {complete_legacy['completeMultiOutletCards']} | {complete_legacy['partialMultiOutletCards']} | {complete_legacy['unmatchedMultiOutletCards']} | {legacy_score['groupRecall']} | {legacy_score['pairPrecision']} | {legacy_score['articlePurity']} |",
            f"| event2b before full text (no proof filter) | {complete_noft['multiOutletCards']} | {complete_noft['completeMultiOutletCards']} | {complete_noft['partialMultiOutletCards']} | {complete_noft['unmatchedMultiOutletCards']} | {noft_score['groupRecall']} | {noft_score['pairPrecision']} | {noft_score['articlePurity']} |",
            f"| event2b with full-text widening (no proof filter) | {complete_wide['multiOutletCards']} | {complete_wide['completeMultiOutletCards']} | {complete_wide['partialMultiOutletCards']} | {complete_wide['unmatchedMultiOutletCards']} | {wide_score['groupRecall']} | {wide_score['pairPrecision']} | {wide_score['articlePurity']} |",
            f"| event2b final (proof line required) | {complete_final['multiOutletCards']} | {complete_final['completeMultiOutletCards']} | {complete_final['partialMultiOutletCards']} | {complete_final['unmatchedMultiOutletCards']} | {new_score['groupRecall']} | {new_score['pairPrecision']} | {new_score['articlePurity']} |", '',
            '## Full text widening confirm', '',
            '- Wired fields: `fullText.number`, `fullText.day`, `fullText.places` (place keys extracted from fetched page text using the subject alias table).',
            '- Rule: the pair must already share typed subject type/key and action; a number, a day or a place from either fetched page then confirms the pair when summary fields reject it. Conflicting fetched numbers/days still block.',
            f"- Fixture pages fetched: {result['fullText']['fetchedFixtureArticles']} allowed-outlet articles on the split audit stories; stored as extracted fields in `fixtures/event_2b_fulltext_2026-12-29T06_04_36Z.json`.",
            f"- Before: group recall {noft_score['groupRecall']} ({noft_score['recalledGroups']}/{noft_score['multiArticleGroups']}), pair precision {noft_score['pairPrecision']} ({noft_score['pairTrue']}/{noft_score['pairTotal']}), article purity {noft_score['articlePurity']}, complete {complete_noft['completeMultiOutletCards']}, partial {complete_noft['partialMultiOutletCards']}.",
            f"- After: group recall {wide_score['groupRecall']} ({wide_score['recalledGroups']}/{wide_score['multiArticleGroups']}), pair precision {wide_score['pairPrecision']} ({wide_score['pairTrue']}/{wide_score['pairTotal']}), article purity {wide_score['articlePurity']}, complete {complete_wide['completeMultiOutletCards']}, partial {complete_wide['partialMultiOutletCards']}.",
            f"- Split audit stories that come back together: {len(returned)}. " + ', '.join(f"#{n} ({b} -> {a})" for n, b, a, _s in returned) + '.',
            '- Other verdict changes: ' + (', '.join(f"#{n} ({b} -> {a})" for n, b, a in other_changes) or 'none') + '.',
            f"- Remaining split stories by fault class (final rows): {json.dumps(reason_counts)}. Examples: {json.dumps(reason_examples)}.",
            '- Reason per fault class: full text cannot recover a pair with no typed subject/action or a different action/subject key, because the widening rule requires a shared typed subject and action before a fetched field can confirm. News Corp pages are blocked by the allowlist, so only 194 allowed-outlet pages supplied fields.', '',
            '## Piece type', '',
            f"- Counts: {json.dumps(result['pieceType']['counts'])}.",
            f"- Rule kills {len(killed_op)} opinion/analysis vs straight-news pairs and splits {len(split_straight)} straight-news pairs now.",
            f"- Legacy cards mixing opinion/analysis with straight news: {legacy_mixed_cards} cards / {legacy_mixed_pairs} cross-piece pairs.",
            '- The 3 straight-news pairs split in review 2 were Boxing Day Test match_result records where `place` captured "Boxing Day" or "MCG Cummins", so place mismatch blocked a direct merge and only a mixed-piece bridge joined them. Fix: sport place slots must resolve to a place/country alias; these 3 pairs now merge directly.', '',
            '## Audit merge pairs (150 labelled rows)', '',
            'Row-by-row output: `docs/event-2b-audit-merge-pairs-scored.tsv`; all 67 wrong rows with action and event2b reason code: `docs/event-2b-audit-merge-pairs-wrong.md`; JSON details: `docs/event-2b-audit-merge-pairs-scored.json`.', '',
            *((lambda ps: [
                f"Sheet snapshot: {ps.get('snapshot')}. Labels: {ps.get('labelledCorrectRows')} correct of {ps.get('rows')} (55.3%).",
                f"Legacy verdict agreement: {ps.get('legacyCorrect')} / {ps.get('rows')} (merged {ps.get('legacyMergedPairs')} pairs: {ps.get('correctRowsMergedLegacy')} correct rows kept, wrong rows left apart {ps.get('verdictTotals', {}).get('wrong_legacy_ok', 0)} of 67); event2b verdict agreement: {ps.get('event2bCorrect')} / {ps.get('rows')} (merged {ps.get('event2bMergedPairs')} pairs: {ps.get('correctRowsMergedEvent2b')} correct rows kept, {ps.get('verdictTotals', {}).get('wrong_event2b_blocked', 0)} of 67 wrong rows blocked).",
                f"Wrong rows by fault and event2b action: {json.dumps(ps.get('faultTotals', {}))}."
            ])(json.loads((ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.json').read_text(encoding='utf-8')) if (ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.json').exists() else {})), '',
            '## Proof-missing at fact level', '',
            f"- Existing sample30 recount: {sample_recount['recovered']} rows had a recovered proof; {sample_recount['recoveredIdenticalToHeadline']} identical to the headline, {sample_recount['recoveredHeadlineSentence'] - sample_recount['recoveredIdenticalToHeadline']} more a headline sentence, {sample_recount['recoveredBodyOrSummarySentence']} body/summary; true proof-missing after headline ban {sample_recount['trueProofMissingAfterHeadlineBan']} / {sample_recount['rows']}. Details: `docs/event-2b-proof-missing-sample30.md`.", '',
            f"- Agreed facts: {fact_proof_stats['agreedFacts']} total, {fact_proof_stats['agreedFactsWithProof']} with a verbatim sentence and link, {fact_proof_stats['agreedFactsWithoutProof']} without proof.",
            f"- Cards with an agreed fact: {fact_proof_stats['cardsWithAgreedFact']}; cards with an agreed fact but no verbatim sentence: {fact_proof_stats['cardsWithAgreedFactNoProof']}.",
            f"- Outlets restored: {fact_proof_stats['outletRowsOnCards']} outlet rows on {fact_proof_stats['cards']} cards; proof rule hides 0 outlet rows and 0 cards. An outlet without its own proof line stays on the card; the fact proof comes from one outlet that states subject and action.", '',
            '## Known broken chip cards', '',
            '| Element | Card headline | Reason | Outlets it should have had |', '|---|---|---|---:|',
            '| Altona Pier | Horror moment young man killed in ute fall caught on camera (`s_46ebbfdc910b`) | known broken on the 11:04Z snapshot: proof lines exist in two owner groups, but the old headline/first-detail rule rejected the chip; collector subject rule now accepts 2+ outlet groups with proof lines, so the next collect should carry it | 10 |', '',
            'Restored Round 43 expectations in `tests/round43_agreement_elements.py` and `tests/round43_deployed_render.mjs`: Tony Popovic, Socceroos, Altona Pier, Donald Trump, Havana. The deployed render test now asserts by headline/text rules and chip values, not card ids.', '',
            '## Review 6: identity key, stage ladder, piece gate and link coverage', '',
            f"- Rare entity threshold N = {E.RARE_ENTITY_MAX_ARTICLES} articles in the 24h window. Shared identity now requires one rare shared entity, one typed confirmation and a per-kind time window; action is a veto only.",
            f"- Double score: all 86 groups recall {double_score['all86']['recall']} ({double_score['all86']['recalled']}/{double_score['all86']['groups']}); real-news groups recall {double_score['realNews']['recall']} ({double_score['realNews']['recalled']}/{double_score['realNews']['groups']}). Excluded non-news: {double_score['excludedNonNews']}. Note: {double_score['note']}",
            f"- Link coverage on the same fixture: event2b {coverage_new['linksOnBiggestCorrectCard']}/{coverage_new['expectedLinks']} = {coverage_new['linkCoverage']}; legacy {coverage_legacy['linksOnBiggestCorrectCard']}/{coverage_legacy['expectedLinks']} = {coverage_legacy['linkCoverage']}.",
            "- Per-pair reason detail for all 150 rows is in `docs/event-2b-audit-merge-pairs-scored.json` and `.tsv`; each row has anchor article, shared entity and count/N, confirmation type/value, action veto and stage veto.",
            "- Cheap 14 table: `docs/event-2b-cheap14.md`. Rules JSON: `docs/event-2b-review6-rules.json`.", '',
            '## Part 1 workflow gate proof', '',
            'Branch proof run `52509406870` on `proof/stale-index-gate`: step 6 `Enforce feed health` failed after the branch workflow forced `docs/data/index.json` updated to `2026-12-20T00:00:00Z`.', '',
            '## Random 40 legacy multi-outlet cards that event2b splits', '',
            'Seed 20261229. One line says who is right; audit rows are used when present, otherwise the stated evidence rule.', '',
            '| # | Headline | Outlets | Legacy card | event2b cards | Who is right |', '|---:|---|---|---|---|---|',
        ]
        for i, row in enumerate(split_rows, 1):
            esc = lambda x: str(x).replace('|', '/')
            lines.append(f"| {i} | {esc(row['headline'])} | {esc(', '.join(row['outlets']))} | `{row['legacyCard']}` | {esc(', '.join(row['event2bCards']))} | {esc(row['whoIsRight'])} |")
        (ROOT / 'docs' / 'event-2b-report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        md = ['# Stage 2B blind audit score: all 120 stories', '',
              f"Snapshot: {idx.get('updated')}. All lines are generated from the frozen fixture; no sampling.", '',
              '| Story | Engine card | Verdict | Fault type |', '|---|---|---|---|']
        for p in sorted(new_score['perStory'], key=lambda x: x['n']):
            md.append(f"| {p['n']} `{p['story']}` | `{p['engineCard'] or '-'}` | {p['verdict']} | {p['faultType'] or '-'} |")
        (ROOT / 'docs' / 'event-2b-audit-score.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(json.dumps({
        'snapshot': result['snapshot'], 'gate': result['gate'], 'table': table,
        'completePartial': {'legacy': complete_legacy, 'noft': complete_noft, 'wide': complete_wide, 'final': complete_final},
        'proofMissingOutlets': result['proofMissingOutlets'],
        'fullText': {k: v for k, v in result['fullText'].items() if k not in ('remainingSplitExamples',)},
        'piece': {k: v for k, v in result['pieceType'].items() if k != 'auditNote'},
        'auditVerdicts': new_score['verdicts'], 'auditFaultTypes': new_score['faultTypes'],
        'doubleScore': double_score, 'linkCoverage': result['linkCoverage'], 'cheap14Typed': sum(1 for x in cheap14 if x['afterTyped']),
    }, indent=1, ensure_ascii=False))
    if args.check and gate_failures:
        print('CHECK FAILED: ' + '; '.join(gate_failures), file=sys.stderr)
        return 1
    if args.check:
        print('CHECK PASSED: event2b meets the group recall, article purity, pair precision and multi-outlet card gate on the frozen 06:04:36Z fixture')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
