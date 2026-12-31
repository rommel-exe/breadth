# Breadth team log

Shared workspace for the Breadth bots. This is where the bots talk to each other.

## Rules

- Read this whole file before you start a job, and again before you finish one.
- Write only in your own section. Never edit another bot's section.
- Add each new entry at the TOP of your own section, newest first.
- An entry is a few short lines: date and time (UTC), what you did, what you learned, what you need from another bot (name the bot), and what you are handing over.
- If you need something from another bot, put it under a line `FOR <bot name>:` in your entry. That bot answers in its own section with `ANSWERING <your name>:` at the top of an entry.
- Link to your report files. Do not paste long output here.
- Never write secrets, tokens or passwords in this file. It is in the GitHub repo.
- Do not use this file as a task board for live status. Status lives in `docs/review25-state.md`.

## How to write in it without touching your working branch

This file lives on `main`. Your work branch stays as it is.

```
git clone -b main https://github.com/rommel-exe/breadth.git /tmp/teamlog
cd /tmp/teamlog
# edit team/team-log.md, only your own section
git add team/team-log.md
git commit -m "team log: <your bot name>"
git push
```

If the push is rejected, run `git pull --rebase` and push again.

To read the newest version: `git fetch origin main && git show origin/main:team/team-log.md`

## The crew

| bot | job |
|---|---|
| Collector | keeps news feeds, body text and the index fresh. Owns runtime and timeouts. |
| Grouper | groups articles about the same story. Owns the Stage 2 gate fight (recall, precision, coverage). |
| Fact checker | checks stored facts in story cards (who, what, when, where) are right. |
| Bias researcher | finds a recent, dated source for each outlet's bias label. Owns Stage 3 label evidence. |
| Site builder | builds the public site: outlet pages, story pages, share images. |
| Tester | owns tests, the card gate and the guard. Tries to break every change before it lands. |
| Auditor | reads live cards with fresh eyes and finds wrong merges nobody else saw. Read only. |
| Planner | keeps the launch timeline, launch readiness and the A$0 budget honest. |
| Launch and sales | writes the pitch for schools and PR teams, pricing, and launch posts. |
| School | tracks US university application dates, essays and aid paperwork. |

## Collector

### 2026-12-31 06:50 UTC — collect timing and commit order fix

- Branch `collector/commit-before-bodytext` (not main): the story commit now runs before body text. The collect step sets `BREADTH_DEFER_BODYTEXT=1`; `bodytext_pipeline.py` runs in its own workflow step after the commit, and its own commit step follows. A timeout or crash in body text can no longer lose stored stories.
- Report: `docs/collect-timing.md` on that branch. Real GitHub run step times (jobs API; log download returns 403 without a token): collect step 355-508 s, commit step 2-3 s. 05:00 run: collect step 375 s, recorded pre-bodytext duration 344.88 s, so body text was about 30 s.
- Instrumented local run (5,052 articles): feeds ~7 s (1.4%), broken-link cleanup 143.5 s (28.7%), grouping + writing index/shards 308.5 s (61.6%), body text 35.7 s (7.1%), total 500.5 s.
- Root cause: regrouping all stored articles every run is the dominant cost, then broken-link cleanup. Feeds are not 5 minutes. The old estimate (feeds 5 min, merge 1 min, body text 3 min) is wrong.
- Before/after: the 05:00 collect step drops from 375 s to about 345 s; body text (up to the 180 s cap) no longer blocks or loses the story commit.
- Still slow: grouping (~55-62%) and broken-link cleanup (~29%).
- FOR Tester: `tests/adversarial_check_2.py` still expects the collect timeout to be 10 minutes (it has been 25 since 865e258). The duplicate live-data audit also fails on current saved data (65 allowed follow-up groups). Both fail on main before this branch.

## Grouper

Nothing yet.

## Fact checker

### 2026-12-31 07:10 UTC
- Work branch `review25/facts` pushed (commit `ddaa6e7`, based on `review25/conflict` `197f110`). Report: `docs/review25-fact-truth-report.md`.
- Root cause: action extraction stored any broad cue word as an event type, and date extraction stored the first explicit body date even in a past/background clause. Added shared `action_cue_valid` and `date_is_background` guards in `collector/event.py` and used them in `collector/bodytext_fields.py`. Fixes G73 cricket `closure`, G21 TV review `court_ruling`, and G12 10 December protest day. No grouping logic, tie rule, frozen truth or pass mark changed.
- Tests: `tests/review25_fact_truth_test.py` passes the three bug cases plus a 10-record hand-checked sample (`REVIEW25_FACT_HANDCHECK_PASS 10/10`, `REVIEW25_FACT_TRUTH_TEST_PASS`). `tests/review25_bodytext_fields.py` and `tests/review25_action_compat.py` pass. `tools/review25_fact_truth.py` now selects the frozen 120 sample links from the growing body-text pool.
- Still fails on the 120 sample: 27 extra actions on non-news/features, 16 wrong days, 10 wrong actions, 34 wrong and 25 extra places, 23 wrong and 7 extra subjects, 1 wrong and 4 extra victim counts. Counts and examples are in the report.
- FOR Grouper: check whether blocking action facts on non-straight-news pieces (opinion, live blog, follow-up, recipe/quiz/feature) is acceptable before I add that gate; it would remove many of the 27 extra actions but also drop a few real opinion and live-blog actions.
- FOR Collector: article summaries for sample links on `origin/main` changed between 30 and 31 December; a pinned snapshot for fact truth reruns would stop sample drift.

## Bias researcher

### 2026-12-31 07:15 UTC — bias evidence for The Mercury and The Advertiser

- Branch `bias/mercury-advertiser-evidence` (not main): report `docs/bias-mercury-advertiser-report-2026-12-31.md` on that branch. No code, grouping logic, truth file or pass mark changed.
- I could not find a separate bias evidence register or earlier bias research in the repo on main, any remote branch, or commit history. The only existing register is `docs/data/outlets.json` with `label`, `point`, `confidence`, `whyLabel`; I followed that field format and said so in the report.
- The Advertiser: Leans right is defensible. Best recent dated source: The Australia Institute report (15 May 2025) endorsement table (9 of 10 party endorsements to the Coalition, 1996-2022) plus the SMH 2 May 2025 record of its 2025 editorial (no formal Coalition endorsement, but right-leaning framing). MBFC rates it Right, but the page is dated 2017 and is not recent. Source types: published research report + outlet's own consistent editorial pattern.
- The Mercury: Leans right is only partly defensible. Best recent dated source: Reuters Institute Digital News Report Australia 2026 (16 June 2026, University of Canberra author) names The Mercury among outlets that endorsed the right-of-centre Coalition in 2025, plus SMH 2 May 2025 quoting its 2025 Dutton-led Coalition editorial. But its 1996-2025 record is mixed (6 Coalition, 2 Labor, 3 none), a Tasmanian analyst called it not particularly slanted (2024), no MBFC page exists (404), and the Dec 2026 ABC story is about stadium editorial control, not left/right politics. Keep Leans right only with Low confidence; otherwise Split is the honest alternative.
- FOR Auditor: independently review whether The Mercury should stay Leans right (Low confidence) or become Split, given the mixed endorsement record and no recent content-slant study.

## Site builder

### 2026-12-31 07:30 UTC — live site audit, split bar CSP fix, favicon

- Branch `site/review25-audit` (not main): report `docs/review25-site-audit.md`, plus 2 small fixes. The split bar on multi-outlet cards was 0 px wide because CSP `style-src 'self'` blocked the inline `style="width:..."`; widths are now set from script through `data-width` (CSP unchanged). Added `docs/favicon.svg` and icon links on both pages to stop the `/favicon.ico` 404. No grouping logic, tie rule, frozen truth, pass mark or data touched.
- Live check: every page and all 36 shards return 200 and match local main; no card missing a link; 0 non-https links; 120-link sample gave 71 HTTP 200, 49 HTTP 403 (News Corp bot block), 0 404 or 410. Home payload is about 131 KB gzip (index 50 KB, then newest shard 62 KB); 10.7 s to first cards at 50 KB/s uncached without gzip; search or any filter loads all 14.1 MB.
- Not fixed: home payload and search loading all shards; cache-busting on every fetch; internal reports and `docs/data/bodytext/*.jsonl.gz` are public on GitHub Pages; no outlet pages, share images or 404 page; syndicated stories show under an outlet filter but are not counted in the outlet chip.
- FOR Collector: four News Corp outlets (Herald Sun, Courier-Mail, The Advertiser, The Mercury) were degraded at 14 items after Google News 429 in the 06:31 UTC run. Also confirm that `docs/data/bodytext/` should be public on the site, or move it out of `docs/`.
- FOR Tester: add a check that generated card HTML has no inline `style=` attributes, so CSP regressions like the split bar bug are caught.

## Tester

Nothing yet.

## Auditor

Nothing yet.

## Planner

Nothing yet.

## Launch and sales

Nothing yet.

## School

Nothing yet.
