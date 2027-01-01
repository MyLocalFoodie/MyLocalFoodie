/* The recipes page: search, filters, the three lists and the recipe cards. */
(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const LISTS = ['global', 'mine', 'venue'];
  const STORE = 'recipes_page_v1';
  const START = { list: 'global', q: '', category: '', tags: [], sort: 'newest', page: 1 };
  const state = { ...START };
  const search = $('recipe-search-input');
  const filters = $('filters');
  const sort = $('sort-select');
  const results = $('recipe-results');
  const sheet = $('filter-sheet');
  const narrow = window.matchMedia('(max-width: 47.99rem)');
  let request = null;
  let typing = null;

  function make(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text) element.textContent = text;
    return element;
  }

  // ----- Remembering the search, so going back from a recipe returns to it -----
  function restore() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(STORE)) || {};
      Object.keys(START).forEach((key) => {
        if (typeof saved[key] === typeof START[key]) state[key] = saved[key];
      });
      if (!Array.isArray(state.tags)) state.tags = [];
    } catch { /* private browsing, or nothing saved */ }
    const list = window.location.hash.slice(1);
    if (LISTS.includes(list) && list !== state.list) Object.assign(state, { list, page: 1 });
    if (!LISTS.includes(state.list)) state.list = START.list;
  }

  function remember() {
    try { sessionStorage.setItem(STORE, JSON.stringify(state)); } catch { /* private browsing */ }
    window.history.replaceState(null, '', `#${state.list}`);
  }

  // ----- Showing what's chosen -----
  function showChoices() {
    if (search.value.trim() !== state.q) search.value = state.q;
    sort.value = state.sort;
    if (!sort.value) sort.value = state.sort = START.sort;
    filters.querySelectorAll('input').forEach((input) => {
      input.checked = input.type === 'radio' ? input.value === state.category : state.tags.includes(input.value);
    });
    document.querySelectorAll('[data-list]').forEach((button) => {
      button.setAttribute('aria-pressed', String(button.dataset.list === state.list));
    });
    const chosen = Array.from(filters.querySelectorAll('input:checked')).filter((input) => input.value);
    $('filter-count').textContent = chosen.length;
    $('filter-count').hidden = !chosen.length;
    $('open-filters').setAttribute('aria-label', chosen.length ? `Filters, ${chosen.length} on` : 'Filters');
    $('chosen').replaceChildren(...chosen.map((input) => {
      const label = input.parentElement.textContent.trim();
      const button = make('button', '', label);
      button.type = 'button';
      button.setAttribute('aria-label', `Remove ${label}`);
      button.append(make('span', '', '×'));
      button.addEventListener('click', () => {
        change(input.type === 'radio' ? { category: '' } : { tags: state.tags.filter((tag) => tag !== input.value) });
        $('open-filters').focus();
      });
      return button;
    }));
  }

  // ----- Cards -----
  function photo(address) {
    try {
      const url = new URL(address, window.location.origin);
      return /^https?:$/.test(url.protocol) ? url.href : '';
    } catch { return ''; }
  }

  const noPhoto = () => $('no-photo').content.firstElementChild.cloneNode(true);

  // withPhotos: some recipes on this page have a photo, so the rest get a plain box to line up with them
  function card(recipe, withPhotos) {
    const item = make('li');
    const link = make('a', 'recipes-card');
    link.href = `/recipes/${encodeURIComponent(recipe.recipe_id)}`;
    const source = recipe.img_url && photo(recipe.img_url);
    if (source) {
      const image = make('img');
      image.alt = '';
      image.loading = 'lazy';
      image.addEventListener('error', () => image.replaceWith(noPhoto()));
      image.src = source;
      link.append(image);
    } else if (withPhotos) link.append(noPhoto());
    link.append(make('h2', '', recipe.title || 'Untitled recipe'));
    const facts = [recipe.minutes && `${recipe.minutes} min`, recipe.servings && `serves ${recipe.servings}`];
    const shown = recipe.tags.slice(0, 3).join(', ');
    const more = recipe.tags.length - 3;
    const version = recipe.personal_copy ? 'Your own version, only in My recipes'
      : recipe.edited_by_name && `Edited by ${recipe.edited_by_name}`;
    [facts.filter(Boolean).join(', '), more > 0 ? `${shown} and ${more} more` : shown, version]
      .filter(Boolean).forEach((text) => link.append(make('p', '', text)));
    const end = make('p', 'recipes-card-end');
    end.append(make('span', '', recipe.by));
    if (recipe.cost_per_serving !== null) end.append(make('b', '', `$${recipe.cost_per_serving.toFixed(2)} a serve`));
    link.append(end);
    item.append(link);
    return item;
  }

  function showNone() {
    const filtered = state.q || state.category || state.tags.length;
    const [title, help] = filtered
      ? ['No recipes match', 'Try fewer filters, or another word.']
      : { mine: ["You haven't added any recipes yet", 'Recipes you create are listed here.'],
        venue: ['Your venue has no recipes yet', 'Recipes created by anyone at your venue are listed here.'],
        global: ['No recipes yet', 'Create the first one.'] }[state.list];
    $('empty-state').querySelector('h2').textContent = title;
    $('empty-state').querySelector('p').textContent = help;
    $('empty-state').querySelector('button').hidden = !filtered;
  }

  async function load() {
    if (request) request.abort();
    const current = request = new AbortController();
    const query = new URLSearchParams({ sort: state.sort, page: state.page });
    if (state.q) query.set('q', state.q);
    if (state.category) query.set('category', state.category);
    state.tags.forEach((tag) => query.append('tags[]', tag));
    results.setAttribute('aria-busy', 'true');
    try {
      const response = await fetch(`/api/v1/recipes/search/${state.list}?${query}`, {
        signal: current.signal, credentials: 'same-origin', headers: { Accept: 'application/json' },
      });
      const data = await response.json().catch(() => null);
      if (!response.ok || !data) {
        throw new Error(response.status === 401 ? 'Your session has ended. Sign in again to see recipes.'
          : response.status === 400 && data && data.error ? data.error : 'Something went wrong. Reload the page and try again.');
      }
      // The last recipe on this page may have been removed since
      if (!data.data.length && data.total && state.page > data.total_pages) {
        change({ page: data.total_pages });
        return;
      }
      const count = data.total === 1 ? '1 recipe' : `${data.total} recipes`;
      $('recipe-error').textContent = '';
      $('recipe-count').textContent = count;
      $('show-results').textContent = `Show ${count}`;
      const withPhotos = data.data.some((recipe) => recipe.img_url);
      results.replaceChildren(...data.data.map((recipe) => card(recipe, withPhotos)));
      $('empty-state').hidden = data.total > 0;
      if (!data.total) showNone();
      const [previous, next] = $('pager').querySelectorAll('button');
      $('pager').hidden = data.total_pages < 2;
      $('pager').querySelector('span').textContent = `Page ${data.page} of ${data.total_pages}`;
      previous.disabled = data.page <= 1;
      next.disabled = data.page >= data.total_pages;
    } catch (error) {
      if (error.name === 'AbortError') return;
      results.replaceChildren();
      $('recipe-count').textContent = '';
      $('empty-state').hidden = $('pager').hidden = true;
      $('recipe-error').textContent = error instanceof TypeError
        ? "Couldn't reach the server. Check your connection and try again." : error.message;
    } finally {
      if (request === current) results.removeAttribute('aria-busy');
    }
  }

  function change(changes) {
    clearTimeout(typing);
    // Words typed just before using another control count too
    const typed = search.value.trim();
    const q = 'q' in changes || typed === state.q ? {} : { q: typed, page: 1 };
    Object.assign(state, { page: 1 }, changes, q);
    remember();
    showChoices();
    return load();
  }

  // ----- Controls -----
  search.addEventListener('input', () => {
    clearTimeout(typing);
    typing = setTimeout(() => change({ q: search.value.trim() }), 250);
  });
  $('recipe-search-form').addEventListener('submit', (event) => {
    event.preventDefault();
    change({ q: search.value.trim() });
  });
  filters.addEventListener('change', () => change({
    category: filters.querySelector('[name="category"]:checked').value,
    tags: Array.from(filters.querySelectorAll('[name="tags"]:checked'), (input) => input.value),
  }));
  sort.addEventListener('change', () => change({ sort: sort.value }));
  $('lists').addEventListener('click', (event) => {
    const button = event.target.closest('[data-list]');
    if (button) change({ list: button.dataset.list });
  });
  $('pager').addEventListener('click', async (event) => {
    const button = event.target.closest('[data-step]');
    if (!button) return;
    await change({ page: state.page + Number(button.dataset.step) });
    $('lists').scrollIntoView({ block: 'center' });
    const first = results.querySelector('a');
    if (first) first.focus({ preventScroll: true });
  });
  document.querySelector('[data-clear]').addEventListener('click', () => {
    change({ q: '', category: '', tags: [] });
    search.focus();
  });
  document.querySelector('[data-clear-filters]').addEventListener('click', () => change({ category: '', tags: [], sort: START.sort }));

  // ----- Sheets on phones -----
  document.querySelectorAll('[data-open]').forEach((button) => {
    button.addEventListener('click', () => $(button.dataset.open).showModal());
  });
  document.querySelectorAll('.recipes-sheet').forEach((dialog) => {
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog || event.target.closest('[data-close]')) dialog.close();
    });
  });
  const moved = [filters, $('sort-row')].map((element) => [element, element.parentElement]);
  function place() {
    moved.forEach(([element, home]) => (narrow.matches ? $('sheet-body') : home).append(element));
    if (!narrow.matches) document.querySelectorAll('.recipes-sheet[open]').forEach((dialog) => dialog.close());
  }
  narrow.addEventListener('change', place);

  place();
  restore();
  remember();
  showChoices();
  load();
}());
