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
