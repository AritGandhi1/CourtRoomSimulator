/* Live belief graph: one step line per fact, drawn up to the line being played. Plain SVG. */
'use strict';

const BeliefChart = (() => {
  // categorical slots in a fixed order (checked for colour-blind separation)
  const COLORS = ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#008300', '#7a5cc4', '#8c6d46'];
  const NS = 'http://www.w3.org/2000/svg';
  let box, svg, tip, legend, tableEl, data = null, focus = null, onSeek = null;

  function el(tag, attrs = {}, parent) {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }

  function init(opts) {
    box = document.getElementById('chartBox');
    svg = document.getElementById('chart');
    tip = document.getElementById('chartTip');
    legend = document.getElementById('graphLegend');
    tableEl = document.getElementById('chartTable');
    onSeek = opts.onSeek;
    window.addEventListener('resize', () => data && draw(data.cur));
  }

  /** show: the loaded show; beliefAt[i]: beliefs after line i. */
  function load(show, beliefAt) {
    data = { show, beliefAt, cur: -1 };
    focus = null;
    legend.innerHTML = show.facts.map((f, k) => `<button class="lg-item" data-fact="${f.id}" title="${escapeHTML(f.description)}">
        <i style="background:${COLORS[k % COLORS.length]}"></i><b>${f.id}</b><span>${escapeHTML(shorten(f.description, 46))}</span></button>`).join('');
    legend.querySelectorAll('.lg-item').forEach(b => b.addEventListener('click', () => {
      focus = focus === b.dataset.fact ? null : b.dataset.fact;
      legend.querySelectorAll('.lg-item').forEach(x => x.classList.toggle('dim', !!focus && x.dataset.fact !== focus));
      draw(data.cur);
    }));
  }

  const colorOf = (show, id) => COLORS[Math.max(0, show.facts.findIndex(f => f.id === id)) % COLORS.length];

  function draw(cur) {
    if (!data || !box || box.offsetParent === null) { if (data) data.cur = cur; return; }
    data.cur = cur;
    const { show, beliefAt } = data;
    const N = show.lines.length;
    const W = Math.max(320, box.clientWidth), Hh = 270;
    const m = { l: 40, r: 132, t: 26, b: 26 };
    const pw = W - m.l - m.r, ph = Hh - m.t - m.b;
    const x = i => m.l + ((i + 1) / N) * pw;          // i = -1 is the start (before any line)
    const y = v => m.t + (1 - v / 100) * ph;
    svg.setAttribute('viewBox', `0 0 ${W} ${Hh}`);
    svg.setAttribute('width', W);
    svg.setAttribute('height', Hh);
    svg.innerHTML = '';

    // phase bands
    show.phases.forEach((p, k) => {
      const x0 = x(p.start - 1), x1 = x(p.end);
      const band = el('rect', { x: x0, y: m.t, width: Math.max(0, x1 - x0), height: ph, fill: k % 2 ? '#ffffff' : '#f8f6f1', class: 'band' }, svg);
      band.addEventListener('click', () => onSeek && onSeek(p.start));
      if (x1 - x0 > 34) {
        const t = el('text', { x: (x0 + x1) / 2, y: m.t - 9, 'text-anchor': 'middle', class: 'band-label' }, svg);
        t.textContent = fit(p.name, (x1 - x0) / 6.2);
      }
    });
    // grid and axis
    [0, 25, 50, 75, 100].forEach(v => {
      el('line', { x1: m.l, x2: m.l + pw, y1: y(v), y2: y(v), class: 'grid' }, svg);
      const t = el('text', { x: m.l - 7, y: y(v) + 4, 'text-anchor': 'end', class: 'axis' }, svg);
      t.textContent = v + '%';
    });
    const th = show.threshold || 70;
    el('line', { x1: m.l, x2: m.l + pw, y1: y(th), y2: y(th), class: 'threshold' }, svg);
    const tl = el('text', { x: m.l + 4, y: y(th) - 5, class: 'threshold-label' }, svg);
    tl.textContent = `Proof threshold ${th}%`;

    const valueAt = (i, f) => (i < 0 ? show.initial[f] : beliefAt[i][f]) ?? 50;
    const path = (f, upto) => {
      let d = `M${x(-1)} ${y(valueAt(-1, f))}`, prev = valueAt(-1, f);
      for (let i = 0; i <= upto; i++) {
        const v = valueAt(i, f);
        if (v !== prev) { d += ` H${x(i - 1) + (x(i) - x(i - 1)) * 0.5} V${y(v)}`; prev = v; }
      }
      return d + ` H${x(upto)}`;
    };
    const ghost = document.getElementById('optGhost').checked;
    const ends = [];
    show.facts.forEach(f => {
      const c = colorOf(show, f.id);
      const faded = focus && focus !== f.id;
      if (ghost) el('path', { d: path(f.id, N - 1), stroke: c, class: 'ghost', opacity: faded ? .12 : .35 }, svg);
      if (cur >= -1) {
        el('path', { d: path(f.id, Math.max(cur, -1)), stroke: c, class: 'series', opacity: faded ? .15 : 1 }, svg);
        // markers where the belief moved
        let prev = valueAt(-1, f.id);
        for (let i = 0; i <= cur; i++) {
          const v = valueAt(i, f.id);
          if (v !== prev) {
            const mk = el('circle', { cx: x(i - 1) + (x(i) - x(i - 1)) * 0.5, cy: y(v), r: 4, fill: c, class: 'marker', opacity: faded ? .15 : 1 }, svg);
            mk.addEventListener('click', ev => { ev.stopPropagation(); onSeek && onSeek(i); });
            prev = v;
          }
        }
        ends.push({ f: f.id, v: valueAt(cur, f.id), c, faded });
      }
    });
    // cursor and end labels
    if (cur >= 0) {
      el('line', { x1: x(cur), x2: x(cur), y1: m.t, y2: m.t + ph, class: 'cursor' }, svg);
      ends.forEach(e => el('circle', { cx: x(cur), cy: y(e.v), r: 4.5, fill: e.c, class: 'end-dot', opacity: e.faded ? .2 : 1 }, svg));
    }
    const labels = ends.slice().sort((a, b) => b.v - a.v).map(e => ({ ...e, ly: y(e.v) }));
    for (let k = 1; k < labels.length; k++) if (labels[k].ly - labels[k - 1].ly < 13) labels[k].ly = labels[k - 1].ly + 13;
    const overflow = labels.length ? labels[labels.length - 1].ly - (m.t + ph) : 0;
    if (overflow > 0) labels.forEach(l => { l.ly -= overflow; });
    labels.forEach(l => {
      const lx = m.l + pw + 8;
      el('line', { x1: lx - 6, x2: lx - 1, y1: l.ly - 4, y2: l.ly - 4, stroke: l.c, 'stroke-width': 2 }, svg);
      const t = el('text', { x: lx + 2, y: l.ly, class: 'end-label', opacity: l.faded ? .35 : 1 }, svg);
      t.textContent = `${l.f} ${l.v.toFixed(1)}%`;
    });

    // hover layer: crosshair and tooltip, click to jump
    const hover = el('rect', { x: m.l, y: m.t, width: pw, height: ph, fill: 'transparent', class: 'hover' }, svg);
    const cross = el('line', { y1: m.t, y2: m.t + ph, class: 'crosshair', opacity: 0 }, svg);
    const idxAt = ev => {
      const r = svg.getBoundingClientRect();
      const px = (ev.clientX - r.left) * (W / r.width);
      return Math.max(0, Math.min(N - 1, Math.round(((px - m.l) / pw) * N - 1)));
    };
    hover.addEventListener('mousemove', ev => {
      const i = idxAt(ev), line = show.lines[i];
      cross.setAttribute('x1', x(i)); cross.setAttribute('x2', x(i)); cross.setAttribute('opacity', 1);
      const rows = show.facts.map(f => `<div class="tt-row"><i style="background:${colorOf(show, f.id)}"></i><span>${f.id}</span><b>${valueAt(i, f.id).toFixed(1)}%</b></div>`).join('');
      tip.innerHTML = `<div class="tt-head">Line ${i + 1} · ${escapeHTML(line.phase)}</div><div class="tt-sub">${escapeHTML(line.kind === 'note' ? 'Court record' : line.speaker)}</div>${rows}<div class="tt-foot">${i <= cur ? 'Click to jump here' : 'Not heard yet · click to jump'}</div>`;
      tip.classList.remove('hidden');
      const br = box.getBoundingClientRect();
      let left = ev.clientX - br.left + 14;
      if (left + 200 > br.width) left = ev.clientX - br.left - 214;
      tip.style.left = left + 'px';
      tip.style.top = Math.max(0, ev.clientY - br.top - 20) + 'px';
    });
    hover.addEventListener('mouseleave', () => { tip.classList.add('hidden'); cross.setAttribute('opacity', 0); });
    hover.addEventListener('click', ev => onSeek && onSeek(idxAt(ev)));

    drawTable(cur);
  }

  function drawTable(cur) {
    if (!tableEl || tableEl.classList.contains('hidden') || !data) return;
    const { show } = data;
    const rows = [];
    show.lines.forEach(l => {
      if (l.i > cur) return;
      l.changes.forEach(c => rows.push(`<tr><td>${l.i + 1}</td><td>${escapeHTML(l.phase)}</td><td>${escapeHTML(shorten(l.text.split('.')[0], 60))}</td><td>${c.fact}</td><td>${c.from.toFixed(1)}%</td><td>${c.to.toFixed(1)}%</td><td>${c.to >= c.from ? '▲ +' : '▼ '}${(c.to - c.from).toFixed(1)}</td></tr>`));
    });
    tableEl.innerHTML = rows.length
      ? `<table><thead><tr><th>Line</th><th>Phase</th><th>Event</th><th>Fact</th><th>Before</th><th>After</th><th>Change</th></tr></thead><tbody>${rows.join('')}</tbody></table>`
      : '<p class="muted small">No belief has changed yet.</p>';
  }

  function shorten(s, n) { s = String(s || ''); return s.length > n ? s.slice(0, n - 1) + '…' : s; }
  function fit(s, n) { return shorten(s, Math.max(3, Math.floor(n))); }
  function escapeHTML(s) { return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }

  return { init, load, draw, drawTable, COLORS, colorOf };
})();
