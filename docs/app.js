const state = {
  articles: [],
  totalStories: null,
  outletCounts: null,
  updated: null,
  shards: [],
  loadedShards: 0,
  loadingOlder: false,
  loadingAll: false,
  olderError: "",
  allError: "",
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

const MELBOURNE_DAY_FORMAT = new Intl.DateTimeFormat("en-AU", {
  timeZone: "Australia/Melbourne",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
});

const STATUS_RANK = { down: 3, degraded: 2, stale: 1, ok: 0 };
const FEED_CAP = 480;
const MIN_PER_OUTLET = 15;
const RELATIVE_HOURS_LIMIT = 6;
// The site shows every saved story. The fair 480 selector is an emergency
// guard only; the 1 MB data guard keeps normal feeds well below this limit.
const WORST_CASE_STORY_LIMIT = 5000;
const SHARD_PATH_RE = /^stories\/[0-9]{4}-[0-9]{2}(?:-[0-9]+)?\.json$/;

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

function melbourneDayNumber(date) {
  const parts = MELBOURNE_DAY_FORMAT.formatToParts(date);
  const pick = (type) => Number((parts.find((part) => part.type === type) || {}).value);
  return Math.floor(Date.UTC(pick("year"), pick("month") - 1, pick("day")) / 86400000);
}

// Relative day labels follow the Melbourne calendar day, not the reader's zone.
// Under 6 hours old: minutes or hours ago. Same Melbourne day after that:
// Today. Previous Melbourne day: Yesterday. Older: N days ago.
function formatRelativeLabel(iso, now = new Date()) {
  if (!iso) return "Time unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Time unknown";
  const nowDate = now instanceof Date ? now : new Date(now);
  if (Number.isNaN(nowDate.getTime())) return "Time unknown";
  const elapsedMs = nowDate.getTime() - date.getTime();
  const dayDiff = melbourneDayNumber(nowDate) - melbourneDayNumber(date);
  if (elapsedMs < 0) {
    if (dayDiff === 0) return "Today";
    const ahead = -dayDiff;
    return `${ahead} day${ahead === 1 ? "" : "s"} ahead`;
  }
  if (dayDiff === 0) {
    if (elapsedMs < 60 * 1000) return "Just now";
    if (elapsedMs < 60 * 60 * 1000) {
      const minutes = Math.floor(elapsedMs / 60000);
      return `${minutes} min ago`;
    }
    if (elapsedMs < RELATIVE_HOURS_LIMIT * 60 * 60 * 1000) {
      const hours = Math.floor(elapsedMs / 3600000);
      return `${hours} hour${hours === 1 ? "" : "s"} ago`;
    }
    return "Today";
  }
  if (dayDiff === 1) return "Yesterday";
  if (dayDiff > 1) return `${dayDiff} days ago`;
  return "Today";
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
  const noted = outlets.filter((outlet) => outlet.sourceNote);
  const noNewCount = outlets.filter((outlet) => outlet.noNew24h).length;
  const rejected = Number(health.rejected || 0) || outlets.reduce((sum, outlet) => sum + (Number(outlet.rejected) || 0), 0);
  return {
    outlets,
    flagged,
    noted,
    total: outlets.length,
    returnedStories: outlets.length - flagged.length,
    noNewCount,
    rejected,
  };
}

function renderStats(data) {
  const loadedOutletCount = new Set(state.articles.map((a) => a.outlet)).size;
  const outletCount = state.outletCounts ? Object.keys(state.outletCounts).length : loadedOutletCount;
  const articleTotal = state.totalStories == null ? state.articles.length : state.totalStories;
  const summary = healthSummary(state.health);
  const healthyValue = summary ? `${summary.returnedStories}/${summary.total}` : "–";
  $("stats").innerHTML = `
    <div class="stat"><strong>${articleTotal}</strong><span>Articles</span></div>
    <div class="stat"><strong>${outletCount}</strong><span>Outlets</span></div>
    <div class="stat"><strong>${healthyValue}</strong><span>Outlets returned stories</span></div>
  `;
  const updated = data.updated ? formatTime(data.updated) : "not yet";
  $("headerMeta").textContent = `Last updated ${updated}`;
  renderHealth(data);
}

function outletMainFeedFailed(outlet) {
  if (typeof outlet.mainFeedFailed === "boolean") return outlet.mainFeedFailed;
  return /^Main feed (failed|returned 0 items)/i.test(String(outlet.sourceNote || ""));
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
  const { outlets, flagged, noted, returnedStories, total, noNewCount, rejected } = summary;
  // Worst status decides the overall state: any down is FAIL. Anything else
  // flagged (under 15 stories or stale), rejected articles, a failed main
  // feed or an outlet with no new stories in 24h is WARN. A Google backup
  // sourceNote alone keeps overall OK while still showing on the page.
  const mainFailed = outlets.some(outletMainFeedFailed);
  const overall = outlets.some((outlet) => outlet.status === "down")
    ? "fail"
    : flagged.length || rejected || noNewCount || mainFailed ? "warn" : "ok";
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
  if (noted.length) {
    // A healthy outlet with a failed source stays ok (merged total 15 or
    // more) but its source note names the failed source on the page.
    const notes = noted
      .slice(0, 3)
      .map((outlet) => `${outlet.name}: ${outlet.sourceNote}`);
    text += ` · Source note: ${notes.join("; ")}${noted.length > 3 ? `; +${noted.length - 3} more` : ""}`;
  }
  note.className = `status-note ${overall}`;
  note.textContent = text;
}

function totalSavedStories() {
  if (state.totalStories != null && Number.isFinite(Number(state.totalStories))) {
    return Number(state.totalStories);
  }
  return state.articles.length;
}

function renderChips() {
  const loadedOutletCounts = new Map();
  for (const article of state.articles) {
    loadedOutletCounts.set(article.outlet, (loadedOutletCounts.get(article.outlet) || 0) + 1);
  }
  const hasIndexCounts = state.outletCounts && typeof state.outletCounts === "object";
  const outletCountFor = (id) => {
    if (hasIndexCounts) {
      const value = Number(state.outletCounts[id]);
      return Number.isFinite(value) && value > 0 ? value : 0;
    }
    return loadedOutletCounts.get(id) || 0;
  };
  // Chip counts are whole-dataset counts from index.json, never loaded-shard
  // counts, so they stay honest while older shards are still on disk only.
  const allOutletTotal = totalSavedStories();
  const outletActive = state.outlet === "all";
  const articleCount = (count) => `${count} article${count === 1 ? "" : "s"}`;
  const outletButtons = [`<button type="button" class="chip ${outletActive ? "active" : ""}" data-outlet="all" aria-pressed="${outletActive}" aria-label="All outlets, ${articleCount(allOutletTotal)}">All outlets <span class="count" aria-hidden="true">${allOutletTotal}</span></button>`];
  const outletOrder = [...state.outlets.keys()];
  for (const id of outletOrder) {
    const info = outletInfo(id);
    const count = outletCountFor(id);
    const active = state.outlet === id;
    outletButtons.push(`<button type="button" class="chip ${active ? "active" : ""}" data-outlet="${escapeHtml(id)}" aria-pressed="${active}" aria-label="${escapeHtml(info.name)} outlet, ${articleCount(count)}">${escapeHtml(info.name)} <span class="count" aria-hidden="true">${count}</span></button>`);
  }
  $("outletChips").innerHTML = outletButtons.join("");

  const labelCounts = new Map();
  if (hasIndexCounts) {
    for (const [id, rawCount] of Object.entries(state.outletCounts)) {
      if (state.outlet !== "all" && id !== state.outlet) continue;
      const count = Number(rawCount);
      if (!Number.isFinite(count) || count <= 0) continue;
      const label = outletInfo(id).label || "Unrated";
      labelCounts.set(label, (labelCounts.get(label) || 0) + count);
    }
  } else {
    for (const article of state.articles) {
      if (state.outlet !== "all" && article.outlet !== state.outlet) continue;
      const label = outletInfo(article.outlet).label || "Unrated";
      labelCounts.set(label, (labelCounts.get(label) || 0) + 1);
    }
  }
  if (state.label !== "all" && !labelCounts.has(state.label)) {
    state.label = "all";
  }
  const labelOrder = ["Leans left", "Split", "Leans right", "Centre", "Unrated"];
  const allLabelsActive = state.label === "all";
  const labelTotal = [...labelCounts.values()].reduce((sum, count) => sum + count, 0);
  const labelButtons = [`<button type="button" class="chip ${allLabelsActive ? "active" : ""}" data-label="all" aria-pressed="${allLabelsActive}" aria-label="All labels, ${articleCount(labelTotal)}">All labels</button>`];
  for (const label of labelOrder) {
    if (!labelCounts.has(label)) continue;
    const count = labelCounts.get(label);
    const active = state.label === label;
    labelButtons.push(`<button type="button" class="chip ${active ? "active" : ""}" data-label="${escapeHtml(label)}" aria-pressed="${active}" aria-label="${escapeHtml(label)} label, ${articleCount(count)}">${escapeHtml(label)} <span class="count" aria-hidden="true">${count}</span></button>`);
  }
  $("labelChips").innerHTML = labelButtons.join("");

  document.querySelectorAll("[data-outlet]").forEach((button) => {
    button.addEventListener("click", () => {
      setOutletFilter(button.dataset.outlet);
    });
  });
  document.querySelectorAll("[data-label]").forEach((button) => {
    button.addEventListener("click", () => {
      setLabelFilter(button.dataset.label);
    });
  });
}

function hasActiveViewFilter() {
  return state.outlet !== "all" || state.label !== "all" || state.query.trim() !== "";
}

function setOutletFilter(outlet) {
  state.outlet = outlet;
  state.visible = 60;
  renderChips();
  renderFeed();
  return ensureAllShardsForActiveView();
}

function setLabelFilter(label) {
  state.label = label;
  state.visible = 60;
  renderChips();
  renderFeed();
  return ensureAllShardsForActiveView();
}

function setSearchQuery(query) {
  state.query = query;
  state.visible = 60;
  renderFeed();
  return ensureAllShardsForActiveView();
}

function ensureAllShardsForActiveView() {
  if (!hasActiveViewFilter() || state.loadedShards >= state.shards.length) {
    return Promise.resolve(true);
  }
  return loadAllRemainingShards();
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
  // Deterministic worst-case fair selector: sort newest first (stable on
  // equal times), keep each outlet's newest 15 stories, then fill to 480.
  const ordered = list.slice().sort((a, b) => String(b.published || "").localeCompare(String(a.published || "")));
  if (ordered.length <= FEED_CAP) return ordered;
  const keep = new Set();
  const perOutlet = new Map();
  for (let index = 0; index < ordered.length; index += 1) {
    const outlet = ordered[index].outlet;
    const count = perOutlet.get(outlet) || 0;
    if (count < MIN_PER_OUTLET) {
      keep.add(index);
      perOutlet.set(outlet, count + 1);
    }
  }
  for (let index = 0; index < ordered.length && keep.size < FEED_CAP; index += 1) {
    keep.add(index);
  }
  return ordered.filter((_, index) => keep.has(index));
}

function resultCountText(shownCount) {
  if (state.totalStories == null) return `${shownCount} shown`;
  if (state.loadedShards < state.shards.length) {
    return `${shownCount} shown in loaded stories of ${state.totalStories} total`;
  }
  return `${shownCount} shown of ${state.totalStories} total`;
}

function bindLoadAllRetry() {
  const retry = $("loadAllRetry");
  if (retry) {
    retry.addEventListener("click", () => {
      loadAllRemainingShards();
    });
  }
}

function renderFeed() {
  const matches = filteredArticles();
  const trimmed = matches.length > WORST_CASE_STORY_LIMIT;
  const list = trimmed ? cappedStories(matches) : matches;
  if (trimmed) {
    console.warn(`Breadth worst-case trim fired: ${matches.length} stories matched, showing ${list.length} (limit ${FEED_CAP}, input over ${WORST_CASE_STORY_LIMIT})`);
  }
  const shown = list.slice(0, state.visible);
  $("resultCount").textContent = resultCountText(shown.length);
  const loadingNote = state.loadingAll
    ? `<p class="loading-older" role="status">Loading older stories to check every saved story...</p>`
    : "";
  const allErrorNote = state.allError && !state.loadingAll
    ? `<p class="older-error" role="alert">${escapeHtml(state.allError)}</p><button type="button" class="load-more" id="loadAllRetry">Try loading older stories</button>`
    : "";
  if (!list.length) {
    const emptyNote = state.loadingAll || state.allError ? "" : `<p class="empty">No articles match these filters.</p>`;
    $("feed").innerHTML = loadingNote + emptyNote + allErrorNote;
    bindLoadAllRetry();
    return;
  }
  let html = loadingNote + shown.map((article, index) => {
    const info = outletInfo(article.outlet);
    const label = info.label || "Unrated";
    const summary = (article.summary || "").trim();
    const noteId = `why-note-${index}`;
    const cardClass = summary ? "article" : "article title-only";
    const section = (article.section || "").trim() || "Section not stated";
    const href = safeHttpsUrl(article.link);
    const titleHtml = escapeHtml(article.title);
    const absoluteTime = formatTime(article.published);
    const relativeTime = formatRelativeLabel(article.published);
    const titleMarkup = href
      ? `<a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">${titleHtml}</a>`
      : `<span class="plain-title">${titleHtml}</span>`;
    const cardLabel = `${info.name}, ${label} label, ${section}: ${article.title}`;
    return `
      <article class="${cardClass}" aria-label="${escapeHtml(cardLabel)}">
        <div class="article-top">
          <span class="outlet">${escapeHtml(info.name)}</span>
          <span class="badge ${labelClass(label)}"><span class="sr-only">Outlet label: </span>${escapeHtml(label)}</span>
          <span class="section">${escapeHtml(section)}</span>
          <span class="time"><time datetime="${escapeHtml(article.published || "")}" title="${escapeHtml(absoluteTime)}">${escapeHtml(relativeTime)}</time><span class="sr-only"> (${escapeHtml(absoluteTime)})</span></span>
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
  } else if (state.loadedShards < state.shards.length && !state.loadingAll) {
    if (state.olderError) {
      html += `<p class="older-error" role="alert">${escapeHtml(state.olderError)}</p>`;
    }
    html += `<button type="button" class="load-more load-older" id="loadOlder"${state.loadingOlder ? " disabled" : ""}>${state.loadingOlder ? "Loading older..." : "Load older"}</button>`;
  } else if (state.olderError) {
    html += `<p class="older-error" role="alert">${escapeHtml(state.olderError)}</p>`;
  }
  if (allErrorNote) html += allErrorNote;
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
  const loadOlder = $("loadOlder");
  if (loadOlder) {
    loadOlder.addEventListener("click", () => {
      loadNextShard();
    });
  }
  bindLoadAllRetry();
}

function renderOutletGuide() {
  const wrap = $("outletGuide");
  if (!wrap) return;
  const cards = [];
  const healthByOutlet = new Map((state.health && state.health.outlets ? state.health.outlets : []).map((entry) => [entry.outlet, entry]));
  for (const [id, info] of state.outlets) {
    const label = info.label || "Unrated";
    const healthEntry = healthByOutlet.get(id);
    const sourceNote = healthEntry && healthEntry.sourceNote
      ? `<p class="outlet-source-note"><strong>Source note:</strong> ${escapeHtml(healthEntry.sourceNote)}</p>`
      : "";
    cards.push(`
      <article class="outlet-card" id="outlet-${escapeHtml(id)}">
        <div class="outlet-card-head">
          <h3>${escapeHtml(info.name)}</h3>
          <span class="badge ${labelClass(label)}"><span class="sr-only">Outlet label: </span>${escapeHtml(label)}</span>
        </div>
        <p class="outlet-owner">${escapeHtml(info.owner || info.group || "")}</p>
        <p class="outlet-why"><strong>Why this label:</strong> ${escapeHtml(info.whyLabel || "No note is available yet.")}</p>
        ${sourceNote}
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

function parseShardEntry(shard) {
  if (!shard || typeof shard !== "object") return null;
  const file = String(shard.file || "");
  const month = String(shard.month || "");
  const part = Number(shard.part || 1);
  if (!SHARD_PATH_RE.test(file) || !/^[0-9]{4}-[0-9]{2}$/.test(month)) return null;
  if (!Number.isInteger(part) || part < 1) return null;
  return { month, part, file, count: Number(shard.count) || 0 };
}

function normalizeShards(shards) {
  const parsed = (Array.isArray(shards) ? shards : []).map(parseShardEntry);
  if (parsed.some((shard) => !shard)) throw new Error("bad shard entry");
  return parsed.sort((a, b) => b.month.localeCompare(a.month) || a.part - b.part);
}

function normalizeShardArticles(articles) {
  return (Array.isArray(articles) ? articles : [])
    .filter((article) => article && typeof article === "object")
    .slice()
    .sort((a, b) => String(b.published || "").localeCompare(String(a.published || ""))
      || String(b.title || "").localeCompare(String(a.title || "")));
}

function addOutletsFromArticles(articles) {
  for (const article of articles) {
    if (!article || !article.outlet) continue;
    if (!state.outlets.has(article.outlet)) {
      state.outlets.set(article.outlet, {
        name: article.outletName || article.outlet,
        label: "Unrated",
        whyLabel: "",
      });
    }
  }
}

function mergeShardArticles(data) {
  addOutletsFromArticles(data.articles);
  const known = new Set(state.articles.map((article) => `${article.outlet}\u0000${article.link || ""}\u0000${article.title || ""}`));
  const fresh = [];
  for (const article of data.articles) {
    if (!article || typeof article !== "object") continue;
    const key = `${article.outlet}\u0000${article.link || ""}\u0000${article.title || ""}`;
    if (known.has(key)) continue;
    known.add(key);
    fresh.push(article);
  }
  state.articles = normalizeShardArticles(state.articles.concat(fresh));
}

async function loadNextShard() {
  if (state.loadingOlder || state.loadingAll || state.loadedShards >= state.shards.length) return false;
  const shard = state.shards[state.loadedShards];
  state.loadingOlder = true;
  state.olderError = "";
  renderFeed();
  try {
    const response = await fetch(dataUrl(shard.file), { cache: "no-store" });
    if (!response.ok) throw new Error(`older shard HTTP ${response.status}`);
    const data = await response.json();
    if (!data || !Array.isArray(data.articles)) throw new Error("older shard has an unexpected shape");
    mergeShardArticles(data);
    state.loadedShards += 1;
    state.visible = Math.max(state.visible, filteredArticles().length);
    state.loadingOlder = false;
    state.olderError = "";
    renderStats({ updated: state.updated });
    renderChips();
    renderFeed();
    if (hasActiveViewFilter() && state.loadedShards < state.shards.length) {
      ensureAllShardsForActiveView();
    }
    return true;
  } catch (error) {
    state.loadingOlder = false;
    state.olderError = "The older stories could not load. Try again later.";
    renderFeed();
    return false;
  }
}

async function loadAllRemainingShards() {
  if (state.loadingAll) return false;
  if (state.loadedShards >= state.shards.length) return true;
  if (state.loadingOlder) return false;
  state.loadingAll = true;
  state.allError = "";
  renderChips();
  renderFeed();
  try {
    const pending = state.shards.slice(state.loadedShards);
    const docs = await Promise.all(pending.map(async (shard) => {
      const response = await fetch(dataUrl(shard.file), { cache: "no-store" });
      if (!response.ok) throw new Error(`older shard HTTP ${response.status}`);
      const data = await response.json();
      if (!data || !Array.isArray(data.articles)) throw new Error("older shard has an unexpected shape");
      return data;
    }));
    for (const data of docs) mergeShardArticles(data);
    state.loadedShards = state.shards.length;
    state.loadingAll = false;
    state.allError = "";
    state.visible = Math.max(state.visible, filteredArticles().length);
    renderStats({ updated: state.updated });
    renderChips();
    renderFeed();
    return true;
  } catch (error) {
    state.loadingAll = false;
    state.allError = "Older stories could not load. Try again.";
    renderChips();
    renderFeed();
    return false;
  }
}

async function init() {
  // Reset the page state so repeated loads and failure drills start clean.
  state.articles = [];
  state.totalStories = 0;
  state.outletCounts = null;
  state.updated = null;
  state.shards = [];
  state.loadedShards = 0;
  state.loadingOlder = false;
  state.loadingAll = false;
  state.olderError = "";
  state.allError = "";
  state.outlets = new Map();
  state.health = null;
  state.outlet = "all";
  state.label = "all";
  state.query = "";
  state.visible = 60;
  try {
    const fetchOptions = { cache: "no-store" };
    const [indexResponse, outletsResponse, healthResponse] = await Promise.all([
      fetch(dataUrl("index.json"), fetchOptions),
      fetch(dataUrl("outlets.json"), fetchOptions).catch(() => null),
      fetch(dataUrl("health.json"), fetchOptions).catch(() => null),
    ]);
    if (!indexResponse.ok) throw new Error(`index HTTP ${indexResponse.status}`);
    const indexData = await indexResponse.json();
    if (!indexData || !Array.isArray(indexData.shards)) throw new Error("bad index shape");
    const shards = normalizeShards(indexData.shards);

    // Start the newest shard immediately after the index. Older shards are
    // never requested until the reader presses "Load older".
    const newestPromise = shards.length
      ? fetch(dataUrl(shards[0].file), fetchOptions).then(async (response) => {
          if (!response.ok) throw new Error(`newest shard HTTP ${response.status}`);
          const doc = await response.json();
          if (!doc || !Array.isArray(doc.articles)) throw new Error("newest shard has an unexpected shape");
          return doc;
        })
      : Promise.resolve({ articles: [] });
    const outletsData = outletsResponse && outletsResponse.ok
      ? await outletsResponse.json().catch(() => ({ outlets: [] }))
      : { outlets: [] };
    let healthData = null;
    if (healthResponse && healthResponse.ok) {
      try {
        healthData = await healthResponse.json();
      } catch (error) {
        healthData = null;
      }
    }
    const newest = await newestPromise;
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
    addOutletsFromArticles(newest.articles || []);
    state.shards = shards;
    state.loadedShards = shards.length ? 1 : 0;
    state.articles = normalizeShardArticles(newest.articles || []);
    state.totalStories = Number.isFinite(Number(indexData.total))
      ? Number(indexData.total)
      : state.articles.length;
    state.outletCounts = indexData.outletCounts && typeof indexData.outletCounts === "object"
      ? indexData.outletCounts : null;
    state.updated = indexData.updated || null;
    renderStats({ updated: state.updated });
    renderChips();
    renderFeed();
    renderOutletGuide();
    $("search").addEventListener("input", (event) => {
      setSearchQuery(event.target.value);
    });
  } catch (error) {
    state.articles = [];
    state.shards = [];
    state.loadedShards = 0;
    state.totalStories = 0;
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
