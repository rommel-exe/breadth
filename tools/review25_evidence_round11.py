#!/usr/bin/env python3
"""Review 25 round 11: one evidence score, parity training and honest bar.

Builds pair features for all cross-outlet candidate pairs, trains a logistic
weight vector on one parity half, scores the other half and the whole truth
set, and measures the real engine guard/recall with fast_score.  Writes
docs/review25-evidence-round11.json|md.  No default rule is wired here.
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
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import event as E  # noqa: E402
import review25_anchor_sweep as SW  # noqa: E402
import review25_evidence_score as ES  # noqa: E402
import split_mixed_cards as SPLIT  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

OUT_JSON = ROOT / 'docs' / 'review25-evidence-round11.json'
OUT_MD = ROOT / 'docs' / 'review25-evidence-round11.md'
TRUTH = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.json'
FROZEN_AUDIT_TRUTH = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
TRUTH_SHA = 'a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b'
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
HALF_COVERAGE_MIN = 50
HALF_WRONG_MAX = 4


def _truth_metrics_cards(cards, truth_pairs, subset=None):
    card_of = {}
    for ci, card in enumerate(cards):
        for r in card.get('records') or []:
            link = r.get('articleLink')
            if link and link in card_of:
                continue
            if link:
                card_of[link] = ci
    acc = []
    for p in truth_pairs:
        if subset is not None and p['idx'] % 2 != subset:
            continue
        ca = card_of.get(p['linkA'])
        cb = card_of.get(p['linkB'])
        if ca is not None and ca == cb:
            acc.append(p)
    c = Counter(p['verdict'] for p in acc)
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
        'wrongIds': sorted(p['idx'] for p in acc
                           if p['verdict'] == 'wrong'),
        'unclearIds': sorted(p['idx'] for p in acc
                             if p['verdict'] == 'unclear'),
    }


def _engine_metrics(cards, articles, records, stories):
    met = SW.fast_score(articles, records, cards, stories,
                        FROZEN_AUDIT_TRUTH)
    largest, max_out = ES.AM._largest_and_outlet(cards)
    gate_bad = ES.AM._card_gate_bad(cards)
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
        'largestComponent': largest,
        'maxOutlet': max_out,
        'cardGateBad': gate_bad,
        'guardPass': bool(
            (wrong or 0) <= BAR['guardWrongMax']
            and largest <= BAR['guardComponentMax']
            and max_out <= BAR['guardOutletMax']
            and gate_bad == 0),
    }


def _bar_checks(tm, em, half=False):
    if half:
        checks = {
            'coverageTruthMin': tm['accepted'] >= HALF_COVERAGE_MIN,
            'strictPrecisionMin':
                tm['strictPrecision'] >= BAR['strictPrecisionMin'],
            'wrongAcceptedMax': tm['wrong'] <= HALF_WRONG_MAX,
            'guardWrongMax': em['guardPass'] and
                (em['wrongCorrected'] or 0) <= BAR['guardWrongMax'],
            'guardComponentMax':
                em['largestComponent'] <= BAR['guardComponentMax'],
            'guardOutletMax': em['maxOutlet'] <= BAR['guardOutletMax'],
            'guardCardGateBadMax': em['cardGateBad'] == 0,
        }
    else:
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
                em['largestComponent'] <= BAR['guardComponentMax'],
            'guardOutletMax': em['maxOutlet'] <= BAR['guardOutletMax'],
            'guardCardGateBadMax': em['cardGateBad'] == 0,
        }
    return {
        'pass': all(checks.values()),
        'checks': checks,
        'failed': [k for k, v in checks.items() if not v],
    }


def _edge_sweep(ctx, ce, truth_pairs):
    """Sweep thresholds with the same edge guard used by the merge rule.

    Returns best strict>=0.95 metric row and threshold for whole set and
    each parity half, plus the best row without the strict filter.
    """
    card_of = ctx['link_card']
    edges = sorted(
        ((v[0], k, v[1], v[2]) for k, v in ce.items()),
        key=lambda x: (-x[0], x[1]))
    base_cards = ctx['cards']
    parent = list(range(len(base_cards)))
    comp_links = []
    comp_outlets = []
    comp_records = []
    for card in base_cards:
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
        comp_links.append(set(links))
        comp_outlets.append(outs)
        comp_records.append(recs)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    joined = set()
    counts = {'whole': Counter(), 0: Counter(), 1: Counter()}
    best = {'whole': None, 0: None, 1: None}
    best_unfiltered = {'whole': None, 0: None, 1: None}
    accepted_count = 0
    i = 0
    while i < len(edges):
        scv = edges[i][0]
        while i < len(edges) and edges[i][0] == scv:
            _s, ck, _la, _lb = edges[i]
            i += 1
            ra, rb = find(ck[0]), find(ck[1])
            if ra == rb:
                continue
            nl = comp_links[ra] | comp_links[rb]
            no = comp_outlets[ra] + comp_outlets[rb]
            mo = max(no.values()) if no else 0
            if len(nl) > BAR['guardComponentMax'] or mo > BAR['guardOutletMax']:
                continue
            nr = comp_records[ra] + comp_records[rb]
            cf = SPLIT.card_fields(nr)
            if (not SPLIT.actions_compatible(cf['actions'])
                    or not SPLIT.objects_related(cf['objects'])
                    or not SPLIT.places_share_chain(cf['places'])):
                continue
            parent[rb] = ra
            comp_links[ra] = nl
            comp_outlets[ra] = no
            comp_records[ra] = nr
            accepted_count += 1
        if accepted_count:
            for p in truth_pairs:
                idx = p['idx']
                if idx in joined:
                    continue
                ca = card_of.get(p['linkA'])
                cb = card_of.get(p['linkB'])
                if ca is None or cb is None:
                    continue
                if find(ca) == find(cb):
                    joined.add(idx)
                    counts['whole'][p['verdict']] += 1
                    counts[idx % 2][p['verdict']] += 1

        def met(counter):
            acc = sum(counter.values())
            same = counter['same_event']
            return (acc, same, counter['wrong'], counter['unclear'],
                    round(same / acc, 4) if acc else 0.0)

        for key, counter in (('whole', counts['whole']),
                             (0, counts[0]), (1, counts[1])):
            m = met(counter)
            if not m[0]:
                continue
            row = {'accepted': m[0], 'same_event': m[1],
                   'wrong': m[2], 'unclear': m[3],
                   'strictPrecision': m[4], 'threshold': scv}
            if m[4] >= BAR['strictPrecisionMin']:
                old = best[key]
                if (old is None
                        or (row['accepted'], row['same_event'],
                            row['strictPrecision'])
                        > (old['accepted'], old['same_event'],
                           old['strictPrecision'])):
                    best[key] = row
            old = best_unfiltered[key]
            # Prefer high coverage, then high strict precision.
            if (old is None
                    or (row['accepted'], row['strictPrecision'])
                    > (old['accepted'], old['strictPrecision'])):
                best_unfiltered[key] = row
        if scv < 0.5:
            break
    return best, best_unfiltered, accepted_count


def _feature_contributions(rows, weights, bias):
    """Per-feature weight, active count and mean score contribution."""
    same = [r for r in rows if r['verdict'] == 'same_event']
    non = [r for r in rows if r['verdict'] != 'same_event']
    out = {
        'intercept': {
            'weight': round(bias, 6),
            'meanContributionSameEvent': round(bias, 6),
            'meanContributionWrongUnclear': round(bias, 6),
        },
        'features': [],
    }
    for name in ES.FEATURE_NAMES:
        w = float(weights.get(name, 0.0))
        vals_same = [float(r['features'].get(name, 0.0)) for r in same]
        vals_non = [float(r['features'].get(name, 0.0)) for r in non]
        mean_s = sum(vals_same) / len(vals_same) if vals_same else 0.0
        mean_n = sum(vals_non) / len(vals_non) if vals_non else 0.0
        out['features'].append({
            'feature': name,
            'weight': round(w, 6),
            'activeSameEvent': sum(1 for v in vals_same if v != 0),
            'activeWrongUnclear': sum(1 for v in vals_non if v != 0),
            'meanValueSameEvent': round(mean_s, 5),
            'meanValueWrongUnclear': round(mean_n, 5),
            'meanContributionSameEvent': round(w * mean_s, 5),
            'meanContributionWrongUnclear': round(w * mean_n, 5),
            'contributionGapSameMinusNon': round(w * (mean_s - mean_n), 5),
        })
    return out


def _max_zero_content_score(weights, bias, text_floor):
    """Upper bound score for a pair with text < floor and no content bit."""
    best_action = max(float(weights.get(name, 0.0))
                      for name in ('action_same', 'action_compatible',
                                   'action_incompatible', 'action_unknown'))
    w_day = float(weights.get('day_gap_days', 0.0))
    day_term = 0.0 if w_day >= 0 else 3.0 * w_day
    return (bias + best_action
            + float(weights.get('text_similarity', 0.0)) * text_floor
            + max(0.0, day_term))


def _run_model(ctx, feats, truth_rows, truth_pairs, train_parity,
               articles, records, stories):
    rows = ES.candidate_training_rows(truth_rows)
    train_rows = [r for r in rows
                  if train_parity is None or r['idx'] % 2 == train_parity]
    weights, bias = ES.train_logistic(
        [(r['features'], 1 if r['verdict'] == 'same_event' else 0)
         for r in train_rows])
    ce = ES.card_edge_scores(ctx, feats, weights, bias)
    t0 = time.time()
    best, best_unfiltered, accepted_count = _edge_sweep(ctx, ce, truth_pairs)
    sweep_time = round(time.time() - t0, 2)
    # Threshold is tuned on the training half only: max accepted truth pairs
    # with strict precision >= 0.95; ties pick the higher threshold.
    if train_parity is None:
        selected_th = best['whole']['threshold'] if best['whole'] else None
    else:
        selected_th = best[train_parity]['threshold'] \
            if best[train_parity] else None
    selected = None
    if selected_th is not None:
        cards = ES.merge_cards_evidence(
            cards=ctx['cards'], ctx=ctx, candidate_feats=feats,
            weights=weights, bias=bias, threshold=selected_th,
            enforce_component_guard=True, enforce_card_gate=True,
            enforce_guard=False)
        em = _engine_metrics(cards, articles, records, stories)
        tm_whole = _truth_metrics_cards(cards, truth_pairs, None)
        tm_even = _truth_metrics_cards(cards, truth_pairs, 0)
        tm_odd = _truth_metrics_cards(cards, truth_pairs, 1)
        if train_parity is None:
            tm_train, tm_held = tm_whole, None
        elif train_parity == 0:
            tm_train, tm_held = tm_even, tm_odd
        else:
            tm_train, tm_held = tm_odd, tm_even
        selected = {
            'threshold': selected_th,
            'truthWhole': tm_whole,
            'truthEven': tm_even,
            'truthOdd': tm_odd,
            'truthTrainHalf': tm_train,
            'truthHeldOutHalf': tm_held,
            'engine': em,
            'barWhole': _bar_checks(tm_whole, em, half=False),
            'barTrainHalf': _bar_checks(tm_train, em, half=True)
            if train_parity is not None else None,
            'barHeldOutHalf': _bar_checks(tm_held, em, half=True)
            if tm_held is not None else None,
            'lastGuard': dict(ES.LAST_GUARD),
        }
    # Best achievable whole threshold in the edge-guarded sweep: evaluate it
    # for the report, with the same actual merge + engine scorer.
    best_whole_eval = None
    if best['whole'] is not None:
        th_best = best['whole']['threshold']
        cards_best = ES.merge_cards_evidence(
            cards=ctx['cards'], ctx=ctx, candidate_feats=feats,
            weights=weights, bias=bias, threshold=th_best,
            enforce_component_guard=True, enforce_card_gate=True,
            enforce_guard=False)
        em_best = _engine_metrics(cards_best, articles, records, stories)
        tm_best = _truth_metrics_cards(cards_best, truth_pairs, None)
        best_whole_eval = {
            'threshold': th_best,
            'truthWhole': tm_best,
            'sweepWhole': best['whole'],
            'engine': em_best,
            'barWhole': _bar_checks(tm_best, em_best, half=False),
        }
    zero_bound = _max_zero_content_score(
        weights, bias, ES.TEXT_FLOOR)
    return {
        'trainParity': train_parity,
        'trainRows': len(train_rows),
        'trainVerdicts': dict(Counter(r['verdict'] for r in train_rows)),
        'weights': {k: round(float(v), 6) for k, v in weights.items()},
        'bias': round(float(bias), 6),
        'maxZeroContentScoreAtTextFloor': round(zero_bound, 6),
        'selectedThreshold': selected_th,
        'thresholdAboveZeroContentBound': (
            selected_th is not None and selected_th > zero_bound),
        'cardPairsScored': len(ce),
        'edgeSweepTimeSeconds': sweep_time,
        'edgeSweepAcceptedEdgesAtFloor': accepted_count,
        'bestStrict95': best,
        'bestUnfiltered': best_unfiltered,
        'selected': selected,
        'bestWholeEvaluation': best_whole_eval,
        'featureContributions': _feature_contributions(
            train_rows, weights, bias),
    }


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
    feats, candidate_stats = ES.build_candidate_pairs(ctx)
    print('candidate pairs', len(feats), 'time',
          round(time.time() - t0, 1), flush=True)

    truth_doc = json.loads(TRUTH.read_text())
    truth_pairs = truth_doc['pairs']
    truth_sha = hashlib.sha256(
        (ROOT / 'docs' / 'event-2b-anchor-pairs-truth.csv').read_bytes()
    ).hexdigest()
    truth_rows = ES.truth_feature_rows(ctx, truth_pairs, feats)
    eligible = ES.candidate_training_rows(truth_rows)
    veto_counts = {
        'allTruthPairs': len(truth_rows),
        'nonEventVeto': dict(Counter(
            r['verdict'] for r in truth_rows if r['nonEventVeto'])),
        'cardNonEventVeto': dict(Counter(
            r['verdict'] for r in truth_rows if r['cardNEVeto'])),
        'specificPlaceConflictVeto': dict(Counter(
            r['verdict'] for r in truth_rows
            if r['specificPlaceConflictVeto'])),
        'hardVetoAny': dict(Counter(
            r['verdict'] for r in truth_rows if r['hardVeto'])),
        'nonEventCardPairsVeto': sum(
            1 for r in truth_rows if r['cardNEVeto']),
    }

    models = {}
    for parity in (0, 1, None):
        key = 'evenTrain' if parity == 0 else (
            'oddTrain' if parity == 1 else 'allTruth')
        print('training', key, flush=True)
        models[key] = _run_model(
            ctx, feats, truth_rows, truth_pairs, parity,
            articles, records, stories)
        m = models[key]
        print(' done', key, 'selected', m['selectedThreshold'],
              'best', (m['bestStrict95']['whole'] or {}).get('accepted'),
              'time', round(time.time() - t0, 1), flush=True)

    final_model = models['allTruth']
    all_bars_pass = bool(
        models['evenTrain']['selected']
        and models['oddTrain']['selected']
        and final_model['selected']
        and models['evenTrain']['selected']['barHeldOutHalf']['pass']
        and models['oddTrain']['selected']['barHeldOutHalf']['pass']
        and final_model['selected']['barWhole']['pass'])
    wired_after = False  # nothing is wired in this round unless bar passes
    doc = {
        'review': 25,
        'round': 11,
        'branch': 'review25/best-combo',
        'truth': {
            'path': 'docs/event-2b-anchor-pairs-truth.csv',
            'sha256': truth_sha,
            'expectedSha256': TRUTH_SHA,
            'shaMatches': truth_sha == TRUTH_SHA,
            'counts': truth_doc.get('counts'),
            'frozenNote': 'docs/event-2b-anchor-pairs-truth-frozen.md',
            'labelsChangedThisRound': False,
        },
        'bar': BAR,
        'halfBar': {'coverageMin': HALF_COVERAGE_MIN,
                    'strictPrecisionMin': BAR['strictPrecisionMin'],
                    'wrongMax': HALF_WRONG_MAX},
        'candidateStats': candidate_stats,
        'truthVetoCounts': veto_counts,
        'eligibleTrainingRows': {
            'total': len(eligible),
            'verdicts': dict(Counter(r['verdict'] for r in eligible)),
            'excludedSameOutlet': sum(
                1 for r in truth_rows
                if not r['hardVeto'] and not r['crossOutlet']),
        },
        'method': {
            'features': ES.FEATURE_NAMES,
            'hardVetoes': ['nonEventCardOrArticle',
                           'specificPlaceConflict'],
            'textSimilarity': 'max of normalized title, summary, and title+summary TF-IDF cosine from collector/text_similarity.py',
            'anchors': 'shared anchor prominent as subject in both articles via headline, lede subject, or repeated in first three paragraphs; full anchor extraction without a rare-df cap',
            'sharedNamedPerson': 'intersection of event.named_person_keys',
            'sharedOrganisation': 'intersection of event.record_entities organisation/team keys',
            'sharedSpecificPlace': 'any known specific place pair that does not conflict in place_hierarchy',
            'dayGap': 'absolute published time gap in days (window <= 3 days)',
            'actionCompatibility': 'one-hot of event action result: same, compatible, incompatible, unknown',
            'candidatePairs': 'cross-outlet article pairs from different base cards, within 72h, non-event card veto and specific-conflict veto, sharing anchor/person/org/place or text similarity >= 0.10',
            'training': 'deterministic L2 logistic regression on eligible cross-outlet truth pairs (same_event=1; wrong/unclear=0); no pair special case',
            'threshold': 'tuned on train half to maximize accepted truth pairs with strict precision >= 0.95; ties pick higher threshold; held-out half is scored once',
        },
        'models': models,
        'allHeldOutAndWholeBarsPass': all_bars_pass,
        'wired': wired_after,
        'wiredDecision': ('Wired because both held-out halves and the whole '
                          'set pass the fixed bar.' if all_bars_pass else
                          'Nothing wired: the fixed bar does not pass on the '
                          'whole set and both held-out halves.'),
    }
    OUT_JSON.write_text(json.dumps(doc, indent=1, default=str) + '\n')

    lines = [
        '# Review 25 round 11: one evidence score', '',
        'Truth file: `docs/event-2b-anchor-pairs-truth.csv` SHA-256 '
        '`%s` (matches frozen expected: %s). Labels: 119 same_event, 30 wrong, '
        '14 unclear. Frozen note: `docs/event-2b-anchor-pairs-truth-frozen.md`. '
        'No label changed this round.' % (
            truth_sha, truth_sha == TRUTH_SHA), '',
        'Truth hard vetoes: %s.' % json.dumps(veto_counts), '',
        'Candidate pairs: %s.' % json.dumps(candidate_stats), '',
        'Bar: coverage >= 100/163; strict precision over joined truth pairs '
        '>= 0.95; wrong truth pairs <= 8; recall >= 34/81; recall68 >= 30/68; '
        'guard wrong <= 4, component <= 40, outlet <= 8, card gate bad 0. '
        'Held-out half bar is scaled to coverage >= 50, strict >= 0.95, '
        'wrong <= 4, plus the same guard limits.', '',
        'All held-out halves and whole-set bar pass: **%s**. %s' % (
            all_bars_pass, doc['wiredDecision']), '',
    ]
    for key in ('evenTrain', 'oddTrain', 'allTruth'):
        m = models[key]
        lines += [
            '## Model: %s' % key, '',
            'Train parity: %s; train rows: %d %s.' % (
                m['trainParity'], m['trainRows'],
                json.dumps(m['trainVerdicts'])), '',
            'Weights: `%s`; intercept `%s`.' % (
                json.dumps(m['weights']), m['bias']), '',
            'Max zero-content score at text floor: %.4f; selected threshold '
            'above it: %s.' % (
                m['maxZeroContentScoreAtTextFloor'],
                m['thresholdAboveZeroContentBound']), '',
            'Best strict>=0.95 edge-guarded sweep: `%s`.' % (
                json.dumps(m['bestStrict95'])), '',
            'Best unfiltered edge-guarded sweep: `%s`.' % (
                json.dumps(m['bestUnfiltered'])), '',
        ]
        sel = m['selected']
        if sel:
            lines += [
                'Selected threshold (train-half tuned): `%s`. '
                'Whole truth: `%s`. Held-out/train half: `%s` / `%s`.' % (
                    sel['threshold'],
                    json.dumps(sel['truthWhole']),
                    json.dumps(sel['truthHeldOutHalf']),
                    json.dumps(sel['truthTrainHalf'])), '',
                'Engine at selected threshold: `%s`.' % json.dumps(
                    sel['engine']), '',
                'Whole bar: `%s`.' % json.dumps(sel['barWhole']), '',
                'Held-out half bar: `%s`.' % json.dumps(
                    sel['barHeldOutHalf']), '',
            ]
        bw = m['bestWholeEvaluation']
        if bw:
            lines += [
                'Best whole truth coverage at strict>=0.95 '
                '(threshold `%s`): truth `%s`; engine `%s`; bar `%s`.' % (
                    bw['threshold'], json.dumps(bw['truthWhole']),
                    json.dumps(bw['engine']),
                    json.dumps(bw['barWhole'])), '',
            ]
    lines += [
        '## Feature contributions (final all-truth model)', '',
        '| Feature | Weight | Active same | Active wrong/unclear | '
        'Mean contribution same | Mean contribution wrong/unclear | '
        'Gap |', '|---|---:|---:|---:|---:|---:|---:|',
    ]
    fc = final_model['featureContributions']
    for row in fc['features']:
        lines.append(
            '| {feature} | {weight:.4f} | {activeSameEvent} | '
            '{activeWrongUnclear} | {meanContributionSameEvent:.4f} | '
            '{meanContributionWrongUnclear:.4f} | '
            '{contributionGapSameMinusNon:.4f} |'.format(**row))
    lines += [
        '', 'Intercept: `%s`.' % json.dumps(fc['intercept']), '',
        '## Conclusion', '',
        doc['wiredDecision'], '',
        'No threshold, feature rule, or special case for one pair was added '
        'to force the bar.  Every number above comes from the same frozen '
        'truth file and the real engine scorer.', '',
    ]
    OUT_MD.write_text('\n'.join(lines))
    print('DONE allHeldOutBars', all_bars_pass, 'finalSelected',
          final_model['selectedThreshold'], 'time',
          round(time.time() - t0, 1), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
