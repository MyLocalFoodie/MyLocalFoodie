/* Someone's details and photo: their own, or those of staff they manage. */
(function () {
  'use strict';

  const root = document.getElementById('profile');
  if (!root) return;
  const content = root.querySelector('[data-content]');
  const PHOTO_SIZE = 400;
  let profile;

  /* Text is always added as text nodes, so names can't inject HTML. */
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

  async function api(path, method = 'GET', body) {
    const isFile = body instanceof Blob;
    let response;
    try {
      response = await fetch(`/api/v1/profiles/${path}`, {
        method,
        credentials: 'same-origin',
        headers: {
          Accept: 'application/json',
          ...(method !== 'GET' ? { 'X-CSRFToken': root.dataset.csrfToken } : {}),
          ...(body ? { 'Content-Type': isFile ? body.type : 'application/json' } : {}),
        },
        body: body && !isFile ? JSON.stringify(body) : body,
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

  const path = () => encodeURIComponent(profile.payroll_id);
  const fullName = () => [profile.preferred_name || profile.first_name, profile.last_name].filter(Boolean).join(' ');

  function show(message, text, isError) {
    message.className = `profile-message${isError ? ' profile-message--error' : ''}`;
    message.textContent = text;
  }

  /* ----- Photo ----- */
  /* Crop to a small square. Drawing it again also drops hidden data, such as where it was taken. */
  async function shrink(file) {
    let picture;
    try {
      picture = await createImageBitmap(file);
    } catch (_) {
      throw new Error("That file can't be opened as a photo. Try a JPEG or PNG.");
    }
    const side = Math.min(picture.width, picture.height);
    const canvas = el('canvas', { width: PHOTO_SIZE, height: PHOTO_SIZE });
    const pen = canvas.getContext('2d');
    pen.fillStyle = '#fff';
    pen.fillRect(0, 0, PHOTO_SIZE, PHOTO_SIZE);
    pen.drawImage(picture, (picture.width - side) / 2, (picture.height - side) / 2, side, side, 0, 0, PHOTO_SIZE, PHOTO_SIZE);
    const blob = await new Promise((done) => { canvas.toBlob(done, 'image/jpeg', 0.85); });
    if (!blob) throw new Error("That photo couldn't be prepared. Try another one.");
    return blob;
  }

  function photoSection() {
    const section = el('section', { className: 'profile-section', 'aria-label': 'Photo' });
    const draw = (note = '', isError = false, focus = false) => {
      const message = el('p', { className: 'profile-message', role: 'status' });
      const input = el('input', { type: 'file', accept: 'image/*', hidden: true });
      const choose = el('button', { type: 'button', className: 'profile-button', onclick: () => input.click() },
        profile.photo ? 'Change photo' : 'Add photo');
      const remove = profile.photo && el('button', { type: 'button', className: 'profile-button' }, 'Remove photo');
      const run = async (work, done) => {
        [choose, remove].filter(Boolean).forEach((button) => { button.disabled = true; });
        show(message, 'Saving…');
        try {
          profile.photo = (await work()).photo;
          draw(done, false, true);
        } catch (error) {
          draw(error.message, true, true);
        }
      };
      input.addEventListener('change', () => {
        const file = input.files[0];
        if (file) run(async () => api(`${path()}/photo`, 'PUT', await shrink(file)), 'Photo saved.');
      });
      if (remove) {
        remove.addEventListener('click', () => {
          if (window.confirm('Remove this photo?')) run(() => api(`${path()}/photo`, 'DELETE'), 'Photo removed.');
        });
      }
      const initials = [profile.preferred_name || profile.first_name, profile.last_name].map((n) => (n || '').charAt(0)).join('');
      section.replaceChildren(el('div', { className: 'profile-photo' },
        profile.photo
          ? el('img', { src: `/api/v1/profiles/${path()}/photo?v=${profile.photo}`, alt: `Photo of ${fullName()}` })
          : el('span', { 'aria-hidden': 'true' }, initials),
        el('div', {},
          el('h2', {}, fullName()),
          el('p', {}, [profile.role_name, profile.venue_name].filter(Boolean).join(', ')),
          profile.can_edit_contact && el('div', { className: 'profile-buttons' }, choose, remove, input),
          message)));
      show(message, note, isError);
      if (focus) choose.focus();
    };
    draw();
    return section;
  }

  /* ----- Details ----- */
  const read = (name) => name.split('.').reduce((value, key) => value[key], profile);
  const EMPLOYMENT = { 'full time': 'Full time', 'part time': 'Part time', casual: 'Casual' };

  function plain(field) {
    const value = read(field.name);
    if (field.type === 'date' && value) return new Date(`${value}T00:00`).toLocaleDateString('en-AU');
    return (field.options && field.options[value]) || value || 'Not recorded';
  }

  function control(field) {
    const value = read(field.name);
    const common = { name: field.name, required: !field.optional, autocomplete: profile.is_self ? field.fill : 'off' };
    if (field.options) {
      return el('select', common,
        !field.options[value] && el('option', { value: '' }, value || 'Choose'),
        Object.entries(field.options).map(([key, label]) => el('option', { value: key, selected: key === value }, label)));
    }
    return el('input', {
      ...common, type: field.type || 'text', value, maxLength: field.type === 'date' ? undefined : field.max || 100,
      inputMode: field.mode,
    });
  }

  function detailsSection(title, fields, canEdit, note) {
    if (!canEdit) {
      return el('section', { className: 'profile-section' }, el('h2', {}, title),
        el('dl', { className: 'profile-grid' }, fields.map((field) => el('div', {}, el('dt', {}, field.label), el('dd', {}, plain(field))))),
        note && el('p', { className: 'profile-message' }, note));
    }
    const message = el('p', { className: 'profile-message', role: 'status' });
    const button = el('button', { type: 'submit', className: 'profile-button profile-button--main' }, 'Save');
    const inputs = fields.map((field) => control(field));

    /* Only what changed is sent, so an old record with a gap can still be updated. */
    const changes = () => {
      const changed = {};
      inputs.forEach((input) => {
        if (input.value.trim() === read(input.name)) return;
        const [group, key] = input.name.split('.');
        if (key) changed[group] = Object.fromEntries(inputs.filter((i) => i.name.startsWith(`${group}.`)).map((i) => [i.name.split('.')[1], i.value]));
        else changed[group] = input.value;
      });
      return changed;
    };
    const submit = async (event) => {
      event.preventDefault();
      const changed = changes();
      if (!Object.keys(changed).length) { show(message, 'Nothing has changed.'); return; }
      const sent = inputs.map((input) => input.value);
      button.disabled = true;
      show(message, 'Saving…');
      try {
        const saved = await api(path(), 'PATCH', changed);
        // Update only this section, so unsaved typing in another one isn't lost
        profile = saved;
        // and leave alone anything typed here while it was saving
        const typedSince = inputs.filter((input, i) => input.value !== sent[i]);
        inputs.forEach((input) => { if (!typedSince.includes(input)) input.value = read(input.name); });
        content.querySelector('[data-photo]').replaceChildren(photoSection());
        show(message, typedSince.length ? 'Saved. Save again to keep what you typed since.' : 'Saved.');
      } catch (error) {
        show(message, error.message, true);
      } finally {
        button.disabled = false;
      }
    };
    return el('form', { className: 'profile-section', onsubmit: submit, noValidate: true }, el('h2', {}, title),
      el('div', { className: 'profile-grid' }, fields.map((field, i) => el('label', {}, field.label, inputs[i]))),
      note && el('p', { className: 'profile-message' }, note),
      message, el('div', { className: 'profile-buttons' }, button));
  }

  /* The other venues someone leads, such as a Head Chef at two of them */
  function venuesSection() {
    if (!profile.can_set_venues) {
      return profile.other_venues.length > 0 && el('section', { className: 'profile-section' }, el('h2', {}, 'Other venues they lead'),
        el('p', {}, profile.other_venues.map((venue) => venue.name).join(', ')));
    }
    if (!profile.venue_choices.length) return null;
    const message = el('p', { className: 'profile-message', role: 'status' });
    const button = el('button', { type: 'submit', className: 'profile-button profile-button--main' }, 'Save');
    const leads = profile.other_venues.map((venue) => venue.id);
    const boxes = profile.venue_choices.map((venue) => el('input', { type: 'checkbox', value: venue.id, checked: leads.includes(venue.id) }));
    const submit = async (event) => {
      event.preventDefault();
      button.disabled = true;
      show(message, 'Saving…');
      try {
        profile = await api(path(), 'PATCH', { other_venue_ids: boxes.filter((box) => box.checked).map((box) => box.value) });
        show(message, 'Saved.');
      } catch (error) {
        show(message, error.message, true);
      } finally {
        button.disabled = false;
      }
    };
    return el('form', { className: 'profile-section', onsubmit: submit }, el('h2', {}, 'Other venues they lead'),
      el('p', { className: 'profile-message' }, `They see rosters, notices, takings and costs at ${profile.venue_name || 'their own venue'} and each venue ticked here, as far as their role allows.`),
      el('div', { className: 'profile-venues' }, boxes.map((box, i) => el('label', {}, box, profile.venue_choices[i].name))),
      message, el('div', { className: 'profile-buttons' }, button));
  }

  function draw() {
    content.replaceChildren(
      el('div', { 'data-photo': '' }, photoSection()),
      detailsSection('Contact details', [
        { name: 'preferred_name', label: 'Preferred name (optional)', optional: true, max: 50, fill: 'nickname' },
        { name: 'personal_contact', label: 'Mobile', type: 'tel', fill: 'tel' },
        { name: 'address', label: 'Address', max: 200, fill: 'street-address' },
        { name: 'suburb', label: 'Suburb', max: 50, fill: 'address-level2' },
        { name: 'state', label: 'State', max: 50, fill: 'address-level1' },
        { name: 'post_code', label: 'Postcode', max: 4, mode: 'numeric', fill: 'postal-code' },
      ], profile.can_edit_contact),
      detailsSection('Emergency contact', [
        { name: 'next_of_kin.name', label: 'Name', fill: 'off' },
        { name: 'next_of_kin.relationship', label: 'Relationship', max: 50, fill: 'off' },
        { name: 'next_of_kin.contact', label: 'Phone', type: 'tel', fill: 'off' },
      ], profile.can_edit_contact),
      detailsSection('Staff record', [
        { name: 'first_name', label: 'First name', max: 50, fill: 'given-name' },
        { name: 'last_name', label: 'Last name', max: 50, fill: 'family-name' },
        { name: 'date_of_birth', label: 'Date of birth', type: 'date', fill: 'bday' },
        { name: 'hired_date', label: 'Start date', type: 'date', fill: 'off' },
        { name: 'employment_type', label: 'Employment type', options: EMPLOYMENT, fill: 'off' },
      ], profile.can_edit_record, profile.can_edit_record
        ? "Changing the employment type doesn't change pay or leave balances."
        : profile.is_self && 'Ask senior management if any of this needs correcting.'),
      detailsSection('Work', [
        { name: 'work_email', label: 'Work email' }, { name: 'work_area_name', label: 'Work area' },
        { name: 'payroll_id', label: 'Payroll ID' },
      ], false),
      venuesSection() || '');
  }

  async function load() {
    content.replaceChildren(el('p', { className: 'profile-message' }, 'Loading…'));
    try {
      profile = await api(encodeURIComponent(root.dataset.payrollId));
      draw();
    } catch (error) {
      content.replaceChildren(el('p', { className: 'profile-message' }, ...(error.status === 401
        ? [el('a', { href: root.dataset.loginUrl }, 'Sign in'), ' to see your profile.']
        : [error.message])));
    }
  }

  load();
}());
