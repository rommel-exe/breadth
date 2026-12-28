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

let aboutDataSeq = 0;
async function fetchAboutData(name) {
  aboutDataSeq += 1;
  const response = await fetch(`data/${name}?v=${Date.now()}-${aboutDataSeq}`, { cache: "no-store" });
  if (!response.ok) throw new Error(`${name} HTTP ${response.status}`);
  return response.json();
}

function runMelbourneDate(iso) {
  if (!iso) return "Time unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Time unknown";
  return new Intl.DateTimeFormat("en-AU", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "Australia/Melbourne",
  }).format(date).replace(/\s+/g, " ");
}

function backup429Note(entry, storyCount) {
  const count = runNumber(entry && entry.backup429);
  if (count <= 0) return "";
  const stories = runNumber(storyCount);
  const runWord = count === 1 ? "run" : "runs";
  const storyWord = stories === 1 ? "story" : "stories";
  const verb = stories >= 15 ? "still had" : "had";
  return `The Google backup for this outlet was busy on ${count} ${runWord} today. The outlet ${verb} ${stories} ${storyWord}.`;
}

function renderDataQuality(index, outletsData, healthData) {
  const wrap = document.getElementById("dataQuality");
  if (!wrap) return;
  if (!index || typeof index !== "object") throw new Error("data quality has an unexpected shape");
  const counts = index.outletCounts && typeof index.outletCounts === "object" ? index.outletCounts : {};
  const outletList = outletsData && Array.isArray(outletsData.outlets) ? outletsData.outlets : [];
  const names = new Map(outletList.map((outlet) => [outlet.id, outlet.name || outlet.id]));
  const healthOutlets = healthData && Array.isArray(healthData.outlets) ? healthData.outlets : [];
  const notesByOutlet = new Map();
  for (const entry of healthOutlets) {
    if (!entry || typeof entry !== "object") continue;
    const id = String(entry.outlet || "");
    if (!id || notesByOutlet.has(id)) continue;
    const text = backup429Note(entry, counts[id]);
    if (!text) continue;
    notesByOutlet.set(id, { name: names.get(id) || entry.name || id, text });
  }
  const backupNotes = [...notesByOutlet.values()].sort((a, b) => a.name.localeCompare(b.name));
  const rows = Object.entries(counts)
    .map(([id, count]) => [names.get(id) || id, runNumber(count)])
    .sort((a, b) => a[0].localeCompare(b[0]));
  const totalArticles = Number.isFinite(Number(index.total)) ? Number(index.total) : rows.reduce((sum, row) => sum + row[1], 0);
  const quality = index.quality && typeof index.quality === "object" ? index.quality : {};
  const totalStories = Number.isFinite(Number(index.storyCount))
    ? Number(index.storyCount)
    : (Number.isFinite(Number(quality.storyCount)) ? Number(quality.storyCount) : totalArticles);
  const countText = (value, unit) => {
    const count = Number(value);
    if (!Number.isFinite(count)) return "Not available";
    return `${count} ${unit === "stories" && count === 1 ? "story" : unit}`;
  };
  const followText = Number.isFinite(Number(quality.titleFollowUpGroups))
    ? `${runNumber(quality.titleFollowUpGroups)} group${runNumber(quality.titleFollowUpGroups) === 1 ? "" : "s"}, ${runNumber(quality.titleFollowUpStories)} stories`
    : "Not available";
  const ungroupedOutlets = outletList
    .filter((outlet) => outlet && outlet.id && !String(outlet.group || "").trim())
    .map((outlet) => outlet.name || outlet.id)
    .sort((a, b) => a.localeCompare(b));
  const ungroupedText = ungroupedOutlets.length
    ? `${ungroupedOutlets.join(", ")} (counted as its own group)`
    : "None. An outlet without a group counts as its own group.";
  const detailRows = [
    ["Last update", index.updated ? runMelbourneTime(index.updated) : "Not available"],
    ["Articles", String(totalArticles)],
    ["Stories", String(totalStories)],
    ["Single-outlet stories", countText(quality.singleOutletStories, "stories")],
    ["Single-report cards (excluded from multi-outlet coverage)", countText(quality.singleReportCards ?? quality.singleReportStories ?? 0, "cards")],
    ["Genuine multi-outlet stories (2+ different owners and 2+ reports)", countText(quality.genuineMultiOutletStories ?? quality.groupedStories, "stories")],
    ["Multi-outlet cards (raw)", countText(quality.rawMultiOutletCards ?? quality.multiOutletCards, "cards")],
    ["Multi-outlet cards (clean news)", countText(quality.cleanMultiOutletCards ?? quality.multiOutletCards, "cards")],
    ["Two or more shared details (strict)", `${runNumber(quality.storiesWithTwoSharedDetails ?? 0)} of ${runNumber(quality.cleanMultiOutletCards ?? quality.multiOutletCards ?? 0)}`],
    ["Two or more details of any kind (shared or one-outlet)", `${runNumber(quality.storiesWithTwoDetails ?? 0)} of ${runNumber(quality.cleanMultiOutletCards ?? quality.multiOutletCards ?? 0)}`],
    ["Cards with no detail", countText(quality.storiesWithNoDetails ?? 0, "cards")],
    ["One shared detail plus one outlet detail", `${runNumber(quality.storiesWithOneSharedPlusOutletDetail ?? 0)} of ${runNumber(quality.cleanMultiOutletCards ?? quality.multiOutletCards ?? 0)}`],
    ["One shared detail only", `${runNumber(quality.storiesWithOneSharedDetailOnly ?? 0)} of ${runNumber(quality.cleanMultiOutletCards ?? quality.multiOutletCards ?? 0)}`],
    ["No shared detail", `${runNumber(quality.storiesWithNoSharedDetail ?? 0)} of ${runNumber(quality.cleanMultiOutletCards ?? quality.multiOutletCards ?? 0)}`],
    ["Clean cards with 1+ agreement element (Round 39)", `${runNumber(quality.storiesWithAgreementElement ?? 0)} of ${runNumber(quality.cleanMultiOutletCards ?? quality.multiOutletCards ?? 0)}`],
    ["Clean cards with 2+ agreement elements (Round 39)", `${runNumber(quality.storiesWithTwoAgreementElements ?? 0)} of ${runNumber(quality.cleanMultiOutletCards ?? quality.multiOutletCards ?? 0)}`],
    ["Agreement elements by kind (name / number / score / date)", `${runNumber(quality.agreementElementsByName ?? 0)} / ${runNumber(quality.agreementElementsByNumber ?? 0)} / ${runNumber(quality.agreementElementsByScore ?? 0)} / ${runNumber(quality.agreementElementsByDate ?? 0)}`],
    ["Headline-only cards (no shared fact and no detail)", countText(quality.headlineOnlyCards ?? 0, "cards")],
    ["Headline-only outlet rows", countText(quality.headlineOnlyOutletRows ?? 0, "rows")],
    ["Same-owner copy cards", countText(quality.sameOwnerCopyStories ?? 0, "cards")],
    ["Syndicated non-news cards", countText(quality.syndicatedStories ?? 0, "cards")],
    ["Ungrouped outlets", ungroupedText],
    ["Oldest story", quality.oldestPublished ? runMelbourneDate(quality.oldestPublished) : "Not available"],
    ["Default-section stories", countText(quality.defaultSectionCount, "stories")],
    ["Duplicate links", countText(quality.duplicateLinks, "extra stories")],
    ["Same-title follow-ups allowed", followText],
    ["Same-title duplicate groups", countText(quality.titleDuplicateGroups, "groups")],
  ];
  const detail = detailRows
    .map(([label, value]) => `<div><dt>${escapeRunText(label)}</dt><dd>${escapeRunText(value)}</dd></div>`)
    .join("");
  const outletRows = rows
    .map(([name, count]) => `<tr><td>${escapeRunText(name)}</td><td>${count}</td></tr>`)
    .join("");
  const notesHtml = healthData === null || typeof healthData !== "object"
    ? '<p class="quality-note-empty">Outlet notes are not available.</p>'
    : backupNotes.length
      ? backupNotes.map((row) => `<p class="quality-note"><strong>${escapeRunText(row.name)}:</strong> ${escapeRunText(row.text)}</p>`).join("")
      : '<p class="quality-note-empty">No Google backup notes today.</p>';
  const footerSnapshot = document.getElementById("footerSnapshot");
  if (footerSnapshot) footerSnapshot.textContent = index.updated ? runMelbourneTime(index.updated) : "Not available";
  const cleanDenominator = runNumber(quality.cleanMultiOutletCards ?? quality.multiOutletCards ?? 0);
  const sharedDetailsCount = `${runNumber(quality.storiesWithTwoSharedDetails ?? 0)} of ${cleanDenominator}`;
  const oneSharedCount = `${runNumber(quality.storiesWithOneSharedPlusOutletDetail ?? 0)} of ${cleanDenominator}`;
  const oneSharedOnlyCount = `${runNumber(quality.storiesWithOneSharedDetailOnly ?? 0)} of ${cleanDenominator}`;
  const noSharedCount = `${runNumber(quality.storiesWithNoSharedDetail ?? 0)} of ${cleanDenominator}`;
  const anyTwoCount = `${runNumber(quality.storiesWithTwoDetails ?? 0)} of ${cleanDenominator}`;
  wrap.innerHTML = `<p id="sharedDetailsSummary" class="quality-shared-details">Two or more shared details: ${escapeRunText(sharedDetailsCount)}</p>
    <p id="anyTwoDetailSummary" class="quality-shared-details">Two or more details of any kind: ${escapeRunText(anyTwoCount)}</p>
    <p id="oneSharedDetailSummary" class="quality-shared-details">One shared detail plus one outlet detail: ${escapeRunText(oneSharedCount)}</p>
    <p id="oneSharedOnlySummary" class="quality-shared-details">One shared detail only: ${escapeRunText(oneSharedOnlyCount)}</p>
    <p id="noSharedDetailSummary" class="quality-shared-details">No shared detail: ${escapeRunText(noSharedCount)}</p>
    <dl class="quality-list">${detail}</dl>
    <h3 class="quality-subhead">Outlet notes</h3>
    <div class="quality-notes">${notesHtml}</div>
    <h3 class="quality-subhead">Stories per outlet</h3>
    <table class="quality-outlets">
      <thead><tr><th scope="col">Outlet</th><th scope="col">Stories</th></tr></thead>
      <tbody>${outletRows}</tbody>
    </table>`;
}

async function initDataQuality() {
  const wrap = document.getElementById("dataQuality");
  if (!wrap) return;
  try {
    const [index, outlets, health] = await Promise.all([
      fetchAboutData("index.json"),
      fetchAboutData("outlets.json").catch(() => ({ outlets: [] })),
      fetchAboutData("health.json").catch(() => null),
    ]);
    renderDataQuality(index, outlets, health);
  } catch (error) {
    wrap.innerHTML = '<p class="runs-empty">Data quality could not load. Try again later.</p>';
  }
}

async function initRecentRuns() {
  const wrap = document.getElementById("recentRuns");
  if (!wrap) return;
  try {
    const data = await fetchAboutData("runs.json");
    if (!data || !Array.isArray(data.runs)) throw new Error("run history has an unexpected shape");
    renderRecentRuns(data);
  } catch (error) {
    wrap.innerHTML = '<p class="runs-empty">Recent run history could not load. Try again later.</p>';
  }
}

initRecentRuns();
initDataQuality();
