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
  const field = (label, input, hint) => el('label', { className: 'payslips-field' }, label, input, hint && el('small', {}, hint));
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
    const start = el('input', { type: 'date', required: true });
    const end = el('input', { type: 'date', required: true });
    const paid = el('input', { type: 'date', required: true });
    const number = inputs({ value: defaults.business_number });
    const payType = el('select', { onchange: () => update() }, el('option', { value: 'hourly' }, 'Hourly'), el('option', { value: 'salary' }, 'Salary'));
    payType.value = defaults.pay_type;
    const annual = amount({ value: defaults.annual_rate || '' });
    const annualField = field('Annual salary', annual);
    const tax = amount({ required: true });
    const fund = inputs({ value: defaults.pension_fund });
    const pension = amount({ required: true, oninput: () => { pension.dataset.typed = 'yes'; } });
    const summary = el('p', { className: 'payslips-summary', role: 'status' });

    const lineTotal = (line) => (line.hours.value !== '' || line.rate.value !== ''
      ? cents(line.hours.value * line.rate.value) : cents(line.amount.value));

    /* Only a preview: the server works out the totals that are saved. */
    function update() {
      annualField.hidden = payType.value !== 'salary';
      annual.required = payType.value === 'salary';
      earnings.forEach((line) => {
        const byHour = line.hours.value !== '' || line.rate.value !== '';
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
      summary.textContent = `Gross ${cash(gross)}, net ${cash(gross - tax.value - taken)}`;
    }

    function addLine(lines, rows, line, className, cells, extra) {
      lines.push(line);
      const row = el('div', { className }, cells, el('button', {
        type: 'button',
        className: 'payslips-button',
        onclick() { lines.splice(lines.indexOf(line), 1); row.remove(); update(); },
      }, 'Remove'), extra);
      rows.append(row);
      update();
    }

    function addEarning(description = '', rate = '') {
      const line = {
        description: inputs({ required: true, value: description }),
        hours: amount({}),
        rate: amount({ step: '0.0001', value: rate }),
        amount: amount({ required: true }),
        counts: el('input', { type: 'checkbox', checked: true }),
      };
      // An amount worked out from hours goes when the hours and rate are cleared
      [line.hours, line.rate].forEach((input) => input.addEventListener('input', () => {
        if (line.hours.value === '' && line.rate.value === '') line.amount.value = '';
      }));
      addLine(earnings, earningRows, line, 'payslips-line', [
        field('Description', line.description), field('Hours', line.hours), field('Rate', line.rate), field('Amount', line.amount),
      ], el('label', { className: 'payslips-check' }, line.counts, `Counts towards ${country.pension_label.toLowerCase()}`));
    }

    function addDeduction() {
      const line = { description: inputs({ required: true }), paid_to: inputs({}), amount: amount({ required: true }) };
      addLine(deductions, deductionRows, line, 'payslips-line payslips-line--deduction', [
        field('Description', line.description), field('Paid to', line.paid_to), field('Amount', line.amount),
      ]);
    }

    if (defaults.pay_type === 'salary') addEarning('Salary');
    else addEarning('Ordinary hours', defaults.hourly_rate || '');

    openDialog(`New payslip for ${name}`, 'Issue payslip', [
      el('div', { className: 'payslips-fields' }, field('Pay period from', start), field('To', end), field('Payment date', paid)),
      el('div', { className: 'payslips-fields' },
        field(country.business_number_label, number), field('Paid by', payType), annualField),
      el('fieldset', {}, el('legend', {}, 'Earnings'),
        el('p', { className: 'payslips-message' }, 'Enter hours and a rate, or just an amount. List loadings, penalty rates, allowances and bonuses separately.'),
        earningRows, el('button', { type: 'button', className: 'payslips-button', onclick: () => addEarning() }, 'Add earnings')),
      el('fieldset', {}, el('legend', {}, 'Tax and deductions'),
        field(country.tax_label, tax, "The app doesn't work out tax. Enter the amount from your tax tables or payroll software."),
        deductionRows, el('button', { type: 'button', className: 'payslips-button', onclick: addDeduction }, 'Add deduction')),
      el('fieldset', {}, el('legend', {}, country.pension_label),
        el('div', { className: 'payslips-fields' },
          field(country.pension_fund_label, fund, "Only leave blank if they haven't chosen a fund yet."),
          field('Amount', pension, `Suggested at ${Number((country.pension_rate * 100).toFixed(2))}%. Check it before you issue.`))),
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
