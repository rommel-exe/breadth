# Site audit (round 25)

- Date: 2026-12-31 07:25 UTC
- Live site: https://rommel-exe.github.io/breadth/
- Local main commit: `bdc19d2`
- Branch: `site/review25-audit` (not `main`)
- Scope: read-only audit of the live public site with real HTTP requests, a real browser session, and the local copy of `docs/`. Grouping logic, the tie rule, frozen truth and pass marks were not touched.

## Method

- Requested every public page, script, style and data file on the live site and recorded status, size and time.
- Compared the SHA-256 hash of every live file with the local copy on `main`.
- Loaded the home page and the About page in a browser and read the console and network logs.
- Tested a story card's "Why this label", "Load older" and "Show more" paths, and the split bar under the live CSP.
- Scanned all 36 shards (2,866 stories) for missing links, non-https links, missing shard files, shard size and index count mismatches.
- Sent real requests to a random sample of 120 external story links.

## Findings

### Pages and files

- All site pages and assets return HTTP 200: `/`, `/about.html`, `/app.js`, `/styles.css`, `/runs.js`, `/data/index.json`, `/data/outlets.json`, `/data/health.json`, `/data/runs.json`, `/data/fact_stoplist.json`.
- All 36 shards in `index.json` return HTTP 200. Live bytes, sizes and hashes match the local copy on `main`.
- The only failed request on the home page was `/favicon.ico` (404 at the domain root). The About page had no console errors.
- Internal anchors resolve: `about.html#labels`, `about.html#sources`, `#sections`, and the `./` links.
- No custom `404.html`, `robots.txt` or `sitemap.xml` (GitHub default 404 page is used).

### Broken links and cards

- 0 stories missing a headline link, 0 stories with no link at all, 0 non-https links, 0 malformed URLs, 0 outlet entries missing a link when the card has other links.
- On the loaded home feed: 46 cards, 0 plain-title (unlinked) headlines, 0 article links with a non-https target.
- External link sample (120 random card links): 71 returned HTTP 200; 49 returned HTTP 403. All 49 are News Corp sites (`theaustralian`, `heraldsun`, `couriermail`, `advertiser`, `mercury`, `dailytelegraph`) blocking a browser-like bot request. 0 returned 404 or 410. I cannot confirm that those 49 links are dead or live behind the bot block; the About page warns that some links ask for a subscription.
- "Why this label" opens the note. "Load older" loaded the next shard (46 to 85 shown). No broken card interaction found.

### Data size and load time on a slow connection

- `index.json`: 108,949 B raw, 50,428 B over the wire with gzip.
- 36 shards: 14,127,135 B raw total (13.47 MiB). Largest shard 399,818 B (`stories/2026-12-15.json`), all under the 500 KB cap. Newest shard `stories/2026-12.json`: 379,105 B raw, 61,638 B with gzip.
- Home initial payload: 581,659 B raw (568 KB). With gzip over the wire: 133,817 B (about 131 KB): HTML 1,742 + CSS 4,660 + app.js 13,796 + index 50,428 + newest shard 61,638 + outlets 869 + health 684.
- Requests are sequential: `index.json` first, then the newest shard. Throttled to 50 KB/s (about 400 kbps) without gzip, the live requests took 2.63 s for `index.json` and 8.05 s for the newest shard, 10.7 s before first cards. With gzip (~131 KB) the transfer estimate at 50 KB/s is about 2.7 s plus about 2 s of round trips.
- "Load older" fetches one shard (about 380 KB raw, about 8 s at 50 KB/s uncached on a slow link).
- "Show all saved stories", and the first search or filter change, fetch all remaining 35 shards at once (14.1 MB raw). At 50 KB/s that is about 4.7 minutes of transfer.
- Every data request is cache-busted (`?v=Date.now()`) with `cache: "no-store"`, so a returning reader downloads the index and newest shard again.

### Index counts

- `storyIds` in the index matches the 2,866 stories in the shards. No duplicate story ids, no missing or extra shards.
- `labelStoryCounts` matches the recomputed story labels exactly: Leans right 1,835, Leans left 902, Split 120, Syndicated 9.
- `outletStoryCounts` is lower than the raw count of stories that list an outlet (for example SMH 366 vs 373, The Age 359 vs 366). The difference is exactly the 9 syndicated stories, which `_story_aggregate_counts` excludes from outlet counts by design. Not a site bug.

### Browser and CSP

- The split bar on multi-outlet cards was broken. The pages send `style-src 'self'`, which blocks the inline `style="width:..."` attribute on `.split-seg`. In the browser, all 14 segments across the loaded split cards had computed width 0 px, and the console showed CSP errors on every card render. The bar was an empty track.
- Confirmed in the live browser under the same CSP that setting `element.style.width` from script is allowed (a 66.67% segment measured 621 px of a 932 px bar).

### Public files that look internal

The live site serves these because they are inside `docs/`:

- Internal reports, e.g. `/data-budget.md`, `/freshness.md`, `/round45-blocked-audit.md`, `/event-2b-audit.md` (all HTTP 200).
- `/data/fact_stoplist.json` (HTTP 200).
- `/data/bodytext/2026-12-30.jsonl.gz` (1,288,653 B) and `/data/bodytext/2026-12-31.jsonl.gz` (246,931 B) (HTTP 200). `/data/bodytext` itself returns 301 to a 404 directory.

### Site status at audit time

- Data was 48 minutes old at 07:19 UTC; freshness banner correctly hidden.
- Feed status WARN: 8 of 12 outlets returned stories. Herald Sun, Courier-Mail, The Advertiser and The Mercury were degraded at 14 items after Google News returned HTTP 429; the status note shows this correctly.

## Fixed on this branch

1. Split bar widths (`docs/app.js`): replaced the inline style attribute with `data-width`, and after rendering the feed set each segment's width through `segment.style.width`. The strict CSP is unchanged. Verified the mechanism in the live browser under the live CSP.
2. Favicon 404 (`docs/favicon.svg`, `docs/index.html`, `docs/about.html`): added a local SVG icon and an icon link on both pages. Local file returns 200.
3. This audit file.

Checks: `node --check docs/app.js` passes. Browser check of the old live page confirmed the CSP cause and that script-set widths work.

## Not fixed (needs a bigger design decision or another owner)

- Initial payload and shard waterfall: about 131 KB gzip and 10.7 s uncached at 50 KB/s before first cards. Search and filter download all 14.1 MB at once. Options are an index-only search, lazy search, smaller shards, or accepting the cost. This changes how the site loads data.
- Cache-busting and `no-store` on every fetch: no reuse between visits. A caching policy is a design choice.
- Internal notes and data files under `docs/` are public on GitHub Pages (see list above), including raw body-text files. Moving reports or body text out of `docs/` changes paths other bots use and needs agreement.
- No separate outlet pages and no share images (no `og:image` or Twitter meta tags). The role lists these; they are not built. Building them needs a URL scheme and image generation plan.
- No custom `404.html` (minor).
- Syndicated stories appear when a reader filters by an outlet, but they are not counted in that outlet's chip (SMH chip 366, 373 stories once all shards load). Needs a decision to hide them under outlet filters or count them.
- Confirming dead publisher links is blocked by News Corp bot protection (HTTP 403). A link checker cannot prove those links are dead without an allowance for them.
- The 4 degraded News Corp outlets are a Collector/data issue, not a site issue.

FOR Collector: four News Corp outlets (Herald Sun, Courier-Mail, The Advertiser, The Mercury) were degraded at 14 items after Google News HTTP 429 in the 06:31 UTC run; the site shows this as WARN. Also, `docs/data/bodytext/*.jsonl.gz` is publicly served from the site; please confirm that is intended or move it out of `docs/`.

FOR Tester: a small check that generated card HTML has no inline `style=` attributes would catch CSP regressions like the split bar bug.
