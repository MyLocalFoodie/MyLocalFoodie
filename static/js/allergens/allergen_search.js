/* static/js/allergens/allergen_search.js */
'use strict';

// -----------------------------------------------------------------------------
// Config
// -----------------------------------------------------------------------------
const API_BASE = '/api/v1/allergen-search';
const PAGE_SIZE_DEFAULT = 20;
const UI = {
  searchInput:    () => document.getElementById('searchInput'),
  severityFilter: () => document.getElementById('severityFilter'),
  symptomFilter:  () => document.getElementById('symptomFilter'),
  resultsArea:    () => document.getElementById('resultsArea'),
  errorMessage:   () => document.getElementById('errorMessage'),
  count:          () => document.getElementById('resultCount'),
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

// The backend uses LOW, MODERATE and HIGH; older data has other names
const severityElement = (severity) => {
  const s = String(severity || '').toLowerCase().trim();
  const span = document.createElement('span');
  if (['high', 'critical', 'severe'].includes(s)) span.className = 'allergens-high';
  if (['moderate', 'medium', 'med'].includes(s)) span.className = 'allergens-medium';
  span.textContent = getSeverityLabel(severity);
  return span;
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

    if (items.length === 0) UI.count().textContent = 'No foods match. Try a shorter or different word, or clear the filters.';
  } catch (err) {
    console.error('Error fetching allergens data:', err);
    showError("Couldn't load the allergens. Check your connection and try again.");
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
  UI.resultsArea().replaceChildren(...allergens.map((allergen) => {
    const item = document.createElement('li');
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'tile';
    const name = document.createElement('b');
    name.textContent = allergen.ingredient || 'Unnamed food';
    const severity = severityElement(allergen.severity);
    severity.append(' severity');
    button.append(name, severity, document.createElement('br'),
      joinAndTruncate(allergen.symptoms, 120) || 'No symptoms listed');
    button.addEventListener('click', () => showAllergenDetails(allergen));
    item.append(button);
    return item;
  }));
}

function renderPagination({ page, pages, total }) {
  const el = UI.paginator();
  el.hidden = pages <= 1;
  el.querySelector('span').textContent = `Page ${page} of ${pages}`;
  el.querySelector('[data-step="-1"]').disabled = page <= 1;
  el.querySelector('[data-step="1"]').disabled = page >= pages;
  UI.count().textContent = total ? `${total} ${total === 1 ? 'food' : 'foods'}` : '';
}

// -----------------------------------------------------------------------------
// Error & Loading
// -----------------------------------------------------------------------------
function showError(message) {
  UI.errorMessage().textContent = message;
  UI.errorMessage().hidden = false;
}

function hideError() {
  UI.errorMessage().hidden = true;
}

function toggleLoading(on) {
  UI.resultsArea().setAttribute('aria-busy', String(on));
}

// -----------------------------------------------------------------------------
// Modal (preserves your function names)
// -----------------------------------------------------------------------------
function showAllergenDetails(allergen) {
  const modal = UI.modal();
  if (!modal) return;
  UI.modalIngredient().textContent = allergen.ingredient || 'Unknown Ingredient';

  UI.modalSeverity().replaceChildren(severityElement(allergen.severity));

  UI.modalSymptoms().textContent = Array.isArray(allergen.symptoms) && allergen.symptoms.length
    ? allergen.symptoms.join(', ')
    : 'No symptoms available';

  const described = allergen.severityMatrix?.symptomDescription;
  UI.modalDescSym().textContent = Array.isArray(described) && described.length
    ? described.join(' ')
    : 'No description available';

  renderActions(allergen);
  fillList(UI.modalAddInfo(), getAdditionalInformation(allergen), 'Nothing more recorded');
  modal.showModal();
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
    const heading = document.createElement('h4');
    heading.textContent = title;
    const list = document.createElement('ul');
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
  UI.modal().close();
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

  // A click outside the box lands on the dialog itself
  UI.modal().addEventListener('click', (e) => {
    if (e.target === UI.modal()) closeModal();
  });

  document.getElementById('allergenForm').addEventListener('submit', (e) => {
    e.preventDefault();
    searchAllergens(1);
  });
  const filters = document.getElementById('openFilters');
  filters.addEventListener('click', () => {
    const box = document.getElementById('filters');
    box.hidden = !box.hidden;
    filters.setAttribute('aria-expanded', String(!box.hidden));
  });
  UI.paginator().addEventListener('click', (e) => {
    const step = Number(e.target.dataset.step);
    if (!step) return;
    searchAllergens(state.page + step);
    window.scrollTo(0, 0);
  });
}

document.addEventListener('DOMContentLoaded', () => {
  bindEvents();
  // Initial load
  searchAllergens(1);
});
