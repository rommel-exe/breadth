#!/usr/bin/env python3
"""Review 25 round 9: prominence and non-event sweep.

Sweeps min shared anchors 1/2/3, df caps 10/20/40, anchor weight on/off,
prominence title-only / title+300 / title+600, and non-event exclusion
off/on (108 rows).  The specific-place veto stays on.

Every row is scored on the round-8 audit guard (same limits) and on the
frozen 163-pair hand-read truth:
  * truth precision = same_event / (same_event + wrong) among matched truth
    pairs,
  * truth wrong count = matched truth pairs labelled wrong,
  * truth pass: matched > 0, precision >= 0.95 and wrong <= 8.

Writes docs/review25-anchor-round9.md|json.  It never changes the wired
setting by itself.
"""
from __future__ import annotations

import copy
import json
import pickle
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import anchors as A  # noqa: E402
import digest as D  # noqa: E402
import event_2b_measure as M  # noqa: E402
import review25_anchor_merge as AM  # noqa: E402
import review25_anchor_sweep as SW  # noqa: E402
from snapshot_fixture import load_fixture  # noqa: E402

OUT_JSON = ROOT / 'docs' / 'review25-anchor-round9.json'
OUT_MD = ROOT / 'docs' / 'review25-anchor-round9.md'
TRUTH = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.json'
FROZEN_AUDIT_TRUTH = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
CAPS = (10, 20, 40)
MIN_SHARED = (1, 2, 3)
WEIGHTS = (True, False)
PROMINENCE = (0, 300, 600)
NON_EVENT_MODES = (False, True)
LIMITS = SW.LIMITS
PLACE_VETO = True


def _truth_key(p):
    return tuple(sorted((p['linkA'], p['linkB'])))


def _truth_metrics(variant_cards, truth_pairs):
    merged = SW.pair_keys(M.pair_set(variant_cards))
    matched = [p for p in truth_pairs if _truth_key(p) in merged]
    same = sum(1 for p in matched if p['verdict'] == 'same_event')
    wrong = [p for p in matched if p['verdict'] == 'wrong']
    unclear = sum(1 for p in matched if p['verdict'] == 'unclear')
    denom = same + len(wrong)
    precision = round(same / denom, 4) if denom else 0.0
    strict_denom = same + len(wrong) + unclear
    strict_precision = round(same / strict_denom, 4) if strict_denom else 0.0
    return {
        'truthMatched': len(matched),
        'truthSameEvent': same,
        'truthWrongCount': len(wrong),
        'truthUnclearCount': unclear,
        'truthPrecision': precision,
        'truthPrecisionStrict': strict_precision,
        'truthWrongPairIds': sorted(p['idx'] for p in wrong),
        'truthUnclearPairIds': sorted(p['idx'] for p in matched
                                      if p['verdict'] == 'unclear'),
        'truthPass': bool(len(matched) > 0 and precision >= 0.95
                          and len(wrong) <= 8),
    }


def _guard_failed(metrics, last_guard):
    failed = []
    if (metrics.get('wrongCorrected') or 0) > LIMITS['wrongCorrected']:
        failed.append('wrong corrected > 4')
    if (metrics.get('largestComponent') or 0) > LIMITS['largestComponent']:
        failed.append('largest component > 40')
    if (metrics.get('maxOutlet') or 0) > LIMITS['maxOutlet']:
        failed.append('max outlet > 8')
    if metrics.get('cardGateBad') != LIMITS['cardGateBad']:
        failed.append('card gate bad > 0')
    if (last_guard.get('largestComponent') or 0) > LIMITS['largestComponent']:
        if 'largest component > 40' not in failed:
            failed.append('largest component > 40')
    if (last_guard.get('maxOutletRecords') or 0) > LIMITS['maxOutlet']:
        if 'max outlet > 8' not in failed:
            failed.append('max outlet > 8')
    if (last_guard.get('wrongAfter') or 0) > LIMITS['wrongCorrected']:
        failed.append('wrong pair guard > 4')
    if last_guard.get('newWrongPairs'):
        failed.append('new wrong pairs > 0')
    if not last_guard.get('ok'):
        failed.append('last guard not ok')
    return failed


def _row(min_shared, cap, weight, prominence, exclude_non_events,
         variant_cards, last_guard, metrics, truth_fields):
    failed = _guard_failed(metrics, last_guard)
    row = {
        'minSharedAnchors': min_shared,
        'dfCap': cap,
        'weightAnchors': bool(weight),
        'prominenceChars': int(prominence),
        'prominenceName': ('title_only' if prominence == 0 else
                           'title_plus_%d' % prominence),
        'excludeNonEvents': bool(exclude_non_events),
        'specificPlaceVeto': bool(PLACE_VETO),
        'candidatePairs': last_guard.get('candidatePairs', 0),
        'mutualEdges': last_guard.get('mutualEdges', 0),
        'acceptedEdges': last_guard.get('acceptedEdges', 0),
        'refusedByMergeGuard': last_guard.get('refusedByMergeGuard', 0),
        'specificPlaceVetoCount': last_guard.get('specificPlaceVetoCount', 0),
        'digestJoinVetoCount': last_guard.get('digestJoinVetoCount', 0),
        'nonEventJoinVetoCount': last_guard.get('nonEventJoinVetoCount', 0),
        'nonEventArticleCount': last_guard.get('nonEventArticleCount', 0),
        'recall': metrics.get('recall'),
        'recall81': metrics.get('recall81'),
        'recall68': metrics.get('recall68'),
        'groups68': metrics.get('groups68'),
        'wrongCorrected': metrics.get('wrongCorrected'),
        'wrongRaw': metrics.get('wrongRaw'),
        'wrongPairIds': metrics.get('wrongPairIds') or [],
        'newWrongPairIds': sorted(
            '|'.join(sorted(str(x) for x in key))
            for key in last_guard.get('newWrongPairs') or []
            if isinstance(key, (list, tuple)) and len(key) == 2),
        'cards': metrics.get('cards'),
        'mergedPairs': metrics.get('mergedPairs'),
        'largestComponent': metrics.get('largestComponent'),
        'maxOutlet': metrics.get('maxOutlet'),
        'cardGateBad': metrics.get('cardGateBad'),
        'guardPass': not failed,
        'failedLimits': failed,
    }
    row.update(truth_fields)
    row['bothPass'] = bool(row['guardPass'] and row['truthPass'])
    return row


def main():
    _idx, stories, articles = load_fixture()
    body_rows = A.read_bodytexts()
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
            "pickle.dumps({'records': records, 'base_cards': base}))"
        )
        subprocess.run([sys.executable, '-c', code], check=True)
    data = pickle.loads(cache.read_bytes())
    records = data['records']
    base_cards = data['base_cards']
    documents = AM.build_documents(base_cards, body_rows)
    docs_by_id = {d['id']: d for d in documents}
    digest_map, digest_meta = D.score_documents(documents)
    digest_medians = digest_meta['outletMedians']
    truth_doc = json.loads(TRUTH.read_text())
    truth_pairs = truth_doc['pairs']
    base_metrics = SW.fast_score(articles, records, base_cards, stories,
                                 FROZEN_AUDIT_TRUTH)
    base_truth = _truth_metrics(base_cards, truth_pairs)

    anchor_indexes = {
        (pc, cap): A.build_anchor_index(
            A.documents_with_prominence(documents, pc), df_cap=cap)
        for pc in PROMINENCE for cap in CAPS
    }
    rows = []
    for pc in PROMINENCE:
        for cap in CAPS:
            for weight in WEIGHTS:
                for min_shared in MIN_SHARED:
                    for exclude_non_events in NON_EVENT_MODES:
                        variant_cards = AM.merge_cards_anchors(
                            copy.deepcopy(base_cards),
                            min_shared=min_shared, df_cap=cap,
                            enforce_guard=False,
                            anchor_index=anchor_indexes[(pc, cap)],
                            docs_by_id=docs_by_id,
                            weight_anchors=weight,
                            exclude_digests=exclude_non_events,
                            digest_map=digest_map,
                            digest_medians=digest_medians,
                            specific_place_veto=PLACE_VETO,
                            prominence_chars=pc)
                        last_guard = json.loads(
                            json.dumps(AM.LAST_GUARD, default=str))
                        metrics = SW.fast_score(
                            articles, records, variant_cards, stories,
                            FROZEN_AUDIT_TRUTH)
                        tf = _truth_metrics(variant_cards, truth_pairs)
                        row = _row(min_shared, cap, weight, pc,
                                   exclude_non_events, variant_cards,
                                   last_guard, metrics, tf)
                        rows.append(row)
                        print('set', 'pc', pc, 'cap', cap, 'w', weight,
                              'min', min_shared, 'nonEvent',
                              exclude_non_events, 'guard', row['guardPass'],
                              'truth', row['truthPass'],
                              'both', row['bothPass'], 'prec',
                              row['truthPrecision'], 'w', row['truthWrongCount'],
                              'rec', row['recall'],
                              flush=True)

    def rank(r):
        return (r['recall81'] or 0, r['recall68'] or 0,
                r['truthPrecision'] or 0, -(r['truthWrongCount'] or 0),
                -(r['wrongCorrected'] or 0), -(r['largestComponent'] or 0),
                -(r['maxOutlet'] or 0), int(r['excludeNonEvents']),
                -r['acceptedEdges'])

    both = [r for r in rows if r['bothPass']]
    guard_only = [r for r in rows if r['guardPass']]
    truth_only = [r for r in rows if r['truthPass']]
    selected = max(both, key=rank) if both else None

    # Step 2 measurement at the round-8 candidate setting
    # (min 2, cap 10, weight off, place veto on).
    prominence_rows = [
        r for r in rows
        if r['minSharedAnchors'] == 2 and r['dfCap'] == 10
        and r['weightAnchors'] is False and r['specificPlaceVeto'] is True
    ]
    # Best truth-pass row and best guard-pass row for reporting.
    best_truth_pass = max(truth_only, key=rank) if truth_only else None
    best_guard_pass = max(guard_only, key=rank) if guard_only else None

    doc = {
        'review': 25, 'round': 9, 'branch': 'review25/best-combo',
        'sweepDesign': {
            'minSharedAnchors': list(MIN_SHARED),
            'dfCaps': list(CAPS),
            'weights': list(WEIGHTS),
            'prominence': list(PROMINENCE),
            'excludeNonEvents': list(NON_EVENT_MODES),
            'specificPlaceVeto': PLACE_VETO,
            'rows': len(rows),
        },
        'limits': LIMITS,
        'truth': {
            'path': 'docs/event-2b-anchor-pairs-truth.json',
            'sha256': truth_doc.get('sha256'),
            'counts': truth_doc.get('counts'),
            'beforeRound9': {
                'setting': {
                    'minSharedAnchors': 2, 'dfCap': 10,
                    'weightAnchors': False, 'excludeDigests': True,
                    'specificPlaceVeto': True,
                    'prominence': 'full_round8',
                },
                'truthMatched': 163,
                'truthSameEvent': 119,
                'truthWrongCount': 29,
                'truthUnclearCount': 15,
                'truthPrecision': round(119 / (119 + 29), 4),
                'truthPrecisionStrict': round(119 / 163, 4),
            },
            'passRule': {
                'precisionMin': 0.95,
                'wrongMax': 8,
                'guardWrongMax': LIMITS['wrongCorrected'],
                'guardComponentMax': LIMITS['largestComponent'],
                'guardOutletMax': LIMITS['maxOutlet'],
                'guardCardGateBadMax': LIMITS['cardGateBad'],
            },
        },
        'baseMetrics': base_metrics,
        'baseTruthMetrics': base_truth,
        'nonEventBaseline': {
            'digestCount': digest_meta['digestCount'],
            'nonEventCount': digest_meta['nonEventCount'],
        },
        'sweep': rows,
        'guardPassCount': len(guard_only),
        'truthPassCount': len(truth_only),
        'bothPassRows': both,
        'guardPassRows': guard_only,
        'truthPassRows': truth_only,
        'prominenceAtRound8Setting': prominence_rows,
        'bestTruthPassRow': best_truth_pass,
        'bestGuardPassRow': best_guard_pass,
        'selectedSetting': selected,
        'selectedSettingKey': ({
            k: selected[k] for k in (
                'minSharedAnchors', 'dfCap', 'weightAnchors',
                'prominenceChars', 'prominenceName',
                'excludeNonEvents', 'specificPlaceVeto')
        } if selected else None),
        'anchorWiredBeforeDecision': bool(getattr(A, 'ANCHOR_WIRED', False)),
        'anchorSettingConstant': getattr(A, 'ANCHOR_SETTING', None),
        'frozenAuditTruthSha256Expected':
            '05e037893163a8623c45c992d35e0e45561c83c1509dd6dfa8f99329b14e1264',
        'anchorTruthSha256Expected': truth_doc.get('sha256'),
    }
    OUT_JSON.write_text(json.dumps(doc, indent=1, default=str) + '\n')
    lines = [
        '# Review 25 round 9: prominence and non-event anchor sweep', '',
        'Rows: 108 = min shared 1/2/3 x df cap 10/20/40 x weight on/off x '
        'prominence 0/300/600 x non-event exclusion off/on; specific-place '
        'veto fixed on.', '',
        'Guard: wrong corrected <= 4, component <= 40, outlet <= 8, card '
        'gate bad 0. Truth: precision >= 0.95 and wrong <= 8 of 163.', '',
        'Rows passing guard: **%d**; passing truth: **%d**; passing both: **%d**.'
        % (len(guard_only), len(truth_only), len(both)), '',
        '| minSh | dfCap | Weight | Prominence | Non-event off/on | '
        'Accepted | Non-event vetoes | Recall /81 | Wrong corrected | Cards | '
        'mergedPairs | Largest | Max outlet | Card gate bad | Truth matched | '
        'Truth same | Truth wrong | Truth unclear | Truth precision | '
        'Guard | Truth pass | Both pass | Failed limits | Truth wrong IDs |',
        '|---:|---:|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|---|---|'
    ]
    for r in rows:
        lines.append(
            f"| {r['minSharedAnchors']} | {r['dfCap']} | "
            f"{'on' if r['weightAnchors'] else 'off'} | "
            f"{r['prominenceName']} | "
            f"{'off/on' if r['excludeNonEvents'] else 'off/off'} | "
            f"{r['acceptedEdges']} | {r['nonEventJoinVetoCount']} | "
            f"{r['recall']} | {r['wrongCorrected']} | {r['cards']} | "
            f"{r['mergedPairs']} | {r['largestComponent']} | "
            f"{r['maxOutlet']} | {r['cardGateBad']} | "
            f"{r['truthMatched']} | {r['truthSameEvent']} | "
            f"{r['truthWrongCount']} | {r['truthUnclearCount']} | "
            f"{r['truthPrecision']} | "
            f"{'PASS' if r['guardPass'] else 'FAIL'} | "
            f"{'PASS' if r['truthPass'] else 'FAIL'} | "
            f"{'PASS' if r['bothPass'] else 'FAIL'} | "
            f"{', '.join(r['failedLimits']) or 'none'} | "
            f"{','.join(str(x) for x in r['truthWrongPairIds']) or 'none'} |")
    lines += ['', '## Prominence measurement at round-8 candidate setting', '',
              'Setting: minSh 2, dfCap 10, weight off, place veto on.', '',
              '| Prominence | Non-event exclusion | Recall /81 | Guard | '
              'Truth matched | Truth same | Truth wrong | Truth unclear | '
              'Precision | Truth pass | Wrong IDs |',
              '|---|---|---:|---|---:|---:|---:|---:|---:|---|---|']
    for r in prominence_rows:
        lines.append(
            f"| {r['prominenceName']} | "
            f"{'on' if r['excludeNonEvents'] else 'off'} | "
            f"{r['recall']} | {'PASS' if r['guardPass'] else 'FAIL'} | "
            f"{r['truthMatched']} | {r['truthSameEvent']} | "
            f"{r['truthWrongCount']} | {r['truthUnclearCount']} | "
            f"{r['truthPrecision']} | "
            f"{'PASS' if r['truthPass'] else 'FAIL'} | "
            f"{','.join(str(x) for x in r['truthWrongPairIds']) or 'none'} |")
    lines += ['', '## Selected setting passing both', '',
              json.dumps(doc['selectedSettingKey'])
              if doc['selectedSettingKey'] else 'none', '',
              'Best guard-only row: '
              + (json.dumps({k: best_guard_pass.get(k) for k in (
                  'minSharedAnchors', 'dfCap', 'weightAnchors',
                  'prominenceChars', 'excludeNonEvents', 'truthPrecision',
                  'truthWrongCount', 'recall')})
                 if best_guard_pass else 'none'), '',
              'Best truth-only row: '
              + (json.dumps({k: best_truth_pass.get(k) for k in (
                  'minSharedAnchors', 'dfCap', 'weightAnchors',
                  'prominenceChars', 'excludeNonEvents', 'truthPrecision',
                  'truthWrongCount', 'recall')})
                 if best_truth_pass else 'none')]
    OUT_MD.write_text('\n'.join(lines) + '\n')
    print('DONE rows', len(rows), 'guard', len(guard_only), 'truth',
          len(truth_only), 'both', len(both), 'selected',
          json.dumps(doc['selectedSettingKey']), flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
