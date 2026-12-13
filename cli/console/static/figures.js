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

  // data: { rows: [{id, segments: [[start, end]], open: start|null}], now,
  //         scale?, header (px, default 22), rowHeight (px, default 20), width? }
  // x positions are percentages, so the drawing stretches to its box.
  function stageTimeline(data, theme) {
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

  window.FIGURES = {
    'process-map': processMap,
    'stage-timeline': stageTimeline,
    PALETTES,
    TEAM,
    mss,
    timelineScale
  };
})();
