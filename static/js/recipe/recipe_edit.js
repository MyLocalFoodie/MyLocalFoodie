/* The recipe edit page, laid out like the recipe generator. */
(function () {
  'use strict';

  const form = document.getElementById('recipe-edit');
  if (!form) return;
  const recipe = JSON.parse(document.getElementById('recipe-data').textContent);
  const ingredients = document.getElementById('ingredients');
  const steps = document.getElementById('steps');
  const error = document.getElementById('recipe-error');
  const saveButtons = form.querySelectorAll('[type="submit"]');
  const KEYS = ['name', 'quantity', 'unit', 'notes'];

  const copy = (id) => document.getElementById(id).content.firstElementChild.cloneNode(true);

  function addIngredient(ingredient) {
    const row = copy('ingredient-row');
    // Lets the server keep the ingredient's saved costs
    if (ingredient) row.dataset.row = ingredient.row;
    KEYS.forEach((key) => { row.querySelector(`[data-key="${key}"]`).value = (ingredient && ingredient[key]) || ''; });
    ingredients.append(row);
    return row;
  }

  function numberSteps() {
    Array.from(steps.children).forEach((row, i) => {
      const label = row.querySelector('[data-number-label]');
      if (label) label.textContent = i + 1;
      row.querySelector('textarea').setAttribute('aria-label', `Step ${i + 1}`);
    });
  }

  function addStep(text) {
    const row = copy('step-row');
    row.querySelector('textarea').value = text;
    steps.append(row);
    numberSteps();
    return row;
  }

  const tagsInput = document.getElementById('tags');
  const labels = document.getElementById('recipe-labels');
  // An unchanged box keeps the saved tags, in case one has a comma in it
  const getTags = () => (tagsInput.value === tagsInput.defaultValue
    ? recipe.tags : tagsInput.value.split(',').map((tag) => tag.trim()).filter(Boolean));
  const getDietary = () => Array.from(document.querySelectorAll('[name="dietary"]:checked'), (box) => box.value);

  function showLabels() {
    const label = (colours) => (text) => {
      const span = document.createElement('span');
      span.className = `px-3 py-1 ${colours} text-xs font-medium rounded-full`;
      span.textContent = text;
      return span;
    };
    const difficulty = document.getElementById('difficulty').value;
    labels.replaceChildren(
      ...getDietary().map(label('bg-green-100 text-green-800')),
      ...getTags().map(label('bg-blue-100 text-blue-800')),
      ...(difficulty ? [difficulty] : []).map(label('bg-gray-100 text-gray-800')),
    );
  }

  function showError(message) {
    const toast = document.createElement('p');
    toast.className = 'fill-error px-6 py-3 rounded-lg shadow-lg max-w-sm';
    toast.textContent = message;
    error.replaceChildren(toast);
  }

  recipe.ingredients.forEach((ingredient) => addIngredient(ingredient));
  recipe.instructions.forEach((step) => addStep(step));

  showLabels();
  // Some of these inputs are outside the form's element, so their events don't pass through it
  Array.from(form.elements).forEach((input) => {
    if (['dietary', 'difficulty', 'tags'].includes(input.name)) input.addEventListener('input', showLabels);
  });

  document.getElementById('add-ingredient').addEventListener('click', () => {
    addIngredient().querySelector('input').focus();
  });
  document.getElementById('add-step').addEventListener('click', () => {
    addStep('').querySelector('textarea').focus();
  });
  [[ingredients, 'add-ingredient'], [steps, 'add-step']].forEach(([list, addId]) => {
    list.addEventListener('click', (event) => {
      const button = event.target.closest('[data-remove-row]');
      if (!button) return;
      Array.from(list.children).find((row) => row.contains(button)).remove();
      numberSteps();
      document.getElementById(addId).focus();
    });
  });

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const body = { version: recipe.version };
    new FormData(form).forEach((value, key) => { body[key] = value; });
    if (tagsInput.value === tagsInput.defaultValue) delete body.tags;
    else body.tags = getTags();
    body.dietary = getDietary();
    form.querySelectorAll('[data-number]').forEach((input) => {
      body[input.name] = input.value === '' ? null : Number(input.value);
    });
    body.ingredients = Array.from(ingredients.children, (row) => {
      const ingredient = Object.fromEntries(KEYS.map((key) => [key, row.querySelector(`[data-key="${key}"]`).value]));
      if (row.dataset.row !== undefined) ingredient.row = Number(row.dataset.row);
      return ingredient;
    });
    body.instructions = Array.from(steps.children, (row) => row.querySelector('textarea').value);
    saveButtons.forEach((button) => { button.disabled = true; });
    error.replaceChildren();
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
      showError(e instanceof TypeError
        ? "Couldn't reach the server. Check your connection and try again." : e.message);
      saveButtons.forEach((button) => { button.disabled = false; });
    }
  });
}());
