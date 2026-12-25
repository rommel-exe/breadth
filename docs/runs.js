// Show the last few collector runs on the About page from data/runs.json.
// Only same-origin data is requested, with cache busting and no-store.
const RUN_RECENT_LIMIT = 5;

function escapeRunText(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function runMelbourneTime(iso) {
  if (!iso) return "Time unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Time unknown";
  const text = new Intl.DateTimeFormat("en-AU", {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
    timeZone: "Australia/Melbourne",
  }).format(date).replace(/\s+/g, " ");
  let zone = "AEST";
  try {
    const part = new Intl.DateTimeFormat("en-AU", {
      timeZone: "Australia/Melbourne",
      timeZoneName: "longOffset",
    }).formatToParts(date).find((item) => item.type === "timeZoneName");
    if (part && part.value.includes("GMT+11")) zone = "AEDT";
  } catch (error) {
    zone = "AEST";
  }
  return `${text} ${zone}`;
}

function runNumber(value) {
  const number = Number(value);
  return Number.isFinite(number) ? number : 0;
}

function renderRecentRuns(data) {
  const wrap = document.getElementById("recentRuns");
  if (!wrap) return;
  const runs = (data && Array.isArray(data.runs) ? data.runs : [])
    .filter((run) => run && typeof run === "object");
  if (!runs.length) {
    wrap.innerHTML = '<p class="runs-empty">No collector runs recorded yet.</p>';
    return;
  }
  const recent = runs.slice(-RUN_RECENT_LIMIT).reverse();
  const rows = recent.map((run) => {
    const status = String(run.status || "unknown").toLowerCase();
    const statusClass = ["ok", "warn", "fail"].includes(status) ? status : "unknown";
    return `<tr>
      <td>${escapeRunText(runMelbourneTime(run.time))}</td>
      <td>${runNumber(run.added)}</td>
      <td>${runNumber(run.rejected)}</td>
      <td>${runNumber(run.brokenRemoved)}</td>
      <td>${runNumber(run.duration).toFixed(2)} s</td>
      <td><span class="run-status ${statusClass}">${escapeRunText(status.toUpperCase())}</span></td>
    </tr>`;
  }).join("");
  wrap.innerHTML = `<table class="runs-table">
    <thead><tr><th scope="col">Run time (Melbourne)</th><th scope="col">New stories</th><th scope="col">Rejected</th><th scope="col">Broken links removed</th><th scope="col">Duration</th><th scope="col">Status</th></tr></thead>
    <tbody>${rows}</tbody>
  </table>`;
}

async function initRecentRuns() {
  const wrap = document.getElementById("recentRuns");
  if (!wrap) return;
  try {
    const response = await fetch(`data/runs.json?v=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) throw new Error(`run history HTTP ${response.status}`);
    const data = await response.json();
    if (!data || !Array.isArray(data.runs)) throw new Error("run history has an unexpected shape");
    renderRecentRuns(data);
  } catch (error) {
    wrap.innerHTML = '<p class="runs-empty">Recent run history could not load. Try again later.</p>';
  }
}

initRecentRuns();
