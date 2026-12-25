# Breadth

Australian news, side by side. Stage 1 preview.

## What is here

- `feeds.json`: the free headline feed for each of the 12 launch outlets. The six News Corp papers use Bing as one source and a free Google News RSS search as a second source, merged on every run.
- `collector/collect.py`: fetches every feed, keeps new articles, repairs saved sections and summaries, skips links already seen, checks the article data before saving, drops bad articles and logs their ids, and writes `docs/data/articles.json` and `docs/data/health.json`.
- `docs/`: the static Breadth site (GitHub Pages source). It shows every saved story, outlet labels, sections, summaries, links, feed health in Melbourne time, the "Why this label" notes and an About / How it works page. A clear message tells visitors when JavaScript is off. Small screens tested: 320x568 and landscape 844x390.
- `.github/workflows/collect.yml`: runs every 30 minutes, collects new articles, commits updated articles and feed health together, and flags feed health. It has a `concurrency` group with `cancel-in-progress: false`, so overlapping scheduled runs wait instead of cancelling each other. It has `timeout-minutes: 10`. If a push is rejected, it runs `git pull --rebase origin main` and pushes again, up to 3 tries in total. Top-level permissions are read-only; only the `collect` job has `contents: write`.
- `.github/workflows/tests.yml`: runs the offline checks on pushes that touch code, tests, feeds or workflows, and on every pull request. Bot data commits touch only `docs/data/` so they do not start a test run. It has read-only permissions, `timeout-minutes: 15` and `REQUIRE_NODE=1`, so a missing Node.js fails the run instead of skipping the time-zone and site checks. Every action is pinned to a major version, and the offline suite runs `bash -n` on every workflow `run` block and lints the workflow YAML.
- `.github/workflows/link-check.yml`: manual live workflow, kept separate from the offline tests. It has read-only permissions and `timeout-minutes: 15`. It runs the internal site link check, a 60-link sample check and then the raw section audit.
- `tests/adversarial_check.py`: offline adversarial checks for text cleaning, links, dates, sections, summaries, feed health, labels, trust pages, data validation and rejection rules, cache busting, feed content safety, unicode and long-word wrapping, empty or broken data, search and hash safety, the worst-case 480 fair trim, merged Bing and Google sources, `--force-fallback`, crash safety, workflow permissions, action pins, `bash -n` run blocks, token safety, YAML lint, all-stories rendering, the JavaScript-off message, workflows and the site. It blocks sockets and urllib, so any live call fails the run. It runs the real `docs/app.js` checks through Node.js. Python standard library only.
- `tests/link_check.py`: live link checker. It writes a GitHub Actions step summary with the checked, unchecked, broken and error counts. HTTP 401/402/403/451 on any domain is `unchecked`: the site blocks automated checks, so the link was not checked. It is a warning and does not fail the run unless `--strict` is passed. Unchecked links are never counted as checked, as ok or as passed. HTTP 404/410 is `broken`: the link is checked again after 5 seconds, and a story under 2 hours old gets a third try after 30 seconds. It is marked broken only after every try fails. Broken links and network errors fail the run.
- `tests/internal_link_check.py`: offline check of the site's own links. It checks every internal link and asset in `docs/index.html` and `docs/about.html`: index to About, About to index, the note links (Outlet labels, Sources and update time, Sections) and the CSS and JS files. It exits non-zero if any target file or anchor id is missing.
- `tests/section_audit.py`: live section audit. It samples up to 20 raw items per outlet and shows the raw categories or URL beside the final section, logging dropped or misfiled items, empty-section rows and a mismatch count per outlet.
- `screenshots/stage1-r6/`: round 6 review screenshots: home at 390x844 and 1280x900, About, an open outlet note, and the WARN health note with rejected articles. Older screenshots stay in `screenshots/stage1-r4/`.

## Stage 1 data

Each article stores outlet, title, original link, time published, section, a summary and the first time Breadth saw the link. Sections come from one small fixed set: News, Politics, Business, World, Sport, Culture, Lifestyle, Tech, Health, Opinion. Run `python collector/collect.py --report-sections` for section counts per outlet.

Section mapping checks every feed category and every section segment in the article URL, and the highest-priority section wins. Opinion pieces on a `/commentisfree/` or `/opinion/` path are filed under Opinion. News Corp paths such as `/news/world/…/live-coverage/<id>` and `/news/opinion/…/news-story/<id>` use the specific section, not the leading `news` segment. The Canberra Times section still comes from the article page metadata. AFR's feed only tags four sections, so an AFR article uses its URL path fallback (skipping the story slug); if the path gives no section evidence the section is left empty, the audit says so, and the article fails the data check.

### Data checks and rejected articles

Before saving, the collector checks every candidate article (saved and new): required fields, valid `published` and `firstSeen` times, a section in the fixed ten, an `https://` link, and a link on its own outlet's domain.

- A bad article is **rejected**: the collector logs its id (its link) and the problems, drops it, and saves the rest of the good articles.
- The run still **fails** when more than 20% of all candidate articles fail the data check, or when every outlet has no good articles left (every outlet fails). Exactly 20% bad still saves and warns; 21% bad fails. If all candidate articles are bad (all bad), every outlet fails and nothing is saved. On a failed run the old `articles.json` and `health.json` stay on disk unchanged.
- When bad articles are rejected and the run continues, health is set to **WARN** even if every outlet returned stories. The health file stores the total rejected count and a rejected count for each outlet. The home page note shows the status as WARN and shows `N articles rejected by data checks`. The site stats card ("Outlets returned stories") and the health note use the same summary helper, so their numbers cannot contradict each other. The Actions step summary has a `Rejected` column and the rejected count.
- Run `python collector/collect.py --validate-data` to check the saved file by itself. This strict check reports every bad saved article and exits non-zero if any is found. Run `python collector/collect.py --check-health` to read `health.json`, print warnings or errors, and exit non-zero when any outlet is down.
- The offline suite also guards the data file size below 1 MB (the current file is about 473 KB at 608 articles). The site shows every saved story; the fair 480 trim is kept only for a worst case above 5000 stories, far past the 1 MB guard.

Summaries are cleaned (tags, entities, extra spaces and zero-width characters removed), cut at whole sentences up to 200 characters, and finished with a full stop when a feed description has none. A single sentence longer than 200 characters is cut at a word boundary with an ellipsis. Backup stories have no summary and show the headline only, with a title-only card style. Titles and summaries are escaped as plain text on the site, only `https://` links become clickable, and long unbroken words and right-to-left titles wrap at phone width. All times on the site use one fixed formatter in Australia/Melbourne time with an AEDT (daylight saving) or AEST (winter) label.

The home feed shows at most **480** stories. Before the global trim to 480, it keeps each outlet's newest **15** stories in the current filter, so a large outlet cannot crowd a small one out of the feed. The kept stories stay newest first, and "Show more articles" still adds 60 at a time up to the cap. Search text is only compared as text and is never inserted as HTML, and the page ignores the URL hash; search payloads such as `"><img onerror=alert(1)>` and `<script>alert(1)</script>` create no elements and show no errors.

The site requests each data file with a unique `?v=` query and `cache: "no-store"`, so readers get the newest `articles.json`, `outlets.json` and `health.json` after a collector run. If `articles.json` is missing, returns 404 or cannot be parsed, the page shows a clear error message instead of a blank page.

## Feed notes

- Guardian Australia, The Canberra Times, The Age, The Sydney Morning Herald, Australian Financial Review and The West Australian have working direct RSS feeds.
- The six News Corp papers (The Australian, Herald Sun, Daily Telegraph, Courier-Mail, Advertiser, Mercury) have empty or unavailable direct RSS feeds. Breadth uses Bing News RSS for `site:<domain>` and extracts the original article link from it.
- The six News Corp papers use two sources on every run: Bing is source one and a Google News RSS search feed is source two. The collector merges both lists, so each paper gets well over the 14 items Bing alone returns. `--force-fallback` runs the Google source alone for those six papers, prints per-paper resolved counts and total time, and saves nothing.
- The Google link decoder uses an undocumented Google endpoint. Each decode has a timeout, each outlet has a 40 second decode budget (`GOOGLE_DECODE_BUDGET = 40.0`) and a failure limit per run. Decoded links are cached by Google article id. The cache is seeded from saved Google News articles and from Bing stories that matched a Google item, so steady-state runs skip the decode work and stay under 60 seconds (measured 9 to 12 seconds with live feeds; cold first run 126 seconds; a warm `--force-fallback` run took 3.04 seconds with 120 of 120 links cached). No Google link is ever saved. If every backup item fails, the outlet is flagged as degraded when Bing still has usable items.
- A story found by both sources is saved once. The duplicate is matched by publisher host, path and any non-tracking query (tracking codes such as `utm_*` and `oc` are removed). The Bing version keeps its feed summary and section, and the saved story keeps the Google id so the next run can use the decode cache. The same syndicated path on two News Corp papers stays separate, and a live blog update with its own query (for example `?page=2`) or its own update page stays separate from the live blog.
- A link is skipped if Breadth has already seen it. The collector is safe to run repeatedly.
- The Canberra Times feed has no categories and its URLs carry no section, so its section is read from the article page (`article:section` metadata).
- News Corp links are **unchecked** by the live link checker. Those publisher sites return HTTP 401/402/403/451 to automated checks, so the link checker lists them under `unchecked` and never counts them as checked, as ok or as passed. Use `--strict` to make unchecked links fail the run.

## Feed health

`docs/data/health.json` lists every outlet with a status. Worst state wins: `down` > `degraded` > `stale` > `ok`. Each outlet entry also stores `lastNewAt` (the last time the outlet added a new article), `noNew24h` (true when it added 0 new items in 24 hours) and `rejected` (articles dropped for that outlet in the last run). The health file also stores a top-level `rejected` total. The stored `healthy` count keeps stale outlets flagged, so a stale outlet reduces it.

- `ok`: the main feed delivered items (and, for the six merged News Corp papers, the Google source returned items) and the outlet added stories in the last 24 hours. A healthy main feed is not marked degraded just because the Google source also ran.
- `degraded`: the main feed failed or returned fewer than 5 items, or the merged Google source returned 0 items or failed on a run, but usable items remain.
- `stale`: no new items for a full day (24 hours) and no feed problem. Exactly 24 hours flags; 23h59m stays ok. The overall status is WARN when one or more outlets are up but added 0 new items in 24h.
- `down`: no usable items from any source. The overall status is FAIL when an outlet is down.
- **WARN with rejected articles:** if any candidate article is rejected by the data check and the run continues, the overall status is WARN and the rejected counts are stored. The outlet entries stay ok/healthy when their feeds worked, so the stats card still reports the outlets that returned stories. If an outlet is down, FAIL wins over WARN.

The file is written before the commit step and staged in the same commit as `articles.json`. It has no run timestamp and no per-run counters (`items`, `new`), so it changes only when an outlet's health, last-new time or rejected count changes. A quiet 30-minute run therefore makes no commit. The home page shows the last update time in Melbourne time, the overall status word (OK, WARN or FAIL), two separate numbers (outlets returned stories, and outlets with no new stories in 24h), the rejected count when it is above zero, and the worst flagged outlets first. It does not call a stale outlet unhealthy. The GitHub Actions collector step summary shows the outlet table with the `No new 24h` column, the `Rejected` column and the total rejected count. In GitHub Actions, `python collector/collect.py --check-health` adds `::warning::` / `::error::` annotations and exits non-zero when any outlet is down.

## Workflows, timeouts and summaries

- **Workflow hardening:** each workflow sets read-only top-level `permissions` (`contents: read`). Only the `collect` job gets `contents: write`. Every action is pinned to a major version (`actions/checkout@v4`, `actions/setup-python@v5`). The offline suite runs `bash -n` on every workflow `run` block and runs a YAML structure lint on all three workflow files. No workflow references `GITHUB_TOKEN` or `secrets.`, and no command echoes or prints a token.
- **Overlapping collect runs:** `.github/workflows/collect.yml` sets `concurrency: group: breadth-feed-collector` with `cancel-in-progress: false`. If a run is still busy when the next 30-minute run starts, the new run waits.
- **Push retry:** after committing data, the collect workflow runs `git pull --rebase origin main` and `git push`. If the push is rejected, it pulls with rebase and pushes again, up to 3 tries in total. After the third rejection the step fails.
- **Timeouts:** the collect job has `timeout-minutes: 10`. The offline tests job and the manual link-check job each have `timeout-minutes: 15`. With 12 outlets at the 40 second decode budget each, the worst-case decode time is `12 × 40 = 480 seconds` (8 minutes), which stays under the 600 second collect timeout.
- **Collector step summary:** shows the feed health heading, the outlets with no new stories in 24h, the rejected total, and the outlet table with `Status`, `No new 24h`, `Rejected`, `Items`, `New`, `Last new article` and `Issues` columns.
- **Link check step summary:** shows the link counts, the checked and unchecked totals, the unchecked hosts, and the result. It always states the unchecked count and says unchecked links were not checked. It never says unchecked links passed.

## Site, small screens and JavaScript

The site shows every saved story, 60 at a time with `Show more articles` until the last story is visible. Load time and data size were measured at 493 articles (367,424 bytes) before round 6 merged the sources. The old fair 480 trim stays only as a worst-case guard for lists above 5000 stories; the 1 MB data guard remains.

With JavaScript off, a yellow message at the top of the page says: "Breadth needs JavaScript to load the headlines. Turn JavaScript on in your browser, then reload this page." It replaces the blank feed with a clear instruction. A browser test with JavaScript disabled checks that the message is visible.

Small screens were checked at 320x568 portrait and 844x390 landscape for overflow, tap targets and clipped text. On phones every chip, outlet-note button, article link, search box, load-more button and footer link has a tap area of at least 44px. New screenshots are in `screenshots/stage1-r6/`.

## Checks and link checks

```bash
python tests/adversarial_check.py           # offline checks, runs in CI (needs Node.js; CI sets REQUIRE_NODE=1)
python collector/collect.py --force-fallback # live Google backup check for the six News Corp papers; saves nothing
python collector/collect.py --check-health  # health gate used by the collector workflow
python collector/collect.py --validate-data # strict check of saved articles: fields, times, sections, https URLs, outlet domains
python collector/collect.py --report-sections # section counts per outlet
python tests/internal_link_check.py         # offline check of the site's own links (index <-> About, note links, assets)
python tests/section_audit.py               # live raw-feed section audit (manual)
python tests/link_check.py --sample 60      # live sample across all outlets (manual)
python tests/link_check.py --all            # live check of every article link
python tests/link_check.py --all --strict   # also fail on unchecked links (HTTP 401/402/403/451: site blocks automated checks)
```

The offline suite makes no network calls. Live checks live in `tests/link_check.py` and `tests/section_audit.py` and run separately, by hand or with the manual Link check workflow in GitHub Actions (Actions → Link check (live) → Run workflow). That workflow runs `python tests/internal_link_check.py`, then `python tests/link_check.py --sample 60`, then `python tests/section_audit.py --sample 20`.

The link checker prints a short summary: ok, unchecked, broken and errors, with unchecked hosts listed together. The `unchecked` count is never included in the checked count. Without `--strict`, only broken and error results fail the run; with `--strict`, unchecked results fail too.
