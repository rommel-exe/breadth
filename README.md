# Breadth

Australian news, side by side. Stage 1 preview.

## What is here

- `feeds.json`: the free headline feed for each of the 12 launch outlets, plus a free Google News backup for the six News Corp papers.
- `collector/collect.py`: fetches every feed, keeps new articles, repairs saved sections and summaries, skips links already seen, checks the saved article data, and writes `docs/data/articles.json` and `docs/data/health.json`.
- `docs/`: the static Breadth site (GitHub Pages source). It shows the collected articles, outlet labels, sections, summaries, links, feed health in Melbourne time, the "Why this label" notes and an About / How it works page.
- `.github/workflows/collect.yml`: runs every 30 minutes, collects new articles, commits updated articles and feed health together, and flags feed health. It fails the run when an outlet is down.
- `.github/workflows/tests.yml`: runs the offline checks on pushes that touch code, tests, feeds or workflows, and on every pull request. Bot data commits touch only `docs/data/` so they do not start a test run. It sets `REQUIRE_NODE=1`, so a missing Node.js fails the run instead of skipping the time-zone and site checks.
- `.github/workflows/link-check.yml`: manual live workflow, kept separate from the offline tests. It runs a 60-link sample check and then the raw section audit.
- `tests/adversarial_check.py`: offline adversarial checks for text cleaning, links, dates, sections, summaries, feed health, labels, trust pages, data validation, cache busting, feed content safety, unicode and long-word wrapping, empty or broken data and the site. It blocks sockets and urllib, so any live call fails the run. It runs the real `docs/app.js` checks through Node.js. Python standard library only.
- `tests/link_check.py`: live link checker. HTTP 401/402/403/451 on any domain is `unchecked`: the site blocks automated checks, so the link was not checked. It is a warning and does not fail the run unless `--strict` is passed. Unchecked links are never counted as checked or as passed. HTTP 404/410 is `broken`: the link is checked again after 5 seconds, and a story under 2 hours old gets a third try after 30 seconds. It is marked broken only after every try fails. Broken links and network errors fail the run.
- `tests/section_audit.py`: live section audit. It samples up to 20 raw items per outlet and shows the raw categories or URL beside the final section, logging dropped or misfiled items, empty-section rows and a mismatch count per outlet.
- `screenshots/stage1-r4/`: review screenshots for home (phone and desktop), About, an open outlet note and a title-only card.

## Stage 1 data

Each article stores outlet, title, original link, time published, section, a summary and the first time Breadth saw the link. Sections come from one small fixed set: News, Politics, Business, World, Sport, Culture, Lifestyle, Tech, Health, Opinion. Run `python collector/collect.py --report-sections` for section counts per outlet.

Section mapping checks every feed category and every section segment in the article URL, and the highest-priority section wins. Opinion pieces on a `/commentisfree/` or `/opinion/` path are filed under Opinion. News Corp paths such as `/news/world/…/live-coverage/<id>` and `/news/opinion/…/news-story/<id>` use the specific section, not the leading `news` segment. The Canberra Times section still comes from the article page metadata. AFR's feed only tags four sections, so an AFR article uses its URL path fallback (skipping the story slug); if the path gives no section evidence the section is left empty, the audit says so, and the data check stops the run before saving.

Before saving, the collector checks every article: required fields, valid `published` and `firstSeen` times, a section in the fixed ten, an `https://` link, and a link on its own outlet's domain. A failure prints the failing article ids (their links) and exits non-zero without writing `articles.json` or `health.json`. Run `python collector/collect.py --validate-data` to check the saved file by itself. The offline suite also guards the data file size below 1 MB (the current file is about 352 KB).

Summaries are cleaned (tags, entities, extra spaces and zero-width characters removed), cut at whole sentences up to 200 characters, and finished with a full stop when a feed description has none. A single sentence longer than 200 characters is cut at a word boundary with an ellipsis. Backup stories have no summary and show the headline only, with a title-only card style. Titles and summaries are escaped as plain text on the site, only `https://` links become clickable, and long unbroken words and right-to-left titles wrap at phone width. All times on the site use one fixed formatter in Australia/Melbourne time with an AEDT (daylight saving) or AEST (winter) label.

The site requests each data file with a unique `?v=` query and `cache: "no-store"`, so readers get the newest `articles.json`, `outlets.json` and `health.json` after a collector run. If `articles.json` is missing, returns 404 or cannot be parsed, the page shows a clear error message instead of a blank page.

## Feed notes

- Guardian Australia, The Canberra Times, The Age, The Sydney Morning Herald, Australian Financial Review and The West Australian have working direct RSS feeds.
- The six News Corp papers (The Australian, Herald Sun, Daily Telegraph, Courier-Mail, Advertiser, Mercury) have empty or unavailable direct RSS feeds. Breadth uses Bing News RSS for `site:<domain>` and extracts the original article link from it.
- Bing can miss stories or return 0 items. When the Bing feed fails or returns fewer than 5 usable items, Breadth also reads a Google News RSS search feed for that paper and resolves each Google link to the publisher's own article.
- The Google link decoder uses an undocumented Google endpoint. Each decode has a timeout, each outlet has a time budget and a failure limit per run, and decoded links are cached by Google article id (seeded from saved fallback articles). If decoding fails, existing articles are kept, no Google link is ever saved, and the outlet is flagged.
- When the Bing feed recovers, the outlet returns to `ok`, stories already saved from the backup are refreshed with the real summary and section, and no duplicate is added. A story is matched by publisher host, path and any non-tracking query (tracking codes are removed). The same syndicated path on two News Corp papers stays separate, and a live blog update with its own query (for example `?page=2`) or its own update page stays separate from the live blog.
- A link is skipped if Breadth has already seen it. The collector is safe to run repeatedly.
- The Canberra Times feed has no categories and its URLs carry no section, so its section is read from the article page (`article:section` metadata).

## Feed health

`docs/data/health.json` lists every outlet with a status. Worst state wins: `down` > `degraded` > `stale` > `ok`. Each outlet entry also stores `lastNewAt` (the last time the outlet added a new article) and `noNew24h` (true when it added 0 new items in 24 hours). The stored `healthy` count keeps stale outlets flagged, so a stale outlet reduces it.

- `ok`: the main feed delivered items and the outlet added stories in the last 24 hours.
- `degraded`: the main feed failed or returned fewer than 5 items, or the backup source failed, but usable items remain.
- `stale`: no new items for a full day (24 hours) and no feed problem. Exactly 24 hours flags; 23h59m stays ok. The overall status is WARN when one or more outlets are up but added 0 new items in 24h.
- `down`: no usable items from any source. The overall status is FAIL when an outlet is down.

The file is written before the commit step and staged in the same commit as `articles.json`. It has no run timestamp and no per-run counters (`items`, `new`), so it changes only when an outlet's health changes. A quiet 30-minute run therefore makes no commit. The home page shows the last update time in Melbourne time, the overall status word (OK, WARN or FAIL), two separate numbers (outlets returned stories, and outlets with no new stories in 24h), and the worst flagged outlets first. It does not call a stale outlet unhealthy. The GitHub Actions step summary also lists the outlets with no new stories in 24h. In GitHub Actions, `python collector/collect.py --check-health` adds `::warning::` / `::error::` annotations and exits non-zero when any outlet is down.

## Checks and link checks

```bash
python tests/adversarial_check.py          # offline checks, runs in CI (needs Node.js; CI sets REQUIRE_NODE=1)
python collector/collect.py --check-health # health gate used by the collector workflow
python collector/collect.py --validate-data # data checks: fields, times, sections, https URLs, outlet domains
python collector/collect.py --report-sections
python tests/section_audit.py              # live raw-feed section audit (manual)
python tests/link_check.py --sample 60     # live sample across all outlets (manual)
python tests/link_check.py --all           # live check of every article link
python tests/link_check.py --all --strict  # also fail on unchecked links (HTTP 401/402/403/451: site blocks automated checks)
```

The offline suite makes no network calls. Live checks live in `tests/link_check.py` and `tests/section_audit.py` and run separately, by hand or with the manual Link check workflow in GitHub Actions (Actions → Link check (live) → Run workflow). That workflow runs `python tests/link_check.py --sample 60` and `python tests/section_audit.py --sample 20`.

The link checker prints a short summary: ok, unchecked, broken and errors, with unchecked hosts listed together. The `unchecked` count is never included in the checked count. Without `--strict`, only broken and error results fail the run; with `--strict`, unchecked results fail too.
