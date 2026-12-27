/*
 * Turns an agent's Markdown into page elements. Everything is added as text
 * nodes, so an answer can't inject HTML, and only http(s) links are clickable.
 */
(function () {
  'use strict';

  const INLINE = /`([^`\n]+)`|\*\*(.+?)\*\*|\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)|\*([^*\s](?:[^*\n]*[^*\s])?)\*|(https?:\/\/[^\s<>)\]]*[^\s<>)\].,;:!?*])/;
  const LIST = /^(\s*)([-*+]|\d{1,9}[.)])\s+(.*)$/;
  const TABLE_RULE = /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/;

  function make(tag, ...children) {
    const node = document.createElement(tag);
    node.append(...children);
    return node;
  }

  function link(url, label) {
    const node = make('a', label);
    node.href = url;
    node.target = '_blank';
    node.rel = 'noopener noreferrer';
    return node;
  }

  function inline(text) {
    const parts = [];
    let rest = text;
    let match;
    while ((match = INLINE.exec(rest))) {
      if (match.index) parts.push(rest.slice(0, match.index));
      const [whole, code, bold, label, url, italic, bareUrl] = match;
      if (code !== undefined) parts.push(make('code', code));
      else if (bold !== undefined) parts.push(make('strong', ...inline(bold)));
      else if (url !== undefined) parts.push(link(url, label));
      else if (italic !== undefined) parts.push(make('em', ...inline(italic)));
      else parts.push(link(bareUrl, bareUrl));
      rest = rest.slice(match.index + whole.length);
    }
    if (rest) parts.push(rest);
    return parts;
  }

  const cells = (row) => row.trim().replace(/^\|/, '').replace(/\|$/, '')
    .split(/(?<!\\)\|/).map((cell) => cell.trim().replace(/\\\|/g, '|'));

  function table(rows) {
    const align = cells(rows[1]).map((rule) => (
      /^:.*:$/.test(rule) ? 'is-center' : rule.endsWith(':') ? 'is-right' : ''));
    const row = (tag, line) => make('tr', ...cells(line).map((cell, i) => {
      const node = make(tag, ...inline(cell));
      if (align[i]) node.className = align[i];
      return node;
    }));
    const wrap = make('div', make('table',
      make('thead', row('th', rows[0])),
      make('tbody', ...rows.slice(2).map((line) => row('td', line)))));
    wrap.className = 'maestro-table';
    return wrap;
  }

  function list(lines) {
    const [, indent, marker] = LIST.exec(lines[0]);
    const ordered = /\d/.test(marker);
    const node = make(ordered ? 'ol' : 'ul');
    if (ordered) node.start = parseInt(marker, 10);
    let item = [];
    const add = () => { if (item.length) node.append(make('li', ...blocks(item, true))); };
    lines.forEach((line) => {
      const match = LIST.exec(line);
      if (match && match[1].length <= indent.length) {
        add();
        item = [match[3]];
      } else {
        item.push(line.replace(/^\s{1,4}/, ''));
      }
    });
    add();
    return node;
  }

  /* In a list item, the first paragraph is added without a <p> to keep lists tight. */
  function blocks(lines, tight) {
    const out = [];
    let i = 0;
    const startsBlock = (n) => /^\s*(```|#{1,6}\s|>|(-{3,}|\*{3,}|_{3,})\s*$)/.test(lines[n]) || LIST.test(lines[n])
      || (lines[n].includes('|') && n + 1 < lines.length && TABLE_RULE.test(lines[n + 1]) && lines[n + 1].includes('|'));

    while (i < lines.length) {
      const line = lines[i];
      const heading = /^\s*(#{1,6})\s+(.*?)\s*#*$/.exec(line);
      if (!line.trim()) {
        i += 1;
      } else if (/^\s*```/.test(line)) {
        const code = [];
        i += 1;
        while (i < lines.length && !/^\s*```/.test(lines[i])) code.push(lines[i++]);
        i += 1;
        out.push(make('pre', make('code', code.join('\n'))));
      } else if (heading) {
        out.push(make(`h${Math.min(heading[1].length + 2, 5)}`, ...inline(heading[2])));
        i += 1;
      } else if (/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) {
        out.push(make('hr'));
        i += 1;
      } else if (/^\s*>/.test(line)) {
        const quote = [];
        while (i < lines.length && /^\s*>/.test(lines[i])) quote.push(lines[i++].replace(/^\s*>\s?/, ''));
        out.push(make('blockquote', ...blocks(quote)));
      } else if (LIST.test(line)) {
        const indent = LIST.exec(line)[1].length;
        const ordered = /\d/.test(LIST.exec(line)[2]);
        const items = [];
        while (i < lines.length) {
          const next = LIST.exec(lines[i]);
          const sameList = next && (next[1].length > indent || /\d/.test(next[2]) === ordered);
          const continued = /^\s{2,}\S/.test(lines[i])
            || (!lines[i].trim() && i + 1 < lines.length && (/^\s{2,}\S/.test(lines[i + 1]) || LIST.test(lines[i + 1])));
          if (!sameList && !(continued && !next)) break;
          items.push(lines[i++]);
        }
        out.push(list(items));
      } else if (startsBlock(i)) {
        const rows = [];
        while (i < lines.length && lines[i].includes('|')) rows.push(lines[i++]);
        out.push(table(rows));
      } else {
        const text = [];
        do text.push(lines[i++].trim()); while (i < lines.length && lines[i].trim() && !startsBlock(i));
        const content = text.flatMap((part, n) => (n ? [make('br'), ...inline(part)] : inline(part)));
        if (tight && !out.length) out.push(...content);
        else out.push(make('p', ...content));
      }
    }
    return out;
  }

  window.maestroMarkdown = (text) => blocks(text.replace(/\r\n?/g, '\n').split('\n'));
}());
