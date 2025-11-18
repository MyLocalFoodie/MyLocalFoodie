// Allergen Suggest component (autocomplete + chips) — production build
(function () {
  const root = document.getElementById("allergen-search");
  if (!root) return;

  const input = document.getElementById("allergen-input");
  const list = document.getElementById("allergen-suggestions");
  const chips = document.getElementById("allergen-selected");
  const status = document.getElementById("allergen-status");

  if (!input || !list || !chips) return;

  // Aligned to the existing allergen-search blueprint prefix; suggest route is in bp.py
  const API_URL = "/api/v1/allergen-search/suggest";
  const DEBOUNCE_MS = 160;
  const MAX_ITEMS = 10;
  const MIN_QUERY = 2;
  const MAX_QUERY = 64;

  let debounceTimer = null;
  let currentItems = [];
  let activeIndex = -1;
  const selected = new Set();
  let inflight = null;

  function setHidden(el, hide) {
    el.hidden = !!hide;
    input.setAttribute("aria-expanded", hide ? "false" : "true");
    if (hide) input.removeAttribute("aria-activedescendant");
  }

  function announce(msg) {
    if (status) status.textContent = msg;
  }

  function renderList(items) {
    list.innerHTML = "";
    currentItems = items.slice(0, MAX_ITEMS);
    activeIndex = -1;

    if (!currentItems.length) {
      setHidden(list, true);
      return;
    }

    currentItems.forEach((item, idx) => {
      const li = document.createElement("li");
      li.setAttribute("role", "option");
      li.id = `allergen-opt-${idx}`;
      li.className = "suggestion";
      li.textContent = item.allergen_name;
      li.addEventListener("click", () => choose(idx));
      list.appendChild(li);
    });

    setHidden(list, false);
  }

  function highlight(idx) {
    const options = list.querySelectorAll("[role='option']");
    options.forEach((el) => el.classList.remove("active"));
    if (idx >= 0 && idx < options.length) {
      options[idx].classList.add("active");
      options[idx].scrollIntoView({ block: "nearest" });
      activeIndex = idx;
      input.setAttribute("aria-activedescendant", options[idx].id);
    } else {
      activeIndex = -1;
      input.removeAttribute("aria-activedescendant");
    }
  }

  function choose(idx) {
    if (idx < 0 || idx >= currentItems.length) return;
    const name = (currentItems[idx].allergen_name || "").trim();
    if (!name || selected.has(name)) return;

    selected.add(name);
    addChip(name);
    mirrorToRecipePreviewFooter();
    setHidden(list, true);
    input.value = "";
    announce(`${name} added`);
  }

  function addChip(name) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chip";
    btn.textContent = name;
    btn.setAttribute("aria-pressed", "true");
    btn.addEventListener("click", () => {
      selected.delete(name);
      btn.remove();
      mirrorToRecipePreviewFooter();
      announce(`${name} removed`);
    });
    chips.appendChild(btn);
  }

  function mirrorToRecipePreviewFooter() {
    const footer = document.getElementById("recipe-preview-footer-allergens");
    if (!footer) return;
    footer.innerHTML = "";
    if (!selected.size) return;

    const span = document.createElement("span");
    span.className = "footer-allergens";
    span.textContent = Array.from(selected).join(", ");
    footer.appendChild(span);
  }

  async function fetchSuggestions(q) {
    if (inflight) inflight.abort();
    inflight = new AbortController();

    const url = new URL(API_URL, window.location.origin);
    url.searchParams.set("query", q);

    const res = await fetch(url.toString(), {
      headers: { "Accept": "application/json" },
      credentials: "same-origin",
      signal: inflight.signal
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    return Array.isArray(data.items) ? data.items : [];
  }

  function onInput() {
    const q = input.value.trim().slice(0, MAX_QUERY);
    if (input.value.length > MAX_QUERY) input.value = q;

    if (q.length < MIN_QUERY) {
      setHidden(list, true);
      return;
    }
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(async () => {
      try {
        const items = await fetchSuggestions(q);
        renderList(items);
      } catch {
        setHidden(list, true);
      }
    }, DEBOUNCE_MS);
  }

  function onKeyDown(e) {
    const options = list.querySelectorAll("[role='option']");
    switch (e.key) {
      case "ArrowDown":
        if (!options.length) return;
        e.preventDefault();
        highlight((activeIndex + 1) % options.length);
        break;
      case "ArrowUp":
        if (!options.length) return;
        e.preventDefault();
        highlight((activeIndex - 1 + options.length) % options.length);
        break;
      case "Enter":
        if (activeIndex >= 0) {
          e.preventDefault();
          choose(activeIndex);
        }
        break;
      case "Escape":
        setHidden(list, true);
        break;
      default:
        break;
    }
  }

  input.addEventListener("input", onInput);
  input.addEventListener("keydown", onKeyDown);
  document.addEventListener("click", (e) => {
    if (!list.contains(e.target) && e.target !== input) setHidden(list, true);
  });
})();
