/* Remove a recipe from My recipes or the venue's list. */
(function () {
  'use strict';

  const actions = document.getElementById('recipe-actions');
  if (!actions) return;
  const error = document.getElementById('recipe-error');

  actions.addEventListener('click', async (event) => {
    const button = event.target.closest('[data-remove]');
    if (!button || !window.confirm(button.dataset.confirm)) return;
    const list = button.dataset.remove;
    button.disabled = true;
    error.textContent = '';
    try {
      const response = await fetch(`/api/v1/recipes/${encodeURIComponent(actions.dataset.recipeId)}/${list}`, {
        method: 'DELETE',
        credentials: 'same-origin',
        headers: {
          Accept: 'application/json',
          'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').content,
        },
      });
      if (!response.ok) {
        const data = await response.json().catch(() => null);
        throw new Error((data && data.error) || 'Something went wrong. Reload the page and try again.');
      }
      window.location.assign(`/recipes/search#${list}`);
    } catch (e) {
      error.textContent = e instanceof TypeError
        ? "Couldn't reach the server. Check your connection and try again." : e.message;
      button.disabled = false;
    }
  });
}());
