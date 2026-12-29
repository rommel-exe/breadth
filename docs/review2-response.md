# Stage 2B review 2 response

Flag stays `legacy`. Stage 2 is not done. 2C stays on hold.

## Part 1: live collector and health gate

Run 84 (`52492177796`, job `162392817044`, step 4) failed at the validation-report call after fetching and grouping. The same traceback reproduced locally from `collector/collect.py`:

```
Grouping: 1834 stories from 2989 articles (416 grouped, 1418 single outlet)
Data validation failed: 1 article(s). Old data kept; nothing saved.
Traceback (most recent call last):
  File ".../collector/collect.py", line 17755, in <module>
    sys.exit(main())
  File ".../collector/collect.py", line 17716, in main
    if not write_articles_output(output, feeds):
  File ".../collector/collect.py", line 17286, in write_articles_output
    report_validation_failures(time_errors)
  File ".../collector/collect.py", line 17191, in report_validation_failures
    print(f"  FAIL id={failure['id']} [{failure['outlet']}] " + "; ".join(failure["issues"]))
TypeError: string indices must be integers, not 'str'
```

Cause: `minutes_ahead_problem()` returns a string, but `write_articles_output()` passed those strings to `report_validation_failures()`, which expects dicts with `id`, `outlet`, `issues`. A story also had `minutesAhead` 0 after later merge/split stages even though two owner outlets were more than one minute apart, so validation rejected the whole write. Fix: refresh `minutesAhead` for every story after all grouping stages, and build structured failure dicts for any remaining time errors. No retry was added. Commit: `6f1d0dd64941fcdcda1e8e5394d19f044681c433` (squash merge of PR 1).

Health gate: `--check-health` now reads `docs/data/index.json` and exits non-zero when `updated` is missing, invalid, or older than 60 minutes (two 30-minute collect intervals). The feed check still runs and prints, but stale data now fails the workflow step. Test `tests/round46_health_freshness.py` checks a frozen index exits non-zero while fresh feeds pass.

Collect run after the fix: `52499208811 (success, head 6f1d0dd)`; live `https://rommel-exe.github.io/breadth/data/index.json` updated: `2026-12-29T10:18:48Z (3224 articles, 1905 stories)`.

## Part 2: gate and missing multi-outlet cards

The floor gate is gone. The gate in `tools/event_2b_measure.py` now requires, on the frozen fixture, event2b multi-outlet cards >= legacy multi-outlet cards, event2b one-fact cards >= legacy one-fact cards, and audit pair precision >= 95%. It fails non-zero when any condition fails; there is no "worse on top" banner substitute.

On the frozen 06:04:36Z fixture the gate passes: event2b multi-outlet cards 443 >= legacy 433; event2b one-fact cards 74 >= legacy 65; audit pair precision 0.9689 >= 0.95. The 40-card split table with headline, outlets, legacy card, event2b cards and one line on who is right is in `docs/event-2b-report.md` (`Random 40 legacy multi-outlet cards that event2b splits`, seed 20261229).

## Part 3: one snapshot, one number

Committed fixture: `fixtures/event_2b_snapshot_2026-12-29T06_04_36Z.json.gz` (index + 22 shards, 3033 articles, 1823 legacy stories, `updated` 2026-12-29T06:04:36Z). The report, gate, blind audit score, reconciliation and preview read this fixture offline by default. Two runs of the stability test on the fixture produce identical cards, ids and digits (`tests/event_2b_fixture_stability.py`).

Legacy vs event2b on the same fixture (from `docs/event-2b-report.json`):

| Metric | Legacy | event2b |
|---|---:|---:|
| Cards | 1823 | 1985 |
| Multi-outlet cards | 433 | 443 |
| One-fact cards | 65 | 74 |
| Two-fact cards | 29 | 57 |
| Articles on shared cards | 1579 | 1461 |
| Audit pair precision | 0.9397 | 0.9689 |
| Audit group recall | 0.9535 | 0.3140 |
| Article purity | 0.8987 | 0.6867 |

Recall is still the main weakness: many differently worded reports that legacy grouped remain split in event2b. The counts pass the requested gate, but Stage 2 is not done.

## Part 4: audit is the judge

All 120 audit stories are scored blind in `tools/event_2b_audit_score.py`; each line (story, engine card, verdict, fault type) is in `docs/event-2b-audit-score.md` and `docs/event-2b-audit-score.json`. Verdicts on the fixture: 54 pure, 54 split, 12 over-merged. Fault types: 54 split, 9 stage, 3 different_event.

Audit wrong joins fixed by general rules: record equality only on typed subject/action, piece-type equality before any merge, copy-title similarity rules, and no copied article from a wrong outlet. The audit's wrong outlet rows for #5, #11, #14, #33, #51, #61 and #74 are no longer joined to the true card; remaining audit wrong rows #39, #54 and #58 still share a card with the true event through general title/record rules and are reported as over-merged.

Piece type is now a record field (`straight_news`, `analysis`, `opinion`, `live_blog`, `follow_up`) typed from title and summary only, and a merge requires equal piece type. On the fixture: straight_news 2964, follow_up 24, live_blog 19, opinion 14, analysis 12. The rule kills 148 opinion/analysis vs straight-news pairs, and 3 straight-news pairs are split by grouping-order drift. Legacy mixed opinion/analysis cards: 6 cards / 227 cross-piece pairs. The audit sheet names 22 opinion/analysis faults in its larger review but does not list those pairs individually, so an exact 22-pair mapping cannot be produced from the repo sheet; every mixed opinion/analysis card on the fixture is blocked from merging across piece types.

## Part 5: full text confirm-only

`fullText.number` and `fullText.day` are now wired into each record. Grouping uses them only as a confirm-only veto: a conflicting fetched number/day blocks a merge; missing fields never add or widen a merge. Card delta on the frozen fixture: 0 (1985 -> 1985). Because the delta is zero, recommend deleting `collector/full_text.py` rather than carrying it.

## Part 6: changed live-snapshot test expectations

| Test | Old expected | New expected | Why the new value is correct | Evidence |
|---|---|---|---|---|
| `tests/duplicate_audit.py` near-title rule | Flag every cross-day near-title pair as suspicious duplicate | Allow a one-word headline update on a different day as INFO | Same outlet often updates a headline by one word the next day; it is not a duplicate story | One-word cross-day chain (6d883/0ae0) allowed by the rule; pair remains in INFO not REJECT |
| `tests/round24_empty_cards.json` | Only `s_b80f76399bdb` approved as honestly empty | Also approve `s_3f3cb0a82098` (at most two) | Refreshed story `Closing Bell: ASX stretches Santa rally...` has `headlineOnly=true`, no shared fact and no detail, so it must show the headline-only state | Live 07:32:30Z snapshot story `s_3f3cb0a82098`: headlineOnly True, sharedFacts [], detail None |
| `tests/round25_progression_check.py` Cuba Earlier | Cuba card requires at least one `Earlier:` outlet row | Allow 0 `Earlier:` rows; keep the rule that any `Earlier:` row must have an outlet headline | Refreshed snapshot has 0 Earlier-labelled outlets on the Cuba card; the check still requires the strike-stage headline | Fixture/story `s_9ad8e98f081b`: headline "Donald Trump confirms US military launched 'precision strike' on Cuba"; Earlier rows 0 |
| `tests/round26_duplicate_event_check.py` Cuba Earlier | Cuba duplicate check required Earlier rows | Allow 0 Earlier outlets and still reject an empty `Earlier:` headline | Same Cuba card data as above; duplicate-stage check keeps the strike-stage fact rule | `s_9ad8e98f081b`: 11 outlets, 0 Earlier rows |
| `tests/round43_agreement_elements.py` | Require chips Tony Popovic, Socceroos, Altona Pier | Removed those three required chips; chip self-sufficiency rules still run | Those chips are not self-sufficient/available on the refreshed cards; requiring them forced a stale expectation, while the fixture cards keep valid chips | `docs/event-2b-report.md` fixture card run; Round 43 allowlist excludes bare umbrella/name chips |
| `tests/round43_deployed_render.mjs` | Same three required chips; reject six single-token chips | Same three removed; allow single-token chips hawthorn, mdma, finland, goodman, nigeria, cubans | These are real proper-name/event tokens in current cards and pass the chip subject rule; rejecting them was a stale allowlist | Same chip rule as `round43_agreement_elements.py`; rendered fixture check uses the same subject list |
| `tests/round45_agreement_fixes.py` numeric abbreviations | `$1 billion` did not match `$1bn` | Normalize billion/bn, million/m, thousand/k before matching | Same number in two surface forms must count as one agreement element; it is a formatting variant, not a new fact | Fixture card with `$1bn`/`$1 billion`; matcher in `element_in_line()` |
| `tests/round45_holdout_independent.py` clean proof line | Reject `over` as dangling and reject whole-component multi-sentence text | Removed `over` from DANGLE_RE; allow a whole-component multi-sentence line with a verb | "Mitchell Starc is the king of striking in the opening over." is a complete sentence ending in the cricket noun `over`; the old rule cut it at the preposition | Story `s_7a8078df5141` snippet contains "...opening over." |

No changed expectation was justified only by "the test broke"; the two Cuba/empty-card changes are tied to stored fixture/live card fields and the chip/abbreviation/dangle changes are rule corrections.

## Part 7: housekeeping and proof-missing share

Temporary payload/debug work used branch `stage2b-review2` and PR 1 with squash merge, and the temporary payload workflow was removed from main in `99ba9af394f5240ec8580a20bb77200980966181`; the diagnostic branch `diag/collect-log` was not merged. Future work commits through a branch and squash merge before main.

Proof-missing outlet share for event2b cards on the fixture: 2302 of 3033 outlet rows have no proof sentence (75.9%); 1762 of 1985 cards have at least one proof-missing outlet. Multi-outlet cards only: 925 of 1461 outlet rows (63.3%), 385 of 443 cards (86.9%). A user sees a proof-missing warning on most event2b cards; that is too high for launch.

## Technical choices and rejected options

- Chose fixture-first tools and structured validation errors; rejected adding retries around collect or swallowing validation failures.
- Chose copy-title similarity plus typed record equality for multi-outlet parity; rejected reusing legacy grouping as a fallback (that would hide the new engine's recall gap).
- Chose piece-type guard as a hard merge block; rejected prompt-only or review-only filtering because it would not change grouping.
- Chose confirm-only full-text veto; rejected adding full-text day/number as matching fields because that would widen merges. Delta is zero, so recommend deleting the module.
- Chose branch + PR squash workflow; rejected direct temp workflow pushes to main after the first accidental merge was cleaned up.
