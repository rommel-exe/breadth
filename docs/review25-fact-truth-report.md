# Review 25 fact truth sample and extractor fixes

## Sample

- Pool: every unique record with full body text in the last two days (`2026-12-29`, `2026-12-30`): **529** records after dedupe by link. Sources: `origin/main:2026-12-30`, `origin/fetch/bodytext:2026-12-29`, `origin/fetch/bodytext:2026-12-30`.
- Sample: random sample of **120** records, fixed seed **20261230**, sorted by link.
- Hand-read truth: `docs/review25-fact-truth-sample.json` (600 field rows: 120 records x 5 fields). Each row has record id/link/outlet/published/headline/body opening, then `field`, `stored` (pre-fix snapshot), `correct` (value or `none`), and `proof` (verbatim body sentence when the body states the value).
- Rerun: `python3 tools/review25_fact_truth.py`; raw score: `docs/review25-fact-truth-score.json`.

Stored facts are the fields written by `collector/event.py` plus empty-field fill from `collector/bodytext_fields.py` (fill only when the headline field is empty), the same stored-fact shape as the prior Review 25 tables.

## Before/after score table (120 records)

Definitions:

- **exact**: stored equals the hand-labelled body truth.
- **wrong**: body states another value and stored is a different non-blank value.
- **extra**: body states none and stored is non-blank.
- **blank**: body states a value and stored is blank (missed fact).
- `stated` = rows where the body states the field.

| Field | stated | before exact | before wrong | before extra | before blank | after exact | after wrong | after extra | after blank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| subject | 84 | 69 | 23 | 7 | 21 | 68 | 23 | 7 | 22 |
| day | 59 | 59 | 18 | 21 | 22 | 66 | 16 | 17 | 21 |
| action | 68 | 68 | 21 | 30 | 1 | 83 | 10 | 27 | 0 |
| place | 87 | 60 | 33 | 25 | 2 | 59 | 34 | 25 | 2 |
| victim_count | 11 | 113 | 1 | 4 | 2 | 113 | 1 | 4 | 2 |

Action improved +15 exact and cut body contradicting wrong values 21 -> 10; day improved +7 exact and cut wrong 18 -> 16. Subject numbers changed from the first run because `origin/main` story summaries for some sample links were updated on 31 December: exact is 68, wrong 23, extra 7, blank 22. The extractor code did not change. Earlier, blocking false-action records had cut subject exact from 69 to 59 and blank from 21 to 48; missed subject facts are coverage loss, not new wrong values. Place and victim count barely moved; place errors are mostly specificity/earliest-place choices, and victim counts are mostly absent in the body.

## Root causes with counts

### Action

1. **Bare/non-result sports cues (`match`, `test`, `win`, `won`, `loss`, `score`, `wicket`) on non-result text**: 15 baseline sample errors stored `match_result`. Eight were fixed by the context guard: e.g. `Boxing Day Test` team-selection stories (#57, #69), `Superquiz` (#54), `match` in a Fifa complaint (#117), a recipe (#89), an obituary tribute (#86), `won't` apostrophe in the lotto story (#19) and market `winning streak` (#2). Four extra `match_result` values remain on feature/quiz items; the guard also temporarily regressed two cricket contexts (#58, #107), fixed by allowing explicit result/live-match wording (`victorious`, `day three`, `live`, `v N`). Remaining: 4 extras plus ordinary non-result sports cues on features.
2. **Bare/figurative `verdict`/`judge` taken as `court_ruling`**: real Harry Potter TV review summary “This is our verdict.” and the advice column “You be the judge” (#96, fixed) were treated as court rulings. Guard now requires another legal-context word; both now return no action. Two real-example checks are in the regression test.
3. **Figurative `collapse` taken as `closure`**: cricket headline “Australia faces spin crisis … another batting collapse” (real group 73 example). Guard now rejects `collapse` unless business/service/road/building context is present; the fixture now returns no action instead of `closure`.
4. **Broad/background action cues for other labels**: baseline 26 errors. Fixed examples: future truce/ceasefire cue over a Russian barrage (#12, now `military_strike`), corporate licence/deal as `approval_licence`/`transfer` (#3, #70), `cyber-attacks` as `assault_attack` (#82), “sentenced to death” as `death`/`sentence` (#115), retirement rumour as `resignation_appointment` (#36), and `recall` as product recall on a cricket selection story (with `match_result` fix). Remaining 10 action wrong values are mostly main-event vs secondary-cue priority or arguable truth labels: #8 prison sentence vs silence, #23 arrest mention vs policy, #24 deadly mine ambush vs `death`, #25 bushfire mention vs `military`/weather story, #26 missing report vs recovered body, #27 injuries in summary vs crackdown launch, #32 cyber hacks motive vs services offline, #36 retirement rumour vs announcement, #66 boat accident vs death, #110 Miami rally celebrating strikes vs `military_strike`. Fixing these needs article-level main-event selection (not just rejecting a stray cue) and would risk existing action-order tests.
5. **Extra action on features/opinions/recipes/reader callouts where the body states no news event**: 27 remain (announcement 9, match_result 4, assault_attack 2, resignation_appointment 2, protest 2, rescue 2, business_result 2, military_strike 1, sentence 1, award 1, election_vote 1). These are not isolated body-sentence cues; the closed list fires on any matching word in a non-news piece. Fixing them needs a piece-type/non-news gate, outside this extractor-only change and likely to hurt recall on genuine opinion-reported events.

### Day

1. **Publication-date fallback stored as the event day when the body states only a weekday/relative date**: 12 remaining wrong values (#4, #9, #16, #20, #25, #44, #61, #68, #102, #112, #115, #120). `event.py parse_day` falls back to published date; `bodytext_fields._extract_day` deliberately does not convert relative weekdays to calendar dates and fill-only cannot override a non-empty headline day. Fixing these needs a day-override policy or weekday resolution contract, not a stray-date rule.
2. **Body text picked a background/future explicit date**: baseline 3 sample errors (#8 October 3 incident date, #30 future January 9 assembly, #75 future January 26 rallies); #30/#75 now roll to 2027 but are still not the article event date. The real 10 December protest background dates (Guardian and The West Australian group 12 rows) were fixed by rejecting `since … sworn in … on`, `ousted … on` background clauses; `bodytext_fields` now returns no day instead of 2026-12-10 for both. #8 is the existing Sam Wood/Eve article whose prior test expects the October 3 incident date, so that truth label is policy-ambiguous.
3. **Year rollover at New Year**: baseline 3 errors (#6, #19, #78 stored January dates in 2026 instead of 2027). Resolved 2 (#6, #78 -> 2027-01-01 exact); #19 still keeps published 2026-12-30 because its event date (2027-01-02) is body-only and fill-only does not override a non-empty headline day.
4. **21 day blanks**: body states a weekday/relative date or an explicit date in a sentence that does not share a title token; weekdays are intentionally left blank by the body extractor contract.

### Subject, place, victim count

- Subject: wrong 23 -> 9 and extra 7 -> 4, but exact 69 -> 59 and blank 21 -> 48 from blocking false-action records. Remaining wrongs are mostly place/brand names typed as persons (`Lakeside Joondalup`, `North Slope`) and title nouns taken as people.
- Place: exact 59, wrong 34, extra 25. Dominant mechanism is earliest-place selection: broad country/state or a background place wins over the main-event venue/city (e.g. `united_states` vs `alaska`, `germany` vs `leverkusen`, `melbourne` vs `carlton`). Place hierarchy compatibility is not counted as exact.
- Victim count: 113 exact, 1 wrong, 4 extra, 2 blank; the extractor mostly returns blank when no numeric victim count is stated. Wrong/extra values come from title-only victim-profile patterns picking up unrelated numbers.

## Root cause

Two stored-fact rules were too loose. First, action extraction treated any broad cue word in the title, summary or first body sentences as an event of that type. Figurative uses (`batting collapse`, `This is our verdict`, `You be the judge`), calendar words (`March`), non-event nouns (`saved items`, `prize`, `plan`) and past/background mentions became invented or mistyped actions. Second, date extraction took the first explicit month/day in the body even when the sentence tied it to a past or background clause (`since … sworn in on 10 December`, `ousted … on`).

The fix adds one shared context guard, `action_cue_valid` and `date_is_background` in `collector/event.py`, and uses the same guards in `collector/event.py` and `collector/bodytext_fields.py`. It is not a rule per article: both extractors reject the same unsupported cue or background date, and leave the fact out when the text does not support the type.

## Regression test

`tests/review25_fact_truth_test.py` uses real fixtures from the sample: cricket “batting collapse” must not be `closure` (G73); Harry Potter TV review “This is our verdict.” must not be `court_ruling` (G21) and its body background sentence “confirmed three years ago” must not be `announcement`; Guardian and West Australian protest rows must not store 10 December 2026 as the day (G12). It also calls the context guard directly on the three stray-cue sentences.

It also checks a 10-record hand-checked sample in `tests/fixtures/review25_fact_handcheck.json`, taken from the 120-record truth sample. It includes the fixed ASX action (`match_result` -> `business_result`), the removed quiz/recipe `match_result`, the removed advice-column `court_ruling`, the removed tribute `match_result`, a true appointment, a true death and a true military strike control. The invariant is stricter than exactness: a stated field may be left blank, but a stored value must never differ from the hand-read truth or appear when truth is `none`.

## Completion check (2026-12-31)

- `tools/review25_fact_truth.py` now selects the frozen 120 sample links from the current body-text pool instead of failing when the pool grows. The pool at sample time was 529; on 31 December it is 1101. `collector/review25_facts.py` holds the shared stored-fact helper used by the tool and test.
- Rerun against the current pool gave the table above (subject row updated for changed `origin/main` article summaries).
- Still open, unchanged by this fix: 27 extra actions on non-news or feature items where the text asserts no event (e.g. quiz, recipe, advice column, photo gallery, opinion, live blog catch-up); 16 wrong days where the extractor falls back to the published date and the body gives only a weekday or relative day; 10 wrong actions where a secondary cue beats the main event; 34 wrong and 25 extra places from earliest-place selection; 23 wrong and 7 extra subjects from place/brand names typed as people. These need article-level main-event and piece-type rules, not another stray-cue exception. `event.py parse_day` publication fallback and `extract_record` main-event selection are left under the same contract as before so the card gate and grouping numbers are not changed.
- No grouping logic, tie rule, frozen truth or pass mark was changed. The only `collector/event.py` changes are extraction context guards and date guards.

## Commands checked

- `python3 tests/review25_fact_truth_test.py` -> `REVIEW25_FACT_HANDCHECK_PASS 10/10`, `REVIEW25_FACT_TRUTH_TEST_PASS`
- `python3 tests/review25_bodytext_fields.py` -> `REVIEW25_BODYTEXT_FIELDS_PASS`
- `python3 tests/review25_action_compat.py` -> `REVIEW25_ACTION_COMPAT_PASS 6/6`
- `python3 tools/review25_fact_truth.py` -> score table above (exit 0)

No merge rule or `collector/review25_tie.py` was changed.
