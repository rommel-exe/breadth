const state = {
  articles: [],
  outlets: new Map(),
  outlet: "all",
  label: "all",
  query: "",
  visible: 60,
};

const $ = (id) => document.getElementById(id);

function formatTime(iso) {
  if (!iso) return "Time unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Time unknown";
  return new Intl.DateTimeFormat("en-AU", {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
  }).format(date);
}

function labelClass(label) {
  if (label === "Leans left" || label === "Left") return "left";
  if (label === "Leans right" || label === "Right") return "right";
  if (label === "Split") return "split";
  if (label === "Centre") return "centre";
  return "other";
}

function outletInfo(id) {
  return state.outlets.get(id) || { name: id, label: "Unrated" };
}

function renderStats(data) {
  const outletCount = new Set(state.articles.map((a) => a.outlet)).size;
  $("stats").innerHTML = `
    <div class="stat"><strong>${state.articles.length}</strong><span>Articles</span></div>
    <div class="stat"><strong>${outletCount}</strong><span>Outlets</span></div>
    <div class="stat"><strong>30m</strong><span>Feed check</span></div>
  `;
  const updated = data.updated ? formatTime(data.updated) : "not yet";
  $("headerMeta").textContent = `Last updated ${updated}`;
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
    outletButtons.push(`<button class="chip ${state.outlet === id ? "active" : ""}" data-outlet="${id}">${info.name} <span class="count">${outletCounts.get(id) || 0}</span></button>`);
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
    labelButtons.push(`<button class="chip ${state.label === label ? "active" : ""}" data-label="${label}">${label} <span class="count">${labelCounts.get(label)}</span></button>`);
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
    return `${article.title} ${article.summary} ${info.name}`.toLowerCase().includes(query);
  });
}

function renderFeed() {
  const list = filteredArticles();
  $("resultCount").textContent = `${list.length} shown`;
  if (!list.length) {
    $("feed").innerHTML = `<p class="empty">No articles match these filters.</p>`;
    return;
  }
  const shown = list.slice(0, state.visible);
  let html = shown.map((article) => {
    const info = outletInfo(article.outlet);
    const label = info.label || "Unrated";
    return `
      <article class="article">
        <div class="article-top">
          <span class="outlet">${escapeHtml(info.name)}</span>
          <span class="badge ${labelClass(label)}">${escapeHtml(label)}</span>
          <span class="section">${escapeHtml(article.section || "News")}</span>
          <span class="time">${formatTime(article.published)}</span>
        </div>
        <h2><a href="${escapeHtml(article.link)}" target="_blank" rel="noopener noreferrer">${escapeHtml(article.title)}</a></h2>
        <p>${escapeHtml(article.summary || "")}</p>
      </article>
    `;
  }).join("");
  if (list.length > state.visible) {
    html += `<button class="load-more" id="loadMore">Show more articles (${list.length - state.visible} left)</button>`;
  }
  $("feed").innerHTML = html;
  const loadMore = $("loadMore");
  if (loadMore) {
    loadMore.addEventListener("click", () => {
      state.visible += 60;
      renderFeed();
    });
  }
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function init() {
  try {
    const [articlesResponse, outletsResponse] = await Promise.all([
      fetch("data/articles.json", { cache: "no-store" }),
      fetch("data/outlets.json", { cache: "no-store" }),
    ]);
    if (!articlesResponse.ok) throw new Error(`article data HTTP ${articlesResponse.status}`);
    const data = await articlesResponse.json();
    const outletsData = outletsResponse.ok ? await outletsResponse.json() : { outlets: [] };

    for (const outlet of outletsData.outlets || []) {
      state.outlets.set(outlet.id, {
        name: outlet.name,
        label: outlet.label || outlet.expected?.label || "Unrated",
        group: outlet.group,
        owner: outlet.owner,
      });
    }
    for (const article of data.articles || []) {
      if (!state.outlets.has(article.outlet)) {
        state.outlets.set(article.outlet, { name: article.outletName || article.outlet, label: "Unrated" });
      }
    }
    state.articles = data.articles || [];
    renderStats(data);
    renderChips();
    renderFeed();
    $("search").addEventListener("input", (event) => {
      state.query = event.target.value;
      state.visible = 60;
      renderFeed();
    });
  } catch (error) {
    $("feed").innerHTML = `<p class="empty">The feed data could not load yet. The first collector run will fill it in.</p>`;
    $("headerMeta").textContent = "Feed unavailable";
  }
}

init();
