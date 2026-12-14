(() => {
  const root = document.documentElement;
  const themeToggle = document.getElementById("theme-toggle");
  const themeIcon = document.getElementById("theme-icon");
  const themeLabel = document.getElementById("theme-label");

  const applyTheme = (theme) => {
    const next = theme === "light" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    if (themeIcon) themeIcon.textContent = next === "dark" ? "☀️" : "🌙";
    if (themeLabel) themeLabel.textContent = next === "dark" ? "Light" : "Dark";
    try {
      localStorage.setItem("habit-pages-theme", next);
    } catch {
      // Ignore storage errors in restricted environments.
    }
  };

  let savedTheme = null;
  try {
    savedTheme = localStorage.getItem("habit-pages-theme");
  } catch {
    savedTheme = null;
  }
  const prefersLight = window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches;
  applyTheme(savedTheme || (prefersLight ? "light" : "dark"));

  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const current = root.getAttribute("data-theme");
      applyTheme(current === "dark" ? "light" : "dark");
    });
  }

  // Populate deterministic sample heatmap preview (5 rows x 16 cols)
  const heatmap = document.getElementById("heatmap-preview");
  if (heatmap) {
    const pattern = [
      2, 3, 4, 1, 0, 3, 4, 4, 2, 3, 4, 3, 2, 4, 4, 3,
      3, 4, 3, 2, 1, 4, 4, 3, 3, 2, 3, 4, 4, 3, 2, 4,
      1, 2, 4, 4, 3, 2, 4, 4, 4, 3, 2, 3, 4, 4, 3, 3,
      4, 3, 2, 3, 4, 4, 2, 3, 4, 4, 3, 2, 3, 4, 4, 4,
      3, 4, 4, 2, 2, 3, 4, 4, 3, 4, 4, 3, 1, 3, 4, 4,
    ];
    const fragment = document.createDocumentFragment();
    for (const level of pattern) {
      const cell = document.createElement("span");
      cell.className = "heat-cell";
      cell.dataset.level = String(level);
      fragment.appendChild(cell);
    }
    heatmap.appendChild(fragment);
  }

  // Copy-to-clipboard buttons for Quick Start commands
  document.querySelectorAll(".copy-btn").forEach((button) => {
    button.addEventListener("click", async () => {
      const targetId = button.getAttribute("data-copy-target");
      const target = targetId ? document.getElementById(targetId) : null;
      if (!target) return;

      const original = button.textContent;
      try {
        await navigator.clipboard.writeText(target.textContent.trim());
        button.textContent = "Copied!";
      } catch {
        button.textContent = "Failed";
      }
      setTimeout(() => {
        button.textContent = original;
      }, 1600);
    });
  });
})();
