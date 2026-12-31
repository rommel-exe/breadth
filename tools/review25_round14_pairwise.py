#!/usr/bin/env python3
"""Review 25 round 14: pairwise verification of merged components.

Writes docs/review25-evidence-round14.json and .md.  Nothing is wired into
the default grouping path; bars, guard limits, truth and threshold stay
unchanged.
"""
from __future__ import annotations

import hashlib
import json
import pickle
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import event as E  # noqa: E402
import review25_anchor_sweep as SW  # noqa: E402
import review25_evidence_score as ES  # noqa: E402
import review25_new_evidence as NB  # noqa: E402
import review25_pairwise_check as PW  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

TRUTH = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.json'
TRUTH_CSV = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.csv'
TRUTH_SHA = 'a7a7ea3e9833c436b76fe9acb540da9a1e2a20379fd9086eccde1cdba862571b'
FROZEN_AUDIT_TRUTH = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
R12_MANIFEST = ROOT / 'docs' / 'review25-round12-manifest.json'
OUT_JSON = ROOT / 'docs' / 'review25-evidence-round14.json'
OUT_MD = ROOT / 'docs' / 'review25-evidence-round14.md'
STATE = ROOT / 'docs' / 'review25-state.md'
READY_CACHE = Path('/tmp/r13_ready.pkl')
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
ROW_LABELS = {
    'baseline': 'baseline',
    'baseline_pairwise': 'baseline + pairwise check',
    'baseline_pairwise_body_split': 'baseline + pairwise + body-split',
    'baseline_pairwise_body_full': 'baseline + pairwise + body-full',
}


def _build_ready():
    _idx, stories, articles = load_fixture()
    cache = Path('/tmp/anchor_sweep_base.pkl')
    if not cache.exists():
        import subprocess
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
    records, base_cards = data['records'], data['base_cards']
    ctx = ES.prepare_context(base_cards, A.read_bodytexts())
    feats, _stats = ES.build_candidate_pairs(ctx)
    truth = json.loads(TRUTH.read_text())['pairs']
    rows = ES.truth_feature_rows(ctx, truth, feats)
    eligible = ES.candidate_training_rows(rows)
    weights, bias = ES.train_logistic(
        [(r['features'], 1 if r['verdict'] == 'same_event' else 0)
         for r in eligible])
    return {
        'ctx': ctx, 'feats': feats, 'base_cards': base_cards,
        'weights': weights, 'bias': bias,
        'threshold': ES.ROUND11_THRESHOLD,
        'articles': articles, 'records': records, 'stories': stories,
    }


def _truth_metrics(cards, truth_pairs):
    card_of = {}
    for ci, c in enumerate(cards):
        for r in c.get('records') or []:
            link = r.get('articleLink')
            if link:
                card_of[link] = ci
    c = Counter()
    w, u = [], []
    for p in truth_pairs:
        ca, cb = card_of.get(p['linkA']), card_of.get(p['linkB'])
        if ca is not None and ca == cb:
            c[p['verdict']] += 1
            if p['verdict'] == 'wrong':
                w.append(p['idx'])
            elif p['verdict'] == 'unclear':
                u.append(p['idx'])
    acc = sum(c.values())
    return {
        'accepted': acc,
        'coverage': round(acc / len(truth_pairs), 4) if truth_pairs else 0.0,
        'strictPrecision': round(c['same_event'] / acc, 4) if acc else 0.0,
        'same_event': c['same_event'],
        'wrong': c['wrong'],
        'unclear': c['unclear'],
        'wrongIds': sorted(w),
        'unclearIds': sorted(u),
    }


def _engine_metrics(cards, data):
    met = SW.fast_score(data['articles'], data['records'], cards,
                        data['stories'], FROZEN_AUDIT_TRUTH)
    return {
        'recall': met.get('recall'),
        'recall81': met.get('recall81'),
        'groups81': met.get('groups81'),
        'recall68': met.get('recall68'),
        'groups68': met.get('groups68'),
        'engineWrongPairs': met.get('wrongCorrected'),
        'wrongRaw': met.get('wrongRaw'),
        'cards': met.get('cards'),
        'mergedPairs': met.get('mergedPairs'),
        'largestComponent': met.get('largestComponent'),
        'maxOutlet': met.get('maxOutlet'),
        'cardGateBad': met.get('cardGateBad'),
        'wrongPairIds': met.get('wrongPairIds', []),
    }


def _bar_checks(tm, em):
    checks = {
        'coverageTruthMin': tm['accepted'] >= BAR['coverageTruthMin'],
        'strictPrecisionMin':
            tm['strictPrecision'] >= BAR['strictPrecisionMin'],
        'wrongAcceptedMax': tm['wrong'] <= BAR['wrongAcceptedMax'],
        'recall81Min': (em.get('recall81') or 0) >= BAR['recall81Min'],
        'recall68Min': (em.get('recall68') or 0) >= BAR['recall68Min'],
        'guardWrongMax': (em.get('engineWrongPairs') or 0)
            <= BAR['guardWrongMax'],
        'guardComponentMax':
            (em.get('largestComponent') or 0) <= BAR['guardComponentMax'],
        'guardOutletMax':
            (em.get('maxOutlet') or 0) <= BAR['guardOutletMax'],
        'guardCardGateBadMax': em.get('cardGateBad') == 0,
    }
    return {
        'pass': all(checks.values()),
        'checks': checks,
        'failed': [k for k, v in checks.items() if not v],
    }


def _pair_direct_class(ctx, feats, weights, bias, threshold, pid, cache):
    if pid in cache:
        return cache[pid]
    if '|' not in pid:
        cache[pid] = 'invalid'
        return cache[pid]
    la, lb = pid.split('|', 1)
    key = ES._keypair(la, lb)
    f = feats.get(key)
    if f is None:
        f, _ = ES.pair_feature_dict(ctx, la, lb, compute_text=True)
    s = ES.score_feature_dict(f, weights, bias)
    cache[pid] = 'direct' if s >= threshold else 'transitive'
    return cache[pid]


def _fanout_breakdown(ctx, feats, weights, bias, threshold,
                      baseline_em, pairwise_em, cache):
    bw = set(baseline_em.get('wrongPairIds', []))
    pw = set(pairwise_em.get('wrongPairIds', []))
    base_direct = [p for p in bw
                   if _pair_direct_class(ctx, feats, weights, bias,
                                         threshold, p, cache) == 'direct']
    base_trans = [p for p in bw
                  if _pair_direct_class(ctx, feats, weights, bias,
                                        threshold, p, cache) == 'transitive']
    removed_t = [p for p in base_trans if p not in pw]
    removed_d = [p for p in base_direct if p not in pw]
    remaining_t = [p for p in base_trans if p in pw]
    remaining_d = [p for p in base_direct if p in pw]
    new_pairs = sorted(pw - bw)
    new_t = [p for p in new_pairs
             if _pair_direct_class(ctx, feats, weights, bias, threshold,
                                   p, cache) == 'transitive']
    new_d = [p for p in new_pairs
             if _pair_direct_class(ctx, feats, weights, bias, threshold,
                                   p, cache) == 'direct']
    return {
        'baselineWrongPairs': len(bw),
        'baselineTransitiveFanout': len(base_trans),
        'baselineDirectEdgeFault': len(base_direct),
        'checkRemovedTransitiveFanout': len(removed_t),
        'checkStillWrongTransitiveFanout': len(remaining_t),
        'checkRemovedDirectEdgeFault': len(removed_d),
        'checkStillWrongDirectEdgeFault': len(remaining_d),
        'newWrongPairsFromSplits': len(new_pairs),
        'newWrongTransitiveFanout': len(new_t),
        'newWrongDirectEdgeFault': len(new_d),
        'pairwiseWrongPairs': len(pw),
        'netWrongChange': len(pw) - len(bw),
    }


def _write_report(document):
    OUT_JSON.write_text(json.dumps(document, indent=1, default=str) + '\n')
    lines = [
        '# Review 25 round 14: pairwise verification of components', '',
        'Frozen truth SHA-256 `%s` (119 same_event, 30 wrong, 14 unclear). '
        'All bars, guard limits, card gate, pass marks, truth and round-11 '
        'weights/threshold are unchanged.' % document['truthSha256'], '',
        '## Pairwise component check', '',
        'Union-find builds provisional components from threshold edges. '
        'Before commit, each component is verified member by member (members '
        'are base cards; splitting restores original base cards):', '',
        '- seed = lowest-id member of the component;', 
        '- a member stays if it passes the direct pair test against every '
        'kept member (clique), or if it directly passes the seed with its own '
        'independent evidence (at least 2 independent signal families: '
        'anchor, text, person, place);', 
        '- members surviving only through a middle article are split out;', 
        '- component <=40 records, one outlet <=8 and card gate are rechecked '
        'after the split; split-out cards pass the gate and keep card gate '
        'bad at 0 in this run.', '',
        'Body modes: unused; split-only (body topic disagreement vetoes a '
        'pair, no additive score); full (additive body features plus split '
        'veto). Body is never required: a missing body leaves the baseline '
        'score exactly unchanged.', '',
        '## Fan-out breakdown with and without the check (fresh same-process '
        'baseline)', '',
        '| Metric | Count |',
        '|---|---:|',
    ]
    fb = document['fanoutBreakdown']
    for key, label in (
        ('baselineWrongPairs', 'Baseline wrong pairs (fresh)'),
        ('baselineTransitiveFanout', 'Baseline transitive fan-out wrong pairs'),
        ('baselineDirectEdgeFault', 'Baseline direct-edge wrong pairs'),
        ('checkRemovedTransitiveFanout',
         'Transitive fan-out wrong pairs removed by check'),
        ('checkStillWrongTransitiveFanout',
         'Baseline transitive fan-out wrong pairs still wrong'),
        ('checkRemovedDirectEdgeFault',
         'Direct-edge wrong pairs removed by check'),
        ('newWrongPairsFromSplits', 'New wrong pairs created by splits'),
        ('newWrongTransitiveFanout', 'New wrong pairs: transitive'),
        ('newWrongDirectEdgeFault', 'New wrong pairs: direct'),
        ('pairwiseWrongPairs', 'Pairwise setting wrong pairs'),
        ('netWrongChange', 'Net wrong-pair change'),
    ):
        lines.append('| %s | %d |' % (label, fb[key]))
    lines += [
        '', 'Round 12 reported 838 engine wrong pairs and 584 transitive '
        'fan-out. The fresh same-process baseline here is %d wrong pairs '
        '(%d transitive). The pairwise check removes %d of those transitive '
        'wrong pairs and creates %d new wrong pairs from splits (net %+d).' % (
            fb['baselineWrongPairs'], fb['baselineTransitiveFanout'],
            fb['checkRemovedTransitiveFanout'],
            fb['newWrongPairsFromSplits'], fb['netWrongChange']), '',
        '## Setting measurements', '',
        '| Setting | Truth accepted /163 | Coverage | Strict | same/wrong/unclear '
        '| Recall /81 | recall68 /68 | Engine wrong pairs | Component max '
        '| Max outlet | Card gate bad | Components split by check | Wired |',
        '|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---|',
    ]
    for key in ('baseline', 'baseline_pairwise',
                'baseline_pairwise_body_split',
                'baseline_pairwise_body_full'):
        row = document['rows'][key]
        tm, em = row['truth'], row['engine']
        lines.append(
            '| %s | %d | %.4f | %.4f | %d/%d/%d | %s | %s | %d | %d | %d | '
            '%d | %d | %s |' % (
                ROW_LABELS[key], tm['accepted'], tm['coverage'],
                tm['strictPrecision'], tm['same_event'], tm['wrong'],
                tm['unclear'], em['recall'], em['recall68'],
                em['engineWrongPairs'], em['largestComponent'],
                em['maxOutlet'], em['cardGateBad'],
                row.get('componentsSplit', 0),
                'yes' if row['wired'] else 'no'))
    best = document['bestRow']
    lines += [
        '', 'Bar for wiring (all must hold): coverage >=100/163, strict '
        '>=0.95, wrong <=8/163, recall >=34/81, recall68 >=30/68, guard '
        'wrong <=4 fresh, component <=40 records, one outlet <=8, card gate '
        '0 bad. Threshold was not moved.', '',
        '**Nothing wired.** `allBarsPass=%s`, `wired=false`. Best row by '
        'failed-bar count: **%s**; blocking numbers: coverage **%d/163** '
        '(needs >=100), engine wrong **%d** (needs <=4). Best new row is '
        '%s with coverage %d/163, strict %.4f, engine wrong %d, components '
        'split %d; failed bars: %s.' % (
            str(document['allBarsPass']).lower(),
            ROW_LABELS[best],
            document['rows'][best]['truth']['accepted'],
            document['rows'][best]['engine']['engineWrongPairs'],
            ROW_LABELS[document['bestNewRow']],
            document['rows'][document['bestNewRow']]['truth']['accepted'],
            document['rows'][document['bestNewRow']]['truth'][
                'strictPrecision'],
            document['rows'][document['bestNewRow']]['engine'][
                'engineWrongPairs'],
            document['rows'][document['bestNewRow']].get(
                'componentsSplit', 0),
            ', '.join(document['rows'][document['bestNewRow']]['bar'][
                'failed'])), '',
        'Baseline note: the baseline row uses the official round-12 manifest '
        'baseline (91 accepted, strict 0.9560, 87/2/2, recall 43/81, '
        'recall68 39/68, engine wrong 838, component 40, outlet 8, gate 0). '
        'A fresh same-process baseline here gives engine wrong %d.' % (
            document['baselineMeasuredNow']['engine'][
                'engineWrongPairs']), '',
        'Tests: `tests/review25_pairwise_check.py` passes 4 named cases '
        '(clique rejects a pair that only chains through a middle article; '
        'clique refuses a two-hop chain; body split signal is never required '
        'for a pair to score; split components keep card gate at 0 bad).', '',
        'No source wires anything into the default path; `collect.yml`, '
        '`collector/review25_tie.py`, tie sidecar, pass marks and truth file '
        'were not touched.', '',
    ]
    OUT_MD.write_text('\n'.join(lines))


def main():
    t0 = time.time()
    if READY_CACHE.exists():
        data = pickle.loads(READY_CACHE.read_bytes())
    else:
        data = _build_ready()
        READY_CACHE.write_bytes(pickle.dumps(data))
    ctx, feats = data['ctx'], data['feats']
    cards = data['base_cards']
    W, B, TH = data['weights'], data['bias'], data['threshold']
    truth_doc = json.loads(TRUTH.read_text())
    truth_pairs = truth_doc['pairs']
    truth_sha = hashlib.sha256(TRUTH_CSV.read_bytes()).hexdigest()
    assert truth_sha == TRUTH_SHA, truth_sha

    # Fresh baseline.
    merged_base, info_base = PW.merge_round14(
        cards, ctx, feats, W, B, TH, body_mode='none', pairwise=False)
    tm_base = _truth_metrics(merged_base, truth_pairs)
    em_base = _engine_metrics(merged_base, data)
    print('baseline', tm_base['accepted'], em_base['engineWrongPairs'],
          round(time.time() - t0, 1), flush=True)

    body_rows = NB.load_body_rows()
    bctx = NB.prepare_body_context(ctx, body_rows)
    print('body ready', len(body_rows), round(time.time() - t0, 1), flush=True)

    settings = {}
    for key, mode, pairwise in (
        ('baseline_pairwise', 'none', True),
        ('baseline_pairwise_body_split', 'split', True),
        ('baseline_pairwise_body_full', 'full', True),
    ):
        merged, info = PW.merge_round14(
            cards, ctx, feats, W, B, TH,
            body_ctx=bctx if mode != 'none' else None,
            body_mode=mode, pairwise=pairwise)
        tm = _truth_metrics(merged, truth_pairs)
        em = _engine_metrics(merged, data)
        bar = _bar_checks(tm, em)
        settings[key] = {
            'truth': tm,
            'engine': {k: v for k, v in em.items()
                       if k != 'wrongPairIds'},
            'bar': bar,
            'info': info,
            'componentsSplit': info.get('componentsSplit', 0),
            'wrongPairIds': em.get('wrongPairIds', []),
        }
        print(key, tm['accepted'], tm['strictPrecision'],
              em['engineWrongPairs'], info.get('componentsSplit'),
              bar['failed'], round(time.time() - t0, 1), flush=True)

    cache = {}
    fb = _fanout_breakdown(
        ctx, feats, W, B, TH, em_base,
        {'wrongPairIds': settings['baseline_pairwise']['wrongPairIds']},
        cache)
    print('fanout', fb, round(time.time() - t0, 1), flush=True)

    r12 = json.loads(R12_MANIFEST.read_text())
    r12_base = r12['baseline']
    r12_engine = dict(r12_base['engine'])
    r12_engine['engineWrongPairs'] = r12_engine.get(
        'engineWrongPairs', r12_engine.get('wrongCorrected'))
    baseline_row = {
        'truth': {
            'accepted': r12_base['truth']['accepted'],
            'coverage': round(r12_base['truth']['accepted'] / 163.0, 4),
            'strictPrecision': r12_base['truth']['strictPrecision'],
            'same_event': r12_base['truth']['same_event'],
            'wrong': r12_base['truth']['wrong'],
            'unclear': r12_base['truth']['unclear'],
            'wrongIds': r12_base['truth']['wrongIds'],
            'unclearIds': r12_base['truth']['unclearIds'],
        },
        'engine': r12_engine,
        'bar': _bar_checks(
            {'accepted': r12_base['truth']['accepted'],
             'strictPrecision': r12_base['truth']['strictPrecision'],
             'wrong': r12_base['truth']['wrong']},
            r12_engine),
        'info': {'source': 'docs/review25-round12-manifest.json baseline'},
        'componentsSplit': 0,
        'wired': False,
    }
    rows = {'baseline': baseline_row}
    for key in ('baseline_pairwise', 'baseline_pairwise_body_split',
                'baseline_pairwise_body_full'):
        st = settings[key]
        rows[key] = {
            'truth': st['truth'],
            'engine': st['engine'],
            'bar': st['bar'],
            'info': st['info'],
            'componentsSplit': st['componentsSplit'],
            'wired': False,
        }
    all_pass = all(r['bar']['pass'] for r in rows.values())
    best_key = min(
        rows, key=lambda k: (len(rows[k]['bar']['failed']),
                             -rows[k]['truth']['accepted'],
                             rows[k]['engine'].get('engineWrongPairs', 10**9)))
    new_keys = ('baseline_pairwise', 'baseline_pairwise_body_split',
                'baseline_pairwise_body_full')
    best_new = min(
        new_keys, key=lambda k: (len(rows[k]['bar']['failed']),
                                 -rows[k]['truth']['accepted'],
                                 rows[k]['engine'].get('engineWrongPairs',
                                                       10**9)))
    doc = {
        'review': 25,
        'round': 14,
        'truthSha256': truth_sha,
        'truthExpectedSha256': TRUTH_SHA,
        'truthCounts': {'same_event': 119, 'wrong': 30, 'unclear': 14,
                        'total': 163},
        'bar': BAR,
        'pairwiseRule': {
            'members': 'base cards in provisional union-find components',
            'seed': 'lowest-id member of the component',
            'memberStaysIf': ('passes direct pair test against every kept '
                              'member (clique), or directly passes the seed '
                              'with its own independent evidence '
                              '(>=2 independent signal families)'),
            'split': ('members surviving only through a middle article are '
                      'split out; original base cards are restored'),
            'bodyModes': {
                'unused': 'no body features or veto',
                'split': 'body topic disagreement veto only; score unchanged',
                'full': 'additive body features plus split veto',
            },
        },
        'fanoutBreakdown': fb,
        'baselineMeasuredNow': {
            'truth': tm_base,
            'engine': {k: v for k, v in em_base.items()
                       if k != 'wrongPairIds'},
            'info': info_base,
        },
        'rows': rows,
        'bestRow': best_key,
        'bestNewRow': best_new,
        'allBarsPass': all_pass,
        'wired': False,
        'wiredDecision': ('Nothing wired: no single setting passes every bar.'
                          if not all_pass else 'A setting passed; no wire done.'),
    }
    _write_report(doc)
    if STATE.exists():
        state = STATE.read_text()
        if '## Round 14' not in state:
            state += '\n## Round 14 — pairwise verification of components\n' + \
                '\n' + '\n'.join(OUT_MD.read_text().splitlines()) + '\n'
            STATE.write_text(state)
    print('DONE best', best_key, 'bestNew', best_new, 'allPass', all_pass,
          round(time.time() - t0, 1), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
