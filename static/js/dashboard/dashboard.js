/* The dashboard: to-dos, who's working today, notices, the viewer's week and new recipes. */
(function () {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const page = $('dashboard');
  const MOST_PEOPLE = 6;

  /* ----- Dates: plain YYYY-MM-DD strings, so time zones can't shift the day ----- */
  const pad = (n) => String(n).padStart(2, '0');
  const localDay = (date) => `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  const today = localDay(new Date());
  const asDate = (day) => new Date(`${day}T00:00:00Z`);
  const addDays = (day, count) => new Date(asDate(day).getTime() + count * 86400000).toISOString().slice(0, 10);
  const label = (day, options) => asDate(day).toLocaleDateString('en-AU', { timeZone: 'UTC', ...options });

  // "17:30" -> "5:30 pm", "09:00" -> "9 am"
  function clock(time) {
    const [hour, minute] = time.split(':').map(Number);
    return `${hour % 12 || 12}${minute ? `:${pad(minute)}` : ''} ${hour < 12 ? 'am' : 'pm'}`;
  }

  /* Text is always added as text, so names and notes can't inject HTML. */
  function make(tag, className, ...children) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    element.append(...children.filter(Boolean));
    return element;
  }

  function row(href, first, title, detail, text) {
    const element = make(href ? 'a' : 'div', 'dash-row', first,
      make('span', '', make('b', '', title), text && make('small', 'dash-text', text), detail && make('small', '', detail)));
    if (href) element.href = href;
    return make('li', '', element);
  }

  const fill = (id, rows, none) => $(id).replaceChildren(...(rows.length ? rows : [make('li', 'dash-none', none)]));

  async function get(path) {
    let response;
    try {
      response = await fetch(path, { credentials: 'same-origin', headers: { Accept: 'application/json' } });
    } catch {
      throw new Error("Couldn't reach the server. Check your connection and reload the page.");
    }
    const data = await response.json().catch(() => null);
    if (!response.ok || !data) {
      const error = new Error(response.status === 403 && data && data.error
        ? data.error : 'Something went wrong. Reload the page and try again.');
      error.status = response.status;
      throw error;
    }
    return data;
  }

  /* ----- Sections ----- */
  const TO_DO = {
    open_shifts: ['shift without cover', 'shifts without cover', 'In the next seven days', '/rosters'],
    draft_shifts: ['shift not published', 'shifts not published', "Staff can't see drafts yet", '/rosters'],
    timesheets_to_approve: ['timesheet to approve', 'timesheets to approve', "Check your team's hours", '/timesheets'],
    timesheets_returned: ['timesheet sent back to you', 'timesheets sent back to you', 'Correct it, then send it again', '/timesheets'],
    timesheets_to_add: ['shift with no timesheet', 'shifts with no timesheet', 'Add the hours you worked in the last week', '/timesheets'],
    confirm_job_description: ['job description to confirm', '', "Read yours, then confirm you've read it", '/job-descriptions'],
    write_job_descriptions: ['role with no job description', 'roles with no job description', 'People work in these roles now', '/job-descriptions'],
  };

  function showToDo(items) {
    fill('to-do', items.filter((item) => TO_DO[item.kind]).map(({ kind, count }) => {
      const [one, many, detail, href] = TO_DO[kind];
      return row(href, make('span', 'dash-number', String(count)), count === 1 ? one : many, detail);
    }), 'Nothing to do right now.');
  }

  function showWorking(shifts) {
    if (!shifts) {
      fill('working', [], 'Your staff record needs a venue and work area to show a roster.');
      return;
    }
    const rows = shifts.slice(0, MOST_PEOPLE).map((shift) => row('', make('span', 'dash-time', clock(shift.start_time)),
      shift.me ? 'You' : shift.name, [shift.work_area, `until ${clock(shift.end_time)}`].filter(Boolean).join(', ')));
    const more = shifts.length - MOST_PEOPLE;
    if (more > 0) rows.push(row('/rosters', null, `${more} more on the roster`));
    fill('working', rows, 'Nobody is rostered today.');
  }

  function showNotices(notices) {
    fill('notices', notices.map((notice) => {
      const posted = localDay(new Date(notice.created_at));
      const when = posted === today ? 'today' : label(posted, { day: 'numeric', month: 'short' });
      return row('/notes', null, notice.title, `${notice.author ? `${notice.author}, ` : ''}${notice.board}, ${when}`, notice.text);
    }), 'No notices for your venue or work area.');
  }

  const hours = (shift) => (shift.is_rdo ? 'Day off' : `${clock(shift.start_time)} – ${clock(shift.end_time)}`);

  function showWeek(shifts) {
    $('week-section').hidden = !shifts.length; // the line at the top says there are none
    $('week').replaceChildren(...[0, 1, 2, 3, 4, 5, 6].map((count) => {
      const day = addDays(today, count);
      const mine = shifts.filter((shift) => shift.date === day);
      const name = count ? label(day, { weekday: 'short', day: 'numeric', month: 'short' }) : 'Today';
      return make('li', mine.some((shift) => !shift.is_rdo) ? 'dash-on' : '', make('b', '', name),
        ...(mine.length ? mine.flatMap((shift) => [make('span', '', hours(shift)), shift.notes && make('span', 'dash-note', shift.notes)])
          : [make('span', '', 'Not rostered')]));
    }));
  }

  function summary(shifts) {
    const now = shifts.filter((shift) => shift.date === today);
    const working = now.filter((shift) => !shift.is_rdo);
    if (working.length) return `You're on from ${working.map((s) => `${clock(s.start_time)} to ${clock(s.end_time)}`).join(', then ')}.`;
    const next = shifts.find((shift) => shift.date !== today && !shift.is_rdo);
    const later = next ? `Your next shift is ${label(next.date, { weekday: 'long' })} at ${clock(next.start_time)}.`
      : 'You have no shifts in the next seven days.';
    return now.length ? `It's your day off. ${later}` : later;
  }

  /* ----- Takings and costs, for managers and finance ----- */
  function showTakings(data) {
    $('takings-section').hidden = !data;
    if (data) $('takings-figures').replaceChildren(...window.Takings.figures(data, today, { linkToPage: true }));
  }

  function showCosts(data) {
    $('costs-section').hidden = !data;
    if (data) $('costs-figures').replaceChildren(...window.Costs.figures(data, { linkToPage: true }));
  }

  async function updateTakings(data) {
    if (!data || !data.update_due) return;
    await window.Takings.update(page.dataset.csrfToken, data.venue_id).catch(() => {}); // the new figures say what's wrong
    const fresh = await get(`/api/v1/dashboard?date=${today}`);
    showTakings(fresh.takings);
    showCosts(fresh.costs);
  }

  /* ----- Recipes ----- */
  function photo(address) {
    try {
      const url = new URL(address, window.location.origin);
      return /^https?:$/.test(url.protocol) ? url.href : '';
    } catch { return ''; }
  }

  function recipe(item, withPhotos) {
    const link = make('a', 'dash-recipe');
    link.href = `/recipes/${encodeURIComponent(item.recipe_id)}`;
    const source = item.img_url && photo(item.img_url);
    if (source) {
      const image = make('img');
      image.alt = '';
      image.addEventListener('error', () => image.replaceWith(make('i')));
      image.src = source;
      link.append(image);
    } else if (withPhotos) link.append(make('i')); // a plain box, to line up with the others
    link.append(make('b', '', item.title || 'Untitled recipe'));
    if (item.by) link.append(make('small', '', item.by));
    return make('li', '', link);
  }

  async function showRecipes() {
    try {
      const { data } = await get('/api/v1/recipes/search/venue?page_size=4');
      const withPhotos = data.some((item) => item.img_url);
      $('recipes').replaceChildren(...data.map((item) => recipe(item, withPhotos)));
      $('dash-recipes').hidden = !data.length;
    } catch { /* an extra; the rest of the page says what's wrong */ }
  }

  /* ----- Start ----- */
  async function load() {
    $('dash-date').textContent = label(today, { weekday: 'long', day: 'numeric', month: 'long' }).replace(',', '');
    try {
      const data = await get(`/api/v1/dashboard?date=${today}`);
      showToDo(data.to_do);
      showWorking(data.working);
      showNotices(data.notices);
      showTakings(data.takings);
      showCosts(data.costs);
      showWeek(data.my_shifts);
      $('dash-summary').textContent = summary(data.my_shifts);
      $('dash-body').hidden = false;
      await Promise.all([showRecipes(), updateTakings(data.takings).catch(() => {})]);
    } catch (error) {
      if (error.status === 401) {
        const link = make('a', '', 'Sign in');
        link.href = page.dataset.loginUrl;
        $('dash-summary').replaceChildren(link, ' to see your day.');
      } else {
        $('dash-summary').setAttribute('role', 'alert');
        $('dash-summary').textContent = error.message;
      }
    } finally {
      page.removeAttribute('aria-busy');
    }
  }

  load();
}());
