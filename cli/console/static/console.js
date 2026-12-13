// Run console front end: applies /events to a run state and draws the Run monitor.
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
      latestAgent: null, current: null, picked: null, data: null, product: null, info: {}, live: {},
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
          addLog(t, 'System', 'Rating is Review: no actionable rating was established');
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
      case 'report':
        state.reports.add(d.section);
        addLog(t, 'Report', 'Filed ' + d.section);
        break;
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
    if (id === 'pm' && ratingOf(verdict)) return titleCase(ratingOf(verdict));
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

  const theme = () => document.documentElement.getAttribute('data-theme') || 'dark';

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
    document.title = (ticker ? ticker + ' ' : '') + 'Run console';
  }

  function cells(target, items, cls, valueCls) {
    target.replaceChildren(...items.map((item) => h('div', { class: cls }, [
      h('div', { class: 'rc-label', text: item.label }),
      h('div', { class: valueCls, text: item.value, style: item.color ? 'color: ' + item.color : null })
    ])));
  }

  function renderBands() {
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
    cells($('kpis'), [
      { label: 'Elapsed', value: state.lastId ? clock(elapsed()) : DASH },
      { label: 'Stages', value: done + ' / ' + included.length },
      { label: 'Reports', value: filed + ' / ' + withReport.length },
      { label: 'Model calls', value: num(calls) === null ? DASH : String(calls) },
      { label: 'Tool calls', value: num(stats.tool_calls) === null ? DASH : String(stats.tool_calls) },
      { label: 'Tokens in', value: kilo(tokensIn, 0) },
      { label: 'Tokens out', value: kilo(tokensOut, 1) }
    ], '', 'rc-kpi-value');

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
    const rating = ratingOf(verdict) ? titleCase(ratingOf(verdict)) : null;
    cells($('band'), [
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
    ], '', 'rc-band-value');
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
        head = titleCase(ratingOf(verdict));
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
      if (state.latestAgent) {
        body = clip(state.latestAgent, 420);
        note = 'Latest model text in the run, unvalidated. Written turns appear whole, when each is finished.';
      }
    }
    $('sel-name').textContent = spec.label;
    $('sel-status').textContent = st === 'done' ? 'Finished (' + mss(s.seconds) + ')' : STATE_TEXT[st] || '';
    $('sel-head').textContent = head;
    $('sel-body').textContent = body;
    $('sel-note').textContent = note;
    const read = $('sel-read');
    read.hidden = !(anchor && st === 'done');
    read.dataset.anchor = anchor || '';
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
    else if (run && run.status === 'review') { text = 'Complete, rating Review'; color = 'var(--run)'; }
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
    renderBands();
    renderMap();
    renderSelected();
    renderFeeds();
    renderLedger();
    renderLog();
    renderFooter();
    const button = $('theme-toggle');
    button.textContent = theme() === 'dark' ? 'Light theme' : 'Dark theme';
  }

  // Once a second while running: the clock and the live bars.
  function tick() {
    if (!isRunning() || pending) return;
    const value = $('kpis').querySelector('.rc-kpi-value');  // Elapsed is the first total
    if (value) value.textContent = clock(elapsed());
    renderTimeline();
  }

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
    $('sel-read').addEventListener('click', () => showTab('full', $('sel-read').dataset.anchor));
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
    get state() { return state; },
    reset() { state = freshState(); render(); }
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
