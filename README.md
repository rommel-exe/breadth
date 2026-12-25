# Breadth

Australian news, side by side. Stage 1 preview.

## What is here

- `feeds.json`: the free headline feed for each of the 12 launch outlets, plus a free Google News backup for the six News Corp papers.
- `collector/collect.py`: fetches every feed, keeps new articles, repairs saved sections and summaries, skips links already seen, and writes `docs/data/articles.json` and `docs/data/health.json`.
- `docs/`: the static Breadth site (GitHub Pages source). It shows the collected articles, outlet labels, sections, summaries, links, feed health in Melbourne time, the "Why this label" notes and an About / How it works page.
- `.github/workflows/collect.yml`: runs every 30 minutes, collects new articles, commits updated articles and feed health together, and flags feed health. It fails the run when an outlet is down.
- `.github/workflows/tests.yml`: runs the offline checks on pushes that touch code, tests, feeds or workflows, and on every pull request. Bot data commits touch only `docs/data/` so they do not start a test run.
- `.github/workflows/link-check.yml`: manual live link check, kept separate from the offline tests.
- `tests/adversarial_check.py`: offline adversarial checks for text cleaning, links, dates, sections, summaries, feed health, labels, trust pages and the site. It blocks sockets and urllib, so any live call fails the run. Python standard library only.
- `tests/link_check.py`: live link checker. Only HTTP 401/402/403/451 on the six News Corp domains is a known block. 404/410 anywhere, and 401/402/403/451 on any other domain, are broken links and fail the run.

## Stage 1 data

Each article stores outlet, title, original link, time published, section, a summary and the first time Breadth saw the link. Sections come from one small fixed set: News, Politics, Business, World, Sport, Culture, Lifestyle, Tech, Health, Opinion. Run `python collector/collect.py --report-sections` for section counts per outlet.

Summaries are cleaned (tags, entities, extra spaces and zero-width characters removed), cut at whole sentences up to 200 characters, and finished with a full stop when a feed description has none. A single sentence longer than 200 characters is cut at a word boundary with an ellipsis. Backup stories have no summary and show the headline only. All times on the site use one fixed formatter in Australia/Melbourne time with an AEDT (daylight saving) or AEST (winter) label.

## Feed notes

- Guardian Australia, The Canberra Times, The Age, The Sydney Morning Herald, Australian Financial Review and The West Australian have working direct RSS feeds.
- The six News Corp papers (The Australian, Herald Sun, Daily Telegraph, Courier-Mail, Advertiser, Mercury) have empty or blocked direct RSS feeds. Breadth uses Bing News RSS for `site:<domain>` and extracts the original article link from it.
- Bing can miss stories or return 0 items. When the Bing feed fails or returns fewer than 5 usable items, Breadth also reads a Google News RSS search feed for that paper and resolves each Google link to the publisher's own article.
- The Google link decoder uses an undocumented Google endpoint. Each decode has a timeout, each outlet has a time budget and a failure limit per run, and decoded links are cached by Google article id (seeded from saved fallback articles). If decoding fails, existing articles are kept, no Google link is ever saved, and the outlet is flagged.
- When the Bing feed recovers, the outlet returns to `ok`, stories already saved from the backup are refreshed with the real summary and section, and no duplicate is added (News Corp story links are matched without query strings).
- A link is skipped if Breadth has already seen it. The collector is safe to run repeatedly.
- The Canberra Times feed has no categories and its URLs carry no section, so its section is read from the article page (`article:section` metadata).

## Feed health

`docs/data/health.json` lists every outlet with a status. Worst state wins: `down` > `degraded` > `stale` > `ok`.

- `ok`: the main feed delivered items and the outlet added stories in the last 24 hours.
- `degraded`: the main feed failed or returned fewer than 5 items, or the backup source failed, but usable items remain.
- `stale`: no new articles for a full day (24 hours) and no feed problem.
- `down`: no usable items from any source.

The file is written before the commit step and staged in the same commit as `articles.json`. It has no run timestamp and no per-run counters (`items`, `new`), so it changes only when an outlet's health changes. A quiet 30-minute run therefore makes no commit. The home page shows the last update time in Melbourne time, the overall status word (OK, WARN or FAIL), the healthy outlet count and the worst flagged outlets first. In GitHub Actions, `python collector/collect.py --check-health` adds `::warning::` / `::error::` annotations and exits non-zero when any outlet is down.

## Checks and link checks

```bash
python tests/adversarial_check.py          # offline checks, runs in CI
python collector/collect.py --check-health # health gate used by the collector workflow
python collector/collect.py --report-sections
python tests/link_check.py --sample 60     # live sample across all outlets (manual)
python tests/link_check.py --all           # live check of every article link
```

The offline suite makes no network calls. Live checks live in `tests/link_check.py` and run separately (by hand or with the manual Link check workflow). The link checker prints a short summary: ok, known-blocked (six News Corp domains only), broken and errors. Only broken and error results fail the run.
