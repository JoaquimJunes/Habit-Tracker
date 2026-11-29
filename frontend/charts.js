const NS = "http://www.w3.org/2000/svg";

function svgEl(tag, attrs = {}) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  return el;
}

function showTooltip(evt, html) {
  const tip = document.getElementById("chart-tooltip");
  tip.innerHTML = html;
  tip.classList.remove("hidden");
  tip.style.left = `${evt.clientX + 12}px`;
  tip.style.top = `${evt.clientY - 28}px`;
}

function hideTooltip() {
  document.getElementById("chart-tooltip").classList.add("hidden");
}

function formatVal(v, habit) {
  if (habit.tracking_type === "binary") return v > 0 ? "Completed" : "Not done";
  return habit.unit ? `${Number(v.toFixed(2))} ${habit.unit}` : `${Number(v.toFixed(2))}`;
}

export function renderTimeSeriesChart(container, series, habit) {
  container.innerHTML = "";
  if (!series.length) return;

  const width = 760;
  const height = 260;
  const pad = { top: 16, right: 20, bottom: 28, left: 46 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const maxData = Math.max(
    1,
    ...series.map((d) => Math.max(d.value, d.rolling_7d, d.rolling_30d)),
    habit.reference_target || 0
  );
  const yMax = habit.tracking_type === "binary" ? 1.05 : maxData * 1.12;

  const svg = svgEl("svg", { viewBox: `0 0 ${width} ${height}`, width: "100%", height });

  // Horizontal grid lines
  const ticks = habit.tracking_type === "binary" ? [0, 0.5, 1] : [0, yMax * 0.25, yMax * 0.5, yMax * 0.75, yMax];
  for (const t of ticks) {
    const y = pad.top + plotH - (t / yMax) * plotH;
    svg.appendChild(svgEl("line", { x1: pad.left, y1: y, x2: width - pad.right, y2: y, stroke: "#232a34", "stroke-width": 1 }));
    const label = svgEl("text", { x: pad.left - 8, y: y + 4, fill: "#8b949e", "font-size": 10, "text-anchor": "end" });
    label.textContent = habit.tracking_type === "binary" ? `${Math.round(t * 100)}%` : String(Math.round(t * 10) / 10);
    svg.appendChild(label);
  }

  // Reference target line
  if (habit.reference_target && habit.reference_target > 0) {
    const ty = pad.top + plotH - (habit.reference_target / yMax) * plotH;
    svg.appendChild(svgEl("line", {
      x1: pad.left, y1: ty, x2: width - pad.right, y2: ty,
      stroke: "#d29922", "stroke-width": 1.2, "stroke-dasharray": "4,4"
    }));
  }

  const barStep = plotW / series.length;
  const barW = Math.max(2, Math.min(18, barStep * 0.65));

  // Bars
  series.forEach((pt, i) => {
    const x = pad.left + i * barStep + (barStep - barW) / 2;
    const h = (pt.value / yMax) * plotH;
    const y = pad.top + plotH - h;
    const bar = svgEl("rect", {
      x, y, width: barW, height: Math.max(0, h), rx: 1.5,
      fill: pt.value > 0 ? "rgba(88, 166, 255, 0.35)" : "rgba(255,255,255,0.03)",
    });
    bar.addEventListener("mousemove", (e) => {
      showTooltip(e, `<strong>${pt.date}</strong><br/>Value: ${formatVal(pt.value, habit)}<br/>7d avg: ${(habit.tracking_type === "binary" ? (pt.rolling_7d * 100).toFixed(0) + "%" : pt.rolling_7d.toFixed(1))}`);
    });
    bar.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(bar);
  });

  // Moving average lines
  const makePath = (key) => series.map((pt, i) => {
    const x = pad.left + i * barStep + barStep / 2;
    const y = pad.top + plotH - (pt[key] / yMax) * plotH;
    return `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(" ");

  svg.appendChild(svgEl("path", {
    d: makePath("rolling_30d"), fill: "none", stroke: "#8b949e", "stroke-width": 1.6, "stroke-dasharray": "4,3"
  }));
  svg.appendChild(svgEl("path", {
    d: makePath("rolling_7d"), fill: "none", stroke: "#3fb9a7", "stroke-width": 2.2
  }));

  // X-axis date labels (start, mid, end)
  const labelIndices = [0, Math.floor(series.length / 2), series.length - 1];
  for (const idx of new Set(labelIndices)) {
    const x = pad.left + idx * barStep + barStep / 2;
    const lbl = svgEl("text", { x, y: height - 8, fill: "#8b949e", "font-size": 10, "text-anchor": "middle" });
    lbl.textContent = series[idx].date;
    svg.appendChild(lbl);
  }

  container.appendChild(svg);
}

export function renderWeekdayChart(container, breakdown, habit) {
  container.innerHTML = "";
  const width = 340;
  const height = 260;
  const pad = { top: 16, right: 16, bottom: 28, left: 40 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const isBinary = habit.tracking_type === "binary";
  const vals = breakdown.map((b) => (isBinary ? b.adherence_rate * 100 : b.mean_value));
  const yMax = isBinary ? 100 : Math.max(1, ...vals) * 1.15;

  const svg = svgEl("svg", { viewBox: `0 0 ${width} ${height}`, width: "100%", height });

  const step = plotW / 7;
  const barW = step * 0.58;

  breakdown.forEach((b, i) => {
    const val = vals[i];
    const x = pad.left + i * step + (step - barW) / 2;
    const h = (val / yMax) * plotH;
    const y = pad.top + plotH - h;

    const rect = svgEl("rect", {
      x, y, width: barW, height: Math.max(2, h), rx: 3,
      fill: "#58a6ff", opacity: val > 0 ? 0.8 : 0.15,
    });
    rect.addEventListener("mousemove", (e) => {
      const text = isBinary
        ? `${b.label}: ${val.toFixed(0)}% adherence`
        : `${b.label}: ${val.toFixed(1)} ${habit.unit || ""} avg`;
      showTooltip(e, text);
    });
    rect.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(rect);

    const lbl = svgEl("text", { x: x + barW / 2, y: height - 8, fill: "#8b949e", "font-size": 10, "text-anchor": "middle" });
    lbl.textContent = b.label;
    svg.appendChild(lbl);
  });

  container.appendChild(svg);
}

export function renderHeatmap(container, heatmap, habit) {
  container.innerHTML = "";
  if (!heatmap.length) return;

  const cellSize = 12;
  const gap = 3;
  const step = cellSize + gap;
  const firstDate = new Date(heatmap[0].date + "T00:00:00");
  const startOffset = (firstDate.getDay() + 6) % 7; // Mon=0 .. Sun=6
  const totalSlots = startOffset + heatmap.length;
  const weeks = Math.ceil(totalSlots / 7);

  const width = weeks * step + 30;
  const height = 7 * step + 12;
  const svg = svgEl("svg", { viewBox: `0 0 ${width} ${height}`, width: Math.max(width, 600), height });

  ["M", "", "W", "", "F", "", "S"].forEach((lbl, r) => {
    if (!lbl) return;
    const t = svgEl("text", { x: 8, y: r * step + 11, fill: "#8b949e", "font-size": 9 });
    t.textContent = lbl;
    svg.appendChild(t);
  });

  heatmap.forEach((cell, idx) => {
    const slot = idx + startOffset;
    const col = Math.floor(slot / 7);
    const row = slot % 7;
    const x = 24 + col * step;
    const y = row * step + 2;

    let fill = "#1b212a";
    if (cell.intensity > 0) {
      const alpha = 0.25 + cell.intensity * 0.75;
      fill = `rgba(63, 185, 167, ${alpha.toFixed(2)})`;
    }

    const rect = svgEl("rect", { x, y, width: cellSize, height: cellSize, rx: 2, fill });
    rect.addEventListener("mousemove", (e) => {
      showTooltip(e, `<strong>${cell.date}</strong><br/>${formatVal(cell.value, habit)}`);
    });
    rect.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(rect);
  });

  container.appendChild(svg);
}

export function renderSparkline(values) {
  const width = 110;
  const height = 24;
  const maxV = Math.max(1, ...values);
  const step = width / Math.max(1, values.length);
  const bars = values.map((v, i) => {
    const h = Math.max(1, (v / maxV) * (height - 2));
    const fill = v > 0 ? "#3fb9a7" : "#252c37";
    return `<rect x="${(i * step).toFixed(1)}" y="${(height - h).toFixed(1)}" width="${Math.max(1.5, step - 1).toFixed(1)}" height="${h.toFixed(1)}" fill="${fill}" rx="1"/>`;
  }).join("");
  return `<svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">${bars}</svg>`;
}
