/* eslint-disable no-undef */
"use strict";

/**
 * Recipe Search – main controller.
 * 
 * FEATURES:
 * - Accessible tabs (Global / Mine / Venue)
 * - Debounced search with AbortController cancellation
 * - Pagination with keyboard support
 * - Hash-based tab persistence (#global|#mine|#venue)
 * - Per-tab filter persistence (sessionStorage)
 * - Robust error handling + loading overlay
 * 
 * PRODUCTION ENHANCEMENTS:
 * - Added initialization validation
 * - Enhanced error logging
 * - Defensive null checks throughout
 * - Graceful degradation for missing elements
 *
 * API endpoints (mounted via your blueprints):
 *   /api/v1/recipes/search/global
 *   /api/v1/recipes/search/mine
 *   /api/v1/recipes/search/venue
 */

import {
  getEls,
  setActiveTab,
  renderResults,
  renderPagination,
  showEmpty,
  showError,
  setLoading,
  ERROR_DISPLAY_MS,
} from "./domElements.js";

// ---------- Configuration ----------

// Frontend sort keys map to backend API parameters
const SORT_MAPPING = {
  'title_asc': 'title',
  'title_desc': '-title',
  'newest': 'newest',
  'oldest': 'oldest'
};

const VALID_SORT = new Set(Object.keys(SORT_MAPPING));
const DEFAULT_PAGE_SIZE = 24;
const MAX_PAGE_SIZE = 100;
const TAB_KEYS = ["global", "mine", "venue"];
const STORAGE_KEY = "recipe_search_state_v1"; // bump version if schema changes
const DEBOUNCE_MS = 250;
// ERROR_DISPLAY_MS imported from domElements.js

// ---------- State ----------

const STATE = {
  tab: "global", // 'global' | 'mine' | 'venue'
  q: "",
  category: "",
  tags: [],
  sort: "newest", // Default to newest first (matches backend default)
  page: 1,
  page_size: DEFAULT_PAGE_SIZE,
};

// AbortController holder for cancelling in-flight requests
let ctrl = null;

// Flag to track if initialization was successful
let initialized = false;

// ---------- Bootstrap ----------

document.addEventListener("DOMContentLoaded", () => {
  try {
    initializeApp();
  } catch (err) {
    console.error("[Recipe Search] Fatal initialization error:", err);
    showError("Failed to initialize recipe search. Please refresh the page.");
  }
});

/**
 * PRODUCTION: Main initialization function with validation
 */
function initializeApp() {
  const els = getEls();

  // PRODUCTION: Validate critical elements before proceeding
  const criticalElements = [
    { name: "results", el: els.results },
    { name: "pager", el: els.pager },
    { name: "tabs", el: els.tabs },
  ];

  const missingElements = criticalElements
    .filter(({ el }) => !el || (el.constructor === Object && Object.values(el).every((v) => !v)))
    .map(({ name }) => name);

  if (missingElements.length > 0) {
    const errorMsg = `Critical elements missing: ${missingElements.join(", ")}. Recipe search will not function correctly.`;
    console.error(`[Recipe Search] ${errorMsg}`);
    showError(errorMsg);
    return; // Don't proceed with initialization
  }

  // Hydrate state from URL hash and storage
  hydrateStateFromHash();
  hydrateStateFromStorage();

  // Initialize UI from STATE
  setActiveTab(STATE.tab);
  reflectStateToInputs(els);

  // Wire up all event handlers
  setupTabHandlers(els);
  setupSearchHandlers(els);
  setupFilterHandlers(els);
  setupPaginationHandlers(els);
  setupFormHandler(els);

  // Mark as initialized
  initialized = true;

  // Initial fetch
  fetchAndRender();
}

/**
 * PRODUCTION: Setup tab click handlers with validation
 */
function setupTabHandlers(els) {
  if (!els.tabs) {
    console.warn("[Recipe Search] No tabs available");
    return;
  }

  Object.values(els.tabs).forEach((btn) => {
    if (!btn) return;

    // Validate data-tab attribute
    if (!btn.dataset.tab) {
      console.warn("[Recipe Search] Tab button missing data-tab attribute:", btn);
      return;
    }

    btn.addEventListener("click", () => {
      const newTab = btn.dataset.tab;
      
      if (!TAB_KEYS.includes(newTab)) {
        console.warn("[Recipe Search] Invalid tab key:", newTab);
        return;
      }

      STATE.tab = newTab;
      STATE.page = 1;
      
      // Persist tab in hash
      location.hash = `#${STATE.tab}`;
      
      setActiveTab(STATE.tab);
      persistState();
      fetchAndRender();
    });
  });
}

/**
 * PRODUCTION: Setup search input handler with debouncing
 */
function setupSearchHandlers(els) {
  if (!els.search) {
    console.warn("[Recipe Search] Search input not available");
    return;
  }

  const debouncedSearch = debounce(() => {
    STATE.page = 1;
    persistState();
    fetchAndRender();
  }, DEBOUNCE_MS);

  els.search.addEventListener("input", (e) => {
    STATE.q = e.target.value.trim();
    debouncedSearch();
  });
}

/**
 * PRODUCTION: Setup filter handlers (category, tags, sort)
 */
function setupFilterHandlers(els) {
  // Category filter
  if (els.category) {
    els.category.addEventListener("change", (e) => {
      STATE.category = e.target.value || "";
      STATE.page = 1;
      persistState();
      fetchAndRender();
    });
  } else {
    console.warn("[Recipe Search] Category filter not available");
  }

  // Tags filter (multi-select)
  if (els.tags) {
    els.tags.addEventListener("change", () => {
      STATE.tags = Array.from(els.tags.selectedOptions).map((o) => o.value);
      STATE.page = 1;
      persistState();
      fetchAndRender();
    });
  } else {
    console.warn("[Recipe Search] Tag filter not available");
  }

  // Sort selector
  if (els.sort) {
    els.sort.addEventListener("change", (e) => {
      const v = e.target.value;
      STATE.sort = VALID_SORT.has(v) ? v : "newest";
      STATE.page = 1;
      persistState();
      fetchAndRender();
    });
  } else {
    console.warn("[Recipe Search] Sort selector not available");
  }
}

/**
 * PRODUCTION: Setup pagination handlers with keyboard support
 */
function setupPaginationHandlers(els) {
  if (!els.pager) {
    console.warn("[Recipe Search] Pagination container not available");
    return;
  }

  // Click handler (event delegation)
  els.pager.addEventListener("click", (e) => {
    const b = e.target.closest("button[data-page]");
    if (!b) return;

    const p = parseInt(b.dataset.page, 10);
    if (!Number.isFinite(p)) {
      console.warn("[Recipe Search] Invalid page number:", b.dataset.page);
      return;
    }

    if (p === STATE.page) return;

    STATE.page = p;
    persistState();
    fetchAndRender();
  });

  // Keyboard support (left/right arrows)
  els.pager.addEventListener("keydown", (e) => {
    const key = e.key;
    if (key !== "ArrowLeft" && key !== "ArrowRight") return;

    const isPrev = key === "ArrowLeft";
    const targetPage = clamp(STATE.page + (isPrev ? -1 : 1), 1, Number.MAX_SAFE_INTEGER);

    if (targetPage !== STATE.page) {
      STATE.page = targetPage;
      persistState();
      fetchAndRender();
      e.preventDefault();
    }
  });
}

/**
 * PRODUCTION: Setup form handler to prevent default submission
 */
function setupFormHandler(els) {
  const form = document.getElementById("recipe-search-form");

  if (!form) {
    console.warn("[Recipe Search] Search form not available");
    return;
  }

  // Prevent form submission (we handle search via JS)
  form.addEventListener("submit", (e) => {
    e.preventDefault();
  });
}

// ---------- Core Logic ----------

/**
 * Get the appropriate API endpoint for the current tab
 */
function endpointForTab(tab) {
  switch (tab) {
    case "mine":
      return {
        primary: "/api/v1/recipes/search/mine",
        fallback: "/api/user_recipes",
      };
    case "venue":
      return {
        primary: "/api/v1/recipes/search/venue",
        fallback: "/api/user_recipes",
      };
    default:
      return {
        primary: "/api/v1/recipes/search/global",
        fallback: "/api/global_recipes",
      };
  }
}

function buildPrimaryParams() {
  const params = new URLSearchParams();
  if (STATE.q) params.set("q", STATE.q);
  if (STATE.category) params.set("category", STATE.category);

  if (Array.isArray(STATE.tags)) {
    for (const t of STATE.tags) {
      if (t) params.append("tags[]", t);
    }
  }

  if (!VALID_SORT.has(STATE.sort)) {
    STATE.sort = "newest";
  }
  const backendSort = SORT_MAPPING[STATE.sort] || 'newest';
  params.set("sort", backendSort);
  params.set("page", String(Math.max(1, STATE.page)));
  params.set("page_size", String(clamp(STATE.page_size, 1, MAX_PAGE_SIZE)));
  return params;
}

function buildFallbackParams() {
  const params = new URLSearchParams();
  if (STATE.q) params.set("search_query", STATE.q);

  // Legacy API only supports coarse filters; map what we can without breaking existing behavior.
  if (STATE.category) {
    params.set("cuisine", STATE.category);
  }
  if (Array.isArray(STATE.tags) && STATE.tags.length > 0) {
    params.set("dietary", STATE.tags[0]);
  }

  params.set("page", String(Math.max(1, STATE.page)));
  params.set("limit", String(clamp(STATE.page_size, 1, MAX_PAGE_SIZE)));
  return params;
}

function normalizeLegacyRecipe(recipe) {
  if (!recipe || typeof recipe !== "object") return null;

  const normalized = { ...recipe };

  // Legacy payloads may only have Mongo _id, while UI expects recipe_id.
  if (!normalized.recipe_id && normalized._id) {
    if (typeof normalized._id === "string") {
      normalized.recipe_id = normalized._id;
    } else if (normalized._id.$oid) {
      normalized.recipe_id = normalized._id.$oid;
    }
  }

  if (!normalized.title && normalized.name) {
    normalized.title = normalized.name;
  }

  return normalized;
}

/**
 * PRODUCTION: Enhanced fetch with comprehensive error handling
 */
async function fetchAndRender() {
  if (!initialized) {
    console.warn("[Recipe Search] Fetch called before initialization complete");
    return;
  }

  const els = getEls();

  // Validate results container exists
  if (!els.results) {
    console.error("[Recipe Search] Cannot render: results container missing");
    showError("Display error. Please refresh the page.");
    return;
  }

  // Cancel any in-flight request
  if (ctrl) {
    ctrl.abort();
  }
  ctrl = new AbortController();

  // Compose query params
  const endpoint = endpointForTab(STATE.tab);
  const primaryUrl = `${endpoint.primary}?${buildPrimaryParams().toString()}`;

  try {
    setLoading(true);

    let res = await fetch(primaryUrl, {
      signal: ctrl.signal,
      headers: {
        Accept: "application/json",
      },
      credentials: "same-origin", // send cookies if present
    });

    // Backward compatibility: fallback to legacy recipe search API if v1 is unavailable.
    if (res.status === 404 && endpoint.fallback) {
      const fallbackUrl = `${endpoint.fallback}?${buildFallbackParams().toString()}`;
      console.warn(`[Recipe Search] Primary endpoint unavailable, falling back to ${endpoint.fallback}`);
      res = await fetch(fallbackUrl, {
        signal: ctrl.signal,
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });
    }

    if (!res.ok) {
      // Attempt to extract error text for better feedback
      let msg = `Request failed: ${res.status}`;
      try {
        const problem = await res.json();
        if (problem && (problem.detail || problem.error)) {
          msg = String(problem.detail || problem.error);
        }
      } catch {
        // ignore JSON parse errors
      }
      throw new Error(msg);
    }

    const json = await res.json();
    
    // PRODUCTION: Validate response structure
    if (!json || typeof json !== "object") {
      throw new Error("Invalid response format");
    }

    let data = [];
    let page = 1;
    let total_pages = 1;
    let total = 0;

    // New API shape
    if (json && typeof json === "object" && !Array.isArray(json)) {
      data = Array.isArray(json.data) ? json.data : [];
      page = Number.isFinite(json.page) ? json.page : 1;
      total_pages = Number.isFinite(json.total_pages) ? json.total_pages : 1;
      total = Number.isFinite(json.total) ? json.total : data.length;
    }

    // Legacy API shape (array payload)
    if (Array.isArray(json)) {
      data = json.map(normalizeLegacyRecipe).filter(Boolean);
      page = STATE.page;
      total = data.length;
      total_pages = data.length < STATE.page_size ? STATE.page : STATE.page + 1;
    }

    // PRODUCTION: Validate data array
    if (!Array.isArray(data)) {
      console.error("[Recipe Search] Response data is not an array:", data);
      throw new Error("Invalid data format received");
    }

    // Render results
    showEmpty(total === 0);
    renderResults(data);
    renderPagination({ page, total_pages });

    // Boost screen reader feedback
    announce(`${total} result${total === 1 ? "" : "s"} found. Page ${page} of ${total_pages}.`);
    
    // PRODUCTION: Log successful fetch for debugging
    console.log(`[Recipe Search] Loaded ${data.length} recipes (page ${page} of ${total_pages})`);

  } catch (err) {
    // Handle abort (user cancelled)
    if (err && err.name === "AbortError") {
      console.log("[Recipe Search] Request cancelled");
      return;
    }

    // PRODUCTION: Enhanced error logging
    console.error("[Recipe Search] Fetch error:", {
      message: err?.message,
      tab: STATE.tab,
      url: primaryUrl,
      error: err,
    });

    showError(err?.message || "Something went wrong. Please try again.");
  } finally {
    setLoading(false);
  }
}

// ---------- Helpers ----------

/**
 * Debounce utility to limit function call frequency
 */
function debounce(fn, ms) {
  let t = null;
  return (...args) => {
    window.clearTimeout(t);
    t = window.setTimeout(() => fn(...args), ms);
  };
}

/**
 * Clamp a number between min and max
 */
function clamp(n, min, max) {
  if (Number.isNaN(n)) return min;
  return Math.max(min, Math.min(n, max));
}

/**
 * Read tab from location.hash, if any
 */
function hydrateStateFromHash() {
  const hash = (location.hash || "").replace("#", "");
  if (TAB_KEYS.includes(hash)) {
    STATE.tab = hash;
  }
}

/**
 * Persist the current STATE (per-tab) to sessionStorage.
 * We keep independent filters per tab for better UX (e.g., Mine vs Global).
 */
function persistState() {
  try {
    const all = JSON.parse(sessionStorage.getItem(STORAGE_KEY) || "{}");
    all[STATE.tab] = {
      q: STATE.q,
      category: STATE.category,
      tags: Array.isArray(STATE.tags) ? STATE.tags : [],
      sort: STATE.sort,
      page: STATE.page,
      page_size: clamp(STATE.page_size, 1, MAX_PAGE_SIZE),
    };
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(all));
  } catch (err) {
    // PRODUCTION: Log storage errors for debugging
    console.warn("[Recipe Search] Failed to persist state:", err);
  }
}

/**
 * Hydrate STATE from sessionStorage (per-tab) if available.
 * Does NOT override tab (that comes from hash).
 */
function hydrateStateFromStorage() {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return;
    
    const all = JSON.parse(raw);
    const saved = all?.[STATE.tab];
    if (!saved) return;

    if (typeof saved.q === "string") STATE.q = saved.q;
    if (typeof saved.category === "string") STATE.category = saved.category;
    if (Array.isArray(saved.tags)) STATE.tags = saved.tags.filter(Boolean);
    if (VALID_SORT.has(saved.sort)) STATE.sort = saved.sort;
    if (Number.isFinite(saved.page)) STATE.page = clamp(saved.page, 1, Number.MAX_SAFE_INTEGER);
    if (Number.isFinite(saved.page_size))
      STATE.page_size = clamp(saved.page_size, 1, MAX_PAGE_SIZE);
  } catch (err) {
    // PRODUCTION: Log hydration errors
    console.warn("[Recipe Search] Failed to hydrate state:", err);
  }
}

/**
 * Reflect STATE to the current input controls
 */
function reflectStateToInputs(els) {
  if (els.search) {
    els.search.value = STATE.q;
  }
  
  if (els.category) {
    els.category.value = STATE.category || "";
  }
  
  if (els.tags) {
    // Clear selection first
    for (const opt of Array.from(els.tags.options)) {
      opt.selected = STATE.tags.includes(opt.value);
    }
  }
  
  if (els.sort) {
    els.sort.value = VALID_SORT.has(STATE.sort) ? STATE.sort : "newest";
  }
}

/**
 * Polite ARIA live region announcer for screen readers.
 * Creates a hidden live-region once and reuses it.
 * PRODUCTION: Validates message before announcing
 */
function announce(message) {
  const ID = "sr-live-recipe-search";
  let node = document.getElementById(ID);
  
  if (!node) {
    node = document.createElement("div");
    node.id = ID;
    node.setAttribute("aria-live", "polite");
    node.setAttribute("aria-atomic", "true");
    node.style.position = "absolute";
    node.style.width = "1px";
    node.style.height = "1px";
    node.style.margin = "-1px";
    node.style.border = "0";
    node.style.padding = "0";
    node.style.clip = "rect(0 0 0 0)";
    node.style.overflow = "hidden";
    document.body.appendChild(node);
  }
  
  // PRODUCTION: Sanitize and validate message
  const sanitized = String(message ?? "");
  if (sanitized) {
    node.textContent = sanitized;
  }
}
