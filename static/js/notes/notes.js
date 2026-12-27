/* Private notes, and the venue and work area notice boards. */
(function () {
  'use strict';

  const root = document.getElementById('notes');
  if (!root) return;
  const content = root.querySelector('[data-content]');
  let venueId = '';
  let latest = 0;

  /* Text is always added as text nodes, so notes and names can't inject HTML. */
  function el(tag, props, ...children) {
    const node = document.createElement(tag);
    Object.entries(props || {}).forEach(([key, value]) => {
      if (value === undefined || value === null || value === false) return;
      if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
      else if (key in node) node[key] = value;
      else node.setAttribute(key, value);
    });
    node.append(...children.flat().filter(Boolean));
    return node;
  }

  async function api(path = '', method = 'GET', body) {
    let response;
    try {
      response = await fetch(`/api/v1/notes${path}`, {
        method,
        credentials: 'same-origin',
        headers: {
          Accept: 'application/json',
          ...(method !== 'GET' ? { 'X-CSRFToken': root.dataset.csrfToken } : {}),
          ...(body ? { 'Content-Type': 'application/json' } : {}),
        },
        body: body ? JSON.stringify(body) : undefined,
      });
    } catch (_) {
      throw new Error("Couldn't reach the server. Check your connection and try again.");
    }
    const data = await response.json().catch(() => null);
    if (!response.ok || !data) {
      const error = new Error((data && data.error) || 'Something went wrong. Reload the page and try again.');
      error.status = response.status;
      throw error;
    }
    return data;
  }

  const day = (value) => new Date(value).toLocaleDateString('en-AU', { day: 'numeric', month: 'short', year: 'numeric' });

  function details(note, isNotice) {
    if (!isNotice) return day(note.updated_at);
    return `${note.author}, ${day(note.created_at)}${note.editor ? `. Edited by ${note.editor}, ${day(note.updated_at)}` : ''}`;
  }

  function card(note, board) {
    return el('li', { className: `note${board.isNotice ? ' note--notice' : ''}` },
      el('h3', {}, note.title),
      note.text && el('p', {}, note.text),
      el('footer', {},
        el('span', {}, details(note, board.isNotice)),
        note.can_edit && el('button', {
          type: 'button', className: 'notes-button', 'aria-label': `Edit ${note.title}`, onclick: () => openForm(board, note),
        }, 'Edit')));
  }

  function section(board) {
    return el('section', { className: 'notes-section', 'aria-label': board.heading },
      el('div', { className: 'notes-bar' },
        el('div', {}, el('h2', {}, board.heading), el('p', {}, board.audience)),
        board.can_post && el('button', {
          type: 'button', className: 'notes-button', 'aria-label': `${board.add}: ${board.heading}`, onclick: () => openForm(board),
        }, board.add)),
      board.notes.length
        ? el('ul', { className: 'notes-list' }, board.notes.map((note) => card(note, board)))
        : el('p', { className: 'notes-message' }, board.isNotice ? 'No notices yet.' : 'No notes yet.'));
  }

  function draw(data) {
    venueId = data.venue_id || '';
    const boards = data.boards.map((board) => ({
      ...board,
      isNotice: true,
      heading: `${board.name} notice board`,
      audience: board.scope === 'venue' ? 'Everyone at this venue can see these.' : 'Everyone in this work area can see these.',
      add: 'Add notice',
    }));
    const mine = {
      scope: 'personal', can_post: true, notes: data.personal, heading: 'My notes', audience: 'Only you can see these.', add: 'Add note',
    };
    const picker = data.venues.length > 1 && el('select', { onchange: (e) => { venueId = e.target.value; load(); } },
      data.venues.map((v) => el('option', { value: v.id }, v.name)));
    if (picker) picker.value = venueId;
    content.replaceChildren(...[
      section(mine),
      picker && el('label', { className: 'notes-field notes-field--venue' }, 'Venue', picker),
      ...boards.map(section),
    ].filter(Boolean));
  }

  function openForm(board, note) {
    const message = el('p', { className: 'notes-message notes-message--error', role: 'alert' });
    const title = el('input', { type: 'text', required: true, maxLength: 100, value: note ? note.title : '' });
    const text = el('textarea', { rows: 6, maxLength: 5000, value: note ? note.text : '' });
    const kind = board.isNotice ? 'notice' : 'note';

    async function send(action) {
      message.textContent = '';
      const buttons = [...dialog.querySelectorAll('button')];
      buttons.forEach((b) => { b.disabled = true; });
      try {
        await action();
        dialog.close();
        load();
      } catch (error) {
        message.textContent = error.message;
        buttons.forEach((b) => { b.disabled = false; });
      }
    }

    const form = el('form', {
      onsubmit(event) {
        event.preventDefault();
        const body = { title: title.value, text: text.value };
        send(() => (note
          ? api(`/${note.id}`, 'PUT', body)
          : api('', 'POST', { ...body, scope: board.scope, venue_id: board.venue_id, work_area_id: board.work_area_id })));
      },
    },
    el('h2', {}, `${note ? 'Edit' : 'New'} ${kind}`),
    el('p', { className: 'notes-message' }, board.isNotice ? `${board.heading}. ${board.audience}` : board.audience),
    message,
    el('label', { className: 'notes-field' }, 'Title', title),
    el('label', { className: 'notes-field' }, 'Text', text),
    el('div', { className: 'notes-actions' },
      note && note.can_delete && el('button', {
        type: 'button',
        className: 'notes-button notes-button--danger',
        onclick() { if (window.confirm(`Delete this ${kind}?`)) send(() => api(`/${note.id}`, 'DELETE')); },
      }, 'Delete'),
      el('button', { type: 'button', className: 'notes-button', onclick: () => dialog.close() }, 'Cancel'),
      el('button', { type: 'submit', className: 'notes-button notes-button--main' }, 'Save')));

    const dialog = el('dialog', { className: 'notes-dialog', 'aria-label': `${note ? 'Edit' : 'New'} ${kind}`, onclose: () => dialog.remove() }, form);
    root.append(dialog);
    dialog.showModal();
  }

  async function load() {
    latest += 1;
    const request = latest; // ignore replies for a venue that's no longer selected
    try {
      const data = await api(venueId ? `?venue_id=${encodeURIComponent(venueId)}` : '');
      if (request === latest) draw(data);
    } catch (error) {
      if (request !== latest) return;
      content.replaceChildren(error.status === 401
        ? el('p', { className: 'notes-message' }, el('a', { href: root.dataset.loginUrl }, 'Sign in'), ' to see your notes and notice boards.')
        : el('p', { className: 'notes-message notes-message--error', role: 'alert' }, error.message));
    }
  }
  load();
}());
