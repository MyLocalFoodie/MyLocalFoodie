/**
 * Recipe Coster System
 * Handles recipe calculations, ingredient management, and UI updates
 * Version: 3.0.0 - Schema-aligned (PU, SU, SUC, RU, RUC), fixed tab logic, robust preview mirroring
 */

(function () {
  'use strict';

  // ----- Column indices (ingredients modal table) -----
  const COL = {
    SUPPLIER: 0,
    INGREDIENT: 1,
    PU: 2,
    SU: 3,
    SUC: 4,
    RU: 5,
    RUC: 6,
    QTY: 7,
    SUBTOTAL: 8,
    COMMENTS: 9,
    ACTIONS: 10
  };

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

  document.addEventListener('DOMContentLoaded', initializeRecipeCoster);

  function initializeRecipeCoster() {
    // Tab navigation
    const recipeTabButton  = byId('recipeTabButton');
    const costingTabButton = byId('costingTabButton');
    const recipeTab        = byId('recipe');
    const costingTab       = byId('costing');

    if (recipeTabButton && costingTabButton && recipeTab && costingTab) {
      recipeTabButton.addEventListener('click', () => switchTab(recipeTab, recipeTabButton, costingTabButton, costingTab));
      costingTabButton.addEventListener('click', () => switchTab(costingTab, costingTabButton, recipeTabButton, recipeTab));
      // Start on Recipe Tab by default
      switchTab(recipeTab, recipeTabButton, costingTabButton, costingTab);
    }

    // Inputs + dynamic calcs
    setupRecipeInputs();
    setupDynamicCalculations();
    setupSaveValidation();

    // Expose save handler (invoked by modal Save button)
    window.saveIngredients = saveIngredients;

    // Listen for inline edits on the modal table to maintain live subtotals & totals
    wireModalTableLiveCalcs();
  }

  /**
   * Switch between the Recipe and Costing tabs (fully hide inactive, update ARIA).
   */
  function switchTab(activeTab, activeButton, inactiveButton, inactiveTab) {
    if (!activeTab || !activeButton || !inactiveButton || !inactiveTab) return;

    // visibility
    activeTab.classList.remove('hidden');
    inactiveTab.classList.add('hidden');

    // ARIA
    activeButton.setAttribute('aria-selected', 'true');
    inactiveButton.setAttribute('aria-selected', 'false');

    // subtle styling parity with your template
    activeButton.classList.remove('bg-transparent');
    inactiveButton.classList.add('bg-transparent');
  }

  /**
   * Setup event listeners for main recipe inputs → live mirroring in previews.
   */
  function setupRecipeInputs() {
    const titleInput = byId('title');
    const descriptionInput = byId('description');
    const foodCostInput = byId('food-cost-input');
    const wastageInput = byId('wastage-input');
    const yieldInput = byId('yield-input');

    if (titleInput) {
      titleInput.addEventListener('input', (e) => updatePreview(e.target, 'recipe-title', 'costing-title'));
    }
    if (descriptionInput) {
      descriptionInput.addEventListener('input', (e) => updatePreview(e.target, 'recipe-description'));
    }

    // Cost breakdown reacts to these
    [foodCostInput, wastageInput, yieldInput].forEach(el => {
      if (!el) return;
      el.addEventListener('input', calculateAllCosts);
    });

    // initial paint
    updatePreview(titleInput, 'recipe-title', 'costing-title');
    updatePreview(descriptionInput, 'recipe-description');
    calculateAllCosts();
  }

  /**
   * Update text in preview(s). If a second target (e.g. costing title) is provided, update both.
   */
  function updatePreview(input, targetId, targetId2) {
    if (!input) return;
    const value = (input.value || '').trim();

    const t1 = byId(targetId);
    if (t1) t1.textContent = value || t1.dataset?.placeholder || '';

    if (targetId2) {
      const t2 = byId(targetId2);
      if (t2) t2.textContent = value || t2.dataset?.placeholder || '';
    }
  }

  /**
   * Connect extra watchers if you add any later.
   */
  function setupDynamicCalculations() {
    // placeholder for additional watchers (kept for parity with your file)
  }

  /**
   * Setup SAVE button validation - only enable when Title AND Description are filled.
   */
  function setupSaveValidation() {
    const title = byId('title');
    const desc  = byId('description');
    const save  = document.querySelector('.btn-save');

    if (!save || !title || !desc) return;

    const enabledClasses  = 'btn-save button-main flex-1 rounded-md border py-2 transition-colors font-medium';
    const disabledClasses = 'btn-save button-plain flex-1 rounded-md py-2 transition-colors';

    function updateSaveButton() {
      const isValid = !!(title.value.trim() && desc.value.trim());
      save.className = isValid ? enabledClasses : disabledClasses;
      save.dataset.enabled = isValid ? '1' : '0';
    }

    // Wire up events
    ['input', 'change', 'blur'].forEach(event => {
      title.addEventListener(event, updateSaveButton);
      desc.addEventListener(event, updateSaveButton);
    });

    // Initial state
    updateSaveButton();

    // Validation on click
    save.addEventListener('click', async (e) => {
      if (save.dataset.enabled !== '1') {
        e.preventDefault();
        alert("please enter 'recipe name' and 'description' to save recipe card");
      } else {
        e.preventDefault();
        await persistRecipe(save);
      }
    });
  }

  async function persistRecipe(saveButton) {
    const payload = buildRecipePayload();

    if (!payload.ingredients.length) {
      alert('Please add ingredients before saving recipe card');
      return;
    }

    const originalLabel = saveButton.textContent;
    saveButton.disabled = true;
    saveButton.textContent = 'Saving...';

    try {
      const response = await fetch('/api/v1/recipes/costing', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json',
          'X-CSRFToken': document.querySelector('meta[name="csrf-token"]')?.content || ''
        },
        credentials: 'same-origin',
        body: JSON.stringify(payload)
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.error || 'Unable to save recipe');
      }

      let message = 'Recipe saved successfully.';
      if (window.RecipePhoto) {
        await window.RecipePhoto.save(data.recipe_id).catch((error) => {
          message = `Your recipe is saved, but the photo isn't. ${error.message} You can add it from the recipe's edit page.`;
        });
      }
      alert(message);
      console.info('Recipe saved', { recipe_id: data.recipe_id });
    } catch (error) {
      console.error('Recipe save failed', error);
      alert(error.message || 'Failed to save recipe. Please try again.');
    } finally {
      saveButton.disabled = false;
      saveButton.textContent = originalLabel;
    }
  }

  function buildRecipePayload() {
    const title = (byId('title')?.value || '').trim();
    const description = (byId('description')?.value || '').trim();
    const tags = JSON.parse(byId('source-tags-hidden')?.value || '[]');
    const instructionsHtml = byId('steps-hidden-input')?.value || '';

    const foodCost = parseFloat((byId('food-cost-input')?.value || '0').replace('%', '')) || 0;
    const wastage = parseFloat((byId('wastage-input')?.value || '0').replace('%', '')) || 0;
    const recipeYield = parseFloat(byId('yield-input')?.value || '0') || 0;

    const rows = Array.from(byId('costings-table-body')?.querySelectorAll('tr') || []);
    const ingredients = rows.map(row => {
      const supplier = getText(row.cells[COL.SUPPLIER]);
      const name = row.dataset?.fullName || getText(row.cells[COL.INGREDIENT]);
      const pu = getText(row.cells[COL.PU]);
      const su = getText(row.cells[COL.SU]);
      const suc = numOrNull(getText(row.cells[COL.SUC]));
      const ru = getText(row.cells[COL.RU]);
      const ruc = readNumericFromCell(row.cells[COL.RUC], '.ruc-input');
      const qty = readNumericFromCell(row.cells[COL.QTY], '.qty-input');
      const subtotal = parseFloat((row.cells[COL.SUBTOTAL]?.textContent || '').replace(/,/g, '')) || 0;
      const commentInp = row.cells[COL.COMMENTS]?.querySelector('.comment-input');

      return {
        supplier,
        name,
        pu,
        su,
        suc,
        ru,
        ruc,
        qty,
        subtotal,
        comments: commentInp ? (commentInp.value || '').trim() : getText(row.cells[COL.COMMENTS])
      };
    });

    return {
      title,
      description,
      tags,
      instructions: instructionsHtml,
      ingredients,
      costing: {
        food_cost_pct: foodCost,
        wastage_pct: wastage,
        recipe_yield: recipeYield,
        recipe_cost: parseFloat(byId('recipe-cost-display')?.textContent || '0') || 0,
        portion_cost: parseFloat(byId('portion-cost-display')?.textContent || '0') || 0,
        menu_value: parseFloat(byId('menu-value-display')?.textContent || '0') || 0,
        revenue: parseFloat(byId('revenue-display')?.textContent || '0') || 0
      }
    };
  }

  /**
   * Live subtotal calculation inside the modal table using RUC × Qty.
   * Works whether SUBTOTAL is pure text or an element with .subtotal-cell.
   */
  function wireModalTableLiveCalcs() {
    const tbody = byId('costings-table-body');
    if (!tbody) return;

    tbody.addEventListener('input', (e) => {
      const t = e.target;
      if (!t) return;

      // recompute on RUC or QTY edits
      const isRuc = t.classList.contains('ruc-input') || isCellInCol(t, COL.RUC);
      const isQty = t.classList.contains('qty-input') || isCellInCol(t, COL.QTY);

      if (isRuc || isQty) {
        const row = t.closest('tr');
        if (row) {
          calculateSubtotal(row);
          document.dispatchEvent(new CustomEvent('ingredients:recalculate'));
        }
      }
    });
  }

  function isCellInCol(el, colIndex) {
    const td = el.closest('td');
    if (!td || !td.parentElement) return false;
    const idx = Array.prototype.indexOf.call(td.parentElement.children, td);
    return idx === colIndex;
  }

  /**
   * Calculate the subtotal for a single row: RUC × Qty.
   * Uses column indices defined in COL above.
   */
  function calculateSubtotal(row) {
    const rucCell = row.cells[COL.RUC];
    const qtyCell = row.cells[COL.QTY];
    const subCell = row.cells[COL.SUBTOTAL];

    const ruc = readNumericFromCell(rucCell, '.ruc-input');
    const qty = readNumericFromCell(qtyCell, '.qty-input');

    const subTotal = (isFinite(ruc) ? ruc : 0) * (isFinite(qty) ? qty : 0);
    writeSubtotal(subCell, subTotal);

    // also keep the overall totals fresh
    calculateAllCosts();
  }

  function readNumericFromCell(cell, inputSelector) {
    if (!cell) return NaN;
    const input = cell.querySelector(inputSelector || 'input');
    const raw = input ? input.value : cell.textContent;
    const n = parseFloat(String(raw).replace(/,/g, ''));
    return isFinite(n) ? n : NaN;
  }

  function writeSubtotal(cell, value) {
    if (!cell) return;
    const tgt = cell.querySelector('.subtotal-cell');
    const out = isFinite(value) ? value.toFixed(2) : '';
    if (tgt) tgt.textContent = out;
    else cell.textContent = out;
  }

  /**
   * Recalculate overall cost breakdown (top container in Costing tab).
   * Sums subtotals from the modal table (source of truth).
   */
  function calculateAllCosts() {
    const tbody = byId('costings-table-body');
    const rows = tbody ? tbody.querySelectorAll('tr') : [];
    let totalCost = 0;

    rows.forEach(row => {
      const subCell = row.cells[COL.SUBTOTAL];
      const val = subCell ? parseFloat((subCell.querySelector('.subtotal-cell')?.textContent || subCell.textContent || '').replace(/,/g, '')) : 0;
      totalCost += isFinite(val) ? val : 0;
    });

    // Inputs
    const foodCostInput = byId('food-cost-input');
    const wastageInput  = byId('wastage-input');
    const yieldInput    = byId('yield-input');

    const foodCost = parseFloat((foodCostInput?.value || '').replace('%','')) || 0; // 30 -> 30%
    const wastage  = parseFloat((wastageInput?.value  || '').replace('%','')) || 0; // 5 -> 5%
    const yieldVal = parseFloat((yieldInput?.value    || '')) || 1;                  // 10 portions

    const adjustedCost = totalCost * (1 + (wastage / 100));
    const portionCost  = yieldVal > 0 ? adjustedCost / yieldVal : 0;
    const menuValue    = foodCost > 0 ? (portionCost / (foodCost / 100)) : 0;
    const revenue      = menuValue * yieldVal - adjustedCost;

    updateCostDisplays(adjustedCost, portionCost, menuValue, revenue);

    // Mirror % and yield in the summary widgets
    const foodCostDisplay = byId('food-cost-display');
    const wastageDisplay  = byId('wastage-display');
    const recipeYieldDisplay = byId('recipe-yield-display');
    if (foodCostDisplay)   foodCostDisplay.textContent   = `${foodCost}%`;
    if (wastageDisplay)    wastageDisplay.textContent    = `${wastage}%`;
    if (recipeYieldDisplay)recipeYieldDisplay.textContent = `${yieldVal}`;
  }

  function updateCostDisplays(adjustedCost, portionCost, menuValue, revenue) {
    const recipeCostDisplay  = byId('recipe-cost-display');
    const portionCostDisplay = byId('portion-cost-display');
    const menuValueDisplay   = byId('menu-value-display');
    const revenueDisplay     = byId('revenue-display');

    if (recipeCostDisplay)   recipeCostDisplay.textContent   = adjustedCost.toFixed(2);
    if (portionCostDisplay)  portionCostDisplay.textContent  = portionCost.toFixed(2);
    if (menuValueDisplay)    menuValueDisplay.textContent    = menuValue.toFixed(2);
    if (revenueDisplay)      revenueDisplay.textContent      = revenue.toFixed(2);
  }

  /**
   * Save the data from the modal table into the right-panel previews (Recipe + Costing).
   * - Costing preview includes hidden PU/SU/SUC; visible RU/RUC/Qty/SubTotal/Comments/Actions.
   * - Recipe preview shows Ingredient, Unit (=RU), Qty, Mise (populated by steps modal).
   */
  function saveIngredients() {
    const modalBody = byId('costings-table-body');
    if (!modalBody) {
      if (typeof window.closeIngredientsModal === 'function') window.closeIngredientsModal();
      return;
    }

    const recipePreviewBody  = byId('recipe-preview-body');
    const costingPreviewBody = byId('costing-preview-body');
    if (recipePreviewBody)  recipePreviewBody.innerHTML  = '';
    if (costingPreviewBody) costingPreviewBody.innerHTML = '';

    const rows = modalBody.querySelectorAll('tr');
    rows.forEach(row => {
      const supplier      = getText(row.cells[COL.SUPPLIER]);
      const ingredientRaw = getText(row.cells[COL.INGREDIENT]);
      const fullName      = row.dataset?.fullName || ingredientRaw;
      const ingredient    = extractShortName(fullName);
      const PU            = getText(row.cells[COL.PU]);
      const SU         = getText(row.cells[COL.SU]);
      const SUC        = numOrNull(getText(row.cells[COL.SUC]));
      const RU         = getText(row.cells[COL.RU]);
      const RUC        = readNumericFromCell(row.cells[COL.RUC], '.ruc-input');
      const QTY        = readNumericFromCell(row.cells[COL.QTY], '.qty-input');
      const SUBTOTAL   = parseFloat((row.cells[COL.SUBTOTAL]?.textContent || '').replace(/,/g, '')) || ((isFinite(RUC)?RUC:0) * (isFinite(QTY)?QTY:0));
      const commentInp = row.cells[COL.COMMENTS]?.querySelector('.comment-input');
      const COMMENTS   = commentInp ? (commentInp.value || '').trim() : getText(row.cells[COL.COMMENTS]);

      // Costing preview row
      if (costingPreviewBody) {
        const trOut = document.createElement('tr');
        trOut.innerHTML = `
          <td class="border border-gray-200 p-2 text-left">${esc(supplier)}</td>
          <td class="border border-gray-200 p-2 text-left">${esc(fullName)}</td>
          <td class="border border-gray-200 p-2 text-center schema-hidden">${esc(PU)}</td>
          <td class="border border-gray-200 p-2 text-center schema-hidden">${esc(SU)}</td>
          <td class="border border-gray-200 p-2 text-center schema-hidden">${isFinite(SUC) ? SUC.toFixed(4) : ''}</td>
          <td class="border border-gray-200 p-2 text-center ru">${esc(RU)}</td>
          <td class="border border-gray-200 p-2 text-center">${isFinite(RUC) ? RUC.toFixed(6) : ''}</td>
          <td class="border border-gray-200 p-2 text-center">${isFinite(QTY) ? QTY : ''}</td>
          <td class="border border-gray-200 p-2 text-right">${SUBTOTAL.toFixed(2)}</td>
          <td class="border border-gray-200 p-2 text-left">${esc(COMMENTS)}</td>
          <td class="border border-gray-200 p-2 text-center"><!-- actions (preview) --></td>
        `;
        costingPreviewBody.appendChild(trOut);
      }

      // Recipe preview row
      if (recipePreviewBody) {
        const trR = document.createElement('tr');
        trR.innerHTML = `
          <td class="p-2">${esc(ingredient)}</td>
          <td class="p-2">${esc(RU)}</td>
          <td class="p-2">${isFinite(QTY) ? QTY : ''}</td>
          <td class="p-2"><!-- MISE EN PLACE via steps modal --></td>
        `;
        recipePreviewBody.appendChild(trR);
      }
    });

    // Update headline widgets (title/desc/%/yield)
    mirrorBasicsToPreview();

    // Notify: recompute totals & normalize table shapes
    document.dispatchEvent(new CustomEvent('ingredients:recalculate'));
    document.dispatchEvent(new CustomEvent('ingredients:saved'));

    // Close modal
    if (typeof window.closeIngredientsModal === 'function') window.closeIngredientsModal();
  }

  function mirrorBasicsToPreview() {
    const titleInput = byId('title');
    const descriptionInput = byId('description');

    updatePreview(titleInput, 'recipe-title', 'costing-title');
    updatePreview(descriptionInput, 'recipe-description');

    calculateAllCosts();
  }

  // ----- Utilities -----
  function byId(id) { return document.getElementById(id); }

  function getText(cell) {
    if (!cell) return '';
    const el = cell.querySelector('input, textarea, select');
    return (el ? el.value : cell.textContent || '').trim();
  }

  function numOrNull(v) {
    const n = parseFloat(String(v).replace(/,/g, ''));
    return isFinite(n) ? n : null;
  }

  function esc(s) {
    return String(s)
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;')
      .replaceAll("'", '&#39;');
  }

  /**
   * Hide an element by adding the 'hidden' class.
   * (kept to preserve original exported API)
   */
  window.hideElementById = function hideElementById(id) {
    const el = byId(id);
    if (el) el.classList.add('hidden');
  };

  /**
   * Debounce utility.
   * (kept to preserve original exported API)
   */
  window.debounce = function debounce(func, wait) {
    let timeout;
    return function (...args) {
      clearTimeout(timeout);
      timeout = setTimeout(() => func.apply(this, args), wait);
    };
  };

})();
