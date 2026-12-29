# Stage 2A audit reconciliation

Independent audit: `docs/event-2a-audit.md` (120 stories, snapshot `2026-12-29T06:04:36Z`). Our labels: `tests/event_2a_labelled.json` (200 stories, same snapshot). Overlap: **89 stories**; audit-only stories hand-read: **31**.

## Original scores side by side

| Source | Pair precision | Group recall | Article purity | Split / wrong cards |
|---|---:|---:|---:|---|
| Our 2A labels (200 stories) | 0.9546 (95.46%) | 0.9247 (92.47%) | 0.9737 (22/835 wrong articles) | 10 impure cards / 200 |
| Audit labels (120 stories) | not stated in audit | not stated in audit; 14/120 split stories, 8 clusters | 0.9571 outlet-row purity (15/350 wrong rows) | 11/80 multi-outlet cards wrong (13.8%), 14/120 split (11.7%) |

## Corrected reconciled scores on the audit 120 stories

- Pair precision: **0.9633** (3437 / 3568 article pairs).
- Group recall: **0.8684** (66 / 76 multi-article true event groups; 10 split groups).
- Article purity: **0.9675** (536 / 554 articles; 18 wrong article links).
- Impure cards: **11 / 120** (11 / 80 multi-outlet, 13.75%). Audit outlet-row purity: 0.9571 (15 / 350 rows).

Formula notes: pair precision counts article pairs inside live cards; article purity counts articles that belong to the main event of their card; group recall uses multi-article true event groups, including the known external counterparts for the 8 audit split clusters and our 2 extra clusters. See `docs/event-2a-reconciliation.json` for split details.

## Purity disagreements (7)

| Audit # | Story | Audit label | Our original label | Verdict | Why |
|---:|---|---|---|---|---|
| 11 | `s_ac0bd25be41c` | no; wrong courier-mail | impure: G_M037 / HILLRIVER / HERVEY_FOUND / IRUKANDJI | **ours_more_complete** | Both labels call the card impure. The audit lists the wholly wrong Courier-Mail row. The West Australian row also holds a wrong sub-article (Hill River quad bike incident, a different event). Article-level truth is ours; the audit row-level list is right for wholly wrong rows. |
| 14 | `s_c5d6b14a9792` | no; wrong advertiser, mercury | pure: G_M006 (all 7 links) | **audit** | The advertiser and mercury links are the Adelaide beach traffic story (aldinga beach queue, 34C heat), not the Sydney Happy Water seizure. Audit is right; our original label over-merged. |
| 33 | `s_827d3facdd46` | no; wrong the-australian | pure: G_M048 (all 3 links) | **audit** | The Australian link is a video about the Serbian presidential frontrunner commenting on an explosives-factory blast, a different what from the election win. Audit is right; our label over-merged on the person name. |
| 39 | `s_a34dd973d86a` | no; wrong the-australian, herald-sun | pure: DJONES (all 15 links) | **audit** | The Australian and Herald Sun rows are rescue-deal/survival updates (Hilco debt recovery, hopes fade for rescue deal), not the nine-store closure and voluntary administration event. Audit is right. |
| 54 | `s_46ebbfdc910b` | no; wrong advertiser, courier-mail | impure: ALTONA / G_M026_UTEFALL / TREE | **ours_more_complete** | Both labels call the card impure. The audit lists the wrong advertiser and Courier-Mail ute-fall leads. The Herald Sun row also holds a wrong sub-article (tree fall near Daylesford), which is the same event as card s_62d618950c5e. Article-level truth is ours; the audit row list missed that mixed-row sub-article. |
| 58 | `s_18a1fd4a1d9d` | no; wrong the-west-australian | pure: G_M017 (both links) | **audit** | The West Australian link is about halting facial recognition, a different announcement from grocery fire sales and $1.1bn cyber-attack losses. Audit is right; our label over-merged. |
| 74 | `s_11487b9b7175` | no; wrong the-west-australian | pure: G_M007 (all 3 links) | **audit** | The West Australian link is a Bondi royal commission warning by a WA Jewish leader, not the tribunal ruling on child victim payments. Audit is right; our label over-merged. |

## Split-list disagreements (2 clusters)

| Audit # | Story | Audit label | Our original label | Verdict | Why |
|---:|---|---|---|---|---|
| 30 | `s_62d618950c5e` | split list does not name the Daylesford tree-fall cluster | TREE group with s_46ebbfdc910b | **ours** | The Herald Sun sub-article inside the Altona card (Lovely person tributes for young mum killed in tree fall) is the same event as the Daylesford tree-fall card. Our labels put them in one group; the audit split list is explicitly conservative and missed this cluster. |
| 76 | `s_3699eba6bffd` | split list does not name the Boxing Day Test cluster | TEST group with s_6274830d357e and s_f8d8aa0c2a4e | **ours** | This is analysis of the MCG third Test batting collapse (same match as the day-two story). The audit conservative split count missed the cross-card Test cluster; the retirement-rumour card s_f8d8aa0c2a4e is a weaker follow-up but sits in the same Test-series coverage. |

## Audit-only stories

31 audit stories were not in our 200-story hand sample. We hand-read their stored headlines and snippets and accepted the audit label for all of them; details are in `docs/event-2a-reconciliation.json` (`auditOnlyHandRead`).

## Split groups found

| Group | Audit cluster | Extra / source | Cards | Articles |
|---|---|---|---|---:|
| `CUBA` | s_61caa9fff815, s_67c32353f593, s_9ad8e98f081b, s_a3e4716499ef, s_d1176784c2f5 | audit | 5 | 99 |
| `DJONES` | s_a34dd973d86a, s_af19cd22b3b0 | audit | 2 | 15 |
| `TEST` | s_3699eba6bffd, s_6274830d357e, s_f8d8aa0c2a4e | our labels (audit omitted) | 3 | 9 |
| `TREE` | s_46ebbfdc910b, s_62d618950c5e | our labels (audit omitted) | 2 | 6 |
| `UKRAINE_TRUCE` | s_003542e5f19c, s_58c1648ca185 | audit | 2 | 10 |
| `VIETJET` | s_b80f76399bdb, s_c6d042620744 | audit | 2 | 4 |
| `ALTONA` | s_173697e7bc5f, s_46ebbfdc910b, s_84ce1d65c222, s_9739fcd833e4, s_e9e26c72b8b9, s_ff20d186cabc | audit | 6 | 20 |
| `IMPEY` | s_cd10b37f5124, s_f4e37b9c005e | audit | 2 | 40 |
| `G_M056` | s_0076fbef9b40, s_777f8c5773f4, s_c29af9678bc5 | audit | 3 | 3 |
| `G_M017` | s_18a1fd4a1d9d, s_864a5e3314ac | audit | 2 | 2 |

The original `tests/event_2a_labelled.json` is unchanged. Run `python3 tools/event_2a_reconcile.py --cache /tmp/live_cache` to rebuild this file and the JSON.
