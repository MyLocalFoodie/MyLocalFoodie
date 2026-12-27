/* Maestro chat: send a message, show the answer as it arrives, and reopen saved chats. */
(function () {
  'use strict';

  const root = document.getElementById('maestro-app');
  if (!root) return;
  const $ = (id) => document.getElementById(`maestro-${id}`);
  const [agent, find, options, messages, status, input, chats, side] = ['agent', 'find', 'options', 'messages', 'status', 'input', 'chats', 'side'].map($);
  const narrow = window.matchMedia('(max-width: 63.99rem)'); // same width as maestro.css
  const EXAMPLES = {
    general: ['What should I check before opening for the day?', 'How do I handle a complaint about slow service?', 'Help me plan a quiet Tuesday night'],
    'cuisine-pro': ['Cost a mushroom risotto for 40 people', 'What can I use instead of crème fraîche?', 'How long can cooked rice stay in the fridge?'],
    'operations-pro': ['Write an opening checklist for the kitchen', 'How many staff do I need for 120 covers?', 'How can I speed up table turnover?'],
    'finance-pro': ['What food cost percentage should I aim for?', 'Help me build a weekly budget', 'How do I work out my break-even point?'],
    'hr-pro': ['How do I run a probation review?', 'What should a warning letter include?', 'Write interview questions for a sous chef'],
    'payroll-pro': ['How do Sunday penalty rates work?', 'What goes into a final pay?', 'When is overtime payable?'],
    'bas-assistant': ['Which purchases have no GST?', 'Set up a BAS worksheet for this quarter', 'What do I need before I start my BAS?'],
    'stocktake-assistant': ['Set up a stocktake sheet for the bar', 'How do I work out stock variance?', 'Help me set par levels for dairy'],
    'report-generator': ['Turn my weekly sales into a report', 'Compare this month with last month', 'Write a summary for the owners'],
    'template-editor': ['Draft a casual employment offer letter', 'Write a uniform policy', 'Make a leave request form'],
  };
  const OPEN_CHAT = 'maestro_chat';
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

  const agentOption = (id) => [...agent.options].find((option) => option.value === id) || agent.options[0];

  function showAgent() {
    const option = agent.selectedOptions[0];
    $('avatar').replaceChildren(icon(option.dataset.icon));
    $('summary').textContent = option.dataset.summary;
    find.value = option.textContent;
    input.placeholder = `Message ${option.textContent}…`;
    if (messages.querySelector('.maestro-empty')) showEmpty();
  }

  // The agent search box: shows everyone when opened, then narrows as you type
  function openAgents(query = '') {
    const words = query.toLowerCase().split(/\s+/).filter(Boolean);
    const matches = [...agent.options].filter((option) => {
      const text = `${option.textContent} ${option.dataset.summary}`.toLowerCase();
      return words.every((word) => text.includes(word));
    });
    const named = (option) => option.textContent.toLowerCase().includes(query.trim().toLowerCase());
    matches.sort((a, b) => named(b) - named(a)); // names before descriptions
    options.replaceChildren(...matches.map((option) => {
      const row = el('div', { id: `maestro-option-${option.value}`, onclick: () => chooseAgent(option.value) },
        el('strong', {}, option.textContent), el('span', {}, option.dataset.summary));
      row.setAttribute('role', 'option');
      row.dataset.id = option.value;
      return row;
    }));
    if (!matches.length) options.append(el('p', {}, 'No agent matches. Maestro can answer general questions.'));
    options.hidden = false;
    find.setAttribute('aria-expanded', 'true');
    $('found').textContent = query ? `${matches.length} found` : '';
    const rows = [...options.querySelectorAll('[role="option"]')];
    markAgent(query ? rows[0] : rows.find((row) => row.dataset.id === agent.value));
  }

  function markAgent(row) {
    options.querySelectorAll('[role="option"]').forEach((other) => other.setAttribute('aria-selected', String(other === row)));
    if (row) {
      find.setAttribute('aria-activedescendant', row.id);
      row.scrollIntoView({ block: 'nearest' });
    } else find.removeAttribute('aria-activedescendant');
  }

  function closeAgents() {
    options.hidden = true;
    find.setAttribute('aria-expanded', 'false');
    find.removeAttribute('aria-activedescendant');
    $('found').textContent = '';
    find.value = agent.selectedOptions[0].textContent;
  }

  function chooseAgent(id) {
    agent.value = id;
    showAgent();
    closeAgents();
    // Put a keyboard user in the message box. On a phone that would bring up the keyboard over the examples
    if (window.matchMedia('(hover: hover)').matches) input.focus();
    else find.blur();
  }

  function agentKeys(event) {
    if (event.isComposing) return;
    const open = !options.hidden;
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      if (!open) { find.value = ''; openAgents(); return; }
      const rows = [...options.querySelectorAll('[role="option"]')];
      const at = rows.findIndex((row) => row.getAttribute('aria-selected') === 'true');
      const next = event.key === 'ArrowDown' ? at + 1 : Math.max(at, 0) - 1;
      if (rows.length) markAgent(rows[(next + rows.length) % rows.length]);
    } else if (event.key === 'Enter') {
      event.preventDefault();
      const row = options.querySelector('[aria-selected="true"]');
      if (!open) { find.value = ''; openAgents(); }
      else if (row) chooseAgent(row.dataset.id);
    } else if (event.key === 'Escape' && open) {
      closeAgents();
      find.select();
    }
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

  function remember(id) {
    chatId = id;
    try {
      if (id) sessionStorage.setItem(OPEN_CHAT, id);
      else sessionStorage.removeItem(OPEN_CHAT);
    } catch (_) { /* storage is blocked: the chat just won't reopen on refresh */ }
  }

  function showEmpty() {
    const current = agent.selectedOptions[0];
    const examples = (EXAMPLES[agent.value] || []).map((text) => el('button', {
      type: 'button',
      onclick() { input.value = text; fitInput(); input.focus(); },
    }, text, icon('fa-arrow-right')));
    messages.replaceChildren(el('div', { className: 'maestro-empty' },
      el('h2', {}, 'What can I help with?'),
      examples.length && el('h3', {}, `Try asking ${current.textContent}`),
      examples.length && el('div', { className: 'maestro-examples' }, ...examples)));
    messages.scrollTop = 0;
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

  function addMessage(role, text, agentId, sources) {
    if (role === 'user') {
      const node = el('div', { className: 'maestro-message maestro-message--user' }, text);
      messages.append(node);
      return { node };
    }
    const body = el('div', { className: 'maestro-text' });
    const from = agentOption(agentId);
    const avatar = el('span', { className: 'maestro-avatar' }, icon(from.dataset.icon));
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
      avatar, el('strong', {}, from.textContent), body, copy);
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
    const agentId = agent.value;
    const mine = begin('Thinking…');
    if (!chatId) messages.replaceChildren();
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
          remember(event.chat_id);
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
    showSide(false);
    const mine = begin('Opening chat…');
    try {
      const chat = await (await api(`/chats/${encodeURIComponent(id)}`, { signal: mine.signal })).json();
      if (mine.signal.aborted) return;
      remember(chat.id);
      agent.value = agentOption(chat.agent).value;
      showAgent();
      messages.replaceChildren();
      chat.messages.forEach((m) => addMessage(m.role, m.text, m.agent, m.sources));
      messages.scrollTop = messages.scrollHeight;
      markOpen();
    } catch (error) {
      if (mine.signal.aborted) return;
      if (error.status === 404) newChat();
      else showError(error);
    } finally {
      finish(mine);
    }
  }

  function newChat() {
    if (request) request.abort();
    finish(request);
    remember(null);
    showSide(false);
    showEmpty();
    markOpen();
    input.focus();
  }

  function markOpen() {
    chats.querySelectorAll('li').forEach((item) => {
      if (item.dataset.id === chatId) item.firstChild.setAttribute('aria-current', 'true');
      else item.firstChild.removeAttribute('aria-current');
    });
  }

  async function deleteChat(chat) {
    if (!window.confirm(`Delete "${chat.title}"?`)) return;
    try {
      await api(`/chats/${encodeURIComponent(chat.id)}`, { method: 'DELETE' });
      if (chat.id === chatId) newChat();
      loadChats();
    } catch (error) {
      showError(error);
    }
  }

  function showAccess(access) {
    $('blocked').textContent = access.message || '';
    $('form').hidden = !access.allowed;
  }

  async function loadChats() {
    try {
      const data = await (await api('/chats')).json();
      $('manage').hidden = !data.access.can_manage;
      showAccess(data.access);
      chats.replaceChildren(...data.chats.map((chat) => {
        const remove = el('button', { type: 'button', onclick: () => deleteChat(chat) }, icon('fa-trash-alt'));
        remove.setAttribute('aria-label', `Delete ${chat.title}`);
        const item = el('li', {},
          el('button', { type: 'button', title: chat.title, onclick: () => openChat(chat.id) }, chat.title), remove);
        item.dataset.id = chat.id;
        return item;
      }));
      if (!data.chats.length) chats.append(el('li', {}, 'No chats yet.'));
      else markOpen();
    } catch (error) {
      chats.replaceChildren(el('li', {}, "Couldn't load your chats."));
      if (error.status === 403) showAccess({ allowed: false, message: error.message });
    }
  }

  find.addEventListener('click', () => { if (options.hidden) { find.value = ''; openAgents(); } });
  find.addEventListener('input', () => openAgents(find.value));
  find.addEventListener('keydown', agentKeys);
  find.addEventListener('blur', closeAgents);
  options.addEventListener('mousedown', (event) => event.preventDefault()); // keeps the box focused until the click
  root.querySelectorAll('[data-new-chat]').forEach((button) => button.addEventListener('click', newChat));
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

  let saved = null;
  try { saved = sessionStorage.getItem(OPEN_CHAT); } catch (_) { /* storage is blocked */ }
  showAgent();
  showEmpty();
  loadChats();
  if (saved) openChat(saved);
}());
