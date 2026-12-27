/* static/js/allergens/allergen_search.js */
'use strict';

// -----------------------------------------------------------------------------
// Config
// -----------------------------------------------------------------------------
const API_BASE = '/api/v1/allergen-search';
const DEFAULT_IMG = '/static/img/ingredients_icon.png';
const PAGE_SIZE_DEFAULT = 20;
const UI = {
  searchInput:    () => document.getElementById('searchInput'),
  severityFilter: () => document.getElementById('severityFilter'),
  symptomFilter:  () => document.getElementById('symptomFilter'),
  resultsArea:    () => document.getElementById('resultsArea'),
  errorMessage:   () => document.getElementById('errorMessage'),
  loading:        () => document.getElementById('loadingSpinner'),
  paginator:      () => document.getElementById('pagination'),
  modal:          () => document.getElementById('allergenModal'),
  modalIngredient:() => document.getElementById('modalIngredient'),
  modalSeverity:  () => document.getElementById('modalSeverity'),
  modalSymptoms:  () => document.getElementById('modalSymptoms'),
  modalDescSym:   () => document.getElementById('modalDescribedSymptoms'),
  modalActions:   () => document.getElementById('modalActions'),
  modalAddInfo:   () => document.getElementById('modalAdditionalInfo'),
};

let state = {
  page: 1,
  per_page: PAGE_SIZE_DEFAULT,
  lastQuery: {},
};

// -----------------------------------------------------------------------------
// Utils
// -----------------------------------------------------------------------------
const debounce = (fn, ms = 250) => {
  let t; return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
};

const joinAndTruncate = (arr, maxChars = 120) => {
  if (!Array.isArray(arr) || arr.length === 0) return '';
  const s = arr.join(', ');
  return s.length > maxChars ? `${s.slice(0, maxChars - 1)}…` : s;
};

const bool = v => !!v;

const buildQuery = ({ search_query, severity, symptom, page, per_page }) => {
  const qp = new URLSearchParams();
  if (search_query) qp.append('search_query', String(search_query).trim());
  if (severity)     qp.append('severity', String(severity).trim());
  if (symptom)      qp.append('symptom', String(symptom).trim());
  if (page)         qp.append('page', String(page));
  if (per_page)     qp.append('per_page', String(per_page));
  return qp.toString();
};

// Map backend & legacy labels to Tailwind color names
const getSeverityColor = (severity = '') => {
  const s = String(severity).toLowerCase().trim();
  // Backend canonical: LOW|MODERATE|HIGH
  if (s === 'low') return 'blue';
  if (s === 'moderate' || s === 'medium' || s === 'med') return 'amber';
  if (s === 'high') return 'red';
  // Legacy aliases
  if (s === 'critical') return 'red';
  if (s === 'severe') return 'orange';
  return 'gray';
};

// The filter calls these High, Medium and Low
const getSeverityLabel = (severity) => {
  const s = String(severity || '').toLowerCase().trim();
  if (!s) return '—';
  return s === 'moderate' ? 'Medium' : s.charAt(0).toUpperCase() + s.slice(1);
};

// Fill a list with text, never HTML. Items can be [heading, text] pairs.
const fillList = (list, items, empty) => {
  list.replaceChildren(...(items.length ? items : [empty]).map((item) => {
    const li = document.createElement('li');
    if (Array.isArray(item)) {
      const strong = document.createElement('strong');
      strong.textContent = `${item[0]}: `;
      li.append(strong, item[1]);
    } else {
      li.textContent = item;
    }
    return li;
  }));
};

// -----------------------------------------------------------------------------
// Data Fetch
// -----------------------------------------------------------------------------
async function fetchAllergens(params) {
  const qs = buildQuery(params);
  const url = `${API_BASE}${qs ? `?${qs}` : ''}`;
  const res = await fetch(url, { headers: { 'Accept': 'application/json' } });
  if (!res.ok) throw new Error(`Allergen fetch failed (${res.status})`);
  return res.json(); // { items, page, per_page, pages, total }
}

// -----------------------------------------------------------------------------
// Main search (public API) — preserves your function name
// -----------------------------------------------------------------------------
async function searchAllergens(page = 1) {
  const search_query = (UI.searchInput()?.value || '').toLowerCase();
  const severity     = (UI.severityFilter()?.value || '').trim();
  const symptom      = (UI.symptomFilter()?.value || '').toLowerCase();

  // Cache last query for pagination
  state.lastQuery = { search_query, severity, symptom };
  state.page = Math.max(1, parseInt(page, 10) || 1);

  toggleLoading(true);
  hideError();

  try {
    const data = await fetchAllergens({
      ...state.lastQuery,
      page: state.page,
      per_page: state.per_page
    });

    const items = Array.isArray(data.items) ? data.items : [];
    renderResults(items);
    renderPagination({
      page: Number(data.page) || 1,
      pages: Number(data.pages) || 1,
      total: Number(data.total) || items.length
    });

    if (items.length === 0) showError('No allergens matched your filters.');
  } catch (err) {
    console.error('Error fetching allergens data:', err);
    showError('Failed to fetch allergens. Please try again.');
    renderResults([]); // clear
    renderPagination({ page: 1, pages: 1, total: 0 });
  } finally {
    toggleLoading(false);
  }
}

// -----------------------------------------------------------------------------
// Rendering
// -----------------------------------------------------------------------------
function renderResults(allergens) {
  const container = UI.resultsArea();
  if (!container) return;
  container.innerHTML = '';

  allergens.forEach(allergen => {
    const tile = document.createElement('div');
    tile.className = [
      'p-6', 'border', 'rounded-lg', 'shadow-lg', 'bg-white',
      'hover:bg-gray-50', 'cursor-pointer', 'transition-all', 'w-full'
    ].join(' ');

    const sevColor = getSeverityColor(allergen.severity);
    const symptomsShort = joinAndTruncate(allergen.symptoms, 120);

    tile.innerHTML = `
      <img
        alt="Image of ${allergen.ingredient ?? 'allergen'}"
        class="rounded-full mx-auto mb-4"
        height="100"
        src="${allergen.img_url || DEFAULT_IMG}"
        width="100"
        loading="lazy"
      />
      <h2 class="text-lg font-semibold text-center">${allergen.ingredient ?? 'Unknown Ingredient'}</h2>
      <p class="text-center text-gray-500">Reaction Type: ${allergen.reactionType ?? '—'}</p>
      <p class="text-center">
        <span class="text-black font-semibold">Severity:</span>
        <span class="text-${sevColor}-600 font-semibold">${getSeverityLabel(allergen.severity)}</span>
      </p>
      <div class="mt-4 text-center">
        ${symptomsShort
          ? `<p class="text-black text-sm">${symptomsShort}</p>`
          : `<p class="text-black text-sm">No symptoms listed</p>`}
      </div>
    `;

    const img = tile.querySelector('img');
    img.addEventListener('error', () => { img.src = DEFAULT_IMG; }, { once: true });
    tile.addEventListener('click', () => showAllergenDetails(allergen));
    container.appendChild(tile);
  });
}

function renderPagination({ page, pages, total }) {
  const el = UI.paginator();
  if (!el) return;

  // Simple pager: Prev / Page X of Y / Next
  el.innerHTML = '';
  el.classList.add('flex', 'items-center', 'justify-center', 'gap-3', 'mt-4');

  const btn = (label, disabled, onClick) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.className = [
      'px-3', 'py-1.5', 'rounded', 'border',
      disabled ? 'text-gray-400 border-gray-200 cursor-not-allowed' : 'text-blue-700 border-blue-300 hover:bg-blue-50'
    ].join(' ');
    if (!disabled) b.addEventListener('click', onClick);
    return b;
  };

  el.appendChild(btn('Prev', page <= 1, () => searchAllergens(page - 1)));

  const label = document.createElement('span');
  label.className = 'text-sm text-gray-600';
  label.textContent = `Page ${page} of ${pages}${total ? ` • ${total} result${total === 1 ? '' : 's'}` : ''}`;
  el.appendChild(label);

  el.appendChild(btn('Next', page >= pages, () => searchAllergens(page + 1)));
}

// -----------------------------------------------------------------------------
// Error & Loading
// -----------------------------------------------------------------------------
function showError(message) {
  const e = UI.errorMessage();
  if (!e) return;
  e.textContent = message || 'An error occurred.';
  e.classList.remove('hidden');
}

function hideError() {
  const e = UI.errorMessage();
  if (!e) return;
  e.classList.add('hidden');
}

function toggleLoading(on) {
  const l = UI.loading();
  if (!l) return;
  l.classList.toggle('hidden', !on);
}

// -----------------------------------------------------------------------------
// Modal (preserves your function names)
// -----------------------------------------------------------------------------
function showAllergenDetails(allergen) {
  const modal = UI.modal();
  if (!modal) return;
  modal.classList.remove('hidden');
  modal.classList.add('flex');

  UI.modalIngredient().textContent = allergen.ingredient || 'Unknown Ingredient';

  const sevColor = getSeverityColor(allergen.severity);
  UI.modalSeverity().innerHTML = `
    <span class="text-${sevColor}-600 font-semibold">${getSeverityLabel(allergen.severity)}</span>
  `;

  UI.modalSymptoms().textContent = Array.isArray(allergen.symptoms) && allergen.symptoms.length
    ? allergen.symptoms.join(', ')
    : 'No symptoms available';

  const described = allergen.severityMatrix?.symptomDescription;
  UI.modalDescSym().textContent = Array.isArray(described) && described.length
    ? described.join(' ')
    : 'No description available';

  renderActions(allergen);
  fillList(UI.modalAddInfo(), getAdditionalInformation(allergen), 'No additional information available');
}

// What to do, worst first, so the urgent steps are never below the fold
const ACTION_LEVELS = [
  ['severeSymptoms', 'Severe reaction'],
  ['moderateSymptoms', 'Moderate reaction'],
  ['mildSymptoms', 'Mild reaction'],
];

function renderActions(allergen) {
  const emergency = allergen?.severityMatrix?.emergencyActions || {};
  const parts = [];
  ACTION_LEVELS.forEach(([key, title]) => {
    const actions = emergency[key]?.action;
    if (!Array.isArray(actions) || !actions.length) return;
    const heading = document.createElement('h5');
    heading.className = 'font-semibold mt-3';
    heading.textContent = title;
    const list = document.createElement('ul');
    list.className = 'list-disc pl-5 space-y-1';
    fillList(list, actions);
    parts.push(heading, list);
  });
  UI.modalActions().replaceChildren(...(parts.length ? parts : ['No steps recorded for this food.']));
}

const INFO_LABELS = {
  crossReactivity: 'Cross-reactivity',
  processedFoods: 'Found in',
  rawVsCooked: 'Raw or cooked',
  heatResistance: 'Effect of heat',
  pollenRelatedAllergy: 'Pollen allergy link',
};

function getAdditionalInformation(allergen) {
  const info = allergen?.additionalInformation || {};
  return Object.entries(INFO_LABELS).filter(([key]) => bool(info[key])).map(([key, label]) => [label, info[key]]);
}

function closeModal() {
  const modal = UI.modal();
  if (!modal) return;
  modal.classList.add('hidden');
  modal.classList.remove('flex');
}

// -----------------------------------------------------------------------------
// Public helper — preserves your function name
// -----------------------------------------------------------------------------
function resetSearch() {
  if (UI.searchInput()) UI.searchInput().value = '';
  if (UI.severityFilter()) UI.severityFilter().value = '';
  if (UI.symptomFilter()) UI.symptomFilter().value = '';
  searchAllergens(1);
}

// -----------------------------------------------------------------------------
// Wiring
// -----------------------------------------------------------------------------
function bindEvents() {
  const debounced = debounce(() => searchAllergens(1), 250);

  UI.searchInput()?.addEventListener('input', debounced);
  UI.symptomFilter()?.addEventListener('input', debounced);
  UI.severityFilter()?.addEventListener('change', () => searchAllergens(1));

  document.getElementById('resetFilters')?.addEventListener('click', resetSearch);
  document.getElementById('closeAllergenModal')?.addEventListener('click', closeModal);

  // Close modal on background click
  UI.modal()?.addEventListener('click', (e) => {
    if (e.target === UI.modal()) closeModal();
  });

  // Escape closes modal
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !UI.modal()?.classList.contains('hidden')) closeModal();
  });
}

document.addEventListener('DOMContentLoaded', () => {
  bindEvents();
  // Initial load
  searchAllergens(1);
});

// -----------------------------------------------------------------------------
// Expose for inline handlers if you have buttons calling these functions
// -----------------------------------------------------------------------------
window.searchAllergens = searchAllergens;
window.resetSearch = resetSearch;
window.closeModal = closeModal;
