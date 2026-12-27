/* Maestro. The address says what to show, so Back works:
     #             a new chat with Maestro
     #agents       every agent, with a search box
     #agent/hr-pro one agent: example questions, your chats with it, and a new chat
     #chat/<id>    a saved chat, which stays with the agent it was started with */
(function () {
  'use strict';

  const root = document.getElementById('maestro-app');
  if (!root) return;
  const $ = (id) => document.getElementById(`maestro-${id}`);
  const [messages, status, input, chats, side] = ['messages', 'status', 'input', 'chats', 'side'].map($);
  const agents = new Map([...$('list').querySelectorAll('[data-agent]')].map((link) => [link.dataset.agent, {
    name: link.querySelector('strong').textContent, summary: link.querySelector('span').textContent, row: link.parentElement,
  }]));
  const narrow = window.matchMedia('(max-width: 63.99rem)'); // same width as maestro.css
  const EXAMPLES = {
    general: ['What should I check before opening for the day?', 'How do I handle a complaint about slow service?', 'Help me plan a quiet Tuesday night'],
    'cuisine-pro': ['Cost a mushroom risotto for 40 people', 'What can I use instead of crème fraîche?', 'How long can cooked rice stay in the fridge?'],
    'operations-pro': ['Write an opening checklist for the kitchen', 'How many staff do I need for 120 covers?', 'How can I speed up table turnover?'],
    'finance-pro': ['What food cost percentage should I aim for?', 'Help me build a weekly budget', 'How do I work out my break-even point?'],
    'hr-pro': ['How do I run a probation review?', 'What should a warning letter include?', 'Write interview questions for a sous chef'],
    'fair-work': ['Which award covers my café?', 'What breaks are staff entitled to?', 'How much notice do I give when ending a job?'],
    'payroll-pro': ['How do Sunday penalty rates work?', 'What goes into a final pay?', 'When is overtime payable?'],
    'bas-assistant': ['Which purchases have no GST?', 'Set up a BAS worksheet for this quarter', 'What do I need before I start my BAS?'],
    'stocktake-assistant': ['Set up a stocktake sheet for the bar', 'How do I work out stock variance?', 'Help me set par levels for dairy'],
    'report-generator': ['Turn my weekly sales into a report', 'Compare this month with last month', 'Write a summary for the owners'],
    'template-editor': ['Draft a casual employment offer letter', 'Write a uniform policy', 'Make a leave request form'],
  };
  const VIEWS = ['start', 'agents', 'agent', 'messages'];
  let agentId = 'general';
  let chatId = null;
  let request = null; // the answer or chat being loaded; starting another cancels it

  function el(tag, props, ...children) {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children.filter(Boolean));
    return node;
  }

  async function api(path, options = {}) {
    let response;
    try {
      response = await fetch(`/api/v1/maestro${path}`, {
        credentials: 'same-origin',
        ...options,
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': root.dataset.csrfToken },
      });
    } catch (error) {
      if (error.name === 'AbortError') throw error;
      throw new Error("Couldn't reach the server. Check your connection and try again.");
    }
    if (response.ok) return response;
    const data = await response.json().catch(() => null);
    const error = new Error(response.status === 401 ? 'Your sign-in has ended.'
      : (data && data.error) || 'Something went wrong. Reload the page and try again.');
    error.status = response.status;
    throw error;
  }

  function icon(name) {
    const node = el('i', { className: `fas ${name}` });
    node.setAttribute('aria-hidden', 'true');
    return node;
  }

  function show(view) {
    VIEWS.forEach((name) => { $(name).hidden = name !== view; });
    $('foot').hidden = view === 'agents';
    $('again').hidden = view !== 'messages';
    $('current').hidden = view === 'agents';
    $('current').replaceChildren(...(view === 'agent' ? [icon('fa-chevron-left'), 'Agents']
      : [agents.get(agentId).name, icon('fa-chevron-down')]));
    $('current').setAttribute('aria-label', view === 'agent' ? 'All agents' : `${agents.get(agentId).name}. Choose another agent`);
    $(view).scrollTop = 0;
  }

  function setAgent(id) {
    agentId = agents.has(id) ? id : 'general';
    input.placeholder = `Message ${agents.get(agentId).name}…`;
    $('again').href = agentId === 'general' ? '#' : `#agent/${agentId}`;
  }

  // Where there's a keyboard, start typing straight away. On a phone it would cover half the page
  function focusOn(node) {
    if (window.matchMedia('(hover: hover)').matches) node.focus();
  }

  function filterAgents() {
    const words = $('find').value.toLowerCase().split(/\s+/).filter(Boolean);
    let found = 0;
    agents.forEach(({ name, summary, row }) => {
      const text = `${name} ${summary}`.toLowerCase();
      row.hidden = !words.every((word) => text.includes(word));
      if (!row.hidden) found += 1;
    });
    $('none').hidden = found > 0;
    $('found').textContent = words.length ? `${found} found` : '';
  }

  function showAgent() {
    const { name, summary } = agents.get(agentId);
    $('name').textContent = name;
    $('summary').textContent = summary;
    $('examples').replaceChildren(...(EXAMPLES[agentId] || []).map((text) => el('button', {
      type: 'button',
      onclick() { input.value = text; fitInput(); input.focus(); },
    }, text)));
    $('agent-chats').replaceChildren();
    show('agent');
    loadAgentChats();
  }

  function route() {
    const [view, id] = window.location.hash.slice(1).split('/');
    showSide(false);
    if (view === 'chat' && id) {
      openChat(decodeURIComponent(id));
      return;
    }
    if (request) request.abort();
    finish(request);
    chatId = null;
    if (view === 'agents') {
      $('find').value = '';
      filterAgents();
      show('agents');
      focusOn($('find'));
    } else {
      setAgent(view === 'agent' ? id : 'general');
      if (view === 'agent') showAgent();
      else show('start');
      focusOn(input);
    }
    markOpen();
  }

  function go(hash) {
    if (window.location.hash === hash) route();
    else window.location.hash = hash;
  }

  // On narrow screens the chat list slides over the chat, which can't be used until it closes
  function showSide(open) {
    const over = open && narrow.matches;
    const wasOpen = side.classList.contains('is-open');
    side.classList.toggle('is-open', over);
    $('scrim').hidden = !over;
    $('main').inert = over;
    $('side-open').setAttribute('aria-expanded', String(over));
    if (over) $('side-close').focus();
    else if (wasOpen && narrow.matches) $('side-open').focus();
  }

  function fitInput() {
    input.style.height = 'auto';
    input.style.height = `${input.scrollHeight}px`;
  }

  function showError(error) {
    messages.append(el('p', { className: 'maestro-message maestro-message--error' }, `${error.message} `,
      error.status === 401 && el('a', { href: root.dataset.loginUrl }, 'Sign in again')));
    messages.scrollTop = messages.scrollHeight;
  }

  function addMessage(role, text, from, sources) {
    if (role === 'user') {
      const node = el('div', { className: 'maestro-message maestro-message--user' }, text);
      messages.append(node);
      return { node };
    }
    const body = el('div', { className: 'maestro-text' });
    let raw = '';
    const copy = el('button', {
      type: 'button',
      className: 'maestro-copy',
      async onclick() {
        try {
          await navigator.clipboard.writeText(raw);
          copy.textContent = 'Copied';
        } catch (_) {
          copy.textContent = "Couldn't copy";
        }
        setTimeout(() => { copy.textContent = 'Copy answer'; }, 2000);
      },
    }, 'Copy answer');
    const node = el('article', { className: 'maestro-message maestro-message--assistant' },
      el('strong', { className: 'sr-only' }, (agents.get(from) || agents.get('general')).name), body, copy);
    const message = {
      node,
      setText(value) { raw = value; body.replaceChildren(...window.maestroMarkdown(value)); },
      setSources(list) {
        if (!list || !list.length) return;
        copy.before(el('div', { className: 'maestro-sources' }, 'Sources', el('ul', {},
          ...list.filter((s) => /^https?:/.test(s.url)).map((s) => el('li', {},
            el('a', { href: s.url, target: '_blank', rel: 'noopener noreferrer' }, s.title))))));
      },
    };
    message.setText(text);
    message.setSources(sources);
    messages.append(node);
    return message;
  }

  function begin(text) {
    if (request) request.abort();
    request = new AbortController();
    status.textContent = text;
    $('send').disabled = true;
    return request;
  }

  function finish(mine) {
    if (request !== mine) return;
    request = null;
    status.textContent = '';
    $('send').disabled = false;
  }

  async function* readEvents(response) {
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    for (;;) {
      const { done, value } = await reader.read();
      buffer += done ? '' : decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop();
      for (const line of lines) if (line) yield JSON.parse(line);
      if (done) return;
    }
  }

  async function send() {
    const text = input.value.trim();
    if (!text || request) return;
    const mine = begin('Thinking…');
    if (!chatId) messages.replaceChildren();
    show('messages');
    const question = addMessage('user', text);
    let reply = null;
    let answer = '';
    let frame = 0;
    let done = false;
    input.value = '';
    fitInput();
    messages.scrollTop = messages.scrollHeight;

    const draw = () => {
      frame = 0;
      const atEnd = messages.scrollHeight - messages.scrollTop - messages.clientHeight < 80;
      if (!reply) reply = addMessage('assistant', '', agentId);
      reply.setText(answer);
      if (atEnd) messages.scrollTop = messages.scrollHeight;
    };

    try {
      const response = await api('/chat', {
        method: 'POST',
        signal: mine.signal,
        body: JSON.stringify({ message: text, agent: agentId, chat_id: chatId }),
      });
      for await (const event of readEvents(response)) {
        if (event.type === 'text') {
          answer += event.text;
          status.textContent = 'Writing…';
          frame = frame || requestAnimationFrame(draw);
        } else if (event.type === 'status') {
          status.textContent = event.text;
        } else if (event.type === 'sources') {
          cancelAnimationFrame(frame);
          draw();
          reply.setSources(event.sources);
        } else if (event.type === 'error') {
          throw new Error(event.error);
        } else if (event.type === 'done') {
          done = true;
          chatId = event.chat_id;
          const address = `#chat/${encodeURIComponent(chatId)}`;
          if (window.location.hash !== address) window.history.pushState(null, '', address);
        }
      }
      if (!done) throw new Error('The connection dropped before the answer finished. Please try again.');
      loadChats();
    } catch (error) {
      if (mine.signal.aborted) return; // they opened another chat
      if (!answer) question.node.remove();
      if (!input.value) input.value = text;
      fitInput();
      loadChats(); // they may have just reached a limit
      showError(error instanceof TypeError
        ? new Error('The connection dropped before the answer finished. Please try again.') : error);
    } finally {
      if (frame) cancelAnimationFrame(frame);
      if (answer && !mine.signal.aborted) draw();
      finish(mine);
    }
  }

  async function openChat(id) {
    const mine = begin('Opening chat…');
    try {
      const chat = await (await api(`/chats/${encodeURIComponent(id)}`, { signal: mine.signal })).json();
      if (mine.signal.aborted) return;
      chatId = chat.id;
      setAgent(chat.agent);
      messages.replaceChildren();
      show('messages');
      chat.messages.forEach((m) => addMessage(m.role, m.text, m.agent, m.sources));
      messages.scrollTop = messages.scrollHeight;
      markOpen();
    } catch (error) {
      if (mine.signal.aborted) return;
      if (error.status === 404) { window.history.replaceState(null, '', '#'); route(); return; }
      chatId = null;
      messages.replaceChildren();
      show('messages');
      showError(error);
    } finally {
      finish(mine);
    }
  }

  function markOpen() {
    chats.querySelectorAll('li[data-id]').forEach((item) => {
      if (item.dataset.id === chatId) item.firstChild.setAttribute('aria-current', 'true');
      else item.firstChild.removeAttribute('aria-current');
    });
  }

  async function deleteChat(chat) {
    if (!window.confirm(`Delete "${chat.title}"?`)) return;
    try {
      await api(`/chats/${encodeURIComponent(chat.id)}`, { method: 'DELETE' });
      if (chat.id === chatId) go($('again').hash);
      else if (!$('agent').hidden) loadAgentChats();
      loadChats();
    } catch (error) {
      window.alert(error.message);
    }
  }

  function showAccess(access) {
    $('blocked').textContent = access.message || '';
    $('form').hidden = !access.allowed;
  }

  function listChats(list, found) {
    list.replaceChildren(...found.map((chat) => {
      const remove = el('button', { type: 'button', onclick: () => deleteChat(chat) }, icon('fa-trash-alt'));
      remove.setAttribute('aria-label', `Delete ${chat.title}`);
      const item = el('li', {}, el('a', { href: `#chat/${encodeURIComponent(chat.id)}`, title: chat.title }, chat.title), remove);
      item.dataset.id = chat.id;
      return item;
    }));
    if (!found.length) list.append(el('li', {}, 'No chats yet.'));
  }

  async function loadChats() {
    try {
      const data = await (await api('/chats')).json();
      $('manage').hidden = !data.access.can_manage;
      showAccess(data.access);
      listChats(chats, data.chats);
      markOpen();
    } catch (error) {
      chats.replaceChildren(el('li', {}, "Couldn't load your chats."));
      if (error.status === 403) showAccess({ allowed: false, message: error.message });
    }
  }

  async function loadAgentChats() {
    const wanted = agentId;
    const list = $('agent-chats');
    try {
      const data = await (await api(`/chats?agent=${encodeURIComponent(wanted)}`)).json();
      if (wanted === agentId) listChats(list, data.chats);
    } catch (_) {
      if (wanted === agentId) list.replaceChildren(el('li', {}, "Couldn't load your chats."));
    }
  }

  $('find').addEventListener('input', filterAgents);
  $('find').addEventListener('keydown', (event) => {
    const first = [...agents].find(([, { row }]) => !row.hidden);
    if (event.key === 'Enter' && !event.isComposing && first) go(`#agent/${first[0]}`);
  });
  // A link to what's already showing still starts it afresh
  root.addEventListener('click', (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || link.hash !== window.location.hash) return;
    event.preventDefault();
    route();
  });
  window.addEventListener('hashchange', route);
  $('app-menu').addEventListener('click', () => { showSide(false); document.getElementById('drawer-open').click(); });
  $('side-open').addEventListener('click', () => showSide(true));
  $('side-close').addEventListener('click', () => showSide(false));
  $('scrim').addEventListener('click', () => showSide(false));
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && side.classList.contains('is-open')) showSide(false);
  });
  narrow.addEventListener('change', () => showSide(false));
  input.addEventListener('input', fitInput);
  $('form').addEventListener('submit', (event) => { event.preventDefault(); send(); });
  input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      send();
    }
  });

  loadChats();
  route();
}());
