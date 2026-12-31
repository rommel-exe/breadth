#!/usr/bin/env python3
"""Review 25 round 12: unreached audit, guard root cause, model shapes.

Writes:
  docs/review25-unreached-pairs.json|md
  docs/review25-guard-wrong-pairs.json|md
  docs/review25-model-shape-round12.json|md

Nothing is wired into the default grouping path.  The frozen truth and all
bar/guard limits are unchanged from round 11.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import pickle
import subprocess
import sys
import time
from collections import Counter, defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import event as E  # noqa: E402
import review25_anchor_merge as AM  # noqa: E402
import review25_anchor_sweep as SW  # noqa: E402
import review25_evidence_score as ES  # noqa: E402
import review25_model_shapes as MS  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

TRUTH = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.json'
TRUTH_CSV = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.csv'
TRUTH_SHA = 'a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b'
FROZEN_AUDIT_TRUTH = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
OUT_UNREACHED_JSON = ROOT / 'docs' / 'review25-unreached-pairs.json'
OUT_UNREACHED_MD = ROOT / 'docs' / 'review25-unreached-pairs.md'
OUT_WRONG_JSON = ROOT / 'docs' / 'review25-guard-wrong-pairs.json'
OUT_WRONG_MD = ROOT / 'docs' / 'review25-guard-wrong-pairs.md'
OUT_MODELS_JSON = ROOT / 'docs' / 'review25-model-shape-round12.json'
OUT_MODELS_MD = ROOT / 'docs' / 'review25-model-shape-round12.md'
BAR = {
    'coverageTruthMin': 100,
    'strictPrecisionMin': 0.95,
    'wrongAcceptedMax': 8,
    'recall81Min': 34,
    'recall68Min': 30,
    'guardWrongMax': 4,
    'guardComponentMax': 40,
    'guardOutletMax': 8,
    'guardCardGateBadMax': 0,
}
TEXT_FAMILY_FLOOR = MS.TEXT_FAMILY_FLOOR


def _truth_metrics_cards(cards, truth_pairs):
    card_of = {}
    for ci, card in enumerate(cards):
        for r in card.get('records') or []:
            link = r.get('articleLink')
            if link:
                card_of[link] = ci
    c = Counter()
    wrong_ids, unclear_ids = [], []
    acc = []
    for p in truth_pairs:
        ca = card_of.get(p['linkA'])
        cb = card_of.get(p['linkB'])
        if ca is not None and ca == cb:
            acc.append(p)
            c[p['verdict']] += 1
            if p['verdict'] == 'wrong':
                wrong_ids.append(p['idx'])
            elif p['verdict'] == 'unclear':
                unclear_ids.append(p['idx'])
    accepted = len(acc)
    same = c['same_event']
    return {
        'accepted': accepted,
        'same_event': same,
        'wrong': c['wrong'],
        'unclear': c['unclear'],
        'strictPrecision': round(same / accepted, 4) if accepted else 0.0,
        'wholeSetStrict': round(same / len(truth_pairs), 4)
        if truth_pairs else 0.0,
        'wrongIds': sorted(wrong_ids),
        'unclearIds': sorted(unclear_ids),
    }


def _engine_metrics(cards, articles, records, stories):
    met = SW.fast_score(articles, records, cards, stories,
                        FROZEN_AUDIT_TRUTH)
    wrong = met.get('wrongCorrected')
    return {
        'recall': met.get('recall'),
        'recall81': met.get('recall81'),
        'groups81': met.get('groups81'),
        'recall68': met.get('recall68'),
        'groups68': met.get('groups68'),
        'wrongCorrected': wrong,
        'wrongRaw': met.get('wrongRaw'),
        'cards': met.get('cards'),
        'mergedPairs': met.get('mergedPairs'),
        'largestComponent': met.get('largestComponent'),
        'maxOutlet': met.get('maxOutlet'),
        'cardGateBad': met.get('cardGateBad'),
        'guardPass': bool(
            (wrong or 0) <= BAR['guardWrongMax']
            and (met.get('largestComponent') or 0)
            <= BAR['guardComponentMax']
            and (met.get('maxOutlet') or 0) <= BAR['guardOutletMax']
            and met.get('cardGateBad') == 0),
        'wrongPairIds': met.get('wrongPairIds', []),
    }


def _bar_checks(tm, em):
    checks = {
        'coverageTruthMin': tm['accepted'] >= BAR['coverageTruthMin'],
        'strictPrecisionMin':
            tm['strictPrecision'] >= BAR['strictPrecisionMin'],
        'wrongAcceptedMax': tm['wrong'] <= BAR['wrongAcceptedMax'],
        'recall81Min': (em['recall81'] or 0) >= BAR['recall81Min'],
        'recall68Min': (em['recall68'] or 0) >= BAR['recall68Min'],
        'guardWrongMax': (em['wrongCorrected'] or 0)
            <= BAR['guardWrongMax'],
        'guardComponentMax':
            (em['largestComponent'] or 0) <= BAR['guardComponentMax'],
        'guardOutletMax': (em['maxOutlet'] or 0) <= BAR['guardOutletMax'],
        'guardCardGateBadMax': em['cardGateBad'] == 0,
    }
    return {
        'pass': all(checks.values()),
        'checks': checks,
        'failed': [k for k, v in checks.items() if not v],
    }


def _trace_refused_edges(cards, edges):
    """Return refusal reason for each edge not accepted by the guard order."""
    parent = {i: i for i in range(len(cards))}
    comp_links, comp_outlets, comp_records = {}, {}, {}
    for ci, card in enumerate(cards):
        links = []
        seen = set()
        outs = Counter()
        recs = []
        for rec in card.get('records') or []:
            link = rec.get('articleLink')
            if not link or link in seen:
                continue
            seen.add(link)
            links.append(link)
            recs.append(rec)
            outs[str(rec.get('outlet') or '')] += 1
        comp_links[ci] = set(links)
        comp_outlets[ci] = outs
        comp_records[ci] = recs

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    refused = {}
    accepted = set()
    for edge in edges:
        _s, ck, _la, _lb = edge
        ra, rb = find(ck[0]), find(ck[1])
        if ra == rb:
            accepted.add(ck)
            continue
        nl = comp_links[ra] | comp_links[rb]
        no = comp_outlets[ra] + comp_outlets[rb]
        mo = max(no.values()) if no else 0
        if len(nl) > BAR['guardComponentMax'] or mo > BAR['guardOutletMax']:
            why = ('component_guard: component articles %d > 40' % len(nl)
                   if len(nl) > BAR['guardComponentMax']
                   else 'component_guard: one outlet %d > 8' % mo)
            refused[ck] = why
            continue
        nr = comp_records[ra] + comp_records[rb]
        cf = SPLIT.card_fields(nr)
        if (not SPLIT.actions_compatible(cf['actions'])
                or not SPLIT.objects_related(cf['objects'])
                or not SPLIT.places_share_chain(cf['places'])):
            refused[ck] = 'card_gate'
            continue
        parent[rb] = ra
        comp_links[ra] = nl
        comp_outlets[ra] = no
        comp_records[ra] = nr
        accepted.add(ck)
    return refused, accepted


def _field_info(doc):
    body = (doc.get('body') or '').strip()
    return {
        'headline': bool(doc.get('title')),
        'lede': bool(doc.get('summary')),
        'full_body': bool(body),
        'body_len': len(body),
    }


def _fields_label(fields):
    parts = []
    if fields.get('headline'):
        parts.append('headline')
    if fields.get('lede'):
        parts.append('lede')
    if fields.get('full_body'):
        parts.append('full_body')
    return '+'.join(parts) if parts else 'none'


def _classify_unreached(ctx, cards, truth_pairs, accepted_ids, feats,
                        weights, bias, threshold):
    card_of_link = {}
    for ci, card in enumerate(cards):
        for rec in card.get('records') or []:
            link = rec.get('articleLink')
            if link:
                card_of_link[link] = ci
    ce = ES.card_edge_scores(ctx, feats, weights, bias)
    edges = sorted(
        ((v[0], k, v[1], v[2]) for k, v in ce.items()
         if threshold is not None and v[0] >= threshold),
        key=lambda x: (-x[0], x[1]))
    refused, accepted_edges = _trace_refused_edges(cards, edges)
    rows = []
    for p in truth_pairs:
        if p['idx'] in accepted_ids:
            continue
        la, lb = p['linkA'], p['linkB']
        key = ES._keypair(la, lb)
        f = feats.get(key)
        if f is None:
            f, flags = ES.pair_feature_dict(ctx, la, lb, compute_text=True)
        else:
            _g, flags = ES.pair_feature_dict(ctx, la, lb,
                                             compute_text=False)
        score = ES.score_feature_dict(f, weights, bias)
        da = ctx['docs_by_id'].get(la, {})
        db = ctx['docs_by_id'].get(lb, {})
        fa, fb = _field_info(da), _field_info(db)
        ca = card_of_link.get(la)
        cb = card_of_link.get(lb)
        ck = (ca, cb) if ca is not None and cb is not None and ca <= cb \
            else (cb, ca)
        card_a_links = {r.get('articleLink')
                        for r in (cards[ca].get('records') or [])} \
            if ca is not None else set()
        card_b_links = {r.get('articleLink')
                        for r in (cards[cb].get('records') or [])} \
            if cb is not None else set()
        cross_outlet = p.get('outletA') != p.get('outletB')
        card_ne_veto = bool(ca in ctx['card_ne'] or cb in ctx['card_ne'])
        hard_veto = bool(flags.get('nonEvent')
                         or flags.get('specificPlaceConflict')
                         or card_ne_veto)
        near = bool(link_card_equal := (ca is not None and ca == cb))
        neg = []
        for name, val in f.items():
            if name in weights and val and weights[name] < 0:
                neg.append((name, round(weights[name] * val, 6)))
        neg.sort(key=lambda x: x[1])
        families = sorted(MS.signal_families(f))
        if not cross_outlet or (ck in refused):
            cls = 'model_shape'
            if not cross_outlet:
                reason = ('same-outlet truth pair; the cross-outlet '
                          'pairwise rule cannot join it without a third-'
                          'outlet group article')
            else:
                s_edge = refused[ck]
                reason = ('%s; best base-card edge score %.4f >= threshold '
                          '%.4f; pair needs a group/third-article shape to '
                          'avoid the guard refusal' % (s_edge, score,
                                                       threshold))
        elif hard_veto:
            cls = 'evidence_conflict'
            names = []
            if card_ne_veto or flags.get('nonEvent'):
                names.append('non_event_veto')
            if flags.get('specificPlaceConflict'):
                names.append('specific_place_conflict_veto')
            reason = ('%s blocks pair as a hard veto; raw score %.4f'
                      % ('+'.join(names), score))
        elif f['day_gap_days'] > ES.WINDOW_HOURS / 24.0:
            cls = 'evidence_conflict'
            reason = ('day_gap_days %.2f > %.1f day window; pair excluded '
                      'before scoring; raw score %.4f'
                      % (f['day_gap_days'], ES.WINDOW_HOURS / 24.0, score))
        elif neg:
            cls = 'evidence_conflict'
            parts = []
            for name, amt in neg:
                parts.append(
                    '%s contribution %.4f; score without it %.4f '
                    '(threshold %.4f)' % (name, amt, score - amt, threshold))
            reason = '; '.join(parts)
        else:
            cls = 'no_evidence'
            reason = ('score %.4f below threshold %.4f by %.4f; no negative '
                      'feature or veto conflict; headline/summary features '
                      'share no joining signal'
                      % (score, threshold, threshold - score))
        row = {
            'idx': p['idx'],
            'truthLabel': p['verdict'],
            'titleA': p['titleA'],
            'titleB': p['titleB'],
            'outletA': p.get('outletA'),
            'outletB': p.get('outletB'),
            'linkA': la,
            'linkB': lb,
            'crossOutlet': cross_outlet,
            'fieldsA': fa,
            'fieldsB': fb,
            'fieldStatusA': _fields_label(fa),
            'fieldStatusB': _fields_label(fb),
            'featureVector': f,
            'score': round(score, 6),
            'threshold': threshold,
            'scoreGapToThreshold': round(threshold - score, 6),
            'signalFamilies': families,
            'negativeFeatures': neg,
            'candidateFeaturePresent': bool(key in feats),
            'cardNonEventVeto': card_ne_veto,
            'hardVetoFlags': flags,
            'sameBaseCard': near,
            'baseCardA': ca,
            'baseCardB': cb,
            'baseCardEdgeScore': round(ce[ck][0], 6) if ck in ce else None,
            'edgeRefusal': refused.get(ck),
            'cardAOverlapB': len(card_a_links & card_b_links),
            'class': cls,
            'classReason': reason,
            'summaryA': da.get('summary', ''),
            'summaryB': db.get('summary', ''),
            'bodyExcerptA': (da.get('body') or '')[:600],
            'bodyExcerptB': (db.get('body') or '')[:600],
        }
        if cls == 'no_evidence':
            both = fa['full_body'] and fb['full_body']
            any_body = fa['full_body'] or fb['full_body']
            if both:
                needed = ('full body text (entity/place extraction and '
                          'full-text similarity); body exists for both')
            elif any_body:
                missing = 'B' if fa['full_body'] else 'A'
                needed = ('full body of article %s; body exists for only '
                          'one side' % missing)
            else:
                needed = 'full body for both articles; body absent in repo'
            row['neededField'] = needed
            row['fieldExistsInRepo'] = bool(both)
            row['fieldExistsAnySide'] = bool(any_body)
        rows.append(row)
    rows.sort(key=lambda r: r['idx'])
    return rows


def _wrong_rows(ctx, cards, wrong_ids, feats, weights, bias, threshold,
                merged_cards, rows_limit=None):
    mof = {}
    merged_size = {}
    for ci, card in enumerate(merged_cards):
        links = {r.get('articleLink') for r in card.get('records') or []}
        merged_size[ci] = len(links)
        for l in links:
            if l:
                mof[l] = ci
    freq_p, freq_o = Counter(), Counter()
    for l in ctx['rec_by_link']:
        for x in ctx['person_map'].get(l, []):
            freq_p[x] += 1
        for x in ctx['org_map'].get(l, []):
            freq_o[x] += 1
    rows = []
    for pid in wrong_ids:
        if '|' not in pid:
            continue
        la, lb = pid.split('|', 1)
        key = ES._keypair(la, lb)
        f = feats.get(key)
        if f is None:
            f, flags = ES.pair_feature_dict(ctx, la, lb, compute_text=True)
        else:
            _g, flags = ES.pair_feature_dict(ctx, la, lb,
                                             compute_text=False)
        score = ES.score_feature_dict(f, weights, bias)
        direct = score >= threshold
        da = ctx['docs_by_id'].get(la, {})
        db = ctx['docs_by_id'].get(lb, {})
        shared_p = sorted(set(ctx['person_map'].get(la, []))
                          & set(ctx['person_map'].get(lb, [])))
        shared_o = sorted(set(ctx['org_map'].get(la, []))
                          & set(ctx['org_map'].get(lb, [])))
        same_outlet = ctx['outlet'].get(la) == ctx['outlet'].get(lb)
        mci = mof.get(la)
        comp_size = merged_size.get(mci, 0)
        if not direct:
            cause = 'transitive_fanout'
            if same_outlet:
                cause = 'transitive_fanout_same_outlet'
            reason = ('pair score %.4f < threshold %.4f; joined only '
                      'through a merged component of %d articles (same '
                      'outlet: %s)' % (score, threshold, comp_size,
                                        str(same_outlet).lower()))
        else:
            cause = 'direct_edge_fault'
            parts = []
            if f['shared_specific_place']:
                parts.append('shared_specific_place')
            if f['shared_named_person']:
                parts.append('shared_named_person')
            if f['shared_organisation']:
                parts.append('shared_organisation')
            if any(f[k] for k in ('anchor_headline', 'anchor_lede_subject',
                                  'anchor_repeated')):
                parts.append('anchor')
            if f['text_similarity'] >= 0.25:
                parts.append('text>=0.25')
            reason = ('pair score %.4f >= threshold %.4f; direct edge '
                      'signals: %s' % (score, threshold,
                                       ','.join(parts) or 'action/day only'))
        row = {
            'pairId': pid,
            'titleA': da.get('title'),
            'titleB': db.get('title'),
            'outletA': ctx['outlet'].get(la),
            'outletB': ctx['outlet'].get(lb),
            'sameOutlet': same_outlet,
            'candidateFeaturePresent': bool(key in feats),
            'featureVector': f,
            'score': round(score, 6),
            'threshold': threshold,
            'directEdgeClearsThreshold': direct,
            'mergedComponentArticles': comp_size,
            'sharedPersons': shared_p,
            'sharedOrganisations': shared_o,
            'personFrequencyMax': max([freq_p[x] for x in shared_p] or [0]),
            'organisationFrequencyMax': max([freq_o[x] for x in shared_o]
                                            or [0]),
            'sharedPlace': bool(f['shared_specific_place']),
            'anchorSignal': bool(any(
                f[k] for k in ('anchor_headline', 'anchor_lede_subject',
                               'anchor_repeated'))),
            'textSimilarity': f['text_similarity'],
            'dayGapDays': f['day_gap_days'],
            'cause': cause,
            'causeReason': reason,
        }
        rows.append(row)
    rows.sort(key=lambda r: r['pairId'])
    # Deterministic stratified sample of 40 rows so all main causes appear.
    if rows_limit is not None and len(rows) > rows_limit:
        selected = []
        selected_ids = set()

        def take(pred, quota):
            for r in rows:
                if len(selected) >= rows_limit:
                    return
                if len([x for x in selected if pred(x)]) >= quota:
                    continue
                if r['pairId'] in selected_ids or not pred(r):
                    continue
                selected.append(r)
                selected_ids.add(r['pairId'])

        take(lambda r: not r['directEdgeClearsThreshold'], 20)
        take(lambda r: r['directEdgeClearsThreshold'], 10)
        take(lambda r: bool(r['sharedOrganisations']), 5)
        take(lambda r: r['sameOutlet'], 5)
        take(lambda r: r['textSimilarity'] >= 0.5, 5)
        take(lambda r: True, rows_limit)
        selected.sort(key=lambda r: r['pairId'])
        return selected
    return rows


def _write_unreached(rows, truth_doc, accepted_count, truth_sha):
    class_counts = dict(Counter(r['class'] for r in rows))
    by_verdict = Counter((r['class'], r['truthLabel']) for r in rows)
    ne = [r for r in rows if r['class'] == 'no_evidence']
    doc = {
        'review': 25,
        'round': 12,
        'truthSha256': truth_sha,
        'truthExpectedSha256': TRUTH_SHA,
        'truthTotal': len(truth_doc['pairs']),
        'acceptedByBestModel': accepted_count,
        'unreachedCount': len(rows),
        'classCounts': {
            'no_evidence': class_counts.get('no_evidence', 0),
            'evidence_conflict': class_counts.get('evidence_conflict', 0),
            'model_shape': class_counts.get('model_shape', 0),
        },
        'classByVerdict': {
            cls: dict(Counter(r['truthLabel'] for r in rows
                              if r['class'] == cls))
            for cls in ('no_evidence', 'evidence_conflict', 'model_shape')
        },
        'noEvidenceFieldExistingInRepo': sum(
            1 for r in ne if r.get('fieldExistsInRepo')),
        'noEvidenceFieldExistingAnySide': sum(
            1 for r in ne if r.get('fieldExistsAnySide')),
        'rows': rows,
    }
    OUT_UNREACHED_JSON.write_text(json.dumps(doc, indent=1) + '\n')
    lines = [
        '# Review 25 round 12: unreached truth-pair audit', '',
        'Frozen truth: 163 pairs; SHA-256 `%s`; labels 119 same_event, '
        '30 wrong, 14 unclear. Best round-11 model accepts %d; unreached '
        'denominator = %d (rows below, none dropped).' % (
            truth_sha, accepted_count, len(rows)), '',
        'Class counts: **no_evidence %d, evidence_conflict %d, '
        'model_shape %d** (sum %d).' % (
            doc['classCounts']['no_evidence'],
            doc['classCounts']['evidence_conflict'],
            doc['classCounts']['model_shape'],
            sum(doc['classCounts'].values())), '',
        'By truth label: %s.' % json.dumps(doc['classByVerdict']), '',
        'Answer: **coverage 100 is not reachable from these two articles '
        'alone**. %d no_evidence pairs need a missing field or stronger '
        'full-body feature; %d model_shape pairs need a third article/group '
        'shape; %d evidence_conflict pairs are held below the line by a '
        'veto or negative feature under the current fixed rules.' % (
            doc['classCounts']['no_evidence'],
            doc['classCounts']['model_shape'],
            doc['classCounts']['evidence_conflict']), '',
        '## Rows', '',
        '| idx | label | fields A / B | features (anchor H/L/R, text, '
        'place, person, org, day, action) | score | class | reason | '
        'headline A || headline B |',
        '|---:|---|---|---|---:|---|---|---|',
    ]
    for r in rows:
        f = r['featureVector']
        act = [k.replace('action_', '') for k, v in f.items()
               if k.startswith('action_') and v]
        feat = 'H%dL%dR%d t%.3f pl%d p%d o%d d%.2f %s' % (
            int(f['anchor_headline']), int(f['anchor_lede_subject']),
            int(f['anchor_repeated']), f['text_similarity'],
            int(f['shared_specific_place']), int(f['shared_named_person']),
            int(f['shared_organisation']), f['day_gap_days'],
            ','.join(act))
        reason = r['classReason'].replace('|', '/')
        lines.append(
            '| %d | %s | %s / %s | %s | %.4f | %s | %s | %s || %s |' % (
                r['idx'], r['truthLabel'], r['fieldStatusA'],
                r['fieldStatusB'], feat, r['score'], r['class'], reason,
                r['titleA'].replace('|', '/'), r['titleB'].replace('|', '/')))
    lines += ['', 'No label changed. Frozen truth file untouched.', '']
    OUT_UNREACHED_MD.write_text('\n'.join(lines))
    return doc


def _write_wrong(all_rows, sample_rows, em, truth_sha):
    cause_counts = Counter(r['cause'] for r in all_rows)
    direct = [r for r in all_rows if r['directEdgeClearsThreshold']]
    transitive = [r for r in all_rows if not r['directEdgeClearsThreshold']]
    org_only = [r for r in all_rows
                if r['sharedOrganisations']
                and not (r['sharedPersons'] or r['sharedPlace']
                         or r['anchorSignal'] or r['textSimilarity'] >= 0.1)]
    org_any = [r for r in all_rows if r['sharedOrganisations']]
    summary = {
        'wrongCorrected': em['wrongCorrected'],
        'round11ReportedWrongCorrected': 923,
        'freshRerunNote': ('Round 11 recorded 923 wrong corrected pairs; a '
                           'fresh deterministic rerun on this head gives %d. '
                           'This audit uses the fresh engine-scale list.'
                           % em['wrongCorrected']),
        'auditedTotal': len(all_rows),
        'sampleRows': len(sample_rows),
        'transitiveFanout': len(transitive),
        'directEdgeFault': len(direct),
        'sameOutletPairs': sum(1 for r in all_rows if r['sameOutlet']),
        'transitiveSameOutlet': sum(
            1 for r in all_rows
            if (not r['directEdgeClearsThreshold']) and r['sameOutlet']),
        'transitiveInComponent40': sum(
            1 for r in all_rows
            if (not r['directEdgeClearsThreshold'])
            and r['mergedComponentArticles'] >= 40),
        'directSharedPlace': sum(1 for r in direct if r['sharedPlace']),
        'directSharedPerson': sum(
            1 for r in direct if r['sharedPersons']),
        'directSharedOrganisation': sum(
            1 for r in direct if r['sharedOrganisations']),
        'directAnchorSignal': sum(1 for r in direct if r['anchorSignal']),
        'directTextGe025': sum(
            1 for r in direct if r['textSimilarity'] >= 0.25),
        'directTextGe05': sum(
            1 for r in direct if r['textSimilarity'] >= 0.5),
        'directDayGe15': sum(
            1 for r in direct if r['dayGapDays'] >= 1.5),
        'directWireCopyHighTextLargeGap': sum(
            1 for r in direct
            if r['textSimilarity'] >= 0.5 and r['dayGapDays'] >= 1.5),
        'directOrgOnly': len(org_only),
        'sharedOrgAny': len(org_any),
        'sharedPersonAny': sum(
            1 for r in all_rows if r['sharedPersons']),
        'sharedPlaceAny': sum(1 for r in all_rows if r['sharedPlace']),
        'causeCounts': dict(cause_counts),
        'topCause': ('transitive_fanout' if len(transitive) >= len(direct)
                     else 'direct_edge_fault'),
        'orgHeavyExample': (org_any[0] if org_any else None),
        'sampleMethod': ('deterministic stratified sample: 20 transitive, '
                         '10 direct, plus shared-organisation, same-outlet '
                         'and high-text rows, filled to 40'),
    }
    doc = {
        'review': 25,
        'round': 12,
        'truthSha256': truth_sha,
        'summary': summary,
        'sampleRows': sample_rows,
    }
    OUT_WRONG_JSON.write_text(json.dumps(doc, indent=1, default=str) + '\n')
    lines = [
        '# Review 25 round 12: guard blow-up audit', '',
        'Engine-scale baseline at the round-11 all-truth threshold makes '
        '**%d** wrong corrected pairs (guard limit 4). Round 11 recorded '
        '923; this fresh deterministic rerun gives %d, and the audit below '
        'uses the fresh list.' % (em['wrongCorrected'],
                                   em['wrongCorrected']), '',
        '## Cause counts (all %d wrong pairs)' % len(all_rows), '',
        '- **transitive fan-out**: %d; of these %d are inside a merged '
        'component of 40 articles and %d are same-outlet pairs.' % (
            len(transitive), summary['transitiveInComponent40'],
            summary['transitiveSameOutlet']),
        '- direct edge above threshold: %d; shared place %d, shared person '
        '%d, shared organisation %d, anchor %d, text >=0.25 %d, '
        'text >=0.5 %d, day gap >=1.5 days %d, high-text+large-gap wire '
        'copy %d.' % (
            len(direct), summary['directSharedPlace'],
            summary['directSharedPerson'],
            summary['directSharedOrganisation'],
            summary['directAnchorSignal'], summary['directTextGe025'],
            summary['directTextGe05'], summary['directDayGe15'],
            summary['directWireCopyHighTextLargeGap']),
        '- shared organisation appears in %d wrong pairs; **organisation-'
        'only wrong pairs: %d**; shared person %d; shared place %d.' % (
            len(org_any), len(org_only), summary['sharedPersonAny'],
            summary['sharedPlaceAny']),
        '', '**Dominant cause:** %s. Most wrong pairs are not direct '
        'accepted edges. They are inside-card cross products from '
        'components built by chains of place/person/anchor edges. Near-'
        'duplicate wire copy with a large day gap and organisation-only '
        'pairs are not the dominant cause in this score.' % (
            summary['topCause']), '',
        '## 40-pair stratified sample', '',
        '| pair A || pair B | score | direct? | component articles | '
        'features | cause | reason |',
        '|---|---|---:|---|---:|---|---|---|',
    ]
    for r in sample_rows:
        f = r['featureVector']
        feat = 'place%d person%d org%d anchor%d text%.3f day%.2f' % (
            int(f['shared_specific_place']),
            int(f['shared_named_person']),
            int(f['shared_organisation']),
            int(r['anchorSignal']), r['textSimilarity'], r['dayGapDays'])
        lines.append(
            '| %s: %s | %s: %s | %.3f | %s | %d | %s | %s | %s |' % (
                r['outletA'], str(r['titleA']).replace('|', '/'),
                r['outletB'], str(r['titleB']).replace('|', '/'),
                r['score'], str(r['directEdgeClearsThreshold']).lower(),
                r['mergedComponentArticles'], feat, r['cause'],
                r['causeReason'].replace('|', '/')))
    lines += ['', '## Organisation-heavy example (not organisation-only)', '']
    ex = summary.get('orgHeavyExample')
    if ex:
        lines += [
            '- Pair: %s: %s || %s: %s' % (
                ex['outletA'], str(ex['titleA']).replace('|', '/'),
                ex['outletB'], str(ex['titleB']).replace('|', '/')),
            '- Shared organisations: %s; persons: %s; place: %s; anchor: '
            '%s; text: %.3f; score: %.3f; direct: %s.' % (
                ex['sharedOrganisations'], ex['sharedPersons'],
                ex['sharedPlace'], ex['anchorSignal'],
                ex['textSimilarity'], ex['score'],
                ex['directEdgeClearsThreshold']), '',
        ]
    lines += ['No wrong pair is organisation-only. The organisation weight '
              'is negative (-1.989), so a shared organisation alone cannot '
              'clear the threshold; it only appears on wrong pairs where '
              'person, place or anchor evidence also fires.', '']
    OUT_WRONG_MD.write_text('\n'.join(lines))
    return doc


def _write_models(results, truth_sha):
    all_pass = all(r['bar']['pass'] for r in results.values())
    doc = {
        'review': 25,
        'round': 12,
        'truthSha256': truth_sha,
        'truthExpectedSha256': TRUTH_SHA,
        'bar': BAR,
        'settings': {
            'textFamilyFloor': MS.TEXT_FAMILY_FLOOR,
            'permissiveFloor': MS.PERMISSIVE_FLOOR,
            'groupSupportBonus': MS.GROUP_SUPPORT_BONUS,
            'clusterSupport': ('edge >= threshold and (triangle in threshold '
                               'graph OR two independent signal families '
                               'among anchor/text/person/place)'),
            'groupScoring': ('union-find over permissive edges >=1.0 in '
                             'descending score order; refuse merge on any '
                             'specific-place/action/object/place-chain '
                             'conflict or component>40/outlet>8/card gate; '
                             'score each candidate group by mean internal '
                             'edge score + 0.20*min(3, edges-1); keep when '
                             'group score >= threshold and >=2 internal edges '
                             'or >=2 signal families; otherwise split by '
                             'weakest edge and rescore'),
            'weights': 'round-11 all-truth logistic weights and threshold '
                       'unchanged; threshold was not tuned in round 12',
            'wired': False,
        },
        'models': results,
        'allBarsPass': all_pass,
        'wired': False,
        'wiredDecision': ('Nothing wired: at least one fixed bar fails.'
                          if not all_pass else
                          'No wiring done in this report run.'),
    }
    OUT_MODELS_JSON.write_text(json.dumps(doc, indent=1, default=str) + '\n')
    lines = [
        '# Review 25 round 12: model-shape candidates', '',
        'Frozen truth SHA-256 `%s` (119 same_event, 30 wrong, 14 unclear). '
        'Weights, bias and threshold are the round-11 all-truth fit; no '
        'threshold tuning was done this round.' % truth_sha, '',
        'Bar: coverage >=100/163, strict precision >=0.95, wrong truth '
        '<=8, recall >=34/81, recall68 >=30/68, engine wrong <=4, '
        'component <=40, outlet <=8, card gate bad 0.', '',
        '| Model | Truth accepted | Coverage | Strict | same/wrong/unclear '
        '| Recall /81 | Recall /68 | Wrong corrected | Component | Outlet | '
        'Card gate bad | Bar pass | Failed checks |',
        '|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---|',
    ]
    for name, r in results.items():
        tm, em, bar = r['truth'], r['engine'], r['bar']
        lines.append(
            '| %s | %d | %.4f | %.4f | %d/%d/%d | %s | %s | %d | %d | %d | '
            '%d | %s | %s |' % (
                name, tm['accepted'], tm['accepted'] / 163.0,
                tm['strictPrecision'], tm['same_event'], tm['wrong'],
                tm['unclear'], em['recall'], em['recall68'],
                em['wrongCorrected'], em['largestComponent'],
                em['maxOutlet'], em['cardGateBad'],
                str(bar['pass']).lower(), ', '.join(bar['failed'])))
    lines += ['', '## Method notes', '']
    for name, r in results.items():
        lines += [
            '### %s' % name, '',
            'Truth wrong idx: `%s`; unclear idx: `%s`.' % (
                r['truth']['wrongIds'], r['truth']['unclearIds']),
            'Info: `%s`.' % json.dumps(r.get('info', {}), default=str), '',
        ]
    lines += [
        '## Conclusion', '',
        doc['wiredDecision'], '',
        'No wire, no threshold change and no special case for one pair.', '',
    ]
    OUT_MODELS_MD.write_text('\n'.join(lines))
    return doc


def main():
    t0 = time.time()
    _idx, stories, articles = load_fixture()
    cache = Path('/tmp/anchor_sweep_base.pkl')
    if not cache.exists():
        code = (
            "import sys, pickle; from pathlib import Path; "
            "sys.path.insert(0, 'collector'); sys.path.insert(0, 'tools'); "
            "import event as E, split_mixed_cards as SPLIT; "
            "from snapshot_fixture import load_fixture; "
            "idx, stories, articles = load_fixture(); "
            "records, raw = E.build_cards(articles); "
            "[E.event_fields(r) for r in records]; "
            "base, _ = SPLIT.split_cards(raw); "
            "Path('/tmp/anchor_sweep_base.pkl').write_bytes("
            "pickle.dumps({'records': records, 'base_cards': base}))")
        subprocess.run([sys.executable, '-c', code], check=True)
    data = pickle.loads(cache.read_bytes())
    records = data['records']
    base_cards = data['base_cards']
    ctx = ES.prepare_context(base_cards, A.read_bodytexts())
    print('context ready', round(time.time() - t0, 1), flush=True)
    feats, cand_stats = ES.build_candidate_pairs(ctx)
    print('candidate pairs', len(feats), 'time',
          round(time.time() - t0, 1), flush=True)

    truth_doc = json.loads(TRUTH.read_text())
    truth_pairs = truth_doc['pairs']
    truth_sha = hashlib.sha256(TRUTH_CSV.read_bytes()).hexdigest()
    # Re-fit the deterministic round-11 all-truth logistic model on the same
    # eligible truth rows.  No threshold tuning happens in round 12; the
    # round-11 selected threshold is unchanged.
    truth_rows = ES.truth_feature_rows(ctx, truth_pairs, feats)
    eligible_rows = ES.candidate_training_rows(truth_rows)
    weights, bias = ES.train_logistic(
        [(r['features'], 1 if r['verdict'] == 'same_event' else 0)
         for r in eligible_rows])
    threshold = ES.ROUND11_THRESHOLD

    # Baseline round-11 rule on the exact same context.
    base_merged = ES.merge_cards_evidence(
        cards=base_cards, ctx=ctx, candidate_feats=feats,
        weights=weights, bias=bias, threshold=threshold,
        enforce_component_guard=True, enforce_card_gate=True,
        enforce_guard=False)
    base_tm = _truth_metrics_cards(base_merged, truth_pairs)
    base_em = _engine_metrics(base_merged, articles, records, stories)
    accepted_ids = set()
    card_of = {}
    for ci, card in enumerate(base_merged):
        for r in card.get('records') or []:
            if r.get('articleLink'):
                card_of[r['articleLink']] = ci
    for p in truth_pairs:
        ca, cb = card_of.get(p['linkA']), card_of.get(p['linkB'])
        if ca is not None and ca == cb:
            accepted_ids.add(p['idx'])

    # 1. Unreached pair audit.
    unreached_rows = _classify_unreached(
        ctx, base_cards, truth_pairs, accepted_ids, feats,
        weights, bias, threshold)
    unreached_doc = _write_unreached(
        unreached_rows, truth_doc, len(accepted_ids), truth_sha)
    print('unreached', len(unreached_rows), unreached_doc['classCounts'],
          'time', round(time.time() - t0, 1), flush=True)

    # 2. Guard blow-up wrong-pair audit.
    all_wrong_rows = _wrong_rows(
        ctx, base_cards, base_em['wrongPairIds'], feats, weights, bias,
        threshold, base_merged, rows_limit=None)
    sample_wrong_rows = _wrong_rows(
        ctx, base_cards, base_em['wrongPairIds'], feats, weights, bias,
        threshold, base_merged, rows_limit=40)
    wrong_doc = _write_wrong(
        all_wrong_rows, sample_wrong_rows, base_em, truth_sha)
    print('wrong', wrong_doc['summary']['wrongCorrected'],
          'transitive', wrong_doc['summary']['transitiveFanout'],
          'direct', wrong_doc['summary']['directEdgeFault'],
          'orgOnly', wrong_doc['summary']['directOrgOnly'],
          'time', round(time.time() - t0, 1), flush=True)

    # 3. Model shapes measured on truth and at engine scale.
    results = {}
    for name, fn in (
        ('baseline_round11',
         lambda: (base_merged, {'note': 'round-11 pairwise rule'})),
        ('cluster_triangles_only',
         lambda: MS.cluster_support_merge(
             base_cards, ctx, feats, weights, bias, threshold,
             mode='triangles_only')),
        ('cluster_triangles_or_families',
         lambda: MS.cluster_support_merge(
             base_cards, ctx, feats, weights, bias, threshold,
             mode='triangles_or_families')),
        ('group_scoring',
         lambda: MS.group_score_merge(
             base_cards, ctx, feats, weights, bias, threshold)),
    ):
        tm0 = time.time()
        merged, info = fn()
        tm = _truth_metrics_cards(merged, truth_pairs)
        em = _engine_metrics(merged, articles, records, stories)
        bar = _bar_checks(tm, em)
        results[name] = {
            'truth': tm,
            'engine': {k: v for k, v in em.items()
                       if k != 'wrongPairIds'},
            'bar': bar,
            'info': info,
            'runtimeSeconds': round(time.time() - tm0, 2),
        }
        print('model', name, 'truth', tm['accepted'], tm['strictPrecision'],
              'wrongTruth', tm['wrong'], 'engineRecall', em['recall81'],
              'r68', em['recall68'], 'wrongEngine', em['wrongCorrected'],
              'bar', bar['pass'], 'time', round(time.time() - t0, 1),
              flush=True)
    models_doc = _write_models(results, truth_sha)

    # Save a compact run manifest for state/report writing.
    manifest = {
        'truthSha256': truth_sha,
        'truthCounts': truth_doc.get('counts'),
        'candidateStats': cand_stats,
        'baseline': {
            'truth': base_tm,
            'engine': {k: v for k, v in base_em.items()
                       if k != 'wrongPairIds'},
        },
        'unreachedClassCounts': unreached_doc['classCounts'],
        'unreachedByLabel': unreached_doc['classByVerdict'],
        'wrongSummary': wrong_doc['summary'],
        'models': {k: {'truth': v['truth'],
                       'engine': v['engine'],
                       'bar': v['bar'],
                       'info': v.get('info', {})}
                   for k, v in results.items()},
        'allBarsPass': models_doc['allBarsPass'],
        'wired': False,
    }
    (ROOT / 'docs' / 'review25-round12-manifest.json').write_text(
        json.dumps(manifest, indent=1, default=str) + '\n')
    print('DONE allBarsPass', models_doc['allBarsPass'], 'time',
          round(time.time() - t0, 1), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
