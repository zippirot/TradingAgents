// Download PDF: one print document with a cover, the five views and the full
// report, always in the light theme, then the browser's own print dialog
// ("Save as PDF"). With ?print=1 the document is built on load without the
// dialog, so a headless browser can print it. No PDF library, no server work.
(function () {
  'use strict';

  const PRINT_TABS = ['run', 'sheet', 'note', 'record', 'full'];
  const TAB_TITLES = { run: 'Run monitor', sheet: 'Tear sheet', note: 'Research note', record: 'Audit record', full: 'Full report' };
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const REPORT_SCOPE = '.rc-report';
  // Removed from the saved report before it joins the print document.
  const DROP = 'script, noscript, template, iframe, frame, frameset, object, embed, applet, link, meta, base, style, ' +
    'form, input, button, textarea, select, foreignObject, animate, set, animateMotion, animateTransform, ' +
    '.actions, .to-top, .copy-source, .copy-buffer';

  const rc = () => window.RunConsole;
  let root = null;
  let savedTitle = null;
  let building = false;

  function h(tag, attrs, children) {
    const node = document.createElement(tag);
    for (const key in attrs || {}) {
      const value = attrs[key];
      if (value === null || value === undefined || value === false) continue;
      if (key === 'text') node.textContent = value;
      else node.setAttribute(key, value === true ? '' : value);
    }
    for (const child of children || []) if (child) node.appendChild(child);
    return node;
  }

  // A CSS string literal: the value can never end the string or the rule.
  function cssString(value) {
    return '"' + String(value || '').replace(/[\\"]/g, '\\$&').replace(/[\n\r\f]+/g, ' ') + '"';
  }

  // ---- figures: each drawing becomes one vector image ----------------------

  // var(--token) -> the literal color computed for the print document.
  function resolveVars(value, scope) {
    const computed = getComputedStyle(scope);
    return value.replace(/var\(\s*(--[\w-]+)\s*(?:,\s*([^)]*))?\)/g, (match, name, fallback) =>
      computed.getPropertyValue(name).trim() || (fallback || '').trim() || 'currentColor');
  }

  function figureImage(holder, scope) {
    const svg = holder.querySelector('svg');
    if (!svg) return;
    const copy = svg.cloneNode(true);
    copy.querySelectorAll('style').forEach((node) => node.remove());   // motion only; print is still
    for (const node of [copy, ...copy.querySelectorAll('*')]) {
      for (const attr of Array.from(node.attributes)) {
        if (attr.value.includes('var(')) node.setAttribute(attr.name, resolveVars(attr.value, scope));
      }
    }
    // Intrinsic size from the drawing's own box; the page decides the scale.
    copy.setAttribute('xmlns', SVG_NS);
    copy.setAttribute('style', 'font-variant-numeric: tabular-nums');
    const box = (copy.getAttribute('viewBox') || '').split(/[\s,]+/).map(Number);
    if (box.length === 4 && box.every(isFinite)) {
      copy.setAttribute('width', box[2]);
      copy.setAttribute('height', box[3]);
    }
    const img = document.createElement('img');
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(copy));
    img.alt = svg.getAttribute('aria-label') || '';
    const figure = document.createElement('figure');
    figure.className = 'rc-print-fig';
    figure.setAttribute('data-figure', holder.getAttribute('data-figure'));
    figure.appendChild(img);
    holder.replaceWith(figure);
  }

  // ---- screen-only controls become plain text ------------------------------

  // Grid rows with a header row (checks, findings, filings) become a real
  // table, so they split only between rows and the header repeats.
  function rowsToTable(head) {
    const kind = ['rc-row6', 'rc-row2'].find((c) => head.classList.contains(c));
    const rows = [];
    for (let n = head.nextElementSibling; n && n.classList.contains(kind) && !n.classList.contains('rc-head'); n = n.nextElementSibling) {
      rows.push(n);
    }
    const cellsOf = (row, tag) => Array.from(row.children).map((span) => {
      const cell = h(tag, { class: ((span.className || '') + ' rc-l rc-w').trim(), style: span.getAttribute('style') });
      while (span.firstChild) cell.appendChild(span.firstChild);
      return cell;
    });
    const table = h('table', { class: 'rc-t rc-print-rows rc-print-' + kind }, [
      h('thead', {}, [h('tr', {}, cellsOf(head, 'th'))]),
      h('tbody', {}, rows.map((row) => h('tr', {}, cellsOf(row, 'td'))))
    ]);
    // the panel holding it may now run across pages, between rows only
    const panel = head.closest('.rc-p');
    if (panel) panel.classList.add('rc-print-split');
    head.replaceWith(table);
    rows.forEach((row) => row.remove());
  }

  function prepare(scope) {
    scope.querySelectorAll('[data-figure]').forEach((holder) => figureImage(holder, scope));
    scope.querySelectorAll('button').forEach((button) => {
      button.replaceWith(h('span', { class: button.className || null, text: button.textContent }));
    });
    scope.querySelectorAll('details').forEach((details) => { details.open = true; });
    scope.querySelectorAll('.rc-row2.rc-head, .rc-row6.rc-head').forEach(rowsToTable);
  }

  // ---- the full report -----------------------------------------------------

  // Rewrite a stylesheet so every rule applies only inside the report block.
  // The report's dark scheme and the console's dark theme are dropped (print
  // is light); rules that could fetch (url) and @import, @page, @font-face go.
  function scopeSelector(selector) {
    const out = [];
    for (const part of selector.split(',')) {
      let s = part.trim();
      if (!s || /^body\.run-console\[data-theme="dark"\]/.test(s)) continue;
      s = s.replace(/^body\.run-console(\[data-theme="light"\])?/, ':root');
      const top = /^(:root|html|body)(?=$|[\s>+~.:#[])/.exec(s);
      out.push(top ? REPORT_SCOPE + s.slice(top[0].length) : REPORT_SCOPE + ' ' + s);
    }
    return out.join(', ');
  }

  function scopeRules(rules) {
    let css = '';
    for (const rule of Array.from(rules)) {
      if (rule instanceof CSSStyleRule) {
        const selector = scopeSelector(rule.selectorText);
        if (selector && !/url\(/i.test(rule.style.cssText)) css += selector + ' { ' + rule.style.cssText + ' }\n';
      } else if (rule instanceof CSSMediaRule) {
        if (/prefers-color-scheme:\s*dark/i.test(rule.conditionText)) continue;
        css += '@media ' + rule.conditionText + ' {\n' + scopeRules(rule.cssRules) + '}\n';
      }
    }
    return css;
  }

  function scopeCss(text) {
    try {
      const sheet = new CSSStyleSheet();
      sheet.replaceSync(text);
      return scopeRules(sheet.cssRules);
    } catch (err) {
      return '';
    }
  }

  // Browsers ignore tabs and newlines anywhere in a URL and leading control
  // characters, so a scheme is read only after every U+0000-U+0020 is removed.
  const URL_ATTR = /^(href|src|srcset|action|formaction|poster|background|cite|codebase|data|ping)$/;
  function unsafeAttribute(rawName, rawValue) {
    const name = String(rawName).toLowerCase();
    const bare = String(rawValue == null ? '' : rawValue).replace(/[\u0000- ]/g, '').toLowerCase();
    if (/^on/.test(name) || name === 'srcdoc' || name === 'action' || name === 'formaction') return true;
    if (name === 'style') return /url\(|expression\(/.test(bare);
    if (name === 'href' || name.endsWith(':href')) return /^(javascript|vbscript|data):/.test(bare);
    if (URL_ATTR.test(name)) return /^(javascript|vbscript|data|https?):|^[\\/]{2}/.test(bare);
    return false;
  }

  // Scripts, event handlers and anything that could run or fetch are removed
  // while the page is still an inert parsed document.
  function clean(page) {
    page.querySelectorAll(DROP).forEach((node) => node.remove());
    for (const node of [page, ...page.querySelectorAll('*')]) {
      for (const attr of Array.from(node.attributes)) {
        if (unsafeAttribute(attr.name, attr.value)) node.removeAttribute(attr.name);
      }
    }
  }

  async function loadReport() {
    try {
      const [page, theme] = await Promise.all([
        fetch('/report/complete_report.html', { cache: 'no-store' }),
        fetch('/static/report-theme.css', { cache: 'no-store' }).then((r) => (r.ok ? r.text() : '')).catch(() => '')
      ]);
      if (!page.ok || !/text\/html/i.test(page.headers.get('content-type') || '')) return null;
      const doc = new DOMParser().parseFromString(await page.text(), 'text/html');
      const body = doc.querySelector('.page');
      if (!body) return null;
      const css = Array.from(doc.querySelectorAll('style')).map((s) => s.textContent).join('\n');
      clean(body);
      return { page: body, css: scopeCss(css) + scopeCss(theme) };
    } catch (err) {
      return null;
    }
  }

  function fullReport(section, report) {
    if (!report) {
      section.appendChild(h('div', { class: 'rc-unavailable' }, [
        h('div', { class: 'rc-strong', text: 'Unavailable for this run' }),
        h('div', { class: 'rc-muted', text: 'The saved full report page could not be opened.' })
      ]));
      return;
    }
    const page = document.importNode(report.page, true);
    // Keep the report's own jump targets unless the console already uses the id.
    for (const node of [page, ...page.querySelectorAll('[id]')]) {
      if (node.id && document.getElementById(node.id)) node.removeAttribute('id');
    }
    section.appendChild(h('div', { class: 'rc-report' }, [page]));
  }

  // Report tables measured at the portrait page width. A table taller than a
  // page may split between rows. In a table still wider than the page, the
  // columns with the longest unbroken tokens (hashes) may break anywhere, one
  // column at a time until it fits, so the browser never shrinks every page.
  const LONG_TABLE_PX = 230 * 96 / 25.4;   // 230 mm
  function fitTable(table, room) {
    const rows = Array.from(table.rows);
    const longest = {};
    rows.forEach((row) => Array.from(row.cells).forEach((cell, i) => {
      const token = Math.max(0, ...cell.textContent.split(/\s+/).map((w) => w.length));
      longest[i] = Math.max(longest[i] || 0, token);
    }));
    const order = Object.keys(longest).map(Number).sort((a, b) => longest[b] - longest[a]);
    for (const column of order) {
      if (table.offsetWidth <= room + 1) break;
      rows.forEach((row) => { if (row.cells[column]) row.cells[column].classList.add('rc-print-anywhere'); });
    }
  }

  function measureReport(scope) {
    scope.classList.add('rc-print-measure');
    for (const table of scope.querySelectorAll('.rc-report table')) {
      const room = table.parentElement ? table.parentElement.clientWidth : 0;
      if (room && table.offsetWidth > room + 1) fitTable(table, room);
      if (table.offsetHeight > LONG_TABLE_PX) table.classList.add('rc-print-long');
    }
    scope.classList.remove('rc-print-measure');
  }

  // ---- cover and running footer --------------------------------------------

  function cover(info) {
    const rows = [['Horizon', info.horizon], ['Trader action, provisional', info.trader],
      ['Decision ID', info.decision], ['Published', info.published]].filter((r) => r[1]);
    return h('section', { class: 'rc-print-cover', 'aria-label': 'Cover' }, [
      h('p', { class: 'rc-print-product', text: info.product }),
      h('h1', { text: [info.ticker, info.company].filter(Boolean).join(' ') || 'Run report' }),
      h('p', { class: 'rc-muted', text: info.date ? 'Analysis date ' + info.date : '' }),
      info.rating ? h('div', { class: 'rc-print-rating' + (info.review ? ' rc-rating-review' : ''), text: info.rating }) : null,
      info.definition ? h('p', { class: 'rc-print-def', text: info.definition }) : null,
      rows.length ? h('div', { class: 'rc-print-facts' }, rows.map(([k, v]) =>
        h('div', { class: 'rc-kv' }, [h('span', { text: k }), h('span', { text: v })]))) : null,
      h('h2', { text: 'Contents' }),
      h('ol', { class: 'rc-print-contents' }, PRINT_TABS.map((tab) => h('li', { text: TAB_TITLES[tab] }))),
      h('p', { class: 'rc-muted rc-small', text: 'Printed from the run console. Model-written text is unvalidated; the trader action is provisional, not the final rating.' })
    ]);
  }

  function pageStyle(info) {
    const label = [info.ticker, info.date, info.product].filter(Boolean).join('  ·  ');
    const box = 'font: 8pt "IBM Plex Sans", "Helvetica Neue", Arial, sans-serif; color: #55647A;';
    return h('style', { id: 'rc-print-page', text:
      '@page { @bottom-left { content: ' + cssString(label) + '; ' + box + ' } ' +
      '@bottom-right { content: "Page " counter(page) " of " counter(pages); ' + box + ' } }' });
  }

  // ---- build and tear down -------------------------------------------------

  function teardown() {
    for (const id of ['rc-print', 'rc-print-page', 'rc-print-report-css']) {
      const node = document.getElementById(id);
      if (node) node.remove();
    }
    root = null;
    document.documentElement.classList.remove('rc-printing');
    if (savedTitle !== null) { document.title = savedTitle; savedTitle = null; }
    if (rc()) rc().setPrinting(false);
  }

  async function buildPrintDocument(options) {
    const console_ = rc();
    if (!console_ || !console_.printReady() || building) return;
    building = true;
    const button = document.getElementById('download-pdf');
    if (button) button.disabled = true;
    try {
      const report = await loadReport();
      teardown();
      const info = console_.printInfo();
      root = h('div', { id: 'rc-print', class: 'rc-print' });
      root.setAttribute('data-theme', 'light');
      root.appendChild(cover(info));
      for (const tab of PRINT_TABS) {
        const section = console_.renderTab(tab, 'light');
        if (tab === 'run' || tab === 'sheet') section.classList.add('rc-print-wide');   // landscape pages
        if (tab === 'full') fullReport(section, report);
        root.appendChild(section);
      }
      document.body.appendChild(root);
      prepare(root);
      if (report) {
        // Before print.css, so the print page rules win over the report's own.
        const style = h('style', { id: 'rc-print-report-css', text: report.css });
        document.head.insertBefore(style, document.querySelector('link[href="/static/print.css"]'));
        measureReport(root);
      }
      document.head.appendChild(pageStyle(info));
      document.documentElement.classList.add('rc-printing');
      savedTitle = document.title;
      console_.setPrinting(true);
      document.title = [info.ticker, info.date, info.product, 'report'].filter(Boolean).join(' ');
      await Promise.all(Array.from(root.querySelectorAll('img')).map((img) => img.decode().catch(() => {})));
      if (!options || options.dialog !== false) {
        window.addEventListener('afterprint', teardown, { once: true });
        window.print();
      }
    } catch (err) {
      teardown();   // leave the console as it was: no print document, title restored
      throw err;
    } finally {
      building = false;
      if (button) button.disabled = !console_.printReady();
    }
  }

  function start() {
    const button = document.getElementById('download-pdf');
    if (button) button.addEventListener('click', () => { buildPrintDocument(); });
    let wanted = null;
    try { wanted = new URLSearchParams(location.search).get('print'); } catch (err) { wanted = null; }
    if (wanted !== '1') return;
    // Build once the run is finished and its report data has loaded.
    document.documentElement.classList.add('rc-print-preview');
    let tries = 0;
    const wait = () => {
      if (rc() && rc().printReady()) buildPrintDocument({ dialog: false });
      else if (++tries < 150) setTimeout(wait, 200);
    };
    wait();
  }

  window.RunConsolePrint = { buildPrintDocument, teardown, clean, unsafeAttribute };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
