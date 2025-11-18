document.addEventListener('DOMContentLoaded', () => {
  // Direct DOM queries (self-sufficient, no external dependencies)
  const openBtn  = document.getElementById('openInstructionsModal');
  const saveBtn  = document.getElementById('saveInstructionsButton');
  const editor   = document.getElementById('editable');
  const headerBtn = document.getElementById('headerButton');
  const symbolsBtn = document.getElementById('symbolsButton');

  if (!openBtn || !saveBtn || !editor) {
    console.error('Missing essential elements for instructions modal.');
    return;
  }

  const recipePreviewBody = document.getElementById('recipe-preview-body');
  const stepsHiddenInput = document.getElementById('steps-hidden-input');

  let currentRange = null;

  // Use modal API provided by modal_base.html
  function openModal() {
    if (window.modal && window.modal.open) {
      window.modal.open('instructionsModal');
      setTimeout(() => loadInstructions(), 100);
    }
  }

  function closeModal() {
    if (window.modal && window.modal.close) {
      window.modal.close('instructionsModal');
    }
  }

  // Load saved instructions into editor
  function loadInstructions() {
    if (!stepsHiddenInput || !editor) return;

    const savedContent = stepsHiddenInput.value || '';

    if (savedContent && savedContent.startsWith('<')) {
      // HTML content - load directly
      editor.innerHTML = savedContent;
    } else if (savedContent && savedContent.startsWith('[')) {
      // Legacy JSON array format - convert to numbered blocks
      try {
        const savedSteps = JSON.parse(savedContent);
        editor.innerHTML = '';
        savedSteps.forEach((step, index) => {
          const div = document.createElement('div');
          div.setAttribute('data-line', 'true');
          div.textContent = `${index + 1}. ${step}`;
          editor.appendChild(div);
        });
      } catch (error) {
        console.error('Failed to parse saved instructions:', error);
        editor.innerHTML = '';
      }
    } else {
      // Empty or invalid
      editor.innerHTML = '';
    }

    setTimeout(() => editor.focus(), 10);
  }

  // Save instructions with HTML formatting
  function saveInstructions() {
    if (!editor) return;

    const contentHTML = editor.innerHTML;

    // Store HTML in hidden input
    if (stepsHiddenInput) {
      stepsHiddenInput.value = contentHTML;
    }

    // Extract HTML blocks for Mise en Place column (preserving formatting)
    const stepBlocks = Array.from(editor.children)
      .filter(child => child.textContent.trim())
      .map(child => child.innerHTML); // Use innerHTML to preserve formatting

    updateMiseEnPlace(stepBlocks);

    closeModal();
  }

  // Update mise en place column in recipe table with formatted content
  function updateMiseEnPlace(stepBlocks) {
    if (!recipePreviewBody) return;

    // Remove any existing instruction-only rows (marked with data-instruction-row)
    const existingInstructionRows = recipePreviewBody.querySelectorAll('tr[data-instruction-row]');
    existingInstructionRows.forEach(row => row.remove());

    // Get all ingredient rows (rows without data-instruction-row attribute)
    const ingredientRows = recipePreviewBody.querySelectorAll('tr:not([data-instruction-row])');

    // First, fill mise en place cells in existing ingredient rows
    ingredientRows.forEach((row, index) => {
      const miseCell = row.querySelector('td:last-child');
      if (miseCell) {
        if (stepBlocks[index]) {
          // Fill with corresponding instruction (preserving HTML formatting)
          miseCell.innerHTML = stepBlocks[index];
        } else {
          // Clear if no corresponding instruction
          miseCell.innerHTML = '';
        }
      }
    });

    // If there are more instructions than ingredient rows, create additional rows for overflow
    if (stepBlocks.length > ingredientRows.length) {
      for (let i = ingredientRows.length; i < stepBlocks.length; i++) {
        const tr = document.createElement('tr');
        tr.setAttribute('data-instruction-row', 'true');
        tr.className = 'text-black';

        // Create a full row with empty cells for columns 1-3 and instruction in column 4
        tr.innerHTML = `<td class="p-2"></td>
                        <td class="p-2"></td>
                        <td class="p-2"></td>
                        <td class="p-2 text-left align-top">${stepBlocks[i]}</td>`;

        recipePreviewBody.appendChild(tr);
      }
    }
  }

  // Utility: get current step index by scanning previous blocks
  function nextIndexFromContext(rangeNode) {
    const blocks = Array.from(editor.childNodes).filter(n =>
      n.nodeType === Node.ELEMENT_NODE || n.nodeType === Node.TEXT_NODE
    );
    let lastNumber = 0;

    for (let i = blocks.length - 1; i >= 0; i--) {
      const text = (blocks[i].textContent || '').trim();
      const m = text.match(/^(\d+)\.\s/);
      if (m) { lastNumber = parseInt(m[1], 10); break; }
    }
    return lastNumber + 1;
  }

  // Insert a block with optional numbering
  function insertBlock(numbered) {
    const sel = window.getSelection();
    if (!sel || sel.rangeCount === 0) return;
    const range = sel.getRangeAt(0);

    const div = document.createElement('div');
    div.setAttribute('data-line', 'true');

    if (numbered) {
      const idx = nextIndexFromContext(range.startContainer);
      div.textContent = `${idx}. `;
    } else {
      div.textContent = '';
    }

    div.appendChild(document.createTextNode('\u200B'));

    range.collapse(false);
    const currentBlock = getBlockAncestor(range.startContainer) || editor;
    if (currentBlock && currentBlock !== editor && currentBlock.parentNode === editor) {
      if (currentBlock.nextSibling) {
        editor.insertBefore(div, currentBlock.nextSibling);
      } else {
        editor.appendChild(div);
      }
    } else {
      editor.appendChild(div);
    }

    const newRange = document.createRange();
    newRange.setStart(div.lastChild, 1);
    newRange.collapse(true);
    sel.removeAllRanges();
    sel.addRange(newRange);
  }

  function getBlockAncestor(node) {
    while (node && node !== editor) {
      if (node.nodeType === Node.ELEMENT_NODE && node.parentNode === editor) return node;
      node = node.parentNode;
    }
    return null;
  }

  // Key handling: Enter / Shift+Enter
  function handleEditorKeydown(e) {
    if (e.key === 'Enter') {
      e.preventDefault();
      if (e.shiftKey) {
        insertBlock(false);  // continuation line
      } else {
        insertBlock(true);   // numbered line
      }
    }
  }

  // Track selection for header/symbol insertion
  function handleEditorInput() {
    const selection = window.getSelection();
    if (selection.rangeCount > 0) {
      currentRange = selection.getRangeAt(0);
    }
  }

  // Header formatting: selection only
  function addHeader() {
    const sel = window.getSelection();
    if (!sel || sel.rangeCount === 0 || sel.isCollapsed) return; // only when text is selected
    const range = sel.getRangeAt(0);
    if (!editor || !editor.contains(range.commonAncestorContainer)) return; // must be inside editor

    const span = document.createElement('span');
    // Use classes that work in both modal (dark bg) and recipe preview (light bg)
    // Use inline-block class instead of style.display for CSP compliance
    span.className = 'font-bold text-lg text-blue-800 inline-block';

    try {
      range.surroundContents(span);

      // Restore selection after surround
      const newRange = document.createRange();
      newRange.selectNodeContents(span);
      sel.removeAllRanges();
      sel.addRange(newRange);
    } catch (error) {
      console.warn('Could not apply header formatting:', error);
    }
  }

  // Common cooking symbols
  const commonSymbols = ['°', '℃', '℉', '¼', '½', '¾', '⅓', '⅔', '⅛', '⅜', '⅝', '⅞', '•', '◦', '▪', '▫', '→', '←', '↑', '↓', '✓', '✗', '★', '☆'];

  // Show symbols picker
  function showSymbolsPicker() {
    const existingPicker = document.getElementById('symbols-picker');
    if (existingPicker) {
      existingPicker.remove();
      return;
    }

    const picker = document.createElement('div');
    picker.id = 'symbols-picker';
    picker.className = 'absolute top-16 left-4 bg-white border-2 border-slate-300 rounded-lg shadow-lg p-3 z-50 grid grid-cols-6 gap-2';

    commonSymbols.forEach(symbol => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.textContent = symbol;
      btn.className = 'w-8 h-8 flex items-center justify-center hover:bg-amber-100 border border-slate-200 rounded text-lg';
      btn.addEventListener('click', () => {
        insertSymbol(symbol);
        picker.remove();
      });
      picker.appendChild(btn);
    });

    // Close picker when clicking outside
    const closeHandler = (e) => {
      if (!picker.contains(e.target) && e.target !== symbolsBtn) {
        picker.remove();
        document.removeEventListener('click', closeHandler);
      }
    };
    setTimeout(() => document.addEventListener('click', closeHandler), 10);

    document.getElementById('instructionsModal').appendChild(picker);
  }

  // Insert symbol at current position
  function insertSymbol(symbol) {
    if (currentRange) {
      currentRange.deleteContents();
      currentRange.insertNode(document.createTextNode(symbol));
      editor.focus();
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(currentRange);
    }
  }

  // Attach event listeners
  openBtn.addEventListener('click', openModal);
  saveBtn.addEventListener('click', saveInstructions);
  editor.addEventListener('keydown', handleEditorKeydown);
  editor.addEventListener('input', handleEditorInput);
  editor.addEventListener('click', handleEditorInput);

  if (headerBtn) headerBtn.addEventListener('click', addHeader);
  if (symbolsBtn) symbolsBtn.addEventListener('click', showSymbolsPicker);

  // Modal close is handled by modal_base.js via data-modal-close attribute
});
