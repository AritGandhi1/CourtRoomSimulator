/* The courtroom scene: room, furniture, people at their stations, hanging lamps and the spotlight.
   All sizes are in "cqw" (1% of the stage width); the stage is 100 x 56.25 of them (16:9). */
'use strict';

const Room = (() => {
  const H = 56.25;
  // x: centre, bottom: where the furniture ends, fw/fh: furniture size, pw: portrait width
  const STATIONS = {
    judge:        { x: 50,   bottom: 25,   fw: 36, fh: 9,   pw: 11,  furn: 'bench',  lamp: true },
    clerk:        { x: 50,   bottom: 36.5, fw: 17, fh: 4.8, pw: 6.6, furn: 'desk',   lamp: false },
    investigator: { x: 16.5, bottom: 35,   fw: 10, fh: 8,   pw: 8.4, furn: 'lectern', lamp: true },
    witness:      { x: 82,   bottom: 34.5, fw: 14, fh: 9,   pw: 8.4, furn: 'box',    lamp: true },
    plaintiff:    { x: 31,   bottom: 52.5, fw: 22, fh: 6.5, pw: 9.4, furn: 'table',  lamp: true },
    defence:      { x: 69,   bottom: 52.5, fw: 22, fh: 6.5, pw: 9.4, furn: 'table',  lamp: true },
    pparty:       { x: 10.5, bottom: 53.6, fw: 13, fh: 5,   pw: 7,   furn: 'smalldesk', lamp: false },
    dparty:       { x: 89.5, bottom: 53.6, fw: 13, fh: 5,   pw: 7,   furn: 'smalldesk', lamp: false },
  };
  const figH = s => s.pw * 1.2;
  const showPart = 0.74;                                   // share of the portrait above the furniture
  const stationTop = s => s.bottom - s.fh - figH(s) * showPart;
  const figCentreY = s => stationTop(s) + figH(s) * 0.42;

  let els = {}, people = {}, current = { seat: null, witness: null };

  function svgEl(tag, attrs = {}, parent) {
    const e = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (parent) parent.appendChild(e);
    return e;
  }

  // ---------------------------------------------------------------- the room behind everyone
  function drawRoom(svg) {
    svg.innerHTML = `
      <defs>
        <linearGradient id="wallG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbf7ef"/><stop offset="1" stop-color="#f3eadb"/></linearGradient>
        <linearGradient id="floorG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#efe5d3"/><stop offset="1" stop-color="#f7f1e6"/></linearGradient>
        <linearGradient id="glassG" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#eef6fd"/><stop offset="1" stop-color="#dcebf8"/></linearGradient>
        <linearGradient id="rayG" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".55"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>
        <linearGradient id="carpetG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ead2cc"/><stop offset="1" stop-color="#f1ddd7"/></linearGradient>
      </defs>
      <rect x="0" y="0" width="100" height="26.5" fill="url(#wallG)"/>
      <rect x="0" y="0" width="100" height="1.1" fill="#eadfc9"/>
      ${[12.5, 25, 37.5, 62.5, 75, 87.5].map(x => `<rect x="${x - .35}" y="1.1" width=".7" height="16" fill="#efe5d2"/>`).join('')}
      ${[[3, 10], [90, 97]].map(([a, b]) => `
        <path d="M${a} 18 L${a} 7 Q${(a + b) / 2} 2.2 ${b} 7 L${b} 18 Z" fill="url(#glassG)" stroke="#d6c39e" stroke-width=".45"/>
        <line x1="${(a + b) / 2}" y1="3.6" x2="${(a + b) / 2}" y2="18" stroke="#d6c39e" stroke-width=".3"/>
        <line x1="${a}" y1="11.5" x2="${b}" y2="11.5" stroke="#d6c39e" stroke-width=".3"/>
        <rect x="${a - .6}" y="18" width="${b - a + 1.2}" height=".8" rx=".2" fill="#e2d1b0"/>`).join('')}
      <path d="M10 7 L24 26.5 L18 26.5 L3 9 Z" fill="url(#rayG)" opacity=".7"/>
      <path d="M90 7 L76 26.5 L82 26.5 L97 9 Z" fill="url(#rayG)" opacity=".7" transform="scale(1,1)"/>
      <g id="clock" transform="translate(72 8.5)">
        <circle r="2.3" fill="#ffffff" stroke="#cdb48a" stroke-width=".35"/>
        ${Array.from({ length: 12 }, (_, i) => `<line x1="0" y1="-1.9" x2="0" y2="-1.6" stroke="#9c8660" stroke-width=".18" transform="rotate(${i * 30})"/>`).join('')}
        <line id="clockH" x1="0" y1="0" x2="0" y2="-1.05" stroke="#5b4a33" stroke-width=".28" stroke-linecap="round"/>
        <line id="clockM" x1="0" y1="0" x2="0" y2="-1.6" stroke="#5b4a33" stroke-width=".18" stroke-linecap="round"/>
        <circle r=".2" fill="#5b4a33"/>
      </g>
      <g transform="translate(28 8.5)" opacity=".9">
        <rect x="-3.4" y="-2.6" width="6.8" height="5.2" rx=".3" fill="#fffdf8" stroke="#d6c39e" stroke-width=".3"/>
        <text x="0" y="-.6" text-anchor="middle" font-size="1.05" fill="#8a6a3a" font-family="Georgia,serif">COURT</text>
        <text x="0" y="1.0" text-anchor="middle" font-size=".8" fill="#a48a62" font-family="Georgia,serif">ROOM No. 1</text>
      </g>
      <rect x="44.6" y="3.6" width="10.8" height="15" rx="2.2" fill="#c99d70"/>
      <rect x="45.6" y="4.6" width="8.8" height="12.5" rx="1.6" fill="#d5ab7f"/>
      ${[47.2, 50, 52.8].map(x => [7, 10, 13].map(y => `<circle cx="${x}" cy="${y}" r=".28" fill="#b88a5d"/>`).join('')).join('')}
      <g transform="translate(50 2.6)">
        <circle r="0" fill="none"/>
      </g>
      <g transform="translate(37 10)" opacity=".95">
        <circle r="3" fill="#f6ecd8" stroke="#d6bf91" stroke-width=".35"/>
        <path d="M0 -2 V1.8 M-1.3 1.8 H1.3 M-2 -1.1 H2 M-1.5 -1.1 L-2.3 .5 H-.7 Z M1.5 -1.1 L.7 .5 H2.3 Z" stroke="#a6844f" stroke-width=".22" fill="none" stroke-linejoin="round"/>
      </g>
      <g transform="translate(63 10)" opacity=".95">
        <circle r="3" fill="#f6ecd8" stroke="#d6bf91" stroke-width=".35"/>
        <path d="M-1.6 -1.8 H1.6 V1.9 H-1.6 Z M-1 -1 H1 M-1 -.2 H1 M-1 .6 H.6" stroke="#a6844f" stroke-width=".22" fill="none"/>
      </g>
      <rect x="0" y="17.4" width="100" height="9.1" fill="#ead8bb"/>
      <rect x="0" y="17.1" width="100" height=".6" fill="#dcc39c"/>
      ${Array.from({ length: 10 }, (_, i) => `<rect x="${i * 10 + 1}" y="18.6" width="8" height="6.6" rx=".3" fill="none" stroke="#dcc6a2" stroke-width=".25"/>`).join('')}
      <rect x="0" y="26.5" width="100" height="${H - 26.5}" fill="url(#floorG)"/>
      ${[29, 32.5, 37, 42.5, 49].map(y => `<line x1="0" y1="${y}" x2="100" y2="${y}" stroke="#e8dcc7" stroke-width=".18"/>`).join('')}
      ${Array.from({ length: 11 }, (_, i) => { const x0 = i * 10; return `<line x1="${x0}" y1="26.5" x2="${50 + (x0 - 50) * 1.6}" y2="${H}" stroke="#ece2d1" stroke-width=".14"/>`; }).join('')}
      <path d="M44.5 26.5 H55.5 L60 ${H} H40 Z" fill="url(#carpetG)" opacity=".85"/>
      <path d="M45.3 26.5 H54.7 L58.9 ${H} H41.1 Z" fill="none" stroke="#dcb9b0" stroke-width=".18"/>
      <rect x="0" y="45.8" width="2" height="0" fill="none"/>
    `;
    tickClock();
  }

  function tickClock() {
    const d = new Date();
    const h = document.getElementById('clockH');
    const m = document.getElementById('clockM');
    if (h && m) {
      h.setAttribute('transform', `rotate(${(d.getHours() % 12) * 30 + d.getMinutes() * 0.5})`);
      m.setAttribute('transform', `rotate(${d.getMinutes() * 6})`);
    }
  }
  setInterval(tickClock, 30000);

  // ---------------------------------------------------------------- furniture fronts
  function furniture(kind, w, h, label) {
    const wood = '#dcc29b', woodTop = '#c9a777', panel = '#d2b68b', edge = '#bf9f70';
    const esc = s => String(s || '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const vb = `viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"`;
    switch (kind) {
      case 'bench': return `<svg class="furn" ${vb}>
          <rect x="0" y="0" width="${w}" height="1.3" rx=".3" fill="${woodTop}"/>
          <rect x=".6" y="1.3" width="${w - 1.2}" height="${h - 1.3}" fill="${wood}"/>
          ${[0, 1, 2, 3, 4, 5].map(i => `<rect x="${1.6 + i * (w - 3.2) / 6}" y="2.4" width="${(w - 3.2) / 6 - 1}" height="${h - 3.6}" rx=".25" fill="none" stroke="${panel}" stroke-width=".25"/>`).join('')}
          <rect x="${w / 2 - 6.5}" y="3" width="13" height="2.7" rx=".3" fill="#fbf5e8" stroke="${edge}" stroke-width=".22"/>
          <text x="${w / 2}" y="4.75" text-anchor="middle" font-size="1.15" fill="#6d5431" font-family="Georgia,serif">${esc(label)}</text>
          <rect x="${w * 0.12}" y="-1.1" width="4.2" height="1.2" rx=".2" fill="#f7f3ea" stroke="#d9cbb0" stroke-width=".15"/>
          <g transform="translate(${w * 0.8} -.6)"><g class="gavel"><rect x="-1.6" y="-.45" width="3.2" height="1.1" rx=".45" fill="#9a6b40"/><rect x="-.18" y="-.2" width=".36" height="2.4" fill="#8a5d35" transform="rotate(62)"/><ellipse cx="2.2" cy=".9" rx="1.3" ry=".35" fill="#b48659"/></g></g>
        </svg>`;
      case 'desk': return `<svg class="furn" ${vb}>
          <rect x="1.4" y="-.9" width="3.6" height="1.1" fill="#ffffff" stroke="#dcd3c2" stroke-width=".12" transform="rotate(-4 3 -.4)"/>
          <rect x="6" y="-.6" width="5" height=".8" rx=".1" fill="#eef3fa" stroke="#cfd8e6" stroke-width=".12"/>
          <g class="desk-lamp" transform="translate(${w - 2.6} 0)"><rect x="-1" y="-.25" width="2" height=".35" rx=".1" fill="#9c8a6b"/><rect x="-.12" y="-2.4" width=".24" height="2.2" fill="#a8946f"/><path class="shade" d="M-1.6 -2.2 L1.6 -2.2 L1.1 -3.2 L-1.1 -3.2 Z" fill="#a9cbb2"/><ellipse class="bulb" cx="0" cy="-2.1" rx="1.2" ry=".35" fill="#fff4c9"/></g>
          <rect x="0" y="0" width="${w}" height="1" rx=".2" fill="${woodTop}"/>
          <rect x=".5" y="1" width="${w - 1}" height="${h - 1}" fill="${wood}"/>
          <rect x="${w / 2 - 4}" y="1.9" width="8" height="1.9" rx=".25" fill="#fbf5e8" stroke="${edge}" stroke-width=".18"/>
          <text x="${w / 2}" y="3.18" text-anchor="middle" font-size=".95" fill="#6d5431" font-family="Georgia,serif">${esc(label)}</text>
        </svg>`;
      case 'lectern': return `<svg class="furn" ${vb}>
          <path d="M0.6 0 H${w - .6} L${w - 1.6} 1.6 H1.6 Z" fill="${woodTop}"/>
          <path d="M1.6 1.6 H${w - 1.6} L${w - 2.4} ${h} H2.4 Z" fill="${wood}"/>
          <rect x="${w / 2 - 3.4}" y="2.8" width="6.8" height="1.8" rx=".25" fill="#fbf5e8" stroke="${edge}" stroke-width=".18"/>
          <text x="${w / 2}" y="4.05" text-anchor="middle" font-size=".9" fill="#6d5431" font-family="Georgia,serif">${esc(label)}</text>
        </svg>`;
      case 'box': return `<svg class="furn" ${vb}>
          <rect x="0" y="0" width="${w}" height="1" rx=".3" fill="${woodTop}"/>
          ${Array.from({ length: 9 }, (_, i) => `<rect x="${0.9 + i * (w - 2) / 8 - .25}" y="1" width=".5" height="${h * 0.38}" fill="${edge}"/>`).join('')}
          <rect x="0" y="${1 + h * 0.38}" width="${w}" height=".6" fill="${woodTop}"/>
          <rect x=".3" y="${1.6 + h * 0.38}" width="${w - .6}" height="${h - 1.6 - h * 0.38}" fill="${wood}"/>
          <rect x="${w / 2 - 4}" y="${2.3 + h * 0.38}" width="8" height="1.9" rx=".25" fill="#fbf5e8" stroke="${edge}" stroke-width=".18"/>
          <text x="${w / 2}" y="${3.6 + h * 0.38}" text-anchor="middle" font-size=".95" fill="#6d5431" font-family="Georgia,serif">${esc(label)}</text>
        </svg>`;
      case 'table': return `<svg class="furn" ${vb}>
          <rect x="2" y="-1.2" width="3.2" height="1.3" rx=".15" fill="#f4d9a6" stroke="#d7b678" stroke-width=".12"/>
          <rect x="2.4" y="-1.9" width="3" height=".8" rx=".12" fill="#cfe0f2" stroke="#a9c1dc" stroke-width=".12"/>
          <rect x="${w - 6}" y="-.7" width="4" height=".8" fill="#ffffff" stroke="#d9d1c0" stroke-width=".12" transform="rotate(3 ${w - 4} -.3)"/>
          <rect x="0" y="0" width="${w}" height="1.1" rx=".3" fill="${woodTop}"/>
          <rect x=".7" y="1.1" width="${w - 1.4}" height="${h - 1.1}" fill="${wood}"/>
          <rect x="${w / 2 - 5.5}" y="2.2" width="11" height="2.2" rx=".3" fill="#fbf5e8" stroke="${edge}" stroke-width=".2"/>
          <text x="${w / 2}" y="3.72" text-anchor="middle" font-size="1.1" fill="#6d5431" font-family="Georgia,serif">${esc(label)}</text>
        </svg>`;
      case 'smalldesk': return `<svg class="furn" ${vb}>
          <rect x="0" y="0" width="${w}" height="1" rx=".25" fill="${woodTop}"/>
          <rect x=".6" y="1" width="${w - 1.2}" height="${h - 1}" fill="${wood}"/>
          <rect x="${w / 2 - 5}" y="1.6" width="10" height="1.9" rx=".25" fill="#fbf5e8" stroke="${edge}" stroke-width=".18"/>
          <text x="${w / 2}" y="2.9" text-anchor="middle" font-size=".88" fill="#6d5431" font-family="Georgia,serif">${esc(label)}</text>
        </svg>`;
      case 'gallery': return `<svg class="furn" ${vb}>
          <rect x="0" y="0" width="${w}" height=".8" rx=".3" fill="${woodTop}"/>
          <rect x=".4" y=".8" width="${w - .8}" height="${h - .8}" fill="${wood}"/>
          <text x="${w / 2}" y="${h - .55}" text-anchor="middle" font-size=".8" fill="#6d5431" font-family="Georgia,serif">WITNESSES WAITING</text>
        </svg>`;
    }
    return '';
  }

  // ---------------------------------------------------------------- people and stations
  function stationHTML(key, s, label, person) {
    const top = stationTop(s), fh = figH(s);
    const div = document.createElement('div');
    div.className = 'station';
    div.dataset.seat = key;
    div.style.cssText = `left:${s.x - s.fw / 2}cqw;top:${top}cqw;width:${s.fw}cqw;height:${s.bottom - top}cqw;z-index:${Math.round(s.bottom * 10)}`;
    div.innerHTML = `<div class="pool"></div><button class="figure" style="width:${s.pw}cqw;height:${fh}cqw" aria-label="${label}">${person ? Portraits.svg(person) : ''}</button>
      <div class="furn-wrap" style="height:${s.fh}cqw">${furniture(s.furn, s.fw, s.fh, label)}</div>`;
    return div;
  }

  function lamp(svg, x, key) {
    const g = svgEl('g', { class: 'lamp', 'data-seat': key }, svg);
    svgEl('line', { x1: x, y1: 0, x2: x, y2: 1.7, stroke: '#b9a27a', 'stroke-width': .14 }, g);
    svgEl('path', { d: `M${x - 1.5} 2.9 L${x + 1.5} 2.9 L${x + .8} 1.7 L${x - .8} 1.7 Z`, fill: '#cfae73' }, g);
    svgEl('ellipse', { class: 'bulb', cx: x, cy: 3.0, rx: 1.0, ry: .35, fill: '#efe7d4' }, g);
    svgEl('ellipse', { class: 'halo', cx: x, cy: 3.2, rx: 3, ry: 1.4, fill: 'url(#haloG)' }, g);
  }

  function cone(svg, key, s) {
    const x = s.x, topY = 3.1, botY = s.bottom - s.fh * 0.4;
    const spread = s.fw * 0.42;
    svgEl('path', { class: 'cone', 'data-seat': key,
      d: `M${x - 1.1} ${topY} L${x + 1.1} ${topY} L${x + spread} ${botY} L${x - spread} ${botY} Z`, fill: 'url(#coneG)' }, svg);
  }

  /** Builds the room for one show. `cast` holds people with seat, name, genderResolved. */
  function build(show, cast) {
    els = { stage: document.getElementById('stage'), room: document.getElementById('room'),
            stations: document.getElementById('stations'), lights: document.getElementById('lights'),
            dim: document.getElementById('dim'), plates: document.getElementById('plates') };
    drawRoom(els.room);
    els.stations.innerHTML = '';
    els.plates.innerHTML = '';
    people = {};
    const bySeat = seat => cast.filter(p => p.seat === seat);
    const first = seat => bySeat(seat)[0];
    const parties = show.parties || {};
    const pName = parties.Plaintiff || 'Plaintiff', dName = parties.Defendant || 'Defendant';
    const plaintiffParty = { name: pName, role: 'plaintiff', seat: /pvt|ltd|inc\b|corp|company|foods|bank|limited|llp/i.test(pName) ? 'company' : 'party' };
    const defendantParty = { name: dName, role: 'defendant', seat: /pvt|ltd|inc\b|corp|company|foods|bank|limited|llp/i.test(dName) ? 'company' : 'party' };
    [plaintiffParty, defendantParty].forEach(p => { p.genderResolved = Portraits.guessGender(p) || (Portraits.hash(p.name) % 2 ? 'F' : 'M'); });

    const short = n => String(n || '').replace(/\s*\(.*\)\s*/, '').trim();
    const seats = {
      judge: [first('judge'), first('judge') ? first('judge').name : 'The Court'],
      clerk: [first('clerk'), 'Court record'],
      investigator: [first('investigator'), first('investigator') ? short(first('investigator').name) : ''],
      witness: [null, 'Witness'],
      plaintiff: [first('plaintiff'), `Plaintiff · ${first('plaintiff') ? short(first('plaintiff').name) : ''}`],
      defence: [first('defence'), `Defence · ${first('defence') ? short(first('defence').name) : ''}`],
      pparty: [plaintiffParty, short(pName)],
      dparty: [defendantParty, short(dName)],
    };
    for (const [key, [person, label]] of Object.entries(seats)) {
      if (key === 'investigator' && !person) continue;
      const s = STATIONS[key];
      const node = stationHTML(key, s, label, person);
      els.stations.appendChild(node);
      if (person) people[key] = person;
    }

    // gallery bench for witnesses who wait their turn
    const gal = document.createElement('div');
    gal.className = 'gallery';
    gal.style.cssText = `left:41cqw;width:18cqw;top:${H - 6.6}cqw;height:6.6cqw;z-index:600`;
    gal.innerHTML = `<div class="gal-people" id="galPeople"></div><div class="furn-wrap" style="height:2.4cqw">${furniture('gallery', 18, 2.4)}</div>`;
    els.stations.appendChild(gal);

    // lamps and light cones
    els.lights.innerHTML = `<defs>
        <linearGradient id="coneG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe6a3" stop-opacity=".75"/><stop offset=".7" stop-color="#fff0c6" stop-opacity=".28"/><stop offset="1" stop-color="#fff6dc" stop-opacity="0"/></linearGradient>
        <radialGradient id="haloG"><stop offset="0" stop-color="#fff3c0" stop-opacity=".95"/><stop offset="1" stop-color="#fff3c0" stop-opacity="0"/></radialGradient>
      </defs>`;
    for (const [key, s] of Object.entries(STATIONS)) {
      if (!s.lamp || (key === 'investigator' && !people.investigator)) continue;
      cone(els.lights, key, s);
    }
    for (const [key, s] of Object.entries(STATIONS)) {
      if (!s.lamp || (key === 'investigator' && !people.investigator)) continue;
      lamp(els.lights, s.x, key);
    }
    current = { seat: null, witness: null };
  }

  function stationEl(seat) { return els.stations && els.stations.querySelector(`.station[data-seat="${seat}"]`); }

  /** Who stands in the witness box, and who waits on the bench. */
  function setWitness(person, waiting) {
    const st = stationEl('witness');
    if (!st) return;
    const name = person ? person.name : null;
    if (name !== current.witness) {
      const fig = st.querySelector('.figure');
      fig.classList.add('swap');
      setTimeout(() => {
        fig.innerHTML = person ? Portraits.svg(person) : '';
        fig.setAttribute('aria-label', person ? person.name : 'Empty witness box');
        fig.classList.remove('swap');
      }, 220);
      const label = st.querySelector('.furn text');
      if (label) label.textContent = person ? String(person.name).replace(/\s*\(.*\)\s*/, '').slice(0, 18) : 'Witness';
      current.witness = name;
      people.witness = person;
    }
    const gal = document.getElementById('galPeople');
    if (gal) {
      const key = waiting.map(p => p.name).join('|');
      if (gal.dataset.key !== key) {
        gal.dataset.key = key;
        const w = Math.min(3.6, 17 / Math.max(1, waiting.length));
        gal.innerHTML = waiting.map(p => `<button class="gal-person" data-name="${p.name.replace(/"/g, '&quot;')}" title="${p.name.replace(/"/g, '&quot;')}" style="width:${w}cqw;height:${w * 1.2}cqw">${Portraits.svg(p)}</button>`).join('');
      }
    }
  }

  /** Lights the speaker's station; everyone else stays in softer light. */
  function setActive(seat) {
    if (!els.stage) return;
    current.seat = seat;
    els.stations.querySelectorAll('.station').forEach(st => st.classList.toggle('active', st.dataset.seat === seat));
    els.lights.querySelectorAll('.lamp, .cone').forEach(n => n.classList.toggle('on', n.dataset.seat === seat));
    els.stage.classList.toggle('has-speaker', !!seat);
    const s = STATIONS[seat];
    if (s) {
      const cx = s.x, cy = figCentreY(s);
      els.dim.style.setProperty('--sx', `${cx}%`);
      els.dim.style.setProperty('--sy', `${(cy / H) * 100}%`);
      els.dim.style.setProperty('--sr', `${s.pw * 1.25}cqw`);
    }
  }

  function setTalking(on) {
    if (!els.stations) return;
    els.stations.querySelectorAll('.figure').forEach(f => f.classList.remove('talking'));
    if (on && current.seat) {
      const st = stationEl(current.seat);
      if (st) st.querySelector('.figure').classList.add('talking');
    }
  }

  function gavel() {
    const g = els.stations && els.stations.querySelector('.gavel');
    if (!g) return;
    g.classList.remove('strike'); void g.getBBox(); g.classList.add('strike');
  }

  function lightsOn(on) { els.stage && els.stage.classList.toggle('lights-off', !on); }

  return { build, setActive, setTalking, setWitness, lightsOn, gavel, STATIONS, get people() { return people; } };
})();
