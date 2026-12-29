#!/usr/bin/env python3
"""Check that the 2A audit reconciliation outputs are present and consistent."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    jpath = ROOT / 'docs' / 'event-2a-reconciliation.json'
    mpath = ROOT / 'docs' / 'event-2a-reconciliation.md'
    assert jpath.exists(), 'docs/event-2a-reconciliation.json missing'
    assert mpath.exists(), 'docs/event-2a-reconciliation.md missing'
    r = json.loads(jpath.read_text(encoding='utf-8'))
    assert r['sample']['auditStories'] == 120
    assert r['sample']['overlapWithOurLabels'] == 89
    assert r['sample']['auditOnly'] == 31
    assert len(r['disagreements']) == 9
    assert r['purityDisagreements'] == 7
    assert r['splitOmissions'] == 2
    c = r['corrected']
    assert c['articles'] == 554
    assert c['sameEventPairs'] == 3437 and c['articlePairs'] == 3568
    assert c['pairPrecision'] == 0.9633
    assert c['pureArticles'] == 536 and c['wrongArticles'] == 18
    assert c['articlePurity'] == 0.9675
    assert c['impureCards'] == 11 and c['multiOutletCards'] == 80
    assert c['multiArticleGroups'] == 76 and c['splitGroups'] == 10
    assert c['groupRecall'] == 0.8684
    md = mpath.read_text(encoding='utf-8')
    for needle in ['Purity disagreements (7)', 'Split-list disagreements (2 clusters)',
                   'Corrected reconciled scores', '0.9633', '0.8684', '0.9675']:
        assert needle in md, f'missing in reconciliation md: {needle}'
    # Reproducibility check when the audit snapshot is cached locally.
    cache = Path('/tmp/live_cache')
    if (cache / 'index.json').exists():
        with tempfile.TemporaryDirectory() as td:
            out_j = Path(td) / 'r.json'
            out_m = Path(td) / 'r.md'
            subprocess.run([sys.executable, str(ROOT / 'tools' / 'event_2a_reconcile.py'),
                            '--cache', str(cache), '--out-json', str(out_j), '--out-md', str(out_m)],
                           check=True, capture_output=True, text=True)
            r2 = json.loads(out_j.read_text(encoding='utf-8'))
            assert r2['corrected']['pairPrecision'] == c['pairPrecision']
            assert r2['corrected']['groupRecall'] == c['groupRecall']
            assert r2['corrected']['articlePurity'] == c['articlePurity']
    print('PASS event_2a_reconcile_test')


if __name__ == '__main__':
    main()
