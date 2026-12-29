import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
r = json.loads((ROOT / 'docs' / 'event-2b-report.json').read_text(encoding='utf-8'))
a = json.loads((ROOT / 'docs' / 'event-2b-audit-411-scored.json').read_text(encoding='utf-8'))
trend = json.loads((ROOT / 'docs' / 'event-2b-gate-trend.json').read_text(encoding='utf-8'))
rm = {
    'snapshot': r['snapshot']['updated'],
    'pairPrecisionFullAudit': a['pairPrecision'],
    'pairTrue': a['correctMerges'],
    'pairFalse': a['wrongMerges'],
    'pairTotal': a['fixedAuditRows'],
    'wrongPairCount': a['wrongMerges'],
    'realNewsRecallFixed84': r['doubleScore']['realNews']['recall'],
    'realNewsRecalled': r['doubleScore']['realNews']['recalled'],
    'realNewsGroups': r['doubleScore']['realNews']['groups'],
    'linkCoverage': r['linkCoverage']['event2b']['linkCoverage'],
    'correctMergeTargetMet': a['correctMerges'] >= 50,
    'recallTargetMet': r['doubleScore']['realNews']['recalled'] >= 40,
}
r['roundMetrics'] = rm
r['gateTrend'] = trend
r['auditScore']['pairPrecision'] = a['pairPrecision']
r['auditScore']['pairTrue'] = a['correctMerges']
r['auditScore']['pairFalse'] = a['wrongMerges']
r['auditScore']['pairTotal'] = a['fixedAuditRows']
r['auditScore']['wrongPairs'] = [
    {'cardId': x.get('cardA'), 'linkA': x['linkA'], 'titleA': x['titleA'], 'outletA': x['outletA'],
     'linkB': x['linkB'], 'titleB': x['titleB'], 'outletB': x['outletB'],
     'reason': 'pair links do not share an audit event group'}
    for x in a['rowsDetail'] if x['outcome'] == 'wrong_merge'
]
fails = []
legacy = r['table']['legacy']; cur = r['table']['event2b']
if cur['cardsWithTwoOutlets'] < legacy['cardsWithTwoOutlets']:
    fails.append(f"multi-outlet cards {cur['cardsWithTwoOutlets']} < legacy {legacy['cardsWithTwoOutlets']}")
if r['doubleScore']['realNews']['recall'] < 0.95:
    fails.append(f"real-news audit group recall on fixed 84-group file {r['doubleScore']['realNews']['recall']} ({r['doubleScore']['realNews']['recalled']} / {r['doubleScore']['realNews']['groups']}) < 0.95 (legacy {legacy['groupRecall']})")
if cur['articlePurity'] < legacy['articlePurity']:
    fails.append(f"article purity {cur['articlePurity']} < legacy {legacy['articlePurity']}")
if a['pairPrecision'] < 0.96:
    fails.append(f"full 411-pair audit precision {a['pairPrecision']} < 0.96")
if a['wrongMerges'] != 0:
    fails.append(f"full 411-pair audit wrong pairs {a['wrongMerges']} != 0")
if a['correctMerges'] < 50:
    fails.append(f"full 411-pair audit correct merges {a['correctMerges']} < 50")
if r['doubleScore']['realNews']['recalled'] < 40:
    fails.append(f"fixed 84-group recall {r['doubleScore']['realNews']['recalled']}/84 < 40/84")
if r['linkCoverage']['event2b']['linkCoverage'] < 0.6:
    fails.append(f"link coverage {r['linkCoverage']['event2b']['linkCoverage']} < 0.6")
r['gate'] = {
    'passed': not fails,
    'failures': fails,
    'rule': 'event2b real-news recall >= 0.95 on the fixed 84-group file; article purity >= legacy; full fixed 411-pair audit precision >= 0.96, >= 50 correct merges and 0 wrong pairs; link coverage >= 0.6; multi-outlet cards >= legacy multi-outlet cards on the one combined fixture',
}
(ROOT / 'docs' / 'event-2b-report.json').write_text(json.dumps(r, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')

# Rewrite the top Gate section of the committed report markdown from the JSON.
md_path = ROOT / 'docs' / 'event-2b-report.md'
md = md_path.read_text(encoding='utf-8') if md_path.exists() else ''
rest = md.split('## Review 5:', 1)
body_after = ('## Review 5:' + rest[1]) if len(rest) > 1 else ''
head = [
    f"# Stage 2B event engine report (one combined fixture, {r['snapshot']['updated']})", '',
    f"Snapshot: `{r['snapshot']['updated']}`, {r['snapshot']['articles']} articles, {r['snapshot']['legacyStories']} legacy stories. Every number below is offline from `{r['snapshot']['fixture']}`.",
    'The flag stays `legacy`; live cards still use the old engine. Stage 2 is not done; 2C is on hold.', '',
    '## Gate', '',
    f"Gate passed: **{r['gate']['passed']}**. Rule: {r['gate']['rule']}.", '',
    f"Failures: {', '.join(fails) if fails else 'none'}.", '',
    f"Numbers from this one snapshot: full fixed 411-pair audit precision {r['auditScore']['pairPrecision']} ({a['correctMerges']} correct merges, {a['wrongMerges']} wrong merges, {a['blockedCorrect']} correct pairs blocked); recall on the fixed 84-group file {r['doubleScore']['realNews']['recall']} ({r['doubleScore']['realNews']['recalled']} / {r['doubleScore']['realNews']['groups']}); link coverage {r['linkCoverage']['event2b']['linkCoverage']} ({r['linkCoverage']['event2b']['linksOnBiggestCorrectCard']} / {r['linkCoverage']['event2b']['expectedLinks']}); group recall all 86 {r['auditScore']['groupRecall']} ({r['auditScore']['recalledGroups']} / {r['auditScore']['multiArticleGroups']}); article purity {r['auditScore']['articlePurity']} vs legacy {r['table']['legacy']['articlePurity']}; multi-outlet cards {r['table']['event2b']['cardsWithTwoOutlets']} vs legacy {r['table']['legacy']['cardsWithTwoOutlets']}.", '',
    '### Gate metric trend (reviews 5, 6, 7, current)', '',
    '| Review | Full pair precision | Correct / total | Wrong pairs | Recall fixed 84 | Link coverage | Multi-outlet cards | Purity | Gate |',
    '|---|---:|---:|---:|---:|---:|---:|---:|---|',
]
for t in trend['reviews']:
    head.append(f"| {t['review']} | {t['pairPrecision']} | {t['pairTrue']} / {t['pairTotal']} | {t['wrongPairs']} | {t['realNewsRecall']} | {t['linkCoverage'] if t['linkCoverage'] is not None else 'n/a'} | {t['multiOutletCards']} | {t['articlePurity']} | {'pass' if t['gatePassed'] else 'fail'} |")
head.append(f"| current (8) | {a['pairPrecision']} | {a['correctMerges']} / {a['fixedAuditRows']} | {a['wrongMerges']} | {r['doubleScore']['realNews']['recall']} ({r['doubleScore']['realNews']['recalled']} / {r['doubleScore']['realNews']['groups']}) | {r['linkCoverage']['event2b']['linkCoverage']} | {r['table']['event2b']['cardsWithTwoOutlets']} | {r['table']['event2b']['articlePurity']} | {'pass' if not fails else 'fail'} |")
head += ['', f"Serving refusal: `{r['servingRefusal']['oneCodePath']}`. Gate passed read: {r['servingRefusal']['gatePassedRead']}. CI runs the refusal test always; the gate check fails only when `BREADTH_EVENT_ENGINE=event2b` and the gate fails, so a `legacy` push reports the gate and does not fail.", '', '']
md_path.write_text('\n'.join(head) + body_after, encoding='utf-8')
print(json.dumps(rm, indent=1))
print('FAILURES', fails)
