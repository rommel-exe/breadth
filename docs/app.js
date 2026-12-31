const state = {
  articles: [],
  stories: [],
  storyMode: false,
  articleTotal: null,
  outletStoryCounts: null,
  labelStoryCounts: null,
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
const STALE_AFTER_MINUTES = 90;
const FEED_CAP = 480;
const MIN_PER_OUTLET = 15;
const RELATIVE_HOURS_LIMIT = 6;
// The site shows every saved story. The fair 480 selector is an emergency
// guard only; the 1 MB data guard keeps normal feeds well below this limit.
const WORST_CASE_STORY_LIMIT = 5000;
const SHARD_BYTE_LIMIT = 500000;
const SHARD_PATH_RE = /^stories\/[0-9]{4}-[0-9]{2}(?:-[0-9]+)?\.json$/;

function isStory(item) {
  return Boolean(item && typeof item === "object" && Array.isArray(item.outlets));
}

function itemTitle(item) {
  return isStory(item) ? String(item.headline || "") : String(item.title || "");
}

function itemOutletIds(item) {
  if (isStory(item)) return item.outlets.map((entry) => entry.outlet).filter(Boolean);
  return item && item.outlet ? [item.outlet] : [];
}

function itemLabel(item, outletId) {
  const info = outletInfo(outletId || (item && item.outlet) || "");
  if (isStory(item)) {
    const entry = item.outlets.find((part) => part && part.outlet === outletId);
    if (entry && entry.label) return entry.label;
  }
  return info.label || "Unrated";
}

function storyLabel(story) {
  if (story && story.syndicated) return "Syndicated";
  const outlets = story && Array.isArray(story.outlets) ? story.outlets : [];
  const counts = new Map();
  for (const entry of outlets) {
    if (!entry) continue;
    const label = entry.label || outletInfo(entry.outlet).label || "Unrated";
    counts.set(label, (counts.get(label) || 0) + 1);
  }
  if (!counts.size) return "Unrated";
  let top = 0;
  for (const count of counts.values()) top = Math.max(top, count);
  const winners = [...counts.entries()].filter(([, count]) => count === top).map(([label]) => label);
  return winners.length === 1 ? winners[0] : "Split";
}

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

function formatDurationMinutes(totalMinutes) {
  const minutes = Math.max(0, Math.round(Number(totalMinutes) || 0));
  if (minutes >= 60) {
    const hours = Math.floor(minutes / 60);
    const rest = minutes % 60;
    return rest ? `${hours} h ${rest} min` : `${hours} h`;
  }
  return `${minutes} min`;
}

// Relative day labels follow the Melbourne calendar day, not the reader's zone.
// Under 6 hours old: minutes or hours and minutes ago. Same Melbourne day after that:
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
      return `${formatDurationMinutes(Math.floor(elapsedMs / 60000))} ago`;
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

function dataAge(updated) {
  const stamp = Date.parse(String(updated || ""));
  if (!Number.isFinite(stamp)) return { ms: null, text: "age unknown", stale: false };
  const ms = Math.max(0, Date.now() - stamp);
  const minutes = Math.floor(ms / 60000);
  let text = "less than 1 minute old";
  if (minutes >= 1440) {
    const days = Math.floor(minutes / 1440);
    const hours = Math.floor((minutes % 1440) / 60);
    text = `${days} day${days === 1 ? "" : "s"} ${hours} hour${hours === 1 ? "" : "s"} old`;
  } else if (minutes >= 60) {
    const hours = Math.floor(minutes / 60);
    const mins = minutes % 60;
    text = `${hours} hour${hours === 1 ? "" : "s"} ${mins} minute${mins === 1 ? "" : "s"} old`;
  } else if (minutes >= 1) {
    text = `${minutes} minute${minutes === 1 ? "" : "s"} old`;
  }
  return { ms, text, stale: minutes >= STALE_AFTER_MINUTES };
}

function renderFreshness(updated) {
  const age = dataAge(updated);
  const banner = $("staleBanner");
  if (banner) {
    if (age.stale) {
      banner.hidden = false;
      banner.textContent = `This page may be out of date. The newest data is ${age.text} (collected ${formatTime(updated)}).`;
    } else {
      banner.hidden = true;
      banner.textContent = "";
    }
  }
  return age;
}

function renderStats(data) {
  const loadedOutletCount = new Set(state.articles.map((a) => a.outlet)).size;
  const outletCount = state.outletCounts ? Object.keys(state.outletCounts).length : loadedOutletCount;
  const articleTotal = state.articleTotal != null
    ? state.articleTotal
    : (state.totalStories == null ? state.articles.length : state.totalStories);
  const summary = healthSummary(state.health);
  const healthyValue = summary ? `${summary.returnedStories}/${summary.total}` : "–";
  $("stats").innerHTML = `
    <div class="stat"><strong>${articleTotal}</strong><span>Articles</span></div>
    <div class="stat"><strong>${outletCount}</strong><span>Outlets</span></div>
    <div class="stat"><strong>${healthyValue}</strong><span>Outlets returned stories</span></div>
  `;
  const updated = data.updated ? formatTime(data.updated) : "not yet";
  const age = renderFreshness(data.updated);
  const newsAsOf = $("newsAsOf");
  if (newsAsOf) {
    const minutes = Math.max(0, Math.floor((age.ms || 0) / 60000));
    const over3h = minutes >= 180;
    newsAsOf.textContent = data.updated
      ? `News as of ${updated}${over3h ? ` · This page is stale: the news is over 3 hours old (${age.text}).` : ""}`
      : "News as of time unknown";
    newsAsOf.classList.toggle("stale", over3h);
  }
  $("headerMeta").textContent = data.updated
    ? `Last updated ${updated} · data is ${age.text}`
    : `Last updated ${updated}`;
  const snapshot = $("snapshotTime");
  if (snapshot) snapshot.textContent = updated;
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
  const age = dataAge(data.updated);
  const ageText = data.updated ? ` · data is ${age.text}` : "";
  const summary = healthSummary(state.health);
  if (!summary) {
    note.className = "status-note warn";
    note.textContent = `Last updated ${updated}${ageText} · Feed status: unavailable · health data could not be loaded`;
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
  let text = `Last updated ${updated}${ageText} · Feed status: ${overallWord} · ${returnedStories} of ${total} outlets returned stories · ${noNewText}${rejectedText}`;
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
  for (const item of state.articles) {
    for (const outletId of new Set(itemOutletIds(item))) {
      loadedOutletCounts.set(outletId, (loadedOutletCounts.get(outletId) || 0) + 1);
    }
  }
  const useStoryOutletCounts = state.storyMode && state.outletStoryCounts && typeof state.outletStoryCounts === "object";
  const outletSource = useStoryOutletCounts ? state.outletStoryCounts : state.outletCounts;
  const hasIndexCounts = outletSource && typeof outletSource === "object";
  const outletCountFor = (id) => {
    if (hasIndexCounts) {
      const value = Number(outletSource[id]);
      return Number.isFinite(value) && value > 0 ? value : 0;
    }
    return loadedOutletCounts.get(id) || 0;
  };
  // Chip counts are whole-dataset counts from index.json, never loaded-shard
  // counts, so they stay honest while older shards are still on disk only.
  const allOutletTotal = totalSavedStories();
  const outletActive = state.outlet === "all";
  const articleCount = (count) => state.storyMode
    ? `${count} ${count === 1 ? "story" : "stories"}`
    : `${count} ${count === 1 ? "article" : "articles"}`;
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
  const hasStoryLabelCounts = state.storyMode && state.labelStoryCounts && typeof state.labelStoryCounts === "object";
  if (hasStoryLabelCounts && state.outlet === "all") {
    for (const [label, rawCount] of Object.entries(state.labelStoryCounts)) {
      const count = Number(rawCount);
      if (!Number.isFinite(count) || count <= 0) continue;
      labelCounts.set(label, count);
    }
  } else if (!state.storyMode && hasIndexCounts) {
    for (const [id, rawCount] of Object.entries(state.outletCounts)) {
      if (state.outlet !== "all" && id !== state.outlet) continue;
      const count = Number(rawCount);
      if (!Number.isFinite(count) || count <= 0) continue;
      const label = outletInfo(id).label || "Unrated";
      labelCounts.set(label, (labelCounts.get(label) || 0) + count);
    }
  } else {
    for (const item of state.articles) {
      const outlets = itemOutletIds(item);
      if (state.outlet !== "all" && !outlets.includes(state.outlet)) continue;
      const label = isStory(item)
        ? storyLabel(item)
        : (outletInfo(item.outlet).label || "Unrated");
      labelCounts.set(label, (labelCounts.get(label) || 0) + 1);
    }
  }
  if (state.label !== "all" && !labelCounts.has(state.label)) {
    state.label = "all";
  }
  const labelOrder = ["Leans left", "Split", "Leans right", "Centre", "Unrated", "Syndicated"];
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

function resetVisibleForActiveFilter() {
  state.visible = 60;
  if (hasActiveViewFilter() && state.loadedShards >= state.shards.length) {
    state.visible = Math.max(60, filteredArticles().length);
  }
}

function setOutletFilter(outlet) {
  state.outlet = outlet;
  renderChips();
  renderFeed();
  resetVisibleForActiveFilter();
  renderFeed();
  return ensureAllShardsForActiveView();
}

function setLabelFilter(label) {
  state.label = label;
  renderChips();
  renderFeed();
  resetVisibleForActiveFilter();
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
  return state.articles.filter((item) => {
    if (isStory(item)) {
      const outlets = item.outlets || [];
      if (state.outlet !== "all" && !outlets.some((entry) => entry && entry.outlet === state.outlet)) return false;
      if (state.label !== "all" && storyLabel(item) !== state.label) return false;
      if (!query) return true;
      const parts = [item.headline || "", ...(Array.isArray(item.sharedFacts) ? item.sharedFacts : [])];
      for (const entry of outlets) {
        if (!entry) continue;
        parts.push(entry.headline || "", entry.outletName || entry.name || outletInfo(entry.outlet).name || "", entry.snippet || "");
        for (const update of Array.isArray(entry.articles) ? entry.articles : []) {
          if (!update) continue;
          parts.push(update.headline || "", update.snippet || "", update.title || "");
        }
      }
      return parts.join(" ").toLowerCase().includes(query);
    }
    if (state.outlet !== "all" && item.outlet !== state.outlet) return false;
    const info = outletInfo(item.outlet);
    const label = info.label || "Unrated";
    if (state.label !== "all" && label !== state.label) return false;
    if (!query) return true;
    return `${item.title} ${item.summary || ""} ${info.name}`.toLowerCase().includes(query);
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
    const outlet = ordered[index].outlet || (ordered[index].outlets && ordered[index].outlets[0] && ordered[index].outlets[0].outlet) || "";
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

function externalLink(href, innerHtml) {
  const attrs = 'target="' + '_blank" rel="' + 'noopener noreferrer"';
  return `<a href="${escapeHtml(href)}" ${attrs}>${innerHtml}</a>`;
}

function renderSingleArticleCard(article, noteId) {
  const info = outletInfo(article.outlet);
  const label = (article.label || info.label || "Unrated");
  const rawSummary = article.summary || "";
  const summary = (rawSummary || article.snippet || "").trim();
  const cardClass = summary ? "article" : "article title-only";
  const section = (article.section || "").trim() || "Section not stated";
  const href = safeHttpsUrl(article.link);
  const titleHtml = escapeHtml(article.title || article.headline || "");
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
}

function storyOutletArticle(story, entry) {
  const info = outletInfo(entry.outlet);
  return {
    outlet: entry.outlet,
    outletName: entry.outletName || info.name,
    label: entry.label || info.label || "Unrated",
    title: entry.headline || story.headline || "",
    link: entry.link || (Array.isArray(story.articleLinks) ? story.articleLinks[0] : "") || "",
    summary: entry.snippet || "",
    snippet: entry.snippet || "",
    published: entry.published || story.published || "",
    section: entry.section || story.section || "",
  };
}

function renderMultiStoryCard(story) {
  const outlets = story.outlets.filter((entry) => entry && typeof entry === "object");
  const outletCount = Number(story.outletCount) || outlets.length;
  const groups = new Set();
  for (const entry of outlets) {
    const info = outletInfo(entry.outlet);
    const group = entry.group || info.group || entry.outletName || entry.outlet;
    if (group) groups.add(group);
  }
  const ownerGroupCount = Number(story.ownerGroupCount) || groups.size || 1;
  const allGroups = new Set();
  for (const [id, info] of state.outlets) {
    const group = info.group || info.name || id;
    if (group) allGroups.add(group);
  }
  const ownerGroupTotal = Number(story.ownerGroupTotal) || allGroups.size || ownerGroupCount;
  const isNonNews = Boolean(story.nonNews);
  const copyCount = Number.isFinite(Number(story.copyCount))
    ? Number(story.copyCount)
    : new Set(outlets.map((entry) => String(entry.snippet || "").replace(/\s+/g, " ").trim().toLowerCase()).filter(Boolean)).size;
  const headlineOnlyOutletCount = Number.isFinite(Number(story.headlineOnlyOutletCount))
    ? Number(story.headlineOnlyOutletCount)
    : outlets.filter((entry) => !String(entry.snippet || "").trim()).length;
  const reportLabel = `${copyCount} separate ${copyCount === 1 ? "report" : "reports"}`;
  const singleReport = Boolean(story.singleReport) || copyCount < 2;
  const singleReportLabel = singleReport ? ". Single-report card: excluded from multi-outlet coverage" : "";
  const headlineOnlyLabel = headlineOnlyOutletCount > 0 ? ` (${headlineOnlyOutletCount} headline-only)` : "";
  const countLine = isNonNews
    ? "Puzzle, not a news story"
    : `${outletCount} outlets, ${ownerGroupCount} of ${ownerGroupTotal} owner groups, ${reportLabel}${singleReportLabel}${headlineOnlyLabel}`;
  const section = (story.section || (outlets[0] && outlets[0].section) || "").trim() || "Section not stated";
  const absoluteTime = formatTime(story.published);
  const relativeTime = formatRelativeLabel(story.published);
  const primaryOutlet = outlets.find((entry) => entry.headline === story.headline) || outlets[0] || {};
  const primaryHref = safeHttpsUrl(primaryOutlet.link);
  const headlineHtml = escapeHtml(story.headline || "");
  const headlineMarkup = primaryHref
    ? externalLink(primaryHref, headlineHtml)
    : `<span class="plain-title">${headlineHtml}</span>`;
  const first = story.first && typeof story.first === "object" ? story.first : {};
  const firstInfo = outletInfo(first.outlet || (outlets[0] && outlets[0].outlet) || "");
  const firstName = first.outletName || firstInfo.name || "First outlet";
  const minutesAhead = Number(first.minutesAhead != null ? first.minutesAhead : (story.minutesAhead || 0)) || 0;
  const firstLine = minutesAhead > 0
    ? `First to publish: ${firstName}, ${formatDurationMinutes(minutesAhead)} ahead of second outlet`
    : `First to publish: ${firstName}, level with the second outlet`;
  const split = story.split && typeof story.split === "object" ? story.split : {};
  const splitParts = [["left", Number(split.left) || 0], ["split", Number(split.split) || 0], ["right", Number(split.right) || 0], ["centre", Number(split.centre) || 0], ["unrated", Number(split.unrated) || 0]];
  const splitTotal = splitParts.reduce((sum, part) => sum + part[1], 0) || outletCount;
  const segmentHtml = splitParts.filter((part) => part[1] > 0).map((part) => `<span class="split-seg split-${part[0]}" data-width="${(part[1] / splitTotal * 100).toFixed(2)}%"></span>`).join("");
  const splitLegend = splitParts.filter((part) => part[1] > 0 || ["left", "split", "right"].includes(part[0])).map((part) => `${part[1]} ${part[0]}`).join(", ");
  const splitMarkup = `<div class="split-bar" role="img" aria-label="Split by label: ${escapeHtml(splitLegend)}">${segmentHtml}</div><p class="split-legend">Split: ${escapeHtml(splitLegend)}</p>`;
  const facts = Array.isArray(story.sharedFacts) ? story.sharedFacts.filter((fact) => String(fact || "").trim()) : [];
  const supportByFact = new Map(
    (Array.isArray(story.sharedFactSupport) ? story.sharedFactSupport : [])
      .filter((item) => item && item.fact)
      .map((item) => [String(item.fact), item])
  );
  const factItems = facts.map((fact) => {
    const support = supportByFact.get(String(fact));
    const reportCount = Number(support && (support.reports ?? support.outlets));
    const reportTotal = Number(support && (support.reportsTotal ?? support.total));
    const count = reportCount > 0 && reportTotal > 0
      ? ` (${reportCount} of ${reportTotal} reports)`
      : "";
    return `${escapeHtml(fact)}${count}`;
  });
  const detailList = (Array.isArray(story.details) ? story.details : [])
    .filter((item) => item && typeof item === "object" && String(item.text || "").trim());
  if (detailList.length === 0 && story.detail && typeof story.detail === "object" && String(story.detail.text || "").trim()) {
    detailList.push(story.detail);
  }
  const agreementList = (Array.isArray(story.agreements) ? story.agreements : [])
    .filter((item) => item && typeof item === "object" && String(item.element || "").trim() && Array.isArray(item.outlets) && item.outlets.length >= 2);
  const detailMarkup = detailList
    .map((detail) => `<p class="shared-facts detail-fact"><strong>Detail from ${escapeHtml(detail.outletName || outletInfo(detail.outlet).name || "one outlet")}:</strong> ${escapeHtml(String(detail.text || "").trim())}</p>`)
    .join("");
  const agreementMarkup = agreementList
    .map((agreement) => {
      const groupCount = Number(agreement.groupCount || 0);
      const groupLabel = groupCount >= 3 ? ` <span class="element-group-count">${groupCount} owner groups</span>` : "";
      const chip = `<span class="element-chip">${escapeHtml(String(agreement.element || "").trim())}${groupLabel}</span>`;
      const lines = agreement.outlets
        .map((row) => `<p class="shared-facts detail-fact agreement-line"><strong>${escapeHtml(String(row.outletName || outletInfo(row.outlet).name || "one outlet"))}:</strong> ${escapeHtml(String(row.line || "").trim())}</p>`)
        .join("");
      return `<div class="agreement-element">${chip}${lines}</div>`;
    })
    .join("");
  const emptyCard = facts.length === 0 && detailList.length === 0 && agreementList.length === 0;
  const headlineOnlyMarkup = `<p class="shared-facts few">${emptyCard ? '<span class="headline-only-badge">Headline only</span> ' : ''}Headline agreement only: outlets share this headline, but no shared fact is supported yet.</p>`;
  const noDetailMarkup = emptyCard
    ? `<p class="shared-facts few">Outlets share no distinct detail on this story.</p>`
    : "";
  const factsMarkup = agreementList.length > 0
    ? agreementMarkup
    : facts.length === 0
    ? `${headlineOnlyMarkup}${noDetailMarkup}${detailMarkup}`
    : facts.length === 1
      ? `<p class="shared-facts"><strong>One detail in common:</strong> ${factItems[0]}</p>${detailMarkup}`
      : `<p class="shared-facts"><strong>Shared facts:</strong> ${factItems.join(", ")}</p>${detailMarkup}`;
  const chain = Array.isArray(story.followUpChain)
    ? story.followUpChain.filter((item) => item && typeof item === "object" && String(item.headline || "").trim())
    : [];
  const chainLabel = String(story.followUpLabel || "Follow-up coverage").trim();
  const chainMarkup = chain.length
    ? `<div class="follow-up-chain"><p><strong>Follow-up chain: ${escapeHtml(chainLabel)}</strong></p><ul>${chain.map((item) => {
      const when = item.published
        ? `<span class="time"><time datetime="${escapeHtml(item.published)}" title="${escapeHtml(formatTime(item.published))}">${escapeHtml(formatRelativeLabel(item.published))}</time></span>`
        : "";
      return `<li><span class="follow-up-relation">${escapeHtml(item.relation || "Follow-up")}</span> <span class="follow-up-headline">${escapeHtml(item.headline || "")}</span>${when ? ` ${when}` : ""}</li>`;
    }).join("")}</ul></div>`
    : "";
  const outletItems = outlets.map((entry) => {
    const info = outletInfo(entry.outlet);
    const name = entry.outletName || info.name || entry.outlet || "Outlet";
    const label = entry.label || info.label || "Unrated";
    const group = entry.group || info.group || "";
    const ownHeadline = String(entry.headline || story.headline || "");
    const href = safeHttpsUrl(entry.link);
    const ownMarkup = href
      ? externalLink(href, escapeHtml(ownHeadline))
      : `<span class="plain-title">${escapeHtml(ownHeadline)}</span>`;
    const ownTime = entry.published
      ? `<span class="time"><time datetime="${escapeHtml(entry.published)}" title="${escapeHtml(formatTime(entry.published))}">${escapeHtml(formatRelativeLabel(entry.published))}</time></span>`
      : "";
    const snippet = String(entry.snippet || "").trim();
    const updates = Array.isArray(entry.articles) ? entry.articles.filter((item) => item && typeof item === "object") : [];
    const updateCount = Math.max(Number(entry.articleCount) || 0, updates.length, 1);
    const updateBadge = updateCount > 1
      ? `<span class="outlet-updates">${updateCount} updates</span>`
      : "";
    const extraUpdates = updates.slice(1).map((item) => {
      const updateHref = safeHttpsUrl(item.link);
      const updateHeadline = escapeHtml(item.headline || item.title || "");
      const updateMarkup = updateHref
        ? externalLink(updateHref, updateHeadline)
        : `<span class="plain-title">${updateHeadline}</span>`;
      const updateTime = item.published
        ? `<span class="time"><time datetime="${escapeHtml(item.published)}" title="${escapeHtml(formatTime(item.published))}">${escapeHtml(formatRelativeLabel(item.published))}</time></span>`
        : "";
      return `<li>${updateMarkup}${updateTime ? ` ${updateTime}` : ""}</li>`;
    }).join("");
    const updatesMarkup = extraUpdates
      ? `<ul class="story-updates" aria-label="${escapeHtml(name)} updates">${extraUpdates}</ul>`
      : "";
    return `
        <li class="story-outlet">
          <div class="story-outlet-top">
            <span class="outlet">${escapeHtml(name)}</span>
            ${updateBadge}
            <span class="badge ${labelClass(label)}"><span class="sr-only">Outlet label: </span>${escapeHtml(label)}</span>
            ${group ? `<span class="outlet-group">${escapeHtml(group)}</span>` : ""}
            ${ownTime}
          </div>
          <h3 class="story-outlet-headline">${ownMarkup}</h3>
          ${snippet ? `<p class="snippet" dir="auto">${escapeHtml(snippet)}</p>` : `<p class="snippet headline-only-row"><span class="headline-only-badge">Headline only</span></p>`}
          ${updatesMarkup}
        </li>
    `;
  }).join("");
  return `
      <article class="article story-card" aria-label="${escapeHtml(`${countLine}: ${story.headline || ""}`)}">
        <div class="article-top story-top">
          <span class="story-count">${escapeHtml(countLine)}</span>
          ${singleReport ? '<span class="single-report-badge">Single report</span>' : ""}
          <span class="section">${escapeHtml(section)}</span>
          <span class="time"><time datetime="${escapeHtml(story.published || "")}" title="${escapeHtml(absoluteTime)}">${escapeHtml(relativeTime)}</time><span class="sr-only"> (${escapeHtml(absoluteTime)})</span></span>
        </div>
        ${isNonNews ? "" : `<p class="story-first">${escapeHtml(firstLine)}</p>`}
        <h2 dir="auto">${headlineMarkup}</h2>
        ${isNonNews ? "" : splitMarkup}
        ${factsMarkup}
        ${chainMarkup}
        <ul class="story-outlets">
          ${outletItems}
        </ul>
      </article>
    `;
}

function renderSameOwnerCopyCard(story) {
  const outlets = Array.isArray(story.outlets) ? story.outlets.filter((entry) => entry && typeof entry === "object") : [];
  const primary = outlets[0] || {};
  const href = safeHttpsUrl(primary.link);
  const headlineHtml = escapeHtml(story.headline || primary.headline || "");
  const headlineMarkup = href
    ? externalLink(href, headlineHtml)
    : `<span class="plain-title">${headlineHtml}</span>`;
  const absoluteTime = formatTime(story.published || primary.published);
  const relativeTime = formatRelativeLabel(story.published || primary.published);
  const section = String(story.section || primary.section || "").trim() || "Section not stated";
  const owner = String(story.copyOwner || (Array.isArray(story.ownerGroups) ? story.ownerGroups[0] : "") || "One owner").trim();
  const outletCount = Number(story.outletCount) || outlets.length;
  const snippet = String(primary.snippet || "").trim();
  return `
      <article class="article story-card same-owner-copy-card" aria-label="${escapeHtml(`Same owner copy: ${story.headline || ""}`)}">
        <div class="article-top story-top">
          <span class="story-count">Same owner copy</span>
          <span class="section">${escapeHtml(section)}</span>
          <span class="time"><time datetime="${escapeHtml(story.published || primary.published || "")}" title="${escapeHtml(absoluteTime)}">${escapeHtml(relativeTime)}</time><span class="sr-only"> (${escapeHtml(absoluteTime)})</span></span>
        </div>
        <h2 dir="auto">${headlineMarkup}</h2>
        <p class="story-first">Same owner copy from ${escapeHtml(owner)}, on ${outletCount} outlets. Not counted as multi-outlet coverage.</p>
        ${snippet ? `<p dir="auto">${escapeHtml(snippet)}</p>` : ""}
      </article>
    `;
}

function renderSyndicatedStoryCard(story) {
  const outlets = Array.isArray(story.outlets) ? story.outlets.filter((entry) => entry && typeof entry === "object") : [];
  const primary = outlets[0] || {};
  const href = safeHttpsUrl(primary.link);
  const headlineHtml = escapeHtml(story.headline || primary.headline || "");
  const headlineMarkup = href
    ? externalLink(href, headlineHtml)
    : `<span class="plain-title">${headlineHtml}</span>`;
  const absoluteTime = formatTime(story.published || primary.published);
  const relativeTime = formatRelativeLabel(story.published || primary.published);
  const section = String(story.section || primary.section || "").trim() || "Section not stated";
  const snippet = String(primary.snippet || "").trim();
  const names = outlets.map((entry) => entry.outletName || outletInfo(entry.outlet).name || entry.outlet).filter(Boolean);
  const isNonNews = Boolean(story.nonNews);
  const countLabel = isNonNews ? "Puzzle, not a news story" : "Syndicated item";
  const sourceLine = isNonNews
    ? "Not a news story. Not counted as outlet coverage."
    : (names.length ? `Same syndicated item from ${names.join(", ")}.` : "Same syndicated item from more than one outlet.");
  return `
      <article class="article story-card syndicated-card" aria-label="${escapeHtml(`${countLabel}: ${story.headline || ""}`)}">
        <div class="article-top story-top">
          <span class="story-count">${escapeHtml(countLabel)}</span>
          <span class="section">${escapeHtml(section)}</span>
          <span class="time"><time datetime="${escapeHtml(story.published || primary.published || "")}" title="${escapeHtml(absoluteTime)}">${escapeHtml(relativeTime)}</time><span class="sr-only"> (${escapeHtml(absoluteTime)})</span></span>
        </div>
        <h2 dir="auto">${headlineMarkup}</h2>
        <p class="story-first">${escapeHtml(sourceLine)}</p>
        ${snippet ? `<p dir="auto">${escapeHtml(snippet)}</p>` : ""}
      </article>
    `;
}

function renderStoryCard(story, index) {
  if (story && story.syndicated) return renderSyndicatedStoryCard(story);
  if (story && story.sameOwnerCopy) return renderSameOwnerCopyCard(story);
  const outlets = Array.isArray(story.outlets) ? story.outlets.filter((entry) => entry && typeof entry === "object") : [];
  const primary = outlets[0] || {};
  const hasUpdates = outlets.length === 1 && (
    (Array.isArray(primary.articles) && primary.articles.length > 1)
    || Number(primary.articleCount) > 1
  );
  if (outlets.length <= 1 && !hasUpdates) {
    const article = storyOutletArticle(story, primary);
    return renderSingleArticleCard(article, `why-note-${index}`);
  }
  return renderMultiStoryCard(story);
}

// The CSP blocks inline style attributes, so set segment widths from script.
// Browsers allow CSSOM style changes under style-src 'self'.
function applySplitWidths() {
  document.querySelectorAll(".split-seg[data-width]").forEach((segment) => {
    segment.style.width = segment.dataset.width;
  });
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
  let html = loadingNote + shown.map((item, index) => {
    const noteId = `why-note-${index}`;
    if (isStory(item)) return renderStoryCard(item, index);
    return renderSingleArticleCard(item, noteId);
  }).join("");
  const showAllButton = state.loadingAll
    ? `<button type="button" class="load-more load-all-stories" id="showAllStories" disabled>Loading all saved stories...</button>`
    : `<button type="button" class="load-more load-all-stories" id="showAllStories">Show all saved stories</button>`;
  if (list.length > state.visible) {
    html += `<div class="feed-actions"><button type="button" class="load-more" id="loadMore">Show more articles (${list.length - state.visible} left)</button>${showAllButton}</div>`;
  } else if (state.loadingAll) {
    html += `<div class="feed-actions">${showAllButton}</div>`;
  } else if (state.loadedShards < state.shards.length) {
    if (state.olderError) {
      html += `<p class="older-error" role="alert">${escapeHtml(state.olderError)}</p>`;
    }
    html += `<div class="feed-actions"><button type="button" class="load-more load-older" id="loadOlder"${state.loadingOlder ? " disabled" : ""}>${state.loadingOlder ? "Loading older..." : "Load older"}</button>${showAllButton}</div>`;
  } else if (state.olderError) {
    html += `<p class="older-error" role="alert">${escapeHtml(state.olderError)}</p>`;
  }
  if (allErrorNote) html += allErrorNote;
  $("feed").innerHTML = html;
  applySplitWidths();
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
  const showAllStories = $("showAllStories");
  if (showAllStories) {
    showAllStories.addEventListener("click", async () => {
      if (state.loadingAll) return;
      if (state.loadedShards < state.shards.length) {
        const loadedAll = await loadAllRemainingShards();
        if (!loadedAll) return;
      }
      const matches = filteredArticles();
      const wholeList = matches.length > WORST_CASE_STORY_LIMIT ? cappedStories(matches) : matches;
      state.visible = Math.max(state.visible, wholeList.length);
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
  const bytes = Number(shard.bytes);
  if (Number.isFinite(bytes) && bytes > SHARD_BYTE_LIMIT) {
    throw new Error(`shard ${file} is over the 500 KB limit`);
  }
  return { month, part, file, count: Number(shard.count) || 0, bytes: Number.isFinite(bytes) ? bytes : 0 };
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

function normalizeShardStories(stories) {
  return (Array.isArray(stories) ? stories : [])
    .filter((story) => story && typeof story === "object")
    .slice()
    .sort((a, b) => String(b.published || "").localeCompare(String(a.published || ""))
      || String(b.headline || "").localeCompare(String(a.headline || "")));
}

function addOutletsFromStories(stories) {
  for (const story of stories) {
    for (const entry of story.outlets || []) {
      if (!entry || !entry.outlet || state.outlets.has(entry.outlet)) continue;
      state.outlets.set(entry.outlet, {
        name: entry.outletName || entry.name || entry.outlet,
        label: entry.label || "Unrated",
        group: entry.group || "",
        whyLabel: "",
      });
    }
  }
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
  if (Array.isArray(data.stories)) {
    addOutletsFromStories(data.stories);
    const known = new Set((state.stories || []).map((story) => story.id || `${story.headline || ""}\u0000${story.published || ""}`));
    const fresh = [];
    for (const story of data.stories) {
      if (!story || typeof story !== "object") continue;
      const key = story.id || `${story.headline || ""}\u0000${story.published || ""}`;
      if (known.has(key)) continue;
      known.add(key);
      fresh.push(story);
    }
    state.storyMode = true;
    state.stories = normalizeShardStories((state.stories || []).concat(fresh));
    state.articles = state.stories;
    return;
  }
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
    if (!data || (!Array.isArray(data.articles) && !Array.isArray(data.stories))) throw new Error("older shard has an unexpected shape");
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
      if (!data || (!Array.isArray(data.articles) && !Array.isArray(data.stories))) throw new Error("older shard has an unexpected shape");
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
  state.stories = [];
  state.storyMode = false;
  state.articleTotal = null;
  state.outletStoryCounts = null;
  state.labelStoryCounts = null;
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
          if (!doc || (!Array.isArray(doc.articles) && !Array.isArray(doc.stories))) throw new Error("newest shard has an unexpected shape");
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
    const hasStories = Array.isArray(newest.stories);
    if (hasStories) {
      state.storyMode = true;
      addOutletsFromStories(newest.stories || []);
      state.stories = normalizeShardStories(newest.stories || []);
      state.articles = state.stories;
      state.totalStories = Number.isFinite(Number(indexData.storyCount))
        ? Number(indexData.storyCount)
        : state.stories.length;
      state.articleTotal = Number.isFinite(Number(indexData.total))
        ? Number(indexData.total)
        : null;
    } else {
      state.storyMode = false;
      addOutletsFromArticles(newest.articles || []);
      state.stories = [];
      state.articles = normalizeShardArticles(newest.articles || []);
      state.totalStories = Number.isFinite(Number(indexData.total))
        ? Number(indexData.total)
        : state.articles.length;
      state.articleTotal = null;
    }
    state.shards = shards;
    state.loadedShards = shards.length ? 1 : 0;
    state.outletCounts = indexData.outletCounts && typeof indexData.outletCounts === "object"
      ? indexData.outletCounts : null;
    state.outletStoryCounts = indexData.outletStoryCounts && typeof indexData.outletStoryCounts === "object"
      ? indexData.outletStoryCounts : null;
    state.labelStoryCounts = indexData.labelStoryCounts && typeof indexData.labelStoryCounts === "object"
      ? indexData.labelStoryCounts : null;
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
    state.stories = [];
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

if (typeof setInterval === "function") {
  setInterval(() => {
    if (state.updated) renderStats({ updated: state.updated });
  }, 60000);
}

init();
