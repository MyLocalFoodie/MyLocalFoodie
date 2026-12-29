/* eslint-disable no-console */
(function () {
  "use strict";

  // ----- Config bootstrap (from window.TagsSearchConfig or sane defaults) -----
  const cfg = (function () {
    const c = window.TagsSearchConfig || {};
    const sels = c.selectors || {};
    return {
      endpoint: c.endpoint || "/api/v1/tags_search/suggest",
      fuzzyToggleSelector: c.fuzzyToggleSelector || "#tags-fuzzy-toggle",
      hiddenOutputSelector: c.hiddenOutputSelector || "#source-tags-hidden",
      selectors: {
        input: sels.input || "#source-tags-input",
        chips: sels.chips || "#source-tag-container",
        menu: sels.menu || "#source-tag-suggestions",
        recipePreview: sels.recipePreview || "#recipe-tags-container",
        costingPreview: sels.costingPreview || "#costing-tags-container",
      },
    };
  })();

  // ----- Elements -----
  const inputEl = document.querySelector(cfg.selectors.input);
  const chipsWrap = document.querySelector(cfg.selectors.chips);
  const menuEl = document.querySelector(cfg.selectors.menu);
  const hiddenOut = document.querySelector(cfg.hiddenOutputSelector);
  const recipeFooter = document.querySelector(cfg.selectors.recipePreview);
  const costingFooter = document.querySelector(cfg.selectors.costingPreview);
  const fuzzyToggle = document.querySelector(cfg.fuzzyToggleSelector);

  // If the core input is missing, bail quietly
  if (!inputEl || !chipsWrap || !menuEl) {
    console.warn("[tags_search] Required elements not found; skipping init.");
    return;
  }

  // ----- Local state -----
  /** @type {{name:string,type?:string,_id?:string}[]} */
  let selected = [];

  // Prime hiddenOut
  if (hiddenOut && !hiddenOut.value) hiddenOut.value = "[]";

  // Utility: safe JSON parse
  function safeParseJSON(str, fallback) {
    try {
      return JSON.parse(str);
    } catch {
      return fallback;
    }
  }

  // Load existing (if any)
  if (hiddenOut && hiddenOut.value) {
    const pre = safeParseJSON(hiddenOut.value, []);
    if (Array.isArray(pre)) {
      selected = pre;
    }
  }

  // ----- Rendering helpers -----
  function renderChips() {
    // Remove old chip nodes (keep the input element in place)
    [...chipsWrap.querySelectorAll("[data-tag-chip]")].forEach((n) => n.remove());

    selected.forEach((t) => {
      const chip = document.createElement("span");
      chip.setAttribute("data-tag-chip", "");
      chip.className =
        "mx-1 my-1 inline-flex items-center gap-1 rounded-full border border-slate-300 px-2 py-0.5 text-xs text-slate-700 dark:text-slate-200 bg-white dark:bg-slate-800";
      chip.title = t.type ? `${t.name} (${t.type})` : t.name;

      const label = document.createElement("span");
      label.textContent = t.name;

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        "inline-flex items-center justify-center leading-none rounded hover:bg-slate-100 dark:hover:bg-slate-700 px-1";
      btn.setAttribute("aria-label", `Remove ${t.name}`);
      btn.innerHTML =
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" width="14" height="14" aria-hidden="true"><path fill="currentColor" d="M6.22 6.22a.75.75 0 011.06 0L10 8.94l2.72-2.72a.75.75 0 111.06 1.06L11.06 10l2.72 2.72a.75.75 0 11-1.06 1.06L10 11.06l-2.72 2.72a.75.75 0 11-1.06-1.06L8.94 10 6.22 7.28a.75.75 0 010-1.06z"/></svg>';

      btn.addEventListener("click", () => {
        removeTag(t.name);
      });

      chip.appendChild(label);
      chip.appendChild(btn);
      chipsWrap.insertBefore(chip, inputEl);
    });
  }

  function renderHidden() {
    if (hiddenOut) {
      hiddenOut.value = JSON.stringify(selected);
    }
  }

  function renderFooters() {
    // We render tags centered, with “#TagName” and class "text-slate-400"
    const classes = "text-slate-400";
    const html =
      selected.length === 0
        ? ""
        : selected
            .map((t) => `<span class="${classes}">#${escapeHTML(t.name)}</span>`)
            .join(" ");

    if (recipeFooter) {
      recipeFooter.classList.add("text-center");
      recipeFooter.innerHTML = html;
    }
    if (costingFooter) {
      costingFooter.classList.add("text-center");
      costingFooter.innerHTML = html;
    }
  }

  // Simple HTML escaper
  function escapeHTML(s) {
    return String(s)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function syncUI() {
    renderChips();
    renderHidden();
    renderFooters();
  }

  // ----- Selection logic -----
  function hasTag(name) {
    const n = String(name || "").trim().toLowerCase();
    return selected.some((t) => t.name.toLowerCase() === n);
  }

  function addTag(tag) {
    if (!tag || !tag.name) return;
    if (hasTag(tag.name)) return;
    // Tags are saved in lower case
    selected.push({ name: tag.name.toLowerCase(), type: tag.type, _id: tag._id });
    syncUI();
  }

  function removeTag(name) {
    const n = String(name || "").trim().toLowerCase();
    selected = selected.filter((t) => t.name.toLowerCase() !== n);
    syncUI();
  }

  // ----- Suggestion menu -----
  let lastFetchCtrl = null;
  let debounceTimer = null;

  function closeMenu() {
    menuEl.classList.add("hidden");
    menuEl.innerHTML = "";
  }

  function openMenu() {
    menuEl.classList.remove("hidden");
  }

  function drawSuggestions(items) {
    if (!Array.isArray(items) || items.length === 0) {
      closeMenu();
      return;
    }
    openMenu();
    menuEl.innerHTML = "";
    const list = document.createElement("ul");
    list.className = "divide-y divide-slate-200 dark:divide-slate-700";

    items.forEach((it) => {
      const li = document.createElement("li");
      li.className =
        "px-3 py-2 cursor-pointer row-hover text-sm flex justify-between items-center";
      li.setAttribute("role", "option");
      li.setAttribute("data-name", it.name);
      if (it.type) li.setAttribute("data-type", it.type);
      if (it._id) li.setAttribute("data-id", it._id);

      const left = document.createElement("span");
      left.textContent = it.name;

      const right = document.createElement("span");
      right.className =
        "ml-3 inline-flex items-center rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 px-2 py-0.5 text-[10px] uppercase";
      right.textContent = it.type || "tag";

      li.appendChild(left);
      li.appendChild(right);
      li.addEventListener("click", () => {
        addTag({ name: it.name, type: it.type, _id: it._id });
        closeMenu();
        inputEl.value = "";
        inputEl.focus();
      });
      list.appendChild(li);
    });

    menuEl.appendChild(list);
  }

  async function fetchSuggestions(q) {
    const query = String(q || "").trim();
    if (!query) {
      closeMenu();
      return;
    }

    // Abort prior request
    if (lastFetchCtrl) {
      try {
        lastFetchCtrl.abort();
      } catch {}
    }
    lastFetchCtrl = new AbortController();

    // Fuzzy toggle (optional)
    const fuzzy = !!(fuzzyToggle && fuzzyToggle.checked);
    const url = new URL(cfg.endpoint, window.location.origin);
    url.searchParams.set("query", query);
    if (fuzzy) url.searchParams.set("fuzzy", "true");
    if (inputEl.dataset.tagType) url.searchParams.set("type", inputEl.dataset.tagType);

    try {
      const res = await fetch(url.toString(), {
        method: "GET",
        headers: { "Accept": "application/json" },
        signal: lastFetchCtrl.signal,
        credentials: "same-origin",
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      // Expect data to be an array of {name, type?, _id?}
      drawSuggestions(Array.isArray(data) ? data : (data.results || []));
    } catch (err) {
      if (err && err.name === "AbortError") return;
      console.error("[tags_search] fetch error:", err);
      closeMenu();
    }
  }

  function onInput(e) {
    const v = e.target.value;
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => fetchSuggestions(v), 160);
  }

  // Adds the listed tag of the typed name, or creates a freeform one
  function addTyped() {
    const name = inputEl.value.trim();
    if (!name) return;
    const listed = [...menuEl.querySelectorAll("[data-name]")]
      .find((li) => li.dataset.name.toLowerCase() === name.toLowerCase());
    if (listed) listed.click();
    else addTag({ name });
    clearTimeout(debounceTimer);
    if (lastFetchCtrl) lastFetchCtrl.abort();
    inputEl.value = "";
    closeMenu();
  }

  function onKeydown(e) {
    if (e.key === "Enter" && inputEl.value.trim()) {
      addTyped();
      e.preventDefault();
    } else if (e.key === "Escape") {
      closeMenu();
    }
  }

  function onClickOutside(e) {
    if (!menuEl.contains(e.target) && e.target !== inputEl) {
      closeMenu();
    }
  }

  // ----- Wire up events -----
  inputEl.addEventListener("input", onInput);
  inputEl.addEventListener("keydown", onKeydown);
  document.addEventListener("click", onClickOutside);
  if (fuzzyToggle) {
    fuzzyToggle.addEventListener("change", () => {
      // Re-query current text under new mode
      if (inputEl.value.trim()) fetchSuggestions(inputEl.value.trim());
    });
  }

  // The chosen names, including one typed but not added yet
  window.TagsSearch = {
    names() {
      addTyped();
      return selected.map((t) => t.name);
    },
  };

  // ----- Initial render (existing selected from hidden) -----
  syncUI();
})();
