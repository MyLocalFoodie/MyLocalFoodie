/* eslint-disable no-undef */
"use strict";

/**
 * Small, framework-free DOM helpers & renderers for the Recipe Search page.
 * This module exports only pure functions; no side-effects at import time.
 *
 * PRODUCTION ENHANCEMENTS:
 * - Added defensive null checks
 * - Console warnings for missing elements
 * - Graceful degradation when elements are unavailable
 */

// Configuration constants
export const ERROR_DISPLAY_MS = 4000;

/**
 * Get all required DOM elements for the recipe search page.
 * PRODUCTION NOTE: Logs warnings for missing elements to aid debugging.
 * @returns {Object} Object containing all DOM element references
 */
export function getEls() {
  const elements = {
    // Tabs
    tabs: {
      global: document.getElementById("tab-global"),
      mine: document.getElementById("tab-mine"),
      venue: document.getElementById("tab-venue"),
    },
    // Inputs
    search: document.getElementById("recipe-search-input"),
    category: document.getElementById("category-filter"),
    tags: document.getElementById("tag-filter"),
    sort: document.getElementById("sort-select"),
    // Output containers
    results: document.getElementById("recipe-results"),
    pager: document.getElementById("pager"),
    // Feedback
    empty: document.getElementById("empty-state"),
    toast: document.getElementById("error-toast"),
    // Optional loading overlay (created lazily)
    loadingId: "recipe-search-loading-overlay",
  };

  // PRODUCTION: Validate critical elements and log warnings
  if (typeof console !== "undefined" && console.warn) {
    const criticalElements = [
      { name: "results", el: elements.results },
      { name: "pager", el: elements.pager },
      { name: "tabs.global", el: elements.tabs.global },
      { name: "tabs.mine", el: elements.tabs.mine },
      { name: "tabs.venue", el: elements.tabs.venue },
    ];

    criticalElements.forEach(({ name, el }) => {
      if (!el) {
        console.warn(`[Recipe Search] Critical element missing: ${name}`);
      }
    });
  }

  return elements;
}

/**
 * Toggle the active tab's visual and ARIA state.
 * PRODUCTION NOTE: Safely handles missing tab buttons.
 * Updates tab panel aria-labelledby attribute for accessibility.
 * @param {string} tabKey - The tab key to activate ('global', 'mine', or 'venue')
 */
export function setActiveTab(tabKey) {
  const { tabs, results } = getEls();

  if (!tabs) {
    console.error("[Recipe Search] No tabs object available");
    return;
  }

  let activeTabId = null;

  Object.values(tabs).forEach((btn) => {
    if (!btn) return;

    const active = btn.dataset.tab === tabKey;

    // Update ARIA attributes
    btn.setAttribute("aria-selected", String(active));

    // Update visual state
    btn.classList.toggle("bg-gray-100", active);
    btn.classList.toggle("font-semibold", active);

    // Manage keyboard navigation
    btn.tabIndex = active ? 0 : -1;

    // Track active tab ID
    if (active) {
      activeTabId = btn.id;
    }
  });

  // Update tabpanel aria-labelledby to reference active tab
  if (results && activeTabId) {
    results.setAttribute("aria-labelledby", activeTabId);
  }
}

/**
 * Render a list of recipe items as cards.
 * PRODUCTION NOTE: Validates data structure and handles missing fields gracefully.
 * Each item is expected to contain: { recipe_id, title, venue_name?, updated_at? }
 * @param {Array} recipes - Array of recipe objects to render
 */
export function renderResults(recipes) {
  const { results } = getEls();
  
  if (!results) {
    console.error("[Recipe Search] Cannot render results: results container not found");
    return;
  }

  // Clear existing results
  results.innerHTML = "";

  // Validate input
  if (!Array.isArray(recipes)) {
    console.error("[Recipe Search] renderResults expects an array, got:", typeof recipes);
    return;
  }

  if (recipes.length === 0) {
    return; // Empty state is handled by showEmpty()
  }

  const frag = document.createDocumentFragment();

  for (const r of recipes) {
    // Validate recipe object
    if (!r || typeof r !== "object") {
      console.warn("[Recipe Search] Invalid recipe object:", r);
      continue;
    }

    if (!r.recipe_id) {
      console.warn("[Recipe Search] Recipe missing recipe_id:", r);
      continue;
    }

    const card = document.createElement("article");
    card.className =
      "p-4 bg-white rounded shadow-md hover:shadow-lg transition-shadow focus-within:ring-2 focus-within:ring-red-500 outline-none";
    card.setAttribute("tabindex", "0");
    const recipeTitle = String(r.title ?? r.name ?? "Untitled Recipe");
    card.setAttribute("aria-label", `Recipe: ${recipeTitle}`);

    // Title
    const h3 = document.createElement("h3");
    h3.className = "font-semibold text-lg mb-1 text-gray-900";
    h3.textContent = recipeTitle;

    // Venue name
    const venue = document.createElement("p");
    venue.className = "text-sm text-gray-600 mb-2";
    venue.textContent = String(r.venue_name ?? "");

    // Tells the author's own version apart from the one a manager edited
    const version = document.createElement("p");
    version.className = "text-sm text-gray-600 mb-2";
    if (r.personal_copy) version.textContent = "Your own version, only in My recipes";
    else if (r.edited_by_name) version.textContent = `Edited by ${r.edited_by_name}`;

    // Link to recipe detail
    const link = document.createElement("a");
    link.className = "text-red-600 underline hover:text-red-800 transition-colors";
    link.href = `/recipes/${encodeURIComponent(r.recipe_id)}`;
    link.setAttribute("aria-label", `Open ${recipeTitle}`);
    link.textContent = "Open";

    // Metadata (updated date)
    const meta = document.createElement("p");
    meta.className = "text-xs text-gray-400 mt-2";
    if (r.updated_at) {
      const d = new Date(r.updated_at);
      if (!isNaN(d.getTime())) {
        meta.textContent = `Updated ${d.toLocaleString()}`;
      } else {
        meta.textContent = `Updated ${String(r.updated_at)}`;
      }
    }

    // Assemble card
    card.appendChild(h3);
    if (venue.textContent) card.appendChild(venue);
    if (version.textContent) card.appendChild(version);
    card.appendChild(link);
    if (meta.textContent) card.appendChild(meta);

    frag.appendChild(card);
  }

  results.appendChild(frag);
}

/**
 * Render accessible pagination controls with Prev/Next + a 5-page window.
 * PRODUCTION NOTE: Validates pagination data and handles edge cases.
 * Exposes buttons with data-page attribute for event delegation.
 * @param {Object} options - Pagination options
 * @param {number} options.page - Current page number
 * @param {number} options.total_pages - Total number of pages
 */
export function renderPagination({ page, total_pages }) {
  const { pager } = getEls();
  
  if (!pager) {
    console.error("[Recipe Search] Cannot render pagination: pager container not found");
    return;
  }

  // Clear existing pagination
  pager.innerHTML = "";

  // Validate inputs
  if (!Number.isFinite(page) || page < 1) {
    console.warn("[Recipe Search] Invalid page number:", page);
    return;
  }

  if (!Number.isFinite(total_pages) || total_pages <= 1) {
    return; // Don't show pagination for single page or invalid data
  }

  const makeBtn = (label, target, { disabled = false, current = false, ariaLabel = "" } = {}) => {
    const b = document.createElement("button");
    b.className = `px-3 py-1 rounded border focus:outline-none focus-visible:ring-2 focus-visible:ring-red-500 transition-colors ${
      current 
        ? "bg-gray-200 border-gray-400 font-semibold" 
        : "bg-white border-gray-300 hover:bg-gray-50"
    } ${disabled ? "opacity-50 cursor-not-allowed" : "cursor-pointer"}`;
    b.textContent = label;
    b.disabled = disabled;
    b.type = "button";
    
    if (current) {
      b.setAttribute("aria-current", "page");
    }
    if (ariaLabel) {
      b.setAttribute("aria-label", ariaLabel);
    }
    
    b.dataset.page = String(target);
    return b;
  };

  pager.setAttribute("role", "navigation");
  pager.setAttribute("aria-label", "Pagination");

  // Previous button
  pager.appendChild(
    makeBtn("Prev", Math.max(1, page - 1), {
      disabled: page === 1,
      ariaLabel: "Go to previous page",
    }),
  );

  // Page number buttons (5-page window)
  const windowSize = 5;
  const start = Math.max(1, page - Math.floor(windowSize / 2));
  const end = Math.min(total_pages, start + windowSize - 1);
  
  for (let p = start; p <= end; p++) {
    pager.appendChild(
      makeBtn(String(p), p, {
        current: p === page,
        ariaLabel: p === page ? `Current page, page ${p}` : `Go to page ${p}`,
      }),
    );
  }

  // Next button
  pager.appendChild(
    makeBtn("Next", Math.min(total_pages, page + 1), {
      disabled: page === total_pages,
      ariaLabel: "Go to next page",
    }),
  );
}

/**
 * Show or hide the "empty" message.
 * PRODUCTION NOTE: Safely handles missing empty state element.
 * @param {boolean} show - Whether to show the empty state
 */
export function showEmpty(show) {
  const { empty } = getEls();
  
  if (!empty) {
    console.warn("[Recipe Search] Empty state element not found");
    return;
  }
  
  empty.classList.toggle("hidden", !show);
  
  // Update ARIA
  if (show) {
    empty.setAttribute("role", "status");
    empty.setAttribute("aria-live", "polite");
  }
}

/**
 * Show an error toast for a short time.
 * PRODUCTION NOTE: Falls back to alert() if toast element missing.
 * @param {string} message - Error message to display
 * @param {number} timeout - Optional timeout in milliseconds (default: ERROR_DISPLAY_MS)
 */
export function showError(message, timeout = ERROR_DISPLAY_MS) {
  const { toast } = getEls();

  if (!toast) {
    // Fallback: alert (shouldn't happen if template is correct)
    console.error("[Recipe Search] Toast element not found, falling back to alert");
    // eslint-disable-next-line no-alert
    alert(String(message ?? "Something went wrong"));
    return;
  }

  const sanitizedMessage = String(message ?? "Something went wrong");
  toast.textContent = sanitizedMessage;
  toast.classList.remove("hidden");

  // ARIA live for screen readers
  toast.setAttribute("role", "alert");
  toast.setAttribute("aria-live", "assertive");

  // Auto-hide after specified timeout
  window.setTimeout(() => {
    toast.classList.add("hidden");
  }, timeout);
}

/**
 * Optional loading overlay, created lazily and re-used.
 * PRODUCTION NOTE: Safely creates and removes overlay.
 * @param {boolean} isLoading - Whether to show the loading overlay
 */
export function setLoading(isLoading) {
  const { loadingId } = getEls();
  let el = document.getElementById(loadingId);
  
  if (isLoading) {
    if (!el) {
      el = document.createElement("div");
      el.id = loadingId;
      el.className =
        "fixed inset-0 bg-white/60 backdrop-blur-sm flex items-center justify-center z-50";
      el.innerHTML =
        '<div class="animate-spin h-8 w-8 border-4 border-red-600 border-t-transparent rounded-full" role="status" aria-label="Loading"></div>';
      document.body.appendChild(el);
    }
  } else if (el) {
    el.remove();
  }
}

/**
 * Utility: sanitize plain text to avoid HTML injection in edge fallbacks.
 * PRODUCTION NOTE: Not used in the card builder since we set textContent directly,
 * but kept for convenience in case needed for other features.
 * @param {string} s - String to escape
 * @returns {string} HTML-escaped string
 */
export function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}
