# Round 8 checks and live audit totals

Live snapshot: `2026-12-27T10:45:24Z`. All numbers below come from the deployed live data in `docs/data/` after Round 8 regrouping.

## Shape and merge totals

- Articles: **1,375**.
- Stories: **999** (Round 7-era grouping had 1,063). Every saved article appears exactly once. Each shard carries `articleToStory`; the map keys equal its article links and every value points to the story that contains the link. Validation also rejects duplicate links, missing links and wrong story ids.
- Grouped stories: **181**. Single-outlet stories: **818**.
- Stories with at least one outlet holding more than one article: **31**. Maximum articles from one outlet in a story: **3**.
- No story holds the same outlet twice. No outlet holds the identical article twice. No story or outlet mixes sections.
- Outlet entries carry `articleCount` and their `articles` list; the page renders the outlet once with a `2 updates` / `3 updates` badge and lists the extra update links.

## Tasmania boat tragedy

- Closed into one card: **9 outlets, 14 articles**.
- Article pairs joined by the casualty rule: **19** (full list in `docs/round8-boat-audit.md`).
- Unrelated live casualty stories tested against the boat card: **10**; all stayed separate, none passed the casualty rule.
- The one remaining boat card (`Death toll rises after family boating tragedy`, The West Australian) has no named place or people, so it stays split; it is near pair 2 around the boat card below.

## Near-miss audit

Full 100-row list with exact blocking rules: `docs/round8-near-audit.md`.

- Pairs at 2+ shared headline words: **108**; at 3+ shared words: **17**.
- Top 100 shown. Should-have-merged: **5** (target was at most 5).
- The five are:
  1. Boat card vs `Death toll rises after family boating tragedy` — blocked by no shared named anchor; the West headline and summary name no place or person.
  2. `One dead, five injured: highway closed after collision on NSW South Coast` vs `Snowy Mountains Highway closed after fatal head-on collision at Stony Creek kills male driver` — blocked by the single-name split guard: title names differ (`coast` vs `creek`, `mountain`, `stony`).
  3. `Head-on crash in regional NSW leaves one dead, five injured` vs `One dead, five injured: highway closed after collision on NSW South Coast` — blocked by the single-name snippet split guard: snippet names differ (`bega`, `valley` vs `mountains`, `snowy`).
  4. Missing kayaker search at Kangaroo Lake vs `Young dad missing after kayaking trip` — blocked by no shared named anchor; empty-snippet fallback needs 3 shared title words or a shared event category/type plus 2; the titles share only `kayak`, `miss`.
  5. Human remains at Bundaberg river mouth vs `Human body parts found in strange package on riverbank` — blocked by no shared named anchor; empty-snippet fallback needs 3 shared title words or a shared event category/type plus 2; the titles share only `found`, `human`.

## Shared facts

Full list of 20 random cards and the 20 first facts: `docs/round8-facts-audit.md`.

- Stories with shared facts: **284**; total shared facts: **497**.
- Junk facts across all cards after the fix: **0**.
- Live stoplist: **533 words** in `docs/data/fact_stoplist.json` (sentence starters from live snippets, audited non-name words, and demonyms).
- First 20 facts (one from each of 20 random cards): `three, two, 18, 40, 3, two, two, 11, 26, four, 10, 50, Phillip, Kyiv’s, Schofield, Dubai, Camilla, 109, 80, 12`.
- Rule applied: a name fact is kept only when written the same way in at least 2 snippets, is not a sentence starter, and is not on the stoplist. Numbers stay as numbers.

## New checks

- **Speed:** 10 regroupings of 1,375 articles took **74.65 s** total, average **7.47 s**, slowest **7.61 s** (`docs/round8-speed.md`). `collect.yml` has `timeout-minutes: 10`; one run (about 7.6 s of grouping plus feed fetch) stays far inside the limit.
- **Same outlet twice:** saved-card check and validation reject duplicate links and identical headline+link entries inside one outlet. Pass.
- **Different sections:** saved-card check verifies every article in a story and in an outlet entry has the same section. Pass.
- **Search + label filter:** tested in the browser on the Bicheno card at 390x844. Searching `Bicheno` returned 1 card: `9 outlets, 3 of 5 owner groups`, with 2 updates shown for The Australian, The Courier-Mail, Guardian Australia, The Sydney Morning Herald and The Age. Clicking `Leans right` kept the same 9 outlets, same owner-group count and same update counts. Page scroll width was 375 px at a 390 px viewport, so no horizontal overflow. Screenshot: `screenshots/round8-phone-390x844.png`.
- **Re-check on every grouped card:** all 181 grouped cards were checked against raw articles for split bar (unique outlets), owner-group count, first-published outlet/time and shared facts recomputed from raw features. All pass.

## Full check runs on the deployed snapshot

- `python3 collector/collect.py --validate-data`: PASS — 1,375 articles across 9 shards.
- `python3 tests/stage2_check.py`: PASS — 88 passed, 0 failed. Includes the 5-shuffle order check, fixture answer key, Round 7 groups, saved data vs fresh grouping, and all new structural checks.
- `python3 tests/adversarial_check.py`: PASS — 565 passed, 0 failed. Includes the Round 7 hard set (30 pairs) and data size guard.
- `python3 tools/stage1_check.py`: PASS — 9 of 9 gates (section audit, link checks, duplicate audit, internal links, README, Stage 2 grouping).
- `python3 tests/duplicate_audit.py`: PASS — exit 0, only the allowed same-title follow-up groups.
- `python3 tools/stage2_hand_check.py`: regenerated 50 grouped stories (33 with 4+ outlets plus 17 random); `docs/stage2-hand-check.md` has 50 verdict boxes and update lines.
- Phone check at 390x844: PASS — no horizontal overflow, 60 cards on first load, update badges shown, screenshot saved locally.
- Deployment: the Round 8 workflow applied the code and rebuilt data on the `10:45:24Z` snapshot, then pushed commit `ab2b4a7`; live `https://rommel-exe.github.io/breadth/data/index.json` serves **999 stories / 1,375 articles** with the same timestamp.
