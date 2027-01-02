/* The latest finished week's costs against target, shown on the dashboard and the costs page. */
window.Costs = (function () {
  'use strict';

  const { money, label } = window.Takings;

  function make(tag, className, ...children) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    element.append(...children.filter(Boolean));
    return element;
  }

  const percent = (value) => `${value.toLocaleString('en-AU', { maximumFractionDigits: 1 })}%`;
  const short = (day) => label(day, { day: 'numeric', month: 'short' });
  const sameMonth = (week) => week.start.slice(0, 7) === week.end.slice(0, 7);
  const weekName = (week) => `${sameMonth(week) ? label(week.start, { day: 'numeric' }) : short(week.start)} to ${short(week.end)}`;

  /* "1.2 points over your 30% target, $84.00" */
  function against(cost, currency) {
    if (cost.target === null) return 'No target set';
    if (cost.percent === null) return `Target ${percent(cost.target)}`;
    if (cost.private) return `Your ${percent(cost.target)} target includes salaries`;
    if (!cost.over) return `On your ${percent(cost.target)} target`;
    const points = Math.abs(cost.over);
    return `${points.toLocaleString('en-AU', { maximumFractionDigits: 1 })} ${points === 1 ? 'point' : 'points'} ${cost.over > 0 ? 'over' : 'under'} your ${
      percent(cost.target)} target, ${money(Math.abs(cost.over_amount), currency)}`;
  }

  const SHORT = { food: 'Food', drinks: 'Drinks', wages: 'Wages', other: 'Other' }; // under its work area's heading

  /* [["Kitchen", [food, wages, other]], ["Front of house", [drinks, wages, other]]] */
  function byArea(costs) {
    const areas = new Map();
    costs.forEach((cost) => areas.set(cost.area, [...(areas.get(cost.area) || []), cost]));
    return [...areas.values()].map((found) => [found[0].area_name || 'No work area', found]);
  }

  const unsplitNote = ({ days, unsplit }) => `${unsplit} of ${days + unsplit} days aren’t split into food and drinks`;

  /* What worked-out wages don't include yet, such as "3 timesheets not approved, 1 shift with no timesheet" */
  function leftOut({ left_out: left }) {
    if (!left) return '';
    const count = (number, one, many, rest) => number > 0 && `${number} ${number === 1 ? one : many} ${rest}`;
    return [count(left.waiting, 'timesheet', 'timesheets', 'not approved'), count(left.missing, 'shift', 'shifts', 'with no timesheet'),
      count(left.no_rate, 'person', 'people', 'with no pay rate')].filter(Boolean).join(', ');
  }

  function wagesNote(wages, onTop, currency) {
    if (!wages || wages.source === undefined) return '';
    const missing = leftOut(wages);
    const from = ['timesheets', 'both'].includes(wages.source) ? `Wages are from approved timesheets${wages.private ? '' : ' and salaries'}, with ${onTop}${
      wages.source === 'both' ? ', and some were entered' : ''}.` : '';
    const hourly = wages.per_hour && `Hourly staff cost ${money(wages.per_hour, currency)} an hour on average.`;
    const salary = wages.private && 'Salaries aren’t included, because they would show what one person is paid.';
    return [from, hourly, salary, missing && `Not counted in wages yet: ${missing}.`].filter(Boolean).join(' ');
  }

  function figures(data, { linkToPage = false } = {}) {
    const week = data.latest;
    if (!week) {
      const none = make('p', 'takings-quiet', data.needs_split
        ? 'Your takings aren’t split into food and drinks yet, so costs have nothing to be measured against. '
        : 'No finished week in the last five has both costs and sales. ');
      if (linkToPage || data.needs_split) {
        const link = make('a', '', data.needs_split ? 'Split your takings' : 'Enter costs');
        link.href = data.needs_split ? '/takings' : '/costs';
        none.append(link);
      }
      return [none];
    }
    // A type with no amount is only worth showing if it has a target, or there's a reason to give
    const shown = week.costs.filter((cost) => cost.amount !== null || cost.target !== null || cost.private || leftOut(cost));
    const nothing = (cost) => {
      if (cost.amount !== null) return `${money(cost.amount, data.currency)} spent`;
      return cost.private || leftOut(cost) ? 'Not known yet' : 'Nothing entered';
    };
    const salesNote = (sales) => {
      const { name, amount, days, unsplit } = sales;
      if (unsplit) return `${unsplitNote(sales)}, so there’s no share of ${name} yet.`;
      if (amount === null) return `No ${name} entered for this week.`;
      return `Share of ${money(amount, data.currency)} ${name} without ${data.tax}.${days < 7
        ? ` ${days} of 7 days are entered, so if you were open on the others these shares are too high.` : ''}`;
    };
    return [
      make('p', 'takings-quiet', `Week of ${weekName(week)}`),
      ...byArea(shown).map(([name, costs]) => make('div', 'costs-area', make(linkToPage ? 'h3' : 'h2', '', name),
        make('p', 'takings-quiet', salesNote(week.sales[costs[0].area])),
        make('dl', 'takings-figures', ...costs.map((cost) => make('div', '', make('dt', '', SHORT[cost.type]),
          make('dd', '', make('b', '', cost.percent === null ? '–' : percent(cost.percent)),
            make('small', cost.over > 0 ? 'costs-over' : '', cost.percent === null ? nothing(cost) : against(cost, data.currency)))))),
        ((note) => note && make('p', 'takings-quiet', note))(wagesNote(costs.find((cost) => cost.type === 'wages'), data.on_top, data.currency)))),
    ].filter(Boolean);
  }

  return { figures, byArea, leftOut, unsplitNote, percent, weekName, SHORT };
}());
