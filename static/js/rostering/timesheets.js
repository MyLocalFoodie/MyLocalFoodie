/* Timesheets: the signed-in person's own hours and, for managers, their team's. */
(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const page = $('timesheets');
  const { today, el, fill, api, say, sayNotLoaded, run, button } = window.pageTools(page, $('timesheets-message'), '/api/v1/rostering/timesheets');

  /* Days are plain YYYY-MM-DD strings, so time zones can't shift them */
  const asDate = (day) => new Date(`${day}T00:00:00Z`);
  const addDays = (day, count) => new Date(asDate(day).getTime() + count * 86400000).toISOString().slice(0, 10);
  const mondayOf = (day) => addDays(day, -((asDate(day).getUTCDay() + 6) % 7));
  const label = (day) => asDate(day).toLocaleDateString('en-AU', { timeZone: 'UTC', weekday: 'short', day: 'numeric', month: 'short' });
  const plural = (count, word) => `${count} ${word}${count === 1 ? '' : 's'}`;
  const total = (items) => Math.round(items.reduce((sum, item) => sum + item.hours, 0) * 100) / 100;
  const times = (item) => `${item.start_time} to ${item.end_time}`;
  const detail = (item) => `${times(item)}, ${item.break_minutes ? `${item.break_minutes} min break` : 'no break'}`;
  const sameTimes = (a, b) => ['start_time', 'end_time', 'break_minutes'].every((key) => a[key] === b[key]);
  const STATUS = { submitted: 'Waiting for approval', approved: 'Approved', returned: 'Sent back' };

  let start = mondayOf(today);
  let latest = 0;

  const note = (text) => text && el('small', { className: 'timesheets-note' }, text);

  /* ----- The signed-in person's own ----- */
  function myRow(shift, sheet) {
    const item = sheet || shift;
    const day = label(item.date);
    const canAdd = !sheet && shift.date <= today;
    return el('li', null,
      el('span', null, el('b', null, day),
        el('small', null, sheet ? detail(sheet) : `Rostered ${detail(shift)}`),
        sheet && note(sheet.notes),
        sheet && !shift && el('small', null, 'Not rostered'),
        sheet && sheet.status === 'returned'
          ? el('small', { className: 'timesheets-differs timesheets-note' }, `Sent back: ${sheet.reason}`)
          : el('small', null, sheet ? STATUS[sheet.status] : canAdd ? 'No timesheet yet' : 'Coming up')),
      el('b', { className: 'takings-amount' }, `${item.hours} h`),
      sheet && sheet.status !== 'approved' && el('button', {
        type: 'button', className: 'takings-link', 'aria-label': `Change ${day}`, onclick: () => openHours(sheet, sheet.id, shift),
      }, 'Change'),
      canAdd && el('button', {
        type: 'button', className: 'page-button button-plain', 'aria-label': `Add hours for ${day}`, onclick: () => openHours({ ...shift, notes: '' }, null, shift),
      }, 'Add hours'));
  }

  function showMine(data) {
    const shifts = new Map(data.shifts.map((shift) => [shift.id, shift]));
    const used = new Set(data.timesheets.map((sheet) => sheet.shift_id));
    const rows = [
      ...data.timesheets.map((sheet) => {
        const shift = shifts.get(sheet.shift_id);
        return [sheet, shift && shift.date === sheet.date ? shift : undefined]; // it may have moved to another day
      }),
      ...data.shifts.filter((shift) => !used.has(shift.id)).map((shift) => [null, shift]),
    ].sort((a, b) => {
      const key = ([sheet, shift]) => `${(sheet || shift).date} ${(sheet || shift).start_time}`;
      return key(a).localeCompare(key(b));
    });
    fill($('mine'), rows.length ? rows.map(([sheet, shift]) => myRow(shift, sheet))
      : el('li', { className: 'takings-quiet' }, 'You had no shifts this week.'));
  }

  /* ----- Entering hours ----- */
  let sending = null; // { id, shiftId }

  function openHours(from, id, shift) {
    sending = { id, shiftId: shift ? shift.id : null };
    $('hours-title').textContent = shift ? `Hours for ${label(shift.date)}` : 'Unrostered work';
    $('hours-detail').textContent = shift ? `You were rostered ${detail(shift)}.` : 'For work that was not on the roster.';
    $('hours-day').hidden = Boolean(from.shift_id || shift);
    $('hours-date').max = today;
    $('hours-date').value = from.date || today;
    $('hours-start').value = from.start_time || '';
    $('hours-end').value = from.end_time || '';
    $('hours-break').value = from.break_minutes ?? 0;
    $('hours-notes').value = from.notes || '';
    $('hours-remove').hidden = !id;
    $('hours-error').hidden = true;
    $('hours').showModal();
    $('hours-start').focus();
  }

  /* Errors go inside the dialog, as the page's own message is behind it */
  async function inDialog(name, pressed, action, done) {
    await run(pressed, async () => {
      $(`${name}-error`).hidden = true;
      try {
        await action();
      } catch (error) {
        $(`${name}-error`).textContent = error.message;
        $(`${name}-error`).hidden = false;
        return;
      }
      $(name).close();
      await load();
      say(done);
    });
  }

  $('hours-form').addEventListener('submit', (event) => {
    event.preventDefault();
    const { id, shiftId } = sending;
    const body = {
      shift_id: shiftId, date: $('hours-date').value, start_time: $('hours-start').value, end_time: $('hours-end').value,
      break_minutes: Number($('hours-break').value), notes: $('hours-notes').value,
    };
    inDialog('hours', event.submitter, () => api(id ? `/${id}` : '', id ? 'PUT' : 'POST', body), 'Timesheet sent.');
  });
  $('hours-remove').addEventListener('click', (event) => {
    if (window.confirm('Remove this timesheet?')) inDialog('hours', event.currentTarget, () => api(`/${sending.id}`, 'DELETE'), 'Timesheet removed.');
  });
  $('hours-cancel').addEventListener('click', () => $('hours').close());
  $('add').addEventListener('click', () => openHours({ date: start === mondayOf(today) ? today : start }, null, null));

  /* ----- The team's ----- */
  let returning = null;

  async function approve(sheets) {
    const result = await api('/approve', 'POST', { timesheets: sheets.map(({ id, version }) => ({ id, version })) });
    await load();
    say(`Approved ${plural(result.approved, 'timesheet')}.${result.changed ? ` ${plural(result.changed, 'timesheet')} changed or removed since you opened this page.` : ''}`, result.changed > 0);
  }

  function openBack(sheet, name) {
    returning = sheet;
    $('back-detail').textContent = `${name}, ${label(sheet.date)}, ${detail(sheet)}`;
    $('back-reason').value = '';
    $('back-error').hidden = true;
    $('back').showModal();
  }
  $('back-cancel').addEventListener('click', () => $('back').close());
  $('back-form').addEventListener('submit', (event) => {
    event.preventDefault();
    inDialog('back', event.submitter, () => api(`/${returning.id}/send-back`, 'POST',
      { version: returning.version, reason: $('back-reason').value }), 'Timesheet sent back.');
  });

  const backButton = (sheet, name) => el('button', {
    type: 'button', className: 'takings-link', 'aria-label': `Send back ${name}, ${label(sheet.date)}`, onclick: () => openBack(sheet, name),
  }, 'Send back');

  function showWaiting(data) {
    $('waiting-section').hidden = !data.can_approve;
    const asRostered = data.waiting.filter((sheet) => sheet.rostered && sameTimes(sheet, sheet.rostered));
    fill($('waiting-all'), asRostered.length > 1
      && button(`Approve ${asRostered.length} that match the roster`, () => approve(asRostered), 'page-button button-main'));
    fill($('waiting'), data.waiting.length ? data.waiting.map((sheet) => {
      const matches = sheet.rostered && sameTimes(sheet, sheet.rostered);
      const approveOne = button('Approve', () => approve([sheet]));
      approveOne.setAttribute('aria-label', `Approve ${sheet.name}, ${label(sheet.date)}`);
      return el('li', null,
        el('span', null, el('b', null, sheet.name), el('small', null, `${label(sheet.date)}, ${detail(sheet)}`), note(sheet.notes)),
        el('span', null, el('b', { className: 'takings-amount' }, `${sheet.hours} h`),
          el('small', { className: matches ? '' : 'timesheets-differs' },
            matches ? 'As rostered' : sheet.rostered ? `Rostered ${detail(sheet.rostered)}` : 'Not rostered')),
        backButton(sheet, sheet.name), approveOne);
    }) : el('li', { className: 'takings-quiet' }, 'No timesheets to approve.'));
    const more = data.waiting_count - data.waiting.length;
    $('waiting-more').hidden = more <= 0;
    $('waiting-more').textContent = `${plural(more, 'more timesheet')} will show once you've dealt with these.`;
  }

  function showTeam(data) {
    $('team-section').hidden = !data.can_approve;
    fill($('team'), data.team.length ? data.team.map((person) => {
      const used = new Set(person.timesheets.map((sheet) => sheet.shift_id));
      const missing = person.shifts.filter((shift) => shift.date <= today && !used.has(shift.id));
      const approved = person.timesheets.filter((sheet) => sheet.status === 'approved');
      return el('li', null, el('details', null,
        el('summary', null,
          el('span', null, el('b', null, person.name),
            el('small', null, `${total(approved)} h approved, ${total(person.shifts)} h rostered`),
            missing.length > 0 && el('small', { className: 'timesheets-differs' }, `${plural(missing.length, 'shift')} with no timesheet`))),
        el('ul', null,
          person.timesheets.map((sheet) => el('li', null,
            el('span', null, el('b', null, label(sheet.date)), el('small', null, detail(sheet)), note(sheet.notes), el('small', null, STATUS[sheet.status])),
            el('b', { className: 'takings-amount' }, `${sheet.hours} h`),
            sheet.status === 'approved' && backButton(sheet, person.name))),
          person.shifts.filter((shift) => !used.has(shift.id)).map((shift) => el('li', null,
            el('span', null, el('b', null, label(shift.date)), el('small', null, `Rostered ${detail(shift)}`),
              el('small', null, shift.date <= today ? 'No timesheet yet' : 'Coming up')))))));
    }) : el('li', { className: 'takings-quiet' }, 'Nobody in your team was rostered this week.'));
  }

  /* ----- Loading ----- */
  async function load() {
    latest += 1;
    const request = latest; // ignore replies for a week that's no longer chosen
    const data = await api(`?start=${start}`);
    if (request !== latest) return;
    $('week').textContent = `${label(start)} to ${label(addDays(start, 6))}`;
    $('week-after').hidden = start >= mondayOf(today);
    showWaiting(data);
    showMine(data);
    showTeam(data);
    $('timesheets-body').hidden = false;
  }

  const move = (count) => (event) => run(event.currentTarget, async () => {
    const before = start;
    start = addDays(start, count);
    say('');
    try {
      await load();
    } catch (error) {
      start = before;
      throw error;
    }
  });
  $('week-before').addEventListener('click', move(-7));
  $('week-after').addEventListener('click', move(7));

  load().catch((error) => sayNotLoaded(error, 'your timesheets'));
}());
