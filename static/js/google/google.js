/*
 * The signed-in person's own Google Calendar, Tasks and Gmail.
 *
 * The browser talks to Google directly. The access tokens are only kept in this page's
 * memory: they are never sent to our server or stored, and Google ends them within hours.
 */
(function () {
  'use strict';

  const root = document.getElementById('google');
  if (!root) return;
  const content = root.querySelector('[data-content]');

  /* Text is always added as text nodes, so emails and event names can't inject HTML. */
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
  const button = (text, onclick, kind = '', props = {}) => el('button', { type: 'button', className: `google-button ${kind}`, onclick, ...props }, text);
  const field = (label, input) => el('label', { className: 'google-field' }, label, input);
  const message = (text, isError) => el('p', { className: `google-message${isError ? ' google-message--error' : ''}`, role: 'status' }, text);
  const enc = encodeURIComponent;
  const pad = (n) => String(n).padStart(2, '0');
  const dateText = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const longDay = (d) => d.toLocaleDateString('en-AU', { weekday: 'long', day: 'numeric', month: 'long' });
  const shortDay = (d) => d.toLocaleDateString('en-AU', { day: 'numeric', month: 'short', year: 'numeric' });
  const clock = (d) => d.toLocaleTimeString('en-AU', { hour: 'numeric', minute: '2-digit' });

  class ConnectAgain extends Error {}

  /* ----- One panel: connecting, loading and calling Google ----- */
  function panel({ title, scope, base, start }) {
    const body = el('div');
    let token = null;
    let latest = 0;

    function offer(note, isError) {
      token = null;
      latest += 1;
      body.replaceChildren(message(note || '', isError), button(`Connect ${title}`, connect, 'google-button--main'));
    }

    function connect() {
      if (!window.google || !window.google.accounts || !window.google.accounts.oauth2) {
        offer("Google hasn't loaded yet. Wait a moment and try again. If it keeps happening, check that nothing is blocking accounts.google.com.", true);
        return;
      }
      const { oauth2 } = window.google.accounts;
      oauth2.initTokenClient({
        client_id: root.dataset.clientId,
        scope,
        prompt: '',
        callback: (reply) => {
          if (reply.error || !reply.access_token) offer("Google didn't connect. Try again.", true);
          else if (!oauth2.hasGrantedAllScopes(reply, scope)) offer(`${title} needs the permission you left unticked. Try again and tick it.`, true);
          else {
            token = reply.access_token;
            start(tools);
          }
        },
        error_callback: (error) => offer(error.type === 'popup_failed_to_open'
          ? 'Your browser blocked the Google window. Allow pop-ups for this page and try again.'
          : 'The Google window was closed before it finished.', true),
      }).requestAccessToken();
    }

    const tools = {
      body,
      async call(path, method = 'GET', data) {
        let response;
        try {
          response = await fetch(base + path, {
            method,
            headers: { Authorization: `Bearer ${token}`, ...(data ? { 'Content-Type': 'application/json' } : {}) },
            body: data ? JSON.stringify(data) : undefined,
          });
        } catch (_) {
          throw new Error("Couldn't reach Google. Check your connection and try again.");
        }
        if (response.status === 401) throw new ConnectAgain('Your Google connection has ended. Connect again to carry on.');
        if (response.status === 204) return null;
        const reply = await response.json().catch(() => null);
        if (response.ok) return reply;
        const reason = reply && reply.error && reply.error.message;
        throw new Error(`Google couldn't do that${reason ? `: ${reason}` : '. Try again.'}`);
      },
      /* Draw what `work` returns, unless something newer has been asked for since. */
      async load(place, work) {
        latest += 1;
        const mine = latest;
        place.replaceChildren(message('Loading…'));
        try {
          const nodes = await work();
          if (mine === latest) place.replaceChildren(...[nodes].flat().filter(Boolean));
        } catch (error) {
          if (mine === latest) tools.fail(error, place);
        }
      },
      fail(error, place) {
        if (error instanceof ConnectAgain) offer(error.message, true);
        else place.replaceChildren(message(error.message, true));
      },
    };
    offer();
    return el('section', { className: 'google-panel', 'aria-label': title }, el('h2', {}, title), body);
  }

  function dialog(title, ...children) {
    const box = el('dialog', { className: 'google-dialog', 'aria-label': title }, el('h3', {}, title), ...children);
    box.addEventListener('close', () => box.remove());
    root.append(box);
    box.showModal();
    return box;
  }

  /* Run `work` from a dialog's button: close it if that works, otherwise say why not. */
  async function finish(tools, box, note, work, after) {
    const buttons = [...box.querySelectorAll('button')];
    buttons.forEach((b) => { b.disabled = true; });
    try {
      await work();
      box.close();
      after();
    } catch (error) {
      buttons.forEach((b) => { b.disabled = false; });
      if (error instanceof ConnectAgain) { box.close(); tools.fail(error); } else note.replaceChildren(message(error.message, true));
    }
  }

  /* ----- Calendar ----- */
  async function calendar(tools) {
    const { body, call, load } = tools;
    let calendars = [];
    let current;
    let monday = new Date();
    monday.setHours(0, 0, 0, 0);
    monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7));
    const heading = el('p', { className: 'google-main' });
    const list = el('div');

    const canWrite = () => ['owner', 'writer'].includes(current.accessRole);
    const move = (days) => () => { monday = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + days); week(); };

    function week() {
      const end = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + 7);
      const last = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + 6);
      heading.textContent = `${shortDay(monday)} to ${shortDay(last)}`;
      load(list, async () => {
        const query = `timeMin=${enc(monday.toISOString())}&timeMax=${enc(end.toISOString())}&singleEvents=true&orderBy=startTime&maxResults=250`;
        const from = `/calendars/${enc(current.id)}/events?${query}`;
        const events = [];
        let page = '';
        do {
          const reply = await call(from + (page && `&pageToken=${enc(page)}`));
          events.push(...(reply.items || []).filter((event) => event.start));
          page = reply.nextPageToken || '';
        } while (page);
        if (!events.length) return message('Nothing on this week.');
        let day = '';
        return el('ul', { className: 'google-list' }, events.flatMap((event) => {
          const allDay = !event.start.dateTime;
          const from = new Date(event.start.dateTime || `${event.start.date}T00:00`);
          const to = new Date(event.end.dateTime || `${event.end.date}T00:00`);
          const shown = from < monday ? monday : from; // began before this week
          const label = longDay(shown);
          const isNew = label !== day;
          day = label;
          return [
            isNew && el('li', { className: 'google-day' }, label),
            el('li', {}, el('div', { className: 'google-main' },
              el('button', { type: 'button', className: 'google-open', onclick: () => open(event) }, event.summary || '(No title)'),
              el('small', {}, [allDay ? 'All day' : `${clock(from)} to ${clock(to)}`, event.location].filter(Boolean).join(', ')))),
          ];
        }));
      });
    }

    function open(event) {
      if (event && (!canWrite() || !event.start.dateTime)) {
        const box = dialog(event.summary || '(No title)', event.description && el('pre', {}, plainText(event.description)),
          el('div', { className: 'google-actions' },
            event.htmlLink && el('a', { className: 'google-button', href: event.htmlLink, target: '_blank', rel: 'noopener' }, 'Open in Google Calendar'),
            button('Close', () => box.close())));
        return;
      }
      const start = event ? new Date(event.start.dateTime) : new Date();
      if (!event) start.setHours(start.getHours() + 1, 0, 0, 0);
      const end = event ? new Date(event.end.dateTime) : new Date(start.getTime() + 3600000);
      const local = (d) => `${dateText(d)}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
      const title = el('input', { value: event ? event.summary || '' : '', maxLength: 300 });
      const from = el('input', { type: 'datetime-local', value: local(start) });
      const to = el('input', { type: 'datetime-local', value: local(end) });
      const details = el('textarea', { rows: 4, value: event ? event.description || '' : '' });
      const note = el('div');
      const where = `/calendars/${enc(current.id)}/events`;
      const save = () => {
        const [a, b] = [new Date(from.value), new Date(to.value)];
        const problem = !title.value.trim() ? 'Enter a title.' : !(b > a) && 'The end must be after the start.';
        if (problem) { note.replaceChildren(message(problem, true)); return; }
        const data = { summary: title.value.trim() };
        // Times that weren't touched are left out, so they keep their time zone
        if (!event || from.value !== local(start)) data.start = { dateTime: a.toISOString() };
        if (!event || to.value !== local(end)) data.end = { dateTime: b.toISOString() };
        if (!event || details.value !== (event.description || '')) data.description = details.value;
        finish(tools, box, note, () => call(event ? `${where}/${enc(event.id)}` : where, event ? 'PATCH' : 'POST', data), week);
      };
      const remove = () => {
        const extra = `${event.recurringEventId ? ' Only this date will be deleted, not the whole series.' : ''}${event.attendees ? " Google won't email the guests about it." : ''}`;
        if (window.confirm(`Delete "${event.summary || 'this event'}"?${extra}`)) finish(tools, box, note, () => call(`${where}/${enc(event.id)}`, 'DELETE'), week);
      };
      const box = dialog(event ? 'Edit event' : 'Add event',
        event && event.recurringEventId && message('This event repeats. Changes apply to this date only.'),
        field('Title', title), field('Starts', from), field('Ends', to), field('Details (optional)', details), note,
        el('div', { className: 'google-actions' },
          event && button('Delete', remove, 'google-button--danger'), button('Cancel', () => box.close()), button('Save', save, 'google-button--main')));
    }

    await load(body, async () => {
      calendars = (await call('/users/me/calendarList?maxResults=250')).items || [];
      current = calendars.find((c) => c.primary) || calendars[0];
      if (!current) return message("You don't have any calendars.");
      const add = button('Add event', () => open());
      const choose = el('select', { onchange: () => { current = calendars[choose.selectedIndex]; add.hidden = !canWrite(); week(); } },
        calendars.map((c) => el('option', { selected: c === current }, c.summaryOverride || c.summary)));
      add.hidden = !canWrite();
      return [
        el('div', { className: 'google-bar' }, field('Calendar', choose), add),
        el('div', { className: 'google-bar' }, heading, button('Earlier', move(-7)), button('Later', move(7))),
        list,
      ];
    });
    if (list.isConnected) week();
  }

  /* ----- Tasks ----- */
  async function tasks(tools) {
    const { body, call, load, fail } = tools;
    let lists = [];
    const choose = el('select', { onchange: () => show() });
    const list = el('div');
    const note = el('div');
    const path = () => `/lists/${enc(choose.value)}/tasks`;

    function show() {
      note.replaceChildren();
      load(list, async () => {
        const items = [];
        const from = path();
        let page = '';
        do {
          const reply = await call(`${from}?showCompleted=false&maxResults=100${page ? `&pageToken=${enc(page)}` : ''}`);
          items.push(...(reply.items || []));
          page = reply.nextPageToken;
        } while (page);
        if (!items.length) return message('Nothing to do.');
        items.sort((a, b) => (a.due || '9').localeCompare(b.due || '9'));
        return el('ul', { className: 'google-list' }, items.map((task) => row(task, from)));
      });
    }

    function row(task, from) {
      const name = el('button', { type: 'button', className: 'google-open', onclick: () => open(task, from) }, task.title || '(No title)');
      const tick = el('input', { type: 'checkbox', 'aria-label': `Done: ${task.title || 'task'}` });
      tick.addEventListener('change', async () => {
        tick.disabled = true;
        note.replaceChildren();
        try {
          await call(`${from}/${enc(task.id)}`, 'PATCH', { status: tick.checked ? 'completed' : 'needsAction' });
        } catch (error) {
          tick.checked = !tick.checked;
          fail(error, note);
        }
        tick.disabled = false;
        name.classList.toggle('google-done', tick.checked);
      });
      // Google only keeps the date, as midnight UTC
      const due = task.due && new Date(`${task.due.slice(0, 10)}T00:00`);
      return el('li', {}, tick, el('div', { className: 'google-main' }, name, due && el('small', {}, `Due ${shortDay(due)}`)));
    }

    function open(task, from = path()) {
      const title = el('input', { value: task ? task.title || '' : '', maxLength: 1024 });
      const due = el('input', { type: 'date', value: task && task.due ? task.due.slice(0, 10) : '' });
      const problem = el('div');
      const save = () => {
        if (!title.value.trim()) { problem.replaceChildren(message('Enter the task.', true)); return; }
        const data = { title: title.value.trim(), due: due.value ? `${due.value}T00:00:00.000Z` : null };
        finish(tools, box, problem, () => call(task ? `${from}/${enc(task.id)}` : from, task ? 'PATCH' : 'POST', data), show);
      };
      const remove = () => {
        if (window.confirm(`Delete "${task.title || 'this task'}"?`)) finish(tools, box, problem, () => call(`${from}/${enc(task.id)}`, 'DELETE'), show);
      };
      const box = dialog(task ? 'Edit task' : 'Add task', field('Task', title), field('Due date (optional)', due), problem,
        el('div', { className: 'google-actions' },
          task && button('Delete', remove, 'google-button--danger'), button('Cancel', () => box.close()), button('Save', save, 'google-button--main')));
    }

    await load(body, async () => {
      lists = (await call('/users/@me/lists?maxResults=100')).items || [];
      if (!lists.length) return message("You don't have any task lists. Add one in Google Tasks first.");
      choose.replaceChildren(...lists.map((l) => el('option', { value: l.id }, l.title)));
      return [el('div', { className: 'google-bar' }, field('List', choose), button('Add task', () => open())), note, list];
    });
    if (list.isConnected) show();
  }

  /* ----- Gmail: reading only. Replies and changes are made in Gmail itself. ----- */
  /* Every tag is taken out before anything is parsed, so tracking pictures can't load. */
  function plainText(html) {
    const untagged = html
      .replace(/<!--[\s\S]*?(?:-->|$)/g, '')
      .replace(/<(style|script|title)\b[\s\S]*?(?:<\/\1\s*>|$)/gi, '')
      .replace(/<[!?][^<>]*>/g, '')
      .replace(/<\/?[a-z](?:[^<>=]|=(?:"[^"]*"|'[^']*'|(?=[^"'])))*>/gi,
        (tag) => (/^<(?:br|\/(?:p|div|tr|li|h[1-6]))\b/i.test(tag) ? '\n' : ''))
      .replace(/</g, '&lt;');
    // Only text is left. Parsing it turns codes such as &amp; back into characters.
    return new DOMParser().parseFromString(untagged, 'text/html').body.textContent.replace(/[ \t\u00a0]+/g, ' ').replace(/ ?\n ?/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  }

  function decode(part) {
    const bytes = Uint8Array.from(atob(part.body.data.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));
    const charset = (/charset="?([^";\s]+)/i.exec(header(part, 'Content-Type')) || [])[1];
    try {
      return new TextDecoder(charset || 'utf-8').decode(bytes);
    } catch (_) {
      return new TextDecoder().decode(bytes);
    }
  }

  const header = (part, name) => ((part.headers || []).find((h) => h.name.toLowerCase() === name.toLowerCase()) || {}).value || '';

  function findPart(part, type) {
    if (part.mimeType === type && !part.filename && part.body && part.body.data) return part;
    for (const child of part.parts || []) {
      const found = findPart(child, type);
      if (found) return found;
    }
    return null;
  }

  function mail(tools) {
    const { body, call, load, fail } = tools;
    const search = el('input', { type: 'search', maxLength: 200 });
    const unread = el('select', { onchange: () => show() }, el('option', { value: '' }, 'All'), el('option', { value: 'is:unread' }, 'Unread'));
    const list = el('div');
    const note = el('div');

    async function rows(page, words) {
      const query = `maxResults=15&labelIds=INBOX${words ? `&q=${enc(words)}` : ''}${page ? `&pageToken=${enc(page)}` : ''}`;
      const reply = await call(`/users/me/messages?${query}`);
      const found = await Promise.all((reply.messages || []).map((m) => call(
        `/users/me/messages/${enc(m.id)}?format=metadata&metadataHeaders=From&metadataHeaders=Subject`)));
      return { next: reply.nextPageToken, items: found.map((mailItem) => {
        const isUnread = (mailItem.labelIds || []).includes('UNREAD');
        return el('li', {}, el('div', { className: 'google-main' },
          el('button', { type: 'button', className: `google-open${isUnread ? ' google-unread' : ''}`, onclick: () => open(mailItem.id) },
            header(mailItem.payload, 'Subject') || '(No subject)'),
          el('small', {}, `${isUnread ? 'Unread. ' : ''}${header(mailItem.payload, 'From')}, ${shortDay(new Date(Number(mailItem.internalDate)))}`)));
      }) };
    }

    function show() {
      note.replaceChildren();
      const words = [unread.value, search.value.trim()].filter(Boolean).join(' ');
      load(list, async () => {
        const first = await rows('', words);
        if (!first.items.length) return message('No emails found.');
        const items = el('ul', { className: 'google-list' }, first.items);
        let { next } = first;
        const more = button('Show more', async () => {
          more.disabled = true;
          try {
            const extra = await rows(next, words);
            items.append(...extra.items);
            next = extra.next;
            more.hidden = !next;
          } catch (error) {
            fail(error, note);
          }
          more.disabled = false;
        });
        more.hidden = !next;
        return [items, more];
      });
    }

    async function open(id) {
      note.replaceChildren(message('Opening…'));
      try {
        const { payload, internalDate, threadId } = await call(`/users/me/messages/${enc(id)}?format=full`);
        const plain = findPart(payload, 'text/plain');
        const html = !plain && findPart(payload, 'text/html');
        const text = plain ? decode(plain) : html ? plainText(decode(html)) : '';
        note.replaceChildren();
        const box = dialog(header(payload, 'Subject') || '(No subject)',
          el('p', { className: 'google-note' }, `From ${header(payload, 'From')}, ${shortDay(new Date(Number(internalDate)))} ${clock(new Date(Number(internalDate)))}`),
          el('pre', {}, text || 'This email has no text to show here. Open it in Gmail.'),
          el('div', { className: 'google-actions' },
            el('a', { className: 'google-button google-button--main', href: `https://mail.google.com/mail/#all/${enc(threadId)}`, target: '_blank', rel: 'noopener' }, 'Open in Gmail'),
            button('Close', () => box.close())));
      } catch (error) {
        fail(error, note);
      }
    }

    body.replaceChildren(
      el('form', { className: 'google-bar', onsubmit: (event) => { event.preventDefault(); show(); } },
        field('Search inbox', search), field('Show', unread), el('button', { className: 'google-button' }, 'Search')),
      el('p', { className: 'google-bar' }, el('a', { className: 'google-button', href: 'https://mail.google.com/mail/?view=cm&fs=1', target: '_blank', rel: 'noopener' }, 'Write an email in Gmail')),
      note, list);
    show();
  }

  if (!root.dataset.clientId) {
    content.replaceChildren(message("Google isn't set up for this app yet. It needs GOOGLE_CLIENT_ID in the app's settings.", true));
    return;
  }
  content.replaceChildren(el('div', { className: 'google-panels' },
    panel({ title: 'Google Calendar', scope: root.dataset.calendarScope, base: 'https://www.googleapis.com/calendar/v3', start: calendar }),
    panel({ title: 'Google Tasks', scope: root.dataset.tasksScope, base: 'https://tasks.googleapis.com/tasks/v1', start: tasks }),
    panel({ title: 'Gmail', scope: root.dataset.gmailScope, base: 'https://gmail.googleapis.com/gmail/v1', start: mail })));
}());
