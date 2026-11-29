import {
  renderHeatmap,
  renderSparkline,
  renderTimeSeriesChart,
  renderWeekdayChart,
} from "./charts.js";

const state = {
  view: "log", // "log" | "overview" | "detail" | "correlations" | "settings"
  selectedDate: new Date().toISOString().slice(0, 10),
  habits: [],
  entriesForDate: {},
  selectedHabitId: null,
  editingHabitId: null,
  window: "30d",
};

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const msg = await res.text();
    throw new Error(msg || `HTTP ${res.status}`);
  }
  if (res.status === 204) return null;
  return res.json();
}

function pct(rate) {
  return `${(rate * 100).toFixed(0)}%`;
}

function fmtTrend(slope, habit) {
  const sign = slope > 0 ? "+" : "";
  const unit = habit.tracking_type === "quantitative" && habit.unit ? ` ${habit.unit}` : "";
  return `${sign}${slope.toFixed(2)}${unit}/wk`;
}

async function loadHabits() {
  state.habits = await api("/api/habits");
  if (!state.selectedHabitId && state.habits.length) {
    state.selectedHabitId = state.habits[0].id;
  }
  renderSidebarHabits();
}

function renderSidebarHabits() {
  const container = document.getElementById("sidebar-habits");
  if (!state.habits.length) {
    container.innerHTML = `<div class="log-meta">No habits yet</div>`;
    return;
  }
  container.innerHTML = state.habits
    .map(
      (h) => `
      <div class="sidebar-habit-item ${h.id === state.selectedHabitId && state.view === "detail" ? "active" : ""}" data-habit-id="${h.id}">
        <span>${escapeHtml(h.name)}</span>
        <span class="habit-type-pill">${h.tracking_type === "binary" ? "BIN" : escapeHtml(h.unit || "QTY")}</span>
      </div>`
    )
    .join("");

  container.querySelectorAll(".sidebar-habit-item").forEach((el) => {
    el.addEventListener("click", () => {
      state.selectedHabitId = el.dataset.habitId;
      switchView("detail");
    });
  });
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function switchView(view) {
  state.view = view;
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === view);
  });
  renderSidebarHabits();
  renderCurrentView();
}

async function renderCurrentView() {
  if (state.view === "log") await renderDailyLog();
  else if (state.view === "overview") await renderOverview();
  else if (state.view === "detail") await renderHabitDetail();
  else if (state.view === "correlations") await renderCorrelations();
  else await renderSettings();
}

async function renderDailyLog() {
  const container = document.getElementById("view-container");
  const entries = await api(`/api/entries?date=${state.selectedDate}`);
  state.entriesForDate = Object.fromEntries(entries.map((e) => [e.habit_id, e]));

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Daily Log</h1>
        <p class="page-subtitle">Record objective completions and measurements for any date.</p>
      </div>
      <div class="date-controls">
        <button class="btn btn-sm" id="prev-day">&larr;</button>
        <input type="date" id="log-date-picker" value="${state.selectedDate}" />
        <button class="btn btn-sm" id="next-day">&rarr;</button>
      </div>
    </div>
    <div id="log-list" class="log-list"></div>
  `;

  document.getElementById("log-date-picker").addEventListener("change", (e) => {
    state.selectedDate = e.target.value;
    renderDailyLog();
  });
  document.getElementById("prev-day").addEventListener("click", () => shiftDate(-1));
  document.getElementById("next-day").addEventListener("click", () => shiftDate(1));

  const list = document.getElementById("log-list");
  if (!state.habits.length) {
    list.innerHTML = `<div class="empty-state">Create your first habit using <strong>+ New Habit</strong> in the sidebar.</div>`;
    return;
  }

  list.innerHTML = state.habits
    .map((h) => {
      const entry = state.entriesForDate[h.id];
      const note = entry?.note || "";
      if (h.tracking_type === "binary") {
        const done = entry && entry.value > 0;
        return `
          <div class="log-row" data-id="${h.id}">
            <div>
              <div class="log-name">${escapeHtml(h.name)}</div>
              <div class="log-meta">${escapeHtml(h.category || "Uncategorized")} &middot; Binary</div>
            </div>
            <button class="toggle-btn ${done ? "done" : ""}" data-action="toggle">
              ${done ? "Completed (1)" : "Not logged"}
            </button>
            <input type="text" class="note-input" placeholder="Optional note..." value="${escapeHtml(note)}" />
            <button class="btn btn-ghost btn-sm" data-action="inspect">Analytics</button>
          </div>`;
      }
      const val = entry ? entry.value : "";
      const targetHint = h.reference_target ? `Baseline: ${h.reference_target} ${h.unit || ""}` : (h.unit || "Numeric");
      return `
        <div class="log-row" data-id="${h.id}">
          <div>
            <div class="log-name">${escapeHtml(h.name)}</div>
            <div class="log-meta">${escapeHtml(h.category || "Uncategorized")} &middot; ${escapeHtml(targetHint)}</div>
          </div>
          <div style="display:flex;gap:6px;align-items:center;">
            <input type="number" step="any" min="0" class="qty-input" style="width:110px" placeholder="0" value="${val}" />
            <span class="log-meta">${escapeHtml(h.unit || "")}</span>
          </div>
          <input type="text" class="note-input" placeholder="Optional note..." value="${escapeHtml(note)}" />
          <button class="btn btn-ghost btn-sm" data-action="inspect">Analytics</button>
        </div>`;
    })
    .join("");

  list.querySelectorAll(".log-row").forEach((row) => {
    const habitId = row.dataset.id;
    const noteInput = row.querySelector(".note-input");
    const toggleBtn = row.querySelector('[data-action="toggle"]');
    const qtyInput = row.querySelector(".qty-input");

    if (toggleBtn) {
      toggleBtn.addEventListener("click", async () => {
        const current = state.entriesForDate[habitId];
        if (current && current.value > 0) {
          await api(`/api/habits/${habitId}/entries/${state.selectedDate}`, { method: "DELETE" });
        } else {
          await api(`/api/habits/${habitId}/entries/${state.selectedDate}`, {
            method: "PUT",
            body: JSON.stringify({ value: 1, note: noteInput.value || null }),
          });
        }
        renderDailyLog();
      });
    }

    const saveQuantOrNote = async () => {
      if (qtyInput) {
        if (qtyInput.value === "") {
          await api(`/api/habits/${habitId}/entries/${state.selectedDate}`, { method: "DELETE" });
        } else {
          await api(`/api/habits/${habitId}/entries/${state.selectedDate}`, {
            method: "PUT",
            body: JSON.stringify({ value: Number(qtyInput.value), note: noteInput.value || null }),
          });
        }
      } else if (state.entriesForDate[habitId]) {
        await api(`/api/habits/${habitId}/entries/${state.selectedDate}`, {
          method: "PUT",
          body: JSON.stringify({ value: state.entriesForDate[habitId].value, note: noteInput.value || null }),
        });
      }
    };

    if (qtyInput) qtyInput.addEventListener("change", saveQuantOrNote);
    noteInput.addEventListener("change", saveQuantOrNote);

    row.querySelector('[data-action="inspect"]').addEventListener("click", () => {
      state.selectedHabitId = habitId;
      switchView("detail");
    });
  });
}

function shiftDate(delta) {
  const d = new Date(state.selectedDate + "T00:00:00");
  d.setDate(d.getDate() + delta);
  state.selectedDate = d.toISOString().slice(0, 10);
  renderDailyLog();
}

async function renderOverview() {
  const container = document.getElementById("view-container");
  const data = await api("/api/overview");

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Overview Dashboard</h1>
        <p class="page-subtitle">Rolling consistency rates and 30-day trajectories as of ${data.as_of}.</p>
      </div>
    </div>
    <div class="card" id="overview-card"></div>
  `;

  const card = document.getElementById("overview-card");
  if (!data.habits.length) {
    card.innerHTML = `<div class="empty-state">No active habits to analyze yet.</div>`;
    return;
  }

  card.innerHTML = `
    <table class="table">
      <thead>
        <tr>
          <th>Habit</th>
          <th>7d Rate</th>
          <th>30d Rate</th>
          <th>90d Rate</th>
          <th>30d Volume</th>
          <th>Trend</th>
          <th>Last 30 Days</th>
        </tr>
      </thead>
      <tbody>
        ${data.habits
          .map(
            (r) => `
          <tr data-id="${r.habit.id}" style="cursor:pointer;">
            <td>
              <strong>${escapeHtml(r.habit.name)}</strong>
              <div class="log-meta">${escapeHtml(r.habit.category || r.habit.tracking_type)}</div>
            </td>
            <td class="num">${pct(r.rolling_7d_rate)}</td>
            <td class="num">${pct(r.rolling_30d_rate)}</td>
            <td class="num">${pct(r.rolling_90d_rate)}</td>
            <td class="num">${r.total_volume_30d.toFixed(r.habit.tracking_type === "binary" ? 0 : 1)} ${escapeHtml(r.habit.unit || (r.habit.tracking_type === "binary" ? "days" : ""))}</td>
            <td class="num ${r.trend_per_week >= 0 ? "trend-pos" : "trend-neg"}">${fmtTrend(r.trend_per_week, r.habit)}</td>
            <td>${renderSparkline(r.sparkline_30d)}</td>
          </tr>`
          )
          .join("")}
      </tbody>
    </table>
  `;

  card.querySelectorAll("tbody tr").forEach((tr) => {
    tr.addEventListener("click", () => {
      state.selectedHabitId = tr.dataset.id;
      switchView("detail");
    });
  });
}

async function renderHabitDetail() {
  const container = document.getElementById("view-container");
  if (!state.selectedHabitId) {
    container.innerHTML = `<div class="empty-state">Select or create a habit to view detailed analytics.</div>`;
    return;
  }

  const data = await api(`/api/habits/${state.selectedHabitId}/analytics?window=${state.window}`);
  const { habit, stats } = data;
  const unitLabel = habit.tracking_type === "quantitative" && habit.unit ? ` ${habit.unit}` : "";

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">${escapeHtml(habit.name)}</h1>
        <p class="page-subtitle">${escapeHtml(habit.description || (habit.tracking_type === "binary" ? "Binary completion tracking" : `Quantitative tracking (${habit.unit || "units"})`))}</p>
      </div>
      <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
        <div class="window-tabs">
          ${["7d", "30d", "90d", "1y", "all"]
            .map((w) => `<button class="window-tab ${state.window === w ? "active" : ""}" data-win="${w}">${w.toUpperCase()}</button>`)
            .join("")}
        </div>
        <button id="btn-edit-habit" class="btn btn-sm">Edit</button>
        <button id="btn-archive-habit" class="btn btn-danger btn-sm">Archive</button>
      </div>
    </div>

    <div class="stats-grid">
      <div class="stat-card"><div class="stat-label">7d Rolling Rate</div><div class="stat-value">${pct(stats.rolling_7d_rate)}</div></div>
      <div class="stat-card"><div class="stat-label">30d Rolling Rate</div><div class="stat-value">${pct(stats.rolling_30d_rate)}</div></div>
      <div class="stat-card"><div class="stat-label">90d Rolling Rate</div><div class="stat-value">${pct(stats.rolling_90d_rate)}</div></div>
      <div class="stat-card"><div class="stat-label">Trend Slope</div><div class="stat-value ${stats.trend_per_week >= 0 ? "trend-pos" : "trend-neg"}">${fmtTrend(stats.trend_per_week, habit)}</div></div>
      <div class="stat-card"><div class="stat-label">Window Total</div><div class="stat-value">${stats.total_value.toFixed(habit.tracking_type === "binary" ? 0 : 1)}${escapeHtml(unitLabel || (habit.tracking_type === "binary" ? " d" : ""))}</div></div>
      ${habit.tracking_type === "quantitative" ? `
        <div class="stat-card"><div class="stat-label">Median (Active)</div><div class="stat-value">${stats.median_value ?? "—"}${stats.median_value != null ? escapeHtml(unitLabel) : ""}</div></div>
        <div class="stat-card"><div class="stat-label">P90 (Active)</div><div class="stat-value">${stats.p90_value ?? "—"}${stats.p90_value != null ? escapeHtml(unitLabel) : ""}</div></div>
      ` : `
        <div class="stat-card"><div class="stat-label">Active Days</div><div class="stat-value">${stats.active_days} / ${stats.total_days}</div></div>
      `}
    </div>

    <div class="charts-split">
      <div class="card">
        <div class="card-title">
          <span>Daily Development &amp; Moving Averages</span>
          <div class="chart-legend">
            <span><span class="legend-dot" style="background:rgba(88,166,255,0.6)"></span>Daily</span>
            <span><span class="legend-dot" style="background:#3fb9a7"></span>7d Avg</span>
            <span><span class="legend-dot" style="background:#8b949e"></span>30d Avg</span>
          </div>
        </div>
        <div id="ts-chart" class="chart-box"></div>
      </div>

      <div class="card">
        <div class="card-title"><span>Day-of-Week Pattern</span></div>
        <div id="wd-chart" class="chart-box"></div>
      </div>
    </div>

    <div class="card">
      <div class="card-title"><span>Calendar Intensity Matrix (Last 365 Days)</span></div>
      <div id="hm-chart" class="chart-box"></div>
    </div>
  `;

  container.querySelectorAll(".window-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.window = btn.dataset.win;
      renderHabitDetail();
    });
  });

  document.getElementById("btn-edit-habit").addEventListener("click", () => {
    openHabitModal(habit);
  });

  document.getElementById("btn-archive-habit").addEventListener("click", async () => {
    await api(`/api/habits/${habit.id}`, {
      method: "PATCH",
      body: JSON.stringify({ archived: true }),
    });
    state.selectedHabitId = null;
    await loadHabits();
    switchView("overview");
  });

  renderTimeSeriesChart(document.getElementById("ts-chart"), data.series, habit);
  renderWeekdayChart(document.getElementById("wd-chart"), data.weekday_breakdown, habit);
  renderHeatmap(document.getElementById("hm-chart"), data.heatmap, habit);
}

function interpretR(r) {
  if (r === null || r === undefined) return "Insufficient variance";
  const abs = Math.abs(r);
  const dir = r >= 0 ? "positive" : "negative";
  if (abs >= 0.5) return `Strong ${dir}`;
  if (abs >= 0.25) return `Moderate ${dir}`;
  if (abs >= 0.1) return `Weak ${dir}`;
  return "Negligible";
}

async function renderCorrelations() {
  const container = document.getElementById("view-container");
  const win = state.window === "all" ? "90d" : state.window;
  const data = await api(`/api/correlations?window=${win}`);

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Cross-Habit Correlations</h1>
        <p class="page-subtitle">Pairwise Pearson correlation (r) from ${data.start_date} to ${data.end_date}.</p>
      </div>
      <div class="window-tabs">
        ${["7d", "30d", "90d", "1y"]
          .map((w) => `<button class="window-tab ${win === w ? "active" : ""}" data-win="${w}">${w.toUpperCase()}</button>`)
          .join("")}
      </div>
    </div>
    <div class="card" id="corr-card"></div>
  `;

  container.querySelectorAll(".window-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.window = btn.dataset.win;
      renderCorrelations();
    });
  });

  const card = document.getElementById("corr-card");
  if (!data.pairs.length) {
    card.innerHTML = `<div class="empty-state">Track at least two active habits to compute pairwise correlations.</div>`;
    return;
  }

  card.innerHTML = `
    <table class="table">
      <thead>
        <tr>
          <th>Habit A</th>
          <th>Habit B</th>
          <th>Pearson r</th>
          <th>Strength</th>
          <th>Window</th>
        </tr>
      </thead>
      <tbody>
        ${data.pairs
          .map((p) => {
            const rVal = p.pearson_r;
            const cls = rVal === null ? "" : rVal >= 0.1 ? "trend-pos" : rVal <= -0.1 ? "trend-neg" : "";
            return `
              <tr>
                <td><strong>${escapeHtml(p.habit_a_name)}</strong></td>
                <td><strong>${escapeHtml(p.habit_b_name)}</strong></td>
                <td class="num ${cls}">${rVal === null ? "—" : rVal.toFixed(3)}</td>
                <td>${interpretR(rVal)}</td>
                <td class="num">${p.overlap_days}d</td>
              </tr>`;
          })
          .join("")}
      </tbody>
    </table>
  `;
}

async function renderSettings() {
  const container = document.getElementById("view-container");
  const allHabits = await api("/api/habits?include_archived=true");
  const archived = allHabits.filter((h) => h.archived_at !== null);

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Data &amp; Archive</h1>
        <p class="page-subtitle">Manage backups, demo data, and archived habits.</p>
      </div>
    </div>

    <div class="card">
      <div class="card-title"><span>Portability &amp; Demo Dataset</span></div>
      <div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;">
        <button id="settings-seed-btn" class="btn btn-primary">Load 90-Day Demo Dataset</button>
        <a href="/api/export?format=csv" class="btn" download>Export CSV</a>
        <a href="/api/export?format=json" class="btn" download>Export JSON</a>
        <label class="btn" style="cursor:pointer;">
          Import JSON
          <input type="file" id="import-json-input" accept=".json,application/json" style="display:none;" />
        </label>
        <span id="import-status" class="log-meta"></span>
      </div>
    </div>

    <div class="card">
      <div class="card-title"><span>Archived Habits (${archived.length})</span></div>
      <div id="archived-list"></div>
    </div>
  `;

  document.getElementById("settings-seed-btn").addEventListener("click", async () => {
    const res = await api("/api/demo/seed", { method: "POST" });
    document.getElementById("import-status").textContent =
      `Loaded ${res.habits_inserted} habits, ${res.entries_inserted} entries.`;
    await loadHabits();
  });

  document.getElementById("import-json-input").addEventListener("change", async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    const payload = JSON.parse(text);
    const res = await api("/api/import", { method: "POST", body: JSON.stringify(payload) });
    document.getElementById("import-status").textContent =
      `Imported ${res.habits_imported} habits, ${res.entries_imported} entries.`;
    await loadHabits();
    renderSettings();
  });

  const archList = document.getElementById("archived-list");
  if (!archived.length) {
    archList.innerHTML = `<div class="log-meta">No archived habits.</div>`;
    return;
  }
  archList.innerHTML = archived
    .map(
      (h) => `
      <div class="log-row" style="grid-template-columns: 1fr auto auto;">
        <div>
          <div class="log-name">${escapeHtml(h.name)}</div>
          <div class="log-meta">${escapeHtml(h.category || h.tracking_type)}</div>
        </div>
        <button class="btn btn-sm" data-restore="${h.id}">Restore</button>
        <button class="btn btn-danger btn-sm" data-delete="${h.id}">Delete</button>
      </div>`
    )
    .join("");

  archList.querySelectorAll("[data-restore]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/api/habits/${btn.dataset.restore}`, {
        method: "PATCH",
        body: JSON.stringify({ archived: false }),
      });
      await loadHabits();
      renderSettings();
    });
  });

  archList.querySelectorAll("[data-delete]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      await api(`/api/habits/${btn.dataset.delete}`, { method: "DELETE" });
      await loadHabits();
      renderSettings();
    });
  });
}

// Navigation & Modal wiring
document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

const modalBackdrop = document.getElementById("modal-backdrop");
const habitForm = document.getElementById("habit-form");
const typeSelect = document.getElementById("tracking-type-select");
const quantFields = document.getElementById("quant-fields");
const modalTitle = document.getElementById("modal-title");
const modalSubmitBtn = document.getElementById("modal-submit-btn");

function openHabitModal(habit = null) {
  habitForm.reset();
  state.editingHabitId = habit ? habit.id : null;
  modalTitle.textContent = habit ? "Edit Habit" : "Create Habit";
  modalSubmitBtn.textContent = habit ? "Save Changes" : "Create Habit";
  typeSelect.disabled = Boolean(habit);

  if (habit) {
    habitForm.elements.name.value = habit.name || "";
    habitForm.elements.tracking_type.value = habit.tracking_type;
    habitForm.elements.category.value = habit.category || "";
    habitForm.elements.unit.value = habit.unit || "";
    habitForm.elements.reference_target.value = habit.reference_target ?? "";
    habitForm.elements.target_days_per_week.value = habit.target_days_per_week ?? 7;
    habitForm.elements.description.value = habit.description || "";
    quantFields.classList.toggle("hidden", habit.tracking_type !== "quantitative");
  } else {
    quantFields.classList.add("hidden");
  }
  modalBackdrop.classList.remove("hidden");
}

typeSelect.addEventListener("change", () => {
  quantFields.classList.toggle("hidden", typeSelect.value !== "quantitative");
});

document.getElementById("btn-new-habit").addEventListener("click", () => openHabitModal(null));
document.getElementById("modal-close").addEventListener("click", () => modalBackdrop.classList.add("hidden"));
document.getElementById("modal-cancel").addEventListener("click", () => modalBackdrop.classList.add("hidden"));

document.getElementById("btn-load-demo").addEventListener("click", async () => {
  await api("/api/demo/seed", { method: "POST" });
  await loadHabits();
  switchView("overview");
});

habitForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(habitForm);
  const trackingType = state.editingHabitId ? typeSelect.value : fd.get("tracking_type");
  const basePayload = {
    name: fd.get("name"),
    category: fd.get("category") || null,
    description: fd.get("description") || null,
    target_days_per_week: Number(fd.get("target_days_per_week") || 7),
    unit: trackingType === "quantitative" ? (fd.get("unit") || null) : null,
    reference_target: trackingType === "quantitative" && fd.get("reference_target") ? Number(fd.get("reference_target")) : null,
  };

  if (state.editingHabitId) {
    await api(`/api/habits/${state.editingHabitId}`, {
      method: "PATCH",
      body: JSON.stringify(basePayload),
    });
  } else {
    const created = await api("/api/habits", {
      method: "POST",
      body: JSON.stringify({ ...basePayload, tracking_type: trackingType }),
    });
    state.selectedHabitId = created.id;
  }

  modalBackdrop.classList.add("hidden");
  await loadHabits();
  renderCurrentView();
});

// Boot
await loadHabits();
renderCurrentView();
