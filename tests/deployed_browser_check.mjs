#!/usr/bin/env node
// Permanent deployed-build browser check (Round 10).
// Run: node tests/deployed_browser_check.mjs
import { chromium } from "playwright";

const BASE_URL = (process.env.BROWSER_BASE_URL || "https://rommel-exe.github.io/breadth/").replace(/\/?$/, "/");
const failures = [];
const checks = [];
function check(name, condition, detail = "") {
  if (condition) {
    checks.push(name);
    console.log(`PASS: ${name}`);
  } else {
    failures.push(`${name}${detail ? ` (${detail})` : ""}`);
    console.log(`FAIL: ${name}${detail ? ` (${detail})` : ""}`);
  }
}
function num(text) {
  const match = String(text || "").replace(/,/g, "").match(/\d+/);
  return match ? Number(match[0]) : NaN;
}
function storyMatchesSearch(story, query) {
  const parts = [story.headline || "", ...(Array.isArray(story.sharedFacts) ? story.sharedFacts : [])];
  for (const entry of story.outlets || []) {
    parts.push(entry.headline || "", entry.outletName || "", entry.snippet || "");
    for (const update of entry.articles || []) {
      parts.push(update.headline || "", update.snippet || "", update.title || "");
    }
  }
  return parts.join(" ").toLowerCase().includes(query.toLowerCase());
}
async function fetchLiveData(base) {
  const indexResponse = await fetch(new URL("data/index.json", base));
  if (!indexResponse.ok) throw new Error(`index HTTP ${indexResponse.status}`);
  const index = await indexResponse.json();
  const stories = [];
  for (const shard of index.shards || []) {
    const response = await fetch(new URL(`data/${shard.file}`, base));
    if (!response.ok) throw new Error(`shard ${shard.file} HTTP ${response.status}`);
    const doc = await response.json();
    stories.push(...(doc.stories || []));
  }
  return { index, stories };
}
async function scrollWidthOk(page) {
  return page.evaluate(() => {
    const doc = document.documentElement;
    const body = document.body;
    return Math.max(doc.scrollWidth, body ? body.scrollWidth : 0) <= Math.max(doc.clientWidth, body ? body.clientWidth : 0) + 1;
  });
}
async function cardCount(page) {
  return page.locator("#feed > article.article").count();
}
async function waitForCards(page, expected, total) {
  await page.waitForFunction(
    ({ expected, total }) => {
      const cards = document.querySelectorAll("#feed > article.article").length;
      const result = document.getElementById("resultCount")?.textContent || "";
      return cards === expected && result.includes(`of ${total} total`) && !document.querySelector("#feed .loading-older");
    },
    { expected, total },
    { timeout: 90000 }
  );
}

const { index, stories } = await fetchLiveData(BASE_URL);
check("deployed index has no title-duplicate fault beyond the fresh-data allowance", Number(index.quality?.titleDuplicateGroups ?? -1) <= 1, `got ${index.quality?.titleDuplicateGroups}`);
for (const title of ["Superquiz, Monday, December 28", "My first job"]) {
  const matches = stories.filter((story) => String(story.headline || "").trim().toLowerCase() === title.toLowerCase());
  const outlets = new Set(matches.flatMap((story) => (story.outlets || []).map((entry) => entry.outlet)));
  check(
    `duplicate card pair collapsed for "${title}"`,
    matches.length === 1 && outlets.has("smh") && outlets.has("the-age") && (matches[0].syndicated || matches[0].sameOwnerCopy || Number(matches[0].outletCount) >= 2),
    `cards=${matches.length}, outlets=${[...outlets].join(",")}`
  );
}
const expectedSearch = stories.filter((story) => storyMatchesSearch(story, "Sydney to Hobart")).length;
const browser = await chromium.launch({ headless: true });
try {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, cacheEnabled: false, bypassCSP: true });
  const page = await context.newPage();
  await page.goto(BASE_URL, { waitUntil: "domcontentloaded" });
  await page.waitForSelector("#labelChips .chip[data-label]", { timeout: 60000 });
  await page.waitForFunction(() => document.querySelectorAll("#outletChips .chip").length > 1, null, { timeout: 60000 });

  const note = await page.locator("#outletChipNote").textContent().catch(() => "");
  check("outlet chip explanation line is present", /outlet chip counts a story under every outlet/i.test(note || ""), String(note || "").slice(0, 100));

  const chipData = await page.locator("#labelChips .chip[data-label]").evaluateAll((buttons) =>
    buttons.map((button) => ({
      label: button.dataset.label,
      count: button.querySelector(".count") ? Number(button.querySelector(".count").textContent.replace(/,/g, "")) : null,
    }))
  );
  const labeled = chipData.filter((item) => item.label !== "all" && Number.isFinite(item.count));
  check("label chips carry counts", labeled.length > 0, JSON.stringify(labelChipsForLog(labeled)));
  let firstPublishChecked = 0;
  for (const item of labeled) {
    await page.evaluate((label) => {
      const button = [...document.querySelectorAll("#labelChips .chip[data-label]")].find((b) => b.dataset.label === label);
      if (button) button.click();
    }, item.label);
    await waitForCards(page, item.count, index.storyCount);
    const actual = await cardCount(page);
    check(`label chip "${item.label}" card count equals chip number`, actual === item.count, `chip ${item.count}, cards ${actual}`);
    const expectedFromIndex = Number(index.labelStoryCounts?.[item.label]);
    check(`label chip "${item.label}" matches deployed index`, !Number.isFinite(expectedFromIndex) || expectedFromIndex === item.count, `index ${expectedFromIndex}, chip ${item.count}`);
    const firstTexts = await page.locator("#feed > article.article .story-first").allTextContents();
    for (const text of firstTexts) {
      if (!text.trim().startsWith("First to publish:")) continue;
      firstPublishChecked += 1;
      const hasUnit = /\b\d+\s*(?:min|h)\b/.test(text) || /level with the second outlet/i.test(text);
      if (!hasUnit) {
        check("first-publish time has a unit", false, text.slice(0, 120));
      }
    }
  }
  check("first-publish lines were checked", firstPublishChecked > 0, `checked ${firstPublishChecked}`);
  check("first-publish times have a unit (min or h)", !failures.some((item) => item.startsWith("first-publish time has a unit")));

  // Search check.
  await page.evaluate(() => {
    const all = [...document.querySelectorAll("#labelChips .chip[data-label]")].find((b) => b.dataset.label === "all");
    if (all) all.click();
  });
  await page.waitForFunction(() => !document.querySelector("#feed .loading-older"), null, { timeout: 60000 }).catch(() => {});
  await page.fill("#search", "Sydney to Hobart");
  await page.waitForFunction(
    ({ expected, total }) => {
      const cards = document.querySelectorAll("#feed > article.article").length;
      const result = document.getElementById("resultCount")?.textContent || "";
      return cards === expected && result.includes(`of ${total} total`);
    },
    { expected: expectedSearch, total: index.storyCount },
    { timeout: 90000 }
  );
  const searchCards = await cardCount(page);
  check('search "Sydney to Hobart" returns the expected count', searchCards === expectedSearch, `expected ${expectedSearch}, cards ${searchCards}`);

  // Round 11: recall searches and a merged card's shared-facts line.
  for (const query of ["Boxing Day Test", "Meta smart glasses"]) {
    const expectedForQuery = stories.filter((story) => storyMatchesSearch(story, query)).length;
    await page.fill("#search", query);
    await page.waitForFunction(
      ({ expected, total }) => {
        const cards = document.querySelectorAll("#feed > article.article").length;
        const result = document.getElementById("resultCount")?.textContent || "";
        return cards === expected && result.includes(`of ${total} total`);
      },
      { expected: expectedForQuery, total: index.storyCount },
      { timeout: 90000 }
    );
    const countForQuery = await cardCount(page);
    check(`search "${query}" returns the expected count`, countForQuery === expectedForQuery && expectedForQuery > 0, `expected ${expectedForQuery}, cards ${countForQuery}`);
  }
  await page.fill("#search", "Boxing Day Test");
  await page.waitForFunction(
    ({ expected, total }) => {
      const cards = document.querySelectorAll("#feed > article.article").length;
      const result = document.getElementById("resultCount")?.textContent || "";
      return cards === expected && result.includes(`of ${total} total`);
    },
    { expected: stories.filter((story) => storyMatchesSearch(story, "Boxing Day Test")).length, total: index.storyCount },
    { timeout: 90000 }
  );
  const boxingFacts = await page.locator("#feed > article.article .shared-facts").allTextContents();
  check("merged Boxing Day Test card shows shared facts with real details", boxingFacts.some((text) => /Matt Renshaw|four changes/i.test(text)), boxingFacts.join(" | ").slice(0, 240));
  check("shared facts show per-fact report provenance", boxingFacts.some((text) => /(?:Shared facts:|One detail in common:).*\(\d+ of \d+ reports?\)/.test(text)), boxingFacts.join(" | ").slice(0, 240));

  // Round 11: stale banner follows the 90-minute rule.
  const banner = await page.evaluate(() => {
    const node = document.getElementById("staleBanner");
    return { exists: !!node, hidden: node ? node.hidden : true, text: node ? node.textContent || "" : "" };
  });
  const newsAsOf = await page.evaluate(() => {
    const node = document.getElementById("newsAsOf");
    return { exists: !!node, text: node ? node.textContent || "" : "" };
  });
  const ageMinutes = Math.max(0, (Date.now() - Date.parse(index.updated || "")) / 60000);
  check("front page shows News as of time under the title", newsAsOf.exists && /^News as of /.test(newsAsOf.text), String(newsAsOf.text || "").slice(0, 140));
  check("front page shows 3-hour stale line only when data is over 3 hours old", newsAsOf.exists && (/over 3 hours old/i.test(newsAsOf.text) === (ageMinutes >= 180)), `age ${ageMinutes.toFixed(1)}m, text ${String(newsAsOf.text || "").slice(0, 160)}`);

  // Round 20: non-news cards have no outlet count or split bar.
  await page.fill("#search", "Superquiz");
  await page.waitForFunction(() => {
    const cards = [...document.querySelectorAll("#feed > article.article")];
    return cards.length > 0 && cards.every((card) => !card.querySelector(".loading-older"));
  }, null, { timeout: 90000 }).catch(() => {});
  const nonNewsCard = await page.evaluate(() => {
    const card = [...document.querySelectorAll("#feed > article.article")].find((item) => /Superquiz/i.test(item.textContent || ""));
    if (!card) return null;
    return {
      text: card.textContent || "",
      count: card.querySelector(".story-count")?.textContent?.trim() || "",
      hasSplit: !!card.querySelector(".split-bar"),
    };
  });
  check("non-news card says Puzzle, not a news story with no outlet count and no split bar", Boolean(nonNewsCard) && /Puzzle, not a news story/.test(nonNewsCard.count) && !/\d+ outlets/.test(nonNewsCard.count) && nonNewsCard.hasSplit === false, JSON.stringify(nonNewsCard || {}).slice(0, 220));

  // Round 20: single-outlet detail field wording is shown.
  await page.fill("#search", "Browse gas project");
  await page.waitForFunction(() => document.querySelectorAll("#feed > article.article").length > 0, null, { timeout: 90000 }).catch(() => {});
  const detailTexts = await page.locator("#feed > article.article .detail-fact").allTextContents();
  check("single-outlet detail renders as Detail from <Outlet name>: ...", detailTexts.some((text) => /^Detail from .+?:/.test(text.trim())), detailTexts.join(" | ").slice(0, 220));
  check(
    "stale banner shows when data is 90 minutes old or older and stays hidden when fresh",
    banner.exists && banner.hidden === !(ageMinutes >= 90) && (ageMinutes < 90 || /out of date/i.test(banner.text)),
    `age ${ageMinutes.toFixed(1)}m, hidden ${banner.hidden}, text ${banner.text.slice(0, 120)}`
  );

  // Round 15: injected old timestamp just over 90 minutes proves the stale banner renders.
  const over90Context = await browser.newContext({ viewport: { width: 1280, height: 900 }, cacheEnabled: false, bypassCSP: true });
  const over90Page = await over90Context.newPage();
  const over90Updated = new Date(Date.now() - 95 * 60 * 1000).toISOString();
  await over90Page.route("**/data/index.json*", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ...index, updated: over90Updated }) })
  );
  await over90Page.goto(BASE_URL, { waitUntil: "domcontentloaded" });
  await over90Page.waitForSelector("#feed > article.article", { timeout: 60000 });
  await over90Page.waitForFunction(() => {
    const node = document.getElementById("staleBanner");
    return !!node && !node.hidden && /This page may be out of date/.test(node.textContent || "");
  }, null, { timeout: 60000 });
  const over90Proof = await over90Page.evaluate(() => {
    const node = document.getElementById("staleBanner");
    return { hidden: node ? node.hidden : true, text: node ? node.textContent || "" : "", header: document.getElementById("headerMeta")?.textContent || "" };
  });
  check(
    "injected timestamp 95 minutes old renders the stale banner (over 90 minutes)",
    over90Proof.hidden === false
      && /This page may be out of date\. The newest data is 1 hour \d+ minutes? old/.test(over90Proof.text)
      && /data is 1 hour \d+ minutes? old/.test(over90Proof.header),
    JSON.stringify(over90Proof).slice(0, 240)
  );
  await over90Context.close();

  // Round 12: deterministic stale-banner proof with an injected 6-hour-old timestamp.
  const staleContext = await browser.newContext({ viewport: { width: 1280, height: 900 }, cacheEnabled: false, bypassCSP: true });
  const stalePage = await staleContext.newPage();
  const staleUpdated = new Date(Date.now() - 6 * 60 * 60 * 1000).toISOString();
  await stalePage.route("**/data/index.json*", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ...index, updated: staleUpdated }) })
  );
  await stalePage.goto(BASE_URL, { waitUntil: "domcontentloaded" });
  await stalePage.waitForSelector("#feed > article.article", { timeout: 60000 });
  await stalePage.waitForFunction(() => {
    const node = document.getElementById("staleBanner");
    return !!node && !node.hidden && /This page may be out of date\. The newest data is 6 hours \d+ minutes? old/.test(node.textContent || "");
  }, null, { timeout: 60000 });
  const staleProof = await stalePage.evaluate(() => {
    const node = document.getElementById("staleBanner");
    const style = node ? getComputedStyle(node) : null;
    return {
      hidden: node ? node.hidden : true,
      text: node ? node.textContent || "" : "",
      background: style ? style.backgroundColor : "",
      border: style ? style.borderTopColor : "",
      color: style ? style.color : "",
      header: document.getElementById("headerMeta")?.textContent || "",
      newsAsOf: document.getElementById("newsAsOf")?.textContent || "",
    };
  });
  check(
    "injected 6-hour-old timestamp renders the amber stale banner with plain age text",
    staleProof.hidden === false
      && /This page may be out of date\. The newest data is 6 hours \d+ minutes? old/.test(staleProof.text)
      && staleProof.background === "rgb(58, 47, 18)"
      && staleProof.border === "rgb(240, 180, 41)"
      && /data is 6 hours \d+ minutes? old/.test(staleProof.header)
      && /News as of /.test(staleProof.newsAsOf)
      && /over 3 hours old/i.test(staleProof.newsAsOf),
    JSON.stringify(staleProof).slice(0, 320)
  );
  await staleContext.close();

  // About numbers add up.
  await page.goto(new URL("about.html", BASE_URL).toString(), { waitUntil: "domcontentloaded" });
  await page.waitForSelector("#dataQuality dl.quality-list", { timeout: 60000 });
  const quality = await page.locator("#dataQuality dl.quality-list > div").evaluateAll((rows) => {
    const out = {};
    for (const row of rows) {
      const dt = row.querySelector("dt")?.textContent?.trim() || "";
      const dd = row.querySelector("dd")?.textContent?.trim() || "";
      out[dt] = dd;
    }
    return out;
  });
  const totalStories = num(quality["Stories"]);
  const categories = [
    ["single outlet", num(quality["Single-outlet stories"])],
    ["genuine multi-outlet", num(Object.entries(quality).find(([key]) => key.startsWith("Genuine multi-outlet stories"))?.[1])],
    ["same-owner copy", num(quality["Same-owner copy cards"])],
    ["syndicated non-news", num(quality["Syndicated non-news cards"])],
  ];
  const categorySum = categories.reduce((sum, [, value]) => sum + value, 0);
  check("About story categories add up to Stories", Number.isFinite(totalStories) && totalStories === categorySum, `${categories.map(([name, value]) => `${name}=${value}`).join(", ")}, sum=${categorySum}, stories=${totalStories}`);
  const q = index.quality || {};
  check("About single-outlet story count matches index", categories[0][1] === Number(q.singleOutletStories), `${categories[0][1]} vs ${q.singleOutletStories}`);
  check("About genuine multi-outlet count matches index", categories[1][1] === Number(q.genuineMultiOutletStories), `${categories[1][1]} vs ${q.genuineMultiOutletStories}`);
  check("About same-owner copy count matches index", categories[2][1] === Number(q.sameOwnerCopyStories), `${categories[2][1]} vs ${q.sameOwnerCopyStories}`);
  check("About syndicated non-news count matches index", categories[3][1] === Number(q.syndicatedStories), `${categories[3][1]} vs ${q.syndicatedStories}`);
  const cleanDen = Number(q.cleanMultiOutletCards);
  const rawQualityText = quality["Multi-outlet cards (raw)"] || "";
  const cleanQualityText = quality["Multi-outlet cards (clean news)"] || "";
  check(
    "About shows raw and clean multi-outlet counts",
    Number(q.rawMultiOutletCards) >= 90
      && Number(q.rawMultiOutletCards) >= cleanDen
      && cleanDen >= 81
      && Number(q.multiOutletCards) === cleanDen
      && rawQualityText.includes(String(q.rawMultiOutletCards))
      && cleanQualityText.includes(String(cleanDen)),
    `raw="${rawQualityText}", clean="${cleanQualityText}", index raw=${q.rawMultiOutletCards} clean=${cleanDen}`
  );
  const sharedDetailText = quality["Two or more shared details"] || "";
  const sharedDetailMatch = sharedDetailText.match(/(\d+)\s+of\s+(\d+)/);
  const sharedSummary = await page.locator("#sharedDetailsSummary").textContent().catch(() => "");
  check(
    "About shows two or more shared details and matches clean index",
    Boolean(sharedDetailMatch)
      && Number(sharedDetailMatch[1]) === Number(q.storiesWithTwoSharedDetails)
      && Number(sharedDetailMatch[2]) === cleanDen,
    `row="${sharedDetailText}", index=${q.storiesWithTwoSharedDetails} of ${cleanDen}`
  );
  check(
    "About renders the exact two-shared summary sentence from data",
    String(sharedSummary || "").replace(/\s+/g, " ").trim() === `Two or more shared details: ${Number(q.storiesWithTwoSharedDetails)} of ${cleanDen}`,
    `summary="${String(sharedSummary || "").replace(/\s+/g, " ").trim()}"`
  );
  const oneSharedText = quality["One shared detail plus one outlet detail"] || "";
  const oneSharedMatch = oneSharedText.match(/(\d+)\s+of\s+(\d+)/);
  const oneSharedSummary = await page.locator("#oneSharedDetailSummary").textContent().catch(() => "");
  check(
    "About shows one shared detail plus one outlet detail and matches clean index",
    Boolean(oneSharedMatch)
      && Number(oneSharedMatch[1]) === Number(q.storiesWithOneSharedPlusOutletDetail)
      && Number(oneSharedMatch[2]) === cleanDen,
    `row="${oneSharedText}", index=${q.storiesWithOneSharedPlusOutletDetail} of ${cleanDen}`
  );
  check(
    "About renders the exact one-shared-plus-outlet summary sentence from data",
    String(oneSharedSummary || "").replace(/\s+/g, " ").trim() === `One shared detail plus one outlet detail: ${Number(q.storiesWithOneSharedPlusOutletDetail)} of ${cleanDen}`,
    `summary="${String(oneSharedSummary || "").replace(/\s+/g, " ").trim()}"`
  );
  const oneSharedOnlyText = quality["One shared detail only"] || "";
  const oneSharedOnlyMatch = oneSharedOnlyText.match(/(\d+)\s+of\s+(\d+)/);
  const oneSharedOnlySummary = await page.locator("#oneSharedOnlySummary").textContent().catch(() => "");
  check(
    "About shows one shared detail only and matches clean index",
    Boolean(oneSharedOnlyMatch)
      && Number(oneSharedOnlyMatch[1]) === Number(q.storiesWithOneSharedDetailOnly)
      && Number(oneSharedOnlyMatch[2]) === cleanDen,
    `row="${oneSharedOnlyText}", index=${q.storiesWithOneSharedDetailOnly} of ${cleanDen}`
  );
  check(
    "About renders the exact one-shared-only summary sentence from data",
    String(oneSharedOnlySummary || "").replace(/\s+/g, " ").trim() === `One shared detail only: ${Number(q.storiesWithOneSharedDetailOnly)} of ${cleanDen}`,
    `summary="${String(oneSharedOnlySummary || "").replace(/\s+/g, " ").trim()}"`
  );
  const bucketSum = Number(q.storiesWithTwoSharedDetails) + Number(q.storiesWithOneSharedPlusOutletDetail) + Number(q.storiesWithOneSharedDetailOnly) + Number(q.storiesWithNoSharedDetail);
  check("About four shared-detail buckets sum to clean multi-outlet cards", bucketSum === cleanDen, `${q.storiesWithTwoSharedDetails}+${q.storiesWithOneSharedPlusOutletDetail}+${q.storiesWithOneSharedDetailOnly}+${q.storiesWithNoSharedDetail}=${bucketSum} vs ${cleanDen}`);
  const noSharedText = quality["No shared detail"] || "";
  const noSharedMatch = noSharedText.match(/(\d+)\s+of\s+(\d+)/);
  const noSharedSummary = await page.locator("#noSharedDetailSummary").textContent().catch(() => "");
  check(
    "About shows no shared detail and matches clean index",
    Boolean(noSharedMatch)
      && Number(noSharedMatch[1]) === Number(q.storiesWithNoSharedDetail)
      && Number(noSharedMatch[2]) === cleanDen,
    `row="${noSharedText}", index=${q.storiesWithNoSharedDetail} of ${cleanDen}`
  );
  check(
    "About renders the exact no-shared summary sentence from data",
    String(noSharedSummary || "").replace(/\s+/g, " ").trim() === `No shared detail: ${Number(q.storiesWithNoSharedDetail)} of ${cleanDen}`,
    `summary="${String(noSharedSummary || "").replace(/\s+/g, " ").trim()}"`
  );
  const headlineCardsText = quality["Headline-only cards (no shared fact and no detail)"] || "";
  const headlineRowsText = quality["Headline-only outlet rows"] || "";
  check(
    "About counts headline-only cards and outlet rows from live index",
    headlineCardsText.includes(String(Number(q.headlineOnlyCards))) && Number(q.headlineOnlyCards) === 9
      && headlineRowsText.includes(String(Number(q.headlineOnlyOutletRows))) && Number(q.headlineOnlyOutletRows) > 0,
    `cards="${headlineCardsText}", rows="${headlineRowsText}", index cards=${q.headlineOnlyCards} rows=${q.headlineOnlyOutletRows}`
  );
  check(
    "About does not publish old combined real-details claim",
    !("Stories with 2 or more real details" in quality)
      && !("Stories with 2 or more shared details" in quality)
      && String(await page.locator("#dataQuality").textContent()).indexOf("Stories with 2 or more real details") === -1,
    "old combined row absent"
  );

  // No horizontal overflow at desktop and 390x844 on home and About.
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto(BASE_URL, { waitUntil: "domcontentloaded" });
  await page.waitForSelector("#feed > article.article", { timeout: 60000 });
  check("no horizontal overflow at desktop width (home)", await scrollWidthOk(page));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(200);
  check("no horizontal overflow at 390x844 (home)", await scrollWidthOk(page));
  await page.goto(new URL("about.html", BASE_URL).toString(), { waitUntil: "domcontentloaded" });
  await page.waitForSelector("#dataQuality dl.quality-list", { timeout: 60000 });
  check("no horizontal overflow at 390x844 (About)", await scrollWidthOk(page));
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.waitForTimeout(200);
  check("no horizontal overflow at desktop width (About)", await scrollWidthOk(page));

  // Round 24 live DOM card samples (searched on the deployed page).
  await page.goto(BASE_URL, { waitUntil: "domcontentloaded" });
  await page.waitForSelector("#feed > article.article", { timeout: 60000 });
  await page.locator("#search").fill("Part-time spinner exposes Australia weakness");
  await page.waitForTimeout(350);
  const emptyCardText = await page.locator("article.story-card").first().innerText().catch(() => "");
  check("filled s_3699 card shows West Australian detail on deployed page", /Part-time spinner exposes Australia weakness/i.test(emptyCardText) && /Detail from The West Australian/i.test(emptyCardText) && /part-time spinner tore through Australia/i.test(emptyCardText), emptyCardText.replace(/\s+/g, " ").slice(0, 240));
  await page.locator("#search").fill("China threatens retaliation after Trump signs bill");
  await page.waitForTimeout(350);
  const followCardText = await page.locator("article.story-card").first().innerText().catch(() => "");
  check("chips bill follow-up card shows later card in visible follow-up chain", /Follow-up chain: Trump China AI chip bill/i.test(followCardText) && /Later/i.test(followCardText) && /Trump to allow China AI chip export bill/i.test(followCardText), followCardText.replace(/\s+/g, " ").slice(0, 300));
  // Round 25 live checks: headline-only state, follow-up chains, progression and section samples.
  await page.locator("#search").fill("Loved the first Harry Potter film");
  await page.waitForTimeout(350);
  const harryOnlyText = await page.locator("article.story-card").first().innerText().catch(() => "");
  check("headline-only Harry Potter card shows the honest headline-only sentence", /Headline agreement only: outlets share this headline, but no shared fact is supported yet\./i.test(harryOnlyText) && /Loved the first Harry Potter film/i.test(harryOnlyText), harryOnlyText.replace(/\s+/g, " ").slice(0, 300));
  check("Harry Potter follow-up chain links the two cards", /Follow-up chain/i.test(harryOnlyText) && /JK Rowling loves the new Harry Potter/i.test(harryOnlyText), harryOnlyText.replace(/\s+/g, " ").slice(0, 320));
  await page.locator("#search").fill("Beyond The Valley");
  await page.waitForTimeout(350);
  const btvText = await page.locator("article.story-card").first().innerText().catch(() => "");
  check("Beyond the Valley follow-up chain links the two cards", /Follow-up chain/i.test(btvText) && /Festival partially cancelled/i.test(btvText), btvText.replace(/\s+/g, " ").slice(0, 320));
  await page.locator("#search").fill("Bodies of two men found after Tasmania boat accident");
  await page.waitForTimeout(350);
  const tasText = await page.locator("article.story-card").first().innerText().catch(() => "");
  const tasHeadline = await page.locator("article.story-card").first().locator("h2").first().innerText().catch(() => "");
  check("Tasmania boat card uses latest stage headline and current facts", /death toll rises to five/i.test(tasHeadline) && /bodies of two men and three children/i.test(tasText) && /confirmed death toll to five/i.test(tasText) && !/missing brothers/i.test(tasHeadline), `headline=${tasHeadline.slice(0, 180)}`);
  await page.locator("#search").fill("Young dad dies in kayak tragedy");
  await page.waitForTimeout(350);
  const kayakText = await page.locator("article.story-card").first().innerText().catch(() => "");
  const kayakHeadline = await page.locator("article.story-card").first().locator("h2").first().innerText().catch(() => "");
  check("Kayak card uses death stage headline and current fact", /Young dad dies in kayak tragedy/i.test(kayakHeadline) && /(?:has died after a kayaking trip|loses life in kayak tragedy)/i.test(kayakText) && !/missing kayaker/i.test(kayakHeadline), `headline=${kayakHeadline.slice(0, 180)}`);
  const liveSamples = [
    ["s_f3e9db0b5437", "Bodies of two men found after Tasmania boat accident"],
    ["s_85c49d0c5536", "Young dad dies in kayak tragedy at Kangaroo Lake"],
    ["s_b6e6412fbc57", "Loved the first Harry Potter film"],
    ["s_64e8cbf9ab1f", "JK Rowling loves the new Harry Potter"],
    ["s_0bd4c491ead6", "Furious music fans stranded"],
    ["s_ff9ac612860c", "Credit card details of more than 18,000 Electrolux"],
    ["s_4c167472bed4", "Israel launches wave of strikes on eastern Lebanon"],
    ["s_6cd6d86b2bb3", "US military repositions 19 tanker planes to Florida"],
    ["s_dd559cb40f03", "Tribeca LOYAL takes Sydney to Hobart line honours"],
    ["s_547f1b46308c", "UN confirms Catherine Pollard"],
  ];
  for (const [sid, query] of liveSamples) {
    await page.locator("#search").fill(query);
    await page.waitForTimeout(350);
    const card = page.locator("article.story-card").first();
    const text = (await card.count()) ? (await card.innerText()).replace(/\s+/g, " ").trim() : "NOT FOUND IN LIVE DOM";
    console.log(`ROUND25_LIVE_CARD ${sid} :: ${text}`);
    await page.locator("#search").fill("");
    await page.waitForTimeout(80);
  }
  // Round 28 live checks: report wording, majority sections, headline-only badges and empty row labels.
  const round28Cards = [
    { name: "Jeep", query: "Holiday horror as family run over by Jeep", section: "News", count: /7 outlets.*2 separate reports/i, fact: /Three family members were taken to hospital.*\(2 of 2 reports\)/i },
    { name: "wild weather", query: "Thousands without power as wild weather smashes NSW", section: "News", count: /4 outlets.*3 separate reports/i, fact: null },
    { name: "Roosters", query: "Sydney Roosters sign Herbie Farnworth", section: "Sport", count: /7 outlets.*2 separate reports/i, fact: /\(2 of 2 reports\)/i },
    { name: "Poirier", query: "Dustin Poirier says he has", section: "Sport", count: /6 outlets.*2 separate reports/i, fact: /\(2 of 2 reports\)/i },
    { name: "Cleary engagement", query: "Nathan Cleary and Mary Fowler announce engagement", section: "Sport", count: /9 outlets.*7 separate reports/i, fact: /\(3 of 7 reports\)/i },
    { name: "KPMG", query: "KPMG International approves financial lifeline", section: "Business", count: /4 outlets.*2 separate reports/i, fact: /\(2 of 2 reports\)/i },
    { name: "NDIS", query: "Crackdown targets alleged NDIS scammers", section: "News", count: /5 outlets.*4 separate reports/i, fact: null },
    { name: "card-hack", query: "Card details stolen in major hack on popular label", section: "Business", count: /7 outlets.*5 separate reports/i, fact: /\(3 of 5 reports\)/i },
  ];
  const cardUnderTest = page.locator("#feed > article.article").first();
  for (const item of round28Cards) {
    await page.locator("#search").fill(item.query);
    await page.waitForTimeout(350);
    const card = cardUnderTest;
    const exists = (await card.count()) > 0;
    const text = exists ? (await card.innerText()).replace(/\s+/g, " ").trim() : "NOT FOUND IN LIVE DOM";
    const section = exists ? (await card.locator(".story-top .section").first().innerText().catch(() => "")).trim() : "";
    check(`Round 28 ${item.name} card section is ${item.section}`, exists && section === item.section, `section=${section} text=${text.slice(0, 220)}`);
    check(`Round 28 ${item.name} card names separate reports`, exists && item.count.test(text), text.slice(0, 260));
    if (item.fact) {
      check(`Round 28 ${item.name} fact uses report count and is fresh`, exists && item.fact.test(text), text.slice(0, 320));
    }
    if (item.name === "Jeep") {
      const rowLabels = await card.locator(".headline-only-row").allTextContents();
      check("Round 28 empty-snippet rows show Headline only", rowLabels.length > 0 && rowLabels.every((value) => /Headline only/i.test(value)), JSON.stringify(rowLabels));
    }
    await page.locator("#search").fill("");
    await page.waitForTimeout(80);
  }
  await page.locator("#search").fill("Loved the first Harry Potter film");
  await page.waitForTimeout(350);
  const harryBadge = await page.locator("#feed > article.article").first().locator(".headline-only-badge").allTextContents().catch(() => []);
  check("Round 28 empty card shows a visible Headline only badge", harryBadge.some((value) => /Headline only/i.test(value)), JSON.stringify(harryBadge));
  await page.locator("#search").fill("");
  await page.waitForTimeout(80);
  const liveQuality = await page.goto(new URL("about.html", BASE_URL).toString(), { waitUntil: "domcontentloaded" })
    .then(() => page.waitForSelector("#dataQuality dl.quality-list", { timeout: 60000 }))
    .then(() => page.locator("#dataQuality").innerText())
    .catch(() => "");
  console.log("ROUND24_ABOUT_SUMMARIES :: " + [await page.locator("#sharedDetailsSummary").textContent().catch(() => ""), await page.locator("#oneSharedDetailSummary").textContent().catch(() => ""), await page.locator("#oneSharedOnlySummary").textContent().catch(() => ""), await page.locator("#noSharedDetailSummary").textContent().catch(() => "")].map((line) => String(line || "").replace(/\s+/g, " ").trim()).join(" | "));
  for (const sel of ["#sharedDetailsSummary", "#oneSharedDetailSummary", "#oneSharedOnlySummary", "#noSharedDetailSummary"]) {
    const line = await page.locator(sel).textContent().catch(() => "");
    console.log(`ROUND24_ABOUT_LINE ${sel} :: ${String(line || "").replace(/\s+/g, " ").trim()}`);
  }
} finally {
  await browser.close();
}
if (failures.length) {
  console.error(`\nDeployed browser check FAILED (${failures.length}):\n- ${failures.join("\n- ")}`);
  process.exit(1);
}
console.log(`\nDeployed browser check passed (${checks.length} checks) on ${BASE_URL}`);
function labelChipsForLog(items) {
  return items.map((item) => `${item.label}=${item.count}`);
}
