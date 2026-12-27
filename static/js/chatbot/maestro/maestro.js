/* Maestro chat: send a message, show the answer as it arrives, and reopen saved chats. */
(function () {
  'use strict';

  const root = document.getElementById('maestro-app');
  if (!root) return;
  const $ = (id) => document.getElementById(`maestro-${id}`);
  const [agent, messages, status, input, chats] = ['agent', 'messages', 'status', 'input', 'chats'].map($);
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

  const agentOption = (id) => [...agent.options].find((option) => option.value === id) || agent.options[0];

  function showAgent() {
    const option = agent.selectedOptions[0];
    $('name').textContent = option.textContent;
    $('summary').textContent = option.dataset.summary;
  }

  function remember(id) {
    chatId = id;
    try {
      if (id) sessionStorage.setItem(OPEN_CHAT, id);
      else sessionStorage.removeItem(OPEN_CHAT);
    } catch (_) { /* storage is blocked: the chat just won't reopen on refresh */ }
  }

  function showEmpty() {
    messages.replaceChildren(el('p', { className: 'maestro-hint' }, 'Ask a question to start.'));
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
    const node = el('article', { className: 'maestro-message maestro-message--assistant' },
      el('strong', {}, agentOption(agentId).textContent), body);
    const message = {
      node,
      setText(value) { body.replaceChildren(...window.maestroMarkdown(value)); },
      setSources(list) {
        if (!list || !list.length) return;
        node.append(el('div', { className: 'maestro-sources' }, 'Sources', el('ul', {},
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
        const remove = el('button', { type: 'button', onclick: () => deleteChat(chat) }, '✕');
        remove.setAttribute('aria-label', `Delete ${chat.title}`);
        const item = el('li', {},
          el('button', { type: 'button', title: chat.title, onclick: () => openChat(chat.id) }, chat.title), remove);
        item.dataset.id = chat.id;
        return item;
      }));
      if (!data.chats.length) chats.append(el('li', { className: 'maestro-hint' }, 'No chats yet.'));
      else markOpen();
    } catch (error) {
      chats.replaceChildren(el('li', { className: 'maestro-hint' }, "Couldn't load your chats."));
      if (error.status === 403) showAccess({ allowed: false, message: error.message });
    }
  }

  agent.addEventListener('change', showAgent);
  $('new').addEventListener('click', newChat);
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
