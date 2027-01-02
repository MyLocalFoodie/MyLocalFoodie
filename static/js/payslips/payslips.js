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

  /* ----- One payslip ----- */
  function payslip(p) {
    const { locale } = p.country;
    const cash = (value, places) => money(value, p.currency, locale, places);
    const ytd = p.year_to_date;
    const number = (text, tag = 'td') => el(tag, { className: 'payslip-number' }, text);
    const head = (...names) => el('thead', {}, el('tr', {}, names.map((n, i) => (i ? number(n, 'th') : el('th', {}, n)))));
    const total = (label, value, sum, className) => el('tr', { className },
      el('th', { scope: 'row' }, label), number(cash(value)), ytd && number(sum === undefined ? '' : cash(sum)));

    return el('article', { className: 'payslip' },
      p.status === 'cancelled' && el('p', { className: 'payslips-message payslips-message--error' },
        `Cancelled by ${p.cancelled_by}: ${p.cancel_reason}`),
      el('header', {},
        el('div', {}, el('h2', {}, p.employee_name), el('p', {}, [p.role_name, p.venue_name].filter(Boolean).join(', ')), el('p', {}, `Payroll ID ${p.payroll_id}`)),
        el('div', {}, el('h2', {}, p.company_name), p.business_number && el('p', {}, `${p.country.business_number_label} ${p.business_number}`))),
      el('dl', {},
        el('div', {}, el('dt', {}, 'Pay period'), el('dd', {}, `${day(p.period_start)} to ${day(p.period_end)}`)),
        el('div', {}, el('dt', {}, 'Payment date'), el('dd', {}, day(p.payment_date))),
        p.annual_rate && el('div', {}, el('dt', {}, 'Annual salary'), el('dd', {}, cash(p.annual_rate))),
        el('div', {}, el('dt', {}, 'Net pay'), el('dd', {}, cash(p.net)))),
      el('table', {}, head('Earnings', 'Hours', 'Rate', 'Amount'), el('tbody', {},
        p.earnings.map((e) => el('tr', {}, el('th', { scope: 'row' }, e.description), number(e.hours || ''), number(e.rate ? cash(e.rate, 4) : ''), number(cash(e.amount)))))),
      el('table', {}, head('Summary', 'This pay', ...(ytd ? ['Year to date'] : [])), el('tbody', {},
        total('Gross pay', p.gross, ytd && ytd.gross),
        total(p.country.tax_label, p.tax, ytd && ytd.tax),
        p.deductions.map((d) => total(`${d.description}${d.paid_to ? `, paid to ${d.paid_to}` : ''}`, d.amount)),
        total('Net pay', p.net, ytd && ytd.net, 'payslip-total'))),
      el('table', {}, head('Paid by your employer on top', 'This pay', ...(ytd ? ['Year to date'] : [])), el('tbody', {},
        total(`${p.country.pension_label}${p.pension_fund ? `, ${p.pension_fund}` : ''}`, p.pension, ytd && ytd.pension))),
      p.leave.length > 0 && el('table', {}, head('Leave, in hours', 'Accrued', 'Taken', 'Balance'), el('tbody', {},
        p.leave.map((l) => el('tr', {}, el('th', { scope: 'row' }, l.label), number(l.accrued), number(l.taken), number(l.balance))))),
      ytd && el('small', {}, `Year to date adds up the payslips issued here since ${day(ytd.from)}.`),
      el('small', {}, `Issued by ${p.issued_by}.`));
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
    const unapproved = (hours) => (hours.waiting
      ? ` ${plural(hours.waiting, 'timesheet')} ${hours.waiting === 1 ? "isn't" : "aren't"} approved yet, so ${hours.waiting === 1 ? "its hours aren't" : "their hours aren't"} used.` : '');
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
          hoursMessage.textContent = `No approved timesheets or published shifts in this pay period.${unapproved(hours)}`;
          return;
        }
        found.forEach(([label, value, rate]) => {
          const line = addEarning(label, rate || '');
          line.hours.value = value;
          line.filledIn = true;
        });
        update();
        const sources = [hours.approved && plural(hours.approved, 'approved timesheet'),
          hours.rostered && `${plural(hours.rostered, 'rostered shift')} with no approved timesheet`].filter(Boolean);
        hoursMessage.textContent = `These hours are from ${sources.join(' and ')}.${unapproved(hours)} Enter any weekend rates, and list public holidays separately.`;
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
      ].filter(Boolean));
    } catch (error) {
      content.replaceChildren(problem(error));
    }
  }
  load();
}());
