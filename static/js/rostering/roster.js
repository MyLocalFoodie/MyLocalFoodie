/* "My schedule" and, on the Rosters page, the team roster. */
(function () {
  'use strict';

  const mySection = document.getElementById('my-schedule');
  const teamSection = document.getElementById('team-roster');
  if (!mySection) return;

  /* ----- Dates: plain YYYY-MM-DD strings, so time zones can't shift the day ----- */
  const pad = (n) => String(n).padStart(2, '0');
  const now = new Date();
  const today = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  const asDate = (day) => new Date(`${day}T00:00:00Z`);
  const addDays = (day, count) => new Date(asDate(day).getTime() + count * 86400000).toISOString().slice(0, 10);
  const mondayOf = (day) => addDays(day, -((asDate(day).getUTCDay() + 6) % 7));
  const label = (day, options) => asDate(day).toLocaleDateString('en-AU', { timeZone: 'UTC', ...options });
  const shortDay = (day) => label(day, { weekday: 'short', day: 'numeric', month: 'short' });

  let start = mondayOf(today);
  let venueId = '';
  let areaId = '';
  let latest = 0;
  const week = () => [0, 1, 2, 3, 4, 5, 6].map((n) => addDays(start, n));

  /* Text is always added as text nodes, so names and notes can't inject HTML. */
  function el(tag, props, ...children) {
    const node = document.createElement(tag);
    Object.entries(props || {}).forEach(([key, value]) => {
      if (value === undefined || value === null || value === false) return;
      if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
      else if (key in node) node[key] = value;
      else node.setAttribute(key, value);
    });
    node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
    return node;
  }

  async function api(path, method = 'GET', body) {
    let response;
    try {
      response = await fetch(`/api/v1/rostering/${path}`, {
        method,
        credentials: 'same-origin',
        headers: {
          Accept: 'application/json',
          ...(method !== 'GET' ? { 'X-CSRFToken': mySection.dataset.csrfToken } : {}),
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

  const times = (shift) => (shift.is_rdo ? 'Day off' : `${shift.start_time} – ${shift.end_time}`);
  const plural = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`;
  const total = (shifts) => Math.round(shifts.reduce((sum, s) => sum + s.hours, 0) * 100) / 100;
  const show = (section, ...content) => section.querySelector('[data-content]').replaceChildren(...content.filter(Boolean));

  function problem(error) {
    if (error.status === 401) {
      return el('p', { className: 'roster-message' }, el('a', { href: mySection.dataset.loginUrl }, 'Sign in'), ' to see your roster.');
    }
    return el('p', { className: 'roster-message roster-message--error', role: 'alert' }, error.message);
  }

  function weekBar(...extra) {
    const go = (day) => () => { start = day; load(); };
    return el('div', { className: 'roster-bar' },
      el('strong', { 'aria-live': 'polite' }, `${shortDay(start)} – ${shortDay(addDays(start, 6))}`),
      extra,
      el('button', { type: 'button', className: 'roster-button', onclick: go(addDays(start, -7)) }, 'Previous week'),
      el('button', { type: 'button', className: 'roster-button', onclick: go(mondayOf(today)) }, 'This week'),
      el('button', { type: 'button', className: 'roster-button', onclick: go(addDays(start, 7)) }, 'Next week'));
  }

  /* ----- My schedule ----- */
  function drawMine(data) {
    const working = data.shifts.filter((s) => !s.is_rdo);
    show(mySection,
      weekBar(),
      el('p', { className: 'roster-message' },
        `${plural(working.length, 'shift')}, ${plural(total(working), 'hour')}`
        + (data.open_shifts.length ? `. ${plural(data.open_shifts.length, 'open shift')} in your work area.` : '')),
      el('ul', { className: 'roster-days' }, week().map((day) => {
        const shifts = data.shifts.filter((s) => s.date === day);
        const classes = ['roster-day', shifts.some((s) => !s.is_rdo) && 'roster-day--shift', day === today && 'roster-day--today'];
        return el('li', { className: classes.filter(Boolean).join(' ') },
          el('strong', {}, shortDay(day)),
          el('div', {}, shifts.length
            ? shifts.map((s) => [el('span', {}, times(s)), s.notes ? el('span', {}, s.notes) : null]).flat()
            : el('span', {}, 'Not rostered')));
      })));
  }

  /* ----- Team roster ----- */
  function filter(text, value, options, onchange) {
    const select = el('select', { onchange: (e) => onchange(e.target.value) },
      options.map((o) => el('option', { value: o.id }, o.name)));
    select.value = value;
    return el('label', { className: 'roster-filter' }, text, select);
  }

  function shiftCard(shift, who, data) {
    const classes = ['roster-shift', shift.is_rdo && 'roster-shift--off', shift.status === 'draft' && 'roster-shift--draft'];
    const props = { className: classes.filter(Boolean).join(' ') };
    const area = !shift.linking_id && data.work_areas.find((a) => a.id === shift.work_area_id);
    const content = [times(shift), area ? el('small', {}, area.name) : null, shift.status === 'draft' ? el('small', {}, 'Draft') : null, shift.notes ? el('small', {}, shift.notes) : null];
    if (!shift.can_edit) return el('div', props, content);
    return el('button', {
      ...props, type: 'button', 'aria-label': `Edit ${who}, ${shortDay(shift.date)}, ${times(shift)}`, onclick: () => openForm(shift, data),
    }, content);
  }

  function row(title, detail, shifts, who, addShift, data) {
    return el('tr', {},
      el('th', { scope: 'row' }, title, el('small', {}, detail)),
      week().map((day) => el('td', {},
        shifts.filter((s) => s.date === day).map((s) => shiftCard(s, who, data)),
        addShift ? el('button', {
          type: 'button', className: 'roster-add', 'aria-label': `Add shift for ${who}, ${shortDay(day)}`,
          onclick: () => openForm({ date: day, ...addShift }, data),
        }, '+') : null)),
      el('td', {}, String(total(shifts))));
  }

  function drawTeam(data) {
    venueId = data.venue_id || '';
    const openArea = data.work_areas.find((a) => a.can_edit && (!areaId || a.id === areaId));
    const openShifts = data.shifts.filter((s) => !s.linking_id);
    const filters = [
      data.venues.length > 1 && filter('Venue', venueId, data.venues, (v) => { venueId = v; areaId = ''; load(); }),
      data.work_areas.length > 1 && filter('Work area', areaId, [{ id: '', name: 'All work areas' }, ...data.work_areas],
        (v) => { areaId = v; load(); }),
    ].filter(Boolean);

    show(teamSection,
      filters.length ? el('div', { className: 'roster-bar' }, filters) : null,
      el('div', { className: 'roster-scroll', tabIndex: 0, role: 'region', 'aria-label': 'Team roster' },
        el('table', { className: 'roster-table' },
          el('thead', {}, el('tr', {},
            el('th', { scope: 'col' }, 'Staff'), week().map((day) => el('th', { scope: 'col' }, shortDay(day))), el('th', { scope: 'col' }, 'Hours'))),
          el('tbody', {},
            data.staff.map((p) => row(p.name, [p.role_name, p.work_area_name].filter(Boolean).join(', '),
              data.shifts.filter((s) => s.linking_id === p.linking_id), p.name, p.can_edit && { linking_id: p.linking_id }, data)),
            openShifts.length || openArea
              ? row('Open shifts', 'Nobody assigned yet', openShifts, 'an open shift', openArea && { linking_id: '', work_area_id: openArea.id }, data)
              : null))));
  }

  /* ----- Shift form ----- */
  function openForm(shift, data) {
    const message = el('p', { className: 'roster-message roster-message--error', role: 'alert' });
    const areas = data.work_areas.filter((a) => a.can_edit);
    // Keep the current person in the list, even if they have since moved or left
    const people = data.staff.filter((p) => p.can_edit || (shift.id && p.linking_id === shift.linking_id));
    const option = (value, text) => el('option', { value }, text);

    const person = el('select', {}, option('', 'Open shift (nobody yet)'), people.map((p) => option(p.linking_id, p.name)));
    person.value = shift.linking_id || '';
    const area = el('select', {}, areas.map((a) => option(a.id, a.name)));
    area.value = shift.work_area_id || (areas[0] && areas[0].id) || '';
    const date = el('input', { type: 'date', required: true, value: shift.date });
    const off = el('input', { type: 'checkbox', checked: Boolean(shift.is_rdo) });
    const from = el('input', { type: 'time', value: shift.start_time || '09:00' });
    const to = el('input', { type: 'time', value: shift.end_time || '17:00' });
    const rest = el('input', { type: 'number', min: 0, step: 1, value: String(shift.break_minutes ?? 30) });
    const notes = el('textarea', { rows: 2, maxLength: 500, value: shift.notes || '' });

    const field = (text, input, wide) => el('label', { className: wide ? 'roster-wide' : '' }, text, input);
    const areaField = field('Work area', area, true);
    const offField = el('label', { className: 'roster-wide' }, off, ' Day off');
    const timeFields = [field('Start', from), field('Finish', to), field('Unpaid break (minutes)', rest, true)];

    function update() {
      const open = !person.value;
      areaField.hidden = !open;
      offField.hidden = open;
      if (open) off.checked = false;
      timeFields.forEach((f) => { f.hidden = off.checked; });
      [from, to].forEach((input) => { input.required = !off.checked; });
      rest.disabled = off.checked;
    }
    person.addEventListener('change', update);
    off.addEventListener('change', update);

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
        const body = {
          linking_id: person.value || null,
          venue_id: data.venue_id,
          work_area_id: area.value,
          date: date.value,
          is_rdo: off.checked,
          start_time: off.checked ? null : from.value,
          end_time: off.checked ? null : to.value,
          break_minutes: off.checked ? 0 : Number(rest.value),
          notes: notes.value,
          status: event.submitter ? event.submitter.value : 'published',
        };
        send(() => (shift.id ? api(`shifts/${shift.id}`, 'PUT', body) : api('shifts', 'POST', body)));
      },
    },
    el('h3', {}, shift.id ? 'Edit shift' : 'New shift'), message,
    el('div', { className: 'roster-fields' },
      field('Who', person, true), areaField, field('Date', date, true), offField, timeFields, field('Notes', notes, true)),
    el('div', { className: 'roster-actions' },
      shift.id ? el('button', {
        type: 'button',
        className: 'roster-button roster-button--danger',
        onclick() { if (window.confirm('Delete this shift?')) send(() => api(`shifts/${shift.id}`, 'DELETE')); },
      }, 'Delete') : null,
      el('button', { type: 'button', className: 'roster-button', onclick: () => dialog.close() }, 'Cancel'),
      el('button', { type: 'submit', className: 'roster-button', value: 'draft' }, 'Save as draft'),
      el('button', { type: 'submit', className: 'roster-button roster-button--main', value: 'published' }, 'Publish')));

    const dialog = el('dialog', { className: 'roster-dialog', 'aria-label': shift.id ? 'Edit shift' : 'New shift', onclose: () => dialog.remove() }, form);
    teamSection.append(dialog);
    update();
    dialog.showModal();
  }

  /* ----- Loading ----- */
  async function load() {
    latest += 1;
    const request = latest; // ignore replies for a week or venue that's no longer selected
    const query = new URLSearchParams({ start });
    const teamQuery = new URLSearchParams({ start });
    if (venueId) teamQuery.set('venue_id', venueId);
    if (areaId) teamQuery.set('work_area_id', areaId);

    const draw = async (promise, section, onData, withBar) => {
      try {
        const data = await promise;
        if (request === latest) onData(data);
      } catch (error) {
        if (request === latest) show(section, withBar && error.status !== 401 ? weekBar() : null, problem(error));
      }
    };
    await Promise.all([
      draw(api(`my-week?${query}`), mySection, drawMine, true),
      teamSection ? draw(api(`week?${teamQuery}`), teamSection, drawTeam) : null,
    ]);
  }

  load();
}());
