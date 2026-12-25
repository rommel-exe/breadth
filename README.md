# Breadth

Australian news, side by side. Stage 1 preview.

## What is here

- `feeds.json`: the free headline feed for each of the 12 launch outlets, plus a free Google News backup for the six News Corp papers.
- `collector/collect.py`: fetches every feed, keeps new articles, repairs saved sections and summaries, skips links already seen, and writes `docs/data/articles.json` and `docs/data/health.json`.
- `docs/`: the static Breadth site (GitHub Pages source). It shows the collected articles, outlet labels, sections, summaries, links, feed health, the "Why this label" notes and an About / How it works page.
- `.github/workflows/collect.yml`: runs every 30 minutes, collects new articles, commits updated articles and feed health, and fails the run when an outlet feed is down.
- `.github/workflows/tests.yml`: runs `tests/adversarial_check.py` on every push and pull request.
- `tests/adversarial_check.py`: adversarial checks for text cleaning, links, dates, sections, summaries, feed health, labels, trust pages and the site. Python standard library only.
- `tests/link_check.py`: live link checker. It treats News Corp's HTTP 403 to scripts as a known block, not a failure.

## Stage 1 data

Each article stores outlet, title, original link, time published, section, a summary of whole sentences up to 200 characters, and the first time Breadth saw the link. Sections come from one small fixed set: News, Politics, Business, World, Sport, Culture, Lifestyle, Tech, Health, Opinion.

## Feed notes

- Guardian Australia, The Canberra Times, The Age, The Sydney Morning Herald, Australian Financial Review and The West Australian have working direct RSS feeds.
- The six News Corp papers (The Australian, Herald Sun, Daily Telegraph, Courier-Mail, Advertiser, Mercury) have empty or blocked direct RSS feeds. Breadth uses Bing News RSS for `site:<domain>` and extracts the original article link from it.
- Bing can miss stories or return 0 items. When the Bing feed fails or returns fewer than 5 usable items, Breadth also reads a Google News RSS search feed for that paper and resolves each Google link to the publisher's own article. The backup only adds stories. Existing articles are kept when a feed fails.
- A link is skipped if Breadth has already seen it. The collector is safe to run repeatedly.
- The Canberra Times feed has no categories and its URLs carry no section, so its section is read from the article page (`article:section` metadata).

## Feed health

`docs/data/health.json` lists every outlet with a status:

- `ok`: the feed delivered items and added stories in the last 24 hours.
- `degraded`: the main feed failed or returned fewer than 5 items, but the backup source supplied items.
- `stale`: no new articles for a full day (24 hours).
- `down`: no usable items from any source.

The home page shows the last update time and how many outlets are healthy. The collector prints a table and writes a GitHub Actions job summary. `python collector/collect.py --check-health` adds `::warning::` / `::error::` annotations and exits non-zero when any outlet is down, so the workflow fails visibly.

## Checks and link checks

```bash
python tests/adversarial_check.py          # offline checks, runs in CI
python tests/link_check.py --sample 60     # live sample across all outlets
python tests/link_check.py --all           # live check of every article link
```

The link checker reports News Corp 403 responses as `blocked-known` (not failures) because those pages open in a real browser. 404/410 responses and network errors fail the run.
