# Review 10 offline verify

Run one command from the repo root:

```bash
python tools/event2b_review10_verify.py
```

The command reads only the committed fixture `fixtures/event_2b_combined_snapshot_2026-12-29T07_32_30Z.json.gz` and writes:

- `docs/event-2b-review10-audit.json` - every merged pair. `verdictSource` is `hand` (existing named hand pair-truth rows) or `independent` (the text checker). Each row has a plain-word `note`; no row uses an engine route name.
- `docs/event-2b-review10-cards.json` - every multi-outlet card with record count, distinct actions, places, days and `singleEvent`.
- `docs/event-2b-review10-groups.json` - all 84 real groups with card id, merged status and the field that stopped a miss.

The independent checker is `tools/event2b_review10_checker.py`. It imports no engine code and reads only headlines, summaries, published day and record fields. It checks live blogs and multi-match pages, object state (burning vs capsized), outcome (burned vs missing) and named places.

The command exits 0 only when the review-10 pass mark is met: zero wrong pairs, every card `singleEvent: true`, and recall at least 40/84. On this branch it exits 1 and reports `REVIEW10_FAIL` because recall is 16/84.


## Review 11 update

The checker now returns `unlabelled` by default. `correct` needs positive facts printed in the note: same action, same object, same place and same day. Each audit row carries `fieldsA` and `fieldsB`.

Review 11 result from this command: 1,485 merged pairs, 689 hand rows (0 wrong), 796 independent rows (70 wrong, 684 unlabelled), independent precision 0.0528, card precision 0.6429 (112 cards, 72 singleEvent), recall 16/84, diagnosis counts in `docs/event-2b-review10-groups.json`. The command prints `REVIEW11_FAIL`.

The 84-group evidence table is `docs/event-2b-review11-groups.md`.


## Review 12
Same-title-same-day hard merge added. Corrected group set removes groups 11, 14, 24 (81 groups). Result: cards=451, pairs=2076, hand wrong=0, independent wrong=73, unlabelled=1251, card precision=0.1973, recall=17/81, REVIEW11_FAIL (same pass check).


## Review 13
Purity/identity test passes: purity checked=3115 changed=0; same-title-day groups=451 pairs=827 merged=827 field_mismatch=0. Checker adds same_headline evidence class. Object lexicon adds jetski, boat_fire, boat_capsize and one summary-noun fallback. Result: cards=450, pairs=2122, same_headline=875, cross-headline=1247 (0.5877), hand wrong=0, independent wrong=68, unlabelled=671, confirmed precision=0.9531, card precision all=0.8244, confirmed=0.8318, cards all same_headline=388, recall=19/81. REVIEW11_FAIL.


## Review 15
Placeless rule added (no locality both sides, same subject+action+object+day). Same-title hard merge now ignores day: same-title groups=510 pairs=1027 merged=1027. Recall=24/81. Labels split: field_absent_both=18, field_missing_one_side=8, field_conflict:action=8, no_record=1. Verify FAIL.
