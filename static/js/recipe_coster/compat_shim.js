// static/js/recipe_coster/compat_shim.js
(function(){
  'use strict';

  // ---------- Modal helpers ----------
  function openIngredientsModal() {
    var m = document.getElementById('ingredients-modal');
    if (!m) return;
    m.classList.remove('hidden');
    // close on backdrop click
    m.addEventListener('click', function(e){
      if (e.target === m) closeIngredientsModal();
    }, { once:true });
    // close on ESC
    document.addEventListener('keydown', escClose, { once:true });
  }
  function escClose(e){ if (e.key === 'Escape') closeIngredientsModal(); }
  window.openIngredientsModal = openIngredientsModal;

  function closeIngredientsModal() {
    var m = document.getElementById('ingredients-modal');
    if (m) m.classList.add('hidden');
  }
  window.closeIngredientsModal = closeIngredientsModal;

  // Wire the "ADD INGREDIENTS" button (id=openIngredientsModal)
  document.addEventListener('DOMContentLoaded', function(){
    var btn = document.getElementById('openIngredientsModal');
    if (btn) btn.addEventListener('click', openIngredientsModal);

    // ---------- Tabs: robust toggle ----------
    var recipeBtn  = document.getElementById('recipeTabButton');
    var costingBtn = document.getElementById('costingTabButton');
    var recipeTab  = document.getElementById('recipe');
    var costingTab = document.getElementById('costing');

    function showTab(activeBtn, activeTab, inactiveBtn, inactiveTab) {
      // show active
      if (activeTab)  activeTab.classList.remove('hidden');
      if (inactiveTab)inactiveTab.classList.add('hidden');

      // aria + pressed styles
      if (activeBtn)  { activeBtn.setAttribute('aria-selected','true');  activeBtn.classList.remove('bg-transparent'); }
      if (inactiveBtn){ inactiveBtn.setAttribute('aria-selected','false'); inactiveBtn.classList.add('bg-transparent'); }
    }

    if (recipeBtn && costingBtn && recipeTab && costingTab) {
      recipeBtn.addEventListener('click', function(){ showTab(recipeBtn, recipeTab, costingBtn, costingTab); });
      costingBtn.addEventListener('click', function(){ showTab(costingBtn, costingTab, recipeBtn, recipeTab); });
      // default to Recipe tab
      showTab(recipeBtn, recipeTab, costingBtn, costingTab);
    }

    // ---------- Normalize costing preview rows after save ----------
    // Your recipe_coster.js already builds preview rows; we only append hidden schema cells if missing.
    document.addEventListener('ingredients:saved', function(){
      try { normalizeCostingPreviewRows(); } catch(e){ console.error(e); }
    });

    function normalizeCostingPreviewRows(){
      var previewBody = document.getElementById('costing-preview-body');
      if (!previewBody) return;

      // For each row, ensure hidden PU/SU/SUC cells exist in the expected positions:
      // Header order (see table below):
      // Supplier, Ingredient, [PU hidden], [SU hidden], [SUC hidden], Unit(RU), Unit Cost(RUC), Qty, Sub Total, Comments, Actions
      previewBody.querySelectorAll('tr').forEach(function(tr){
        var cells = tr.querySelectorAll('td');
        // If we already have >= 11 cells, assume correct
        if (cells.length >= 11) return;

        // Build missing hidden cells before "Unit (RU)" column.
        // The visible Unit (RU) is currently at index 2 in your JS output; we need to insert 3 hidden cells before it.
        // Guard: if less than 3 cells, skip
        if (cells.length < 3) return;

        // Insert PU, SU, SUC (hidden) before current index 2 (Unit/RU)
        var unitCell = cells[2];
        ['PU','SU','SUC'].forEach(function(){
          var td = document.createElement('td');
          td.className = 'schema-hidden';
          td.textContent = ''; // leave empty; source-of-truth remains modal table
          unitCell.parentNode.insertBefore(td, unitCell);
          // Recompute reference for next insertion
          unitCell = td.nextSibling;
        });

        // Ensure trailing Actions column exists (even if empty)
        var needPad = 11 - tr.children.length;
        while (needPad-- > 0) {
          var pad = document.createElement('td');
          if (needPad === 0) pad.innerHTML = '<!-- -->';
          tr.appendChild(pad);
        }
      });
    }
  });
})();
