// Standalone SVG figures for the run console. Each FIGURES entry is
// (data, theme) => SVGSVGElement and resolves its own colors from PALETTES,
// so the same drawing works on screen and in a printed or exported page.
(function () {
  'use strict';

  const NS = 'http://www.w3.org/2000/svg';
  const FONT = "'IBM Plex Sans', 'Helvetica Neue', Arial, sans-serif";

  // Theme tokens (same values as console.css) plus team colors.
  const PALETTES = {
    dark: {
      bg: '#0A0F1A', panel: '#0F1726', panel2: '#172133', ink: '#E6EBF2', muted: '#9AA8BC',
      line: '#2A3950', accent: '#E0AC4A', 'on-accent': '#0A0F1A', ok: '#5CC29A', run: '#E0AC4A',
      wire: '#6F819B', idle: '#39495F',
      an: '#3E9BE6', re: '#D07B1E', tr: '#169A7E', ri: '#9B78F0'
    },
    light: {
      bg: '#EEF0F3', panel: '#FFFFFF', panel2: '#F3F5F8', ink: '#10203A', muted: '#55647A',
      line: '#CFD6E0', accent: '#0B3C7D', 'on-accent': '#FFFFFF', ok: '#14734F', run: '#A65F08',
      wire: '#55647A', idle: '#C3CBD7',
      an: '#2F6BFF', re: '#E8553D', tr: '#0B9A9A', ri: '#8A3FD1'
    }
  };

  // Stage group -> team color key. Decision uses the muted ink.
  const TEAM = { analysts: 'an', research: 're', trading: 'tr', risk: 'ri', decision: 'muted' };

  // Shared motion: the live wire is dashed and moves; a running box sweeps.
  const MOTION = '.rc-dash{stroke-dasharray:6 4;animation:rc-dash .8s linear infinite}' +
    '@keyframes rc-dash{to{stroke-dashoffset:-20}}' +
    '.rc-sweep{animation:rc-sweep 1.8s ease-in-out infinite}' +
    '@keyframes rc-sweep{from{transform:translateX(-77px)}to{transform:translateX(128px)}}' +
    '@media (prefers-reduced-motion: reduce){.rc-dash{animation:none}' +
    '.rc-sweep{animation:none;transform:none;width:128px}}';

  let uid = 0;

  function el(name, attrs, parent) {
    const node = document.createElementNS(NS, name);
    for (const key in attrs || {}) {
      if (attrs[key] !== undefined && attrs[key] !== null) node.setAttribute(key, attrs[key]);
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  function text(parent, x, y, value, attrs) {
    const node = el('text', Object.assign({ x, y }, attrs || {}), parent);
    node.textContent = value;
    return node;
  }

  function svgRoot(width, height, label) {
    const svg = el('svg', {
      xmlns: NS, width, height, role: 'img', 'aria-label': label,
      'font-family': FONT, style: 'font-variant-numeric: tabular-nums; display: block'
    });
    el('style', {}, svg).textContent = MOTION;
    return svg;
  }

  function palette(theme) {
    return PALETTES[theme] || PALETTES.dark;
  }

  // m.ss: minutes, then seconds as two digits (272 s -> "4.32").
  function mss(seconds) {
    const s = Math.max(0, Math.round(Number(seconds) || 0));
    return Math.floor(s / 60) + '.' + String(s % 60).padStart(2, '0');
  }

  // ---- process map ---------------------------------------------------------

  // Box positions (top-left of a 128x48 box) in a 1014x362 drawing.
  const MAP_W = 1014;
  const MAP_H = 362;
  const BOX_W = 128;
  const BOX_H = 48;
  const POS = {
    src: [8, 107], mkt: [168, 26], soc: [168, 80], nws: [168, 134], fnd: [168, 188],
    evd: [328, 107], bul: [484, 50], ber: [484, 164], doc: [650, 107], mgr: [810, 107],
    trd: [8, 282], agg: [160, 282], con: [296, 282], neu: [432, 282],
    aud: [590, 282], pm: [734, 282], rep: [878, 282]
  };
  // Team members whose box name is the short name (the team box names the role).
  const SHORT_NAME = new Set(['mkt', 'soc', 'nws', 'fnd', 'bul', 'ber', 'agg', 'con', 'neu']);
  const GROUPS = [
    { id: 'analysts', name: 'Analysts', x: 160, y: 4, w: 144, h: 238, lx: 168, ly: 7 },
    { id: 'research', name: 'Research debate', x: 474, y: 28, w: 472, h: 206, lx: 820, ly: 34 },
    { id: 'trading', name: 'Trading', x: 0, y: 258, w: 144, h: 80, lx: 8, ly: 261 },
    { id: 'risk', name: 'Risk debate', x: 152, y: 258, w: 416, h: 80, lx: 160, ly: 261 },
    { id: 'decision', name: 'Decision', x: 582, y: 258, w: 432, h: 80, lx: 590, ly: 261 }
  ];
  // Wires (in drawing coordinates). A wire is lit once a stage in `to` has
  // started (or finished, for `when: 'done'`) and live while one is running.
  const ANALYSTS = ['mkt', 'soc', 'nws', 'fnd'];
  const WIRES = [
    { d: 'M136 131 H152', to: ANALYSTS, team: 'an' },
    { d: 'M152 50 V212', to: ANALYSTS, team: 'an' },
    { d: 'M152 50 H167', to: ['mkt'], team: 'an' },
    { d: 'M152 104 H167', to: ['soc'], team: 'an' },
    { d: 'M152 158 H167', to: ['nws'], team: 'an' },
    { d: 'M152 212 H167', to: ['fnd'], team: 'an' },
    { d: 'M296 50 H312', to: ['mkt'], when: 'done', team: 'an' },
    { d: 'M296 104 H312', to: ['soc'], when: 'done', team: 'an' },
    { d: 'M296 158 H312', to: ['nws'], when: 'done', team: 'an' },
    { d: 'M296 212 H312', to: ['fnd'], when: 'done', team: 'an' },
    { d: 'M312 50 V212', to: ['evd'], team: 'an' },
    { d: 'M312 131 H327', to: ['evd'], team: 'an' },
    { d: 'M456 131 H548', to: ['bul', 'ber'], team: 're' },
    { d: 'M548 98 V163', to: ['bul', 'ber'], team: 're' },
    { d: 'M548 131 H649', to: ['doc'], team: 're' },
    { d: 'M778 131 H809', to: ['mgr'], team: 're' },
    { d: 'M874 155 V249 H72 V281', to: ['trd'], team: 'tr' },
    { d: 'M136 306 H159', to: ['agg'], team: 'ri' },
    { d: 'M288 306 H295', to: ['con'], team: 'ri' },
    { d: 'M424 306 H431', to: ['neu'], team: 'ri' },
    { d: 'M560 306 H589', to: ['aud'], team: 'muted' },
    { d: 'M718 306 H733', to: ['pm'], team: 'muted' },
    { d: 'M862 306 H877', to: ['rep'], team: 'muted' }
  ];
  const STATE_TEXT = {
    running: 'Running', between: 'Between turns', queued: 'Queued', failed: 'Failed',
    resumed: 'Resumed', excluded: 'Not selected'
  };

  // data: { stages: [{id, label, short, group, status, seconds}], selected,
  //         rounds: {research: {round, of}, risk: {round, of}}, interactive }
  // status: queued | running | between | done | failed | resumed | excluded
  function processMap(data, theme) {
    const c = palette(theme);
    const id = 'rcmap' + (++uid);
    const svg = svgRoot(MAP_W, MAP_H, 'Process map');
    svg.setAttribute('viewBox', '0 0 ' + MAP_W + ' ' + MAP_H);
    const byId = {};
    for (const s of data.stages || []) byId[s.id] = s;
    const status = (sid) => (byId[sid] ? byId[sid].status : 'excluded');
    const started = (sid) => !['queued', 'excluded'].includes(status(sid));

    for (const g of GROUPS) {
      const color = c[TEAM[g.id]];
      el('rect', {
        x: g.x + 0.5, y: g.y + 0.5, width: g.w - 1, height: g.h - 1, rx: 8,
        fill: color, 'fill-opacity': 0.07, stroke: color, 'stroke-opacity': 0.28
      }, svg);
      text(svg, g.lx, g.ly + 12, g.name, { fill: color, 'font-size': 12, 'font-weight': 600 });
    }

    const wires = el('g', { fill: 'none' }, svg);
    for (const w of WIRES) {
      const live = w.when !== 'done' && w.to.some((sid) => status(sid) === 'running');
      const lit = w.when === 'done'
        ? w.to.some((sid) => ['done', 'resumed'].includes(status(sid)))
        : w.to.some(started);
      el('path', {
        d: w.d, class: live ? 'rc-dash' : null, 'stroke-width': live ? 2 : 1.5,
        stroke: live ? c.run : lit ? c[w.team] : c.idle
      }, wires);
    }

    const rounds = data.rounds || {};
    const inLoop = (ids) => ids.some((sid) => ['running', 'between'].includes(status(sid)));
    if (rounds.research && inLoop(['bul', 'ber'])) {
      text(svg, 552, 136, 'Round ' + rounds.research.round + '/' + rounds.research.of,
        { fill: c.run, 'font-size': 12, 'font-weight': 600 });
    }
    if (rounds.risk && inLoop(['agg', 'con', 'neu'])) {
      text(svg, 160, 354, 'Risk round ' + rounds.risk.round + '/' + rounds.risk.of,
        { fill: c.run, 'font-size': 12, 'font-weight': 600 });
    }

    for (const sid in POS) {
      const s = byId[sid] || { id: sid, label: sid, short: sid, group: null, status: 'excluded' };
      const st = s.status;
      const [x, y] = POS[sid];
      const selected = data.selected === sid;
      const team = c[TEAM[s.group] || 'an'];
      const name = SHORT_NAME.has(sid) ? s.short : s.label;
      const waiting = st === 'queued' || st === 'excluded';
      const done = st === 'done';
      const stateText = done ? null : STATE_TEXT[st] || '';
      const g = el('g', { 'data-stage': sid, transform: 'translate(' + x + ',' + y + ')' }, svg);
      if (data.interactive) {
        g.setAttribute('role', 'button');
        g.setAttribute('tabindex', '0');
        g.setAttribute('aria-pressed', selected ? 'true' : 'false');
        g.setAttribute('aria-label', s.label + ', ' + (done ? 'finished in ' + mss(s.seconds) : stateText));
        g.setAttribute('style', 'cursor: pointer; outline: none');
      }
      const clip = el('clipPath', { id: id + '-' + sid }, g);
      el('rect', { width: BOX_W, height: BOX_H }, clip);
      const inner = el('g', { 'clip-path': 'url(#' + id + '-' + sid + ')' }, g);
      el('rect', { width: BOX_W, height: BOX_H, fill: waiting ? c.panel : c.panel2 }, inner);
      text(inner, 7, 17, name, {
        fill: waiting ? c.muted : c.ink, 'font-size': 12, 'font-weight': 600
      });
      if (done) {
        el('path', {
          d: 'M2 6.5l2.6 2.6L10 3', transform: 'translate(7,24)', fill: 'none',
          stroke: c.ok, 'stroke-width': 1.8, 'stroke-linecap': 'square'
        }, inner);
        text(inner, 23, 35, '(' + mss(s.seconds) + ')', { fill: c.ink, 'font-size': 12, 'font-weight': 600 });
      } else {
        text(inner, 7, 35, stateText, {
          fill: st === 'running' || st === 'failed' ? c.run : c.muted, 'font-size': 12
        });
      }
      if (st === 'running') {
        el('rect', { class: 'rc-sweep', x: 0, y: BOX_H - 2, width: 77, height: 2, fill: c.run }, inner);
      }
      const border = selected ? { w: 2, color: c.accent }
        : st === 'running' || st === 'failed' ? { w: 1, color: c.run }
          : waiting ? { w: 1, color: c.idle } : { w: 1, color: team };
      el('rect', {
        x: border.w / 2, y: border.w / 2, width: BOX_W - border.w, height: BOX_H - border.w, rx: 2,
        fill: 'none', stroke: border.color, 'stroke-width': border.w,
        'stroke-dasharray': st === 'excluded' || st === 'failed' ? '4 3' : null
      }, g);
    }
    return svg;
  }

  // ---- stage timeline ------------------------------------------------------

  // Tick step in seconds: 5 minutes, widened so at most 8 ticks show.
  function tickStep(scale) {
    let step = 300;
    while (scale / step > 8) step *= 2;
    return step;
  }

  // Seconds the axis covers: a whole number of tick steps past `now`.
  function timelineScale(now) {
    const span = Math.max(300, (Number(now) || 0) * 1.04);
    const step = tickStep(span);
    return Math.ceil(span / step) * step;
  }

  // The ledger columns drawn beside the bars when data.columns is set (print):
  // stage, model tier and result on the left, time on the right.
  const LEDGER_W = 1000;
  const LEDGER_BARS = [430, 900];   // x range of the bar area

  // data: { rows: [{id, segments: [[start, end]], open: start|null}], now,
  //         scale?, header (px, default 22), rowHeight (px, default 20), width? }
  // x positions are percentages, so the drawing stretches to its box.
  // With data.columns, each row also carries {label, tier, result, time, muted}
  // and the drawing is a fixed 1000 px wide ledger: one complete standalone image.
  function stageTimeline(data, theme) {
    if (data.columns) return stageLedger(data, theme);
    const c = palette(theme);
    const rows = data.rows || [];
    const header = data.header ?? 22;
    const rowH = data.rowHeight ?? 20;
    const now = Number(data.now) || 0;
    const scale = data.scale || timelineScale(now);
    const height = header + rows.length * rowH;
    const svg = svgRoot(data.width || '100%', height, 'Stage timeline');
    const pct = (seconds) => (Math.max(0, Math.min(seconds, scale)) / scale * 100).toFixed(3) + '%';
    const step = tickStep(scale);
    for (let t = 0; t < scale; t += step) {
      el('line', { x1: pct(t), x2: pct(t), y1: header, y2: height, stroke: c.line, 'stroke-width': 1 }, svg);
      text(svg, pct(t), 15, Math.round(t / 60) + 'm', {
        fill: c.muted, 'font-size': 12, 'text-anchor': t === 0 ? 'start' : 'middle'
      });
    }
    rows.forEach((row, i) => {
      const y = header + i * rowH + 5;
      const bars = (row.segments || []).map(([a, b]) => [a, b, c.wire]);
      if (row.open !== null && row.open !== undefined) bars.push([row.open, now, c.run]);
      for (const [a, b, color] of bars) {
        el('rect', { x: pct(a), y, width: pct(Math.max(b, a) - a), height: 9, fill: color }, svg);
        el('rect', { x: pct(a), y, width: 2, height: 9, fill: color }, svg);  // minimum visible width
      }
    });
    el('line', { x1: pct(now), x2: pct(now), y1: header, y2: height, stroke: c.run, 'stroke-width': 1 }, svg);
    return svg;
  }

  // The whole stage ledger as one drawing: columns, then the bars on a shared
  // minute axis (the bars are the live drawing, nested at the bar area).
  function stageLedger(data, theme) {
    const c = palette(theme);
    const rows = data.rows || [];
    const header = 22;
    const rowH = 20;
    const height = header + rows.length * rowH + 1;
    const svg = svgRoot(LEDGER_W, height, data.label || 'Stage timeline');
    svg.setAttribute('viewBox', '0 0 ' + LEDGER_W + ' ' + height);
    const cols = [[0, 'Stage', 'start'], [170, 'Model', 'start'], [236, 'Result', 'start'], [LEDGER_W, 'Time', 'end']];
    for (const [x, name, anchor] of cols) {
      text(svg, x, 15, name, { fill: x ? c.muted : c.ink, 'font-size': 12, 'font-weight': x ? 400 : 600, 'text-anchor': anchor });
    }
    el('line', { x1: 0, x2: LEDGER_W, y1: header - 0.5, y2: header - 0.5, stroke: c.line, 'stroke-width': 1 }, svg);
    rows.forEach((row, i) => {
      const y = header + i * rowH;
      const base = y + 14;
      text(svg, 0, base, row.label || row.id, { fill: row.muted ? c.muted : c.ink, 'font-size': 12 });
      text(svg, 170, base, row.tier || '', { fill: c.muted, 'font-size': 12 });
      text(svg, 236, base, row.result || '', { fill: c.muted, 'font-size': 12 });
      text(svg, LEDGER_W, base, row.time || '', { fill: row.muted ? c.muted : c.ink, 'font-size': 12, 'text-anchor': 'end' });
      el('line', { x1: 0, x2: LEDGER_W, y1: y + rowH - 0.5, y2: y + rowH - 0.5, stroke: c.line, 'stroke-width': 1 }, svg);
    });
    const bars = stageTimeline({ rows, now: data.now, scale: data.scale, header, rowHeight: rowH }, theme);
    bars.setAttribute('x', LEDGER_BARS[0]);
    bars.setAttribute('width', LEDGER_BARS[1] - LEDGER_BARS[0]);
    bars.setAttribute('y', 0);
    bars.removeAttribute('style');
    bars.removeAttribute('role');
    bars.removeAttribute('aria-label');
    svg.appendChild(bars);
    return svg;
  }


  // ---- tear sheet charts -----------------------------------------------------
  // Series take the theme's line colors; every number drawn as text uses ink
  // (or muted for axis labels), never a series color.

  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const isNum = (v) => typeof v === 'number' && isFinite(v);

  function chartRoot(width, height, label) {
    const svg = svgRoot(width, height, label);
    svg.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
    svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
    svg.setAttribute('style', 'font-variant-numeric: tabular-nums; display: block; width: 100%; height: auto');
    return svg;
  }

  // A step of 1, 2 or 5 x 10^n giving about `count` intervals over the span.
  function niceStep(span, count) {
    const raw = span / Math.max(1, count);
    const mag = Math.pow(10, Math.floor(Math.log10(raw || 1)));
    const n = raw / mag;
    return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * mag;
  }

  function extent(values, padShare) {
    const v = values.filter(isNum);
    if (!v.length) return [0, 1];
    let lo = Math.min(...v);
    let hi = Math.max(...v);
    if (lo === hi) { lo -= Math.abs(lo) * 0.1 || 1; hi += Math.abs(hi) * 0.1 || 1; }
    const pad = (hi - lo) * (padShare || 0);
    return [lo - pad, hi + pad];
  }

  function fmtNum(v, digits) {
    return v.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
  }

  // $1.23B, $456.7M, $12.3K; negatives in parentheses.
  function money(v) {
    if (!isNum(v)) return '—';
    const a = Math.abs(v);
    const text = a >= 1e9 ? '$' + fmtNum(a / 1e9, 2) + 'B' : a >= 1e6 ? '$' + fmtNum(a / 1e6, 1) + 'M'
      : a >= 1e3 ? '$' + fmtNum(a / 1e3, 1) + 'K' : '$' + fmtNum(a, 2);
    return v < 0 ? '(' + text + ')' : text;
  }
  const times = (v) => (isNum(v) ? v.toFixed(2) + '×' : '—');

  function monthLabel(iso) {
    const m = /^(\d{4})-(\d{2})/.exec(String(iso || ''));
    return m ? MONTHS[Number(m[2]) - 1] + ' ' + m[1] : String(iso || '');
  }

  // Path through the points, starting a new piece after any missing value.
  function linePath(points) {
    let d = '';
    let pen = false;
    for (const [x, y] of points) {
      if (!isNum(y)) { pen = false; continue; }
      d += (pen ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1);
      pen = true;
    }
    return d;
  }

  // Spread label positions so neighbours are at least `gap` apart, inside [lo, hi].
  function spread(ys, gap, lo, hi) {
    const order = ys.map((y, i) => [y, i]).sort((a, b) => a[0] - b[0]);
    const out = new Array(ys.length);
    let last = -Infinity;
    for (const [y, i] of order) { out[i] = Math.max(y, last + gap); last = out[i]; }
    if (last > hi) {
      let next = hi + gap;
      for (let k = order.length - 1; k >= 0; k--) {
        const i = order[k][1];
        out[i] = Math.min(out[i], next - gap);
        next = out[i];
      }
    }
    return out.map((y) => Math.max(lo, y));
  }

  // data: { series: [{date, close, sma50, sma200, volume}], label? }
  // The svg carries data-x0, data-x1, data-vw and data-n so a page can map a
  // pointer to a session, and an invisible .rc-hover line to move.
  function priceHistory(data, theme) {
    const c = palette(theme);
    const rows = (data.series || []).filter((r) => r && isNum(r.close));
    const W = 760, H = 250, X0 = 44, X1 = 690, Y0 = 8, Y1 = 226;
    const svg = chartRoot(W, H, data.label || 'Daily close with the 50-day and 200-day averages');
    if (!rows.length) return svg;
    const [lo, hi] = extent(rows.flatMap((r) => [r.close, r.sma50, r.sma200]), 0.06);
    const n = rows.length;
    const px = (i) => X0 + (n === 1 ? 0 : i / (n - 1)) * (X1 - X0);
    const py = (v) => Y1 - (v - lo) / (hi - lo) * (Y1 - Y0);
    const step = niceStep(hi - lo, 4);
    for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
      el('line', { x1: X0, x2: X1, y1: py(v).toFixed(1), y2: py(v).toFixed(1), stroke: c.line, 'stroke-width': 1 }, svg);
      text(svg, X0 - 5, py(v) + 4, fmtNum(v, step < 1 ? 1 : 0), { fill: c.muted, 'font-size': 11, 'text-anchor': 'end' });
    }
    let lastX = -Infinity;
    rows.forEach((r, i) => {
      const month = String(r.date).slice(0, 7);
      if (i && month === String(rows[i - 1].date).slice(0, 7)) return;
      if (px(i) - lastX < 44) return;
      lastX = px(i);
      text(svg, px(i), 244, MONTHS[Number(month.slice(5, 7)) - 1] || '', { fill: c.muted, 'font-size': 11, 'text-anchor': 'middle' });
    });
    const vmax = Math.max(0, ...rows.map((r) => (isNum(r.volume) ? r.volume : 0)));
    if (vmax > 0) {
      const d = rows.map((r, i) => (isNum(r.volume) && r.volume > 0
        ? 'M' + px(i).toFixed(1) + ' ' + Y1 + 'V' + (Y1 - r.volume / vmax * 26).toFixed(1) : '')).join('');
      el('path', { d, fill: 'none', stroke: c.idle, 'stroke-width': 2 }, svg);
    }
    el('path', { d: linePath(rows.map((r, i) => [px(i), isNum(r.sma200) ? py(r.sma200) : null])),
      fill: 'none', stroke: c.muted, 'stroke-width': 1.2, 'stroke-dasharray': '4 3' }, svg);
    el('path', { d: linePath(rows.map((r, i) => [px(i), isNum(r.sma50) ? py(r.sma50) : null])),
      fill: 'none', stroke: c.ink, 'stroke-width': 1.2 }, svg);
    el('path', { d: linePath(rows.map((r, i) => [px(i), py(r.close)])),
      fill: 'none', stroke: c.accent, 'stroke-width': 2, 'stroke-linejoin': 'round' }, svg);
    const last = rows[n - 1];
    el('circle', { cx: px(n - 1).toFixed(1), cy: py(last.close).toFixed(1), r: 3.5, fill: c.accent }, svg);
    text(svg, 696, py(last.close) + 4, fmtNum(last.close, 2), { fill: c.ink, 'font-size': 11, 'font-weight': 600 });
    el('line', { class: 'rc-hover', x1: X1, x2: X1, y1: Y0, y2: Y1, stroke: c.muted, 'stroke-width': 1, opacity: 0 }, svg);
    svg.setAttribute('data-x0', X0);
    svg.setAttribute('data-x1', X1);
    svg.setAttribute('data-vw', W);
    svg.setAttribute('data-n', n);
    return svg;
  }

  // data: { periods: [{period_end, values: {revenue, gross_profit, operating_income}}] }
  const QUARTER_SERIES = [
    { key: 'revenue', label: 'Revenue', color: 'accent' },
    { key: 'gross_profit', label: 'Gross profit', color: 'wire' },
    { key: 'operating_income', label: 'Operating income', color: 'idle' }
  ];
  function quarterlyResults(data, theme) {
    const c = palette(theme);
    const periods = data.periods || [];
    const W = 560, H = 210, X0 = 44, X1 = 552, Y0 = 26, Y1 = 186;
    const svg = chartRoot(W, H, 'Quarterly revenue, gross profit and operating income, USD millions');
    let lx = X0;
    for (const s of QUARTER_SERIES) {
      el('rect', { x: lx, y: 6, width: 10, height: 10, fill: c[s.color] }, svg);
      text(svg, lx + 14, 15, s.label, { fill: c.ink, 'font-size': 11 });
      lx += 24 + s.label.length * 6.2;
    }
    if (!periods.length) return svg;
    const values = periods.flatMap((p) => QUARTER_SERIES.map((s) => (p.values || {})[s.key] / 1e6));
    let [lo, hi] = extent(values.concat([0]), 0);
    hi += (hi - lo) * 0.12;
    const py = (v) => Y1 - (v - lo) / (hi - lo) * (Y1 - Y0);
    const step = niceStep(hi - lo, 4);
    for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
      el('line', { x1: X0, x2: X1, y1: py(v).toFixed(1), y2: py(v).toFixed(1), stroke: c.line, 'stroke-width': 1 }, svg);
      text(svg, X0 - 5, py(v) + 4, fmtNum(v, 0), { fill: c.muted, 'font-size': 11, 'text-anchor': 'end' });
    }
    const slot = (X1 - X0) / periods.length;
    const bar = Math.min(26, (slot - 16) / QUARTER_SERIES.length);
    periods.forEach((p, i) => {
      const x = X0 + i * slot + (slot - bar * QUARTER_SERIES.length) / 2;
      QUARTER_SERIES.forEach((s, k) => {
        const v = (p.values || {})[s.key];
        if (!isNum(v)) return;
        const m = v / 1e6;
        const top = Math.min(py(m), py(0));
        el('rect', { x: (x + k * bar).toFixed(1), y: top.toFixed(1), width: (bar - 2).toFixed(1),
          height: Math.max(1, Math.abs(py(m) - py(0))).toFixed(1), fill: c[s.color] }, svg);
        if (k === 0) {
          text(svg, x + bar / 2 - 1, top - 4, fmtNum(m, 1), { fill: c.ink, 'font-size': 10, 'text-anchor': 'middle' });
        }
      });
      text(svg, X0 + i * slot + slot / 2, 202, monthLabel(p.period_end), { fill: c.muted, 'font-size': 11, 'text-anchor': 'middle' });
    });
    el('line', { x1: X0, x2: X1, y1: py(0).toFixed(1), y2: py(0).toFixed(1), stroke: c.wire, 'stroke-width': 1 }, svg);
    return svg;
  }

  // data: { levels: [{label, value, kind: 'close' | 'level' | 'scenario'}] }
  // A vertical price track: markers at their true height, labels spread apart.
  function priceReferences(data, theme) {
    const c = palette(theme);
    const levels = (data.levels || []).filter((l) => isNum(l.value));
    const W = 360, H = Math.max(180, levels.length * 17 + 24), TX = 92, Y0 = 12, Y1 = H - 12;
    const svg = chartRoot(W, H, 'Price references on one scale, with the completed close marked');
    if (!levels.length) return svg;
    const [lo, hi] = extent(levels.map((l) => l.value), 0.04);
    const py = (v) => Y1 - (v - lo) / (hi - lo) * (Y1 - Y0);
    el('line', { x1: TX, x2: TX, y1: Y0, y2: Y1, stroke: c.line, 'stroke-width': 2 }, svg);
    const ys = levels.map((l) => py(l.value));
    const at = spread(ys, 15, Y0 + 4, Y1 + 4);
    levels.forEach((l, i) => {
      const close = l.kind === 'close';
      el('path', { d: 'M' + (TX + 5) + ' ' + ys[i].toFixed(1) + 'L' + (TX + 14) + ' ' + at[i].toFixed(1) + 'H' + (TX + 18),
        fill: 'none', stroke: c.line, 'stroke-width': 1 }, svg);
      if (l.kind === 'scenario') {
        el('rect', { x: TX - 3.5, y: (ys[i] - 3.5).toFixed(1), width: 7, height: 7, fill: c.panel, stroke: c.wire,
          'stroke-width': 1.5, transform: 'rotate(45 ' + TX + ' ' + ys[i].toFixed(1) + ')' }, svg);
      } else {
        el('circle', { cx: TX, cy: ys[i].toFixed(1), r: close ? 5 : 3.5, fill: close ? c.accent : c.wire }, svg);
      }
      text(svg, TX - 10, at[i] + 4, fmtNum(l.value, 2), {
        fill: c.ink, 'font-size': 11, 'text-anchor': 'end', 'font-weight': close ? 600 : 400 });
      text(svg, TX + 22, at[i] + 4, l.label, { fill: close ? c.ink : c.muted, 'font-size': 11, 'font-weight': close ? 600 : 400 });
    });
    return svg;
  }

  // data: { items: [{label, value, kind: 'equity' | 'asset' | 'obligation'}] } amounts in USD
  function capitalStructure(data, theme) {
    const c = palette(theme);
    const items = (data.items || []).filter((i) => isNum(i.value));
    const W = 440, ROW = 24, H = Math.max(40, items.length * ROW + 10), LX = 164, BX = 172, BW = 190;
    const svg = chartRoot(W, H, 'Capital structure amounts on one scale, USD');
    const max = Math.max(1, ...items.map((i) => Math.abs(i.value)));
    const color = { equity: c.accent, asset: c.ok, obligation: c.run };
    items.forEach((item, k) => {
      const y = 6 + k * ROW;
      text(svg, LX, y + 13, item.label, { fill: c.muted, 'font-size': 11, 'text-anchor': 'end' });
      const w = Math.max(1, Math.abs(item.value) / max * BW);
      el('rect', { x: BX, y: y + 3, width: w.toFixed(1), height: 12, fill: color[item.kind] || c.wire }, svg);
      text(svg, BX + w + 6, y + 13, money(item.value), { fill: c.ink, 'font-size': 11, 'font-weight': 600 });
    });
    return svg;
  }

  // data: { rows: [{label, multiple, range: [low, high] | null}] }
  function evByDebt(data, theme) {
    const c = palette(theme);
    const rows = (data.rows || []).filter((r) => isNum(r.multiple));
    const W = 560, ROW = 30, H = rows.length * ROW + 34, LX = 196, BX = 204, BW = 280;
    const svg = chartRoot(W, H, 'Enterprise value over trailing revenue, by obligation perimeter');
    const max = Math.max(1, ...rows.flatMap((r) => [r.multiple].concat(r.range || []).filter(isNum))) * 1.05;
    const px = (v) => BX + v / max * BW;
    rows.forEach((r, k) => {
      const y = 8 + k * ROW;
      text(svg, LX, y + 13, r.label, { fill: c.muted, 'font-size': 11, 'text-anchor': 'end' });
      el('rect', { x: BX, y: y + 4, width: (px(r.multiple) - BX).toFixed(1), height: 12, fill: c.wire }, svg);
      const range = (r.range || []).filter(isNum);
      let end = px(r.multiple);
      if (range.length === 2) {
        const [a, b] = [Math.min(...range), Math.max(...range)];
        el('path', { d: 'M' + px(a).toFixed(1) + ' ' + (y + 1) + 'v18M' + px(a).toFixed(1) + ' ' + (y + 10) + 'H' +
          px(b).toFixed(1) + 'M' + px(b).toFixed(1) + ' ' + (y + 1) + 'v18', fill: 'none', stroke: c.ink, 'stroke-width': 1.2 }, svg);
        end = Math.max(end, px(b));
      }
      text(svg, end + 6, y + 14, times(r.multiple), { fill: c.ink, 'font-size': 11, 'font-weight': 600 });
    });
    const ly = H - 12;
    el('rect', { x: BX, y: ly - 9, width: 12, height: 10, fill: c.wire }, svg);
    text(svg, BX + 16, ly, 'Trailing revenue', { fill: c.muted, 'font-size': 11 });
    el('path', { d: 'M' + (BX + 128) + ' ' + (ly - 9) + 'v10M' + (BX + 128) + ' ' + (ly - 4) + 'h14M' + (BX + 142) + ' ' + (ly - 9) + 'v10',
      fill: 'none', stroke: c.ink, 'stroke-width': 1.2 }, svg);
    text(svg, BX + 148, ly, 'Guided revenue range', { fill: c.muted, 'font-size': 11 });
    return svg;
  }

  // data: { rows: [{quarter_end, multiple}], statistics: {low, median, high, count}, current: {multiple} }
  // The quarterly series with its median, then a range track placing the current multiple.
  function valuationHistory(data, theme) {
    const c = palette(theme);
    const rows = (data.rows || []).filter((r) => isNum(r.multiple));
    const stats = data.statistics || {};
    const now = (data.current || {}).multiple;
    const W = 380, H = 196, X0 = 38, X1 = 300, Y0 = 10, Y1 = 112;
    const svg = chartRoot(W, H, 'Own valuation history: quarterly multiples, median and the current multiple');
    const [lo, hi] = extent(rows.map((r) => r.multiple).concat([now, stats.median]), 0.1);
    const n = rows.length;
    const px = (i) => X0 + (n <= 1 ? 0 : i / (n - 1)) * (X1 - X0);
    const py = (v) => Y1 - (v - lo) / (hi - lo) * (Y1 - Y0);
    const step = niceStep(hi - lo, 3);
    for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
      el('line', { x1: X0, x2: X1 + 24, y1: py(v).toFixed(1), y2: py(v).toFixed(1), stroke: c.line, 'stroke-width': 1 }, svg);
      text(svg, X0 - 5, py(v) + 4, fmtNum(v, 0) + '×', { fill: c.muted, 'font-size': 11, 'text-anchor': 'end' });
    }
    if (isNum(stats.median)) {
      el('line', { x1: X0, x2: X1 + 24, y1: py(stats.median).toFixed(1), y2: py(stats.median).toFixed(1),
        stroke: c.muted, 'stroke-dasharray': '2 3', 'stroke-width': 1 }, svg);
    }
    if (n) {
      el('path', { d: linePath(rows.map((r, i) => [px(i), py(r.multiple)])), fill: 'none', stroke: c.wire, 'stroke-width': 1.5 }, svg);
      rows.forEach((r, i) => el('circle', { cx: px(i).toFixed(1), cy: py(r.multiple).toFixed(1), r: 2.5, fill: c.wire }, svg));
      text(svg, X0, 128, String(rows[0].quarter_end || '').slice(0, 7), { fill: c.muted, 'font-size': 11 });
      text(svg, X1, 128, String(rows[n - 1].quarter_end || '').slice(0, 7), { fill: c.muted, 'font-size': 11, 'text-anchor': 'end' });
    }
    if (isNum(now)) {
      el('circle', { cx: X1 + 24, cy: py(now).toFixed(1), r: 4.5, fill: c.accent }, svg);
      text(svg, X1 + 32, py(now) + 4, 'Now ' + times(now), { fill: c.ink, 'font-size': 11, 'font-weight': 600 });
    }
    // Range track: low to high of the series, median tick, current marker.
    if (isNum(stats.low) && isNum(stats.high)) {
      const [a, b] = extent([stats.low, stats.high, now], 0.04);
      const tx = (v) => X0 + (v - a) / (b - a) * (W - X0 - 30);
      const ty = 160;
      el('line', { x1: tx(stats.low).toFixed(1), x2: tx(stats.high).toFixed(1), y1: ty, y2: ty, stroke: c.idle,
        'stroke-width': 6, 'stroke-linecap': 'butt' }, svg);
      if (isNum(stats.median)) {
        el('line', { x1: tx(stats.median).toFixed(1), x2: tx(stats.median).toFixed(1), y1: ty - 8, y2: ty + 8, stroke: c.ink, 'stroke-width': 1.5 }, svg);
        text(svg, tx(stats.median), ty - 12, 'Median ' + times(stats.median), { fill: c.ink, 'font-size': 11, 'text-anchor': 'middle' });
      }
      if (isNum(now)) el('circle', { cx: tx(now).toFixed(1), cy: ty, r: 5, fill: c.accent, stroke: c.panel, 'stroke-width': 1.5 }, svg);
      text(svg, tx(stats.low), ty + 20, 'Low ' + times(stats.low), { fill: c.muted, 'font-size': 11, 'text-anchor': 'start' });
      text(svg, tx(stats.high), ty + 20, 'High ' + times(stats.high), { fill: c.muted, 'font-size': 11, 'text-anchor': 'end' });
    }
    return svg;
  }

  window.FIGURES = {
    'process-map': processMap,
    'stage-timeline': stageTimeline,
    'price-history': priceHistory,
    'quarterly-results': quarterlyResults,
    'price-references': priceReferences,
    'capital-structure': capitalStructure,
    'ev-by-debt': evByDebt,
    'valuation-history': valuationHistory,
    PALETTES,
    TEAM,
    mss,
    money,
    timelineScale
  };
})();
