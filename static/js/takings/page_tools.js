/* What the takings and costs pages share: building elements, calling the API, and saying what happened. */
window.pageTools = function pageTools(page, message, address) {
  'use strict';

  const pad = (n) => String(n).padStart(2, '0');
  const now = new Date();
  const today = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;

  /* Text is always added as text, so names and file contents can't inject HTML. */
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

  /* Like replaceChildren, but leaves out anything that isn't there, which it would show as the word "false" */
  const fill = (node, ...children) => node.replaceChildren(...children.flat().filter(Boolean));

  async function api(path, method = 'GET', body) {
    const isForm = body instanceof FormData;
    let response;
    try {
      response = await fetch(`${address}${path}`, {
        method,
        credentials: 'same-origin',
        headers: {
          Accept: 'application/json',
          ...(method !== 'GET' ? { 'X-CSRFToken': page.dataset.csrfToken } : {}),
          ...(body && !isForm ? { 'Content-Type': 'application/json' } : {}),
        },
        body: isForm || !body ? body : JSON.stringify(body),
      });
    } catch (_) {
      throw new Error("Couldn't reach the server. Check your connection and try again.");
    }
    const answer = await response.json().catch(() => null);
    if (!response.ok || !answer) {
      const error = new Error((answer && answer.error) || 'Something went wrong. Try again.');
      error.status = response.status;
      throw error;
    }
    return answer;
  }

  function say(text, bad = false) {
    message.textContent = text;
    message.classList.toggle('takings-warning', bad);
  }

  /* For when the page can't be loaded at all */
  function sayNotLoaded(error, what) {
    if (error.status !== 401) {
      say(error.message, true);
      return;
    }
    say('');
    message.append(el('a', { href: page.dataset.loginUrl }, 'Sign in'), ` to see ${what}.`);
  }

  /* Runs one action at a time for a button, and shows what went wrong. */
  async function run(button, action) {
    if (button) button.disabled = true;
    try {
      await action();
    } catch (error) {
      say(error.message, true);
    } finally {
      if (button) button.disabled = false;
    }
  }

  const button = (text, action, className = 'page-button button-plain') =>
    el('button', { type: 'button', className, onclick: (event) => run(event.currentTarget, action) }, text);

  /* The rows of a spreadsheet that were left out, and why */
  const leftOut = (found) => found.skipped_count > 0 && el('details', null,
    el('summary', null, `${found.skipped_count} ${found.skipped_count === 1 ? 'row' : 'rows'} left out`),
    el('ul', { className: 'takings-quiet' }, found.skipped.map((row) => el('li', null, `Row ${row.row}: ${row.why}`)),
      found.skipped_count > found.skipped.length && el('li', null, `and ${found.skipped_count - found.skipped.length} more`)));

  return { today, el, fill, api, say, sayNotLoaded, run, button, leftOut };
};
