// Run console front end: applies /events to a run state, draws the Run monitor
// and, once the report is saved, the Tear sheet, Research note, Full report and Audit record.
(function () {
  'use strict';

  const STAGES = window.CONSOLE_STAGES || [];
  const FEEDS = window.CONSOLE_FEEDS || [];
  const REPORTS = window.CONSOLE_REPORTS || [];
  const F = window.FIGURES;
  const BY_ID = {};
  STAGES.forEach((s) => { BY_ID[s.id] = s; });
  const TERMINAL = ['complete', 'failed', 'review'];
  const TIER = { quick: 'Quick', deep: 'Deep', audit: 'Audit', none: 'None' };
  const STATE_TEXT = { running: 'Running', between: 'Between turns', queued: 'Queued', failed: 'Failed', resumed: 'Resumed' };
  const TYPE_COLOR = { System: 'var(--muted)', Tool: 'var(--accent)', Error: 'var(--run)', Agent: 'var(--ink)', Report: 'var(--ok)', Round: 'var(--run)', Data: 'var(--muted)', User: 'var(--muted)', Control: 'var(--muted)' };
  const LOOPS = { research: ['bul', 'ber'], risk: ['agg', 'con', 'neu'] };
  const VENDORS = { yfinance: 'Yahoo Finance', sec_edgar: 'SEC EDGAR', fred: 'FRED', polymarket: 'Polymarket', alpha_vantage: 'Alpha Vantage', finnhub: 'Finnhub' };
  const PROVIDERS = { openrouter: 'OpenRouter', openai: 'OpenAI', anthropic: 'Anthropic', google: 'Google', ollama: 'Ollama', xai: 'xAI', deepseek: 'DeepSeek', bedrock: 'Amazon Bedrock' };
  const LOG_SHOWN = 400;
  const DASH = '—';

  const $ = (id) => document.getElementById(id);

  function freshState() {
    return {
      included: STAGES.map((s) => s.id), stages: {}, rounds: {}, log: [], feeds: {},
      stats: null, run: null, reports: new Set(), lastId: 0, lastT: 0, recvAt: 0,
      latestAgent: null, stageText: {}, current: null, picked: null, data: null, product: null, info: {}, live: {},
      connection: 'connecting'
    };
  }
  let state = freshState();

  // ---- formatting ----------------------------------------------------------

  const mss = (seconds) => F.mss(seconds);
  function clock(seconds) {
    const s = Math.max(0, Math.floor(seconds));
    const p = (n) => String(n).padStart(2, '0');
    return s >= 3600 ? Math.floor(s / 3600) + ':' + p(Math.floor(s / 60) % 60) + ':' + p(s % 60)
      : Math.floor(s / 60) + ':' + p(s % 60);
  }
  const num = (v) => (typeof v === 'number' && isFinite(v) ? v : null);
  const fixed = (v, d) => (num(v) === null ? DASH : v.toFixed(d));
  function signedPct(v, d) {
    if (num(v) === null) return DASH;
    const text = Math.abs(v).toFixed(d) + '%';
    return v > 0 ? '+' + text : v < 0 ? '−' + text : text;
  }
  function volume(v) {
    if (num(v) === null) return DASH;
    if (v >= 1e9) return (v / 1e9).toFixed(2) + 'B';
    if (v >= 1e6) return (v / 1e6).toFixed(2) + 'M';
    if (v >= 1e3) return (v / 1e3).toFixed(1) + 'K';
    return String(Math.round(v));
  }
  function kilo(v, digits) {
    if (num(v) === null) return DASH;
    if (v < 1000) return String(v);
    return (v / 1000).toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits }) + 'k';
  }
  const plural = (n, word) => n + ' ' + word + (n === 1 ? '' : 's');
  const cap = (text) => (text ? String(text).charAt(0).toUpperCase() + String(text).slice(1) : '');
  function titleCase(text) {
    return String(text || '').toLowerCase().replace(/(^|[\s-])\w/g, (m) => m.toUpperCase());
  }
  function clip(text, max) {
    const value = String(text == null ? '' : text);
    return value.length > max ? value.slice(0, max - 1) + '…' : value;
  }
  function args(value) {
    if (!value || typeof value !== 'object') return value == null ? '' : String(value);
    return Object.keys(value).map((k) => k + '=' + (typeof value[k] === 'object' ? JSON.stringify(value[k]) : value[k])).join(', ');
  }

  function h(tag, attrs, children) {
    const node = document.createElement(tag);
    for (const key in attrs || {}) {
      const value = attrs[key];
      if (value === null || value === undefined || value === false) continue;
      if (key === 'text') node.textContent = value;
      else if (key === 'style') node.setAttribute('style', value);
      else node.setAttribute(key, value === true ? '' : value);
    }
    for (const child of children || []) if (child) node.appendChild(child);
    return node;
  }

  // ---- events --------------------------------------------------------------

  function stageOf(id) {
    if (!state.stages[id]) state.stages[id] = { status: 'queued', seconds: 0, segments: [], open: null };
    return state.stages[id];
  }

  function addLog(t, type, text) {
    state.log.push({ t, type, text });
  }

  function applyEvent(e) {
    if (!e || typeof e !== 'object' || typeof e.id !== 'number' || e.id <= state.lastId) return;
    state.lastId = e.id;
    const t = Number(e.t) || 0;
    state.lastT = Math.max(state.lastT, t);
    state.recvAt = performance.now();
    const d = e.data || {};
    switch (e.kind) {
      case 'run':
        if (d.status === 'running') {
          if (Array.isArray(d.stages)) state.included = d.stages.filter((id) => BY_ID[id]);
          state.info = d;  // ticker, analysis date, start time and settings, when the run sent them
          addLog(t, 'System', 'Run started');
        } else if (d.status === 'complete') {
          addLog(t, 'System', d.decision_id ? 'Run complete. Published decision ' + d.decision_id : 'Run complete');
        } else if (d.status === 'review') {
          addLog(t, 'System', 'Rating is REVIEW: no actionable rating was established');
        } else if (d.status === 'failed') {
          addLog(t, 'System', 'Run failed' + (d.error ? ': ' + d.error : ''));
        }
        state.run = Object.assign({}, state.run, d);
        if (TERMINAL.includes(d.status)) loadData(d.status === 'failed' ? 1 : 10);
        break;
      case 'stage': {
        if (!BY_ID[d.stage]) break;
        const st = stageOf(d.stage);
        st.status = d.status;
        if (typeof d.seconds === 'number') st.seconds = d.seconds;
        if (d.status === 'running') {
          st.open = t;
          state.current = d.stage;
        } else {
          st.open = null;
        }
        break;
      }
      case 'segment':
        if (BY_ID[d.stage]) stageOf(d.stage).segments.push([Number(d.start) || 0, Number(d.end) || 0]);
        break;
      case 'round': {
        // Fires after every turn; log only when the round number moves.
        const before = state.rounds[d.debate];
        state.rounds[d.debate] = { round: d.round, of: d.of };
        if (!before || before.round !== d.round) {
          addLog(t, 'Round', (d.debate === 'risk' ? 'Risk debate' : 'Research debate') + ', round ' + d.round + ' of ' + d.of);
        }
        break;
      }
      case 'message':
        if (d.type === 'Agent') state.latestAgent = d.text;
        addLog(t, d.type || 'System', clip(d.text, d.type === 'Agent' ? 900 : 320));
        break;
      case 'tool': {
        const feed = state.feeds[d.feed] || (state.feeds[d.feed] = { calls: 0, errors: 0 });
        feed.calls += 1;
        addLog(t, 'Tool', clip(d.name + '(' + args(d.args) + ')', 320));
        break;
      }
      case 'tool_error': {
        const feed = state.feeds[d.feed] || (state.feeds[d.feed] = { calls: 0, errors: 0 });
        feed.errors += 1;
        addLog(t, 'Error', (d.name || 'A tool') + ' returned an error');
        break;
      }
      case 'report': {
        // Older saved runs carry only the section name; find its stage from it.
        const spec = BY_ID[d.stage] || STAGES.find((s) => s.section === d.section);
        const again = state.reports.has(d.section);
        state.reports.add(d.section);
        if (spec && typeof d.text === 'string') state.stageText[spec.id] = { text: d.text, truncated: !!d.truncated };
        addLog(t, 'Report', (again ? 'New turn from ' : 'Filed: ') + (spec ? spec.label : d.section));
        break;
      }
      case 'stats':
        state.stats = d;
        break;
      case 'market':
        state.live.market = d;   // close, change, range, volume and averages; missing values null
        break;
      case 'band':
        Object.assign(state.live, d);   // one of evidence, audit or rating
        break;
      default:
        break;
    }
    schedule();
  }

  // ---- derived values ------------------------------------------------------

  const statusOf = (id) => (state.stages[id] ? state.stages[id].status : 'queued');
  const isRunning = () => state.run && state.run.status === 'running';
  const finishedStatus = (st) => st === 'done' || st === 'resumed';
  const block = (value) => (value && value.status === 'available' ? value : null);

  function elapsed() {
    let t = state.lastT;
    if (isRunning() && state.recvAt) t += (performance.now() - state.recvAt) / 1000;
    return t;
  }

  function selectedId() {
    if (state.picked && state.included.includes(state.picked)) return state.picked;
    if (state.current && statusOf(state.current) === 'running') return state.current;
    const running = state.included.filter((id) => statusOf(id) === 'running');
    if (running.length) return running[running.length - 1];
    const done = state.included.filter((id) => statusOf(id) !== 'queued');
    return done.length ? done[done.length - 1] : state.included[0];
  }

  // Band values: the saved report data wins; during a run, the live band events.
  function evidenceBlock(header) {
    if (header && header.evidence && header.evidence.status) return header.evidence;
    return state.live.evidence || null;
  }

  function evidenceCounts(header) {
    const found = evidenceBlock(header);
    const counts = found && found.counts;
    if (!counts || typeof counts !== 'object') return null;
    return { pass: counts.pass || 0, fail: counts.fail || 0, na: counts.unavailable || 0 };
  }

  function auditBlock(header) {
    const audit = header && header.audit;
    if (audit && audit.status) {
      const types = audit.counts_by_type;
      const findings = types && typeof types === 'object'
        ? Object.values(types).reduce((sum, n) => sum + (Number(n) || 0), 0) : null;
      return { status: audit.status, findings };
    }
    return state.live.audit || null;
  }

  function auditFindings(header) {
    const found = auditBlock(header);
    return found && typeof found.findings === 'number' ? found.findings : null;
  }

  const ratingOf = (verdict) => (verdict && verdict.rating) || state.live.rating || null;

  function marketOf(header) {
    const saved = header ? block(header.market) : null;
    return saved || state.live.market || null;
  }

  function roundsDone(id) {
    for (const debate in LOOPS) {
      if (LOOPS[debate].includes(id) && state.rounds[debate]) return state.rounds[debate].round;
    }
    return null;
  }

  // Short result for the ledger.
  function result(id) {
    const st = statusOf(id);
    if (st === 'failed') return 'Failed';
    if (st === 'resumed') return 'From earlier run';
    if (st !== 'done') return '';
    const data = state.data || {};
    const header = block(data.header);
    const verdict = block(data.verdict);
    const rounds = roundsDone(id);
    if (rounds !== null) return plural(rounds, 'round');
    if (id === 'pm' && ratingOf(verdict)) return ratingText(ratingOf(verdict));
    if (id === 'trd' && verdict && verdict.trader_action) return cap(verdict.trader_action) + ', provisional';
    if (id === 'evd' && evidenceCounts(header)) {
      const c = evidenceCounts(header);
      return c.pass + ' pass' + (c.fail ? ', ' + c.fail + ' fail' : '') + (c.na ? ', ' + c.na + ' n/a' : '');
    }
    if (id === 'aud' && auditFindings(header) !== null) return plural(auditFindings(header), 'finding');
    if (id === 'rep') return state.run && state.run.decision_id ? 'Published' : '';
    const section = BY_ID[id].section;
    return section && state.reports.has(section) ? 'Filed' : '';
  }

  // ---- rendering -----------------------------------------------------------

  // Batch bursts of events into one redraw. A timer, not requestAnimationFrame,
  // so a page in a background tab is current when it is shown again.
  let pending = 0;
  function schedule() {
    if (!pending) pending = setTimeout(() => { pending = 0; render(); }, 50);
  }

  // renderTab sets an override while it draws a tab for print (always light).
  let themeOverride = null;
  const theme = () => themeOverride || document.documentElement.getAttribute('data-theme') || 'dark';
  let printing = false;   // the print document is up: keep its document title

  function renderHeader() {
    const header = block((state.data || {}).header);
    const product = (header && header.product) || state.product;
    if (product) $('product').textContent = product;
    // The saved report data wins; during a run, the run's own start event.
    const info = state.info;
    const ticker = (header && header.ticker) || info.ticker;
    const name = (header && header.company) || info.company;
    $('ticker').textContent = ticker || DASH;
    $('company').textContent = name && name !== ticker ? name : '';
    $('as-of').textContent = 'As of ' + ((header && header.as_of) || info.analysis_date || DASH);
    if (!printing) document.title = (ticker ? ticker + ' ' : '') + 'Run console';
  }

  function cells(target, items, cls, valueCls) {
    target.replaceChildren(...items.map((item) => h('div', { class: cls }, [
      h('div', { class: 'rc-label', text: item.label }),
      h('div', { class: valueCls, text: item.value, style: item.color ? 'color: ' + item.color : null })
    ])));
  }

  // Run totals and the instrument band, as [label, value, color] items.
  function bandItems() {
    const stats = state.stats || {};
    const included = state.included;
    const done = included.filter((id) => finishedStatus(statusOf(id))).length;
    // The decision reports the CLI counts, for the stages in this run.
    const withReport = REPORTS.filter((section) => STAGES.some((s) => s.section === section && included.includes(s.id)));
    const filed = withReport.filter((section) => state.reports.has(section)).length;
    const metrics = block(((state.data || {}).audit_record || {}).metrics);
    // After the run, prefer the saved run metrics; live, the running totals.
    const calls = metrics && num(metrics.model_calls) !== null ? metrics.model_calls : stats.llm_calls;
    const tokensIn = metrics && num(metrics.input_tokens) !== null ? metrics.input_tokens : stats.tokens_in;
    const tokensOut = metrics && num(metrics.output_tokens) !== null ? metrics.output_tokens : stats.tokens_out;
    const kpis = [
      { label: 'Elapsed', value: state.lastId ? clock(elapsed()) : DASH },
      { label: 'Stages', value: done + ' / ' + included.length },
      { label: 'Reports', value: filed + ' / ' + withReport.length },
      { label: 'Model calls', value: num(calls) === null ? DASH : String(calls) },
      { label: 'Tool calls', value: num(stats.tool_calls) === null ? DASH : String(stats.tool_calls) },
      { label: 'Tokens in', value: kilo(tokensIn, 0) },
      { label: 'Tokens out', value: kilo(tokensOut, 1) }
    ];

    const header = block((state.data || {}).header);
    const verdict = block((state.data || {}).verdict);
    const market = marketOf(header);
    const waiting = !state.data && !(state.run && TERMINAL.includes(state.run.status));
    const pendingOr = (value) => (value !== null && value !== undefined ? value : waiting ? 'Pending' : DASH);
    const ev = evidenceCounts(header);
    const evStatus = (evidenceBlock(header) || {}).status;
    const findings = auditFindings(header);
    const auditStatus = (auditBlock(header) || {}).status;
    const none = waiting ? 'Pending' : DASH;   // until the market event or the saved data
    const dim = market ? null : 'var(--muted)';
    const ohl = market ? [market.open, market.high, market.low].map((v) => fixed(v, 2)).join(' / ') : none;
    const rating = ratingOf(verdict) ? ratingText(ratingOf(verdict)) : null;
    const band = [
      { label: 'Completed close', value: market ? fixed(market.close, 2) : none, color: dim },
      { label: 'Session change', value: market ? signedPct(market.change_pct, 2) : none, color: dim },
      { label: 'Open / high / low', value: ohl, color: dim },
      { label: 'Volume', value: market ? volume(market.volume) : none, color: dim },
      { label: 'vs 50-day', value: market ? signedPct(market.vs_sma50_pct, 1) : none, color: dim },
      { label: 'vs 200-day', value: market ? signedPct(market.vs_sma200_pct, 1) : none, color: dim },
      { label: 'Evidence', value: pendingOr(evStatus ? cap(evStatus) + (ev ? ', ' + ev.pass + ' / ' + ev.fail + ' / ' + ev.na : '') : null),
        color: evStatus ? null : 'var(--muted)' },
      { label: 'Audit', value: pendingOr(findings !== null ? plural(findings, 'finding') : auditStatus ? cap(auditStatus) : null),
        color: findings !== null || auditStatus ? null : 'var(--muted)' },
      { label: 'Rating', value: pendingOr(rating), color: rating ? 'var(--accent)' : 'var(--muted)' }
    ];
    return { kpis, band };
  }

  function renderBands() {
    const { kpis, band } = bandItems();
    cells($('kpis'), kpis, '', 'rc-kpi-value');
    cells($('band'), band, '', 'rc-band-value');
  }

  function mapData() {
    const selected = selectedId();
    return {
      selected,
      interactive: true,
      rounds: state.rounds,
      stages: STAGES.map((s) => ({
        id: s.id, label: s.label, short: s.short, group: s.group,
        status: state.included.includes(s.id) ? statusOf(s.id) : 'excluded',
        seconds: state.stages[s.id] ? state.stages[s.id].seconds : 0
      }))
    };
  }

  function replaceKeepingFocus(container, node, attr) {
    const active = document.activeElement;
    const holder = active && container.contains(active) && active.closest ? active.closest('[' + attr + ']') : null;
    const value = holder ? holder.getAttribute(attr) : null;
    container.replaceChildren(node);
    if (value) {
      const again = container.querySelector('[' + attr + '="' + value + '"]');
      if (again) again.focus();
    }
  }

  function renderMap() {
    const svg = F['process-map'](mapData(), theme());
    replaceKeepingFocus($('map'), svg, 'data-stage');
  }

  function renderSelected() {
    const id = selectedId();
    const spec = BY_ID[id];
    const st = statusOf(id);
    const s = state.stages[id] || { seconds: 0, segments: [] };
    const data = state.data || {};
    const verdict = block(data.verdict);
    const header = block(data.header);
    const anchor = (data.anchors || {})[id];
    let head;
    let body = '';
    let note = '';
    if (st === 'done') {
      const turns = s.segments.length;
      const detail = (spec.tier !== 'none' ? TIER[spec.tier] + ' model. ' : '') + 'Time ' + mss(s.seconds) +
        (turns > 1 ? ' over ' + turns + ' turns' : '') + '.';
      if (id === 'pm' && ratingOf(verdict)) {
        head = ratingText(ratingOf(verdict));
        body = (verdict && verdict.definition) || '';
        note = verdict && verdict.horizon ? 'Horizon ' + verdict.horizon + '. ' + detail : detail;
      } else if (id === 'trd' && verdict && verdict.trader_action) {
        head = 'Provisional action: ' + verdict.trader_action;
        body = (verdict.trader_reading ? verdict.trader_reading + '. ' : '') + 'Not the final rating.';
        note = detail;
      } else if (id === 'evd' && evidenceBlock(header)) {
        const c = evidenceCounts(header);
        head = cap(evidenceBlock(header).status) + (c ? ': ' + c.pass + ' passed, ' + c.fail + ' failed, ' + c.na + ' unavailable' : '');
        body = 'Determines which figures are usable. Missing values are not zero.';
        note = detail;
      } else if (id === 'aud' && auditFindings(header) !== null) {
        head = cap(auditBlock(header).status || 'Audit finished');
        body = plural(auditFindings(header), 'finding') + '. Findings are advisory input for the portfolio manager.';
        note = detail;
      } else if (id === 'rep') {
        head = state.run && state.run.decision_id ? 'Report published' : 'Report written';
        body = state.run && state.run.decision_id ? 'Decision ' + state.run.decision_id + '.' : '';
        note = detail;
      } else {
        const r = result(id);
        head = r && r !== 'Filed' ? r : spec.section && state.reports.has(spec.section) ? 'Report section filed' : 'Finished';
        note = detail;
      }
    } else if (st === 'queued') {
      head = 'No output yet';
      body = 'This stage has not started. Earlier stages must finish first.';
    } else if (st === 'failed') {
      head = 'This stage failed';
      body = state.run && state.run.error ? 'The run stopped with ' + state.run.error + '.' : 'See the messages for details.';
    } else if (st === 'resumed') {
      head = 'Completed in an earlier attempt';
      body = 'This run resumed from a saved checkpoint, so the stage did not run again.';
    } else {
      head = st === 'between' ? 'Waiting for the other side’s turn' : 'Working';
      body = 'Written turns appear whole, when each is finished.';
      if (state.latestAgent && !state.stageText[id]) {
        body = clip(state.latestAgent, 420);
        note = 'Latest model text in the run, unvalidated. Written turns appear whole, when each is finished.';
      }
    }
    $('sel-name').textContent = spec.label;
    $('sel-status').textContent = st === 'done' ? 'Finished (' + mss(s.seconds) + ')' : STATE_TEXT[st] || '';
    $('sel-head').textContent = head;
    $('sel-body').textContent = body;
    $('sel-note').textContent = note;
    renderStageText(id, st);
    const read = $('sel-read');
    read.hidden = !(anchor && finishedStatus(st));
    read.dataset.anchor = anchor || '';
  }

  // The selected stage's own text as streamed: its report section, or for a
  // debate side its latest turn. Rewritten only when it changes, so a reader's
  // scroll position holds while the run goes on.
  function renderStageText(id, st) {
    const box = $('sel-text');
    const entry = st !== 'queued' ? state.stageText[id] : null;
    const isTurn = Object.values(LOOPS).some((m) => m.includes(id));
    const value = entry ? entry.text + (entry.truncated ? '\n\n(truncated; full text in the Full report)' : '') : '';
    $('sel-text-wrap').hidden = !entry;
    $('sel-text-label').textContent = entry ? (isTurn ? 'Latest turn' : 'Report section') + ', model text, unvalidated' : '';
    if (box.dataset.stage !== id) box.scrollTop = 0;
    if (box.dataset.stage !== id || box.textContent !== value) {
      box.textContent = value;
      box.dataset.stage = id;
    }
  }

  function renderBanner() {
    const banner = $('fail-banner');
    const failed = state.run && state.run.status === 'failed';
    banner.hidden = !failed;
    if (failed) {
      banner.textContent = 'The run failed' + (state.run.error ? ' with ' + state.run.error : '') +
        '. The terminal that started it has the details.';
    }
  }

  function renderFeeds() {
    const rows = FEEDS.filter((name) => name !== 'Other' || state.feeds[name]).map((name) => {
      const f = state.feeds[name] || { calls: 0, errors: 0 };
      const status = f.errors ? f.errors + ' failed' : f.calls ? 'OK' : DASH;
      const color = f.errors ? 'var(--run)' : f.calls ? 'var(--ok)' : 'var(--muted)';
      return h('div', { class: 'rc-feed-row' }, [
        h('span', { text: name }),
        h('span', { class: 'rc-muted', text: f.calls ? plural(f.calls, 'call') : 'No calls' }),
        h('span', { class: 'rc-right', style: 'color: ' + color, text: status })
      ]);
    });
    $('feeds').replaceChildren(...rows);
  }

  function timelineData() {
    const now = elapsed();
    return {
      now, header: 22, rowHeight: 20,
      rows: state.included.map((id) => {
        const s = state.stages[id] || { segments: [], open: null };
        return { id, segments: s.segments, open: s.status === 'running' ? s.open : null };
      })
    };
  }

  function renderTimeline() {
    const ledger = $('ledger');
    const old = ledger.querySelector('.rc-ledger-svg');
    const svg = F['stage-timeline'](timelineData(), theme());
    svg.setAttribute('class', 'rc-ledger-svg');
    svg.setAttribute('aria-hidden', 'true');
    if (old) old.replaceWith(svg); else ledger.appendChild(svg);
  }

  function renderLedger() {
    const selected = selectedId();
    const head = h('div', { class: 'rc-ledger-row rc-ledger-head' }, [
      h('span', { class: 'rc-strong', text: 'Stage ledger' }), h('span', { text: 'Model' }),
      h('span', { text: 'Result' }), h('span'), h('span', { class: 'rc-right', text: 'Time' })
    ]);
    const rows = state.included.map((id) => {
      const spec = BY_ID[id];
      const s = state.stages[id] || { status: 'queued', seconds: 0 };
      const st = s.status;
      const time = st === 'done' ? '✓ (' + mss(s.seconds) + ')' : STATE_TEXT[st] || '';
      return h('button', {
        type: 'button', class: 'rc-ledger-row', 'data-pick': id,
        'aria-pressed': id === selected ? 'true' : 'false'
      }, [
        h('span', { text: spec.label, style: st === 'queued' ? 'color: var(--muted)' : null }),
        h('span', { class: 'rc-muted', text: TIER[spec.tier] }),
        h('span', { class: 'rc-muted', text: result(id) }),
        h('span'),
        h('span', { class: 'rc-right', text: time, style: 'color: ' + (st === 'running' ? 'var(--run)' : st === 'done' ? 'var(--ink)' : 'var(--muted)') })
      ]);
    });
    const frag = h('div', {}, [head, ...rows]);
    const active = document.activeElement;
    const focused = active && $('ledger').contains(active) ? active.getAttribute('data-pick') : null;
    $('ledger').replaceChildren(...frag.childNodes);
    if (focused) {
      const again = $('ledger').querySelector('[data-pick="' + focused + '"]');
      if (again) again.focus();
    }
    renderTimeline();
  }

  // Wall-clock time of event time 0, when the run sent it.
  function startMs() {
    const ms = state.info.started_at ? Date.parse(state.info.started_at) : NaN;
    return isFinite(ms) ? ms : null;
  }

  // HH:MM:SS from the run's start time; time since start without it.
  function logTime(t) {
    const start = startMs();
    if (start === null) return clock(t);
    const at = new Date(start + t * 1000);
    const p = (n) => String(n).padStart(2, '0');
    return p(at.getHours()) + ':' + p(at.getMinutes()) + ':' + p(at.getSeconds());
  }

  function renderLog() {
    const entries = state.log.slice(-LOG_SHOWN).reverse();
    $('log').replaceChildren(...entries.map((l) => h('div', {}, [
      h('span', { class: 'rc-muted', text: logTime(l.t) }),
      h('span', { style: 'color: ' + (TYPE_COLOR[l.type] || 'var(--muted)'), text: l.type }),
      h('span', { text: l.text })
    ])));
    const shown = state.log.length > LOG_SHOWN ? ', newest ' + LOG_SHOWN + ' shown' : '';
    $('log-count').textContent = 'Newest first, ' + state.log.length + (state.log.length === 1 ? ' entry' : ' entries') +
      shown + (startMs() === null ? '. Times since start' : '') + '. Model text unvalidated.';
  }

  function renderFooter() {
    const run = state.run;
    let text;
    let color = 'var(--muted)';
    if (run && run.status === 'complete') { text = 'Complete'; color = 'var(--ok)'; }
    else if (run && run.status === 'review') { text = 'Complete, rating REVIEW'; color = 'var(--run)'; }
    else if (run && run.status === 'failed') { text = 'Failed' + (run.error ? ' (' + run.error + ')' : ''); color = 'var(--run)'; }
    else if (state.connection === 'reconnecting') { text = 'Reconnecting'; color = 'var(--run)'; }
    else if (run && run.status === 'running') { text = 'Running'; color = 'var(--run)'; }
    else if (state.data) { text = 'Saved run'; }
    else { text = state.connection === 'open' ? 'Waiting for the run' : 'Connecting'; }
    const status = $('f-status');
    status.textContent = text;
    status.style.color = color;

    // The saved configuration wins; during a run, the run's own start event.
    const config = block(((state.data || {}).audit_record || {}).configuration) || {};
    const info = state.info;
    const provider = (p) => PROVIDERS[String(p || '').toLowerCase()] || p;
    $('f-deep').textContent = config.deep_think_llm || info.deep_model || DASH;
    $('f-quick').textContent = config.quick_think_llm || info.quick_model || DASH;
    const deepP = config.deep_think_provider || config.llm_provider || info.deep_provider || info.provider;
    const quickP = config.quick_think_provider || config.llm_provider || info.quick_provider || info.provider;
    $('f-provider').textContent = !deepP && !quickP ? DASH
      : deepP === quickP || !quickP || !deepP ? provider(deepP || quickP)
        : provider(deepP) + ' (deep), ' + provider(quickP) + ' (quick)';
    const research = num(config.max_debate_rounds) ?? num(info.research_rounds) ??
      (state.rounds.research ? state.rounds.research.of : null);
    const risk = num(config.max_risk_discuss_rounds) ?? num(info.risk_rounds) ??
      (state.rounds.risk ? state.rounds.risk.of : null);
    $('f-rounds').textContent = research === null && risk === null ? DASH
      : (research ?? DASH) + ' research, ' + (risk ?? DASH) + ' risk';
    const source = config.data_vendors || info.data_vendors;
    const vendors = source && typeof source === 'object' ? source : null;
    const names = [];
    if (vendors) {
      Object.values(vendors).forEach((v) => String(v || '').split(',').forEach((part) => {
        const key = part.trim();
        if (!key) return;
        const name = VENDORS[key] || key;
        if (!names.includes(name)) names.push(name);
      }));
    }
    $('f-data').textContent = names.length ? names.join(', ') : DASH;
    $('f-build').textContent = config.version || info.version || DASH;
  }

  function render() {
    if (pending) { clearTimeout(pending); pending = 0; }
    renderHeader();
    renderBanner();
    renderBands();
    renderMap();
    renderSelected();
    renderFeeds();
    renderLedger();
    renderLog();
    renderFooter();
    renderReports();
    const button = $('theme-toggle');
    button.textContent = theme() === 'dark' ? 'Light theme' : 'Dark theme';
    $('download-pdf').disabled = !printReady();
  }

  // Download PDF needs the finished run and its saved report data.
  function printReady() {
    return Boolean(state.data) && !isRunning() &&
      (state.run ? TERMINAL.includes(state.run.status) : state.connection === 'closed');
  }

  // Once a second while running: the clock and the live bars.
  function tick() {
    if (!isRunning() || pending) return;
    const value = $('kpis').querySelector('.rc-kpi-value');  // Elapsed is the first total
    if (value) value.textContent = clock(elapsed());
    renderTimeline();
  }

  // ---- report views: tear sheet, research note, full report, audit record --

  const NUM = (v, d) => (num(v) === null ? DASH : v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }));
  const money = (v) => (num(v) === null ? DASH : F.money(v));
  const usd = (v) => (num(v) === null ? DASH : '$' + NUM(v, 2));
  const times = (v) => (num(v) === null ? DASH : v.toFixed(2) + '×');
  const millions = (v) => (num(v) === null ? '' : v < 0 ? '(' + NUM(-v / 1e6, 1) + ')' : NUM(v / 1e6, 1));
  const count = (v) => (num(v) === null ? DASH : v >= 1e6 ? NUM(v / 1e6, 1) + 'M' : NUM(v, 0));
  const pctOf = (v, base) => (num(v) === null || !num(base) ? DASH : signedPct((v / base - 1) * 100, 1));
  const human = (key) => cap(String(key || '').replace(/_/g, ' '));
  const ratingText = (r) => (r === 'REVIEW' ? 'REVIEW' : titleCase(r));
  function utc(iso) {
    const ms = Date.parse(iso || '');
    if (!isFinite(ms)) return iso || DASH;
    return new Date(ms).toISOString().replace('T', ' ').replace(/\.\d+Z$/, ' UTC');
  }
  const safeUrl = (url) => (typeof url === 'string' && /^https?:\/\//i.test(url) ? url : null);

  function unavailable(reason) {
    return h('div', { class: 'rc-unavailable' }, [
      h('div', { class: 'rc-strong', text: 'Unavailable for this run' }),
      reason ? h('div', { class: 'rc-muted', text: reason }) : null
    ]);
  }

  function note(text, extra) {
    return h('p', { class: 'rc-note' }, [text ? document.createTextNode(text + (extra ? ' ' : '')) : null, extra || null]);
  }

  // A link that opens the full report at the anchor (hidden when the run has none).
  // `named` links carry a section title worth keeping as text in print.
  function readLink(anchor, label, named) {
    if (!anchor) return null;
    return h('button', { type: 'button', class: 'rc-link rc-goto' + (named ? ' rc-goto-named' : ''), 'data-anchor': anchor,
      text: label || 'Open in full report' });
  }

  // A panel: its heading, then the renderer's content, or the unavailable reason in place.
  function panel(title, span, block, draw, label) {
    const body = !block ? [unavailable('This block was not saved with the report.')]
      : block.status !== 'available' ? [unavailable(block.reason)] : draw(block);
    return h('section', { class: 'rc-p rc-' + span, 'aria-label': label || title }, [h('h2', { text: title }), ...body]);
  }

  function table(rows, head) {
    const thead = head ? h('thead', {}, [h('tr', {}, head.map((cell) => h('th', typeof cell === 'string' ? { text: cell } : cell)))]) : null;
    const tbody = h('tbody', {}, rows.filter(Boolean).map((row) => h('tr', row.attrs || {}, row.cells.map((cell) => {
      if (cell instanceof Node) return h('td', {}, [cell]);
      if (cell && typeof cell === 'object') {
        const attrs = Object.assign({}, cell);
        delete attrs.nodes;
        return h('td', attrs, cell.nodes || []);
      }
      return h('td', { text: cell == null ? '' : String(cell) });
    }))));
    return h('table', { class: 'rc-t' }, [thead, tbody]);
  }

  function reviewBanner(verdict) {
    if (!verdict || !verdict.review) return null;
    return h('div', { class: 'rc-review', role: 'status' }, [
      h('strong', { text: 'Rating REVIEW. ' }),
      document.createTextNode(verdict.definition || 'No actionable rating was established.')
    ]);
  }

  // data-figure marks every drawing, so print can swap it for one image.
  function figure(name, data) {
    const svg = F[name](data, theme());
    return h('div', { class: 'rc-fig', 'data-figure': name }, [svg]);
  }

  // ---- tear sheet

  // Codes (S1, S2, ...) for the run's source references, shared by the
  // guidance rows and the source inspector.
  function sourceCodes(sheet) {
    const refs = block(sheet.sources) ? sheet.sources.references || [] : [];
    return refs.map((ref, i) => Object.assign({ code: 'S' + (i + 1) }, ref));
  }

  function refButton(ctx, sourceId, locator) {
    const ref = ctx.sources.find((r) => r.source_id === sourceId && (locator == null || r.locator === locator));
    return ref ? h('button', { type: 'button', class: 'rc-ref', 'data-source': ref.code, text: ref.code }) : null;
  }

  function recommendation(ctx) {
    const { verdict, header, sheet } = ctx;
    const market = header ? block(header.market) : null;
    const capital = block(sheet.capital);
    // The run's own close (the valuation price) is the one its source code
    // cites; the cached-price close is shown, uncited, only without it.
    const own = capital && num(capital.close) !== null;
    const close = own ? capital.close : market ? market.close : null;
    const date = own ? capital.session_date : market ? market.session_date : null;
    const ev = evidenceCounts(header);
    const evStatus = (evidenceBlock(header) || {}).status;
    const findings = auditFindings(header);
    const price = own ? ctx.sources.find((r) => r.kind === 'price') : null;
    if (!verdict) return panel('Recommendation', 4, (ctx.data || {}).verdict, () => []);
    return h('section', { class: 'rc-p rc-4', 'aria-label': 'Recommendation' }, [
      h('h2', { text: 'Recommendation' }),
      h('div', { class: 'rc-rec' }, [
        h('div', { class: 'rc-rating' + (verdict.review ? ' rc-rating-review' : ''), text: ratingText(verdict.rating) || DASH }),
        h('p', { text: verdict.definition || '' })
      ]),
      table([
        { cells: [{ nodes: [document.createTextNode('Completed close' + (date ? ', ' + date : '') + ' '),
          price ? h('button', { type: 'button', class: 'rc-ref', 'data-source': price.code, text: price.code }) : null] },
        { class: 'rc-b', text: usd(close) }] },
        { cells: ['Horizon', { class: 'rc-b', text: verdict.horizon || DASH }] },
        { cells: ['Evidence status', { class: 'rc-b', text: evStatus ? cap(evStatus) + (ev ? ', ' + ev.pass + ' / ' + ev.fail + ' / ' + ev.na : '') : DASH }] },
        { cells: ['Advisory audit', { class: 'rc-b', text: findings !== null ? plural(findings, 'finding') : DASH }] },
        { cells: ['Trader, provisional', verdict.trader_action ? cap(verdict.trader_action) : DASH] }
      ]),
      note(verdict.basis_note || '', readLink(ctx.anchors.pm, 'Read the decision'))
    ]);
  }

  function sheetPrice(b, ctx) {
    const series = b.series || [];
    const last = series[series.length - 1] || {};
    const legend = h('div', { class: 'rc-legend' }, [
      h('span', {}, [h('i', { class: 'rc-swatch', style: 'background: var(--accent)' }), document.createTextNode(' Close '), h('strong', { 'data-k': 'close' })]),
      h('span', {}, [h('i', { class: 'rc-swatch', style: 'background: var(--ink)' }), document.createTextNode(' 50-day '), h('strong', { 'data-k': 'sma50' })]),
      h('span', {}, [h('i', { class: 'rc-swatch rc-swatch-dash' }), document.createTextNode(' 200-day '), h('strong', { 'data-k': 'sma200' })]),
      h('span', { class: 'rc-muted' }, [document.createTextNode('Volume '), h('strong', { class: 'rc-ink', 'data-k': 'volume' })]),
      h('span', { class: 'rc-muted rc-legend-date', 'data-k': 'date' })
    ]);
    const show = (row) => {
      legend.querySelector('[data-k="close"]').textContent = fixed(row.close, 2);
      legend.querySelector('[data-k="sma50"]').textContent = fixed(row.sma50, 2);
      legend.querySelector('[data-k="sma200"]').textContent = fixed(row.sma200, 2);
      legend.querySelector('[data-k="volume"]').textContent = volume(row.volume);
      legend.querySelector('[data-k="date"]').textContent = row.date || '';
    };
    show(last);
    const fig = figure('price-history', { series, label: (ctx.ticker || 'Daily') + ' close from ' + b.start + ' with the 50-day and 200-day averages' });
    const svg = fig.firstChild;
    const hover = svg.querySelector('.rc-hover');
    svg.addEventListener('mousemove', (e) => {
      const box = svg.getBoundingClientRect();
      const vw = Number(svg.dataset.vw), x0 = Number(svg.dataset.x0), x1 = Number(svg.dataset.x1), n = Number(svg.dataset.n);
      const vx = (e.clientX - box.left) / box.width * vw;
      const i = Math.max(0, Math.min(n - 1, Math.round((vx - x0) / (x1 - x0) * (n - 1))));
      const x = x0 + (n === 1 ? 0 : i / (n - 1)) * (x1 - x0);
      hover.setAttribute('x1', x); hover.setAttribute('x2', x); hover.setAttribute('opacity', 0.8);
      show(series.filter((r) => num(r.close) !== null)[i] || last);
    });
    svg.addEventListener('mouseleave', () => { hover.setAttribute('opacity', 0); show(last); });
    return [legend, fig, note('Completed daily closes from cached market data. Bars at the base show relative daily volume.')];
  }

  function sheetQuarterly(b, ctx) {
    const periods = b.periods || [];
    const metrics = b.metrics || [];
    return [
      figure('quarterly-results', { periods }),
      table(metrics.map((m) => ({ cells: [m.label].concat(periods.map((p, i) => ({
        class: i === periods.length - 1 ? 'rc-b' : null, text: millions((p.values || {})[m.key]) }))) })),
      ['Line'].concat(periods.map((p) => monthLabel(p.period_end)))),
      note('Quarter durations from the retained filing facts, ' + (b.unit || 'USD') + ' millions; losses in parentheses.',
        readLink(ctx.anchors.fnd))
    ];
  }

  function monthLabel(iso) {
    const m = /^(\d{4})-(\d{2})/.exec(String(iso || ''));
    return m ? ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][Number(m[2]) - 1] + ' ' + m[1] : String(iso || '');
  }

  function sheetReferences(b, ctx) {
    const levels = (b.levels || []).map((l) => ({ label: l.label, value: l.value, kind: l.label === 'Close' ? 'close' : 'level' }));
    const closeLevel = levels.find((l) => l.kind === 'close');
    const close = closeLevel ? closeLevel.value : null;
    const scen = block(ctx.sheet.scenarios);
    const scenRows = scen ? (scen.rows || []).filter((r) => num(r.value) !== null).map((r) => ({
      label: 'Scenario: ' + (r.role || 'case') + (num(r.weight) !== null ? ', weight ' + Math.round(r.weight * 100) + '%' : ''),
      value: r.value, kind: 'scenario', base: scen.close
    })) : [];
    const all = levels.concat(scenRows).sort((a, b2) => b2.value - a.value);
    return [
      figure('price-references', { levels: all.map((l) => ({ label: l.kind === 'close' ? 'Completed close' : l.label, value: l.value, kind: l.kind })) }),
      table(all.map((l) => ({
        attrs: l.kind === 'close' ? { class: 'rc-row-close' } : {},
        cells: [{ class: 'rc-b', text: usd(l.value) }, { class: 'rc-l', text: l.kind === 'close' ? 'Completed close' : l.label },
          l.kind === 'scenario' ? pctOf(l.value, l.base) : pctOf(l.value, close)]
      })), ['Level', { class: 'rc-l', text: 'Reference' }, 'vs close']),
      note('Calculated levels from the price history. Scenarios are conditional and undiscounted, not forecasts or probabilities' +
        (scen && scen.session_date ? '; they compare with the valuation close of ' + scen.session_date + '.' : '.'))
    ];
  }

  function sheetCapital(b) {
    const items = [{ label: 'Equity value at the close', value: b.equity_value_usd, kind: 'equity' },
      { label: 'Cash and equivalents', value: b.cash_usd, kind: 'asset' },
      { label: 'Current investments', value: b.current_investments_usd, kind: 'asset' }]
      .concat((b.obligations || []).map((o) => ({ label: o.metric || 'Obligation', value: o.value_usd, kind: 'obligation' })));
    const limits = b.limitations || [];
    return [
      figure('capital-structure', { items }),
      table(items.map((i) => ({ cells: [i.label, { class: 'rc-b', text: money(i.value) }] }))
        .concat([{ cells: ['Shares outstanding', { class: 'rc-b', text: count(b.shares) }] },
          { cells: ['Close used', usd(b.close) + (b.session_date ? ', ' + b.session_date : '')] }])),
      limits.length ? h('details', { class: 'rc-details' }, [h('summary', { text: 'Limitations (' + limits.length + ')' }),
        h('ul', {}, limits.map((l) => h('li', { text: l })))]) : null
    ];
  }

  const PERIMETER = { borrowings_only: 'Borrowings less cash', finance_equipment: 'Plus finance and equipment',
    all_classified_obligations: 'All classified obligations' };

  function sheetEv(b, ctx) {
    const rows = b.rows || [];
    const guidance = block(ctx.sheet.guidance);
    return [
      figure('ev-by-debt', { rows: rows.filter((r) => r.status === 'available').map((r) => ({
        label: PERIMETER[r.perimeter] || human(r.perimeter), multiple: r.trailing_revenue, range: r.guidance_range })) }),
      table(rows.map((r) => ({ cells: r.status === 'available'
        ? [PERIMETER[r.perimeter] || human(r.perimeter), money(r.net_obligations_usd), money(r.numerator_usd),
          { class: 'rc-b', text: times(r.trailing_revenue) },
          Array.isArray(r.guidance_range) && r.guidance_range.length === 2 ? times(r.guidance_range[0]) + '–' + times(r.guidance_range[1]) : DASH,
          times(r.less_current_investments)]
        : [PERIMETER[r.perimeter] || human(r.perimeter), { colspan: 5, class: 'rc-l rc-muted', text: 'Unavailable: ' + (r.reason || 'not calculated') }] })),
      ['Obligation perimeter', 'Net obligations', 'EV', 'EV / revenue', 'EV / guided revenue', 'Less investments']),
      note(cap(b.basis || '') + '.' + (guidance && num(guidance.trailing_revenue_usd) !== null
        ? ' Trailing revenue ' + money(guidance.trailing_revenue_usd) + '.' : ''))
    ];
  }

  function sheetGuidance(b, ctx) {
    const refs = b.references || [];
    const ref = (label) => {
      const r = refs.find((x) => x.label === label);
      return r ? refButton(ctx, r.source_id, r.locator) : null;
    };
    // "$1.208–1.211B", "128–129M": one unit, and enough decimals to tell the ends apart.
    const range = (pair, prefix) => {
      if (!Array.isArray(pair) || pair.length !== 2 || num(pair[0]) === null || num(pair[1]) === null) return DASH;
      const top = Math.max(Math.abs(pair[0]), Math.abs(pair[1]));
      const [div, unit] = top >= 1e9 ? [1e9, 'B'] : top >= 1e6 ? [1e6, 'M'] : top >= 1e3 ? [1e3, 'K'] : [1, ''];
      let d = 0;
      while (d < 3 && NUM(pair[0] / div, d) === NUM(pair[1] / div, d)) d += 1;
      return prefix + NUM(pair[0] / div, d) + '–' + NUM(pair[1] / div, d) + unit;
    };
    const tp = b.trailing_revenue_period;
    return [
      table([
        { cells: [cap(b.period || '') + ' revenue', { class: 'rc-b', text: range(b.revenue_range_usd, '$') }, { class: 'rc-l', nodes: [ref('revenue')] }] },
        b.guided_shares_range ? { cells: ['Diluted shares, ' + (b.guided_share_period || ''), { class: 'rc-b', text: range(b.guided_shares_range, '') }, { class: 'rc-l', nodes: [ref('guided_shares')] }] } : null,
        num(b.growth_floor_percent) !== null ? { cells: [(b.growth_floor_period || '') + ' growth', { class: 'rc-b', text: 'At least ' + NUM(b.growth_floor_percent, 0) + '%' }, { class: 'rc-l', nodes: [ref('growth_floor')] }] } : null,
        num(b.trailing_revenue_usd) !== null ? { cells: ['Trailing revenue' + (Array.isArray(tp) ? ', ' + tp[0] + ' to ' + tp[1] : ''), { class: 'rc-b', text: money(b.trailing_revenue_usd) }, ''] } : null
      ]),
      note('Forward-looking company statements, not results.')
    ];
  }

  function sheetValuation(b) {
    const s = b.statistics || {};
    const cur = b.current || {};
    const earnings = block(b.earnings);
    return [
      figure('valuation-history', { rows: b.rows || [], statistics: s, current: cur }),
      table([
        { cells: [human(String(b.basis || 'Multiple').replace(/\s*\/\s*/, ' over ')), { class: 'rc-b', text: times(cur.multiple) }] },
        { cells: ['Low / median / high', times(s.low) + ' / ' + times(s.median) + ' / ' + times(s.high)] },
        num(cur.quarters) !== null ? { cells: ['Quarters at or below', cur.quarters_at_or_below + ' of ' + cur.quarters] } : null,
        cur.relative_to_range ? { cells: ['Against the range', cap(cur.relative_to_range)] } : null
      ]),
      note([b.label, earnings ? earnings.summary : null].filter(Boolean).map((s) => (/[.;:]$/.test(s) ? s : s + '.')).join(' '))
    ];
  }

  function sheetTechnicals(b) {
    return [table([
      { cells: ['RSI (14)', { class: 'rc-b', text: fixed(b.rsi14, 2) }] },
      { cells: ['Bollinger upper (20, 2)', usd(b.bb_upper)] },
      { cells: ['Bollinger middle', usd(b.bb_mid)] },
      { cells: ['Bollinger lower (20, 2)', usd(b.bb_lower)] },
      { cells: ['52-week high', usd(b.high_52w)] },
      { cells: ['52-week low', usd(b.low_52w)] }
    ]), note('Calculated from the cached daily prices.')];
  }

  function sheetScenarios(b) {
    const rows = b.rows || [];
    return [
      table(rows.map((r) => ({ cells: [
        { class: 'rc-l rc-w', nodes: [h('div', { class: 'rc-strong', text: cap(r.role || 'Case') }), h('div', { class: 'rc-muted rc-small', text: r.name || '' })] },
        num(r.weight) !== null ? Math.round(r.weight * 100) + '%' : DASH, times(r.multiple), money(r.forecast_revenue),
        { class: 'rc-b', text: usd(r.value) }, usd(r.value_today)] }))
        .concat([{ cells: [{ class: 'rc-l rc-strong', text: 'Weighted' }, '', '', '', { class: 'rc-b', text: usd(b.weighted_value) },
          signedPct(b.weighted_vs_close_percent, 1) + ' vs close'] }]),
      ['Case', 'Weight', 'Multiple', 'Revenue', 'Value', 'Value today']),
      note(b.qualification + ' Range ' + usd((b.range || {}).low) + '–' + usd((b.range || {}).high) +
        (b.close !== undefined ? ', close ' + usd(b.close) + (b.session_date ? ' on ' + b.session_date : '') : '') + '.')
    ];
  }

  const COMPARATOR = { '<': 'Below', '<=': 'At or below', '>': 'Above', '>=': 'At or above', '==': 'At' };

  function sheetConditions(b, ctx) {
    const rows = b.rows || [];
    return [
      table(rows.map((r) => ({ cells: [
        { class: 'rc-l rc-w', nodes: [h('div', { text: r.metric || '' }), r.reason ? h('div', { class: 'rc-muted rc-small', text: r.reason }) : null] },
        r.comparator && r.threshold != null ? (COMPARATOR[r.comparator] || r.comparator) + ' ' + r.threshold + (r.unit === 'percent' ? '%' : r.unit ? ' ' + r.unit : '') : DASH,
        { class: 'rc-l rc-w', text: r.status_label || human(r.status) },
        { class: 'rc-l', text: human(r.thesis_role) }] })),
      ['Condition', 'Threshold', { class: 'rc-l', text: 'Status' }, { class: 'rc-l', text: 'Role' }]),
      note('Advisory conditions proposed by the model, unvalidated; not automatic rating rules.' +
        ((b.warnings || []).length ? ' ' + b.warnings.join(' ') : ''), readLink(ctx.anchors.pm, 'Read the decision'))
    ];
  }

  // The source inspector: one selected reference in detail, then every code.
  function sheetSources(b, ctx) {
    const refs = ctx.sources;
    const picked = refs.find((r) => r.code === ctx.pickedSource) || refs[0];
    const quoteFrom = block(ctx.sheet.guidance) ? (ctx.sheet.guidance.references || []).find((r) =>
      picked && r.source_id === picked.source_id && r.locator === picked.locator) : null;
    const rows = picked ? [['Kind', cap(picked.kind)], ['Period', picked.period], ['Locator', picked.locator], ['Source ID', picked.source_id]]
      .filter((r) => r[1]) : [];
    const url = picked ? safeUrl(picked.url) : null;
    return [
      picked ? h('div', { class: 'rc-insp-head' }, [
        h('div', { class: 'rc-insp-top' }, [h('strong', { class: 'rc-mono rc-accent', text: picked.code }), h('span', { class: 'rc-muted rc-small', text: cap(picked.kind) })]),
        h('div', { class: 'rc-strong', text: human(picked.label) || DASH })
      ]) : null,
      quoteFrom && quoteFrom.quote ? h('p', { class: 'rc-quote', text: '“' + quoteFrom.quote + '”' }) : null,
      ...rows.map(([k, v]) => h('div', { class: 'rc-insp-row' }, [h('div', { class: 'rc-muted rc-small', text: k }), h('div', { class: 'rc-small rc-wrap', text: String(v) })])),
      url ? h('p', { class: 'rc-insp-row' }, [h('a', { href: url, target: '_blank', rel: 'noreferrer', text: 'Open the source document' })]) : null,
      h('div', { class: 'rc-insp-codes' }, refs.map((r) => h('button', {
        type: 'button', class: 'rc-ref', 'data-source': r.code, 'aria-pressed': picked && r.code === picked.code ? 'true' : 'false',
        title: human(r.label), text: r.code }))),
      note('Select any code. Each traces a figure to its filing or price source.')
    ];
  }

  // Print has no inspector to click: every source code is listed instead.
  function sourceTable(ctx) {
    return [table(ctx.sources.map((r) => ({ cells: [{ class: 'rc-l rc-mono', text: r.code }, { class: 'rc-l', text: cap(r.kind) },
      { class: 'rc-l rc-w', text: human(r.label) || DASH }, { class: 'rc-l', text: r.period || '' },
      { class: 'rc-l rc-w rc-wrap', text: [r.locator, r.source_id].filter(Boolean).join(', ') }] })),
    [{ class: 'rc-l', text: 'Code' }, { class: 'rc-l', text: 'Kind' }, { class: 'rc-l', text: 'Reference' },
      { class: 'rc-l', text: 'Period' }, { class: 'rc-l', text: 'Locator and source' }]),
    note('Each code traces a figure on the tear sheet to its filing or price source.')];
  }

  const SHEET_PANELS = {
    price_history: sheetPrice,
    quarterly: sheetQuarterly,
    references: sheetReferences,
    capital: sheetCapital,
    ev_by_perimeter: sheetEv,
    guidance: sheetGuidance,
    valuation_history: sheetValuation,
    technicals: sheetTechnicals,
    scenarios: sheetScenarios,
    conditions: sheetConditions,
    sources: sheetSources
  };

  function reportContext(data) {
    const sheet = block(data.tear_sheet) || {};
    const header = block(data.header);
    return { data, sheet, header, verdict: block(data.verdict), anchors: data.anchors || {}, sources: sourceCodes(sheet),
      ticker: header && header.ticker, pickedSource: reportUi.source };
  }

  function renderSheet(ctx) {
    const s = ctx.sheet;
    const cap0 = block(s.capital);
    const ph = block(s.price_history);
    const draw = (key) => (b) => SHEET_PANELS[key](b, ctx);
    const grid = h('div', { class: 'rc-grid' }, [
      recommendation(ctx),
      panel((ctx.ticker ? ctx.ticker + ' daily close' : 'Daily close') + (ph ? ', ' + ph.start + ' to ' + (ctx.header && ctx.header.as_of || '') : ''), 8, s.price_history, draw('price_history'), 'Price history'),
      panel('Quarterly results, USD millions', 7, s.quarterly, draw('quarterly'), 'Quarterly results'),
      panel('Price references against the close', block(s.references) ? '5 rc-tall' : 5, s.references, draw('references'), 'Price references'),
      panel('Enterprise value by debt definition', 7, s.ev_by_perimeter, draw('ev_by_perimeter')),
      panel('Capital structure' + (cap0 && cap0.capital_basis_date ? ', ' + cap0.capital_basis_date : ''), 5, s.capital, draw('capital'), 'Capital structure'),
      panel('Conditional scenarios', 7, s.scenarios, draw('scenarios')),
      panel('Management guidance', 4, s.guidance, draw('guidance')),
      panel('Valuation history', 4, s.valuation_history, draw('valuation_history')),
      panel('Technicals', 4, s.technicals, draw('technicals')),
      panel('Reconsideration conditions', 12, s.conditions, draw('conditions')),
      ctx.print ? panel('Sources', 12, s.sources, () => sourceTable(ctx), 'Sources') : null
    ]);
    if (ctx.print) return [reviewBanner(ctx.verdict), h('div', { class: 'rc-sheet' }, [h('div', { class: 'rc-sheet-main' }, [grid])])];
    const side = h('aside', { class: 'rc-side-panel', 'aria-label': 'Source inspector', 'aria-live': 'polite' }, [
      h('h2', { text: 'Source inspector' }),
      ...(block(s.sources) ? sheetSources(s.sources, ctx) : [unavailable(s.sources ? s.sources.reason : 'This block was not saved with the report.')])
    ]);
    return [reviewBanner(ctx.verdict), h('div', { class: 'rc-sheet' }, [h('div', { class: 'rc-sheet-main' }, [grid]), side])];
  }

  // ---- research note

  const COMMITTEE_STAGE = { 'Research debate': 'bul', 'Research manager': 'mgr', Trader: 'trd', 'Risk debate': 'agg', 'Portfolio manager': 'pm' };

  function noteSummary(b) {
    const sentences = b.sentences || [];
    const paras = [];
    for (let i = 0; i < sentences.length; i += 4) paras.push(sentences.slice(i, i + 4).join(' '));
    const done = b.summary_status === 'completed' && sentences.length;
    return [
      b.process ? h('p', { class: 'rc-muted', text: b.process }) : null,
      done ? h('p', { class: 'rc-note-label', text: 'Model-written summary' + (b.generation_model ? ' from ' + b.generation_model : '') + ', unvalidated.' }) : null,
      ...(done ? paras.map((p) => h('p', { text: p })) : [unavailable('The model-written summary was not completed' + (b.reason ? ' (' + human(b.reason) + ').' : '.'))])
    ];
  }

  function noteCommittee(b, ctx) {
    const items = b.items || [];
    if (b.source === 'summary') {
      return [h('p', { class: 'rc-note-label', text: 'Points from the model-written summary, unvalidated, with the sections they draw on.' }),
        ...items.map((item) => h('div', { class: 'rc-committee' }, [
          h('span', { text: item.text }),
          h('span', { class: 'rc-committee-links' }, (item.sections || []).map((s) => readLink(s.anchor, s.title.replace(/^[IVX]+\.\s*/, ''), true)))
        ]))];
    }
    return items.map((item) => h('div', { class: 'rc-committee rc-committee-3' }, [
      h('strong', { text: item.stage }), h('span', { text: item.result }),
      readLink(ctx.anchors[COMMITTEE_STAGE[item.stage]], 'Read in full')
    ]));
  }

  function noteContents(b) {
    const entries = b.entries || [];
    const total = entries.reduce((sum, e) => sum + (Number(e.words) || 0), 0);
    return [
      h('ol', { class: 'rc-toc' }, entries.map((e, i) => h('li', {}, [
        h('span', { class: 'rc-muted', text: String(i + 1) }),
        h('button', { type: 'button', class: 'rc-link', 'data-anchor': e.anchor, text: String(e.title || '').replace(/^[IVX]+\.\s*/, '') }),
        h('span', { class: 'rc-muted', text: NUM(e.words, 0) })
      ]))),
      h('p', { class: 'rc-muted rc-small', text: 'Word counts. ' + NUM(total, 0) + ' words in total.' })
    ];
  }

  const NOTE_PANELS = {
    summary: noteSummary,
    contents: noteContents,
    committee: noteCommittee
  };

  function noteSection(title, b, draw) {
    return [h('h2', { class: 'rc-note-h2', text: title }),
      ...(!b ? [unavailable('This block was not saved with the report.')] : b.status !== 'available' ? [unavailable(b.reason)] : draw(b))];
  }

  function renderNote(ctx) {
    const n = block(ctx.data.research_note) || {};
    const v = ctx.verdict;
    const h0 = ctx.header || {};
    const name = h0.company && h0.company !== h0.ticker ? h0.company + ' (' + h0.ticker + ')' : h0.ticker || '';
    const main = h('article', { class: 'rc-note-main' }, [
      h('p', { class: 'rc-note-kicker', text: 'Research note' + (h0.as_of ? ', analysis date ' + h0.as_of : '') }),
      h('h1', { text: name + (v && v.rating ? ': ' + ratingText(v.rating) : '') }),
      v && v.definition ? h('p', { class: 'rc-note-def', text: v.definition }) : null,
      ...noteSection('Executive summary', n.summary, (b) => NOTE_PANELS.summary(b, ctx)),
      ...noteSection('Committee record', n.committee, (b) => NOTE_PANELS.committee(b, ctx))
    ]);
    const aside = h('aside', { class: 'rc-note-side' }, [h('section', { class: 'rc-p rc-toc-box', 'aria-label': 'Report contents' }, [
      h('h2', { text: 'Report contents' }),
      ...(!n.contents ? [unavailable('This block was not saved with the report.')] : n.contents.status !== 'available'
        ? [unavailable(n.contents.reason)] : NOTE_PANELS.contents(n.contents, ctx))
    ])]);
    return [reviewBanner(v), h('div', { class: 'rc-notepage' }, [main, aside])];
  }

  // ---- audit record

  function kv(rows) {
    return rows.filter((r) => r && r[1] !== undefined && r[1] !== null && r[1] !== '').map(([k, v, cls]) =>
      h('div', { class: 'rc-kv' }, [h('span', { text: k }), h('span', { class: cls || null, text: String(v) })]));
  }

  function recPublication(b, ctx) {
    return kv([['Decision ID', b.decision_id, 'rc-mono'], ['Published', utc(b.published_at)],
      ['Rating', ctx.verdict ? ratingText(ctx.verdict.rating) : null, 'rc-strong'], ['Evaluation mode', cap(b.evaluation_mode)],
      ['Run ID', b.run_id, 'rc-mono'], ['Record SHA-256', b.record_sha256, 'rc-mono']])
      .concat([note('The published decision record. evidence.json in the report folder keeps the snapshot.')]);
  }

  const VENDOR_ROLE = { core_stock_apis: 'Prices', technical_indicators: 'Indicators', fundamental_data: 'Fundamentals',
    news_data: 'News', macro_data: 'Macro', prediction_markets: 'Prediction markets' };
  const ANALYST = { social: 'sentiment' };

  function recConfiguration(b, ctx) {
    const provider = (p) => PROVIDERS[String(p || '').toLowerCase()] || p;
    const vendors = b.data_vendors && typeof b.data_vendors === 'object' ? b.data_vendors : {};
    return kv([
      ['Build', b.version ? (((ctx.header && ctx.header.product) || state.product || '') + ' ' + b.version).trim() : null],
      ['Source hash', b.source_hash, 'rc-mono'],
      ['Deep model', b.deep_think_llm ? b.deep_think_llm + ' (' + provider(b.deep_think_provider || b.llm_provider) + ')' : null],
      ['Quick model', b.quick_think_llm ? b.quick_think_llm + ' (' + provider(b.quick_think_provider || b.llm_provider) + ')' : null],
      ['Analysts', Array.isArray(b.analysts) ? cap(b.analysts.map((a) => ANALYST[a] || a).join(', ')) : null],
      ['Debate rounds', b.max_debate_rounds != null ? b.max_debate_rounds + ' research, ' + b.max_risk_discuss_rounds + ' risk' : null],
      ['Horizon', b.decision_horizon_months != null ? plural(b.decision_horizon_months, 'month') : null],
      ['Output language', b.output_language],
      ['Ground truth audit', typeof b.ground_truth_audit === 'boolean' ? (b.ground_truth_audit ? 'On' : 'Off') : null],
      ...Object.keys(vendors).map((k) => [VENDOR_ROLE[k] || human(k), String(vendors[k]).split(',').map((v) => VENDORS[v.trim()] || v.trim()).join(', ')])
    ]);
  }

  function recMetrics(b) {
    const debate = (rounds, turns) => (rounds == null ? null : plural(rounds, 'round') + (turns != null ? ', ' + plural(turns, 'turn') : ''));
    return kv([
      ['Model calls', b.model_calls != null ? NUM(b.model_calls, 0) + (b.model_call_scope ? ', ' + human(b.model_call_scope).toLowerCase() : '') : null, 'rc-strong'],
      ['Tokens in', b.input_tokens != null ? NUM(b.input_tokens, 0) : null, 'rc-strong'],
      ['Tokens out', b.output_tokens != null ? NUM(b.output_tokens, 0) : null, 'rc-strong'],
      ['Token scope', b.token_usage_scope ? human(b.token_usage_scope) : null],
      ['Research debate', debate(b.research_rounds_completed, b.research_turns)],
      ['Risk debate', debate(b.risk_rounds_completed, b.risk_turns)]
    ]).concat([note((b.token_usage_limits || []).join(' ') + ' Not a billing total.')]);
  }

  const CHECK_TEXT = { pass: ['✓', 'Passed', 'var(--ok)'], fail: ['✗', 'Failed', 'var(--run)'], unavailable: ['–', 'Unavailable', 'var(--muted)'],
    not_applicable: ['–', 'Not applicable', 'var(--muted)'] };

  function recChecks(b, ctx) {
    const checks = b.checks || [];
    const calcs = b.calculations || [];
    const warnings = b.warnings || [];
    return [
      h('div', { class: 'rc-row2 rc-head' }, [h('span', { text: 'Status' }), h('span', { text: 'Check' })]),
      ...checks.map((c) => {
        const t = CHECK_TEXT[c.status] || ['–', human(c.status), 'var(--muted)'];
        return h('div', { class: 'rc-row2' }, [h('span', { style: 'color: ' + t[2], text: t[0] + ' ' + t[1] }), h('span', { text: c.message || human(c.code) })]);
      }),
      warnings.length ? h('details', { class: 'rc-details' }, [h('summary', { text: 'Warnings (' + warnings.length + ')' }),
        h('ul', {}, warnings.map((w) => h('li', { text: w })))]) : null,
      calcs.length ? h('details', { class: 'rc-details' }, [h('summary', { text: 'Calculations (' + calcs.length + ')' }),
        table(calcs.map((c) => ({ cells: [{ class: 'rc-l rc-mono', text: c.method || '' }, { class: 'rc-l', text: human(c.status) },
          c.unit === 'USD' ? money(c.result) : fixed(c.result, 4), c.expected == null ? DASH : c.unit === 'USD' ? money(c.expected) : fixed(c.expected, 4)] })),
        [{ class: 'rc-l', text: 'Method' }, { class: 'rc-l', text: 'Status' }, 'Result', 'Expected'])]) : null,
      note('Scope: ' + (b.scope || DASH) + '. Checks cover source values and calculations, not every narrative conclusion.', readLink(ctx.anchors.evd))
    ];
  }

  function checksTitle(b) {
    if (!b || b.status !== 'available') return 'Evidence checks';
    const c = b.counts || {};
    return 'Evidence checks: ' + (c.pass || 0) + ' passed, ' + (c.fail || 0) + ' failed, ' + (c.unavailable || 0) + ' unavailable';
  }

  function recFindings(b, ctx) {
    const findings = b.findings || [];
    const types = b.counts_by_type || {};
    const summary = Object.keys(types).filter((k) => types[k]).map((k) => types[k] + ' ' + human(k).toLowerCase() + (types[k] === 1 ? '' : 's')).join(', ');
    return [
      findings.length ? h('div', { class: 'rc-row2 rc-row2-wide rc-head' }, [h('span', { text: 'Raised against' }), h('span', { text: 'Finding' })]) : null,
      ...findings.map((f) => h('div', { class: 'rc-row2 rc-row2-wide' }, [
        h('span', { class: 'rc-strong', text: human(f.role) }),
        h('span', {}, [h('span', { style: 'color: var(--run)', text: human(f.issue_type) + '. ' }),
          f.quoted_claim ? h('span', { class: 'rc-serif', text: '“' + f.quoted_claim + '” ' }) : null,
          document.createTextNode(f.explanation || ''),
          f.evidence_label ? h('span', { class: 'rc-mono rc-muted', text: ' ' + f.evidence_label }) : null])
      ])),
      !findings.length ? h('p', { class: 'rc-pad', text: 'No findings were accepted.' }) : null,
      note([summary ? cap(summary) + '.' : '', b.submitted_count != null ? b.submitted_count + ' submitted, ' + b.accepted_count + ' accepted, ' + b.rejected_count + ' rejected.' : '',
        b.auditor_model ? 'Auditor ' + b.auditor_model + '.' : '', b.error ? 'Error: ' + b.error + '.' : '',
        'Findings are advisory input for the portfolio manager.'].filter(Boolean).join(' '), readLink(ctx.anchors.aud))
    ];
  }

  function findingsTitle(b) {
    if (!b || b.status !== 'available') return 'Advisory audit';
    return 'Advisory audit: ' + plural((b.findings || []).length, 'finding') + ', model-generated, unverified';
  }

  function recQuestions(b) {
    const rows = b.rows || [];
    return rows.map((q) => h('div', { class: 'rc-row2 rc-row2-narrow' }, [
      h('span', { class: 'rc-mono rc-muted', text: q.question_id || '' }),
      h('span', {}, [h('span', { text: q.query || '' }),
        h('span', { class: 'rc-muted rc-small', text: ' ' + [human(q.status), human(q.role), plural((q.passages || []).length, 'passage'),
          q.duplicate_of ? 'duplicate of ' + q.duplicate_of : '', (q.gaps || []).join(' '), q.reason || ''].filter(Boolean).join('. ') })])
    ])).concat([note('Filing questions raised in the debates and the passages retrieved for them.')]);
  }

  function recFilings(b) {
    const rows = b.rows || [];
    const doc = (url) => String(url || '').split('/').pop();
    return [
      h('div', { class: 'rc-row6 rc-head' }, ['Form', 'Accession', 'Filed', 'Period', 'Document', 'Gaps'].map((t) => h('span', { text: t }))),
      ...rows.map((d) => h('div', { class: 'rc-row6' }, [
        h('span', { class: 'rc-strong', text: d.form || DASH }), h('span', { class: 'rc-mono', text: d.accession || DASH }),
        h('span', { text: d.filed_date || DASH }), h('span', { text: d.report_date || DASH }),
        h('span', { class: 'rc-ellipsis' }, [safeUrl(d.url) ? h('a', { href: safeUrl(d.url), target: '_blank', rel: 'noreferrer', text: doc(d.url) }) : document.createTextNode(d.source_id || DASH)]),
        h('span', { class: 'rc-muted', title: (d.gaps || []).join(' '), text: (d.gaps || []).length ? plural(d.gaps.length, 'gap') : 'None' })
      ])),
      (b.gaps || []).length ? h('details', { class: 'rc-details' }, [h('summary', { text: 'Coverage gaps (' + b.gaps.length + ')' }),
        h('ul', {}, b.gaps.map((g) => h('li', { text: g })))]) : null
    ];
  }

  // The outcome summary is short Markdown: headings, bullets and one pipe table.
  // Each line is written as text into a matching element, never parsed as HTML.
  function recHistory(b) {
    const out = [];
    let list = null;
    let rows = null;
    const flush = () => {
      if (rows && rows.length) out.push(h('div', { class: 'rc-scroll' }, [table(rows.slice(1).map((r) => ({ cells: r.map((c, i) => ({ class: i < 3 ? 'rc-l' : null, text: c })) })), rows[0].map((c) => ({ class: 'rc-l', text: c })))]));
      rows = null;
      list = null;
    };
    for (const raw of String(b.outcome_summary || '').split('\n')) {
      const line = raw.trim();
      if (/\|/.test(line)) {
        if (/^[-\s|]+$/.test(line)) continue;
        if (!rows) { flush(); rows = []; }
        rows.push(line.replace(/^\||\|$/g, '').split('|').map((c) => c.trim()));
        continue;
      }
      if (rows) flush();
      if (!line) { list = null; continue; }
      const heading = /^#{1,6}\s+(.*)$/.exec(line);
      if (heading) { list = null; out.push(h('h3', { class: 'rc-h3', text: heading[1] })); continue; }
      const bullet = /^[-*]\s+(.*)$/.exec(line);
      if (bullet) {
        if (!list) { list = h('ul', { class: 'rc-list' }); out.push(list); }
        list.appendChild(h('li', { text: bullet[1] }));
        continue;
      }
      list = null;
      out.push(h('p', { class: 'rc-pad', text: line }));
    }
    flush();
    return [h('div', { class: 'rc-history' }, out)];
  }

  const RECORD_PANELS = {
    publication: recPublication,
    configuration: recConfiguration,
    metrics: recMetrics,
    checks: recChecks,
    findings: recFindings,
    questions: recQuestions,
    filings: recFilings,
    history: recHistory
  };

  function renderRecord(ctx) {
    const r = block(ctx.data.audit_record) || {};
    const draw = (key) => (b) => RECORD_PANELS[key](b, ctx);
    const q = block(r.questions);
    const filings = block(r.filings);
    return [reviewBanner(ctx.verdict), h('div', { class: 'rc-grid rc-record' }, [
      panel('Publication', 4, r.publication, draw('publication')),
      panel('Run configuration', 4, r.configuration, draw('configuration')),
      panel('Run metrics', 4, r.metrics, draw('metrics')),
      panel(checksTitle(r.checks), 7, r.checks, draw('checks'), 'Evidence checks'),
      h('div', { class: 'rc-5 rc-stack' }, [
        panel(findingsTitle(r.findings), 12, r.findings, draw('findings'), 'Advisory audit'),
        panel('Debate filing questions' + (q ? ': ' + (q.rows || []).length : ''), 12, r.questions, draw('questions'), 'Debate filing questions')
      ]),
      panel('Retained filings' + (filings ? ': ' + plural((filings.rows || []).length, 'document') : ''), 7, r.filings, draw('filings'), 'Retained filings'),
      panel('Decision history and outcomes', 5, r.history, draw('history'))
    ])];
  }

  // ---- full report

  const reportUi = { key: null, source: null, frame: null, loaded: false, pending: null, css: null };

  function reportCss() {
    if (reportUi.css !== null) return Promise.resolve(reportUi.css);
    return fetch('/static/report-theme.css', { cache: 'no-store' })
      .then((r) => (r.ok ? r.text() : ''))
      .catch(() => '')
      .then((css) => { reportUi.css = css; return css; });
  }

  // Restyle the same-origin report page: class, theme and the console stylesheet.
  function themeFrame() {
    const frame = reportUi.frame;
    const doc = frame && reportUi.loaded ? frame.contentDocument : null;
    if (!doc || !doc.body) return Promise.resolve();
    doc.body.classList.add('run-console');
    doc.body.setAttribute('data-theme', theme());
    if (doc.getElementById('rc-report-theme')) return Promise.resolve();
    return reportCss().then((css) => {
      if (!css || doc.getElementById('rc-report-theme')) return;
      const style = doc.createElement('style');
      style.id = 'rc-report-theme';
      style.textContent = css;
      (doc.head || doc.documentElement).appendChild(style);
    });
  }

  function scrollFrameTo(anchor) {
    const doc = reportUi.frame && reportUi.loaded ? reportUi.frame.contentDocument : null;
    if (!doc) { reportUi.pending = anchor; return; }
    reportUi.pending = null;
    let target = doc.getElementById(anchor);
    if (target && target.tagName === 'SECTION') target = target.querySelector('h2, h3') || target;
    if (target) target.scrollIntoView({ block: 'start' });
  }

  function fitFrame() {
    const header = document.querySelector('.rc-header');
    const footer = $('run-footer');
    const used = (header ? header.offsetHeight : 0) + (footer ? footer.offsetHeight : 0);
    document.documentElement.style.setProperty('--rc-chrome', used + 'px');
  }

  function renderFull(ctx) {
    const view = $('view-full');
    if (!reportUi.frame) {
      const frame = h('iframe', { class: 'rc-report-frame', title: 'Full report', src: '/report/complete_report.html' });
      frame.addEventListener('load', () => {
        const doc = frame.contentDocument;
        if (!doc || (doc.contentType && doc.contentType !== 'text/html')) {
          frame.replaceWith(unavailable('The saved full report page could not be opened.'));
          return;
        }
        reportUi.loaded = true;
        // Jump only once the console styles are in, so the heading stays where it lands.
        themeFrame().then(() => { if (reportUi.pending) scrollFrameTo(reportUi.pending); });
        // Links that leave the report open in a new tab; jumps inside it stay.
        doc.addEventListener('click', (e) => {
          const link = e.target.closest && e.target.closest('a[href]');
          if (link && !link.getAttribute('href').startsWith('#')) { link.target = '_blank'; link.rel = 'noopener noreferrer'; }
        });
      });
      reportUi.frame = frame;
      view.replaceChildren(h('div', { class: 'rc-full-head' }), frame);
    }
    view.firstChild.replaceChildren(...[reviewBanner(ctx.verdict)].filter(Boolean));
    fitFrame();
    themeFrame();
  }

  // Draw the report tabs when the report data or the theme changes.
  function renderReports() {
    const data = state.data;
    if (!data) return;
    const key = theme() + '|' + (reportUi.source || '');
    if (reportUi.key && reportUi.key.data === data && reportUi.key.key === key) return;
    reportUi.key = { data, key };
    const ctx = reportContext(data);
    const views = { sheet: renderSheet, note: renderNote, record: renderRecord };
    const active = document.activeElement;
    const source = active && active.dataset ? active.dataset.source : null;
    const scroll = window.scrollY;
    for (const name in views) {
      const view = $('view-' + name);
      view.classList.remove('rc-placeholder');
      view.replaceChildren(...views[name](ctx).filter(Boolean));
    }
    window.scrollTo(window.scrollX, scroll);
    if (source) {
      const again = document.querySelector('.rc-side-panel [data-source="' + source + '"]');
      if (again) again.focus();
    }
    $('view-full').classList.remove('rc-placeholder');
    renderFull(ctx);
  }

  // Open the Full report tab at a report anchor (section or agent heading).
  function openReportAt(anchor) {
    showTab('full');
    if (!state.data) { reportUi.pending = anchor || null; return; }   // jumps once the report loads
    renderReports();
    if (anchor) scrollFrameTo(anchor);
  }


  // ---- print -----------------------------------------------------------------

  // The finished Run monitor for print: totals, band, feeds, the process map
  // and the stage ledger as whole drawings, then every message and tool call.
  function renderRunPrint() {
    const { kpis, band } = bandItems();
    const row = (items, cls, valueCls) => h('section', { class: cls }, items.map((item) => h('div', {}, [
      h('div', { class: 'rc-label', text: item.label }),
      h('div', { class: valueCls, text: item.value, style: item.color ? 'color: ' + item.color : null })
    ])));
    const map = Object.assign(mapData(), { interactive: false, selected: null });
    const ledger = {
      columns: true, now: elapsed(), label: 'Stage timeline: one bar per stage on a shared minute axis',
      rows: state.included.map((id) => {
        const spec = BY_ID[id];
        const s = state.stages[id] || { status: 'queued', seconds: 0, segments: [], open: null };
        return { id, label: spec.label, tier: TIER[spec.tier], result: result(id), segments: s.segments,
          open: s.status === 'running' ? s.open : null, muted: s.status === 'queued',
          time: s.status === 'done' ? '✓ (' + mss(s.seconds) + ')' : STATE_TEXT[s.status] || '' };
      })
    };
    const feeds = FEEDS.filter((name) => name !== 'Other' || state.feeds[name]).map((name) => {
      const f = state.feeds[name] || { calls: 0, errors: 0 };
      return { cells: [{ class: 'rc-l', text: name }, f.calls ? plural(f.calls, 'call') : 'No calls',
        f.errors ? f.errors + ' failed' : f.calls ? 'OK' : DASH] };
    });
    const log = state.log.map((l) => ({ cells: [{ class: 'rc-l rc-mono', text: logTime(l.t) },
      { class: 'rc-l', text: l.type }, { class: 'rc-l rc-w rc-wrap', text: l.text }] }));
    const drawing = (name, data, title) => h('section', { class: 'rc-p rc-print-full', 'aria-label': title }, [
      h('h2', { text: title }), h('div', { class: 'rc-fig', 'data-figure': name }, [F[name](data, theme())])]);
    return [
      h('div', { class: 'rc-bands' }, [row(kpis, 'rc-kpis', 'rc-kpi-value'), row(band, 'rc-band', 'rc-band-value')]),
      h('section', { class: 'rc-p', 'aria-label': 'Data feeds' }, [h('h2', { text: 'Data feeds' }),
        table(feeds, [{ class: 'rc-l', text: 'Feed' }, 'Retrieved', 'Status'])]),
      drawing('process-map', map, 'Process map'),
      drawing('stage-timeline', ledger, 'Stage timeline'),
      h('section', { class: 'rc-p rc-print-split', 'aria-label': 'Messages and tools' }, [
        h('h2', { text: 'Messages and tools: ' + state.log.length + (state.log.length === 1 ? ' entry' : ' entries') + ', oldest first' }),
        table(log, [{ class: 'rc-l', text: 'Time' }, { class: 'rc-l', text: 'Type' }, { class: 'rc-l', text: 'Message' }]),
        note((startMs() === null ? 'Times since the start of the run. ' : '') + 'Model text unvalidated.')])
    ];
  }

  const TAB_TITLES = { run: 'Run monitor', sheet: 'Tear sheet', note: 'Research note', record: 'Audit record', full: 'Full report' };

  // One tab drawn for print with the same renderers as the screen, in `tabTheme`.
  // Returns a detached element: the tab title, then its modules.
  function renderTab(tab, tabTheme) {
    const before = themeOverride;
    themeOverride = tabTheme || null;
    try {
      const ctx = Object.assign(reportContext(state.data || {}), { print: true });
      const views = { run: renderRunPrint, sheet: renderSheet, note: renderNote, record: renderRecord,
        full: (c) => [reviewBanner(c.verdict)] };
      const nodes = views[tab] ? views[tab](ctx) : [];
      return h('section', { class: 'rc-print-tab rc-print-' + tab, 'data-theme': tabTheme || theme(), 'aria-label': TAB_TITLES[tab] },
        [h('h1', { text: TAB_TITLES[tab] || tab }), ...nodes.filter(Boolean)]);
    } finally {
      themeOverride = before;
    }
  }

  // Values for the print cover and the running footer.
  function printInfo() {
    const data = state.data || {};
    const header = block(data.header) || {};
    const verdict = block(data.verdict) || {};
    const publication = block((block(data.audit_record) || {}).publication) || {};
    return {
      product: header.product || state.product || $('product').textContent,
      ticker: header.ticker || state.info.ticker || '',
      company: header.company && header.company !== header.ticker ? header.company : '',
      date: header.as_of || state.info.analysis_date || '',
      rating: verdict.rating ? ratingText(verdict.rating) : '',
      definition: verdict.definition || '',
      review: Boolean(verdict.review),
      horizon: verdict.horizon || '',
      trader: verdict.trader_action ? cap(verdict.trader_action) : '',
      decision: publication.decision_id || (state.run && state.run.decision_id) || '',
      published: publication.published_at ? utc(publication.published_at) : ''
    };
  }

  function setPrinting(on) { printing = Boolean(on); if (!printing) renderHeader(); }

  // ---- data and connection -------------------------------------------------

  function loadData(tries) {
    fetch('/report/console_data.json', { cache: 'no-store' })
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error('status ' + r.status))))
      .then((data) => { state.data = data; schedule(); })
      .catch(() => { if (tries > 1) setTimeout(() => loadData(tries - 1), 1000); });
  }

  let source = null;
  let retry = 1000;
  function connect() {
    source = new EventSource('/events?after=' + state.lastId);
    source.onopen = () => { state.connection = 'open'; schedule(); };
    source.onmessage = (message) => {
      retry = 1000;
      let event = null;
      try { event = JSON.parse(message.data); } catch (err) { event = null; }
      if (event) applyEvent(event);
    };
    source.onerror = () => {
      source.close();
      source = null;
      // A finished run (or a saved report with no events) has nothing more to send.
      if ((state.run && TERMINAL.includes(state.run.status)) || (state.data && !isRunning())) {
        state.connection = 'closed';
        schedule();
        return;
      }
      state.connection = 'reconnecting';
      schedule();
      setTimeout(connect, retry);
      retry = Math.min(retry * 2, 15000);
    };
  }

  // ---- interaction ---------------------------------------------------------

  const TABS = ['run', 'sheet', 'note', 'full', 'record'];
  function showTab(tab, anchor) {
    if (!TABS.includes(tab)) tab = 'run';
    for (const id of TABS) $('view-' + id).hidden = id !== tab;
    $('tabs').querySelectorAll('button[data-tab]').forEach((b) => {
      b.setAttribute('aria-pressed', b.dataset.tab === tab ? 'true' : 'false');
    });
    try { history.replaceState(null, '', '#' + tab); } catch (err) { /* file or sandboxed page */ }
    const target = anchor ? document.getElementById(anchor) : null;
    if (target) target.scrollIntoView(); else window.scrollTo(0, 0);
    if (tab === 'full') fitFrame();
  }

  function pick(id) {
    if (!BY_ID[id]) return;
    state.picked = id;
    render();
  }

  function setTheme(next) {
    document.documentElement.setAttribute('data-theme', next);
    try { localStorage.setItem('rc-theme', next); } catch (err) { /* storage blocked */ }
    render();
  }

  function wire() {
    $('tabs').addEventListener('click', (e) => {
      const button = e.target.closest('button[data-tab]');
      if (button) showTab(button.dataset.tab);
    });
    const onStage = (e) => {
      const node = e.target.closest && e.target.closest('[data-stage]');
      if (!node) return;
      if (e.type === 'keydown') {
        if (e.key !== 'Enter' && e.key !== ' ') return;
        e.preventDefault();
      }
      pick(node.getAttribute('data-stage'));
    };
    $('map').addEventListener('click', onStage);
    $('map').addEventListener('keydown', onStage);
    $('ledger').addEventListener('click', (e) => {
      const row = e.target.closest('[data-pick]');
      if (row) pick(row.dataset.pick);
    });
    // Every "open in full report" and contents link carries data-anchor;
    // source codes on the tear sheet carry data-source.
    document.querySelector('main').addEventListener('click', (e) => {
      const link = e.target.closest && e.target.closest('[data-anchor]');
      if (link && link.dataset.anchor) { openReportAt(link.dataset.anchor); return; }
      const code = e.target.closest && e.target.closest('[data-source]');
      if (code) { reportUi.source = code.dataset.source; renderReports(); }
    });
    window.addEventListener('resize', fitFrame);
    $('theme-toggle').addEventListener('click', () => setTheme(theme() === 'dark' ? 'light' : 'dark'));
  }

  function start() {
    wire();
    showTab((location.hash || '#run').slice(1));
    render();
    fetch('/api/state', { cache: 'no-store' })
      .then((r) => (r.ok ? r.json() : null))
      .then((info) => { if (info && info.product) { state.product = info.product; schedule(); } })
      .catch(() => {});
    loadData(1);
    connect();
    setInterval(tick, 1000);
  }

  window.RunConsole = {
    applyEvent,
    render,
    showTab,
    openReportAt,
    renderTab,
    printReady,
    printInfo,
    setPrinting,
    get state() { return state; },
    reset() { state = freshState(); render(); }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
