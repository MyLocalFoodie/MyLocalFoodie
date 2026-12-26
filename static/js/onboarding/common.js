/* Shared step-by-step form used by the company, venue and employee pages. */
(function () {
  'use strict';

  const root = document.getElementById('onboarding');
  const STATES = ['ACT', 'NSW', 'NT', 'QLD', 'SA', 'TAS', 'VIC', 'WA'];
  let nextId = 0;

  /* Text is always added as text nodes, so names from the database can't inject HTML. */
  function el(tag, props, ...children) {
    const node = document.createElement(tag);
    Object.entries(props || {}).forEach(([key, value]) => {
      if (value === undefined || value === null || value === false) return;
      if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
      else if (key in node && key !== 'list') node[key] = value;
      else node.setAttribute(key, value);
    });
    node.append(...children.flat().filter((child) => child !== null && child !== undefined));
    return node;
  }

  async function api(path, { body, token } = {}) {
    const headers = { Accept: 'application/json' };
    if (token) headers.Authorization = `Bearer ${token}`;
    if (body) {
      headers['Content-Type'] = 'application/json';
      headers['X-CSRFToken'] = document.querySelector('meta[name="csrf-token"]').content;
    }
    let response;
    try {
      response = await fetch(`/api/v1/onboarding/${path}`, {
        method: body ? 'POST' : 'GET',
        headers,
        credentials: 'same-origin',
        body: body ? JSON.stringify(body) : undefined,
      });
    } catch (_) {
      throw new Error("Couldn't reach the server. Check your connection and try again.");
    }
    const data = await response.json().catch(() => null);
    if (!response.ok || data === null) {
      const error = new Error((data && data.error) || 'Something went wrong. Reload the page and try again.');
      error.status = response.status;
      throw error;
    }
    return data;
  }

  const checks = {
    phone(value) {
      const phone = value.replace(/[\s\-()]/g, '');
      const ok = [/^0[23478]\d{8}$/, /^(1300|1800)\d{6}$/, /^\+61[23478]\d{8}$/].some((p) => p.test(phone));
      return ok ? '' : 'Enter an Australian phone number, such as 0412 345 678';
    },
    postcode: (value) => (/^\d{4}$/.test(value) ? '' : 'Enter a 4-digit postcode'),
    acn(value) {
      const digits = value.replace(/\s/g, '');
      if (!/^\d{9}$/.test(digits)) return 'An ACN has 9 digits';
      const sum = [...digits.slice(0, 8)].reduce((total, d, i) => total + d * (8 - i), 0);
      return (10 - (sum % 10)) % 10 === Number(digits[8]) ? '' : "This ACN isn't valid. Check the digits.";
    },
    password(value) {
      const ok = value.length >= 12 && [/[a-z]/, /[A-Z]/, /\d/, /[^A-Za-z0-9]/].every((p) => p.test(value));
      return ok ? '' : 'Use 12 or more characters with upper and lower case letters, a number and a symbol';
    },
    positive: (value) => (Number(value) > 0 ? '' : 'Enter an amount above zero'),
  };

  /* A labelled input or select that reads from and writes to `data[name]`. */
  function field(data, spec) {
    const id = `ob-field-${nextId += 1}`;
    const required = spec.required !== false;
    const hintId = spec.hint ? `${id}-hint` : undefined;
    let input;

    if (spec.options) {
      input = el('select', { id, name: spec.name, required }, el('option', { value: '' }, 'Select…'));
      spec.options.forEach((option) => {
        const make = (o) => el('option', { value: o.value }, o.label);
        input.append(option.options
          ? el('optgroup', { label: option.label }, option.options.map(make))
          : make(option));
      });
    } else {
      input = el('input', {
        id, name: spec.name, required, type: spec.type || 'text',
        min: spec.min, max: spec.max, step: spec.type === 'number' ? 'any' : undefined,
        minLength: spec.minLength, maxLength: spec.maxLength, autocomplete: spec.autocomplete || 'off',
      });
    }
    if (hintId) input.setAttribute('aria-describedby', hintId);
    input.value = data[spec.name] ?? '';

    const validate = () => {
      const value = input.value.trim();
      let problem = '';
      if (required && !value) problem = 'Fill in this field';
      else if (value && spec.check) problem = spec.check(value);
      input.setCustomValidity(problem);
    };
    const update = () => {
      data[spec.name] = spec.type === 'password' ? input.value : input.value.trim();
      validate();
    };
    input.addEventListener('input', update);
    input.addEventListener('change', () => { update(); if (spec.onchange) spec.onchange(input.value); });
    validate();

    return el('div', { className: `ob-field${spec.wide ? ' ob-wide' : ''}` },
      el('label', { htmlFor: id }, spec.label + (required ? '' : ' (optional)')),
      input,
      spec.hint ? el('p', { id: hintId, className: 'ob-hint' }, spec.hint) : null);
  }

  const fields = (data, specs) => el('div', { className: 'ob-grid' }, specs.map((spec) => field(data, spec)));

  const addressFields = () => [
    { name: 'address', label: 'Street address', minLength: 5, maxLength: 200, wide: true },
    { name: 'suburb', label: 'Suburb', minLength: 2, maxLength: 50 },
    { name: 'state', label: 'State', options: STATES.map((s) => ({ value: s, label: s })) },
    { name: 'post_code', label: 'Postcode', check: checks.postcode },
  ];
  const pickAddress = ({ address, suburb, state, post_code }) => ({ address, suburb, state, post_code });

  function summary(title, rows) {
    return el('section', { className: 'ob-panel' },
      el('h2', {}, title),
      el('dl', { className: 'ob-summary' },
        rows.filter(([, value]) => value).flatMap(([label, value]) => [el('dt', {}, label), el('dd', {}, value)])));
  }

  /* ----- Venues: used when registering a company and on the venue page ----- */
  const newVenue = () => ({ work_areas: [] });

  function venueEditor(venues, { managers, minimum }) {
    const areas = JSON.parse(root.dataset.workAreas);
    const holder = el('div');

    function draw() {
      holder.replaceChildren(
        ...venues.map((venue, index) => {
          const boxes = areas.map((area) => el('input', {
            type: 'checkbox',
            value: area,
            checked: venue.work_areas.includes(area),
            onchange(event) {
              venue.work_areas = areas.filter((a) => (a === area ? event.target.checked : venue.work_areas.includes(a)));
              checkAreas();
            },
          }));
          const checkAreas = () => boxes[0].setCustomValidity(venue.work_areas.length ? '' : 'Choose at least one work area');
          checkAreas();
          return el('section', { className: 'ob-panel' },
            el('h2', {}, `Venue ${index + 1}`),
            fields(venue, [
              { name: 'venue_name', label: 'Venue name', minLength: 2, maxLength: 100, wide: true },
              ...addressFields(),
              ...(managers ? [{ name: 'venue_manager_id', label: 'Venue manager', wide: true, options: managers }] : []),
            ]),
            el('fieldset', { className: 'ob-areas' },
              el('legend', { className: 'ob-legend' }, 'Work areas'),
              boxes.map((box, i) => el('label', {}, box, areas[i]))),
            venues.length > minimum ? el('div', { className: 'ob-actions' }, el('button', {
              type: 'button',
              className: 'ob-button ob-button--plain',
              onclick() { venues.splice(index, 1); draw(); },
            }, 'Remove venue')) : null);
        }),
        el('button', {
          type: 'button',
          className: 'ob-button ob-button--plain',
          onclick() { venues.push(newVenue()); draw(); },
        }, venues.length ? 'Add another venue' : 'Add a venue'),
      );
    }
    draw();
    return holder;
  }

  /* Saves venues one at a time and removes each saved one, so a retry never repeats it. */
  async function saveVenues(venues, { company_id, managerId, token }) {
    const saved = [];
    while (venues.length) {
      const venue = venues[0];
      try {
        saved.push(await api('venue', {
          token,
          body: {
            company_id,
            venue_name: venue.venue_name,
            location: pickAddress(venue),
            work_areas: venue.work_areas.map((name) => ({ name })),
            venue_manager_id: venue.venue_manager_id || managerId,
          },
        }));
      } catch (error) {
        error.message = `${venue.venue_name} wasn't saved. ${error.message}`;
        error.saved = saved;
        throw error;
      }
      venues.shift();
    }
    return saved;
  }

  /* ----- Page layout ----- */
  function page({ step, title, intro }, content) {
    const heading = el('h1', { tabIndex: -1 }, title);
    root.replaceChildren(
      el('div', { className: 'ob-intro' },
        step ? el('p', { className: 'ob-step' }, step) : null, heading, intro ? el('p', {}, intro) : null),
      el('div', { className: 'ob-main' }, content));
    window.scrollTo(0, 0);
    heading.focus();
  }

  function showError(error) {
    const links = error.status === 401
      ? [el('a', { className: 'ob-button', href: root.dataset.loginUrl }, 'Sign in')] : [];
    page({ title: error.status === 401 ? 'Please sign in' : "This page can't be used right now" },
      [el('p', { className: 'ob-message', role: 'alert' }, error.message), ...links]);
  }

  /*
   * steps: [{ title, intro, render() }]; the last step's button calls submit().
   * submit() shows its own result page, or throws to show a message and stay put.
   */
  function wizard({ steps, submit, submitLabel }) {
    function show(index) {
      const step = steps[index];
      const last = index === steps.length - 1;
      const message = el('p', { className: 'ob-message', role: 'alert' });
      const next = el('button', { type: 'submit', className: 'ob-button' }, last ? submitLabel : 'Next');
      const back = index ? el('button', {
        type: 'button', className: 'ob-button ob-button--plain', onclick: () => show(index - 1),
      }, 'Back') : null;
      const form = el('form', {
        async onsubmit(event) {
          event.preventDefault();
          if (!last) { show(index + 1); return; }
          message.textContent = '';
          next.disabled = true;
          if (back) back.disabled = true;
          try {
            await submit();
          } catch (error) {
            message.textContent = error.message;
            next.disabled = false;
            if (back) back.disabled = false;
            message.scrollIntoView({ block: 'nearest' });
          }
        },
      }, message, step.render(), el('div', { className: 'ob-actions' }, back, next));
      page({ step: `Step ${index + 1} of ${steps.length}`, title: step.title, intro: step.intro }, form);
    }
    show(0);
  }

  window.Onboarding = {
    el, api, checks, field, fields, addressFields, pickAddress, summary,
    newVenue, venueEditor, saveVenues, page, showError, wizard,
    loginUrl: root.dataset.loginUrl,
  };
}());
