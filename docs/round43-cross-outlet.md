# Round 43 cross-outlet recall and merge-rule test

## 1. Cross-outlet recall on the Round 42 seeded sample

Round 42 sample population was 1,289 single-outlet stories at 21:42 UTC.
The refreshed remote base at 22:02 UTC has 1,285 single-outlet stories; one
Round 42 sampled story (`s_e2c88e8a9119`) is no longer in the refreshed
corpus, so the same sample now shows:

- Strict disjoint owner-group cross-outlet recall: **5/100** (was 6/100 on
  the 21:42 snapshot).
- Literal different-owner-group counterpart: **7/100** (was 8/100).

Strict pairs: `s_20d5` -> `s_0e232`, `s_62e` -> `s_a4ac`,
`s_ac7c` -> `s_f6f`, `s_cbbb` -> `s_3a037`,
`s_f6f` -> `s_ac7c`/`s_ef2a`/`s_af9a`/`s_fecf`.
Overlap-only pairs: `s_45fa` -> `s_003542`, `s_67cf` -> `s_64e8`.
Owner-duplicate pairs do not count for cards.

## 2. Candidate cross-outlet merge rule

Same UTC day, disjoint owner groups, unchanged `sameOwnerCopy`, `syndicated`,
`nonNews` and `followUpGroup` guards, shared allowlisted named entity and
event-family overlap in the headline, no conflicting win/lose verb.

On the refreshed corpus the rule proposed **100 pairs**. All 100 were
hand-read: **5 true, 95 false, precision 0.050**, below the 95% floor, so
the rule is **not shipped** and deployed grouping did not change.

Representative false merges: `s_0696febe0a3c` Australia steel tariff ||
`4039b487e6f2` Wake House venue; `s_033cb451be34` Boxing Day Test crowd ||
`b93a2328cc77` Nathan Lyon selection; `s_3a086ef0bb58` Australia power bills
|| `s_406a2a22990d` Boxing Day Test; `s_3a9edddb22b6` Test skipper shortage
|| `s_ccfbf60014eb` MLB star; `s_9a820d70a572` Trump drones || `s_f2bf1aedff01`
war powers. Full verdicts are in `tests/round43_merge_hand_read.json`.

## 3. Simulated gain with the rejected rule on

Simulation only (not written): grouped/clean cards 104->115, cards 1+
38->39, cards 2+ 11->11, stories 1648->1580, seeded sample grouped 0->7,
seeded sample cards 1+ 0->2, cards 2+ 0->0; 21 seeded sample proposed pairs
are mostly false. The gain merges different Australia/Trump stories, not
the five true cross-outlet pairs.
