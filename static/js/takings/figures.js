/* The main takings figures, shown on the dashboard and the takings page, and updating them from a linked till. */
window.Takings = (function () {
  'use strict';

  const asDate = (day) => new Date(`${day}T00:00:00Z`);
  const label = (day, options) => asDate(day).toLocaleDateString('en-AU', { timeZone: 'UTC', ...options }).replace(',', '');
  const money = (amount, currency) => Number(amount).toLocaleString('en-AU', { style: 'currency', currency });
  const daysBetween = (from, to) => Math.round((asDate(to) - asDate(from)) / 86400000);

  function difference(now, before, currency, than) {
    const cents = Math.round(now * 100) - Math.round(before * 100);
    return cents ? `${money(Math.abs(cents) / 100, currency)} ${cents > 0 ? 'more' : 'less'} than ${than}` : `The same as ${than}`;
  }

  function make(tag, className, ...children) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    element.append(...children.filter(Boolean));
    return element;
  }

  const figure = (title, amount, detail) => make('div', '',
    make('dt', '', title), make('dd', '', make('b', '', amount), detail && make('small', '', detail)));

  function figures(data, today, { linkToPage = false } = {}) {
    const { latest, week, currency } = data;
    const shown = [];
    if (data.so_far !== null) shown.push(figure('Today so far', money(data.so_far, currency)));
    if (latest) {
      const weekday = label(latest.date, { weekday: 'long' });
      const ago = daysBetween(latest.date, today);
      shown.push(figure(ago === 0 ? 'Today' : ago === 1 ? 'Yesterday' : label(latest.date, { weekday: 'long', day: 'numeric', month: 'long' }),
        money(latest.amount, currency),
        latest.week_before === null ? `Nothing entered for the ${weekday} before`
          : difference(latest.amount, latest.week_before, currency, `the ${weekday} before`)));
    }
    if (week) {
      shown.push(figure(`This week, ${week.days} ${week.days === 1 ? 'day' : 'days'} entered`, money(week.total, currency),
        week.week_before === null ? 'Last week has days missing, so they can’t be compared'
          : difference(week.total, week.week_before, currency, `the same ${week.days === 1 ? 'day' : 'days'} last week`)));
    }
    const result = [];
    if (shown.length) result.push(make('dl', 'takings-figures', ...shown));
    else {
      const none = make('p', 'takings-quiet', 'Nothing entered in the last five weeks. ');
      if (linkToPage) {
        const link = make('a', '', 'Enter takings');
        link.href = '/takings';
        none.append(link);
      }
      result.push(none);
    }
    if (data.till_problem) result.push(make('p', 'takings-warning', data.till_problem));
    return result;
  }

  /* Reads a week at a time until the till's figures are up to date. */
  async function update(csrfToken, venueId, onProgress) {
    for (let turn = 0; turn < 60; turn += 1) {
      const response = await fetch('/api/v1/takings/till/update', {
        method: 'POST', credentials: 'same-origin',
        headers: { Accept: 'application/json', 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
        body: JSON.stringify({ venue_id: venueId }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || "Couldn't update the takings. Try again later.");
      if (!data.more) return;
      if (onProgress) onProgress();
    }
  }

  return { figures, update, money, label };
}());
