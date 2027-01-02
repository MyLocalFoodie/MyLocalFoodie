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
    // A type with nothing entered is only worth showing if it has a target
    const shown = week.costs.filter((cost) => cost.amount !== null || cost.target !== null);
    const nothing = (cost) => (cost.amount === null ? 'Nothing entered' : `${money(cost.amount, data.currency)} spent`);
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
            make('small', cost.over > 0 ? 'costs-over' : '', cost.percent === null ? nothing(cost) : against(cost, data.currency)))))))),
    ].filter(Boolean);
  }

  return { figures, byArea, unsplitNote, percent, weekName, SHORT };
}());
