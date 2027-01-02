/* The costs page: the figures, entering a cost, adding a spreadsheet, and setting targets. */
(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const { money, label } = window.Takings;
  const { figures, percent, weekName } = window.Costs;
  const { today, el, fill, api, say, sayNotLoaded, run, button, leftOut } = window.pageTools($('costs'), $('costs-message'), '/api/v1/costs');
  const COVERS = { 1: 'That day', 7: 'The week up to it', 14: 'The two weeks up to it' };
  const FEW = 10;
  const costs = (count) => `${count} ${count === 1 ? 'cost' : 'costs'}`;
  const longDay = (day) => label(day, { weekday: 'short', day: 'numeric', month: 'short' });
  const atVenue = () => `?venue_id=${encodeURIComponent(venueId)}`;
  const typeName = (id) => data.types.find((type) => type.id === id).name;
  const money2 = (amount) => money(amount, data.currency);
  let data = null;
  let venueId = '';
  let changing = null; // the cost being changed, if any
  let showAll = false;

  /* ----- One cost ----- */
  function nameDate() {
    $('enter-date-name').textContent = $('enter-days').value === '1' ? 'Date' : 'Last day';
  }

  function edit(cost) {
    changing = cost;
    $('enter-title').textContent = cost ? `Change ${cost.name.toLowerCase()}, ${longDay(cost.date)}` : 'Enter a cost';
    $('enter-amount').value = cost ? cost.amount : '';
    $('enter-note').value = cost ? cost.note : '';
    if (cost) {
      $('enter-type').value = cost.type;
      $('enter-date').value = cost.date;
      $('enter-days').value = cost.days;
      $('enter-amount').focus();
    }
    nameDate();
    $('enter-cancel').hidden = $('enter-remove').hidden = !cost;
    $('enter-undo').hidden = !(cost && cost.import_id);
  }

  async function saved(text) {
    edit(null);
    await load();
    say(text);
  }

  $('enter-days').addEventListener('change', nameDate);
  $('enter-type').addEventListener('change', () => {
    if (changing) return;
    $('enter-days').value = $('enter-type').value === 'wages' ? '7' : '1'; // wages are mostly weekly
    nameDate();
  });
  $('enter-cancel').addEventListener('click', () => edit(null));
  $('enter').addEventListener('submit', (event) => {
    event.preventDefault();
    run($('enter-save'), async () => {
      const cost = await api(changing ? `/entries/${changing.id}` : '/entries', changing ? 'PUT' : 'POST', {
        type: $('enter-type').value, amount: $('enter-amount').value, date: $('enter-date').value,
        days: Number($('enter-days').value), note: $('enter-note').value, venue_id: venueId,
      });
      await saved(`Saved ${money2(cost.amount)} for ${cost.name.toLowerCase()}, ${longDay(cost.date)}.`);
    });
  });
  $('enter-remove').addEventListener('click', (event) => run(event.currentTarget, async () => {
    if (!window.confirm(`Remove ${money2(changing.amount)} for ${changing.name.toLowerCase()}, ${longDay(changing.date)}?`)) return;
    await api(`/entries/${changing.id}`, 'DELETE');
    await saved('Removed.');
  }));

  async function undo(importId) {
    if (!window.confirm('Remove every cost that came from that spreadsheet?')) return;
    const { removed } = await api(`/imports/${importId}${atVenue()}`, 'DELETE');
    await saved(`Removed ${costs(removed)}.`);
  }
  $('enter-undo').addEventListener('click', (event) => run(event.currentTarget, () => undo(changing.import_id)));

  function showEntered() {
    const shown = showAll ? data.costs : data.costs.slice(0, FEW);
    $('entered-more').hidden = shown.length === data.costs.length;
    $('entered-more').textContent = data.costs.length < data.costs_count ? `Show the latest ${data.costs.length}` : `Show all ${data.costs.length}`;
    $('entered').replaceChildren(...(shown.length ? shown.map((cost) => {
      const day = cost.days === 1 ? longDay(cost.date) : `${cost.days} days to ${longDay(cost.date)}`;
      return el('li', null,
        el('span', null, el('b', null, cost.note ? `${cost.name}, ${cost.note}` : cost.name),
          el('small', null, [day, cost.source === 'spreadsheet' ? 'from a spreadsheet' : cost.by && `by ${cost.by}`].filter(Boolean).join(', '))),
        el('b', { className: 'takings-amount' }, money2(cost.amount)),
        el('button', { type: 'button', className: 'takings-link', 'aria-label': `Change ${cost.name}, ${money2(cost.amount)}, ${day}`, onclick: () => edit(cost) }, 'Change'));
    }) : [el('li', { className: 'takings-quiet' }, 'Nothing entered in the last five weeks.')]));
  }

  $('entered-more').addEventListener('click', () => {
    showAll = true;
    showEntered();
  });

  /* ----- Spreadsheets ----- */
  let file = null;

  function clearSheet() {
    file = null;
    $('sheet-file').value = '';
    $('sheet').replaceChildren();
  }

  async function readSheet(choices = {}, save = false) {
    const form = new FormData();
    form.append('file', file);
    form.append('venue_id', venueId);
    Object.entries(choices).forEach(([key, value]) => value !== null && form.append(key, value));
    if (save) form.append('save', '1');
    const found = await api('/spreadsheet', 'POST', form);
    if (!save) {
      showSheet(found);
      return;
    }
    clearSheet();
    await load();
    say(`Saved ${costs(found.count)} from the spreadsheet. `);
    $('costs-message').append(el('button', { type: 'button', className: 'takings-link', onclick: (event) => run(event.currentTarget, () => undo(found.import_id)) }, 'Undo'));
  }

  function showSheet(found) {
    const choices = Object.fromEntries(['date_column', 'amount_column', 'note_column', 'type', 'wage_days'].map((key) => [key, found[key]]));
    const choose = (text, key, options, none) => el('label', null, text, el('select', {
      onchange: (event) => run(event.target, () => readSheet({ ...choices, [key]: event.target.value })),
    }, choices[key] === null && el('option', { value: '', selected: true, disabled: true }, none || 'Choose'),
    options.map(([value, name]) => el('option', { value, selected: String(value) === String(choices[key]) }, name))));
    const columns = found.columns.map((name, i) => [i, name]);
    const hasWages = found.totals.some((total) => total.type === 'wages');

    fill($('sheet'),
      el('div', { className: 'takings-form' },
        choose('What are these?', 'type', [
          ...data.types.map((type) => [type.id, `All ${type.name.toLowerCase()}`]),
          ...(found.has_own_columns ? [['own', 'A column for each type']] : []),
          ...columns.filter(([i]) => i !== found.date_column).map(([i, name]) => [`column:${i}`, `It says under “${name}”`]),
        ]),
        found.type !== 'own' && choose('Amounts', 'amount_column', columns),
        choose('Dates', 'date_column', columns),
        choose('Supplier or note', 'note_column', columns, 'None'),
        hasWages && choose('Each wage line covers', 'wage_days', data.covers.map((days) => [days, COVERS[days]]))),
      found.count > 0 && [
        el('p', { className: 'takings-quiet' }, `Adds ${found.totals.map((total) => `${money2(total.amount)} of ${total.name.toLowerCase()}`).join(', ')}.`),
        el('ul', { className: 'takings-rows takings-preview', tabIndex: 0, 'aria-label': 'What this file adds' }, found.lines.map((line) => el('li', null,
          el('span', null, el('b', null, line.note ? `${typeName(line.type)}, ${line.note}` : typeName(line.type)),
            el('small', null, label(line.date, { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' }))),
          el('b', { className: 'takings-amount' }, money2(line.amount)))),
        found.count > found.lines.length && el('li', { className: 'takings-quiet' }, `and ${found.count - found.lines.length} more`)),
      ],
      found.already_entered > 0 && el('p', { className: 'takings-quiet' },
        `${costs(found.already_entered)} already entered, so left out.`),
      found.wages_left_out > 0 && el('p', { className: 'takings-quiet' },
        'The wages in this file are left out. Only senior management and finance can add them.'),
      leftOut(found),
      el('div', { className: 'takings-buttons' },
        found.count > 0 && button(`Save ${costs(found.count)}`, () => readSheet(choices, true), 'page-button button-main'),
        button('Cancel', async () => clearSheet())));
  }

  $('sheet-file').addEventListener('change', (event) => {
    [file] = event.target.files;
    event.target.value = ''; // so the same file can be chosen again after fixing it
    $('sheet').replaceChildren();
    say('');
    if (file) run(event.target, () => readSheet());
  });

  /* ----- Targets ----- */
  function showTargets() {
    $('targets').replaceChildren(...(data.can_set_targets ? [
      ...data.types.map((type) => el('label', null, `${type.name}, %`, el('input', {
        type: 'text', inputMode: 'decimal', autocomplete: 'off', name: type.id, placeholder: 'None', value: data.targets[type.id] ?? '',
      }))),
      el('button', { type: 'submit', className: 'page-button button-main' }, 'Save targets'),
    ] : [el('p', null, data.types.filter((type) => data.targets[type.id]).map((type) => `${type.name} ${percent(data.targets[type.id])}`).join(', ')
      || 'Senior management or finance can set these.')]));
  }

  $('targets').addEventListener('submit', (event) => {
    event.preventDefault();
    run(event.submitter, async () => {
      await api('/targets', 'PUT', { venue_id: venueId, targets: Object.fromEntries(new FormData(event.target)) });
      await load();
      say('Saved your targets.');
    });
  });

  /* ----- Weeks ----- */
  function showWeeks() {
    $('weeks-head').replaceChildren(...['Week', ...data.types.map((type) => type.name)].map((name) => el('th', { scope: 'col' }, name)));
    $('weeks').replaceChildren(...data.weeks.map((week) => el('tr', null,
      el('th', { scope: 'row' }, weekName(week), el('small', null, week.takings === null ? 'No takings entered'
        : `${week.finished ? '' : 'So far, '}${money2(week.takings)} without ${data.tax}${week.finished && week.takings_days < 7 ? `, ${week.takings_days} of 7 days` : ''}`)),
      week.costs.map((cost) => {
        const over = week.finished && cost.over > 0;
        return el('td', { className: over ? 'costs-over' : '', title: over ? 'Over target' : null },
          cost.percent === null ? '–' : percent(cost.percent), cost.amount !== null && el('small', null, money2(cost.amount)));
      }))));
  }

  /* ----- Start ----- */
  async function load() {
    data = await api(`?date=${today}${venueId ? `&venue_id=${encodeURIComponent(venueId)}` : ''}`);
    venueId = data.venue_id;
    $('venue').replaceChildren(...data.venues.map((v) => el('option', { value: v.id, selected: v.id === venueId }, v.name)));
    $('venue-choice').hidden = data.venues.length < 2;
    document.querySelectorAll('.tax-name').forEach((name) => { name.textContent = data.tax; });
    if (!$('enter-type').options.length) {
      $('enter-type').append(...data.types.map((type) => el('option', { value: type.id }, type.name)));
      $('enter-days').append(...data.covers.map((days) => el('option', { value: days }, COVERS[days])));
    }
    $('figures').replaceChildren(...figures(data));
    showTargets();
    showEntered();
    showWeeks();
    $('costs-body').hidden = false;
  }

  $('venue').addEventListener('change', (event) => {
    venueId = event.target.value;
    clearSheet();
    edit(null);
    say('');
    run(event.target, load);
  });

  (async () => {
    $('enter-date').value = $('enter-date').max = today;
    say('Loading…');
    try {
      await load();
      say('');
    } catch (error) {
      sayNotLoaded(error, 'costs');
    }
  })();
}());
