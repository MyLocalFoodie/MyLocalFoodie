/* Job descriptions: the list, one description (which prints on its own), and the form to write one. */
(function () {
  'use strict';

  const root = document.getElementById('job-descriptions');
  if (!root) return;
  const content = root.querySelector('[data-content]');
  const { listUrl, roleId } = root.dataset;

  /* Text is always added as text nodes, so it can't inject HTML. */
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
      response = await fetch(`/api/v1/job-descriptions${path}`, {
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

  const url = (id) => `${listUrl}/${encodeURIComponent(id)}`;
  const day = (value) => new Date(value).toLocaleDateString('en-AU', { day: 'numeric', month: 'short', year: 'numeric' });
  const note = (...text) => el('p', { className: 'payslips-message' }, ...text);
  const problem = (error) => (error.status === 401
    ? note(el('a', { href: root.dataset.loginUrl }, 'Sign in'), ' to see job descriptions.')
    : el('p', { className: 'payslips-message payslips-message--error', role: 'alert' }, error.message));
  const button = (label, onclick, main) => el('button', {
    type: 'button', className: `payslips-button${main ? ' payslips-button--main' : ''}`, onclick,
  }, label);

  /* ----- Lists ----- */
  const row = (id, name, detail) => el('li', {}, el('a', { href: url(id) }, el('strong', {}, name), el('span', {}, detail)));

  function drawList({ mine, roles }) {
    const status = (r) => [
      r.written ? 'Written' : 'Not written yet',
      r.staff && `${r.staff} ${r.staff === 1 ? 'person' : 'people'}`,
    ].filter(Boolean).join(', ');
    const list = (items) => el('ul', { className: 'payslips-list' }, items.map((r) => row(r.id, r.name, status(r))));
    // Roles with nobody in them and nothing written are only of interest when hiring
    const used = roles.filter((r) => r.written || r.staff);
    const spare = roles.filter((r) => !r.written && !r.staff && r.can_edit);
    const groups = [...new Set(spare.map((r) => r.group))];

    content.replaceChildren(...[
      mine.role_id && el('section', { className: 'payslips-section' },
        el('h2', {}, 'My job'),
        mine.written
          ? el('ul', { className: 'payslips-list' }, row(mine.role_id, mine.role_name || 'My role', mine.confirmed ? 'Read and confirmed' : 'Please read and confirm'))
          : note("There's no job description for your role yet.")),
      roles.length && el('section', { className: 'payslips-section' },
        el('h2', {}, 'Roles you look after'),
        used.length ? list(used) : note('Nobody is in these roles yet.')),
      spare.length && el('details', { className: 'payslips-section' },
        el('summary', {}, 'Write one for another role'),
        groups.map((g) => [el('h3', { className: 'job-group' }, g), list(spare.filter((r) => r.group === g))]).flat()),
    ].filter(Boolean));
  }

  /* ----- One description ----- */
  const SECTIONS = [
    ['main_duties', 'Main duties'], ['qualifications', 'Qualifications'], ['experience_summary', 'Experience'],
    ['skills', 'Skills'], ['performance_goals', 'Performance goals'],
  ];
  const isEmpty = (value) => !value || !value.length;

  function asJobAd({ company_name: company, description: d }) {
    const lists = SECTIONS.filter(([key]) => key !== 'performance_goals' && !isEmpty(d[key])).map(([key, title]) => (
      `${title}\n${Array.isArray(d[key]) ? d[key].map((line) => `• ${line}`).join('\n') : d[key]}`));
    return [[d.job_title, company].filter(Boolean).join(', '), [d.job_type, d.location].filter(Boolean).join(', '), d.job_description, ...lists]
      .filter(Boolean).join('\n\n');
  }

  function description({ description: d, company_name: company }) {
    const fact = (label, value) => value && el('div', {}, el('dt', {}, label), el('dd', {}, value));
    const section = (title, value) => !isEmpty(value) && el('section', { className: 'job-section' },
      el('h3', {}, title),
      Array.isArray(value) ? el('ul', {}, value.map((line) => el('li', {}, line))) : el('p', {}, value));
    return el('article', { className: 'payslip' },
      el('header', {}, el('h2', {}, d.job_title), el('p', {}, company)),
      el('dl', {}, fact('Job type', d.job_type), fact('Location', d.location), fact('Reports to', d.supervisor)),
      section('About the role', d.job_description),
      SECTIONS.map(([key, title]) => section(title, d[key])),
      el('small', {}, `Version ${d.version}, ${day(d.updated_at)}. Written by ${d.updated_by}.`),
      el('div', { className: 'job-signatures' }, ['Employee name and signature', 'Date', 'Manager name and signature', 'Date'].map((t) => el('span', {}, t))));
  }

  function confirmBox(data) {
    if (data.confirmed_at) return el('p', { className: 'job-confirm payslips-message' }, `You confirmed this on ${day(data.confirmed_at)}.`);
    const message = el('p', { className: 'payslips-message payslips-message--error', role: 'alert' });
    const send = button("I've read and understood this", async () => {
      send.disabled = true;
      try {
        draw(await api(`/${encodeURIComponent(roleId)}/confirm`, 'POST', { version: data.description.version }));
      } catch (error) {
        message.textContent = error.message;
        send.disabled = false;
      }
    }, true);
    return el('div', { className: 'job-confirm' }, message,
      note(`This records your name${data.my_name ? `, ${data.my_name},` : ''} and today's date.`), send);
  }

  function draw(data) {
    const d = data.description;
    const copy = button('Copy for a job ad', async () => {
      try {
        await navigator.clipboard.writeText(asJobAd(data));
        copy.textContent = 'Copied';
      } catch (_) {
        copy.textContent = "Couldn't copy";
      }
      setTimeout(() => { copy.textContent = 'Copy for a job ad'; }, 2500);
    });
    content.replaceChildren(...[
      el('div', { className: 'payslip-actions' },
        d && button('Print or save as PDF', () => window.print(), true),
        data.can_edit && button(d ? 'Edit' : 'Write it', () => openForm(data), !d),
        d && data.can_edit && copy,
        el('a', { href: listUrl, className: 'payslips-button' }, 'All job descriptions')),
      d ? description(data) : note(`There's no job description for ${data.role_name || 'this role'} yet.`),
      d && data.is_mine && confirmBox(data),
      d && data.can_edit && el('section', { className: 'job-staff' },
        el('h2', {}, "Who's confirmed it"),
        data.staff.length
          ? el('ul', { className: 'payslips-list' }, data.staff.map((p) => el('li', {}, el('strong', {}, p.name),
            el('span', {}, p.confirmed_at ? `Confirmed ${day(p.confirmed_at)}` : 'Not yet'))))
          : note('Nobody is in this role.')),
    ].filter(Boolean));
    if (d) document.title = `Job description ${d.job_title}`; // the PDF's file name
  }

  /* ----- Form ----- */
  function openForm(data) {
    const { description: current, starters } = data;
    const text = (props) => el('input', { type: 'text', maxLength: 300, ...props });
    const area = (rows, props) => el('textarea', { rows, ...props });
    const field = (label, input, hint) => el('label', { className: 'payslips-field' }, label, input, hint && el('small', {}, hint));
    const inputs = {
      job_title: text({ required: true, maxLength: 100, value: data.role_name }),
      job_type: el('select', { required: true }, data.job_types.map((t) => el('option', { value: t }, t))),
      location: text({}),
      supervisor: text({}),
      job_description: area(5, { required: true, maxLength: 3000 }),
      main_duties: area(8, { required: true }),
      qualifications: area(4),
      experience_summary: text({}),
      skills: area(5),
      performance_goals: area(4),
    };
    const lists = ['main_duties', 'qualifications', 'skills', 'performance_goals'];
    function fill(values, keys = Object.keys(inputs)) {
      keys.forEach((key) => { inputs[key].value = lists.includes(key) ? values[key].join('\n') : values[key]; });
    }
    if (current) fill(current);

    const starter = el('select', {
      onchange() {
        // Keep the title: it's for this role, not the one being copied
        if (starter.value) fill(starters[starter.value], Object.keys(inputs).filter((key) => key !== 'job_title'));
      },
    }, el('option', { value: '' }, 'Start blank'), starters.map((s, i) => el('option', { value: String(i) }, s.name)));

    const message = el('p', { className: 'payslips-message payslips-message--error', role: 'alert' });
    const title = `${current ? 'Edit' : 'Write'} job description`;
    const dialog = el('dialog', { className: 'payslips-dialog', 'aria-label': title, onclose: () => dialog.remove() },
      el('form', {
        async onsubmit(event) {
          event.preventDefault();
          message.textContent = '';
          const buttons = [...dialog.querySelectorAll('button')];
          buttons.forEach((b) => { b.disabled = true; });
          try {
            const values = Object.fromEntries(Object.entries(inputs).map(([key, input]) => (
              [key, lists.includes(key) ? input.value.split('\n') : input.value])));
            draw(await api(`/${encodeURIComponent(roleId)}`, 'PUT', { ...values, version: current ? current.version : null }));
            dialog.close();
          } catch (error) {
            message.textContent = error.message;
            message.scrollIntoView({ block: 'nearest' });
            buttons.forEach((b) => { b.disabled = false; });
          }
        },
      },
      el('h2', {}, title),
      !current && field('Copy from', starter, 'Check every line against what this role really does.'),
      el('div', { className: 'payslips-fields' }, field('Job title', inputs.job_title), field('Job type', inputs.job_type)),
      el('div', { className: 'payslips-fields' }, field('Location', inputs.location), field('Reports to', inputs.supervisor)),
      field('About the role', inputs.job_description),
      field('Main duties', inputs.main_duties, 'One on each line.'),
      field('Qualifications', inputs.qualifications, 'One on each line.'),
      field('Experience', inputs.experience_summary),
      field('Skills', inputs.skills, 'One on each line.'),
      field('Performance goals', inputs.performance_goals, 'One on each line. Left out of job ads.'),
      current && el('p', { className: 'payslips-message payslips-summary' }, 'Staff in this role will be asked to read and confirm it again.'),
      message,
      el('div', { className: 'payslips-actions' }, button('Go back', () => dialog.close()),
        el('button', { type: 'submit', className: 'payslips-button payslips-button--main' }, 'Save'))));
    root.append(dialog);
    dialog.showModal();
  }

  (async function load() {
    try {
      if (roleId) draw(await api(`/${encodeURIComponent(roleId)}`));
      else drawList(await api());
    } catch (error) {
      content.replaceChildren(problem(error));
    }
  }());
}());
