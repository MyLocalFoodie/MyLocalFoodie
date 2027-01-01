/* Choosing a recipe's photo. It's shown straight away, and sent when the recipe is saved. */
(function () {
  'use strict';

  const box = document.querySelector('[data-photo]');
  if (!box) return;
  const part = (name) => box.querySelector(`[data-photo-${name}]`);
  const saved = part('saved');  // only on the edit page
  const canvas = part('new');
  const file = part('file');
  const message = part('message');
  const LONGEST_SIDE = 1200;
  let change = null;  // null, 'new' or 'remove'

  function show() {
    const kept = Boolean(saved && saved.getAttribute('src')) && change === null;
    if (saved) saved.hidden = !kept;
    canvas.hidden = change !== 'new';
    part('remove').hidden = !kept && change !== 'new';
    part('label').textContent = kept || change === 'new' ? 'Change photo' : 'Add photo';
  }

  // Phone photos are several megabytes, so they're made smaller here before they're sent
  async function draw(chosen) {
    const picture = await createImageBitmap(chosen);
    const scale = Math.min(1, LONGEST_SIDE / Math.max(picture.width, picture.height));
    canvas.width = Math.max(1, Math.round(picture.width * scale));
    canvas.height = Math.max(1, Math.round(picture.height * scale));
    const context = canvas.getContext('2d');
    context.fillStyle = 'white';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(picture, 0, 0, canvas.width, canvas.height);
    picture.close();
  }

  part('choose').addEventListener('click', () => file.click());
  file.addEventListener('change', async () => {
    const chosen = file.files[0];
    file.value = '';  // so the same photo can be chosen again
    if (!chosen) return;
    message.textContent = '';
    try {
      await draw(chosen);
      change = 'new';
    } catch {
      message.textContent = "This file can't be opened as a photo. Choose a JPEG, PNG or WebP.";
    }
    show();
  });
  part('remove').addEventListener('click', () => {
    // Without a saved photo there's nothing to remove later
    change = saved && saved.getAttribute('src') ? 'remove' : null;
    message.textContent = change ? 'The photo is removed when you save.' : '';
    show();
    part('choose').focus();
  });

  window.RecipePhoto = {
    /* Send the change, if there is one. Throws an Error that can be shown to the person. */
    async save(recipeId, version) {
      if (!change) return;
      const query = version ? `?version=${encodeURIComponent(version)}` : '';
      const body = change === 'new'
        ? await new Promise((resolve) => { canvas.toBlob(resolve, 'image/jpeg', 0.92); }) : undefined;
      let response;
      try {
        response = await fetch(`/api/v1/recipes/${encodeURIComponent(recipeId)}/photo${query}`, {
          method: change === 'new' ? 'PUT' : 'DELETE',
          credentials: 'same-origin',
          headers: { Accept: 'application/json', 'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').content },
          body,
        });
      } catch {
        throw new Error('Check your connection and try again.');
      }
      if (!response.ok) {
        const data = await response.json().catch(() => null);
        throw new Error((data && data.error) || 'Try again later.');
      }
    },
  };
}());
