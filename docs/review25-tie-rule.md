# Review 25 evidence-tie rule and blast-radius guard

Rule implementation: `collector/review25_tie.py`. Probes: `tools/review25_tie_probe.py` (18 blocked groups) and `tools/review25_tie_guard.py` (global guard). Tests: `tests/review25_tie_rule.py`. Frozen truth: `docs/event-2b-pair-truth-frozen-2026-12-31.json`. No engine merge rule was changed; the rule is left unmerged because the hard guard fails. No network fetch was run. Not stage done.

## Named, printed conditions

The rule does not score. A pair merges only when all of these printed conditions hold:

| Condition | Meaning |
|---|---|
| `tie_shared_full_person_name:<value>` | Same rare full person name in both records' title/summary/body text (rare = carried by <=20 fixture records; generic/place/org stop words rejected). |
| `tie_shared_org_name:<value>` | Same rare named organisation (<=20 records). |
| `tie_shared_venue_or_address:<value>` | Same rare venue/address phrase (<=20 records). |
| `tie_shared_unusual_number:<value>` | Same rare unusual number phrase such as `$11m` or `50 suburbs` (<=20 records). |
| `tie_text_subject_alias_sentence:<short>=<full>` | One stored body sentence names both the full person form and the short surname form (e.g. `Jake Paul` + `Paul`). |
| `action:same:<verb>` / `action:tested_table:<v1>+<v2>` / `action:tie:<v1>+<v2>` / `action:missing_with_tie:<v1>+<v2>` | Action disagreement is allowed only by the tested action-compat/stage table or the tie; a missing action is allowed only with the tie. |
| `day:same_or_missing` / `day:stage_window:<stage pair>:<d1>..<d2>` / `day:tie_window:<d1>..<d2>` | Day disagreement is allowed inside the tested stage window (stage pair, <=2 days) or inside the 2-day tie window. Larger gaps reject. |
| `subject:same:...` / `subject:missing_with_tie` / `subject:tied:...` | Subject disagreement is allowed only with the printed tie; missing subject only with the tie. |
| `hard_veto:none` | Waterway, place, locality, victim, object-state and piece-type hard vetoes stay hard. |

A pair with nothing tying it returns no decision and does not merge.

## Head state and guard verdict

Head behavior is unchanged: cards=452, merged pairs=1898, frozen wrong corrected **4** (raw 14), recall **26/81**, recall68 **24/68**. The global guard and the bucket run both fail, so nothing was merged and the rule is not wired into the engine.

### Global tie-rule guard (`tools/review25_tie_guard.py`)

Run over all baseline cards with stored body text attached:

- candidate record pairs from rare ties: 2,847
- merged pairs: **28,960**
- wrong pairs against frozen truth: **6**
- unlabelled pairs: **27,800**
- largest component: **218 records**
- single outlet maximum in one component: **108**

Guard verdict: **FAIL**. Reasons: `wrong_pairs=6>4`, `largest_component=218>40`, `max_outlet_in_component=108>8`. Hard gate: merge nothing. The tool exits nonzero on this failure.

### Bucket run (`tools/review25_tie_probe.py`)

On the 18 blocked groups the new rule connects 7 groups; it adds 29 pairs, 1 wrong pair and 28 unlabelled pairs. The wrong pair raises the truth-first corrected wrong count from 4 to **5**, so the run guard is **FAIL** (`wrong_pairs=5>4`). Hard gate: merge nothing.

The one added wrong pair (frozen truth has no row; checker says wrong, so truth-first counting counts it):

- **G21**: "Harry Potter and the Philosopher’s Stone HBO TV series remake captures the magic of wizarding world" || "Harry Potter and the Philosopher’s Stone review – the most magical TV imaginable"

### asymmetry_fill global danger (re-proved)

Re-running the global asymmetry_fill card-union probe (`/tmp/probe_sim3.py` unchanged) still trips the gate:

- merged pairs: **1,744,539**
- wrong pairs: **404,511**
- unlabelled pairs: **1,336,854**
- giant component: **1,868 records**, 12 outlets

Guard verdict: **FAIL** (`wrong>4`, `largest_component=1868>40`; outlet count exceeds the cap as well). asymmetry_fill stays bucket-scoped only; its global form is not merged or committed.

## The 12 still-unmerged groups after text fill

New rule wins **6 of 12**: G3, G20, G21, G58, G59, G75. It does not win **6**: G30, G38, G42, G56, G72, G73.

| Group | Bucket | New rule | Printed condition(s) / reason |
|---:|---|---|---|
| G3 | field_absent_both | WON (all connected; 3 new unlabelled pairs) | `tie_shared_full_person_name:sam wood`; `action:missing_with_tie`; `subject:missing_with_tie`; `day:same_or_missing`; `hard_veto:none` |
| G20 | field_absent_both | WON (4 new unlabelled pairs) | `tie_shared_unusual_number:$11m`; `action:missing_with_tie`; `day:same_or_missing`; `hard_veto:none` |
| G21 | field_absent_both | WON (14 new pairs, **1 wrong**, 13 unlabelled) | `tie_shared_full_person_name:harry potter`; `action:missing_with_tie:none+court_ruling`; `subject:missing_with_tie`; guard **FAIL** (wrong 5>4) |
| G30 | field_missing_one_side | NOT won | No rare shared tie bridges the tree-death variants; R4 and R2 lack usable fields/text. |
| G38 | field_missing_one_side | NOT won | No stored text (0/4); R0 has no `Boyden George` tie and no text. |
| G42 | field_absent_both | NOT won | R0 has no usable action/subject/text and no tie to `Joel Davies`; only R1-R2 share fields. |
| G56 | field_missing_one_side | NOT won | R0-R3 have no usable action/subject/text; their headlines do not share a rare person/venue/address/number tie. |
| G58 | field_absent_both | WON (2 new unlabelled pairs) | `tie_shared_full_person_name:jk rowling` (also Harry Potter/Paapa Essiedu); `action:tested_table:announcement+approval_licence`; `subject:tied:paapa_essiedu+jk_rowling`; `day:same_or_missing`; `hard_veto:none` |
| G59 | field_absent_both | WON (1 unlabelled pair) | `tie_shared_full_person_name:sam neill` (also Zelda names); `action:same:announcement`; `subject:tied:uli_latukefu+sam_neill`; `day:same_or_missing`; `hard_veto:none` |
| G72 | field_missing_one_side | NOT won | After rejecting org words as person names, no rare shared tie survives; R1 lacks text and action/subject do not line up. |
| G73 | field_missing_one_side | NOT won | R4 lacks action/subject/text; repeated headline covers R0-R3 only. |
| G75 | field_absent_both | WON (3 new unlabelled pairs) | `tie_shared_full_person_name:jake paul` and `cedric doumbe`; `tie_text_subject_alias_sentence:Paul=Jake Paul`; `action:missing_with_tie:match_result+none`; `subject:missing_with_tie`; `day:same_or_missing`; `hard_veto:none` |

All other new pairs from the wins above are unlabelled (28 total across the 18 groups, 26 inside the 12); none is a frozen-truth wrong row. G21's checker-wrong pair is the sole added wrong pair.

## The 5 groups earlier called "cannot be won with perfect text"

Earlier answer was under exact equality: even perfect text left a conflicting subject/action/day/place that equality could not accept.

| Group | Earlier "cannot be won" reason | New rule wins? | Why the tie rule changes the answer |
|---:|---|---|---|
| G3 | Subject/day/action conflict; no equality match | YES (unlabelled pairs) | `Sam Wood` full-name tie ties the stepdaughter headlines; missing action on the middle record allowed by tie; hard veto safe. |
| G21 | No article states the news action | YES, but **guard fails** | `Harry Potter` full-name tie connects reviews with missing actions; it also merges two different Harry Potter items and adds the wrong pair named above. |
| G58 | Subject and action conflict (Paapa Essiedu vs JK Rowling; announcement vs approval) | YES | Shared `JK Rowling`/`Harry Potter` full-name tie plus tested action pair `announcement+approval_licence`; 2 unlabelled pairs, no wrong. |
| G59 | No real-world place stated (fictional Hyrule only) and subject conflict (Uli Latukefu vs Sam Neill) | YES | Stored body/title text ties both records on full person name `Sam Neill` (also Zelda names); same action `announcement`; 1 unlabelled pair, no wrong. |
| G75 | Subject alias (`Paul` vs `Jake Paul`) and day conflict | YES | Shared full names `Jake Paul` and `Cedric Doumbe` plus the stored-sentence alias tie `Paul=Jake Paul`; missing-action highlight record joins through the tie; 3 unlabelled pairs, no wrong. |

## Split of the 18 blocked groups

Using all data already in the repo (headline fields plus the stored body-text sidecar), **12 of 18 can be resolved by a rule without fetching more text**, and **6 of 18 need text we do not have yet**:

- **Rule-winnable with data in hand: 12** — G1, G3, G4, G12, G13, G20, G21, G49, G58, G59, G69, G75.
  - Bucket-scoped asymmetry_fill without reading body text wins **7**: G1, G4, G12, G13, G49, G59, G69.
  - Evidence-tie rule with stored text wins **7**: G3, G20, G21, G49, G58, G59, G75 (overlap G49, G59; union 12).
  - Guard-safe subset: **11**; G21 is the 12th but fails the hard wrong-count guard (5>4).
- **Need text not fetched yet: 6** — G30, G38, G42, G56, G72, G73. Each has records whose fields/text are missing; collect-run text fetching should let rules resolve them.
- **Rule jobs (equality cannot be fixed by any amount of text; the five "no text can win" groups): 5** — G3, G21, G58, G59, G75. The new tie rule wins all 5 in the probe; only G21 is unsafe (wrong pair + guard fail), so the safe rule-job winners are G3, G58, G59, G75.

Tests at this commit: all 12 listed test files pass, including `REVIEW25_TIE_RULE_PASS`. The frozen wrong count at head remains **4** (raw 14), recall **26/81**, recall68 **24/68**, guard verdict **FAIL**.
