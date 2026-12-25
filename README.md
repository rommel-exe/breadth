# Breadth

Australian news, side by side. Stage 1 preview.

## What is here

- `feeds.json`: the free headline feed(s) for each of the 12 launch outlets.
- `collector/collect.py`: fetches every feed, keeps new articles, skips links already seen, and writes `docs/data/articles.json`.
- `docs/`: the static Breadth site (GitHub Pages source). It shows the collected articles, outlet labels, sections, summaries and links.
- `.github/workflows/collect.yml`: runs every 30 minutes, collects new articles, and commits updated data back to the repo.

## Stage 1 data

Each article stores outlet, title, original link, time published, section, first 200 characters of the summary, and the first time Breadth saw the link.

## Feed notes

- Guardian Australia, The Canberra Times, The Age, The Sydney Morning Herald, Australian Financial Review and The West Australian have working direct RSS feeds.
- The six News Corp papers (The Australian, Herald Sun, Daily Telegraph, Courier-Mail, Advertiser, Mercury) have empty or blocked direct RSS feeds. Breadth uses Bing News RSS for `site:<domain>` and extracts the original article link from it.
- A link is skipped if Breadth has already seen it. The collector is safe to run repeatedly.
