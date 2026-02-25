/**
 * Allergen Search Component
 * CSP-compliant event handling for allergen search input
 */

document.addEventListener('DOMContentLoaded', () => {
  'use strict';

  const searchInput = document.getElementById('allergen-search-input');
  const searchField = document.getElementById('allergen-search-field');
  const searchResults = document.getElementById('allergen-search-results');

  if (!searchInput || !searchField || !searchResults) {
    console.debug('[allergen-search] Component elements not found on this page');
    return;
  }

  const API_URL = '/api/v1/allergen-search/suggest';
  const DEBOUNCE_MS = 300;
  let debounceTimer = null;

  /**
   * Perform allergen search
   */
  async function searchAllergens() {
    const query = searchInput.value.trim();
    const field = searchField.value || 'name';

    // Clear results if query is too short
    if (query.length < 2) {
      searchResults.innerHTML = '';
      searchResults.classList.add('hidden');
      return;
    }

    try {
      const url = new URL(API_URL, window.location.origin);
      url.searchParams.set('query', query);
      url.searchParams.set('field', field);

      const response = await fetch(url.toString(), {
        headers: { 'Accept': 'application/json' },
        credentials: 'same-origin'
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();
      displayResults(data.items || []);
    } catch (error) {
      console.error('[allergen-search] Search failed:', error);
      searchResults.innerHTML = '<li class="p-3 text-red-600">Search failed. Please try again.</li>';
      searchResults.classList.remove('hidden');
    }
  }

  /**
   * Display search results
   */
  function displayResults(items) {
    searchResults.innerHTML = '';

    if (items.length === 0) {
      searchResults.innerHTML = '<li class="p-3 text-gray-500">No allergens found.</li>';
      searchResults.classList.remove('hidden');
      return;
    }

    items.forEach(item => {
      const li = document.createElement('li');
      li.className = 'p-2 hover:bg-gray-100 cursor-pointer border-b border-gray-200 last:border-b-0';
      li.textContent = item.allergen_name || item.name || 'Unknown';

      li.addEventListener('click', () => {
        selectAllergen(item);
      });

      searchResults.appendChild(li);
    });

    searchResults.classList.remove('hidden');
  }

  /**
   * Handle allergen selection
   */
  function selectAllergen(allergen) {
    console.log('[allergen-search] Selected:', allergen);
    // Add your selection logic here
    // For example: add to a selected list, update preview, etc.

    // Clear search and hide results
    searchInput.value = '';
    searchResults.innerHTML = '';
    searchResults.classList.add('hidden');
  }

  /**
   * Debounced search input handler
   */
  function handleInput() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
      searchAllergens();
    }, DEBOUNCE_MS);
  }

  /**
   * Bind event listeners
   */
  searchInput.addEventListener('input', handleInput);
  searchField.addEventListener('change', () => {
    if (searchInput.value.trim().length >= 2) {
      searchAllergens();
    }
  });

  // Close results when clicking outside
  document.addEventListener('click', (e) => {
    if (!searchInput.contains(e.target) && !searchResults.contains(e.target) && !searchField.contains(e.target)) {
      searchResults.classList.add('hidden');
    }
  });

  // Handle keyboard navigation
  searchInput.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      searchResults.innerHTML = '';
      searchResults.classList.add('hidden');
    }
  });
});
