// product_search.js
// Full-featured product search & table population (schema-aligned: PU, SU, SUC, RU, RUC)
// Works with API pagination payloads: { items, page, per_page, pages, total }

document.addEventListener('DOMContentLoaded', function () {
  initializeSupplierSearch();
  initializeProductSearch();
  initializeTableFunctionality();
  fetchAllSuppliers();
});

/**
 * Initializes the supplier search functionality
 * Allows searching and selecting suppliers from dropdown
 */
function initializeSupplierSearch() {
  const supplierInput = document.getElementById('supplier-search');
  const supplierList = document.getElementById('supplier-list');
  if (!supplierInput || !supplierList) return;

  supplierInput.addEventListener('input', async function () {
    const query = this.value.trim();

    if (query.length > 0) {
      try {
        // UPDATED: suppliers endpoint uses ?search=
        const resp = await fetch(`/api/v1/product-search/suppliers?search=${encodeURIComponent(query)}`, {
          headers: { 'Accept': 'application/json' }
        });
        if (!resp.ok) throw new Error('Network response was not ok');
        const data = await resp.json();
        const suppliers = Array.isArray(data?.items) ? data.items : data;

        supplierList.innerHTML = suppliers.map(s =>
          `<li class="p-2 hover:bg-gray-200 cursor-pointer">${escapeHtml(s)}</li>`
        ).join('');

        supplierList.classList.remove('hidden');
        supplierInput.classList.add('text-black');
      } catch (error) {
        console.error('Error fetching suppliers:', error);
      }
    } else {
      supplierList.classList.add('hidden');
      supplierInput.classList.remove('text-black');
    }
  });

  supplierList.addEventListener('click', function (event) {
    if (event.target.tagName === 'LI') {
      const value = event.target.textContent;
      supplierInput.value = value;
      supplierInput.classList.add('text-black');
      supplierList.classList.add('hidden');
      filterTableBySupplier(value);

      // If a product query exists, re-run search scoped to this supplier
      const productInput = document.getElementById('product-search-part2');
      if (productInput && productInput.value.trim().length >= 2) {
        searchProductsWithSupplier(productInput.value.trim(), value);
      }
    }
  });
}

/**
 * Initializes the product search functionality
 * Enhanced to support supplier filtering and debounce
 */
function initializeProductSearch() {
  const productInput = document.getElementById('product-search-part2');
  let searchTimeout;
  if (!productInput) return;

  productInput.addEventListener('input', function () {
    clearTimeout(searchTimeout);
    const query = this.value.trim();
    searchTimeout = setTimeout(async () => {
      const supplierInput = document.getElementById('supplier-search');
      const supplierFilter = supplierInput ? supplierInput.value.trim() : '';

      if (query.length >= 2) {
        searchProductsWithSupplier(query, supplierFilter);
      } else if (query.length === 0 && supplierFilter) {
        // If query cleared but supplier selected, show supplier's products
        searchProductsWithSupplier('', supplierFilter);
      }
    }, 300);
  });
}

/**
 * Fetches all suppliers for the dropdown (first-load convenience)
 */
function fetchAllSuppliers() {
  fetch('/api/v1/product-search/suppliers', { headers: { 'Accept': 'application/json' } })
    .then(response => {
      if (!response.ok) throw new Error('Network response was not ok');
      return response.json();
    })
    .then(data => {
      const items = Array.isArray(data?.items) ? data.items : data;
      const supplierList = document.getElementById('supplier-list');
      if (supplierList) {
        const allSuppliers = items.map(s =>
          `<li class="p-2 hover:bg-gray-200 cursor-pointer">${escapeHtml(s)}</li>`
        ).join('');
        const allOption = `<li class="p-2 hover:bg-gray-200 cursor-pointer font-bold">ALL SUPPLIERS</li>`;
        supplierList.innerHTML = allOption + allSuppliers;
      }
    })
    .catch(error => {
      console.error('Error fetching suppliers:', error);
    });
}

/**
 * Search products with optional supplier filtering.
 * API supports ?query=… and we pass supplier=… for forward-compat.
 * Additionally, we filter client-side if supplier is specified.
 */
function searchProductsWithSupplier(query, supplier = '') {
  let url = `/api/v1/product-search/search?query=${encodeURIComponent(query)}`;
  if (supplier && supplier !== 'ALL SUPPLIERS') {
    url += `&supplier=${encodeURIComponent(supplier)}`; // harmless if server ignores; useful if supported
  }

  fetch(url, { headers: { 'Accept': 'application/json' } })
    .then(response => {
      if (!response.ok) throw new Error('Network response was not ok');
      return response.json();
    })
    .then(payload => {
      const items = Array.isArray(payload?.items) ? payload.items : (Array.isArray(payload) ? payload : []);
      const filtered = (supplier && supplier !== 'ALL SUPPLIERS')
        ? items.filter(p => (p.SUPPLIER || '').toLowerCase() === supplier.toLowerCase())
        : items;
      displaySearchResults(filtered);
    })
    .catch(error => {
      console.error('Error searching products with supplier filter:', error);
    });
}

/**
 * Display search results in the table.
 * Rebuilds the table with schema-aligned inputs.
 */
function displaySearchResults(products) {
  const tableBody = document.getElementById('costings-table-body');
  if (!tableBody) return;

  tableBody.innerHTML = ''; // Clear

  products.forEach(product => {
    const row = createTableRow(product);
    tableBody.appendChild(row);
  });

  // Append a few empty rows for quick manual entry
  for (let i = 0; i < 3; i++) {
    tableBody.appendChild(createEmptyRow());
  }

  // After rebuild, trigger a totals recompute (if listeners exist)
  document.dispatchEvent(new CustomEvent('ingredients:recalculate'));
}

/**
 * Creates a table row for a product aligned to the schema columns:
 * Supplier | Ingredient | PU | SU | SUC | RU | RUC | Qty | Subtotal | Comments | Actions
 */
function createTableRow(product) {
  const p = normalizeProduct(product);

  const row = document.createElement('tr');
  row.className = 'supplier-row border-b border-gray-200';
  row.innerHTML = `
    <td class="px-4 py-2 supplier-name">
      <input type="text" value="${escapeHtml(p.SUPPLIER)}" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 form-control">
    </td>
    <td class="px-6 py-2 ingredient-name">
      <input type="text" value="${escapeHtml(p.INGREDIENT)}" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 form-control">
    </td>

    <td class="px-2 py-2 pu">
      <input type="text" value="${escapeHtml(p.PU)}" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 form-control small-width">
    </td>
    <td class="px-2 py-2 su">
      <input type="text" value="${escapeHtml(p.SU)}" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 form-control small-width">
    </td>
    <td class="px-2 py-2 suc">
      <input type="number" value="${p.SUC ?? ''}" step="0.000001" min="0" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 suc-input form-control small-width">
    </td>
    <td class="px-2 py-2 ru">
      <input type="text" value="${escapeHtml(p.RU)}" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 form-control small-width">
    </td>
    <td class="px-2 py-2 ruc">
      <input type="number" value="${p.RUC ?? ''}" step="0.000001" min="0" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 ruc-input form-control small-width">
    </td>

    <td class="px-2 py-2 qty">
      <input type="number" min="0" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 qty-input form-control small-width" value="1">
    </td>
    <td class="px-6 py-2 subtotal font-medium subtotal-cell">0.00</td>
    <td class="px-5 py-2 comments">
      <input type="text" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 comment-input form-control">
    </td>
    <td class="px-4 py-2 actions">
      <button type="button" class="px-3 py-1 text-red-600 hover:text-red-800 transition-colors delete-ingredient" aria-label="Delete row">
        <i class="fas fa-trash-alt"></i>
      </button>
    </td>
  `;

  // Initial subtotal
  updateRowSubtotal(row);
  return row;
}

/**
 * Creates an empty table row with schema-aligned inputs
 */
function createEmptyRow() {
  const row = document.createElement('tr');
  row.className = 'supplier-row border-b border-gray-200';
  row.innerHTML = `
    <td class="px-4 py-2 supplier-name">
      <input type="text" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 form-control">
    </td>
    <td class="px-6 py-2 ingredient-name">
      <input type="text" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 form-control">
    </td>

    <td class="px-2 py-2 pu">
      <input type="text" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 form-control small-width">
    </td>
    <td class="px-2 py-2 su">
      <input type="text" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 form-control small-width">
    </td>
    <td class="px-2 py-2 suc">
      <input type="number" step="0.000001" min="0" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 suc-input form-control small-width">
    </td>
    <td class="px-2 py-2 ru">
      <input type="text" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 form-control small-width">
    </td>
    <td class="px-2 py-2 ruc">
      <input type="number" step="0.000001" min="0" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 ruc-input form-control small-width">
    </td>

    <td class="px-2 py-2 qty">
      <input type="number" min="0" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 qty-input form-control small-width" value="1">
    </td>
    <td class="px-6 py-2 subtotal font-medium subtotal-cell">0.00</td>
    <td class="px-5 py-2 comments">
      <input type="text" class="w-full px-2 py-1 border border-gray-300 rounded focus:outline-none focus:ring-1 focus:ring-purple-600 comment-input form-control">
    </td>
    <td class="px-4 py-2 actions">
      <button type="button" class="px-3 py-1 text-red-600 hover:text-red-800 transition-colors delete-ingredient" aria-label="Delete row">
        <i class="fas fa-trash-alt"></i>
      </button>
    </td>
  `;
  // Initial subtotal
  updateRowSubtotal(row);
  return row;
}

/**
 * Initialize table functionality (subtotal calculation, deletion)
 */
function initializeTableFunctionality() {
  const tableBody = document.getElementById('costings-table-body');
  if (!tableBody) return;

  // Subtotal recalculation on RUC or Qty input
  tableBody.addEventListener('input', function (e) {
    if (e.target.classList.contains('ruc-input') ||
        e.target.classList.contains('qty-input')) {
      updateRowSubtotal(e.target.closest('tr'));
      document.dispatchEvent(new CustomEvent('ingredients:recalculate'));
    }
  });

  // Delete functionality (clear row)
  tableBody.addEventListener('click', function (e) {
    if (e.target.classList.contains('delete-ingredient') ||
        e.target.closest('.delete-ingredient')) {
      const row = e.target.closest('tr');
      clearRow(row);
      document.dispatchEvent(new CustomEvent('ingredients:recalculate'));
    }
  });
}

/**
 * Updates the subtotal for a row based on RUC × Qty (schema-aligned)
 */
function updateRowSubtotal(row) {
  const rucEl = row.querySelector('.ruc-input');
  const qtyEl = row.querySelector('.qty-input');

  const ruc = parseFloat(rucEl?.value) || 0;
  const qty = parseFloat(qtyEl?.value) || 0;
  const subtotal = ruc * qty;

  const subCell = row.querySelector('.subtotal-cell');
  if (subCell) subCell.textContent = subtotal.toFixed(2);
}

/**
 * Clears a row (sets all inputs to empty and resets subtotal)
 */
function clearRow(row) {
  row.querySelectorAll('input').forEach(input => input.value = '');
  const subCell = row.querySelector('.subtotal-cell');
  if (subCell) subCell.textContent = '0.00';
}

/**
 * Filters the table rows by supplier, handling "ALL SUPPLIERS"
 */
function filterTableBySupplier(supplier) {
  const tableBody = document.getElementById('costings-table-body');
  if (!tableBody) return;

  const rows = tableBody.querySelectorAll('tr');

  if (supplier === 'ALL SUPPLIERS') {
    rows.forEach(row => row.classList.remove('hidden'));
    return;
  }

  rows.forEach(row => {
    const supplierInput = row.querySelector('.supplier-name input');
    if (supplierInput && supplierInput.value && supplierInput.value !== supplier) {
      row.classList.add('hidden');
    } else {
      row.classList.remove('hidden');
    }
  });
}

/** Normalize incoming product to canonical schema fields used in UI. */
function normalizeProduct(product) {
  return {
    SUPPLIER: product.SUPPLIER ?? product.supplier ?? '',
    INGREDIENT: product.INGREDIENT ?? product.ingredient ?? product.name ?? '',
    PU: product.PU ?? product.UNIT ?? '',
    SU: product.SU ?? '',
    SUC: product.SUC ?? product.UNIT_COST ?? null,
    RU: product.RU ?? '',
    RUC: product.RUC ?? null
  };
}

/** Basic HTML escape */
function escapeHtml(s) {
  return String(s)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}
