#!/usr/bin/env node
// Round 41: render one deployed card of each agreement kind in a headless
// browser and assert the chip plus two detail lines from different outlets
// and different owner groups. Uses the deployed page's own card renderer with
// the deployed story data fetched from the live site.
import { chromium } from "playwright";

const BASE_URL = (process.env.ROUND41_BASE_URL || process.env.BROWSER_BASE_URL || "https://rommel-exe.github.io/breadth/").replace(/\/?$/, "/");
const KINDS = ["name", "number", "score", "date"];
const failures = [];

function norm(text) {
  return String(text || "").replace(/\s+/g, " ").trim();
}

function isClean(story) {
  return Number(story.outletCount || 0) > 1 && !story.sameOwnerCopy && !story.syndicated && !story.nonNews;
}

async function fetchDeployed() {
  const stamp = Date.now();
  const indexRes = await fetch(new URL(`data/index.json?r41=${stamp}`, BASE_URL));
  if (!indexRes.ok) throw new Error(`index HTTP ${indexRes.status}`);
  const index = await indexRes.json();
  const stories = [];
  for (const shard of index.shards || []) {
    const res = await fetch(new URL(`data/${shard.file}?r41=${stamp}`, BASE_URL));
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
const picks = {};
for (const kind of KINDS) {
  const picked = pickCard(stories, kind);
  if (!picked) {
    failures.push(`no deployed card available for kind ${kind}`);
    continue;
  }
  picks[kind] = picked;
  console.log(`RENDER_PICK ${kind} story=${picked.story.id} element=${JSON.stringify(picked.agreement.element)} headline=${JSON.stringify(picked.story.headline)}`);
}

const browser = await chromium.launch({ headless: true });
try {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, cacheEnabled: false, bypassCSP: true });
  const page = await context.newPage();
  await page.goto(BASE_URL, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForSelector("#feed > article.article", { timeout: 60000 });
  await page.waitForFunction(() => typeof renderMultiStoryCard === "function", null, { timeout: 60000 });

  for (const kind of KINDS) {
    const picked = picks[kind];
    if (!picked) continue;
    const story = picked.story;
    const agreement = picked.agreement;
    const result = await page.evaluate(
      ({ story, agreement }) => {
        const host = document.getElementById("round41-render-host") || document.createElement("div");
        host.id = "round41-render-host";
        document.body.appendChild(host);
        host.innerHTML = renderMultiStoryCard(story);
        const card = host.querySelector("article.story-card");
        if (!card) return { ok: false, error: "card not rendered" };
        const wrappers = [...card.querySelectorAll(".agreement-element")];
        const targetElement = String(agreement.element || "").replace(/\s+/g, " ").trim();
        const wrapper = wrappers.find((node) => {
          const chip = node.querySelector(".element-chip");
          const text = chip ? chip.textContent.replace(/\s+/g, " ").trim() : "";
          return text === targetElement || text.startsWith(targetElement + " ");
        });
        if (!wrapper) {
          return {
            ok: false,
            error: "chip not found in rendered DOM",
            chips: wrappers.map((node) => node.querySelector(".element-chip")?.textContent?.replace(/\s+/g, " ").trim() || ""),
          };
        }
        const chip = wrapper.querySelector(".element-chip");
        const chipText = chip ? chip.textContent.replace(/\s+/g, " ").trim() : "";
        const lineNodes = [...wrapper.querySelectorAll(".agreement-line")];
        const rows = lineNodes.map((node) => {
          const strong = node.querySelector("strong");
          const outletLabel = strong ? strong.textContent.replace(/:\s*$/, "").replace(/\s+/g, " ").trim() : "";
          const lineText = node.textContent.replace(/\s+/g, " ").trim();
          const prefix = outletLabel ? `${outletLabel}:` : "";
          const line = prefix && lineText.startsWith(prefix) ? lineText.slice(prefix.length).trim() : lineText;
          return { outletLabel, line };
        });
        return { ok: true, chipText, rows, cardHeadline: card.querySelector("h2")?.textContent?.replace(/\s+/g, " ").trim() || "" };
      },
      { story, agreement }
    );
    if (!result.ok) {
      failures.push(`${kind} ${story.id}: ${result.error} ${JSON.stringify(result.chips || [])}`);
      continue;
    }
    if (!result.chipText.includes(norm(agreement.element))) {
      failures.push(`${kind} ${story.id}: chip text missing ${JSON.stringify(agreement.element)}; got ${JSON.stringify(result.chipText)}`);
    }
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
    if (new Set(outlets).size !== 2) {
      failures.push(`${kind} ${story.id}: rendered detail lines are not from two different outlets: ${JSON.stringify(outlets)}`);
    }
    if (new Set(groups).size !== 2) {
      failures.push(`${kind} ${story.id}: rendered detail lines are not from two different owner groups: ${JSON.stringify(groups)}`);
    }
    console.log(
      `RENDER_PASS ${kind} story=${story.id} element=${JSON.stringify(agreement.element)} chip=${JSON.stringify(result.chipText)} ` +
      `outlets=${JSON.stringify(mapped.map((r) => r.expected.outlet))} groups=${JSON.stringify(groups)} ` +
      `lines=${JSON.stringify(mapped.map((r) => r.line))}`
    );
  }
} finally {
  await browser.close();
}

if (failures.length) {
  console.error(`Round 41 deployed DOM render check FAILED (${failures.length}):`);
  for (const item of failures) console.error(`- ${item}`);
  process.exit(1);
}
console.log(`Round 41 deployed DOM render check PASS on ${BASE_URL} (updated=${index.updated || ""})`);
