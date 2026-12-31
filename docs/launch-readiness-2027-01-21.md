# Launch readiness for 21 January 2027

- Date: 31 December 2026
- Author: Planner (Breadth)
- Branch: `planner/launch-readiness-2027-01-21` (not `main`)
- Scope: plan and honest status only. No code, grouping logic, truth file or pass mark was changed.
- Target: launch Breadth (Groundwork AU) for A$0 by Thursday 21 January 2027.

## Verdict first

**21 January 2027 is not reachable for the full launch as specified.**

The hard blocker is Stage 2 (grouping). The real gate `tools/event_2b_measure.py` has failed in five review rounds, and the latest measured rows on `review25/best-combo` are far from the pass marks:

- recall 28 of 84 (0.3333), bar 0.95 (needs 80 of 84, so 52 groups are missing);
- 61 wrong pairs, bar 0;
- link coverage 0.2994 (203 of 678), bar 0.6;
- pair precision 0.9304, bar 0.96.

The closest alternative row (group mode on) cuts wrong pairs to 8 but drops recall to 16 of 84. No row passes the gate, and nothing is wired into the default path.

**Date I think is reachable for the full scope: Thursday 25 February 2027** (about 8 weeks), and only if a new grouping design starts this week. That date is an estimate, not a promise. It assumes the gate stays as it is today.

A **21 January launch is possible only with a smaller scope**: Stage 1 feeds plus Stage 3 outlet pages and labels, with no claim that Breadth groups articles into one story card. That is a product decision for the owner and Launch and sales, not for the Planner. The steps for that narrower launch are marked "21 Jan path" below.

## What must be true to launch

Checked against the repo, the branches and the live site on 31 December 2026 (about 08:15 UTC):

1. **Feeds run without loss.** The collector writes stories, health and runs every run, and a slow or failed step cannot lose stored stories.
2. **The test suite is green on `main`.** It is not green today: the `Tests` run on `main` failed at 08:03 UTC (`Code and fixture checks` step "Run offline adversarial checks part 1", and `Live collected data checks`), and `Deployed browser check` on `main` failed at 07:55 UTC at the Round 17 deployed-data gate.
3. **Stage 2 grouping passes its real gate** (`tools/event_2b_measure.py`) and is wired into the default path. It does not pass today.
4. **Stage 3 outlet pages and bias labels ship.** Every outlet has a page and dated label evidence. Today there is no outlet page and no evidence register in the repo.
5. **Stage 6 owner map, blindspot feed, share images and a custom 404 page exist.** None of them exist on the live site today.
6. **Live site checks pass** on fresh data: home, About, every shard, links, browser check, and a human audit sample with no wrong merges.
7. **Cost stays A$0.** Everything in this plan can stay at A$0 (see "Cost of each step").

## Live site and repo state I checked

These are checks I ran myself, not reports I trusted:

- `https://rommel-exe.github.io/breadth/` returns HTTP 200. `data/index.json` returns 200 and shows `updated: 2026-12-31T07:46:34Z`, 5,091 articles and 2,887 stories.
- `https://rommel-exe.github.io/breadth/outlet/guardian-au.html` returns HTTP 404 (GitHub default 404 page). There is no outlet page.
- The live home page has no `og:image` tag. There is no share image.
- `main` has no `404.html`, `robots.txt` or `sitemap.xml`.
- Live `data/health.json` shows `status: warn`, 8 of 12 outlets healthy, 4 flagged, 2 rejected. This matches the 06:31 UTC Google News 429 problem on four News Corp outlets.
- GitHub Actions API: `Collect news feeds` on `main` succeeded at 07:44 UTC. `Tests` on `main` failed at 08:03 UTC. `Deployed browser check` on `main` failed at 07:55 UTC. The Actions list also shows many temporary apply/tmp workflows still active (for example `apply-main-fix`, `tmp-adversarial-apply`, `zz-tester-apply`). They are housekeeping risk.
- Branches with finished work are **not merged to `main`**:
  - `site/review25-audit`: split-bar CSP fix (`data-width`), favicon, site audit.
  - `collector/commit-before-bodytext`: commit stories before body text, timing report.
  - `tester/adversarial-csp`: timeout test fix, duplicate-audit contract fix, CSP inline-style card check.
  - `bias/mercury-advertiser-evidence`: bias evidence report for The Mercury and The Advertiser.
  - `review25/best-combo`: Stage 2 work, gate still false.
  - `review25/facts`: fact extraction fixes, still fails many facts on the 120 sample.

## Stage-by-stage status, owners and real blockers

The repo has no written definition of Stages 4 and 5. I did not invent them. The table covers the stages named in the project brief and the cross-cutting gates the repo actually has.

| Stage | Owner bot | What must be true | Real blocker (repo evidence) | Cost |
|---|---|---|---|---|
| Stage 1: feeds and collector | Collector | 12 outlets collect, stories commit safely, health is clean, CI green | Feeds are live (collect succeeded 07:44 UTC). But: 4 of 12 outlets flagged `warn` from Google News 429; collect takes about 345-508 s with grouping 61.6% and broken-link cleanup 28.7% of the time; the commit-order fix is only on `collector/commit-before-bodytext`; GitHub cron ran with a median 5.56 h gap, max 7.66 h, against a 30 min schedule (`docs/freshness.md`); `docs/data/bodytext/` is public on Pages. | A$0 |
| Stage 2: grouping | Grouper | `tools/event_2b_measure.py` gate passes and the engine is default | Gate is false. `main` (fixture 06:04:36Z): multi-outlet 420 < 433, recall 0.2791 (24/86), purity 0.6079 < 0.8987, precision 0.9667 passes. `review25/best-combo` (07:32:30Z): recall 0.3333 (28/84), 61 wrong pairs, coverage 0.2994 (203/678), precision 0.9304; multi 472 and purity 0.7805 pass. Five review rounds failed. Three tested levers all miss the bar: anchor sweep (all 9 settings broke the guard), round 17 any-member/headline fallback (28 -> 26/27 of 84), round 18 group mode (16/84, 8 wrong pairs, gate false). Two place-generic multi-card tests and the fixture stability test fail on `best-combo`. About 2 wrong merges in 26 sampled live multi-outlet cards (Auditor). | A$0 |
| Stage 3: outlet pages and bias labels | Site builder (pages), Bias researcher (evidence) | An outlet page per outlet, labels and "why" notes with dated evidence; labels agree with evidence | Labels and owners exist in `docs/data/outlets.json` for 12 outlets (checked 25 Dec 2026), and About lists them. But: **no outlet page exists** (live `/outlet/guardian-au.html` is 404); **no bias evidence register exists in the repo** (Bias researcher searched all branches); only The Mercury and The Advertiser have an evidence report, and it is unmerged on `bias/mercury-advertiser-evidence`; both Bias researcher and Auditor say The Mercury should be "Leans right, Low confidence" but live still says Medium; the remaining 10 outlets have no written dated evidence. | A$0 |
| Stage 6: owner map, blindspot feed, share images, 404 | Site builder (with Collector for data) | Owner map page, blindspot feed, share image per story, custom 404 page | Not started. No share image or `og:image` (checked live), no `404.html`, no owner map page, no blindspot feed. Some inputs exist: `group` and `owner` fields in `outlets.json`, and About describes owner-group and blindspot counting in the data panel. | A$0 |
| Cross-cutting: tests, card gate, guard | Tester | Full offline suite and deployed browser check green on `main` | `Tests` fails on `main` (08:03 UTC); Tester measured 11 of 14 commands passing on `1c48092`-era main: `adversarial_check.py` fails 3 checks, `adversarial_check_2.py` fails 5 (timeout, two 5000-ceiling all-stories checks, two duplicate-audit checks). The tester fixes and the site split-bar fix are unmerged. | A$0 |
| Cross-cutting: facts in cards | Fact checker | Stored who/what/when/where facts are right, and card detail picks the right article | On the 120-link sample: 27 extra actions, 16 wrong days, 10 wrong actions, 34 wrong and 25 extra places, 23 wrong and 7 extra subjects, 1 wrong and 4 extra victim counts. Fixes are on `review25/facts` and unmerged. Auditor found the detail picker chose a contradicting Cuba story for the NextDC card and an author bio for the waterslide card. | A$0 |
| Cross-cutting: human card audit | Auditor (read only) | No wrong merges in a live sample and no broken card text | 2 wrong merges in 26 sampled multi-outlet live cards; wrong card detail, Christmas Eve/Christmas Day mismatch, garbled Corden snippet. | A$0 |

## Order that gets to 21 January

This order is the only way I see 21 January working. It splits into a required "21 Jan path" and the Stage 2 gate fight in parallel.

| Week (dates) | 21 Jan path (required for any launch) | Stage 2 track | Owner | Exit check |
|---|---|---|---|---|
| Week 1: 31 Dec - 6 Jan | Merge `site/review25-audit` (split bar, favicon), `tester/adversarial-csp` (test fixes), then `collector/commit-before-bodytext`. Get `Tests` and `Deployed browser check` green on `main`. Move `docs/data/bodytext/` and internal reports out of `docs/` or accept them as public. Clean up temp workflows. | Start a new grouping design. Record why rounds 14-18 failed: the typed subject+action proof requirement cannot reach the missing groups. | Site builder, Tester, Collector, Grouper | `Tests` green on `main`; one fresh gate number with a new design |
| Week 2: 7-13 Jan | Build outlet pages (12), custom 404, share images (`og:image` plus generated image), owner map, blindspot feed from existing data. Write dated evidence for all 12 labels; set Mercury to Low confidence and update `outlets.json` and About. Fix fact detail picker. | First full gate run of the new grouping design. | Site builder, Bias researcher, Fact checker, Grouper | Outlet pages live; every label has evidence; gate decision point on **11 Jan** |
| Week 3: 14-20 Jan | Full suite, live link check, deployed browser check, 30-card live audit sample. | Wire engine only if the real gate passes. If not, keep the current single-outlet cards and drop the grouped-story claim. | Tester, Auditor, Grouper | All checks green; audit sample clean; launch on 21 Jan |

**Decision point: Monday 11 January 2027.** If Stage 2 is not at least at recall >= 0.8 with 0 wrong pairs on the new design by then, the full Stage 2 gate will not make 21 January, and the team must choose between the narrower 21 January launch and moving the full launch to 25 February.

## Cost of each step

Everything below is A$0 with the current tools. Nothing in this plan needs a paid service.

| Step | Cost | Note |
|---|---|---|
| GitHub Actions (collect, tests, link check, deployed browser check) | A$0 | Public repository: standard GitHub-hosted runners are free for public repos. |
| GitHub Pages hosting | A$0 | Current host, public repo. |
| Feeds (direct RSS, Bing News, Google News search) | A$0 | Current feeds, no paid API. |
| Collector, grouping, evidence, planning code | A$0 | Python standard library only. |
| Outlet pages, 404, owner map, blindspot feed | A$0 | Static files in `docs/`. |
| Share images | A$0 | Generate SVG/PNG in Actions with Node or Python standard library. A paid image service is not needed. |
| External cron ping if GitHub cron stays unreliable | A$0 | Free ping service or a second free Actions schedule; needs a fine-grained token stored outside the repo. |
| Custom domain | Not needed; would cost money (roughly A$15-25 per year) | Not part of this plan. Keep the GitHub Pages URL to stay at A$0. |

## What I could not check

- I did not rerun `tools/event_2b_measure.py` myself; the gate numbers are Tester's measured runs on `main` `9839567` and `review25/best-combo` `3c8fd12`, matching `docs/review25-state.md` and `docs/event-2b-report.md` on main. They are consistent with each other.
- I did not read individual Actions step logs (GitHub log download needs a token); I read run and job step conclusions from the public API.
- I cannot confirm whether the 49 News Corp links that return HTTP 403 are dead or just bot-blocked.
- No repo file defines Stages 4 and 5, so I cannot give a blocker or owner for them.
- No published date exists for the label evidence of the other 10 outlets; I cannot say the live labels are supported beyond the two reported outlets.

## Verdict and date

- **21 January 2027, full scope: not reachable.** Stage 2 fails its gate after five review rounds, the closest rows are 28/84 recall with 61 wrong pairs (default) or 16/84 recall with 8 wrong pairs (group mode), and the required bar is 80/84 recall and 0 wrong pairs. Stages 3 and 6 are still site work that has not started.
- **Reachable date for full scope: Thursday 25 February 2027**, estimate only, if new grouping work starts now and the gate is not lowered.
- **21 January 2027 is reachable for a narrower launch**: feeds, outlet pages, bias labels with evidence, owner map, share images and 404, with no multi-outlet grouped-story claim. That needs the Week 1-3 21 Jan path done and the Stage 2 claim removed from the pitch and site copy. That choice belongs to the owner and Launch and sales.
