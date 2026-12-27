# Round 9 checks and deployed browser pass

## Snapshot used by the live build

Round 9 code was first checked on the saved `2026-12-27T10:45:24Z` snapshot (1,375 articles / 989 stories). While the patch was being deployed, the scheduled collector updated `main`, so the deployment workflow regrouped and revalidated the then-live snapshot `2026-12-27T12:40:35Z`: **1,423 articles / 1,025 stories**. Every number below, the audits in `docs/`, and the deployed site use that live snapshot. The Round 9 rules were unchanged; only the input snapshot advanced.

## Deployed numbers

- `docs/data/index.json`: updated `2026-12-27T12:40:35Z`, total **1,423**, storyCount **1,025**.
- Labels: Leans left 348, Split 42, Leans right 633, Syndicated 2; sum 1,025 = storyCount.
- Quality: grouped 185, single-outlet 840, syndicated 2; grouped + single = 1,025. The two syndicated items are marked inside grouped and excluded from coverage/blindspot calculations and outlet coverage counts.
- Outlet story counts exclude the 2 syndicated items.

## Cross-section News + Sport joins (all pairs)

Only News + Sport may cross sections, and only on strong event anchors with disjoint outlets. On the deployed snapshot there are 5 cross-section stories and 10 News x Sport outlet pairs:

| News outlet | Sport outlet | Story |
|---|---|---|
| The West Australian | Herald Sun | Australia faces spin crisis ahead of India tour after another batting collapse |
| The West Australian | The Australian | Australia faces spin crisis ahead of India tour after another batting collapse |
| The Sydney Morning Herald | The West Australian | Composed Cotton leads revived 36ers past Wildcats in Christmas Eve clash |
| The Age | The West Australian | Composed Cotton leads revived 36ers past Wildcats in Christmas Eve clash |
| The Advertiser | The Daily Telegraph | From boardroom to Bass Strait: Phil Waugh’s tumultuous end to 2026 |
| The Mercury | The Daily Telegraph | From boardroom to Bass Strait: Phil Waugh’s tumultuous end to 2026 |
| The Australian | The Mercury | Sydney to Hobart 2026: Tribeca LOYAL takes control as two boats retire |
| The West Australian | The Mercury | Sydney to Hobart 2026: Tribeca LOYAL takes control as two boats retire |
| The Advertiser | The Daily Telegraph | Sydney to Hobart forecast favours small double-handed yachts for potential overall upset |
| Herald Sun | The Daily Telegraph | Sydney to Hobart forecast favours small double-handed yachts for potential overall upset |

Sport vs Politics, Sport vs Culture and Sport vs Business negative cases stay as separate single-outlet stories. No saved story crosses into any section outside News + Sport. Details: `docs/round9-cross-section-audit.md`.

## Near pairs and hard set

Five near pairs are closed by named rules/exceptions and added to `tests/round7_hard_set.json` as hs31-hs35: West boat update, NSW Snowy Mountains crash, regional NSW head-on crash, Kangaroo Lake kayaker, Bundaberg river-mouth remains. Hard set: 35 pairs, 14 expected-join, 21 expected-split. Near audit on the deployed snapshot: 0 should-merge pairs. Details: `docs/round9-near-audit.md`.

## Facts

Rule on the deployed snapshot: whole proper-name phrase or digit number written exactly the same way in snippets from at least two different outlets; not a sentence starter; not a bare number word; survives the stoplist. Result: 70 grouped cards with shared facts, 107 facts, 0 junk. Full list, including the first 20 facts from 20 random grouped cards: `docs/round9-facts-audit.md`. The AI cameras card facts are `2000` and `Mitchell Freeway` (no `two`, no split `Mitchell`/`Freeway`).

## Workflow check runs

Deployment workflow `apply-round9` completed successfully on the `12:40:35Z` snapshot. Its step ran:

- `tools/regroup_live.py` on all saved live articles.
- `tools/stage2_hand_check.py` (50 grouped stories regenerated with the deployed snapshot; excludes syndicated items).
- `tools/round9_facts_audit.py`, `tools/round9_near_audit.py`, `tools/round9_cross_audit.py`.
- `collector/collect.py --validate-data` (1,423 articles / 9 shards).
- `tests/stage2_check.py` (97 passed, 0 failed locally on the full Round 9 code), `tests/adversarial_check.py` (565 passed, 0 failed locally), `tests/duplicate_audit.py` (exit 0), `tools/stage1_check.py` (9/9 gates).

## Browser pass on the final deployed build

Ran against `https://rommel-exe.github.io/breadth/` after the final app fix commit `4c6f981d` (Pages deployed). Snapshot served: `12:40:35Z`.

- Viewport 390x844: `scrollWidth == clientWidth` on home and About (375 == 375 in the browser's layout viewport); no horizontal overflow. Desktop 1280x900: 1265 == 1265; no overflow.
- Label chips: All outlets 1,025 stories; Leans left 348, Split 42, Leans right 633, Syndicated 2; sum 1,025. All labels row totals 1,025.
- Clicking each label returns cards equal to the chip count: Leans left 348 cards, Split 42, Leans right 633, Syndicated 2.
- Browser pass found one remaining issue: when older shards were already loaded, selecting a label reset the visible card count to 60 instead of the filtered total (Leans right showed 60 cards against chip 633). Fixed in `app.js` with `resetVisibleForActiveFilter`; redeployed in `4c6f981d`; rechecked the four counts above on the final build.
- Search `Sydney to Hobart`: **14 cards**. Both former split pairs are single cards: Tribeca LOYAL (Mercury + The Australian + The West Australian, News+Sport) and forecast (Advertiser + Daily Telegraph + Herald Sun, News+Sport).
- First-publish/time durations read in hours and minutes: e.g. `2 h 47 min ahead`, `5 h ahead`, `3 h ahead`, `21 min ahead`.
- About quality panel: Last update 27 Dec, 11:40 pm AEDT; Articles 1,423; Stories 1,025; Grouped stories 185; Single-outlet stories 840; Syndicated items 2. Grouped + single = 1,025, and Articles is labelled separately from Stories.
- Footer (home and About): "Breadth is a Stage 2 live build ... Last snapshot: 27 Dec, 11:40 pm AEDT." No Stage 1 preview wording.
- Syndicated cards render as "Syndicated item" with no split bar and no shared facts: "Best of cartoons, December 28, 2026" and "Don’t get cross".

Note: GitHub Pages sends a cache lifetime for `app.js`; a returning browser may keep the previous `app.js` for a few minutes after a deploy. The final checks above bypassed the browser cache and loaded the deployed `app.js` from Pages.
