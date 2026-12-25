const state = {
  articles: [],
  outlets: new Map(),
  outlet: "all",
  label: "all",
  query: "",
  visible: 60,
  health: null,
};

const $ = (id) => document.getElementById(id);

// All times on the site use one fixed formatter in Australia/Melbourne time.
// The zone label is AEDT during daylight saving (UTC+11) and AEST otherwise
// (UTC+10). It is derived from the offset so every browser shows the same text.
const MELBOURNE_FORMAT = new Intl.DateTimeFormat("en-AU", {
  day: "numeric",
  month: "short",
  hour: "numeric",
  minute: "2-digit",
  hour12: true,
  timeZone: "Australia/Melbourne",
});

const MELBOURNE_OFFSET_FORMAT = new Intl.DateTimeFormat("en-AU", {
  timeZone: "Australia/Melbourne",
  timeZoneName: "longOffset",
});

const STATUS_RANK = { down: 3, degraded: 2, stale: 1, ok: 0 };
const FEED_CAP = 480;
const MIN_PER_OUTLET = 15;
// The site shows every saved story. The fair 480 selector is an emergency
// guard only; the 1 MB data guard keeps normal feeds well below this limit.
const WORST_CASE_STORY_LIMIT = 5000;

function melbourneZoneLabel(date) {
  let offset = "";
  try {
    const part = MELBOURNE_OFFSET_FORMAT.formatToParts(date).find((item) => item.type === "timeZoneName");
    offset = part ? part.value : "";
  } catch (error) {
    offset = "";
  }
  if (offset.includes("GMT+11")) return "AEDT";
  if (offset.includes("GMT+10")) return "AEST";
  const shortPart = new Intl.DateTimeFormat("en-AU", { timeZone: "Australia/Melbourne", timeZoneName: "short" })
    .formatToParts(date)
    .find((item) => item.type === "timeZoneName");
  return shortPart && shortPart.value.includes("AEDT") ? "AEDT" : "AEST";
}

function formatTime(iso) {
  if (!iso) return "Time unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Time unknown";
  return `${MELBOURNE_FORMAT.format(date)} ${melbourneZoneLabel(date)}`.replace(/\s+/g, " ");
}

function statusRank(status) {
  return STATUS_RANK[status] ?? 0;
}

function labelClass(label) {
  if (label === "Leans left" || label === "Left") return "left";
  if (label === "Leans right" || label === "Right") return "right";
  if (label === "Split") return "split";
  if (label === "Centre") return "centre";
  return "other";
}

function outletInfo(id) {
  return state.outlets.get(id) || { name: id, label: "Unrated", whyLabel: "" };
}

function healthSummary(health) {
  if (!health || !Array.isArray(health.outlets) || !health.outlets.length) return null;
  const outlets = health.outlets;
  const flagged = outlets.filter((outlet) => outlet.status !== "ok");
  const noNewCount = outlets.filter((outlet) => outlet.noNew24h).length;
  const rejected = Number(health.rejected || 0) || outlets.reduce((sum, outlet) => sum + (Number(outlet.rejected) || 0), 0);
  return {
    outlets,
    flagged,
    total: outlets.length,
    returnedStories: outlets.length - flagged.length,
    noNewCount,
    rejected,
  };
}

function renderStats(data) {
  const outletCount = new Set(state.articles.map((a) => a.outlet)).size;
  const summary = healthSummary(state.health);
  const healthyValue = summary ? `${summary.returnedStories}/${summary.total}` : "–";
  $("stats").innerHTML = `
    <div class="stat"><strong>${state.articles.length}</strong><span>Articles</span></div>
    <div class="stat"><strong>${outletCount}</strong><span>Outlets</span></div>
    <div class="stat"><strong>${healthyValue}</strong><span>Outlets returned stories</span></div>
  `;
  const updated = data.updated ? formatTime(data.updated) : "not yet";
  $("headerMeta").textContent = `Last updated ${updated}`;
  renderHealth(data);
}

function outletReason(outlet) {
  if (outlet.issues && outlet.issues.length) return outlet.issues[0];
  if (outlet.noNew24h) return "No new stories in the last 24 hours";
  return outlet.status || "flagged";
}

function renderHealth(data) {
  const note = $("feedStatus");
  if (!note) return;
  const updated = data.updated ? formatTime(data.updated) : "not yet";
  const summary = healthSummary(state.health);
  if (!summary) {
    note.className = "status-note warn";
    note.textContent = `Last updated ${updated} · Feed status: unavailable · health data could not be loaded`;
    return;
  }
  const { outlets, flagged, returnedStories, total, noNewCount, rejected } = summary;
  // Worst status decides the overall state: any down is FAIL, anything else
  // flagged (including an outlet with no new stories in 24h) or rejected
  // articles is WARN. Stale stays flagged, so it is not counted as an outlet
  // that returned stories. The stats card uses the same summary helper, so
  // the card label and this note cannot give different numbers.
  const overall = outlets.some((outlet) => outlet.status === "down") ? "fail" : flagged.length || rejected ? "warn" : "ok";
  const overallWord = { fail: "FAIL", warn: "WARN", ok: "OK" }[overall];
  const noNewText = `${noNewCount} outlet${noNewCount === 1 ? "" : "s"} with no new stories in 24h`;
  const rejectedText = rejected
    ? ` · ${rejected} article${rejected === 1 ? "" : "s"} rejected by data checks`
    : "";
  let text = `Last updated ${updated} · Feed status: ${overallWord} · ${returnedStories} of ${total} outlets returned stories · ${noNewText}${rejectedText}`;
  if (flagged.length) {
    const sorted = [...flagged].sort((a, b) => statusRank(b.status) - statusRank(a.status));
    const details = sorted
      .slice(0, 3)
      .map((outlet) => `${outlet.name} (${outlet.status || "flagged"}): ${outletReason(outlet)}`);
    text += ` · Flagged: ${details.join("; ")}${sorted.length > 3 ? `; +${sorted.length - 3} more` : ""}`;
  }
  note.className = `status-note ${overall}`;
  note.textContent = text;
}

function renderChips() {
  const outletCounts = new Map();
  for (const article of state.articles) {
    outletCounts.set(article.outlet, (outletCounts.get(article.outlet) || 0) + 1);
  }

  const outletButtons = [`<button class="chip ${state.outlet === "all" ? "active" : ""}" data-outlet="all">All outlets <span class="count">${state.articles.length}</span></button>`];
  const outletOrder = [...state.outlets.keys()];
  for (const id of outletOrder) {
    const info = outletInfo(id);
    outletButtons.push(`<button class="chip ${state.outlet === id ? "active" : ""}" data-outlet="${escapeHtml(id)}">${escapeHtml(info.name)} <span class="count">${outletCounts.get(id) || 0}</span></button>`);
  }
  $("outletChips").innerHTML = outletButtons.join("");

  const labelCounts = new Map();
  for (const article of state.articles) {
    if (state.outlet !== "all" && article.outlet !== state.outlet) continue;
    const label = outletInfo(article.outlet).label || "Unrated";
    labelCounts.set(label, (labelCounts.get(label) || 0) + 1);
  }
  if (state.label !== "all" && !labelCounts.has(state.label)) {
    state.label = "all";
  }
  const labelOrder = ["Leans left", "Split", "Leans right", "Centre", "Unrated"];
  const labelButtons = [`<button class="chip ${state.label === "all" ? "active" : ""}" data-label="all">All labels</button>`];
  for (const label of labelOrder) {
    if (!labelCounts.has(label)) continue;
    labelButtons.push(`<button class="chip ${state.label === label ? "active" : ""}" data-label="${escapeHtml(label)}">${escapeHtml(label)} <span class="count">${labelCounts.get(label)}</span></button>`);
  }
  $("labelChips").innerHTML = labelButtons.join("");

  document.querySelectorAll("[data-outlet]").forEach((button) => {
    button.addEventListener("click", () => {
      state.outlet = button.dataset.outlet;
      state.visible = 60;
      renderChips();
      renderFeed();
    });
  });
  document.querySelectorAll("[data-label]").forEach((button) => {
    button.addEventListener("click", () => {
      state.label = button.dataset.label;
      state.visible = 60;
      renderChips();
      renderFeed();
    });
  });
}

function filteredArticles() {
  const query = state.query.trim().toLowerCase();
  return state.articles.filter((article) => {
    if (state.outlet !== "all" && article.outlet !== state.outlet) return false;
    const info = outletInfo(article.outlet);
    const label = info.label || "Unrated";
    if (state.label !== "all" && label !== state.label) return false;
    if (!query) return true;
    return `${article.title} ${article.summary || ""} ${info.name}`.toLowerCase().includes(query);
  });
}

function cappedStories(list) {
  // Worst-case fair selector: keep each outlet's newest stories before the
  // global trim so a large outlet cannot fill the whole feed.
  if (list.length <= FEED_CAP) return list.slice();
  const keep = new Set();
  const perOutlet = new Map();
  for (let index = 0; index < list.length; index += 1) {
    const outlet = list[index].outlet;
    const count = perOutlet.get(outlet) || 0;
    if (count < MIN_PER_OUTLET) {
      keep.add(index);
      perOutlet.set(outlet, count + 1);
    }
  }
  for (let index = 0; index < list.length && keep.size < FEED_CAP; index += 1) {
    keep.add(index);
  }
  return list.filter((_, index) => keep.has(index));
}

function renderFeed() {
  const matches = filteredArticles();
  const list = matches.length > WORST_CASE_STORY_LIMIT ? cappedStories(matches) : matches;
  $("resultCount").textContent = `${list.length} shown`;
  if (!list.length) {
    $("feed").innerHTML = `<p class="empty">No articles match these filters.</p>`;
    return;
  }
  const shown = list.slice(0, state.visible);
  let html = shown.map((article, index) => {
    const info = outletInfo(article.outlet);
    const label = info.label || "Unrated";
    const summary = (article.summary || "").trim();
    const noteId = `why-note-${index}`;
    const cardClass = summary ? "article" : "article title-only";
    const section = (article.section || "").trim() || "Section not stated";
    const href = safeHttpsUrl(article.link);
    const titleHtml = escapeHtml(article.title);
    const titleMarkup = href
      ? `<a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">${titleHtml}</a>`
      : `<span class="plain-title">${titleHtml}</span>`;
    return `
      <article class="${cardClass}">
        <div class="article-top">
          <span class="outlet">${escapeHtml(info.name)}</span>
          <span class="badge ${labelClass(label)}">${escapeHtml(label)}</span>
          <span class="section">${escapeHtml(section)}</span>
          <span class="time">${formatTime(article.published)}</span>
          <button type="button" class="why-link" data-why="${escapeHtml(article.outlet)}" aria-expanded="false" aria-controls="${noteId}" aria-label="Why ${escapeHtml(info.name)} has the label ${escapeHtml(label)}">Why this label</button>
        </div>
        <p class="why-note" id="${noteId}" hidden></p>
        <h2 dir="auto">${titleMarkup}</h2>
        ${summary ? `<p dir="auto">${escapeHtml(summary)}</p>` : ""}
      </article>
    `;
  }).join("");
  if (list.length > state.visible) {
    html += `<button class="load-more" id="loadMore">Show more articles (${list.length - state.visible} left)</button>`;
  }
  $("feed").innerHTML = html;
  document.querySelectorAll(".why-link").forEach((button) => {
    button.addEventListener("click", () => {
      const card = button.closest(".article");
      const note = card ? card.querySelector(".why-note") : null;
      if (!note) return;
      if (!note.hidden) {
        note.hidden = true;
        note.textContent = "";
        button.setAttribute("aria-expanded", "false");
        return;
      }
      const info = outletInfo(button.dataset.why);
      note.textContent = `Why ${info.name} has the label ${info.label || "Unrated"}: ${info.whyLabel || "No note is available yet."}`;
      note.hidden = false;
      button.setAttribute("aria-expanded", "true");
    });
  });
  const loadMore = $("loadMore");
  if (loadMore) {
    loadMore.addEventListener("click", () => {
      state.visible += 60;
      renderFeed();
    });
  }
}

function renderOutletGuide() {
  const wrap = $("outletGuide");
  if (!wrap) return;
  const cards = [];
  for (const [id, info] of state.outlets) {
    const label = info.label || "Unrated";
    cards.push(`
      <article class="outlet-card" id="outlet-${escapeHtml(id)}">
        <div class="outlet-card-head">
          <h3>${escapeHtml(info.name)}</h3>
          <span class="badge ${labelClass(label)}">${escapeHtml(label)}</span>
        </div>
        <p class="outlet-owner">${escapeHtml(info.owner || info.group || "")}</p>
        <p class="outlet-why"><strong>Why this label:</strong> ${escapeHtml(info.whyLabel || "No note is available yet.")}</p>
      </article>
    `);
  }
  wrap.innerHTML = cards.join("");
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function safeHttpsUrl(value) {
  const text = String(value ?? "").trim();
  return /^https:\/\//i.test(text) ? text : "";
}

// Cache-bust every data request and bypass the browser cache, so readers get
// the newest files after a collector run.
let dataRequestSeq = 0;
function dataUrl(name) {
  dataRequestSeq += 1;
  return `data/${name}?v=${Date.now()}-${dataRequestSeq}`;
}

async function init() {
  try {
    const fetchOptions = { cache: "no-store" };
    const [articlesResponse, outletsResponse, healthResponse] = await Promise.all([
      fetch(dataUrl("articles.json"), fetchOptions),
      fetch(dataUrl("outlets.json"), fetchOptions),
      fetch(dataUrl("health.json"), fetchOptions).catch(() => null),
    ]);
    if (!articlesResponse.ok) throw new Error(`article data HTTP ${articlesResponse.status}`);
    const data = await articlesResponse.json();
    const outletsData = outletsResponse.ok ? await outletsResponse.json() : { outlets: [] };
    let healthData = null;
    if (healthResponse && healthResponse.ok) {
      try {
        healthData = await healthResponse.json();
      } catch (error) {
        healthData = null;
      }
    }
    state.health = healthData;

    for (const outlet of outletsData.outlets || []) {
      state.outlets.set(outlet.id, {
        name: outlet.name,
        label: outlet.label || outlet.expected?.label || "Unrated",
        group: outlet.group,
        owner: outlet.owner,
        whyLabel: outlet.whyLabel || "",
        confidence: outlet.confidence || "",
      });
    }
    for (const article of data.articles || []) {
      if (!state.outlets.has(article.outlet)) {
        state.outlets.set(article.outlet, { name: article.outletName || article.outlet, label: "Unrated", whyLabel: "" });
      }
    }
    state.articles = data.articles || [];
    renderStats(data);
    renderChips();
    renderFeed();
    renderOutletGuide();
    $("search").addEventListener("input", (event) => {
      state.query = event.target.value;
      state.visible = 60;
      renderFeed();
    });
  } catch (error) {
    $("feed").innerHTML = `<p class="empty">The article data could not load. The data file may be missing or broken. Try again later.</p>`;
    $("headerMeta").textContent = "Feed unavailable";
    const note = $("feedStatus");
    if (note) {
      note.className = "status-note fail";
      note.textContent = "Feed status unavailable: the article data could not load.";
    }
  }
}

init();
