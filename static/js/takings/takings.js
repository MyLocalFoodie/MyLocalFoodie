/* The takings page: the figures, entering a day, adding a spreadsheet, and linking a till. */
(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const page = $('takings');
  const { figures, update, money, label } = window.Takings;
  const { today, el, fill, api, say, sayNotLoaded, run, button, leftOut } = window.pageTools(page, $('takings-message'), '/api/v1/takings');
  const longDay = (day) => label(day, { weekday: 'short', day: 'numeric', month: 'short' });
  let data = null;
  let venueId = '';
  let changing = null; // the day being changed, if any
  let showAll = false;
  const FEW_DAYS = 10;

  /* ----- Days ----- */
  function change(day) {
    changing = day;
    $('enter-remove').hidden = !['hand', 'spreadsheet'].includes(day.source);
    $('enter-date').value = day.date;
    $('enter-amount').value = day.amount;
    $('enter-food').value = day.food ?? '';
    $('enter-drinks').value = day.drinks ?? '';
    $('enter-amount').focus();
    $('enter-amount').select();
  }

  function stopChanging() {
    changing = null;
    $('enter-remove').hidden = true;
    ['enter-amount', 'enter-food', 'enter-drinks'].forEach((id) => { $(id).value = ''; });
  }

  async function remove(day) {
    if (!window.confirm(`Remove the takings for ${longDay(day.date)}?`)) return;
    await api(`/days/${day.date}?venue_id=${encodeURIComponent(venueId)}`, 'DELETE');
    stopChanging();
    await load();
    say(`Removed ${longDay(day.date)}.`);
  }

  const split = (day) => (day.food === null ? 'Not split into food and drinks'
    : `Food ${money(day.food, data.currency)}, drinks ${money(day.drinks, data.currency)}`);

  function from(day) {
    if (!day.complete) return 'So far, from the till';
    const till = data.tills.find((t) => t.id === day.source);
    if (till) return `From ${till.name}`;
    return `${day.source === 'spreadsheet' ? 'From a spreadsheet' : 'Entered by hand'}${day.by ? `, ${day.by}` : ''}`;
  }

  function showDays() {
    const shown = showAll ? data.days : data.days.slice(0, FEW_DAYS);
    $('days-more').hidden = shown.length === data.days.length;
    $('days-more').textContent = `Show all ${data.days.length} days`;
    $('days').replaceChildren(...(shown.length ? shown.map((day) => {
      const name = longDay(day.date);
      return el('li', null,
        el('span', null, el('b', null, name), el('small', null, split(day)), el('small', null, from(day))),
        el('b', { className: 'takings-amount' }, money(day.amount, data.currency)),
        el('button', { type: 'button', className: 'takings-link', 'aria-label': `Change ${name}`, onclick: () => change(day) }, 'Change'));
    }) : [el('li', { className: 'takings-quiet' }, 'Nothing entered yet.')]));
  }

  $('days-more').addEventListener('click', () => {
    showAll = true;
    showDays();
  });
  $('enter-remove').addEventListener('click', (event) => run(event.currentTarget, () => remove(changing)));
  $('enter-date').addEventListener('change', () => {
    if (changing && $('enter-date').value !== changing.date) stopChanging();
  });

  $('enter').addEventListener('submit', (event) => {
    event.preventDefault();
    run(event.submitter, async () => {
      const day = $('enter-date').value;
      const saved = await api(`/days/${day}`, 'PUT', {
        amount: $('enter-amount').value, food: $('enter-food').value, drinks: $('enter-drinks').value, venue_id: venueId,
      });
      stopChanging();
      await load();
      say(`Saved ${money(saved.amount, data.currency)} for ${longDay(saved.date)}.`);
    });
  });

  /* ----- Spreadsheets ----- */
  let file = null;

  async function readSheet(columns = {}, save = false) {
    const form = new FormData();
    form.append('file', file);
    form.append('venue_id', venueId);
    Object.entries(columns).forEach(([key, value]) => form.append(key, value));
    if (save) form.append('save', '1');
    const found = await api('/spreadsheet', 'POST', form);
    if (save) {
      clearSheet();
      await load();
      say(`Saved ${found.days.length} ${found.days.length === 1 ? 'day' : 'days'} from the spreadsheet.`);
    } else showSheet(found);
  }

  function clearSheet() {
    file = null;
    $('sheet-file').value = '';
    $('sheet').replaceChildren();
  }

  function showSheet(found) {
    const joined = (key) => found[key].join(',') || 'none';
    const columns = {
      date_column: found.date_column, food_columns: joined('food_columns'), drinks_columns: joined('drinks_columns'),
      ...(found.amount_column === null ? {} : { amount_column: found.amount_column }),
    };
    const isSplit = found.food_columns.length > 0 && found.drinks_columns.length > 0;
    const choose = (text, key) => el('label', null, text, el('select', {
      onchange: (event) => run(event.target, () => readSheet({ ...columns, [key]: event.target.value })),
    }, found[key] === null && el('option', { value: '', selected: true, disabled: true }, 'Choose a column'),
    found.columns.map((name, i) => el('option', { value: i, selected: i === found[key] }, name)),
    key === 'amount_column' && isSplit && el('option', { value: 'split', selected: found[key] === 'split' }, 'Food and drinks added up')));
    const choosePart = (text, key) => el('label', null, text, el('select', {
      onchange: (event) => run(event.target, () => readSheet({ ...columns, [key]: event.target.value })),
    }, el('option', { value: 'none' }, 'None'),
    found[key].length > 1 && el('option', { value: joined(key), selected: true }, found[key].map((i) => found.columns[i]).join(' + ')),
    found.columns.map((name, i) => el('option', { value: i, selected: found[key].length === 1 && i === found[key][0] }, name))));

    const status = (day) => {
      const lines = day.lines > 1 ? `${day.lines} lines added up` : '';
      const was = day.was === null ? 'New' : day.was === day.amount ? 'No change' : `Was ${money(day.was, data.currency)}`;
      return [was, lines].filter(Boolean).join(', ');
    };
    const count = found.days.length;
    fill($('sheet'),
      el('div', { className: 'takings-form' }, choose('Dates', 'date_column'), choose('Total', 'amount_column'),
        choosePart('Food sales', 'food_columns'), choosePart('Drink sales', 'drinks_columns')),
      !isSplit && count > 0 && el('p', { className: 'takings-quiet' },
        "These days won't be split into food and drinks, so costs can't be measured against them."),
      el('ul', { className: 'takings-rows takings-preview', tabIndex: 0, 'aria-label': 'What this file adds' }, found.days.map((day) => el('li', null,
        el('span', null, el('b', null, label(day.date, { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })), isSplit && el('small', null, split(day)), el('small', null, status(day))),
        el('b', { className: 'takings-amount' }, money(day.amount, data.currency))))),
      leftOut(found),
      el('div', { className: 'takings-buttons' },
        count > 0 && button(`Save ${count} ${count === 1 ? 'day' : 'days'}`, () => readSheet(columns, true), 'page-button button-main'),
        button('Cancel', async () => clearSheet())));
    if (!count) $('sheet').querySelector('ul').remove();
  }

  $('sheet-file').addEventListener('change', (event) => {
    [file] = event.target.files;
    event.target.value = ''; // so the same file can be chosen again after fixing it
    $('sheet').replaceChildren();
    say('');
    if (file) run(event.target, () => readSheet());
  });

  /* ----- Where takings come from ----- */
  async function readTill() {
    say(`Reading ${data.till.name}…`);
    try {
      await update(page.dataset.csrfToken, venueId, load);
    } finally {
      await load();
    }
    say('');
  }

  async function startLink(till) {
    const { url } = await api('/till/start', 'POST', { till: till.id, venue_id: venueId });
    window.location.assign(url);
  }

  async function unlink() {
    const { name } = data.till;
    if (!window.confirm(`Stop reading takings from ${name}? Days already read stay here.`)) return;
    const result = await api(`/till?venue_id=${encodeURIComponent(venueId)}`, 'DELETE');
    await load();
    say(result.ended_at_till ? `${name} is unlinked.`
      : `${name} is unlinked here, but we couldn't tell ${name}. Remove this app in your ${name} account too.`);
  }

  function tillRow(till) {
    const linked = data.till && data.till.id === till.id ? data.till : null;
    let detail;
    const actions = [];
    if (linked) {
      const read = linked.updated_at && new Date(linked.updated_at).toLocaleString('en-AU', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
      detail = [linked.location_name || 'Choose which location this venue is', read && `updated ${read}`].filter(Boolean).join(', ');
      if (linked.location_id) actions.push(button('Update now', readTill));
      if (data.can_link) actions.push(button('Unlink', unlink));
    } else if (!till.ready) detail = `Not ready yet. Le Répertoire has to be registered with ${till.name} first.`;
    else if (!data.can_link) detail = 'Senior management or finance can link it.';
    else {
      detail = `Reads each day's sales by itself. You sign in at ${till.name}, and we can only read.`;
      actions.push(button(`Link ${till.name}`, () => startLink(till)));
    }
    const choice = linked && data.can_link && linked.locations.length > 1 && el('label', null, 'Location', el('select', {
      onchange: (event) => run(event.target, async () => {
        await api('/till', 'PUT', { location_id: event.target.value, venue_id: venueId });
        await load();
        await readTill();
      }),
    }, !linked.location_id && el('option', { value: '', selected: true, disabled: true }, 'Choose a location'),
    linked.locations.map((place) => el('option', { value: place.id, selected: place.id === linked.location_id }, place.name))));
    return el('li', null,
      el('span', null, el('b', null, till.name, linked && el('em', null, 'Linked')), el('small', null, detail), choice),
      actions.length > 0 && el('span', { className: 'takings-buttons' }, actions));
  }

  function showSources() {
    $('sources').replaceChildren(
      el('li', null, el('span', null, el('b', null, 'By hand or spreadsheet'),
        el('small', null, data.till ? `What you enter is kept, even if ${data.till.name} says something else.` : 'Enter each day, or add a file.'))),
      ...data.tills.map(tillRow));
  }

  /* ----- Start ----- */
  async function load() {
    data = await api(`?date=${today}${venueId ? `&venue_id=${encodeURIComponent(venueId)}` : ''}`);
    venueId = data.venue_id;
    $('venue').replaceChildren(...data.venues.map((v) => el('option', { value: v.id, selected: v.id === venueId }, v.name)));
    $('venue-choice').hidden = data.venues.length < 2;
    $('figures').replaceChildren(...figures(data, today));
    showDays();
    showSources();
    $('takings-body').hidden = false;
  }

  $('venue').addEventListener('change', (event) => {
    venueId = event.target.value;
    clearSheet();
    stopChanging();
    say('');
    run(event.target, start);
  });

  async function start() {
    await load();
    if (data.update_due) await readTill();
  }

  /* Coming back from the till's sign-in page */
  async function finishLink() {
    const answer = new URLSearchParams(window.location.search);
    const code = answer.get('code');
    window.history.replaceState(null, '', window.location.pathname); // the code only works once
    if (answer.get('link') === 'stopped') return "The till wasn't linked.";
    if (!code) return '';
    say('Linking your till…');
    const linked = await api('/till/finish', 'POST', { code, state: answer.get('state') });
    venueId = linked.venue_id;
    return '';
  }

  (async () => {
    $('enter-date').value = $('enter-date').max = today;
    let note = '';
    try {
      note = await finishLink();
    } catch (error) {
      note = error.message;
    }
    try {
      say('Loading…');
      await start();
      say(note, Boolean(note));
    } catch (error) {
      sayNotLoaded(error, 'takings');
    }
  })();
}());
