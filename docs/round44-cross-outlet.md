# Round 44 article-keyed cross-outlet merge rule

Rule tested (not shipped): shared allowlisted named entity in both stories' article text,
plus a shared event verb from both stories' verbatim detail lines, plus same-day publish,
plus a shared place OR shared numeral, with disjoint owner groups.

Result on the latest refreshed corpus (`updated=2026-12-29T00:01:38Z`): 118 proposed
pairs, deterministic 93-pair hand-read sample, 7 true merges, 86 false merges, precision
0.075 (floor 0.95) -> NOT shipped.
Seeded 100 single-outlet recall: old headline rule 0/100, new rule 1/100 (+1 story).
Old headline rule proposed 115 pairs; new rule proposed 118 pairs.

False-merge classes in the hand-read sample:
1. `shared_broad_entity_plus_shared_place` (78): broad entity/country/city plus the same
   broad place token, different events. Examples: NSW seizes MV Cape Don || Three charged
   after window fall; wild Christmas storm || red carpet looks; Australia Test skipper
   shortage || Anzac Hill viewpoint.
2. `shared_broad_entity_plus_generic_verb` (4): broad entity plus generic verb such as
   has/have/say, no specific event match. Examples: US military buildup ahead of Cuba
   strikes || Democrats seek limits on Trump war powers; Covid cases surge || Australia
   surveillance age; Arrest made as man || City star takes positives.
3. `shared_event_verb_different_event` (4): shared event verb without the same actor/event.

The two biggest classes are 1 and 2. Hand-read verdicts live in
`tests/round44_merge_hand_read.json`; the CI measurement is
`tests/round44_cross_outlet_merge.py`.
