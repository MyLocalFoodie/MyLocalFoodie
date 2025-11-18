/* calculate_subtotal.js
 * Production-ready subtotal calculator with dual compatibility:
 * 1) Preferred (schema-aligned):  SubTotal = RUC × Qty  using .ruc-input and .qty-input
 * 2) Legacy fallback:             SubTotal = measure × cost × units using .measure, .cost, .units
 *
 * Also listens to:
 * - DOMContentLoaded
 * - input events on relevant fields (event delegation)
 * - Custom events: 'ingredients:recalculate', 'ingredients:saved'
 */

(function () {
  'use strict';

  // ---- Configuration (selectors). Adjust if your table IDs differ.
  const TABLE_BODY_SELECTOR = '#costings-table-body, table tbody';
  const SUBTOTAL_TARGETS = [
    '.sub-total',          // text cell (schema-aligned table)
    '.subtotal',           // legacy cell class
    '.sub-total-input',    // disabled input used in modal
    '.subtotal-cell'       // legacy class name in product_search.js table
  ];

  // Helper: return numeric value from either an input's value or a cell's text
  function getNumeric(el) {
    if (!el) return NaN;
    if (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA') {
      return parseFloat(el.value.replace(/,/g, ''));
    }
    return parseFloat((el.textContent || '').replace(/,/g, ''));
  }

  function setSubtotal(row, value) {
    // Try common targets in order
    for (const sel of SUBTOTAL_TARGETS) {
      const cell = row.querySelector(sel);
      if (!cell) continue;

      if (cell.tagName === 'INPUT') {
        cell.value = isFinite(value) ? value.toFixed(2) : '';
        return;
      }
      cell.textContent = isFinite(value) ? value.toFixed(2) : '';
      return;
    }
    // If nothing matched, no-op (keeps script resilient across templates)
  }

  function pickPreferredModel(row) {
    // Prefer schema-aligned inputs if present
    const rucInput = row.querySelector('.ruc-input');
    const qtyInput = row.querySelector('.qty-input');
    if (rucInput || qtyInput) return 'schema';

    // Else fallback to legacy triplet classes
    const hasLegacy = row.querySelector('.measure, .cost, .units');
    if (hasLegacy) return 'legacy';

    // Unknown; default to schema (it’s the current standard)
    return 'schema';
  }

  function computeSchema(row) {
    // Accept either inputs or text cells for RUC & Qty
    // RUC can be in:
    //   - visible input: .ruc-input
    //   - visible cell:  7th col text (already copied) -> use selector '.ruc' first if present
    let ruc =
      getNumeric(row.querySelector('.ruc-input')) ||
      getNumeric(row.querySelector('.ruc')) ||
      NaN;

    // Qty
    let qty =
      getNumeric(row.querySelector('.qty-input')) ||
      getNumeric(row.querySelector('.qty')) ||
      NaN;

    // If both are NaN, allow a second chance by scanning obvious cells
    if (!isFinite(ruc)) {
      // try 7th cell (index 6) commonly used for RUC text
      const c = row.cells && row.cells[6];
      if (c) ruc = getNumeric(c);
    }
    if (!isFinite(qty)) {
      // try 8th cell (index 7) input
      const c = row.cells && row.cells[7];
      if (c) qty = getNumeric(c.querySelector('input')) || getNumeric(c);
    }

    if (isFinite(ruc) && isFinite(qty)) return ruc * qty;
    return NaN;
  }

  function computeLegacy(row) {
    const measureEl = row.querySelector('.measure');
    const costEl    = row.querySelector('.cost');
    const unitsEl   = row.querySelector('.units');

    const measure = getNumeric(measureEl);
    const cost    = getNumeric(costEl);
    const units   = getNumeric(unitsEl);

    if (isFinite(measure) && isFinite(cost) && isFinite(units)) {
      return measure * cost * units;
    }
    return NaN;
  }

  /**
   * Public: update subtotal for a given row element
   */
  function updateSubtotal(row) {
    if (!row) return;

    let subtotal;
    const model = pickPreferredModel(row);

    if (model === 'schema') {
      subtotal = computeSchema(row);
      // If schema missing values, try legacy as a graceful fallback
      if (!isFinite(subtotal)) subtotal = computeLegacy(row);
    } else {
      subtotal = computeLegacy(row);
      // If legacy missing values, try schema (mixed tables)
      if (!isFinite(subtotal)) subtotal = computeSchema(row);
    }

    if (isFinite(subtotal)) setSubtotal(row, subtotal);
    else setSubtotal(row, NaN);
  }

  /**
   * Public: recompute subtotals for all rows
   */
  function recalcAll() {
    const tbodies = document.querySelectorAll(TABLE_BODY_SELECTOR);
    tbodies.forEach(tbody => {
      const rows = tbody.querySelectorAll('tr');
      rows.forEach(updateSubtotal);
    });
  }

  // ---- Event wiring

  // Initial run on DOM ready
  document.addEventListener('DOMContentLoaded', recalcAll);

  // Recalculate on relevant input changes (delegated)
  document.addEventListener('input', function (e) {
    const target = e.target;
    if (!target) return;

    // Relevant classes in either schema or legacy tables
    const relevant =
      target.classList.contains('ruc-input') ||
      target.classList.contains('qty-input') ||
      target.classList.contains('measure') ||
      target.classList.contains('cost') ||
      target.classList.contains('units');

    if (!relevant) return;

    const row = target.closest('tr');
    if (row) {
      updateSubtotal(row);
      // Notify any listeners (e.g., totals recalculators)
      document.dispatchEvent(new CustomEvent('ingredients:recalculate'));
    }
  });

  // Custom events already used elsewhere in your app
  document.addEventListener('ingredients:recalculate', recalcAll);
  document.addEventListener('ingredients:saved', recalcAll);

  // Optional: observe row additions/removals and recompute
  const root = document.querySelector(TABLE_BODY_SELECTOR)?.closest('table') || document.body;
  const mo = new MutationObserver((mutations) => {
    for (const m of mutations) {
      if (m.type === 'childList' && (m.addedNodes.length || m.removedNodes.length)) {
        // Only recompute for added rows; removed rows don’t need work
        m.addedNodes.forEach(node => {
          if (node.nodeType === 1) {
            if (node.matches('tr')) updateSubtotal(node);
            // If a whole tbody got added
            node.querySelectorAll?.('tr').forEach(updateSubtotal);
          }
        });
        // Keep totals in sync
        document.dispatchEvent(new CustomEvent('ingredients:recalculate'));
      }
    }
  });
  mo.observe(root, { childList: true, subtree: true });

  // Expose a minimal API globally (useful for external triggers)
  window.updateSubtotal = updateSubtotal;
  window.recalcAllSubtotals = recalcAll;
})();
