# Stage 2B event engine

Status: new engine built beside the old engine in `collector/event.py`. The live site still uses the old engine. `BREADTH_EVENT_ENGINE` defaults to `legacy`; set it to `event2b` only in a future cutover. No old rule layer was deleted and Stage 2 is not declared done.

## Jobs in the module

| Job | Function |
|---|---|
| Read actions and aliases | `load_actions`, `load_aliases`, `AliasBook` |
| Extract one typed record per article | `extract_record` |
| Group records into events | `group_records` (using `compatible`) |
| Pick chip from the typed subject | `pick_chip` |
| Pick agreed facts from slots shared by 2+ owner groups | `pick_agreed_facts` / `_shared_slot_values` |
| Render each fact through a typed template | `render_fact`, `factTemplates` in `collector/actions.json` |
| Pick one verbatim proof sentence per outlet | `pick_proof_sentence`, `sentences_verbatim` |
| Reason code on every record and every card | `reason_code_for_card` plus record `reasonCode` |
| Full pipeline | `build_cards`, `summarise` |

## Subject typing and aliases

`collector/subject_aliases.json` stores entities with `type` in `person`, `organisation`, `team`, `place`, `country`, `role` and a list of surface forms. Each record keeps both the canonical key (`subject.canonical = subject.key`) and the surface form used by that article (`subject.surface`).

Context aliases map `Donald Trump`/`Trump` to `united_states` only for military-strike text, and map US military surfaces to `united_states`. Near misses never merge (`Sydney` vs `Sydney Swans`, `Trump administration` vs `Trump voters`, `Australia` vs `Western Australia`, and the rest of `tests/event_2b_alias_pairs.json`).

`subjectRegexes` are restricted to the types an action accepts. Place subjects are allowed for place events (fire, weather, crash, workplace accident) and for a named town/suburb in person events; whole metro cities and states/countries are rejected there. Broad states/countries for fire/weather/crash/accident are kept as typed records but explicitly marked `broad_place_single`, so they never merge.

## Grouping rule

Records group on `action` + canonical subject key (`subject.key`) + compatible place/opponent/target key + day within one calendar day. A record only groups when it has a non-empty typed subject key and a real action; `none`, `other`, generic nouns, temporal words and empty keys are never emitted as groupable records. Merging is on record equality only: a verbatim proof sentence is not a merge condition. A country-level sport or election subject needs an opponent/competition slot or stays single.

## Agreed facts and proof

An agreed fact is a shared slot held by two or more distinct owner groups. Fact 1 is the canonical subject shared across alias surfaces (the shortest shared surface is used so it is a verbatim substring of longer forms) rendered through the action's subject template. Fact 2 is a shared number, place or day rendered through that slot's template. Proof is a display detail looked up after grouping: each outlet gets one verbatim sentence when one exists; if none exists in the stored text, the outlet stays in the card and shows its headline marked `proof_missing` (`proofMissing` on the record, `proofMissingOutlets` on the card).

`tests/event_2b_merge_sample.json` is the hand-read set of 100 proposed cross-outlet merges: 100/100 correct, zero merges on an empty or generic key.

## Reason codes

Records: `ok`, `no_action_pattern`, `action_cue_but_no_typed_subject`, `generic_subject_rejected`, `subject_type_rejected`, `broad_place_single`, `match_opponent_missing`, `election_person_ambiguous`, `strike_target_missing`, `role_subject_needs_place`. Proof absence is not a record reason code; it is the boolean `proofMissing` with display marker `proof_missing`.

Cards: `ok`, `single_outlet_no_group`, `group_fact_not_shared`, `subject_not_in_headline_or_lead`.

## Flag

`collector/event.py` exposes `selected_engine()` and `engine_is_new()`, reading `BREADTH_EVENT_ENGINE` (`legacy` default, `event2b` optional). `tools/round30_apply_live.py` honours the same flag: in `legacy` mode its behaviour is unchanged; in `event2b` mode it adds `eventV2` card data to stories from the new engine. The flag was not flipped for this push.

## Preview and measurements

- `tools/event_2b_preview.py` builds `site/event-preview.html` from the newest live snapshot; it shows chip, each outlet's own proof line, agreed facts and reason code for every card.
- `tools/event_2b_measure.py --write-report --check` computes full-record coverage, reason breakdown, per-action hand-read precision and 2A-label pair recall, and writes `docs/event-2b-report.json` / `.md`. CI runs `tests/event_2b_test.py` and `tools/event_2b_measure.py --fetch --check` via `.github/workflows/tests.yml`.

## Known limits and 2C blockers

- Card-level recall is still below legacy on cards with an agreed fact and on multi-outlet cards; see `docs/event-2b-report.md` top table and warning.
- Actions with weak pattern reach are reported in `docs/event-2b-report.md` (`actionsCannotCarry`).
- The independent audit is reconciled per story in `docs/event-2a-reconciliation.md`: 9 disagreements, corrected pair precision 0.9633, group recall 0.8684, article purity 0.9675 on 120 stories.
- Flag default stays `legacy`; no live cards were deployed; old rules remain.
