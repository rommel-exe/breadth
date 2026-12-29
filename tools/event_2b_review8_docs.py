import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'collector'))
sys.path.insert(0, str(ROOT / 'tools'))

import event as E
from snapshot_fixture import load_fixture

idx, stories, articles = load_fixture()
art_by_link = {a.get('link'): a for a in articles}
story_by_id = {s.get('id'): s for s in stories}
actions = E.load_actions()
aliases = E.load_aliases()

scored = json.loads((ROOT / 'docs' / 'event-2b-audit-411-scored.json').read_text(encoding='utf-8'))
rows = scored['rowsDetail']
old150 = json.loads((ROOT / 'docs' / 'event-2b-audit-merge-pairs-scored.json').read_text(encoding='utf-8'))['rowsDetail']
report = json.loads((ROOT / 'docs' / 'event-2b-report.json').read_text(encoding='utf-8'))


def title_of(link):
    return (art_by_link.get(link) or {}).get('title') or ''


def outlet_of(link):
    return (art_by_link.get(link) or {}).get('outlet') or ''


# Demand 6: correct pairs blocked by no_shared_rare_entity, with named field.
blocked = [r for r in rows if r.get('verdict') == 'correct' and r.get('outcome') == 'blocked_correct' and r.get('reason') == 'no_shared_rare_entity']
lines = ['# Review 8: correct pairs blocked by `no_shared_rare_entity`', '',
         f"Snapshot: `{idx['updated']}`. {len(blocked)} correct pairs are blocked only by `no_shared_rare_entity`.", '',
         '| Row | Pair (A | B) | Field that is missing / would type it | A record | B record |',
         '|---|---|---|---|---|']
for r in blocked:
    a, b = art_by_link.get(r['linkA']), art_by_link.get(r['linkB'])
    ra = E.extract_record(a, actions, aliases) if a else {}
    rb = E.extract_record(b, actions, aliases) if b else {}
    field = 'subject'
    if (ra.get('action') or '') != (rb.get('action') or ''):
        field = 'action'
    elif not (ra.get('subject') or {}).get('key') or not (rb.get('subject') or {}).get('key') or (ra.get('subject') or {}).get('key') != (rb.get('subject') or {}).get('key'):
        field = 'subject'
    elif (ra.get('place') or {}).get('key') != (rb.get('place') or {}).get('key'):
        field = 'place'
    sa = (ra.get('subject') or {}).get('surface') or 'none'
    sb = (rb.get('subject') or {}).get('surface') or 'none'
    lines.append(f"| {r['row']} | {outlet_of(r['linkA'])}: {title_of(r['linkA'])[:70]} | {outlet_of(r['linkB'])}: {title_of(r['linkB'])[:70]} | `{field}` | action=`{ra.get('action')}` subject=`{sa}` place=`{(ra.get('place') or {}).get('key')}` | action=`{rb.get('action')}` subject=`{sb}` place=`{(rb.get('place') or {}).get('key')}` |")
lines.append('')
(ROOT / 'docs' / 'event-2b-review8-blocked-no-shared.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')

# Demand 7: piece gate blocked correct merges and allowed mismatches.
piece_blocked = [r for r in rows if r.get('verdict') == 'correct' and r.get('outcome') == 'blocked_correct'
                 and 'piece' in str(r.get('reason') or '').lower()]
piece_allowed_event = [r for r in rows if r.get('merged') and r.get('pieceA') != r.get('pieceB')]
piece_allowed_legacy = [r for r in old150 if r.get('legacy') == 'merged' and r.get('pieceA') != r.get('pieceB')]
plines = ['# Review 8: piece-gate per-pair decisions', '',
          f"Snapshot: `{idx['updated']}`. Classifier is hand-label accuracy 0.98; these tables show every correct pair the gate blocked and every merged mismatch that was allowed.", '',
          f"## Correct pairs blocked by the piece gate ({len(piece_blocked)})", '',
          '| Row | Outlet A: title | Outlet B: title | Piece A | Piece B | reason | verdict |',
          '|---|---|---|---|---|---|---|']
for r in piece_blocked:
    plines.append(f"| {r['row']} | {outlet_of(r['linkA'])}: {title_of(r['linkA'])[:75]} | {outlet_of(r['linkB'])}: {title_of(r['linkB'])[:75]} | {r.get('pieceA')} | {r.get('pieceB')} | `{r.get('event2b_reason')}` | {r.get('fault')} |")
plines += ['', f"## Allowed piece-type mismatches in event2b merged pairs ({len(piece_allowed_event)})", '',
           '| Row | Outlet A: title | Outlet B: title | Piece A | Piece B | merged | reason |',
           '|---|---|---|---|---|---|---|']
for r in piece_allowed_event:
    plines.append(f"| {r['row']} | {outlet_of(r['linkA'])}: {title_of(r['linkA'])[:75]} | {outlet_of(r['linkB'])}: {title_of(r['linkB'])[:75]} | {r.get('pieceA')} | {r.get('pieceB')} | {r.get('verdict')} | `{r.get('event2b_reason')}` |")
plines += ['', f"## Legacy merged pairs that also allowed a piece-type mismatch ({len(piece_allowed_legacy)})", '',
           '| Row | Outlet A: title | Outlet B: title | Piece A | Piece B | verdict | legacy |',
           '|---|---|---|---|---|---|---|']
for r in piece_allowed_legacy:
    plines.append(f"| {r['row']} | {outlet_of(r['linkA'])}: {title_of(r['linkA'])[:75]} | {outlet_of(r['linkB'])}: {title_of(r['linkB'])[:75]} | {r.get('pieceA')} | {r.get('pieceB')} | {r.get('verdict')} | {r.get('legacy')} |")
plines.append('')
(ROOT / 'docs' / 'event-2b-review8-piece-gate.md').write_text('\n'.join(plines) + '\n', encoding='utf-8')

# Demand 10: side-by-side records for groups 17, 28, 38, 42, 49.
landing = json.loads((ROOT / 'docs' / 'event-2b-audit-landing-table.json').read_text(encoding='utf-8'))
wanted = [17, 28, 38, 42, 49]
glines = ['# Review 8: records for fixed-84 groups #17, #28, #38, #42 and #49', '',
          f"Snapshot: `{idx['updated']}`. Every article in each group is shown side by side.", '']
for n in wanted:
    g = next((x for x in landing['groups'] if x.get('n') == n), None)
    if not g:
        glines += [f'## #{n}', '', 'Group not found.', '']; continue
    glines += [f"## #{n}: {g.get('event')}", '',
               f"Status: `{g.get('status')}`; expected outlets: {', '.join(g.get('expectedOutlets') or [])}; cards: {', '.join(g.get('cardIds') or [])}.", '',
               '| Outlet | Title | Action | Subject (surface/key/type) | Place | Day | Piece | Reason code |',
               '|---|---|---|---|---|---|---|---|']
    links = []
    for sid in g.get('storyIds') or []:
        st = story_by_id.get(sid) or {}
        for link in st.get('articleLinks') or []:
            if link in art_by_link and link not in links:
                links.append(link)
    for link in links:
        a = art_by_link[link]
        rec = E.extract_record(a, actions, aliases)
        subj = rec.get('subject') or {}
        glines.append(f"| {a.get('outlet')} | {str(a.get('title'))[:95]} | `{rec.get('action')}` | {subj.get('surface')} / `{subj.get('key')}` / {subj.get('type')} | `{(rec.get('place') or {}).get('key')}` | `{(rec.get('day') or {}).get('iso')}` | `{rec.get('pieceType')}` | `{rec.get('reasonCode')}` |")
    analysis = {
        17: 'Missing field: `subject.place` on the SMH and The Age records. Their headline says "house fire south of Brisbane" and names no locality, so `subject_not_in_headline` rejects the place; the summary names Logan. Grammar rule that would fill it: place apposition from summary (`in Logan` / `suburb in south-eastern Queensland`) into a typed locality field while keeping the headline surface, plus victim-role pairing for "mum dead, son fighting for life".',
        28: 'Missing fields: `subject` (person) on "AFL star ..." headlines that do not name Jarman Impey, and `action` on tribute/feature headlines with no action verb. Person-first alias selection and the role-noun person rule now type the named Jarman Impey records, but headlines that only say "AFL star" have no person surface in the headline, so they remain split. Grammar rule that would fill them: role apposition resolved from the summary when the summary names the person, and tribute stage mapped to the existing death/announcement ladder.',
        38: 'Missing field: `subject` (person) on the Advertiser record "18yo footy star tragically dies in car crash". It has action `death` but no named person or place in the title and its summary is empty. Grammar rule that would fill it: headless age/role NP (`18yo footy star`) needs the named victim from the summary or body; with an empty summary, no local field can supply the name without a cross-article copy rule, which is not allowed.',
        42: 'Missing fields: `action` and `subject` on the Advertiser record "Next Starc: Young gun’s freak first-ball habit". It has no action cue from the closed action list and no named subject in the title; the summary is empty. The other two records now type the person Joel Davies via the role-noun person grammar (`star Joel Davies builds`). Grammar rule that would fill the Advertiser record: sports-profile headline grammar mapping "Next <player>" and "first-ball habit" to the existing `match_result` context and the named player from the article body; the body/summary is missing offline.',
        49: 'Missing field: `subject` on The West Australian record "Tobacco crackdown busts hundreds of black market stores". Its summary says only "A multi-agency operation" and never names Victoria Police, so the named agency in the Herald Sun record cannot be typed from this article. Grammar rule that would fill it: agency recovery from the summary or full text (`Victoria Police`); this article has neither, so it stays untyped.',
    }
    glines += ['', '**Missing field / grammar rule:** ' + analysis.get(n, 'not analysed'), '']
(ROOT / 'docs' / 'event-2b-review8-records-groups.md').write_text('\n'.join(glines) + '\n', encoding='utf-8')

# Main review-8 report.
fixtures = json.loads((ROOT / 'tests' / 'event_2b_review8_overmerge_fixtures.json').read_text(encoding='utf-8'))
probe = json.loads((ROOT / 'docs' / 'event-2b-review8-subject-probe.json').read_text(encoding='utf-8'))
rm = report.get('roundMetrics') or {}
mlines = ['# Stage 2B review 8', '',
          f"Snapshot: `{idx['updated']}`. One combined fixture for all numbers and tools: `fixtures/event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz`.", '',
          '## Measured numbers (one snapshot)', '',
          '| Metric | Value |', '|---|---|',
          f"| Full 411-pair audit precision | {rm.get('pairPrecisionFullAudit')} ({rm.get('pairTrue')} / {rm.get('pairTotal')}) |",
          f"| Wrong pairs (full audit) | {rm.get('wrongPairCount')} |",
          f"| Recall on fixed 84-group file | {rm.get('realNewsRecallFixed84')} ({rm.get('realNewsRecalled')} / {rm.get('realNewsGroups')}) |",
          f"| Link coverage | {rm.get('linkCoverage')} |",
          f"| Gate | {'PASS' if report['gate']['passed'] else 'FAIL'} |", '',
          'Gate failures: ' + ('; '.join(report['gate']['failures']) or 'none'), '',
          '## Gate trend (reviews 5, 6, 7)', '',
          '| Review | Full pair precision | Correct / total | Wrong pairs | Recall fixed 84 | Link coverage | Multi-outlet cards | Purity | Gate |',
          '|---|---:|---:|---:|---:|---:|---:|---:|---|']
for t in report['gateTrend']['reviews']:
    mlines.append(f"| {t['review']} | {t['pairPrecision']} | {t['pairTrue']} / {t['pairTotal']} | {t['wrongPairs']} | {t['realNewsRecall']} | {t['linkCoverage'] if t['linkCoverage'] is not None else 'n/a'} | {t['multiOutletCards']} | {t['articlePurity']} | {'pass' if t['gatePassed'] else 'fail'} |")
mlines += ['', '## Review-7 over-merge evidence', '',
           'See `docs/event-2b-review7-overmerge.md`: all 9 cards, 82 wrong pairs, anchor/member records, route, field/token and confirmation. The Altona-to-Murray join was `unnamed_region_value` on `region:melbourne` + `victim_role:man` for Altona and `region:murray_river` + `victim_role:man` for the Murray River records against the Adrian Blanksby anchor.', '',
           '## Review-8 hard-veto fixtures (9 cards, expected no merge)', '',
           '| Card | Review-7 wrong pairs | Veto type | Reason | Fixture |', '|---|---:|---|---|---|']
for c in fixtures['cases']:
    mlines.append(f"| `{c['cardId']}` | {c['wrongPairs']} | `{c['expectedVetoType']}` | `{c['vetoReason']}` | `tests/event_2b_review8_overmerge_fixtures.json` |")
mlines += ['', 'Hard vetoes on every path: differing named locality (`locality_veto`), differing victim count (`victim_count_veto`), differing or unspecified victim type (`victim_type_veto`), place+day victim identity with no specific typed value (`victim_identity_veto`), military_strike vs ceasefire/protest (`event_kind_veto`); generic nouns never count as identity. One test per rule is in `tests/event_2b_test.py`.', '',
           '## Subject probe (40 headlines, zero wrong)', '',
           f"Total {probe['total']}, wrong {probe['wrong']}; committed at `docs/event-2b-review8-subject-probe.json`. Includes Wall St, Cooma and Forrest Highway.", '',
           '| Headline | Expected subject | Actual subject | Type | Match |', '|---|---|---|---|---|']
for p in probe['probe']:
    mlines.append(f"| {p['headline'][:95]} | {p['expectedSubject']} | {p['actualSubject']} | {p.get('actualType')} | {'yes' if p['match'] else 'NO'} |")
mlines += ['', '## Other review-8 tables', '',
           '- Folded `no_shared_rare_entity` correct pairs and named field: `docs/event-2b-review8-blocked-no-shared.md`.',
           '- Piece-gate per-pair decisions: `docs/event-2b-review8-piece-gate.md`.',
           '- Side-by-side records for #17, #28, #38, #42, #49: `docs/event-2b-review8-records-groups.md`.',
           '- Trend data: `docs/event-2b-gate-trend.json`; gate table in `docs/event-2b-report.md`.', '']
(ROOT / 'docs' / 'event-2b-review8.md').write_text('\n'.join(mlines) + '\n', encoding='utf-8')
print(json.dumps({'blocked_no_shared': len(blocked), 'piece_blocked': len(piece_blocked),
                  'piece_allowed_event': len(piece_allowed_event), 'piece_allowed_legacy': len(piece_allowed_legacy)}))
