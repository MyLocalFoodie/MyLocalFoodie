/**
 * ingredients_modal.js
 * Modal logic for searching products and adding them to the costings table.
 * Schema-aligned fields: SUPPLIER, INGREDIENT, PU, SU, SUC, RU, RUC
 * API: /api/v1/product-search/search (paginated: { items, page, per_page, pages, total })
 */

document.addEventListener('DOMContentLoaded', function () {
  'use strict';

  // Elements
  const searchInput    = document.getElementById('product-search-input');
  const supplierInput  = document.getElementById('supplierFilter');
  const SUPPLIER_STORAGE_KEY = 'recipe_coster_supplier_filter';
  const resultsWrap    = document.getElementById('product-search-results');
  const resultsList    = document.getElementById('product-results-list');
  const tbody          = document.getElementById('costings-table-body');
  const saveBtn        = document.getElementById('save-ingredients-btn');
  const openBtn        = document.getElementById('openIngredientsModal');

  // Debounce configuration
  let searchTimeout;
  const DEBOUNCE_DELAY = 400; // milliseconds

  /**
   * Extract short product name by removing weight suffix patterns and brand names
   * Examples:
   *   "Breast Fillet Chicken Min. 300g Woolworths RSPCA Approved" → "Breast Fillet Chicken"
   *   "Breast Chicken RSPCA Approved (approx" → "Breast Chicken"
   *   "Mince Beef 3 Star Regular No Add" → "Mince Beef 3 Star"
   *   "Tomatoes 1kg Fresh" → "Tomatoes"
   */
  function extractShortName(fullName) {
    if (!fullName) return '';

    // Step 1: Remove weight patterns first (e.g., "Min. 300g", "1kg", "2L")
    let shortName = fullName.replace(/\s+(Min\.|Max\.)?\s*\d+(\.\d+)?\s*(g|kg|L|ml|mL|oz|lb|lbs|pt|qt|gal)\b.*/i, '');

    // Step 2: If no weight found, remove common brand/packaging suffixes
    // Patterns: RSPCA Approved, Woolworths, Coles, No Add, Regular, (approx, etc.
    if (shortName === fullName) {
      shortName = fullName.replace(/\s+(RSPCA\s+Approved|Woolworths|Coles|IGA|Aldi|No\s+Add|Regular|Fresh|Organic|\(approx.*|\(Approx.*)/i, '');
    }

    // Step 3: Clean up extra whitespace and return
    shortName = shortName.trim();
    return shortName || fullName; // Fallback to full name if pattern doesn't match
  }

  // --- Utility Functions
  function _show(id) {
    const el = document.getElementById(id);
    if (el) el.classList.remove('hidden');
  }

  function _hide(id) {
    const el = document.getElementById(id);
    if (el) el.classList.add('hidden');
  }

  function _qsa(selector) {
    return Array.from(document.querySelectorAll(selector));
  }

  // --- Event wiring
  if (openBtn) openBtn.addEventListener('click', openModal);
  if (saveBtn) saveBtn.addEventListener('click', saveIngredients);

  // Type-to-search with debouncing
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      clearTimeout(searchTimeout);
      const query = e.target.value.trim();

      // Clear results if input is empty
      if (query.length === 0) {
        hideResults();
        return;
      }

      // Wait for at least 2 characters before searching
      if (query.length < 2) {
        return;
      }

      // Debounce the search - wait for user to stop typing
      searchTimeout = setTimeout(() => {
        runSearch();
      }, DEBOUNCE_DELAY);
    });

    // Still allow Enter key for immediate search
    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        clearTimeout(searchTimeout);
        runSearch();
      }
    });
  }

  // Supplier filter also triggers auto-search
  if (supplierInput) {
    const persistedSupplier = sessionStorage.getItem(SUPPLIER_STORAGE_KEY);
    if (persistedSupplier) {
      supplierInput.value = persistedSupplier;
    }

    supplierInput.addEventListener('change', (e) => {
      clearTimeout(searchTimeout);
      const supplier = e.target.value.trim();
      sessionStorage.setItem(SUPPLIER_STORAGE_KEY, supplier);

      // If both inputs are empty, hide results
      if (supplier.length === 0 && (!searchInput || searchInput.value.trim().length === 0)) {
        hideResults();
        return;
      }

      // Debounce supplier filter changes
      searchTimeout = setTimeout(() => {
        runSearch();
      }, DEBOUNCE_DELAY);
    });
  }

  // Use modal API provided by modal_base.html
  function openModal() {
    if (window.modal && window.modal.open) {
      window.modal.open('ingredients-modal');
      // Focus search input when modal opens
      setTimeout(() => searchInput?.focus(), 100);
      loadSupplierOptions();
    }
  }

  function closeModal() {
    if (window.modal && window.modal.close) {
      window.modal.close('ingredients-modal');
    }
  }


  async function loadSupplierOptions() {
    if (!supplierInput) return;

    try {
      const resp = await fetch('/api/v1/product-search/suppliers', { headers: { 'Accept': 'application/json' } });
      if (!resp.ok) return;

      const payload = await resp.json();
      const suppliers = Array.isArray(payload?.items) ? payload.items : [];
      const previous = supplierInput.value || '';

      supplierInput.innerHTML = '<option value="">All suppliers</option>' + suppliers
        .map((supplier) => `<option value="${escapeHtml(supplier)}">${escapeHtml(supplier)}</option>`)
        .join('');

      const persisted = sessionStorage.getItem(SUPPLIER_STORAGE_KEY);
      const candidate = persisted || previous;
      if (candidate) {
        supplierInput.value = candidate;
      }
    } catch (error) {
      console.warn('Unable to load suppliers for filter', error);
    }
  }

  // --- Search
  async function runSearch() {
    const q = (searchInput?.value || '').trim();
    const supplier = (supplierInput?.value || '').trim();
    const normalizedSupplier = supplier === 'ALL SUPPLIERS' ? '' : supplier;
    if (!q && !normalizedSupplier) { if(resultsList) resultsList.innerHTML = ''; hideResults(); return; }

    let url = `/api/v1/product-search/search?per_page=25`;
    if (q) url += `&query=${encodeURIComponent(q)}`;
    if (normalizedSupplier) url += `&supplier=${encodeURIComponent(normalizedSupplier)}`;

    const resp = await fetch(url, { headers: { 'Accept': 'application/json' } });
    if (!resp.ok) {
      let message = 'Search failed.';
      try {
        const errorPayload = await resp.json();
        if (errorPayload?.error) {
          message = escapeHtml(errorPayload.error);
        }
      } catch (_e) {
        // keep default message
      }
      console.error('Search failed', resp.status, message);
      if(resultsList) resultsList.innerHTML = `<li class="p-3 text-red-600">${message}</li>`;
      _show('product-search-results');
      return;
    }
    const payload = await resp.json();
    displaySearchResults(Array.isArray(payload?.items) ? payload.items : []);
  }

  function displaySearchResults(items) {
    if (!items.length) {
      if(resultsList) resultsList.innerHTML = '<li class="p-3 text-gray-500">No results.</li>';
      _show('product-search-results');
      return;
    }
    if(!resultsList) return;

    resultsList.innerHTML = items.map(p => {
      const sup  = escapeHtml(p.SUPPLIER || '');
      const ing  = escapeHtml(p.name || p.INGREDIENT || '');
      const pu   = escapeHtml(p.PU || '');
      const su   = escapeHtml(p.SU || '');
      const suc  = Number(p.SUC ?? 0).toFixed(3);
      const ru   = escapeHtml(p.RU || '');
      const ruc  = Number(p.RUC ?? 0).toFixed(3);
      return `
        <li class="p-2 hover:bg-gray-50 flex items-center justify-between gap-2">
          <div class="min-w-0">
            <div class="text-black font-medium truncate">${ing}</div>
            <div class="text-sm text-blue-800 truncate">${sup}</div>
            <div class="text-xs text-gray-500">PU:${pu} | SU:${su} | SUC:${suc} | RU:${ru} | RUC:${ruc}</div>
          </div>
          <button class="shrink-0 px-3 py-1 rounded bg-blue-600 text-white hover:bg-blue-700"
                  data-select='${JSON.stringify(safeProductForDataset(p))}'>Add</button>
        </li>`;
    }).join('');

    // Wire "Add" buttons
    _qsa('[data-select]').forEach(btn => {
      btn.addEventListener('click', () => {
        const product = JSON.parse(btn.getAttribute('data-select'));
        addProductToCostingsTable(product);
        hideResults();
      });
    });
    _show('product-search-results');
  }

  function hideResults() { _hide('product-search-results'); }

  function safeProductForDataset(p) {
    // Keep only canonical schema fields used here; avoid embedding huge objects in data-attrs
    return {
      _id: p._id?.$oid || p._id || null,
      name: p.name || '', // PRESERVE full name for preview table
      SUPPLIER: p.SUPPLIER || '',
      INGREDIENT: p.INGREDIENT || p.name || '',
      PU: p.PU || '',
      SU: p.SU || '',
      SUC: Number(p.SUC ?? 0),
      RU: p.RU || '',
      RUC: Number(p.RUC ?? 0),
      currency: p.currency || 'AUD'
    };
  }

  function addProductToCostingsTable(product) {
    if(!tbody) return;

    const row = document.createElement('tr');
    row.className = 'text-sm text-gray-700';
    row.dataset.id = product._id || '';
    row.dataset.fullName = product.name || ''; // Store full name for preview
    row.innerHTML = `
      <td class="px-2 py-3 text-sm text-blue-800">${escapeHtml(product.SUPPLIER || 'Unknown Supplier')}</td>
      <td class="px-2 py-3 text-black">${escapeHtml(extractShortName(product.name) || product.INGREDIENT || 'Unknown Ingredient')}</td>
      <td class="px-2 py-3 text-sm text-gray-700">${escapeHtml(product.PU || '')}</td>
      <td class="px-2 py-3 text-sm text-gray-700">${escapeHtml(product.SU || '')}</td>
      <td class="px-2 py-3 text-sm text-gray-700 text-right">${Number(product.SUC ?? 0).toFixed(3)}</td>
      <td class="px-2 py-3 text-sm text-slate-400">${escapeHtml(product.RU || '')}</td>
      <td class="px-2 py-3 text-sm text-slate-400 text-right">${Number(product.RUC ?? 0).toFixed(3)}</td>
      <td class="px-2 py-3"><input type="number" class="qty-input w-24 px-2 py-1 border border-gray-300 rounded text-black" min="0" value="1"></td>
      <td class="px-2 py-3 sub-total text-right">0.00</td>
      <td class="px-2 py-3"><input type="text" class="comment-input w-full px-2 py-1 border border-gray-300 rounded" placeholder="Optional comment"></td>
      <td class="px-2 py-3"><button class="delete-row bg-slate-100 border border-slate-500 text-black font-medium hover:bg-red-600 hover:border-red-600 hover:text-white px-2 py-1 rounded">Remove</button></td>
    `;
    tbody.appendChild(row);

    // Events
    const deleteBtn = row.querySelector('.delete-row');
    if(deleteBtn) deleteBtn.addEventListener('click', () => { row.remove(); calculateAllCosts(); });

    const qtyInput = row.querySelector('.qty-input');
    if(qtyInput) qtyInput.addEventListener('input', () => calculateSubtotal(row));

    calculateSubtotal(row);
  }

  // --- Calculation helpers (compatible with recipe_coster.js)
  function calculateSubtotal(row) {
    // Column order: 0 Sup |1 Ing |2 PU |3 SU |4 SUC |5 RU |6 RUC |7 Qty |8 SubTotal |9 Comment |10 Actions
    const ruc = parseFloat(row.cells[6].textContent) || 0;
    const qty = parseFloat(row.cells[7].querySelector('.qty-input')?.value) || 0;
    const sub = ruc * qty;
    row.cells[8].textContent = sub.toFixed(2);
    calculateAllCosts();
  }

  function calculateAllCosts() {
    // Dispatch a custom event so recipe_coster.js (if present) can react and recompute totals
    document.dispatchEvent(new CustomEvent('ingredients:recalculate'));
  }

  function saveIngredients() {
    if(!tbody) return;

    const rows = Array.from(tbody.querySelectorAll('tr'));
    const recipePreviewBody  = document.getElementById('recipe-preview-body');
    const costingPreviewBody = document.getElementById('costing-preview-body');

    if (recipePreviewBody) recipePreviewBody.innerHTML = '';
    if (costingPreviewBody) costingPreviewBody.innerHTML = '';

    rows.forEach(row => {
      const supplier    = row.cells[0].textContent.trim();
      const ingredient  = row.cells[1].textContent.trim(); // Short name from modal
      const fullName    = row.dataset.fullName || ingredient; // Full name from dataset
      const pu          = row.cells[2].textContent.trim();
      const su          = row.cells[3].textContent.trim();
      const suc         = parseFloat(row.cells[4].textContent) || 0;
      const ru          = row.cells[5].textContent.trim();
      const ruc         = parseFloat(row.cells[6].textContent) || 0;
      const qty         = parseFloat(row.cells[7].querySelector('.qty-input')?.value) || 0;
      const subTotal    = parseFloat(row.cells[8].textContent) || 0;
      const comment     = row.cells[9].querySelector('.comment-input')?.value?.trim() || '';

      if (recipePreviewBody) {
        const tr = document.createElement('tr');
        tr.className = 'text-black text-default';
        tr.innerHTML = `<td class="p-2">${escapeHtml(extractShortName(fullName))}</td>
                        <td class="p-2">${escapeHtml(ru)}</td>
                        <td class="p-2">${qty}</td>
                        <td class="p-2"></td>`;
        recipePreviewBody.appendChild(tr);
      }

      if (costingPreviewBody) {
        const tr = document.createElement('tr');
        tr.innerHTML = `<td class="p-2">${escapeHtml(supplier)}</td>
                        <td class="p-2">${escapeHtml(fullName)}</td>
                        <td class="p-2 schema-hidden">${escapeHtml(pu)}</td>
                        <td class="p-2 schema-hidden">${escapeHtml(su)}</td>
                        <td class="p-2 schema-hidden">${suc.toFixed(3)}</td>
                        <td class="p-2">${escapeHtml(ru)}</td>
                        <td class="p-2">${ruc.toFixed(3)}</td>
                        <td class="p-2">${qty}</td>
                        <td class="p-2">${subTotal.toFixed(2)}</td>
                        <td class="p-2">${escapeHtml(comment)}</td>`;
        costingPreviewBody.appendChild(tr);
      }
    });

    // Bubble an event for any external handlers
    document.dispatchEvent(new CustomEvent('ingredients:saved'));
    closeModal();
  }

  // utils
  function escapeHtml(s) {
    return String(s)
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;')
      .replaceAll("'", '&#39;');
  }
});
