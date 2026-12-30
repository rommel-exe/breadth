# Review 25 tightened evidence-tie rule and guard attempts

Rule: `collector/review25_tie.py`. Probes: `tools/review25_tie_probe.py` (18 groups) and `tools/review25_tie_guard.py` (global attempts). Tests: `tests/review25_tie_rule.py`. Frozen truth: `docs/event-2b-pair-truth-frozen-2026-12-31.json`. Corpus: 3,115 fixture articles. The engine merge rule is unchanged. Not stage done.

## Tightened tie definition

A tie only counts when all of these hold:

1. **Type**: rare person full name (2+ name parts, not place/team/work/org/category words), street address, venue, company/org legal name, or number plus its unit such as `31 officers wounded`. Title-like strings are rejected by explicit named lists (`WORK_TITLE_STARTS`, `HEADLINE_FRAGMENT_EXCLUSIONS`, `NON_PERSON_NAME_TOKENS`, whole normalized article title).
2. **Corpus rarity**: the string is counted on all 3,115 fixture articles (`CorpusIndex.article_count`). The corpus count and fan-out pair count are printed for every tie that fires or is dropped.
3. **Fan-out cap**: a tie is dropped when it appears in more than 2 records (`tie_records > 2`; fan-out pairs = `N*(N-1)/2`, printed). A tie can join only one pair.
4. **No chaining**: `filter_no_chain` accepts one tie link only between two untouched single-record cards; a third record cannot enter on a tie alone. A rejected link prints `chain_tie_component`, `component_records>2` or `same_component`.
5. **Shared subject alone excluded**: a tie equal to the whole shared subject field is dropped as `shared_subject_field_alone`.
6. Hard vetoes and action/day rules remain as before (tested action table or tie; stage day window or 2-day tie window; hard veto stays hard).

## Attempt table

Metrics for A2-A4 use the same truth-first checker counter as the verify tool (truth row where present, checker verdict for truth-absent pairs); `unlabelled` is checker-unlabelled merged pairs; outlet is the single publication outlet, not owner group. A1 is the previous report's row (its old guard used owner-group outlet counting and truth-row wrong counting).

| Attempt | Change | Global pairs | Frozen wrong | Unlabelled | Largest component | Max outlet in component | Guard |
|---|---|---:|---:|---:|---:|---:|---|
| A1 | Old rule (previous report) | 28,960 | 6* | 27,800* | 218 | 108* | FAIL |
| A2 | Corpus rarity <=20 articles + strict person/company/venue/address/number categories + work-title/headline/shared-subject exclusions; chaining allowed | 17,576 | 3,713 | 11,940 | 163 | 28 | FAIL (wrong, component, outlet) |
| A3 | Add fan-out cap <=2 records (`tie_records>2` dropped); chaining allowed | 1,987 | 4 | 218 | 22 | 7 | PASS |
| A4 | Add one-link no-chaining, max tie component 2 records | **1,911** | **4** | **161** | **22** | **7** | **PASS** |

A4 detail: 99 candidate record pairs; 24 accepted links, 18 rejected links. The 22-record largest component and outlet 7 are existing baseline cards; tie-touched components are at most 2 records and outlet 1. A4 adds **0 new wrong pairs**: frozen wrong is the head baseline 4. Limits: wrong 4<=4, largest 22<=40, max outlet 7<=8. The guard tool exits 0 on A4.

## Per-group tie counts (corpus = 3,115 articles)

Format: `tie value — corpus articles / fan-out pairs — outcome`. Lost groups have no qualifying tie.

| Group | Corpus-proved ties and counts | Outcome |
|---:|---|---|
| G1 | none | lost |
| G3 | dropped `sam wood` — 4 / 6 — `tie_records=4>2` | lost |
| G4 | none | lost |
| G12 | dropped `100 people` — 4 / 6; `benjamin netanyahu` — 6 / 15 — both `tie_records>2` | lost |
| G13 | none | lost |
| G20 | dropped `$11m` — 5 / 10 — `tie_records=5>2` | lost |
| G21 | dropped `harry potter` — 13 / 78 — `work_title_start:harry potter and the philosophers stone`; 12 other names — 3-7 / 3-21 — `tie_records>2` | lost, G21 dropped entirely and is safe |
| G30 | none | lost |
| G38 | none | lost |
| G42 | none | lost |
| G49 | fired `50 suburbs` — 2 / 1 — accepted | **WON** |
| G56 | none | lost |
| G58 | dropped `alan rickman` — 4 / 6; `harry potter` — 13 / 78 (work title); `jk rowling` — 6 / 15; `paapa essiedu` — 7 / 21 | lost |
| G59 | fired `bo bragason` — 2 / 1; `king rhoam` — 2 / 1; `princess zelda` — 2 / 1; `sam neill` — 2 / 1; `uli latukefu` — 2 / 1 — accepted | **WON** |
| G69 | none | lost |
| G72 | none | lost |
| G73 | none | lost |
| G75 | fired `cedric doumbe` — 2 / 1 but rejected by no-chain `component_records=4>2`; dropped `jake paul` — 9 / 36 — `tie_records=9>2` | lost |

## Group result

- Tightened rule still wins **2 of 18**: G49 and G59. Both add 1 unlabelled pair each, no wrong pair; group guard PASS.
- Loses **16 of 18**: G1, G3, G4, G12, G13, G20, G21, G30, G38, G42, G56, G58, G69, G72, G73, G75.
- **G21**: dropped out entirely. The `Harry Potter` tie is excluded as a work-title start (13 articles, fan-out 78), and all person names have fan-out above 2. G21 adds no pair and no wrong pair; it is safe.
- Groups needing a tie the corpus cannot prove rare are lost: G3 (`sam wood` 4 articles), G20 (`$11m` 5), G58 (`jk rowling` 6, `paapa essiedu` 7, `harry potter` 13), G75 (`jake paul` 9; `cedric doumbe` is rare but chaining would make a 4-record component). G12, G21 also have only non-rare ties.

## Checks and head

All test files pass, including `REVIEW25_TIE_RULE_PASS` (corpus rarity/fan-out, work-title exclusion, shared-subject-alone exclusion, no-chain star cannot form a giant component, guard limits). Engine unchanged; `main` untouched. Head behavior: merged pairs 1,898; frozen wrong corrected **4** (raw 14); recall **26/81**; recall68 **24/68**. Guard verdict at final attempt A4: **PASS**.
