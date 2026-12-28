/* The recipe edit page. */
(function () {
  'use strict';

  const form = document.getElementById('recipe-edit');
  if (!form) return;
  const recipe = JSON.parse(document.getElementById('recipe-data').textContent);
  const list = document.getElementById('ingredients');
  const template = document.getElementById('ingredient-row');
  const error = document.getElementById('recipe-error');
  const save = form.querySelector('[type="submit"]');
  const KEYS = ['quantity', 'unit', 'name', 'notes'];

  function addRow(ingredient) {
    const row = template.content.firstElementChild.cloneNode(true);
    // Lets the server keep the ingredient's saved costs
    if (ingredient) row.dataset.row = ingredient.row;
    KEYS.forEach((key) => { row.querySelector(`[data-key="${key}"]`).value = (ingredient && ingredient[key]) || ''; });
    list.append(row);
    return row;
  }

  recipe.ingredients.forEach(addRow);

  document.getElementById('add-ingredient').addEventListener('click', () => {
    addRow().querySelector('input').focus();
  });
  list.addEventListener('click', (event) => {
    const button = event.target.closest('[data-remove-row]');
    if (!button) return;
    button.closest('li').remove();
    document.getElementById('add-ingredient').focus();
  });

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const body = { version: recipe.version };
    new FormData(form).forEach((value, key) => { body[key] = value; });
    body.ingredients = Array.from(list.children, (row) => {
      const ingredient = Object.fromEntries(KEYS.map((key) => [key, row.querySelector(`[data-key="${key}"]`).value]));
      if (row.dataset.row !== undefined) ingredient.row = Number(row.dataset.row);
      return ingredient;
    });
    save.disabled = true;
    error.textContent = '';
    try {
      const response = await fetch(`/api/v1/recipes/${encodeURIComponent(recipe.recipe_id)}`, {
        method: 'PUT',
        credentials: 'same-origin',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
          'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').content,
        },
        body: JSON.stringify(body),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => null);
        throw new Error((data && data.error) || 'Something went wrong. Reload the page and try again.');
      }
      window.location.assign(`/recipes/${encodeURIComponent(recipe.recipe_id)}`);
    } catch (e) {
      error.textContent = e instanceof TypeError
        ? "Couldn't reach the server. Check your connection and try again." : e.message;
      save.disabled = false;
    }
  });
}());
