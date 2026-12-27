/* Who can use Maestro, and the monthly limits for people and venues. */
(function () {
  'use strict';

  const root = document.getElementById('maestro-access');
  if (!root) return;
  const content = root.querySelector('[data-content]');
  const message = root.querySelector('[data-message]');
  let latest = 0;

  /* Text is always added as text nodes, so names can't inject HTML. */
  function el(tag, props, ...children) {
    const node = document.createElement(tag);
    Object.entries(props || {}).forEach(([key, value]) => {
      if (key in node) node[key] = value;
      else node.setAttribute(key, value);
    });
    node.append(...children.filter(Boolean));
    return node;
  }

  const money = (value) => `US$${value.toFixed(2)}`;

  function say(text, isError) {
    message.textContent = text;
    message.classList.toggle('is-error', Boolean(isError));
  }

  async function api(path, body) {
    let response;
    try {
      response = await fetch(`/api/v1/maestro/access${path}`, {
        method: body ? 'PUT' : 'GET',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': root.dataset.csrfToken },
        body: body ? JSON.stringify(body) : undefined,
      });
    } catch (_) {
      throw new Error("Couldn't reach the server. Check your connection and try again.");
    }
    const data = await response.json().catch(() => null);
    if (response.ok && data) return data;
    const error = new Error((data && data.error) || 'Something went wrong. Reload the page and try again.');
    error.status = response.status;
    throw error;
  }

  /* Save a change as soon as it's made, and put the old value back if it fails. */
  function saves(input, path, bodyFor, done) {
    const read = () => (input.type === 'checkbox' ? input.checked : input.value);
    const write = (value) => { if (input.type === 'checkbox') input.checked = value; else input.value = value; };
    let saved = read();
    input.addEventListener('change', async () => {
      const value = read();
      if (input.type === 'number' && (value === '' || !input.checkValidity())) {
        say(`Enter an amount from 0 to ${Number(input.max).toLocaleString('en-AU')}`, true);
        write(saved);
        return;
      }
      input.disabled = true;
      try {
        await api(path, bodyFor(value));
        saved = value;
        say(done(value));
      } catch (error) {
        write(saved);
        say(error.message, true);
      } finally {
        input.disabled = false;
      }
    });
    return input;
  }

  const amount = (value, max, label) => el('input', {
    type: 'number', min: 0, max, step: 0.01, value, required: true, 'aria-label': label });

  function venueCard(data) {
    const budget = data.can_change_budget && saves(
      amount(data.budget, 10000, 'Venue budget in US dollars a month'), '/budget',
      (value) => ({ venue_id: data.venue_id, limit: Number(value) }),
      (value) => { load(data.venue_id); return `Venue budget is now ${money(Number(value))} a month.`; });
    return el('section', { className: 'access-card' },
      el('h2', {}, data.venues.find((v) => v.id === data.venue_id).name),
      el('p', {}, `${money(data.spent)} of ${money(data.budget)} used this month`),
      el('progress', { max: data.budget || 1, value: data.budget ? data.spent : 1, 'aria-label': 'Budget used' }),
      budget && el('label', { className: 'access-field' }, 'Monthly budget (US$)', budget));
  }

  function personRow(person) {
    const path = `/people/${encodeURIComponent(person.id)}`;
    const enabled = saves(el('input', { type: 'checkbox', checked: person.enabled, 'aria-label': `Maestro for ${person.name}` }),
      path, (value) => ({ enabled: value }), (value) => `Maestro is now ${value ? 'on' : 'off'} for ${person.name}.`);
    const limit = saves(amount(person.limit, 1000, `Monthly allowance for ${person.name} in US dollars`),
      path, (value) => ({ limit: Number(value) }), (value) => `${person.name} can now spend ${money(Number(value))} a month.`);
    return el('li', {},
      el('div', {}, el('strong', {}, person.name), el('small', {}, person.role)),
      el('div', {}, money(person.spent), el('small', {}, `${person.questions} question${person.questions === 1 ? '' : 's'}`)),
      el('label', { className: 'access-field' }, enabled, 'On'),
      el('label', { className: 'access-field' }, 'US$', limit));
  }

  function draw(data) {
    const picker = data.venues.length > 1 && el('select', { onchange: (e) => { say(''); load(e.target.value); } },
      ...data.venues.map((v) => el('option', { value: v.id }, v.name)));
    if (picker) picker.value = data.venue_id;
    content.replaceChildren(...[
      picker && el('p', {}, el('label', { className: 'access-field' }, 'Venue', picker)),
      venueCard(data),
      el('section', { className: 'access-card' },
        el('h2', {}, 'People'),
        el('p', { className: 'access-hint' }, 'You can change people below you in the hierarchy. Allowances are per month and start again on the 1st.'),
        data.people.length ? el('ul', { className: 'access-people' }, ...data.people.map(personRow))
          : el('p', {}, 'There is no one here for you to manage.')),
    ].filter(Boolean));
  }

  async function load(venueId) {
    latest += 1;
    const request = latest; // ignore replies for a venue that's no longer selected
    try {
      const data = await api(venueId === undefined ? '' : `?venue_id=${encodeURIComponent(venueId)}`);
      if (request === latest) draw(data);
    } catch (error) {
      if (request !== latest) return;
      say(error.message, true);
      if (error.status === 401) content.replaceChildren(el('a', { href: root.dataset.loginUrl }, 'Sign in'));
    }
  }
  load();
}());
