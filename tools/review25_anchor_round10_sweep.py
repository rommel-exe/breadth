#!/usr/bin/env python3
"""Review 25 round 10: subject prominence sweep on the corrected truth.

Sweeps min shared 1/2/3 x df cap 10/20/40 x weight on/off x subject mode
(headline, lede_head, repeated, subject_any).  72 rows.  Place veto and
non-event exclusion stay on.

The truth score reports accepted truth pairs (coverage), strict precision
same_event / accepted (unclear counts as not proven), wrong accepted pairs,
and strict precision over the complete 163-pair truth set.

Writes docs/review25-anchor-round10.md|json.  It never changes the wired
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

OUT_JSON = ROOT / 'docs' / 'review25-anchor-round10.json'
OUT_MD = ROOT / 'docs' / 'review25-anchor-round10.md'
TRUTH = ROOT / 'docs' / 'event-2b-anchor-pairs-truth.json'
FROZEN_AUDIT_TRUTH = ROOT / 'docs' / 'event-2b-pair-truth-frozen-2026-12-31.json'
CAPS = (10, 20, 40)
MIN_SHARED = (1, 2, 3)
WEIGHTS = (True, False)
MODES = A.SUBJECT_MODES
LIMITS = SW.LIMITS
BAR = {
    'coverageTruthMin': 100,
    'strictPrecisionMin': 0.95,
    'wrongAcceptedMax': 8,
    'recall81Min': 34,
    'recall68Min': 30,
    'guardWrongMax': LIMITS['wrongCorrected'],
    'guardComponentMax': LIMITS['largestComponent'],
    'guardOutletMax': LIMITS['maxOutlet'],
    'guardCardGateBadMax': LIMITS['cardGateBad'],
}


def _truth_key(p):
    return tuple(sorted((p['linkA'], p['linkB'])))


def _truth_metrics(variant_cards, truth_pairs, counts):
    merged = SW.pair_keys(M.pair_set(variant_cards))
    matched = [p for p in truth_pairs if _truth_key(p) in merged]
    same = sum(1 for p in matched if p['verdict'] == 'same_event')
    wrong = [p for p in matched if p['verdict'] == 'wrong']
    unclear = [p for p in matched if p['verdict'] == 'unclear']
    accepted = len(matched)
    strict = round(same / accepted, 4) if accepted else 0.0
    whole = round(same / len(truth_pairs), 4) if truth_pairs else 0.0
    truth_bar = bool(accepted >= BAR['coverageTruthMin']
                     and strict >= BAR['strictPrecisionMin']
                     and len(wrong) <= BAR['wrongAcceptedMax'])
    return {
        'truthAccepted': accepted,
        'truthCoverage': round(accepted / len(truth_pairs), 4)
                         if truth_pairs else 0.0,
        'truthSameEvent': same,
        'truthWrongCount': len(wrong),
        'truthUnclearCount': len(unclear),
        'truthStrictPrecision': strict,
        'truthStrictPrecisionWholeSet': whole,
        'truthWrongRefused': counts.get('wrong', 0) - len(wrong),
        'truthSameEventCost': counts.get('same_event', 0) - same,
        'truthWrongPairIds': sorted(p['idx'] for p in wrong),
        'truthUnclearPairIds': sorted(p['idx'] for p in unclear),
        'truthBarPass': truth_bar,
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
    counts = {v: sum(1 for p in truth_pairs if p['verdict'] == v)
              for v in ('same_event', 'wrong', 'unclear')}
    base_metrics = SW.fast_score(articles, records, base_cards, stories,
                                 FROZEN_AUDIT_TRUTH)

    base_indexes = {cap: A.build_anchor_index(documents, df_cap=cap)
                    for cap in CAPS}
    subj_indexes = {
        (mode, cap): A.filter_subject_anchor_index(
            documents, base_indexes[cap], mode=mode)
        for mode in MODES for cap in CAPS
    }
    rows = []
    for mode in MODES:
        for cap in CAPS:
            for weight in WEIGHTS:
                for min_shared in MIN_SHARED:
                    variant_cards = AM.merge_cards_anchors(
                        copy.deepcopy(base_cards),
                        min_shared=min_shared, df_cap=cap,
                        enforce_guard=False,
                        anchor_index=subj_indexes[(mode, cap)],
                        docs_by_id=docs_by_id,
                        weight_anchors=weight,
                        exclude_digests=True,
                        digest_map=digest_map,
                        digest_medians=digest_medians,
                        specific_place_veto=True,
                        subject_mode=mode)
                    last_guard = json.loads(
                        json.dumps(AM.LAST_GUARD, default=str))
                    metrics = SW.fast_score(
                        articles, records, variant_cards, stories,
                        FROZEN_AUDIT_TRUTH)
                    tf = _truth_metrics(variant_cards, truth_pairs, counts)
                    failed = _guard_failed(metrics, last_guard)
                    recall81 = metrics.get('recall81') or 0
                    recall68 = metrics.get('recall68') or 0
                    guard_pass = not failed
                    bar_pass = bool(
                        guard_pass and tf['truthBarPass']
                        and recall81 >= BAR['recall81Min']
                        and recall68 >= BAR['recall68Min'])
                    row = {
                        'subjectMode': mode,
                        'minSharedAnchors': min_shared,
                        'dfCap': cap,
                        'weightAnchors': bool(weight),
                        'excludeNonEvents': True,
                        'specificPlaceVeto': True,
                        'candidatePairs': last_guard.get('candidatePairs', 0),
                        'mutualEdges': last_guard.get('mutualEdges', 0),
                        'acceptedEdges': last_guard.get('acceptedEdges', 0),
                        'refusedByMergeGuard': last_guard.get(
                            'refusedByMergeGuard', 0),
                        'specificPlaceVetoCount': last_guard.get(
                            'specificPlaceVetoCount', 0),
                        'nonEventJoinVetoCount': last_guard.get(
                            'nonEventJoinVetoCount', 0),
                        'recall': metrics.get('recall'),
                        'recall81': recall81,
                        'recall68': recall68,
                        'groups68': metrics.get('groups68'),
                        'wrongCorrected': metrics.get('wrongCorrected'),
                        'wrongRaw': metrics.get('wrongRaw'),
                        'wrongPairIds': metrics.get('wrongPairIds') or [],
                        'newWrongPairIds': sorted(
                            '|'.join(sorted(str(x) for x in key))
                            for key in last_guard.get('newWrongPairs') or []
                            if isinstance(key, (list, tuple))
                            and len(key) == 2),
                        'cards': metrics.get('cards'),
                        'mergedPairs': metrics.get('mergedPairs'),
                        'largestComponent': metrics.get('largestComponent'),
                        'maxOutlet': metrics.get('maxOutlet'),
                        'cardGateBad': metrics.get('cardGateBad'),
                        'guardPass': guard_pass,
                        'failedLimits': failed,
                        'barPass': bar_pass,
                    }
                    row.update(tf)
                    rows.append(row)
                    print('set mode', mode, 'cap', cap, 'w', weight,
                          'min', min_shared, 'cov', row['truthAccepted'],
                          'strict', row['truthStrictPrecision'],
                          'wrong', row['truthWrongCount'],
                          'rec', row['recall'],
                          'guard', guard_pass, 'bar', bar_pass, flush=True)

    def rank(r):
        return (r['truthAccepted'], r['truthStrictPrecision'],
                r['recall81'], r['recall68'], -(r['truthWrongCount']),
                -(r['wrongCorrected']), -(r['largestComponent']),
                -(r['maxOutlet']))

    passed = [r for r in rows if r['barPass']]
    selected = max(passed, key=rank) if passed else None
    guard_pass_rows = [r for r in rows if r['guardPass']]
    truth_bar_rows = [r for r in rows if r['truthBarPass']]
    recall_bar_rows = [r for r in rows
                       if r['recall81'] >= BAR['recall81Min']
                       and r['recall68'] >= BAR['recall68Min']]
    coverage_rows = [r for r in rows
                     if r['truthAccepted'] >= BAR['coverageTruthMin']]

    # Component scoring at the round-8 candidate setting
    # (minSh 2, dfCap 10, weight off) and best coverage row per component.
    reference = {}
    best_cov = {}
    for mode in MODES:
        mode_rows = [r for r in rows if r['subjectMode'] == mode]
        ref = next((r for r in mode_rows
                    if r['minSharedAnchors'] == 2 and r['dfCap'] == 10
                    and r['weightAnchors'] is False), None)
        reference[mode] = ref
        best_cov[mode] = max(mode_rows, key=rank) if mode_rows else None

    doc = {
        'review': 25, 'round': 10, 'branch': 'review25/best-combo',
        'sweepDesign': {
            'subjectModes': list(MODES),
            'caps': list(CAPS),
            'weights': list(WEIGHTS),
            'minSharedAnchors': list(MIN_SHARED),
            'placeVeto': True, 'excludeNonEvents': True,
            'rows': len(rows),
        },
        'truth': {
            'path': 'docs/event-2b-anchor-pairs-truth.json',
            'scoringSha256': truth_doc.get('sha256'),
            'attachmentSha256': truth_doc.get('attachment_sha256'),
            'counts': counts,
            'labelReconciliation': truth_doc.get('label_reconciliation'),
        },
        'bar': BAR,
        'limits': LIMITS,
        'baseMetrics': base_metrics,
        'rows': rows,
        'barPassCount': len(passed),
        'guardPassCount': len(guard_pass_rows),
        'truthBarPassCount': len(truth_bar_rows),
        'recallBarPassCount': len(recall_bar_rows),
        'coverageBarPassCount': len(coverage_rows),
        'barPassRows': passed,
        'selectedSetting': selected,
        'componentReferenceSetting': {
            'minSharedAnchors': 2, 'dfCap': 10, 'weightAnchors': False,
            'placeVeto': True, 'excludeNonEvents': True,
        },
        'componentReference': reference,
        'componentBestCoverage': best_cov,
        'anchorWiredBeforeDecision': bool(getattr(A, 'ANCHOR_WIRED', False)),
        'frozenAuditTruthSha256Expected':
            '05e037893163a8623c45c992d35e0e45561c83c1509dd6dfa8f99329b14e1264',
    }
    OUT_JSON.write_text(json.dumps(doc, indent=1, default=str) + '\n')
    lines = [
        '# Review 25 round 10: subject prominence sweep', '',
        'Truth file scored: `%s`' % doc['truth']['scoringSha256'], '',
        'Attachment SHA-256: `%s`' % doc['truth']['attachmentSha256'], '',
        'Counts: same_event %d, wrong %d, unclear %d.' % (
            counts['same_event'], counts['wrong'], counts['unclear']), '',
        'Truth label note: %s' % doc['truth']['labelReconciliation'], '',
        'Fixed wiring bar: coverage >= 100/163; strict precision >= 0.95 '
        '(same_event / accepted, unclear not proven); wrong <= 8; recall '
        '>= 34/81; recall68 >= 30/68; guard wrong <= 4, component <= 40, '
        'outlet <= 8, card gate bad 0.', '',
        'Rows: %d. Guard pass %d; truth bar pass %d; recall bar pass %d; '
        'coverage bar pass %d; **all-bar pass %d**.' % (
            len(rows), len(guard_pass_rows), len(truth_bar_rows),
            len(recall_bar_rows), len(coverage_rows), len(passed)), '',
        'Selected: ' + (json.dumps({k: selected[k] for k in (
            'subjectMode', 'minSharedAnchors', 'dfCap', 'weightAnchors',
            'truthAccepted', 'truthStrictPrecision', 'truthStrictPrecisionWholeSet',
            'truthWrongCount', 'truthUnclearCount', 'truthSameEvent',
            'truthWrongRefused', 'truthSameEventCost', 'recall',
            'recall68', 'wrongCorrected', 'largestComponent', 'maxOutlet',
            'cardGateBad')}) if selected else 'none'), '',
        'Component scoring at minSh 2 / dfCap 10 / weight off '
        '(place veto and non-event exclusion on):', '',
        '| Component | Accepted /163 | Coverage | same_event | wrong | '
        'unclear | Strict precision | Whole-set strict | Wrong refused | '
        'same_event cost | Recall /81 |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for mode in MODES:
        r = reference.get(mode) or {}
        lines.append(
            f"| {mode} | {r.get('truthAccepted',0)} | {r.get('truthCoverage',0)} | "
            f"{r.get('truthSameEvent',0)} | {r.get('truthWrongCount',0)} | "
            f"{r.get('truthUnclearCount',0)} | "
            f"{r.get('truthStrictPrecision',0)} | "
            f"{r.get('truthStrictPrecisionWholeSet',0)} | "
            f"{r.get('truthWrongRefused',0)} | "
            f"{r.get('truthSameEventCost',0)} | {r.get('recall','')} |")
    lines += ['', 'Best coverage row per component:', '',
              '| Component | Setting | Accepted /163 | Strict precision | '
              'Whole-set strict | wrong | unclear | wrong refused | '
              'same_event cost | Recall /81 | recall68 | Guard |',
              '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|']
    for mode in MODES:
        r = best_cov.get(mode) or {}
        setting = 'min%s cap%s weight%s' % (
            r.get('minSharedAnchors'), r.get('dfCap'),
            'on' if r.get('weightAnchors') else 'off')
        lines.append(
            f"| {mode} | {setting} | {r.get('truthAccepted',0)} | "
            f"{r.get('truthStrictPrecision',0)} | "
            f"{r.get('truthStrictPrecisionWholeSet',0)} | "
            f"{r.get('truthWrongCount',0)} | {r.get('truthUnclearCount',0)} | "
            f"{r.get('truthWrongRefused',0)} | {r.get('truthSameEventCost',0)} | "
            f"{r.get('recall','')} | {r.get('recall68','')}/{r.get('groups68','')} | "
            f"{'PASS' if r.get('guardPass') else 'FAIL'} |")
    lines += ['', 'All rows:', '',
              '| Mode | minSh | dfCap | Weight | Accepted truth | Coverage | '
              'same | wrong | unclear | Strict | Whole strict | Wrong refused | '
              'same cost | Recall /81 | Recall /68 | Guard wrong/comp/outlet/card | '
              'Guard | Truth bar | Recall bar | Bar |',
              '|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|---|---|']
    for r in rows:
        guard_nums = (f"{r['wrongCorrected']}/{r['largestComponent']}/"
                      f"{r['maxOutlet']}/{r['cardGateBad']}")
        recall_bar = bool(r['recall81'] >= BAR['recall81Min']
                          and r['recall68'] >= BAR['recall68Min'])
        lines.append(
            f"| {r['subjectMode']} | {r['minSharedAnchors']} | {r['dfCap']} | "
            f"{'on' if r['weightAnchors'] else 'off'} | {r['truthAccepted']} | "
            f"{r['truthCoverage']} | {r['truthSameEvent']} | "
            f"{r['truthWrongCount']} | {r['truthUnclearCount']} | "
            f"{r['truthStrictPrecision']} | {r['truthStrictPrecisionWholeSet']} | "
            f"{r['truthWrongRefused']} | {r['truthSameEventCost']} | "
            f"{r['recall']} | {r['recall68']}/{r['groups68']} | "
            f"{guard_nums} | {'PASS' if r['guardPass'] else 'FAIL'} | "
            f"{'PASS' if r['truthBarPass'] else 'FAIL'} | "
            f"{'PASS' if recall_bar else 'FAIL'} | "
            f"{'PASS' if r['barPass'] else 'FAIL'} |")
    OUT_MD.write_text('\n'.join(lines) + '\n')
    print('DONE rows', len(rows), 'bar_pass', len(passed), 'selected',
          json.dumps({k: selected[k] for k in (
              'subjectMode', 'minSharedAnchors', 'dfCap', 'weightAnchors',
              'truthAccepted', 'truthStrictPrecision', 'truthWrongCount',
              'recall', 'recall68')}) if selected else 'none', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
