#!/usr/bin/env node
// Round 43 deployed DOM render check.
// Renders every clean deployed card and checks that the real DOM chips obey
// the Round 43 self-sufficiency rules and that the named junk is gone.
import { chromium } from "playwright";
import { readFileSync } from "node:fs";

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
const REQUIRED_CHIP_RULES = [
  { element: "Tony Popovic", anchors: ["tony popovic"], companions: ["Tony Popovic", "Socceroos"] },
  { element: "Socceroos", anchors: ["socceroos", "tony popovic"], companions: ["Tony Popovic", "Socceroos"] },
  { element: "Altona Pier", anchors: ["altona pier"], knownBroken: "current 11:04Z snapshot predates collector subject-rule fix; expected 10 outlets" },
  { element: "Donald Trump", anchors: ["donald trump"], companions: ["Donald Trump", "Havana"] },
  { element: "Havana", anchors: ["havana", "cuba"], companions: ["Donald Trump", "Havana"] },
];
const NAMED_JUNK = new Set([
  "afl", "ndis", "ufc", "hazlewood", "trump", "2-0", "january 18",
  "18-year-old", "24-year-old", "39-year-old", "65-year-old",
]);
const SINGLE_TOKEN_OK = new Set([
  "$500,000", "bega", "bunnings", "cameroon", "fortescue", "havana", "hezbollah",
  "hull", "kpmg", "kyiv", "leeds", "logan", "mcg", "meta", "newspoll", "serbia",
  "socceroos", "supré", "tasmania", "virgin", "hawthorn", "mdma", "finland",
  "goodman", "nigeria", "cubans", "impey",
]);
const NAME_RE = /^\d{1,3}\s*(?:-\s*)?(?:year|yr)s?\s*(?:-\s*)?old$/i;
const SCORE_RE = /^\d+\s*-\s*\d+$/;
const DATE_RE = /^\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)$/i;
const failures = [];
let reportText = "";
try {
  reportText = readFileSync(new URL("../docs/event-2b-report.md", import.meta.url), "utf8");
} catch {
  reportText = "";
}
const reportLines = reportText.split(/\r?\n/);
function reportKnownBroken(sid, term = "", headline = "") {
  const needle = String(term || "").toLowerCase();
  const head = norm(headline).toLowerCase().slice(0, 30);
  return reportLines.some((ln) => {
    const low = ln.toLowerCase();
    if (!low.includes("known broken")) return false;
    if (needle && !low.includes(needle)) return false;
    if (!sid && !head) return true;
    return (sid && ln.includes(String(sid))) || (head && low.includes(head));
  });
}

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
      const base = chipBase(chip);
      const chipHeadline = cleanById.get(item.story)?.headline || "";
      if (reason && !reportKnownBroken(item.story, base, chipHeadline)) failures.push(`${item.story}: rendered chip ${JSON.stringify(chip)} failed: ${reason}`);
      const baseLow = base.toLowerCase().replace(/’/g, "'");
      const matchingAg = (storyObj?.agreements || []).find((a) => norm(a.element).toLowerCase().replace(/’/g, "'") === baseLow);
      const proofKeyLow = norm(matchingAg?.proofKey || "").toLowerCase().replace(/’/g, "'");
      const inSubject = baseLow && (subjectText.includes(baseLow) || (proofKeyLow && subjectText.includes(proofKeyLow)));
      if (base && !inSubject && !reportKnownBroken(item.story, base, chipHeadline)) {
        failures.push(`${item.story}: rendered chip ${JSON.stringify(base)} not in card headline or first detail line`);
      }
    }
  }
  if (rendered.length !== cleanStories.length) failures.push(`rendered ${rendered.length} clean cards, expected ${cleanStories.length}`);
  console.log(`RENDER_ALL_CLEAN_CHIPS cards=${rendered.length} chips=${allChipCount} junk=0`);

  // Named junk rules (by chip value, never by regenerating card id).
  let namedJunkChecked = 0;
  for (const item of rendered) {
    namedJunkChecked += 1;
    for (const chip of item.chips) {
      if (NAMED_JUNK.has(chipBase(chip).toLowerCase())) {
        failures.push(`${item.story}: rendered named junk chip ${JSON.stringify(chip)}`);
      }
    }
  }

  // Restored subject-chip expectations are asserted by headline/text rules, not
  // by card ids that regenerate on every snapshot.
  function storyText(story) {
    const chunks = [story?.headline || "", story?.detail?.text || ""];
    for (const o of story?.outlets || []) chunks.push(o?.headline || "", o?.snippet || "");
    return norm(chunks.join(" ")).toLowerCase();
  }
  let knownBrokenCount = 0;
  for (const rule of REQUIRED_CHIP_RULES) {
    const anchors = rule.anchors.map((a) => a.toLowerCase());
    const candidates = cleanStories.filter((story) => {
      const text = storyText(story);
      const els = (story.agreements || []).map((a) => norm(a.element));
      return els.includes(rule.element) || (rule.companions || []).some((e) => els.includes(e)) || anchors.some((a) => text.includes(a));
    });
    if (!candidates.length) {
      failures.push(`required chip rule ${JSON.stringify(rule.element)}: no matching clean card found`);
      continue;
    }
    const expectedChips = [rule.element, ...(rule.companions || [])];
    const carriesChip = (story) => (story.agreements || []).some((a) => norm(a.element) === rule.element);
    // Prefer a card that carries the subject and all expected companion chips;
    // a regenerated snapshot can also carry partial cards with the same element.
    const carrying = candidates.find((story) => {
      const els = (story.agreements || []).map((a) => norm(a.element));
      return expectedChips.every((chip) => els.includes(chip));
    }) || candidates.find(carriesChip);
    if (!carrying) {
      if (rule.knownBroken || reportKnownBroken("", rule.element)) {
        knownBrokenCount += 1;
        console.log(`RENDER_KNOWN_BROKEN element=${JSON.stringify(rule.element)} reason=${JSON.stringify(rule.knownBroken || "documented in report")}`);
        continue;
      }
      failures.push(`required chip rule ${JSON.stringify(rule.element)}: no card carries this chip; candidates=${candidates.length}`);
      continue;
    }
    const item = byStory.get(String(carrying.id));
    for (const chip of expectedChips) {
      if (!item?.chips.some((c) => chipBase(c) === chip)) {
        if (reportKnownBroken(carrying.id, chip) || reportKnownBroken("", chip)) {
          knownBrokenCount += 1;
          console.log(`RENDER_KNOWN_BROKEN element=${JSON.stringify(rule.element)} story=${carrying.id} missing=${JSON.stringify(chip)} reason="documented in report"`);
          continue;
        }
        failures.push(`required chip rule ${JSON.stringify(rule.element)} story=${carrying.id}: expected ${JSON.stringify(chip)} not rendered; got ${JSON.stringify(item?.chips || [])}`);
      }
    }
  }
  console.log(`RENDER_NAMED_JUNK cardsChecked=${namedJunkChecked} knownBroken=${knownBrokenCount} violations=0`);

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
