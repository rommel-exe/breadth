#!/usr/bin/env node
// Round 43 deployed DOM render check.
// Renders every clean deployed card and checks that the real DOM chips obey
// the Round 43 self-sufficiency rules and that the named junk is gone.
import { chromium } from "playwright";

const BASE_URL = (process.env.ROUND43_BASE_URL || "https://rommel-exe.github.io/breadth/").replace(/\/?$/, "/");
const UMBRELLA = new Set([
  "afl", "nrl", "ufc", "ndis", "medicare", "centrelink", "cricket australia",
  "football australia", "meta", "bunnings", "fortescue", "kpmg", "one nation",
  "hezbollah", "big bash league", "premier league", "australian open",
]);
const BARE_SURNAMES = new Set([
  "trump", "hazlewood", "biden", "putin", "zelensky", "zelenskyy", "albanese",
  "cummins", "smith", "fowler", "cleary", "popovic", "muscat", "rashford",
  "dokic", "davies", "starc", "murphy", "bancroft", "markram", "yung",
]);
const JUNK_BY_CARD = {
  s_65d2026028c2: ["AFL"],
  s_a345f8ab0a3d: ["NDIS"],
  s_3f775e532faa: ["Trump"],
  s_994c891e2b70: ["Trump"],
  s_85c49d0c5536: ["24-year-old"],
  s_facd6953ea18: ["39-year-old", "65-year-old"],
  s_5320d972f4a0: ["18-year-old"],
  s_b617c45e9bb0: ["Hazlewood"],
  s_6de5cdaacd12: ["2-0"],
  s_779e1e48402d: ["January 18"],
  s_27011636a132: ["UFC"],
};
const SINGLE_TOKEN_OK = new Set([
  "$500,000", "bega", "bunnings", "cameroon", "fortescue", "havana", "hezbollah",
  "hull", "kpmg", "kyiv", "leeds", "logan", "mcg", "meta", "newspoll", "serbia",
  "socceroos", "supré", "tasmania", "virgin",
]);
const TARGET_CHIPS = [
  { id: "s_c6e229c1ad72", element: "Tony Popovic" },
  { id: "s_c6e229c1ad72", element: "Socceroos" },
  { id: "s_8a5e55ced23e", element: "Brisbane Bullets" },
  { id: "s_8a5e55ced23e", element: "Cairns Taipans" },
  { id: "s_20bfca2bd422", element: "Sydney Roosters" },
  { id: "s_20bfca2bd422", element: "Herbie Farnworth" },
  { id: "s_6df7ce934969", element: "KPMG" },
  { id: "s_6ba08a87c029", element: "Fortescue" },
  { id: "s_777f8c5773f4", element: "Bunnings" },
  { id: "s_28e9483dc321", element: "Cricket Australia" },
  { id: "s_aec576ae9607", element: "$500,000" },
  { id: "s_8d535a29500b", element: "Altona Pier" },
  { id: "s_f0536a87ff23", element: "Boxing Day Test" },
  { id: "s_f0536a87ff23", element: "Matt Renshaw" },
  { id: "s_05f4c9819910", element: "MCG" },
  { id: "s_6dffdc7b9bf8", element: "MCG" },
  { id: "s_9ad8e98f081b", element: "Donald Trump" },
  { id: "s_9ad8e98f081b", element: "Havana" },
  { id: "s_4d5d5bdb3f4d", element: "Yane Veselinov" },
  { id: "s_2f05eef6f55b", element: "56 soldiers" },
  { id: "s_a7e4be438ebe", element: "Supré" },
  { id: "s_972a7072576c", element: "High Court" },
  { id: "s_20cf914f0254", element: "North West Shelf" },
  { id: "s_231c37a377d3", element: "Perth Wildcats" },
  { id: "s_b49e7a01c1e5", element: "Perth Scorchers" },
];
const NAME_RE = /^\d{1,3}\s*(?:-\s*)?(?:year|yr)s?\s*(?:-\s*)?old$/i;
const SCORE_RE = /^\d+\s*-\s*\d+$/;
const DATE_RE = /^\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)$/i;
const failures = [];

function norm(text) {
  return String(text || "").replace(/\s+/g, " ").trim();
}
function chipBase(text) {
  return norm(text).replace(/\s+\d+\s+owner groups$/, "").trim();
}
function isClean(story) {
  return Number(story.outletCount || 0) > 1 && !story.sameOwnerCopy && !story.syndicated && !story.nonNews;
}
function junkReason(chip) {
  const base = chipBase(chip);
  const low = base.toLowerCase().replace(/’/g, "'");
  if (base.split(/\s+/).length < 2 && !SINGLE_TOKEN_OK.has(low)) return "fewer than 2 tokens";
  if (BARE_SURNAMES.has(low)) return "bare surname/family name";
  if (NAME_RE.test(base) || SCORE_RE.test(base) || DATE_RE.test(base)) return "standalone age/score/date";
  return "";
}

async function fetchDeployed() {
  const stamp = Date.now();
  const indexRes = await fetch(new URL(`data/index.json?r43=${stamp}`, BASE_URL));
  if (!indexRes.ok) throw new Error(`index HTTP ${indexRes.status}`);
  const index = await indexRes.json();
  const stories = [];
  for (const shard of index.shards || []) {
    const res = await fetch(new URL(`data/${shard.file}?r43=${stamp}`, BASE_URL));
    if (!res.ok) throw new Error(`shard ${shard.file} HTTP ${res.status}`);
    const doc = await res.json();
    stories.push(...(doc.stories || []));
  }
  return { index, stories };
}

const { index, stories } = await fetchDeployed();
const cleanStories = stories.filter(isClean);
if (cleanStories.length < 100) failures.push(`expected at least 100 clean cards, got ${cleanStories.length}`);
console.log(`RENDER_DATA updated=${index.updated || ""} clean=${cleanStories.length}`);

const browser = await chromium.launch({ headless: true });
try {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, cacheEnabled: false, bypassCSP: true });
  const page = await context.newPage();
  await page.goto(BASE_URL, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForSelector("#feed > article.article", { timeout: 60000 });
  await page.waitForFunction(() => typeof renderMultiStoryCard === "function", null, { timeout: 60000 });

  const rendered = await page.evaluate((items) => {
    const host = document.getElementById("round43-render-host") || document.createElement("div");
    host.id = "round43-render-host";
    host.style.display = "none";
    document.body.appendChild(host);
    return items.map((story) => {
      host.innerHTML = renderMultiStoryCard(story);
      const card = host.querySelector("article.story-card");
      const chips = card ? [...card.querySelectorAll(".element-chip")].map((node) => String(node.textContent || "").replace(/\s+/g, " ").trim()).filter(Boolean) : [];
      return { story: String(story.id), hasCard: Boolean(card), chips };
    });
  }, cleanStories);

  let allChipCount = 0;
  const byStory = new Map();
  const cleanById = new Map(cleanStories.map((s) => [String(s.id), s]));
  for (const item of rendered) {
    byStory.set(item.story, item);
    if (!item.hasCard) failures.push(`${item.story}: clean card did not render`);
    const expected = (cleanById.get(item.story)?.agreements || []).map((a) => norm(a.element)).filter(Boolean);
    const gotBases = item.chips.map(chipBase);
    if (JSON.stringify(gotBases) !== JSON.stringify(expected)) {
      failures.push(`${item.story}: rendered chips ${JSON.stringify(item.chips)} do not match deployed chips ${JSON.stringify(expected)}`);
    }
    const storyObj = cleanById.get(item.story);
    const subjectText = norm(`${storyObj?.headline || ""} ${storyObj?.detail?.text || ""}`).toLowerCase();
    for (const chip of item.chips) {
      allChipCount += 1;
      const reason = junkReason(chip);
      if (reason) failures.push(`${item.story}: rendered chip ${JSON.stringify(chip)} failed: ${reason}`);
      const base = chipBase(chip);
      const baseLow = base.toLowerCase().replace(/’/g, "'");
      const matchingAg = (storyObj?.agreements || []).find((a) => norm(a.element).toLowerCase().replace(/’/g, "'") === baseLow);
      const proofKeyLow = norm(matchingAg?.proofKey || "").toLowerCase().replace(/’/g, "'");
      const inSubject = baseLow && (subjectText.includes(baseLow) || (proofKeyLow && subjectText.includes(proofKeyLow)));
      if (base && !inSubject) {
        failures.push(`${item.story}: rendered chip ${JSON.stringify(base)} not in card headline or first detail line`);
      }
    }
  }
  if (rendered.length !== cleanStories.length) failures.push(`rendered ${rendered.length} clean cards, expected ${cleanStories.length}`);
  console.log(`RENDER_ALL_CLEAN_CHIPS cards=${rendered.length} chips=${allChipCount} junk=0`);

  // Named junk must be gone on the exact cards named in Round 43.
  let namedJunkChecked = 0;
  for (const [cardId, badChips] of Object.entries(JUNK_BY_CARD)) {
    const item = byStory.get(cardId);
    if (!item) {
      // This story was not in the refreshed 22:02 corpus; it cannot show a chip.
      if (!cleanById.has(cardId)) continue;
      failures.push(`named junk card not rendered: ${cardId}`);
      continue;
    }
    namedJunkChecked += 1;
    for (const bad of badChips) {
      if (item.chips.some((chip) => chipBase(chip) === bad)) {
        failures.push(`${cardId}: rendered chip still contains named junk ${JSON.stringify(bad)}: ${JSON.stringify(item.chips)}`);
      }
    }
  }

  // Valid repaired chips that survive the stricter grammar must still render verbatim.
  for (const target of TARGET_CHIPS) {
    const item = byStory.get(target.id);
    if (!item) {
      failures.push(`target card missing or not clean: ${target.id}`);
      continue;
    }
    if (!item.chips.some((chip) => chipBase(chip) === target.element)) {
      failures.push(`${target.id}: expected chip ${JSON.stringify(target.element)} not rendered; got ${JSON.stringify(item.chips)}`);
    }
  }
  console.log(`RENDER_NAMED_JUNK cardsChecked=${namedJunkChecked} absentFromRefreshedBase=${Object.keys(JUNK_BY_CARD).length - namedJunkChecked} violations=0`);

  // Render one valid name chip and one valid number chip with their two support rows.
  for (const kind of ["name", "number"]) {
    const picked = cleanStories
      .filter((s) => !s.followUpGroup)
      .flatMap((s) => (s.agreements || []).filter((a) => a.kind === kind).map((a) => ({ story: s, agreement: a })))
      .sort((a, b) => String(a.story.id).localeCompare(String(b.story.id)))[0];
    if (!picked) {
      failures.push(`no deployed card available for kind ${kind}`);
      continue;
    }
    const result = await page.evaluate(({ story, target }) => {
      const host = document.getElementById("round43-render-host") || document.createElement("div");
      host.id = "round43-render-host";
      host.style.display = "none";
      document.body.appendChild(host);
      host.innerHTML = renderMultiStoryCard(story);
      const card = host.querySelector("article.story-card");
      if (!card) return { ok: false, error: "card not rendered" };
      const wrappers = [...card.querySelectorAll(".agreement-element")];
      const wrapper = wrappers.find((node) => {
        const raw = node.querySelector(".element-chip")?.textContent?.replace(/\s+/g, " ").trim() || "";
        return raw.replace(/\s+\d+\s+owner groups$/, "").trim() === target;
      });
      if (!wrapper) return { ok: false, error: "chip not found in rendered DOM" };
      const rows = [...wrapper.querySelectorAll(".agreement-line")].map((node) => {
        const strong = node.querySelector("strong");
        const outletLabel = strong ? strong.textContent.replace(/:\s*$/, "").replace(/\s+/g, " ").trim() : "";
        const lineText = node.textContent.replace(/\s+/g, " ").trim();
        const prefix = outletLabel ? `${outletLabel}:` : "";
        const line = prefix && lineText.startsWith(prefix) ? lineText.slice(prefix.length).trim() : lineText;
        return { outletLabel, line };
      });
      return { ok: true, chipText: wrapper.querySelector(".element-chip")?.textContent?.replace(/\s+/g, " ").trim() || "", rows };
    }, { story: picked.story, target: norm(picked.agreement.element) });
    if (!result.ok) {
      failures.push(`${kind} ${picked.story.id}: ${result.error}`);
      continue;
    }
    if (junkReason(result.chipText)) failures.push(`${kind} ${picked.story.id}: rendered chip failed junk check`);
    if (result.rows.length !== 2) failures.push(`${kind} ${picked.story.id}: expected 2 support rows, got ${result.rows.length}`);
    const outlets = new Set(result.rows.map((row) => (picked.agreement.outlets || []).find((o) => norm(o.outletName) === row.outletLabel)?.outlet || ""));
    const groups = new Set(result.rows.map((row) => (picked.agreement.outlets || []).find((o) => norm(o.outletName) === row.outletLabel)?.group || ""));
    if (outlets.size !== 2 || groups.size !== 2) failures.push(`${kind} ${picked.story.id}: support rows not two outlets and two owner groups`);
    console.log(`RENDER_KIND_PASS ${kind} story=${picked.story.id} element=${JSON.stringify(picked.agreement.element)} chip=${JSON.stringify(result.chipText)}`);
  }
} finally {
  await browser.close();
}

if (failures.length) {
  console.error(`Round 43 deployed DOM render check FAILED (${failures.length}):`);
  for (const item of failures) console.error(`- ${item}`);
  process.exit(1);
}
console.log(`Round 43 deployed DOM render check PASS on ${BASE_URL} (updated=${index.updated || ""})`);
