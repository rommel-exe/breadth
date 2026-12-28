# Round 42 grouping recall audit

Measurement only. Merge rules were not changed.

## Sample

- Population: all 1,289 stories in the deployed corpus with `outletCount == 1`.
- Deterministic order: sort the population by story id, then `random.Random(4242).sample(..., 100)`.
- The 100 sampled stories were hand-read against every other story on the same published day.
- Match rule: the sampled story and the other story report the same underlying event/development, not merely the same person, topic or template.

## Result

11 of 100 sampled single-outlet stories have a same-day same-event counterpart elsewhere in the corpus.

| Sampled story | Same-day counterpart(s) | Event |
|---|---|---|
| `s_4896c5b2e892` | `s_6c2db4f0d05d`, `s_b306fee29c54`, `s_f9845334baa1` | Same "Syd-Hob turns brutal as boats retire" story across four News Corp single-outlet records |
| `s_563b45cac0a9` | `s_40a5ac4dc9b3` | Sam Altman prepper home construction report (AFR versus SMH/Age) |
| `s_e2c88e8a9119` | `s_fdb0b1be2764`, `s_32d35d6b379c`; related `s_91211188e515`, `s_88cb160455e3` | Trump social-media post calling Taiwan part of China / China chip bill |
| `s_9b517ef530e3` | `s_1145a583d33b` | Colleen Harkin criticism of Victorian one-strike bail legislation |
| `s_20d5f3673706` | `s_cd81e9392344`, `s_0e232628c87f` | Victorian catastrophic bushfire warning |
| `s_cbbb137b0db4` | `s_3a0374733d9e` | Chiefs beat 49ers; NFL roundup coverage of the same game |
| `s_62e9ea31ac25` | `s_a4ac0274aecd`, `s_864a5e3314ac` | Woolworths cyber-attack supply disruption and response |
| `s_67cf9450e5cd` | `s_64e8cbf9ab1f` | New HBO Harry Potter adaptation coverage/release |
| `s_45fa2ccb83a8` | `s_003542e5f19c` | Christmas ceasefire in Ukraine/Kyiv |
| `s_ac7c926bf0db` | `s_f6f956b9bb5d`, `s_ef2aebdfe5eb`, `s_af9a0b3aa34c`, `s_fecf90cdc0ce` | Sydney to Hobart race previews/features |
| `s_f6f956b9bb5d` | `s_ac7c926bf0db`, `s_ef2aebdfe5eb`, `s_af9a0b3aa34c`, `s_fecf90cdc0ce` | Sydney to Hobart race previews/features |

Borderline, not counted: `s_ed26d382f610` ("Trump is weighing military strikes in Cuba") and `s_578f8a00fc9b` ("Trump says Marco Rubio has been speaking with Cuba 'a lot'") are same-day, same-outlet, same-policy-cycle stories but report different developments.

The missed matches include same-owner duplicates (for example four News Corp mastheads for the same Syd-Hob story) and cross-owner misses (for example AFR versus SMH/Age on Altman, and West Australian versus Guardian on the NFL game).
