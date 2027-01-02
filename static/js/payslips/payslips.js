/* Payslips: the list, one payslip (which prints on its own), and the form to issue one. */
(function () {
  'use strict';

  const root = document.getElementById('payslips');
  if (!root) return;
  const content = root.querySelector('[data-content]');
  const { listUrl, payslipId } = root.dataset;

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

  async function api(path = '', method = 'GET', body) {
    let response;
    try {
      response = await fetch(`/api/v1/payslips${path}`, {
        method,
        credentials: 'same-origin',
        headers: {
          Accept: 'application/json',
          ...(method !== 'GET' ? { 'X-CSRFToken': root.dataset.csrfToken } : {}),
          ...(body && !(body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}),
        },
        body: body && !(body instanceof FormData) ? JSON.stringify(body) : body,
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
  const money = (value, currency, locale, places) => new Intl.NumberFormat(locale, {
    style: 'currency', currency, ...(places ? { maximumFractionDigits: places } : {}),
  }).format(value);
  // Dates have no time, so show them in UTC to avoid moving them a day
  const day = (value) => new Date(`${value}T00:00:00Z`).toLocaleDateString('en-AU', {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC',
  });

  const problem = (error) => (error.status === 401
    ? el('p', { className: 'payslips-message' }, el('a', { href: root.dataset.loginUrl }, 'Sign in'), ' to see your payslips.')
    : el('p', { className: 'payslips-message payslips-message--error', role: 'alert' }, error.message));

  /* ----- Lists ----- */
  function list(payslips, empty) {
    if (!payslips.length) return el('p', { className: 'payslips-message' }, empty);
    return el('ul', { className: 'payslips-list' }, payslips.map((p) => el('li', {},
      el('a', { href: url(p.id) },
        el('strong', {}, `Paid ${day(p.payment_date)}`),
        el('span', {}, `${day(p.period_start)} to ${day(p.period_end)}${p.status === 'cancelled' ? '. Cancelled' : ''}`),
        el('b', {}, money(p.net, p.currency))))));
  }

  function issuing(staff) {
    const result = el('div', {});
    const picker = el('select', { onchange: () => show() },
      el('option', { value: '' }, 'Choose a person'),
      staff.map((p) => el('option', { value: p.id }, `${p.name}${p.role ? `, ${p.role}` : ''}${p.left ? ' (left)' : ''}`)));
    // Come back to the same person after opening one of their payslips
    const remembered = new URLSearchParams(window.location.search).get('employee');
    if (staff.some((p) => p.id === remembered)) picker.value = remembered;

    async function show() {
      const id = picker.value;
      window.history.replaceState(null, '', id ? `?employee=${encodeURIComponent(id)}` : listUrl);
      result.replaceChildren();
      if (!id) return;
      try {
        const data = await api(`/employees/${encodeURIComponent(id)}`);
        if (picker.value !== id) return; // someone else was chosen meanwhile
        const { name } = staff.find((p) => p.id === id);
        result.replaceChildren(
          el('div', { className: 'payslips-bar' },
            el('strong', {}, `${name}'s payslips`),
            el('button', { type: 'button', className: 'payslips-button payslips-button--main', onclick: () => openForm(id, name, data) }, 'New payslip')),
          list(data.payslips, 'No payslips yet.'));
      } catch (error) {
        if (picker.value === id) result.replaceChildren(problem(error));
      }
    }
    if (picker.value) show();
    return el('section', { className: 'payslips-section' },
      el('h2', {}, 'Issue payslips'),
      el('label', { className: 'payslips-field payslips-bar' }, 'Employee', picker),
      result);
  }

  /* ----- The company's logo ----- */
  const logoUrl = (version) => `/api/v1/payslips/logo?v=${encodeURIComponent(version)}`;

  function logoSection(version) {
    const body = el('div', { className: 'payslips-logo' });
    const message = el('p', { className: 'payslips-message', role: 'status' });
    async function change(send, done) {
      body.querySelectorAll('input, button').forEach((control) => { control.disabled = true; });
      message.className = 'payslips-message';
      message.textContent = 'Saving…';
      try {
        draw((await send()).logo);
        message.textContent = done;
      } catch (error) {
        draw(version);
        message.className = 'payslips-message payslips-message--error';
        message.textContent = error.message;
      }
    }
    function draw(latest) {
      version = latest;
      const file = el('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp', onchange: () => {
        if (!file.files.length) return;
        const form = new FormData();
        form.append('logo', file.files[0]);
        change(() => api('/logo', 'PUT', form), 'Saved. It now shows on every payslip.');
      } });
      body.replaceChildren(...[
        version && el('img', { src: logoUrl(version), alt: 'Your logo' }),
        el('label', { className: 'payslips-field' }, version ? 'Change the logo' : 'Add your logo', file,
          el('small', {}, 'Shown at the top of every payslip. A PNG, JPEG or WebP picture of up to 5 MB.')),
        version && el('button', { type: 'button', className: 'payslips-button payslips-button--danger',
          onclick: () => change(() => api('/logo', 'DELETE'), 'Removed. Payslips show your company name instead.') }, 'Remove logo'),
      ].filter(Boolean));
    }
    draw(version);
    return el('section', { className: 'payslips-section' }, el('h2', {}, 'Company logo'), body, message);
  }

  /* ----- One payslip ----- */
  function payslip(p) {
    const { country, year_to_date: ytd } = p;
    const cash = (value, places) => money(value, p.currency, country.locale, places);
    const date = (value) => value.split('-').reverse().join('/');
    const number = (text, tag = 'td', className = '') => el(tag, { className: `payslip-number ${className}` }, text);
    const facts = (className, rows) => el('dl', { className }, rows.filter(Boolean).map(([name, value, strong]) => el('div', {
      className: strong ? 'payslip-strong' : '' }, el('dt', {}, name), el('dd', {}, value))));

    const hours = p.earnings.reduce((sum, line) => sum + Number(line.hours || 0), 0);
    const baseRate = (p.earnings.find((line) => line.rate) || {}).rate;

    /* Lines from earlier this tax year are listed too, so each column adds up to its total */
    const same = (a, b) => ['description', 'paid_to'].every((name) => (a[name] || '').toLowerCase() === (b[name] || '').toLowerCase());
    function withYear(lines, toDate) {
      const left = [...toDate];
      const shown = lines.map((line) => {
        const at = left.findIndex((each) => same(each, line));
        return { ...line, year: at < 0 ? '' : cash(left.splice(at, 1)[0].amount) };
      });
      return [...shown, ...left.map((line) => ({ ...line, amount: null, year: cash(line.amount) }))];
    }
    const cell = (value) => (value === null ? '–' : cash(value));
    const row = (name, amount, year, { hours: worked, rate, total } = {}) => el('tr', { className: total ? 'payslip-total' : '' },
      el('th', { scope: 'row' }, name, worked && rate && el('small', { className: 'payslip-narrow' }, `${worked} at ${cash(rate, 4)}`)),
      number(worked || '', 'td', 'payslip-wide'), number(rate ? cash(rate, 4) : '', 'td', 'payslip-wide'),
      number(cell(amount)), ytd && number(year));
    const group = (name, ...rows) => el('tbody', {}, el('tr', { className: 'payslip-group' }, el('th', { scope: 'rowgroup', colSpan: ytd ? 5 : 4 }, name)), rows);
    const deductions = withYear(p.deductions, p.deductions_to_date);

    return el('article', { className: 'payslip' },
      p.status === 'cancelled' && el('p', { className: 'payslips-message payslips-message--error' },
        `Cancelled by ${p.cancelled_by}: ${p.cancel_reason}`),
      el('header', {},
        p.logo ? el('img', { src: logoUrl(p.logo), alt: p.company_name }) : el('strong', { className: 'payslip-company' }, p.company_name),
        facts('payslip-dates', [['Period starting', date(p.period_start)], ['Period ending', date(p.period_end)], ['Date paid', date(p.payment_date)]])),
      el('div', { className: 'payslip-person' },
        el('div', {}, el('h2', {}, p.employee_name), p.address.map((line) => el('p', {}, line)),
          el('p', {}, [p.role_name, p.venue_name].filter(Boolean).join(', '))),
        facts('payslip-summary', [
          p.annual_rate ? ['Annual salary', cash(p.annual_rate)] : baseRate && ['Base pay rate', `${cash(baseRate, 4)} an hour`],
          hours > 0 && ['Hours paid', hours.toFixed(2)],
          ['Gross earnings', cash(p.gross)], ['Net payment', cash(p.net), true], [country.pension_label, cash(p.pension)]])),
      el('table', {},
        el('thead', {}, el('tr', {}, el('th', { scope: 'col' }, 'Description'), number('Hours', 'th', 'payslip-wide'), number('Rate', 'th', 'payslip-wide'),
          number('This pay', 'th'), ytd && number('Year to date', 'th'))),
        group('Wages and earnings',
          ...withYear(p.earnings, p.earnings_to_date).map((line) => row(line.description, line.amount, line.year, line)),
          row('Gross earnings', p.gross, ytd && cash(ytd.gross), { total: true })),
        group('Tax', row(country.tax_label, p.tax, ytd && cash(ytd.tax))),
        deductions.length > 0 && group('Deductions', ...deductions.map((line) => row(
          `${line.description}${line.paid_to ? `, paid to ${line.paid_to}` : ''}`, line.amount, line.year))),
        el('tbody', {}, row('Net payment', p.net, ytd && cash(ytd.net), { total: true })),
        group(`${country.pension_label}, paid by your employer on top`, row(p.pension_fund || country.pension_label, p.pension, ytd && cash(ytd.pension)))),
      p.leave.length > 0 && el('table', {},
        el('thead', {}, el('tr', {}, el('th', { scope: 'col' }, 'Leave, in hours'), ['Accrued', 'Taken', 'Remaining'].map((name) => number(name, 'th')))),
        el('tbody', {}, p.leave.map((l) => el('tr', {}, el('th', { scope: 'row' }, l.label), number(l.accrued), number(l.taken), number(l.balance))))),
      el('footer', {},
        el('span', {}, p.payroll_id && `Employee ID: ${p.payroll_id}`), el('span', {}, p.company_name),
        el('span', {}, p.business_number && `${country.business_number_label}: ${p.business_number.replace(/^(\d\d)(\d{3})(\d{3})(\d{3})$/, '$1 $2 $3 $4')}`)),
      el('small', {}, `${ytd ? `Year to date adds up the payslips issued here since ${day(ytd.from)}. ` : ''}Issued by ${p.issued_by}.`));
  }

  function drawPayslip(p) {
    content.replaceChildren(
      el('div', { className: 'payslip-actions' },
        el('button', { type: 'button', className: 'payslips-button payslips-button--main', onclick: () => window.print() }, 'Print or save as PDF'),
        p.can_cancel && el('button', { type: 'button', className: 'payslips-button payslips-button--danger', onclick: () => openCancel(p) }, 'Cancel payslip'),
        el('a', { href: listUrl, className: 'payslips-button' }, 'All payslips')),
      payslip(p));
    document.title = `Payslip ${p.employee_name} ${p.payment_date}`; // the PDF's file name
  }

  /* ----- Forms ----- */
  const field = (label, input, hint) => el('label', { className: 'payslips-field' }, label, input, hint && (hint.nodeType ? hint : el('small', {}, hint)));
  const amount = (props) => el('input', { type: 'number', min: 0, step: '0.01', inputMode: 'decimal', ...props });
  const inputs = (props) => el('input', { type: 'text', maxLength: 100, ...props });

  function openDialog(title, submitLabel, children, send) {
    const message = el('p', { className: 'payslips-message payslips-message--error', role: 'alert' });
    const form = el('form', {
      async onsubmit(event) {
        event.preventDefault();
        message.textContent = '';
        const buttons = [...dialog.querySelectorAll('button')];
        buttons.forEach((b) => { b.disabled = true; });
        try {
          await send();
          dialog.close();
        } catch (error) {
          message.textContent = error.message;
          message.scrollIntoView({ block: 'nearest' });
          buttons.forEach((b) => { b.disabled = false; });
        }
      },
    },
    el('h2', {}, title), children, message,
    el('div', { className: 'payslips-actions' },
      el('button', { type: 'button', className: 'payslips-button', onclick: () => dialog.close() }, 'Go back'),
      el('button', { type: 'submit', className: 'payslips-button payslips-button--main' }, submitLabel)));
    const dialog = el('dialog', { className: 'payslips-dialog', 'aria-label': title, onclose: () => dialog.remove() }, form);
    root.append(dialog);
    dialog.showModal();
  }

  function openCancel(p) {
    const reason = inputs({ required: true });
    openDialog('Cancel this payslip?', 'Cancel payslip', [
      el('p', { className: 'payslips-message' }, `${p.employee_name} will still see it, marked as cancelled with your reason. This can't be undone.`),
      field('Reason', reason),
    ], async () => drawPayslip(await api(`/${p.id}/cancel`, 'POST', { reason: reason.value })));
  }

  function openForm(employeeId, name, { country, defaults }) {
    const cash = (value) => money(value, country.currency, country.locale);
    const cents = (value) => Math.round((Number(value) + Number.EPSILON) * 100) / 100;
    const earnings = [];
    const deductions = [];
    const earningRows = el('div', {});
    const deductionRows = el('div', {});
    const start = el('input', { type: 'date', required: true, onchange: () => clearHours() });
    const end = el('input', { type: 'date', required: true, onchange: () => clearHours() });
    const paid = el('input', { type: 'date', required: true });
    const number = inputs({ value: defaults.business_number });
    const payType = el('select', { onchange: () => { if (payType.value === 'salary') clearHours(); update(); } }, el('option', { value: 'hourly' }, 'Hourly'), el('option', { value: 'salary' }, 'Salary'));
    payType.value = defaults.pay_type;
    const annual = amount({ value: defaults.annual_rate || '' });
    const annualField = field('Annual salary', annual, "Timesheets aren't needed, and extra hours don't add to the pay.");
    const options = (choices) => Object.entries(choices).map(([value, label]) => el('option', { value }, label));
    const canEstimate = Object.keys(country.tax_categories).length > 0;
    const frequency = el('select', {}, options(country.frequencies));
    frequency.value = defaults.frequency;
    const category = el('select', {}, options(country.tax_categories));
    category.value = defaults.tax_category;
    const loan = el('input', { type: 'checkbox', checked: defaults.study_loan });
    const tax = amount({ required: true, oninput: () => { tax.dataset.typed = 'yes'; } });
    const taxHint = el('small', {});
    const hoursMessage = el('p', { className: 'payslips-message', role: 'status' });
    const leave = defaults.leave.map((l) => {
      const accrued = amount({ required: true, value: '0.00', oninput: () => { accrued.dataset.typed = 'yes'; } });
      return {
        ...l,
        opening: amount({ required: true, min: undefined, value: l.opening }),
        accrued,
        taken: amount({ required: true, value: '0' }),
        balance: el('output', {}),
      };
    });
    // A salary has no hours on it, so leave is worked out from these
    const salaryHours = amount({ oninput: () => { salaryHours.dataset.typed = 'yes'; } });
    const salaryHoursField = field('Ordinary hours in this pay', salaryHours, 'The hours their salary covers, including any paid leave.');
    const fund = inputs({ value: defaults.pension_fund });
    const pension = amount({ required: true, oninput: () => { pension.dataset.typed = 'yes'; } });
    const summary = el('p', { className: 'payslips-summary', role: 'status' });

    const isByHour = (line) => line.hours.value !== '' || line.rate.value !== '';
    const lineTotal = (line) => (isByHour(line)
      ? cents(line.hours.value * line.rate.value) : cents(line.amount.value));

    /* Only a preview: the server works out the totals that are saved. */
    function update() {
      annualField.hidden = payType.value !== 'salary';
      hoursButton.hidden = payType.value === 'salary'; // a salary already covers these hours
      annual.required = payType.value === 'salary';
      const needsHours = payType.value === 'salary' && canEstimate && leave.length > 0;
      salaryHoursField.hidden = !needsHours;
      salaryHours.required = needsHours;
      if (defaults.full_time && !salaryHours.dataset.typed) {
        // The standard full-time week is 38 hours
        salaryHours.value = cents(38 * { weekly: 1, fortnightly: 2, monthly: 52 / 12 }[frequency.value]);
      }
      earnings.forEach((line) => {
        const byHour = isByHour(line);
        line.amount.readOnly = byHour;
        line.hours.required = byHour;
        line.rate.required = byHour;
        if (byHour) line.amount.value = lineTotal(line).toFixed(2);
      });
      const gross = earnings.reduce((sum, line) => sum + lineTotal(line), 0);
      const taken = deductions.reduce((sum, line) => sum + cents(line.amount.value), 0);
      if (!pension.dataset.typed) {
        const base = earnings.filter((line) => line.counts.checked).reduce((sum, line) => sum + lineTotal(line), 0);
        pension.value = cents(base * country.pension_rate).toFixed(2);
      }
      const salaryLine = earnings.find((line) => line.isSalary);
      if (salaryLine && payType.value === 'salary' && !isByHour(salaryLine) && !salaryLine.amount.dataset.typed && annual.value) {
        const periods = { weekly: 52, fortnightly: 26, monthly: 12 }[frequency.value];
        if (periods && salaryLine.amount.value !== cents(annual.value / periods).toFixed(2)) {
          salaryLine.amount.value = cents(annual.value / periods).toFixed(2);
          update();
          return;
        }
      }
      if (canEstimate) estimate(gross);
      leave.forEach((l) => {
        l.balance.textContent = l.accrued.value === '' ? ''
          : (Number(l.opening.value) + Number(l.accrued.value) - Number(l.taken.value)).toFixed(2);
      });
      summary.textContent = `Gross ${cash(gross)}, net ${cash(gross - tax.value - taken)}`;
    }

    /* Tax and leave are worked out on the server. Anything typed in is left alone. */
    let asked = '';
    let timer;
    function estimate(gross) {
      const bySalary = payType.value === 'salary';
      const hours = bySalary ? salaryHours.value
        : earnings.filter((line) => line.counts.checked).reduce((sum, line) => sum + Number(line.hours.value), 0);
      const body = {
        taxable: cents(gross), ordinary_hours: cents(hours), payment_date: paid.value,
        frequency: frequency.value, tax_category: category.value, study_loan: loan.checked,
      };
      const question = JSON.stringify(body);
      if (question === asked) return;
      asked = question;
      // Don't leave amounts showing that no longer match the pay. The form can't be sent while they're empty.
      if (!tax.dataset.typed) tax.value = '';
      leave.forEach((l) => { if (!l.accrued.dataset.typed) l.accrued.value = ''; });
      taxHint.textContent = paid.value ? country.tax_note : 'Choose the payment date to work out the tax.';
      clearTimeout(timer);
      timer = setTimeout(async () => {
        try {
          const result = await api('/estimate', 'POST', body);
          if (question !== asked) return; // the form changed meanwhile
          if (!tax.dataset.typed) tax.value = result.tax || '';
          if (paid.value && result.tax === null) {
            taxHint.textContent = "We don't have tax tables for this payment date. Enter the amount yourself.";
          }
          leave.forEach((l) => {
            if (!l.accrued.dataset.typed && !(bySalary && hours === '')) l.accrued.value = result.leave[l.kind];
          });
          update();
        } catch (error) {
          if (question === asked) taxHint.textContent = `Couldn't work out the tax and leave, so enter them yourself. ${error.message}`;
        }
      }, 300);
    }

    /* These hours belong to one pay period, so they go when the dates change. */
    const LOADING = 'Loading the hours...';
    let hoursRequest = 0;
    function clearHours() {
      hoursRequest += 1; // ignore an answer still on its way
      const wasLoading = hoursMessage.textContent === LOADING;
      hoursMessage.textContent = '';
      const lines = earnings.filter((line) => line.filledIn);
      lines.forEach((line) => line.remove());
      if (!earnings.length) addFirstEarning();
      if ((lines.length || wasLoading) && payType.value !== 'salary') hoursMessage.textContent = 'The pay period changed. Fill in the hours again.';
    }

    const hoursButton = el('button', { type: 'button', className: 'payslips-button', onclick: () => fillInHours() }, 'Fill in hours from timesheets');
    const plural = (count, name) => `${count} ${name}${count === 1 ? '' : 's'}`;
    // Hours that may still be owed
    const leftOut = (hours) => {
      const parts = [hours.waiting && `${plural(hours.waiting, 'timesheet')} not approved yet`,
        hours.missing && `${plural(hours.missing, 'rostered shift')} with no timesheet`].filter(Boolean);
      return parts.length ? ` Not included: ${parts.join(', and ')}.` : '';
    };
    async function fillInHours() {
      if (!start.value || !end.value) {
        hoursMessage.textContent = 'Choose the pay period first.';
        return;
      }
      hoursRequest += 1;
      const mine = hoursRequest;
      hoursMessage.textContent = LOADING;
      try {
        const hours = await api(`/employees/${encodeURIComponent(employeeId)}/hours?${new URLSearchParams({ start: start.value, end: end.value })}`);
        if (mine !== hoursRequest) return;
        const found = [['Ordinary hours', hours.weekday, defaults.hourly_rate], ['Saturday hours', hours.saturday], ['Sunday hours', hours.sunday]]
          .filter(([, value]) => Number(value) > 0);
        // Replace lines filled in before, and the untouched line the form starts with
        earnings.filter((line) => line.filledIn || (found.length && line.isSalary && !isByHour(line) && !line.amount.dataset.typed)
          || (found.length && line.isFirst && line.hours.value === '' && (line.rate.value !== '' || line.amount.value === '')))
          .forEach((line) => line.remove());
        if (!found.length) {
          if (!earnings.length) addFirstEarning();
          hoursMessage.textContent = `No approved timesheets in this pay period.${leftOut(hours)}`;
          return;
        }
        found.forEach(([label, value, rate]) => {
          const line = addEarning(label, rate || '');
          line.hours.value = value;
          line.filledIn = true;
        });
        update();
        hoursMessage.textContent = `These hours are from ${plural(hours.approved, 'approved timesheet')}.${leftOut(hours)} Enter any weekend rates, and list public holidays separately.`;
      } catch (error) {
        if (mine === hoursRequest) hoursMessage.textContent = error.message;
      }
    }

    function addLine(lines, rows, line, className, cells, extra) {
      lines.push(line);
      line.remove = () => { lines.splice(lines.indexOf(line), 1); row.remove(); update(); };
      const row = el('div', { className }, cells, el('button', {
        type: 'button',
        className: 'payslips-button',
        onclick: () => line.remove(),
      }, 'Remove'), extra);
      rows.append(row);
      update();
    }

    function addEarning(description = '', rate = '') {
      const line = {
        description: inputs({ required: true, value: description }),
        hours: amount({}),
        rate: amount({ step: '0.0001', value: rate }),
        amount: amount({ required: true, oninput: (event) => { event.target.dataset.typed = 'yes'; } }),
        counts: el('input', { type: 'checkbox', checked: true }),
      };
      // An amount worked out from hours goes when the hours and rate are cleared
      [line.hours, line.rate].forEach((input) => input.addEventListener('input', () => {
        if (line.hours.value === '' && line.rate.value === '') line.amount.value = '';
      }));
      addLine(earnings, earningRows, line, 'payslips-line', [
        field('Description', line.description), field('Hours', line.hours), field('Rate', line.rate), field('Amount', line.amount),
      ], el('label', { className: 'payslips-check' }, line.counts, `Counts towards ${country.pension_label.toLowerCase()}${leave.length ? ' and leave' : ''}`));
      return line;
    }

    function addDeduction() {
      const line = { description: inputs({ required: true }), paid_to: inputs({}), amount: amount({ required: true }) };
      addLine(deductions, deductionRows, line, 'payslips-line payslips-line--deduction', [
        field('Description', line.description), field('Paid to', line.paid_to), field('Amount', line.amount),
      ]);
    }

    function addFirstEarning() {
      if (payType.value === 'salary') addEarning('Salary').isSalary = true;
      else addEarning('Ordinary hours', defaults.hourly_rate || '').isFirst = true;
      update();
    }
    addFirstEarning();

    openDialog(`New payslip for ${name}`, 'Issue payslip', [
      el('div', { className: 'payslips-fields' }, field('Pay period from', start), field('To', end), field('Payment date', paid)),
      el('div', { className: 'payslips-fields' },
        field(country.business_number_label, number), field('Paid by', payType), annualField,
        canEstimate && field('How often', frequency)),
      el('fieldset', {}, el('legend', {}, 'Earnings'),
        el('p', { className: 'payslips-message' }, 'Enter hours and a rate, or just an amount. List loadings, penalty rates, allowances and bonuses separately.'),
        hoursButton, hoursMessage,
        earningRows, el('button', { type: 'button', className: 'payslips-button', onclick: () => addEarning() }, 'Add earnings')),
      el('fieldset', {}, el('legend', {}, 'Tax and deductions'),
        canEstimate && el('div', { className: 'payslips-fields' }, field('Tax situation', category, 'From their tax file number declaration.')),
        canEstimate && el('label', { className: 'payslips-check' }, loan, 'Has a study or training loan, such as HELP'),
        field(country.tax_label, tax, taxHint),
        deductionRows, el('button', { type: 'button', className: 'payslips-button', onclick: addDeduction }, 'Add deduction')),
      el('fieldset', {}, el('legend', {}, country.pension_label),
        el('div', { className: 'payslips-fields' },
          field(country.pension_fund_label, fund, "Only leave blank if they haven't chosen a fund yet."),
          field('Amount', pension, `Suggested at ${Number((country.pension_rate * 100).toFixed(2))}%. Check it before you issue.`))),
      leave.length > 0 && el('fieldset', {}, el('legend', {}, 'Leave, in hours'),
        el('p', { className: 'payslips-message' }, 'The balance before this pay comes from their last payslip here. For their first one, enter what they already had. Pay for leave taken also needs its own line under earnings.'),
        salaryHoursField,
        leave.map((l) => el('div', { className: 'payslips-line payslips-line--leave' }, el('strong', {}, l.label),
          field('Before this pay', l.opening), field('Accrued', l.accrued), field('Taken', l.taken), field('Balance', l.balance)))),
      summary,
      el('p', { className: 'payslips-message' }, `${name} can see the payslip as soon as you issue it. You can cancel it later, but not change it.`),
    ], async () => {
      const issued = await api('', 'POST', {
        employee_id: employeeId,
        period_start: start.value,
        period_end: end.value,
        payment_date: paid.value,
        business_number: number.value,
        pay_type: payType.value,
        annual_rate: annual.value,
        earnings: earnings.map((l) => ({
          description: l.description.value, hours: l.hours.value, rate: l.rate.value, amount: l.amount.value,
        })),
        tax: tax.value,
        deductions: deductions.map((l) => ({ description: l.description.value, paid_to: l.paid_to.value, amount: l.amount.value })),
        pension: pension.value,
        pension_fund: fund.value,
        leave: leave.map((l) => ({ kind: l.kind, opening: l.opening.value, accrued: l.accrued.value, taken: l.taken.value })),
        frequency: canEstimate ? frequency.value : '',
        tax_category: canEstimate ? category.value : '',
        study_loan: loan.checked,
      });
      window.location.assign(url(issued.id));
    });
    root.querySelector('.payslips-dialog').addEventListener('input', update);
    update();
  }

  async function load() {
    try {
      if (payslipId) {
        drawPayslip(await api(`/${encodeURIComponent(payslipId)}`));
        return;
      }
      const data = await api();
      content.replaceChildren(...[
        el('section', { className: 'payslips-section' }, el('h2', {}, 'My payslips'), list(data.mine, 'You have no payslips yet.')),
        data.can_issue && issuing(data.staff),
        data.can_issue && logoSection(data.logo),
      ].filter(Boolean));
    } catch (error) {
      content.replaceChildren(problem(error));
    }
  }
  load();
}());
