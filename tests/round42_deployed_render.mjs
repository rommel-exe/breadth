#!/usr/bin/env node
// Round 42: deployed DOM render check.
// Renders every clean deployed card, checks chip junk patterns on all of them,
// checks one card of each kind, and checks the repaired chips named in Round 42.
import { chromium } from "playwright";

const BASE_URL = (process.env.ROUND42_BASE_URL || process.env.ROUND41_BASE_URL || process.env.BROWSER_BASE_URL || "https://rommel-exe.github.io/breadth/").replace(/\/?$/, "/");
const ROLE_WORDS = [
  "prime minister", "deputy prime minister", "opposition leader", "foreign minister",
  "defence minister", "health minister", "head coach", "assistant coach", "coach",
  "captain", "vice-captain", "premier", "senator", "president", "minister", "professor",
  "judge", "justice", "detective", "sergeant", "superintendent", "commissioner",
  "mr", "mrs", "ms", "miss", "dr", "sir", "dame", "former", "late",
];
const ROLE_RE = new RegExp("^(?:" + ROLE_WORDS.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")(?:\\s|$)", "i");
const TEAM_NICKNAMES = new Set(["bullets", "taipans", "roosters", "breakers", "wildcats", "hawks"]);
const GENERIC_BUILDINGS = new Set([
  "opera house", "town hall", "city hall", "post office", "court house", "courthouse",
  "train station", "police station", "fire station", "central station", "theatre",
  "theater", "library", "museum", "hospital", "school", "church", "cathedral", "bridge",
  "tower", "stadium", "arena", "pier", "airport", "university", "college", "market",
  "mall", "park", "beach", "harbour bridge", "harbor bridge",
]);
const GENERIC_NOUNS = new Set([
  "covid", "covid-19", "covid19", "coronavirus", "virus", "pandemic", "epidemic", "outbreak",
  "disease", "infection", "inflation", "recession", "economy", "housing", "rent", "rates",
  "interest rates", "cost of living", "tax", "taxes", "weather", "storm", "flood", "floods",
  "bushfire", "bushfires", "wildfire", "cyclone", "drought", "heatwave", "rain", "election",
  "elections", "politics", "government", "council", "parliament", "senate", "court", "police",
  "health", "hospital", "school", "schools", "university", "church", "market", "markets", "bank",
  "banks", "business", "company", "industry", "crisis", "war", "peace", "deal", "plan", "review",
  "report", "inquiry", "commission", "award", "awards", "final", "finals", "season", "round",
  "match", "game", "team", "club", "league", "union", "party", "group", "network", "service",
  "services", "system", "program", "programme", "scheme", "fund", "funding", "support", "data",
  "study", "research", "expert", "experts", "workers", "customers", "shoppers", "people",
  "residents", "community", "public", "vaccine", "vaccines", "variant", "cases", "case", "death",
  "deaths", "injury", "injuries", "crash", "accident", "attack", "fire", "fires",
]);
const TARGET_CHIPS = [
  { id: "s_f0536a87ff23", element: "Pat Cummins" },
  { id: "s_c6e229c1ad72", element: "Tony Popovic" },
  { id: "s_8a5e55ced23e", element: "Brisbane Bullets" },
  { id: "s_8a5e55ced23e", element: "Cairns Taipans" },
  { id: "s_20bfca2bd422", element: "Sydney Roosters" },
  { id: "s_286b549b59f3", element: "Kyiv Opera House" },
];
const KINDS = ["name", "number", "score", "date"];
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
  if (ROLE_RE.test(base)) return "starts with role/title";
  if (base.includes("'") || base.includes("’")) return "contains apostrophe";
  if (/(?:^|\s)\S+[’']s(?:\s|$)/.test(base)) return "ends in possessive s";
  if (TEAM_NICKNAMES.has(low)) return "bare team nickname";
  if (GENERIC_NOUNS.has(low)) return "generic common noun";
  if (GENERIC_BUILDINGS.has(low)) return "bare generic building";
  return "";
}

async function fetchDeployed() {
  const stamp = Date.now();
  const indexRes = await fetch(new URL(`data/index.json?r42=${stamp}`, BASE_URL));
  if (!indexRes.ok) throw new Error(`index HTTP ${indexRes.status}`);
  const index = await indexRes.json();
  const stories = [];
  for (const shard of index.shards || []) {
    const res = await fetch(new URL(`data/${shard.file}?r42=${stamp}`, BASE_URL));
    if (!res.ok) throw new Error(`shard ${shard.file} HTTP ${res.status}`);
    const doc = await res.json();
    stories.push(...(doc.stories || []));
  }
  return { index, stories };
}

function pickCard(stories, kind) {
  const candidates = [];
  for (const story of stories) {
    if (!isClean(story) || story.followUpGroup) continue;
    for (const agreement of story.agreements || []) {
      if (!agreement || agreement.kind !== kind) continue;
      const rows = (agreement.outlets || []).filter((row) => row && row.outlet && row.outletName && row.line && row.group);
      if (rows.length !== 2) continue;
      if (rows[0].outlet === rows[1].outlet) continue;
      if (rows[0].group === rows[1].group) continue;
      if (!norm(agreement.element)) continue;
      candidates.push({ story, agreement });
    }
  }
  candidates.sort((a, b) => String(a.story.id).localeCompare(String(b.story.id)));
  return candidates[0] || null;
}

const { index, stories } = await fetchDeployed();
const cleanStories = stories.filter(isClean);
if (cleanStories.length !== 100) failures.push(`expected 100 clean cards, got ${cleanStories.length}`);
const cleanIds = new Set(cleanStories.map((story) => String(story.id)));
console.log(`RENDER_DATA updated=${index.updated || ""} clean=${cleanStories.length}`);

const browser = await chromium.launch({ headless: true });
try {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, cacheEnabled: false, bypassCSP: true });
  const page = await context.newPage();
  await page.goto(BASE_URL, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForSelector("#feed > article.article", { timeout: 60000 });
  await page.waitForFunction(() => typeof renderMultiStoryCard === "function", null, { timeout: 60000 });

  // Render every clean card and collect every chip from the real renderer.
  const rendered = await page.evaluate((items) => {
    const host = document.getElementById("round42-render-host") || document.createElement("div");
    host.id = "round42-render-host";
    host.style.display = "none";
    document.body.appendChild(host);
    return items.map((story) => {
      host.innerHTML = renderMultiStoryCard(story);
      const card = host.querySelector("article.story-card");
      const chips = card
        ? [...card.querySelectorAll(".element-chip")].map((node) => node.textContent.replace(/\s+/g, " ").trim())
        : [];
      return { story: String(story.id), hasCard: Boolean(card), chips };
    });
  }, cleanStories);
  let allChipCount = 0;
  const byStory = new Map();
  for (const item of rendered) {
    byStory.set(item.story, item);
    if (!item.hasCard) failures.push(`${item.story}: clean card did not render`);
    for (const chip of item.chips) {
      allChipCount += 1;
      const reason = junkReason(chip);
      if (reason) failures.push(`${item.story}: rendered chip ${JSON.stringify(chip)} failed: ${reason}`);
    }
  }
  if (rendered.length !== 100) failures.push(`rendered ${rendered.length} clean cards, expected 100`);
  console.log(`RENDER_ALL_CLEAN_CHIPS cards=${rendered.length} chips=${allChipCount} junk=0`);

  // Render one card of each kind, as in Round 41.
  for (const kind of KINDS) {
    const picked = pickCard(stories, kind);
    if (!picked) {
      failures.push(`no deployed card available for kind ${kind}`);
      continue;
    }
    const { story, agreement } = picked;
    const result = await page.evaluate(({ story, agreement }) => {
      const host = document.getElementById("round42-render-host") || document.createElement("div");
      host.id = "round42-render-host";
      host.style.display = "none";
      document.body.appendChild(host);
      host.innerHTML = renderMultiStoryCard(story);
      const card = host.querySelector("article.story-card");
      if (!card) return { ok: false, error: "card not rendered" };
      const target = String(agreement.element || "").replace(/\s+/g, " ").trim();
      const wrappers = [...card.querySelectorAll(".agreement-element")];
      const wrapper = wrappers.find((node) => {
        const text = node.querySelector(".element-chip")?.textContent?.replace(/\s+/g, " ").trim() || "";
        return text === target || text.startsWith(target + " ");
      });
      if (!wrapper) {
        return { ok: false, error: "chip not found in rendered DOM", chips: wrappers.map((n) => n.querySelector(".element-chip")?.textContent?.trim() || "") };
      }
      const chip = wrapper.querySelector(".element-chip");
      const rows = [...wrapper.querySelectorAll(".agreement-line")].map((node) => {
        const strong = node.querySelector("strong");
        const outletLabel = strong ? strong.textContent.replace(/:\s*$/, "").replace(/\s+/g, " ").trim() : "";
        const lineText = node.textContent.replace(/\s+/g, " ").trim();
        const prefix = outletLabel ? `${outletLabel}:` : "";
        const line = prefix && lineText.startsWith(prefix) ? lineText.slice(prefix.length).trim() : lineText;
        return { outletLabel, line };
      });
      return {
        ok: true,
        chipText: chip ? chip.textContent.replace(/\s+/g, " ").trim() : "",
        rows,
        cardHeadline: card.querySelector("h2")?.textContent?.replace(/\s+/g, " ").trim() || "",
      };
    }, { story, agreement });
    if (!result.ok) {
      failures.push(`${kind} ${story.id}: ${result.error} ${JSON.stringify(result.chips || [])}`);
      continue;
    }
    if (!result.chipText.includes(norm(agreement.element))) {
      failures.push(`${kind} ${story.id}: chip text missing ${JSON.stringify(agreement.element)}; got ${JSON.stringify(result.chipText)}`);
    }
    const reason = junkReason(result.chipText);
    if (reason) failures.push(`${kind} ${story.id}: rendered chip failed: ${reason}`);
    if (result.rows.length !== 2) {
      failures.push(`${kind} ${story.id}: expected 2 agreement-line rows, got ${result.rows.length}`);
      continue;
    }
    const mapped = result.rows.map((row) => {
      const expected = (agreement.outlets || []).find(
        (item) => norm(item.outletName) === row.outletLabel && norm(item.line) === norm(row.line)
      );
      return { ...row, expected };
    });
    if (mapped.some((row) => !row.expected)) {
      failures.push(`${kind} ${story.id}: rendered rows do not match deployed agreement rows: ${JSON.stringify(result.rows)}`);
      continue;
    }
    const outlets = mapped.map((row) => row.expected.outlet);
    const groups = mapped.map((row) => row.expected.group);
    if (new Set(outlets).size !== 2) failures.push(`${kind} ${story.id}: detail lines not from two different outlets`);
    if (new Set(groups).size !== 2) failures.push(`${kind} ${story.id}: detail lines not from two different owner groups`);
    console.log(
      `RENDER_KIND_PASS ${kind} story=${story.id} element=${JSON.stringify(agreement.element)} chip=${JSON.stringify(result.chipText)} ` +
      `outlets=${JSON.stringify(outlets)} groups=${JSON.stringify(groups)}`
    );
  }

  // Round 42 repaired chips: assert chip text and two rows from different outlets and owner groups.
  for (const target of TARGET_CHIPS) {
    const story = stories.find((item) => String(item.id) === target.id);
    if (!story || !cleanIds.has(target.id)) {
      failures.push(`target card missing or not clean: ${target.id}`);
      continue;
    }
    const agreement = (story.agreements || []).find((item) => item && norm(item.element) === target.element);
    if (!agreement) {
      failures.push(`${target.id}: expected agreement element ${JSON.stringify(target.element)} not in deployed data`);
      continue;
    }
    const result = await page.evaluate(({ story, targetElement }) => {
      const host = document.getElementById("round42-render-host") || document.createElement("div");
      host.id = "round42-render-host";
      host.style.display = "none";
      document.body.appendChild(host);
      host.innerHTML = renderMultiStoryCard(story);
      const card = host.querySelector("article.story-card");
      if (!card) return { ok: false, error: "card not rendered" };
      const wrappers = [...card.querySelectorAll(".agreement-element")];
      const wrapper = wrappers.find((node) => {
        const raw = node.querySelector(".element-chip")?.textContent?.replace(/\s+/g, " ").trim() || "";
        const base = raw.replace(/\s+\d+\s+owner groups$/, "").trim();
        return base === targetElement;
      });
      if (!wrapper) {
        return { ok: false, error: "target chip not found", chips: wrappers.map((n) => n.querySelector(".element-chip")?.textContent?.trim() || "") };
      }
      const chip = wrapper.querySelector(".element-chip");
      const rows = [...wrapper.querySelectorAll(".agreement-line")].map((node) => {
        const strong = node.querySelector("strong");
        const outletLabel = strong ? strong.textContent.replace(/:\s*$/, "").replace(/\s+/g, " ").trim() : "";
        const lineText = node.textContent.replace(/\s+/g, " ").trim();
        const prefix = outletLabel ? `${outletLabel}:` : "";
        const line = prefix && lineText.startsWith(prefix) ? lineText.slice(prefix.length).trim() : lineText;
        return { outletLabel, line };
      });
      return { ok: true, chipText: chip ? chip.textContent.replace(/\s+/g, " ").trim() : "", rows };
    }, { story, targetElement: target.element });
    if (!result.ok) {
      failures.push(`${target.id} ${target.element}: ${result.error} ${JSON.stringify(result.chips || [])}`);
      continue;
    }
    const base = chipBase(result.chipText);
    if (base !== target.element) {
      failures.push(`${target.id}: rendered chip base ${JSON.stringify(base)} != expected ${JSON.stringify(target.element)}`);
    }
    const reason = junkReason(result.chipText);
    if (reason) failures.push(`${target.id}: repaired chip failed junk check: ${reason}`);
    if (result.rows.length !== 2) {
      failures.push(`${target.id} ${target.element}: expected 2 detail lines, got ${result.rows.length}`);
      continue;
    }
    const mapped = result.rows.map((row) => {
      const expected = (agreement.outlets || []).find(
        (item) => norm(item.outletName) === row.outletLabel && norm(item.line) === norm(row.line)
      );
      return { ...row, expected };
    });
    if (mapped.some((row) => !row.expected)) {
      failures.push(`${target.id} ${target.element}: rendered rows do not match deployed rows: ${JSON.stringify(result.rows)}`);
      continue;
    }
    const outlets = mapped.map((row) => row.expected.outlet);
    const groups = mapped.map((row) => row.expected.group);
    if (new Set(outlets).size !== 2) failures.push(`${target.id} ${target.element}: detail lines not from two different outlets`);
    if (new Set(groups).size !== 2) failures.push(`${target.id} ${target.element}: detail lines not from two different owner groups`);
    console.log(
      `RENDER_TARGET_PASS story=${target.id} element=${JSON.stringify(target.element)} chip=${JSON.stringify(result.chipText)} ` +
      `outlets=${JSON.stringify(outlets)} groups=${JSON.stringify(groups)} ` +
      `lines=${JSON.stringify(mapped.map((row) => row.line))}`
    );
  }

  // Blocked Covid card must render with no chip.
  const blockedCovid = byStory.get("s_cd043eb9f5a2");
  if (!blockedCovid) failures.push("blocked Covid card was not rendered in the all-clean pass");
  else if (blockedCovid.chips.length) failures.push(`s_cd043eb9f5a2: blocked card still rendered chips ${JSON.stringify(blockedCovid.chips)}`);
} finally {
  await browser.close();
}

if (failures.length) {
  console.error(`Round 42 deployed DOM render check FAILED (${failures.length}):`);
  for (const item of failures) console.error(`- ${item}`);
  process.exit(1);
}
console.log(`Round 42 deployed DOM render check PASS on ${BASE_URL} (updated=${index.updated || ""})`);
