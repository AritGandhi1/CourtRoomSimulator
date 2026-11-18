/* Courtroom Simulator: loads a run, plays it line by line with voices, lights, beliefs and graph. */
'use strict';

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* storage may be blocked */ } },
};

async function api(path, opts) {
  const r = await fetch(path, opts);
  let j;
  try { j = await r.json(); } catch { j = { error: `Bad response from the server (${r.status})` }; }
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

const PHASE_INFO = {
  'Opening': 'The judge opens the case and both counsel set out their theory.',
  'Plaintiff case': 'The plaintiff calls witnesses and tenders exhibits. The defence objects and cross-examines.',
  'Defendant case': 'The defence calls its witnesses. The plaintiff cross-examines.',
  'Defence case': 'The defence calls its witnesses. The plaintiff cross-examines.',
  'Court investigation': 'The court-appointed investigator checks the timeline and the facts still open.',
  'Arguments': 'Counsel argue which way the admitted evidence points.',
  'Closing': 'Each side sums up its strongest point.',
  'Judgment': 'The judge weighs every belief against the standard of proof.',
  'Adjourned hearing': 'The court adjourned to hear new evidence that the investigation turned up.',
};
const SEAT_LABEL = { judge: 'Judge', plaintiff: 'Plaintiff counsel', defence: 'Defence counsel', witness: 'Witness',
  investigator: 'Court investigator', clerk: 'Court record' };
const ACT_NAMES = { itact: 'the I.T. Act', bsa: 'the Bharatiya Sakshya Adhiniyam', bns: 'the Bharatiya Nyaya Sanhita',
  bnss: 'the B.N.S.S.', ipc: 'the Penal Code', crpc: 'the Criminal Procedure Code', iea: 'the Evidence Act',
  ica: 'the Contract Act', cpc: 'the Civil Procedure Code', companies: 'the Companies Act', cpa: 'the Consumer Protection Act' };

const S = {                       // app state
  show: null, cast: [], castBy: {}, voices: {}, beliefAt: [], exhibitAt: [], standAt: [],
  idx: -1, playing: false, token: 0, sentence: 0, started: false, lastSplash: null, verdictShown: false,
  sentences: [],
};

// ===================================================================== loading a show
async function loadRuns(selectId) {
  const runs = await api('/api/runs');
  const sel = $('#runSelect');
  sel.innerHTML = runs.length ? runs.map(r => `<option value="${esc(r.id)}">${esc(r.label)} · ${new Date(r.time * 1000).toLocaleString()}</option>`).join('')
    : '<option value="">No runs yet</option>';
  if (selectId) sel.value = selectId;
  return runs;
}

async function loadShow(runId) {
  pause();
  const show = await api('/api/show?run=' + encodeURIComponent(runId || 'latest'));
  S.show = show;
  S.idx = -1; S.started = false; S.lastSplash = null; S.verdictShown = false;
  $('#caseTitle').textContent = show.title + (show.llm ? ` · voiced by ${show.llm}` : ' · rule-based run');
  document.title = `${show.title} · Courtroom Simulator`;

  // cast: give everyone a gender for portrait and voice; people with no clue get balanced turns
  const cast = show.cast.map(p => ({ ...p }));
  cast.forEach(p => { if (p.seat === 'clerk') p.name = '[court record]'; });
  const saved = store.get('cast:' + show.title, {});
  let f = 0, m = 0;
  const order = ['judge', 'plaintiff', 'defence', 'clerk', 'investigator', 'witness', 'gallery'];
  cast.sort((a, b) => order.indexOf(a.seat) - order.indexOf(b.seat));
  for (const p of cast) {
    const g = saved[p.name]?.gender || Portraits.guessGender(p) || (f <= m ? (p.seat === 'judge' ? 'M' : 'F') : 'M');
    p.genderResolved = g;
    if (g === 'F') f++; else m++;
  }
  S.cast = cast;
  S.castBy = Object.fromEntries(cast.map(p => [p.name, p]));
  assignVoices();

  precompute();
  Room.build(show, cast);
  BeliefChart.load(show, S.beliefAt);
  buildBeliefs();
  buildTimeline();
  buildTranscript();
  buildExhibits();
  buildCaseInfo();
  Pages.build();
  $('#seek').max = Math.max(0, show.lines.length - 1);
  $('#seek').value = 0;

  // start card
  const p = show.parties || {};
  $('#scTitle').textContent = show.title;
  $('#scParties').textContent = `${p.Plaintiff || 'Plaintiff'}  v.  ${p.Defendant || 'Defendant'}`;
  $('#scNote').textContent = voiceNote();
  $('#startCard').classList.remove('hidden');
  Room.lightsOn(false);
  Room.setActive(null);
  setStand(-1);
  renderBeliefs(-1, false);
  renderTimeline(-1);
  BeliefChart.draw(-1);
  $('#capName').innerHTML = '&nbsp;'; $('#capRole').textContent = ''; $('#capTag').textContent = '';
  $('#capText').innerHTML = `Press <b>Begin hearing</b>. ${show.lines.length} lines in ${show.phases.length} phases.`;
  $('#capCites').innerHTML = ''; $('#capPortrait').innerHTML = '';
  updateSeekLabel();
}

function precompute() {
  const { show } = S;
  let cur = { ...show.initial };
  const ex = {};
  S.beliefAt = []; S.exhibitAt = [];
  const evIds = new Set(show.evidence.map(e => e.id));
  for (const line of show.lines) {
    for (const c of line.changes) cur = { ...cur, [c.fact]: c.to };
    S.beliefAt.push(cur);
    if (line.kind === 'note') {
      const m = line.text.match(/^(\w+) (admitted|excluded)/);
      if (m) ex[m[1]] = m[2];
    } else if (/tender/i.test(line.text)) {
      line.cites.filter(c => evIds.has(c) && !ex[c]).forEach(c => { ex[c] = 'tendered'; });
    }
    S.exhibitAt.push({ ...ex });
  }
  // who stands in the witness box at each line
  const L = show.lines, n = L.length;
  const next = new Array(n).fill(null), prev = new Array(n).fill(null);
  for (let i = n - 1; i >= 0; i--) next[i] = L[i].seat === 'witness' ? i : (i + 1 < n && L[i + 1].phase === L[i].phase ? next[i + 1] : null);
  for (let i = 0; i < n; i++) prev[i] = L[i].seat === 'witness' ? i : (i > 0 && L[i - 1].phase === L[i].phase ? prev[i - 1] : null);
  S.standAt = L.map((_, i) => {
    if (next[i] != null && (next[i] - i <= 3 || prev[i] == null)) return L[next[i]].speaker;
    return prev[i] != null ? L[prev[i]].speaker : null;
  });
}

// ===================================================================== voices
function assignVoices() {
  const speaking = S.cast.filter(p => p.seat !== 'gallery');
  const auto = Speech.assign(speaking);
  const saved = store.get('cast:' + S.show.title, {});
  S.voices = {};
  for (const p of speaking) {
    const sv = saved[p.name] || {};
    S.voices[p.name] = { ...auto[p.name], ...(sv.voiceURI ? { voiceURI: sv.voiceURI } : {}),
      ...(sv.pitch ? { pitch: sv.pitch } : {}), ...(sv.rate ? { rate: sv.rate } : {}) };
  }
}

function voiceNote() {
  const vs = Speech.voices;
  if (!Speech.supported) return 'This browser cannot speak. Open the page in Microsoft Edge or Chrome.';
  const natural = vs.filter(v => /natural|neural|online/i.test(v.name)).length;
  const isEdge = /Edg\//.test(navigator.userAgent);
  let s = `${vs.length} English voice${vs.length === 1 ? '' : 's'} found${natural ? `, ${natural} of them natural` : ''}.`;
  if (!isEdge && natural === 0) s += ' Microsoft Edge has far better voices (natural, including Indian English).';
  return s;
}

function showVoiceTip() {
  const tip = $('#voiceTip');
  const vs = Speech.voices;
  const natural = vs.filter(v => /natural|neural|online/i.test(v.name)).length;
  if (store.get('tipDismissed', false) || !Speech.supported) { tip.classList.add('hidden'); return; }
  if (natural === 0 && vs.length) {
    tip.innerHTML = `This browser has ${vs.length} basic voice${vs.length === 1 ? '' : 's'}. Voices sound much better in <b>Microsoft Edge</b>, which has natural voices, including Indian English ones. Copy this address into Edge: <code>${esc(location.href)}</code> <button class="btn small" id="tipClose">OK</button>`;
    tip.classList.remove('hidden');
    $('#tipClose').onclick = () => { store.set('tipDismissed', true); tip.classList.add('hidden'); };
  } else tip.classList.add('hidden');
}

/** Words that read badly aloud (ids, arrows, brackets) turned into plain speech. */
function speakable(text) {
  const show = S.show;
  const factDesc = Object.fromEntries((show?.facts || []).map(f => [f.id, f.description]));
  const evDesc = Object.fromEntries((show?.evidence || []).map(e => [e.id, e.id]));
  let t = ' ' + text + ' ';
  t = t.replace(/\[[^\]]*\]/g, ' ').replace(/`[^`]*`/g, ' ');
  t = t.replace(/\b([\w-]+)\.(xlsx|xlsm|xls|csv|pptx|ppt|pdf|docx|doc|txt|json|zip|png|jpe?g|mp4|eml|msg)\b/gi, (_, n) => n.replace(/[_-]+/g, ' '));
  t = t.replace(/(^|\s)\.(xlsx|xlsm|xls|csv|pptx|ppt|pdf|docx|doc|txt|json|zip|png|jpe?g)\b/gi, '$1');
  t = t.replace(/P\((f_\w+)\)/g, (_, f) => `the belief in ${f.replace(/^f_/, '').replace(/_/g, ' ')}`);
  t = t.replace(/\s*(->|→)\s*/g, ' to ');
  t = t.replace(/\b([a-z]+)_s(\d+[a-z]*)\b/gi, (_, act, sec) => `section ${sec.toUpperCase()} of ${ACT_NAMES[act.toLowerCase()] || act.toUpperCase()}`);
  t = t.replace(/\bprec_(\w+?)_(\d{4})\b/g, (_, n, y) => `the ${n} case of ${y}`);
  t = t.replace(/\be_(\w+)\b/g, (_, n) => `exhibit ${n.replace(/_/g, ' ')}`);
  t = t.replace(/\bf_(\w+)\b/g, (_, n) => `fact ${n.replace(/_/g, ' ')}`);
  t = t.replace(/\bp(\d+)\b/g, 'plaintiff point $1').replace(/\bd(\d+)\b/g, 'defence point $1');
  t = t.replace(/\bs\.(\d+[A-Z]?)/g, 'section $1').replace(/\bIEA\b/g, 'Evidence Act').replace(/\bv\.\s/g, 'versus ');
  t = t.replace(/\bPvt\b\.?/g, 'Private').replace(/\bLtd\b\.?/g, 'Limited').replace(/\bIP\b/g, 'I P').replace(/\bVPN\b/g, 'V P N').replace(/\bCCTV\b/gi, 'C C T V').replace(/\bERP\b/g, 'E R P');
  t = t.replace(/(\d+(?:\.\d+)?)%/g, '$1 percent').replace(/\+(\d)/g, 'plus $1');
  t = t.replace(/\*+/g, '').replace(/\s{2,}/g, ' ');
  void factDesc; void evDesc;
  return t.trim();
}

/** What the clerk reads for a court-record note (short, plain), or '' to show it silently. */
function noteSpeech(line) {
  if (!$('#optNotes').checked) return '';
  const t = line.text;
  if (line.tag === 'minimax' || line.tag === 'replan' || /plans at start/i.test(t)) return '';
  let m;
  if ((m = t.match(/^(\w+) admitted/))) {
    const big = line.changes.slice().sort((a, b) => Math.abs(b.to - b.from) - Math.abs(a.to - a.from))[0];
    let s = `${speakable(m[1])} is admitted.`;
    if (big) s += ` Belief in ${speakable(big.fact).replace(/^fact /, '')} moves from ${big.from.toFixed(0)} to ${big.to.toFixed(0)} percent.`;
    return s;
  }
  if ((m = t.match(/^(\w+) excluded/))) return `${speakable(m[1])} is excluded and will not be counted.`;
  if (line.changes.length) {
    const big = line.changes.slice().sort((a, b) => Math.abs(b.to - b.from) - Math.abs(a.to - a.from))[0];
    const head = t.split(/\.\s/)[0];
    return `${speakable(head)}. Belief in ${speakable(big.fact).replace(/^fact /, '')} is now ${big.to.toFixed(0)} percent.`;
  }
  return t.length < 180 ? speakable(t) : '';
}

// ===================================================================== rendering one line
function setStand(i) {
  const name = i >= 0 ? S.standAt[i] : null;
  const onStand = name ? S.castBy[name] : null;
  const waiting = S.cast.filter(p => (p.seat === 'witness' || (p.seat === 'gallery' && !p.absent)) && p.name !== name);
  Room.setWitness(onStand, waiting);
}

function splitSentences(text) {
  const pieces = text.split(/(?<=[.!?])\s+/);
  const merged = [];
  for (const piece of pieces) {
    const prev = merged[merged.length - 1];
    const onlyCites = /^(`?\[[^\]]*\]`?[.,;:]?\s*)+$/.test(piece);
    if (prev != null && (onlyCites || piece.trim().length < 4 ||
        /\b(s|v|vs|no|Mr|Ms|Mrs|Dr|Pvt|Ltd|St|Sec|Rs|approx|e\.g|i\.e)\.$/i.test(prev.trim()))) merged[merged.length - 1] = prev + ' ' + piece;
    else merged.push(piece);
  }
  return merged.length ? merged : [text];
}

function renderCaption(line) {
  const person = S.castBy[line.speaker];
  const isNote = line.kind === 'note';
  $('#capPortrait').innerHTML = person ? Portraits.svg(person) : '';
  $('#capName').textContent = isNote ? 'Court record' : line.speaker;
  const side = person?.side ? ` · ${person.side}` : '';
  $('#capRole').textContent = isNote ? 'read by the clerk' : (SEAT_LABEL[line.seat] || line.role) + (line.seat === 'witness' ? side : '');
  $('#capRole').className = 'cap-role seat-' + line.seat;
  $('#capTag').textContent = isNote ? '' : (line.via_llm ? 'worded by the LLM' : 'grounded template');
  $('#caption').classList.toggle('note', isNote);

  // sentences, each split into words so the spoken word can be highlighted
  S.sentences = [];
  const holder = document.createElement('div');
  for (const sent of splitSentences(line.text)) {
    const span = document.createElement('span');
    span.className = 'sent';
    const words = [];
    let spoken = '';
    const parts = sent.split(/(\s+)/);
    let inCite = false, prevRaw = '';
    for (const part of parts) {
      if (!part) continue;
      if (/^\s+$/.test(part)) { span.appendChild(document.createTextNode(part)); continue; }
      const startsCite = /^`?\[/.test(part);
      if (startsCite) inCite = true;
      const w = document.createElement('span');
      w.textContent = part;
      if (inCite) {
        w.className = 'cite-inline';
        const punct = part.match(/\]`?([.,;:!?])$/);           // keep the full stop that follows a citation
        if (punct && spoken && !/[.,;:!?]$/.test(spoken)) spoken += punct[1];
      } else {
        let say = speakable(part);
        if (/^exhibits?$/i.test(prevRaw) && /^exhibit /.test(say)) say = say.slice(8);   // "exhibit e_x" -> "exhibit x"
        prevRaw = part;
        if (say) {
          words.push({ el: w, start: spoken.length ? spoken.length + 1 : 0 });
          spoken += (spoken ? ' ' : '') + say;
        }
        w.className = 'w';
      }
      if (inCite && /\]`?[.,;:]?$/.test(part)) inCite = false;
      span.appendChild(w);
    }
    holder.appendChild(span);
    spoken = spoken.trim();
    if (spoken && !/[.!?,;:]$/.test(spoken)) spoken += '.';   // a pause at the end of every sentence
    S.sentences.push({ el: span, words, spoken });
  }
  $('#capText').innerHTML = '';
  $('#capText').appendChild(holder);
  if (isNote) S.sentences = [{ el: holder, words: [], spoken: noteSpeech(line) }];

  // chips for everything the line cites
  $('#capCites').innerHTML = (line.cites || []).map(c => chip(c)).join('');
  if (isNote && line.changes.length) {
    $('#capCites').innerHTML += line.changes.map(c => `<span class="delta ${c.to >= c.from ? 'up' : 'down'}">${c.fact} ${c.from.toFixed(1)}% → ${c.to.toFixed(1)}% <b>${c.to >= c.from ? '▲' : '▼'} ${Math.abs(c.to - c.from).toFixed(1)}</b></span>`).join('');
  }
}

function chip(id) {
  const show = S.show;
  let kind = 'law', title = id;
  const ev = show.evidence.find(e => e.id === id), fact = show.facts.find(f => f.id === id),
    arg = show.arguments.find(a => a.id === id), auth = show.authorities.find(a => a.id === id);
  if (ev) { kind = 'ev'; title = ev.description; }
  else if (fact) { kind = 'fact'; title = fact.description; }
  else if (arg) { kind = 'arg-' + (arg.side === 'Plaintiff' ? 'p' : 'd'); title = arg.claim; }
  else if (auth) { kind = 'law'; title = auth.title; }
  return `<button class="chip ${kind}" data-ref="${esc(id)}" title="${esc(title)}">${esc(id)}</button>`;
}

function render(i, animate = true) {
  const { show } = S;
  const line = show.lines[i];
  S.idx = i;
  Room.setActive(line.seat);
  setStand(i);
  renderCaption(line);
  renderBeliefs(i, animate);
  renderTimeline(i);
  renderTranscript(i);
  renderExhibits(i);
  BeliefChart.draw(i);
  Pages.update(i);
  $('#seek').value = i;
  updateSeekLabel();
  if (line.seat === 'judge' && /sustain|overrul/i.test(line.text)) sfx('gavel');
}

function updateSeekLabel() {
  const n = S.show ? S.show.lines.length : 0;
  const line = S.show && S.idx >= 0 ? S.show.lines[S.idx] : null;
  $('#seekLabel').textContent = `Line ${Math.max(0, S.idx + 1)} of ${n}${line ? ' · ' + line.phase : ''}`;
}

// ===================================================================== playback
function setPlayIcon() {
  $('#playIcon').innerHTML = S.playing ? '<path d="M7 5h4v14H7zM13 5h4v14h-4z"/>' : '<path d="M8 5v14l11-7z"/>';
  $('#btnPlay').setAttribute('aria-label', S.playing ? 'Pause' : 'Play');
  $('#btnPlay').classList.toggle('playing', S.playing);
  if (S.show) Pages.update(S.idx);
}

function begin() {
  $('#startCard').classList.add('hidden');
  if (!S.started) {
    S.started = true;
    Room.lightsOn(true);
    sfx('gavel');
    setTimeout(() => sfx('gavel'), 260);
  }
  if (S.idx < 0) goTo(0, true);
  else play();
}

function play() {
  if (!S.show) return;
  if (!S.started) return begin();
  if (S.idx >= S.show.lines.length - 1 && S.verdictShown) { S.verdictShown = false; goTo(0, true); return; }
  S.playing = true;
  setPlayIcon();
  $('#caption').classList.remove('waiting');
  run(++S.token, S.sentence);
}

function pause() {
  S.playing = false;
  S.token++;
  Speech.cancel();
  Room.setTalking(false);
  setPlayIcon();
}

function toggle() { S.playing ? pause() : play(); }

function goTo(i, autoplay) {
  if (!S.show) return;
  const n = S.show.lines.length;
  i = Math.max(0, Math.min(n - 1, i));
  const wasPlaying = S.playing || autoplay;
  S.token++;
  Speech.cancel();
  Room.setTalking(false);
  if (!S.started) { S.started = true; $('#startCard').classList.add('hidden'); Room.lightsOn(true); }
  S.sentence = 0;
  render(i, Math.abs(i - S.idx) <= 1);
  S.playing = wasPlaying;
  setPlayIcon();
  if (S.playing) run(++S.token, 0, true);
}

async function run(token, fromSentence = 0, skipSplash = false) {
  const { show } = S;
  while (S.playing && token === S.token) {
    const line = show.lines[S.idx];
    const phaseStart = show.phases.find(p => p.start === S.idx);
    if (phaseStart && fromSentence === 0 && S.lastSplash !== phaseStart.name && !skipSplash) {
      S.lastSplash = phaseStart.name;
      await splash(phaseStart);
      if (token !== S.token) return;
    }
    skipSplash = false;
    await perform(line, token, fromSentence);
    if (token !== S.token) return;
    fromSentence = 0;
    S.sentence = 0;
    const last = S.idx >= show.lines.length - 1;
    if (last) { S.playing = false; setPlayIcon(); showVerdict(); return; }
    const nextLine = show.lines[S.idx + 1];
    const phaseEnds = nextLine.phase !== line.phase;
    if ($('#optStep').checked || ($('#optPhasePause').checked && phaseEnds)) {
      S.playing = false; setPlayIcon();
      $('#caption').classList.add('waiting');
      S.idx < show.lines.length - 1 && (S.pendingNext = true);
      return;
    }
    await sleep((phaseEnds ? 700 : line.kind === 'note' ? 350 : 450) / speed());
    if (token !== S.token || !S.playing) return;
    render(S.idx + 1);
  }
}

const speed = () => parseFloat($('#speed').value) || 1;

async function perform(line, token, fromSentence) {
  const voiceOn = $('#optVoice').checked && Speech.supported && Speech.allVoices.length > 0;
  const setting = S.voices[line.speaker] || S.voices['[court record]'] || { pitch: 1, rate: 1 };
  const isNote = line.kind === 'note';
  const box = $('#capText');
  const mark = k => {
    S.sentence = k;
    S.sentences.forEach((s, j) => { s.el.classList.toggle('now', j === k); s.el.classList.toggle('said', j < k); });
    if (box.scrollHeight > box.clientHeight) box.scrollTop = Math.max(0, S.sentences[k].el.offsetTop - 6);
  };
  if (!voiceOn) {
    for (let k = fromSentence; k < S.sentences.length; k++) {
      if (token !== S.token) return;
      mark(k);
      const text = S.sentences[k].spoken;
      const words = (text || line.text).split(/\s+/).length;   // about 3.2 words a second
      Room.setTalking(!isNote && !!text);
      await sleepToken((isNote && !text ? 1800 : Math.max(1100, (words / 3.2) * 1000)) / speed(), token);
      Room.setTalking(false);
    }
  } else {
    // Sentences are spoken together in one utterance, so the voice never restarts (and clips the
    // first word) after a full stop. Google voices in Chrome stop after about 15 seconds, so for
    // them the line is cut into chunks of whole sentences of about 220 characters.
    const voice = Speech.byURI(setting.voiceURI);
    const limit = voice && /google/i.test(voice.name) ? 220 : 4000;
    const groups = [];
    for (let k = fromSentence; k < S.sentences.length; k++) {
      if (!S.sentences[k].spoken) continue;
      const g = groups[groups.length - 1];
      if (g && g.text.length + S.sentences[k].spoken.length < limit) g.ks.push(k);
      else groups.push({ ks: [k], text: '' });
      const cur = groups[groups.length - 1];
      cur.text = cur.ks.map(j => S.sentences[j].spoken).join(' ');
    }
    if (!groups.length && S.sentences[fromSentence]) { mark(fromSentence); await sleepToken(1800 / speed(), token); }
    for (const g of groups) {
      if (token !== S.token) return;
      const offsets = [];
      let pos = 0;
      for (const k of g.ks) { offsets.push({ k, start: pos }); pos += S.sentences[k].spoken.length + 1; }
      mark(g.ks[0]);
      Room.setTalking(!isNote);
      let lastW = null;
      await Speech.say(g.text, setting, {
        speed: speed(),
        onWord: ci => {
          const o = offsets.filter(x => x.start <= ci).pop();
          if (!o) return;
          if (o.k !== S.sentence) mark(o.k);
          const w = S.sentences[o.k].words.filter(x => x.start <= ci - o.start).pop();
          if (w && w !== lastW) { lastW?.el.classList.remove('word'); w.el.classList.add('word'); lastW = w; }
        },
      });
      lastW?.el.classList.remove('word');
      Room.setTalking(false);
    }
  }
  if (token === S.token) S.sentences.forEach(s => { s.el.classList.remove('now'); s.el.classList.add('said'); });
}

async function sleepToken(ms, token) {
  const end = Date.now() + ms;
  while (Date.now() < end && token === S.token) await sleep(Math.min(120, end - Date.now()));
}

async function splash(phase) {
  const k = S.show.phases.indexOf(phase);
  $('#psStep').textContent = `Phase ${k + 1} of ${S.show.phases.length}`;
  $('#psName').textContent = phase.name;
  $('#psDesc').textContent = PHASE_INFO[phase.name] || '';
  const el = $('#phaseSplash');
  el.classList.remove('hidden');
  el.classList.add('show');
  if (phase.name === 'Judgment') sfx('gavel');
  else sfx('chime');
  await sleep(1700 / Math.min(1.3, speed()));
  el.classList.remove('show');
  await sleep(250);
  el.classList.add('hidden');
}

// ===================================================================== sound effects (made with Web Audio, no files)
let actx = null;
function sfx(kind) {
  if (!$('#optSfx').checked) return;
  try {
    actx = actx || new (window.AudioContext || window.webkitAudioContext)();
    const t = actx.currentTime;
    if (kind === 'gavel') {
      Room.gavel();
      const o = actx.createOscillator(), g = actx.createGain();
      o.type = 'triangle'; o.frequency.setValueAtTime(190, t); o.frequency.exponentialRampToValueAtTime(70, t + 0.12);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.55, t + 0.005); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.22);
      o.connect(g).connect(actx.destination); o.start(t); o.stop(t + 0.25);
      const len = 0.05 * actx.sampleRate, buf = actx.createBuffer(1, len, actx.sampleRate), d = buf.getChannelData(0);
      for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3);
      const src = actx.createBufferSource(), ng = actx.createGain(), f = actx.createBiquadFilter();
      f.type = 'lowpass'; f.frequency.value = 1800; ng.gain.value = 0.35;
      src.buffer = buf; src.connect(f).connect(ng).connect(actx.destination); src.start(t);
    } else if (kind === 'chime') {
      [660, 880].forEach((fr, k) => {
        const o = actx.createOscillator(), g = actx.createGain();
        o.type = 'sine'; o.frequency.value = fr;
        g.gain.setValueAtTime(0.0001, t + k * 0.12); g.gain.exponentialRampToValueAtTime(0.12, t + k * 0.12 + 0.02);
        g.gain.exponentialRampToValueAtTime(0.0001, t + k * 0.12 + 0.6);
        o.connect(g).connect(actx.destination); o.start(t + k * 0.12); o.stop(t + k * 0.12 + 0.65);
      });
    }
  } catch { /* audio not available */ }
}

// ===================================================================== beliefs panel
function buildBeliefs() {
  const { show } = S;
  $('#beliefList').innerHTML = show.facts.map((f, k) => `
    <div class="belief" data-fact="${esc(f.id)}">
      <div class="b-top"><i class="b-dot" style="background:${BeliefChart.COLORS[k % BeliefChart.COLORS.length]}"></i>
        <b class="b-id">${esc(f.id)}</b>${f.id === show.claim ? '<span class="b-claim">claim</span>' : ''}
        <span class="b-delta"></span><span class="b-val">--</span></div>
      <div class="b-desc">${esc(f.description)}</div>
      <div class="b-bar"><div class="b-fill" style="background:${BeliefChart.COLORS[k % BeliefChart.COLORS.length]}"></div><div class="b-th" style="left:${show.threshold}%"></div></div>
      <div class="b-status"></div>
    </div>`).join('');
  $('#beliefSub').innerHTML = `Probability that each fact is true, updated live as evidence is heard. The mark on each bar is the proof threshold (${show.threshold}%).`;
  $('#beliefFoot').textContent = '';
  $$('#beliefList .belief').forEach(b => b.addEventListener('click', () => openFact(b.dataset.fact)));
}

const shown = {};
function renderBeliefs(i, animate) {
  const { show } = S;
  const vals = i < 0 ? show.initial : S.beliefAt[i];
  const line = i >= 0 ? show.lines[i] : null;
  const changed = new Set(line ? line.changes.map(c => c.fact) : []);
  for (const f of show.facts) {
    const row = $(`#beliefList .belief[data-fact="${CSS.escape(f.id)}"]`);
    if (!row) continue;
    const v = vals[f.id] ?? 50;
    const fill = row.querySelector('.b-fill');
    fill.style.transition = animate ? '' : 'none';
    fill.style.width = v + '%';
    countTo(row.querySelector('.b-val'), shown[f.id] ?? v, v, animate ? 900 : 0);
    shown[f.id] = v;
    const d = row.querySelector('.b-delta');
    if (changed.has(f.id)) {
      const c = line.changes.find(x => x.fact === f.id);
      const diff = c.to - c.from;
      d.textContent = `${diff >= 0 ? '▲ +' : '▼ '}${diff.toFixed(1)}`;
      d.className = 'b-delta show ' + (diff >= 0 ? 'up' : 'down');
      row.classList.remove('flash'); void row.offsetWidth; row.classList.add('flash');
    } else if (!animate || (line && line.changes.length)) {
      d.className = 'b-delta';
    }
    const st = row.querySelector('.b-status');
    const atEnd = i >= show.lines.length - 1;
    const dec = show.decisions[f.id];
    st.textContent = atEnd && dec ? `Decision: ${dec}` : (v >= show.threshold ? 'Above the threshold' : '');
    st.className = 'b-status ' + (atEnd && dec ? 'final ' + dec.replace(/\s+/g, '-') : (v >= show.threshold ? 'above' : ''));
  }
  const foot = $('#beliefFoot');
  let j = i;
  while (j >= 0 && !show.lines[j].changes.length) j--;
  foot.textContent = j >= 0 ? `Last change (line ${j + 1}): ${show.lines[j].text.split(/\.\s|;\s/)[0]}.` : 'Starting beliefs, before any evidence.';
}

function countTo(el, from, to, ms) {
  if (!ms || from === to) { el.textContent = to.toFixed(1) + '%'; return; }
  const t0 = performance.now();
  const step = now => {
    const k = Math.min(1, (now - t0) / ms), e = 1 - Math.pow(1 - k, 3);
    el.textContent = (from + (to - from) * e).toFixed(1) + '%';
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// ===================================================================== timeline
function buildTimeline() {
  const { show } = S;
  const n = show.lines.length;
  $('#timeline').innerHTML = show.phases.map((p, k) => {
    const count = p.end - p.start + 1;
    const marks = show.lines.slice(p.start, p.end + 1).map(l => {
      let cls = '';
      if (l.tag === 'admitted') cls = 'admitted';
      else if (l.tag === 'excluded') cls = 'excluded';
      else if (l.tag === 'impeached' || (l.kind === 'note' && /clarified|impeached/i.test(l.text))) cls = 'impeached';
      else if (l.tag === 'objection') cls = 'objection';
      if (!cls) return '';
      const left = ((l.i - p.start + 0.5) / count) * 100;
      return `<button class="mk ${cls}" style="left:${left}%" data-i="${l.i}" title="Line ${l.i + 1}: ${esc(l.text.slice(0, 120))}"></button>`;
    }).join('');
    return `<div class="seg" data-k="${k}" style="flex:${Math.max(count, n * 0.085)}" title="${esc(p.name)}: lines ${p.start + 1} to ${p.end + 1}">
      <button class="seg-label" data-start="${p.start}"><span class="seg-num">${k + 1}</span>${esc(p.name)}</button>
      <div class="seg-track"><div class="seg-fill"></div>${marks}</div></div>`;
  }).join('');
  $$('#timeline .seg-label').forEach(b => b.addEventListener('click', () => goTo(+b.dataset.start, S.playing)));
  $$('#timeline .mk').forEach(b => b.addEventListener('click', e => { e.stopPropagation(); goTo(+b.dataset.i, S.playing); }));
  $$('#timeline .seg-track').forEach(tr => tr.addEventListener('click', e => {
    const seg = tr.closest('.seg'), p = S.show.phases[+seg.dataset.k];
    const r = tr.getBoundingClientRect();
    const k = Math.floor(((e.clientX - r.left) / r.width) * (p.end - p.start + 1));
    goTo(p.start + Math.max(0, Math.min(p.end - p.start, k)), S.playing);
  }));
}

function renderTimeline(i) {
  const { show } = S;
  $$('#timeline .seg').forEach((seg, k) => {
    const p = show.phases[k];
    const state = i > p.end ? 'done' : i >= p.start ? 'active' : '';
    seg.className = 'seg ' + state;
    const pct = i > p.end ? 100 : i >= p.start ? ((i - p.start + 1) / (p.end - p.start + 1)) * 100 : 0;
    seg.querySelector('.seg-fill').style.width = pct + '%';
  });
}

// ===================================================================== transcript, exhibits, case
function buildTranscript() {
  const { show } = S;
  let html = '', phase = null;
  for (const l of show.lines) {
    if (l.phase !== phase) { phase = l.phase; html += `<div class="tr-phase">${esc(phase)}</div>`; }
    const person = S.castBy[l.speaker];
    if (l.kind === 'note') {
      html += `<div class="tr-line note" data-i="${l.i}"><span class="tr-num">${l.i + 1}</span><div><div class="tr-text">${esc(l.text)}</div></div></div>`;
    } else {
      html += `<div class="tr-line seat-${l.seat}" data-i="${l.i}"><span class="tr-num">${l.i + 1}</span>
        <div class="tr-av">${person ? Portraits.svg(person) : ''}</div>
        <div><div class="tr-who">${esc(l.speaker)}</div><div class="tr-text">${esc(l.text.replace(/\s*\[[^\]]*\]/g, ''))}</div></div></div>`;
    }
  }
  $('#transcript').innerHTML = html;
  $$('#transcript .tr-line').forEach(el => el.addEventListener('click', () => goTo(+el.dataset.i, S.playing)));
}

function renderTranscript(i) {
  $$('#transcript .tr-line.current').forEach(e => e.classList.remove('current'));
  $$('#transcript .tr-line').forEach(e => e.classList.toggle('heard', +e.dataset.i < i));
  const cur = $(`#transcript .tr-line[data-i="${i}"]`);
  if (cur) {
    cur.classList.add('current');
    if ($('#optFollow').checked && !$('#tab-transcript').classList.contains('hidden')) {
      const box = $('#transcript');
      const top = cur.offsetTop - box.offsetTop - box.clientHeight / 3;
      box.scrollTo({ top, behavior: 'smooth' });
    }
  }
}

function buildExhibits() {
  const { show } = S;
  $('#exhibits').innerHTML = show.evidence.map(e => `<button class="ex" data-ref="${esc(e.id)}">
      <div class="ex-top"><b>${esc(e.id)}</b><span class="ex-type">${esc(e.type)}</span><span class="ex-status" data-ex="${esc(e.id)}">Not yet heard</span></div>
      <div class="ex-desc">${esc(e.description)}</div>
      <div class="ex-meta">Offered by ${esc(e.offered_by || '?')}${e.supports ? ` · supports ${esc(e.supports)}` : ''}${e.contradicts ? ` · against ${esc(e.contradicts)}` : ''}</div></button>`).join('');
}

function renderExhibits(i) {
  const st = i >= 0 ? S.exhibitAt[i] : {};
  $$('#exhibits .ex-status').forEach(el => {
    const s = st[el.dataset.ex];
    el.textContent = s === 'admitted' ? '✓ Admitted' : s === 'excluded' ? '✕ Excluded' : s === 'tendered' ? 'Tendered' : 'Not yet heard';
    el.className = 'ex-status ' + (s || '');
  });
}

function buildCaseInfo() {
  const { show } = S;
  const p = show.parties || {};
  const args = side => show.arguments.filter(a => a.side === side).map(a => `<li><button class="chip ${side === 'Plaintiff' ? 'arg-p' : 'arg-d'}" data-ref="${esc(a.id)}">${esc(a.id)}</button> ${esc(a.claim)}</li>`).join('');
  $('#caseInfo').innerHTML = `
    <h4>${esc(show.title)}</h4>
    <p><b>${esc(p.Plaintiff || 'Plaintiff')}</b> v. <b>${esc(p.Defendant || 'Defendant')}</b></p>
    <p>${esc(show.background)}</p>
    <p><b>Claim to prove:</b> ${chip(show.claim)} ${esc(show.facts.find(f => f.id === show.claim)?.description || '')}</p>
    <h5>Plaintiff's arguments</h5><ul class="args">${args('Plaintiff')}</ul>
    <h5>Defence arguments</h5><ul class="args">${args('Defendant')}</ul>
    <h5>Run</h5>
    <p class="muted small">Language model: ${esc(show.llm || 'none (rule-based templates)')}<br>Knowledge base: ${esc(show.knowledge_base || '?')}<br>Case file: ${esc(show.case_file || '?')}<br>Proof threshold: ${show.threshold}%</p>`;
}

// ===================================================================== info cards
function openInfo(title, html) {
  $('#infoTitle').textContent = title;
  $('#infoBody').innerHTML = html;
  openModal('#infoModal');
}

function openRef(id) {
  const { show } = S;
  const ev = show.evidence.find(e => e.id === id);
  if (ev) {
    const st = (S.idx >= 0 ? S.exhibitAt[S.idx] : {})[id];
    const uses = show.lines.filter(l => l.cites.includes(id)).map(l => l.i);
    return openInfo(`Exhibit ${id}`, `<p class="lead">${esc(ev.description)}</p>
      <p>Type: <b>${esc(ev.type)}</b> · offered by <b>${esc(ev.offered_by || '?')}</b></p>
      ${ev.supports ? `<p>Supports ${chip(ev.supports)} ${esc(show.facts.find(f => f.id === ev.supports)?.description || '')}</p>` : ''}
      ${ev.contradicts ? `<p>Goes against ${chip(ev.contradicts)} ${esc(show.facts.find(f => f.id === ev.contradicts)?.description || '')}</p>` : ''}
      <p>Status so far: <b>${st || 'not yet heard'}</b>. Admissibility check (step 4): <b>${esc((show.rulings || {})[id] || '?')}</b></p>
      ${ev.authenticity != null ? `<p class="small">Authenticity <b>${Math.round(ev.authenticity * 100)}%</b> · persuasiveness <b>${Math.round((ev.persuasiveness || 0) * 100)}%</b>${ev.source_witness ? ` · through ${esc(ev.source_witness)}` : ''}</p>` : ''}
      <p class="small"><button class="link" data-page-go="people">See every exhibit in detail on the People &amp; exhibits tab</button></p>
      ${uses.length ? `<p>Mentioned in lines: ${uses.map(i => `<button class="link" data-goto="${i}">${i + 1}</button>`).join(' ')}</p>` : ''}`);
  }
  if (show.facts.find(f => f.id === id)) return openFact(id);
  const arg = show.arguments.find(a => a.id === id);
  if (arg) return openInfo(`Argument ${id}`, `<p class="lead">${esc(arg.claim)}</p><p>Side: <b>${esc(arg.side)}</b></p>`);
  const auth = show.authorities.find(a => a.id === id);
  if (auth) return openInfo(auth.title, `<p class="muted">${esc(auth.source)}</p><p>${esc(auth.text)}</p>`);
  return openInfo(id, `<p>This is a legal authority from the knowledge base (<code>${esc(id)}</code>). Its full text is in the pipeline report, step 5.</p>`);
}

function openFact(id) {
  const { show } = S;
  const f = show.facts.find(x => x.id === id);
  const v = (S.idx >= 0 ? S.beliefAt[S.idx] : show.initial)[id] ?? 50;
  const moves = show.lines.filter(l => l.i <= S.idx && l.changes.some(c => c.fact === id)).map(l => {
    const c = l.changes.find(x => x.fact === id);
    return `<li><button class="link" data-goto="${l.i}">Line ${l.i + 1}</button> ${esc(l.text.split(/\.\s/)[0])}: ${c.from.toFixed(1)}% → <b>${c.to.toFixed(1)}%</b></li>`;
  }).join('');
  openInfo(`Fact ${id}`, `<p class="lead">${esc(f?.description || id)}</p>
    <p>Belief now: <b>${v.toFixed(1)}%</b> (threshold ${show.threshold}%). Final: <b>${(show.final[id] ?? v).toFixed(1)}%</b>${show.decisions[id] ? `, ${esc(show.decisions[id])}` : ''}.</p>
    <h5>How it moved so far</h5>${moves ? `<ul class="moves">${moves}</ul>` : '<p class="muted">Nothing has moved it yet.</p>'}`);
}

function openPerson(name) {
  const p = S.castBy[name];
  if (!p) return;
  const lines = S.show.lines.filter(l => l.speaker === name).map(l => l.i);
  const nextLine = lines.find(i => i > S.idx);
  const v = S.voices[name];
  const voice = v && Speech.byURI(v.voiceURI);
  const meter = (label, val, good) => val == null ? '' : `<div class="meter"><span>${label}</span><div class="m-bar"><div style="width:${val * 100}%;background:${good ? '#1baf7a' : '#eb6834'}"></div></div><b>${Math.round(val * 100)}%</b></div>`;
  openInfo(name, `<div class="person">
      <div class="person-pic">${Portraits.svg(p)}</div>
      <div>
        <p><b>${esc(SEAT_LABEL[p.seat] || p.role)}</b>${p.side ? ` · ${esc(p.side)} side` : ''}</p>
        <p class="muted small">${esc(p.role)}</p>
        ${p.statement ? `<p class="quote">“${esc(p.statement)}”</p>` : ''}
        ${meter('Reliability', p.reliability, true)}${meter('Bias', p.bias, false)}
        <p class="small">Speaks ${lines.length} time${lines.length === 1 ? '' : 's'}. Voice: <b>${esc(voice ? voice.name : 'browser default')}</b></p>
        <div class="row">
          <button class="btn small" data-test="${esc(name)}">Hear this voice</button>
          ${nextLine != null ? `<button class="btn small" data-goto="${nextLine}">Jump to their next line</button>` : ''}
          ${lines.length ? `<button class="btn small" data-goto="${lines[0]}">Their first line</button>` : ''}
          <button class="btn small" id="openCastFromPerson">Change voice</button>
        </div>
      </div></div>`);
  $('#openCastFromPerson').onclick = () => { closeModal('#infoModal'); openCast(name); };
}

// ===================================================================== verdict
function showVerdict() {
  const { show } = S;
  S.verdictShown = true;
  sfx('gavel');
  const claim = show.final[show.claim];
  const established = /^claim established/i.test(show.outcome) || (/established/i.test(show.outcome) && !/not/i.test(show.outcome));
  const rows = show.facts.map((f, k) => {
    const v = show.final[f.id] ?? S.beliefAt[S.beliefAt.length - 1][f.id] ?? 50;
    return `<tr><td><i class="b-dot" style="background:${BeliefChart.COLORS[k % BeliefChart.COLORS.length]}"></i>${esc(f.id)}${f.id === show.claim ? ' <span class="b-claim">claim</span>' : ''}</td><td>${esc(f.description)}</td><td><b>${v.toFixed(1)}%</b></td><td>${esc(show.decisions[f.id] || (v >= show.threshold ? 'accepted' : 'unresolved'))}</td></tr>`;
  }).join('');
  $('#verdictBody').innerHTML = `
    <div class="verdict ${established ? 'yes' : 'no'}">
      <div class="v-icon">${established ? '✓' : '✕'}</div>
      <div><div class="v-outcome">${esc(show.outcome || (established ? 'Claim established' : 'Claim not established'))}</div>
      <div class="v-sub">${esc(show.facts.find(f => f.id === show.claim)?.description || show.claim)}: <b>${claim != null ? claim.toFixed(1) + '%' : '?'}</b> against a threshold of ${show.threshold}%</div></div>
    </div>
    <div class="v-bar"><div class="v-fill" style="width:${claim ?? 0}%"></div><div class="v-th" style="left:${show.threshold}%"><span>${show.threshold}%</span></div></div>
    <table class="v-table"><thead><tr><th>Fact</th><th>What it says</th><th>Belief</th><th>Decision</th></tr></thead><tbody>${rows}</tbody></table>`;
  openModal('#verdictModal');
}

// ===================================================================== cast & voices
function openCast(focusName) {
  const vs = Speech.voices;
  $('#voiceSummary').innerHTML = `${esc(voiceNote())} Changes are saved in this browser for this case.`;
  const opts = sel => ['<option value="">Browser default</option>'].concat(vs.slice().sort((a, b) => Speech.quality(b) - Speech.quality(a))
    .map(v => `<option value="${esc(v.voiceURI)}" ${v.voiceURI === sel ? 'selected' : ''}>${esc(v.name)} (${esc(v.lang)}${Speech.genderOf(v) ? ', ' + (Speech.genderOf(v) === 'F' ? 'female' : 'male') : ''})</option>`)).join('');
  const people = S.cast.filter(p => p.seat !== 'gallery');
  $('#castList').innerHTML = people.map(p => {
    const v = S.voices[p.name] || {};
    return `<div class="cast-row ${p.name === focusName ? 'focus' : ''}" data-name="${esc(p.name)}">
      <div class="cast-pic">${Portraits.svg(p)}</div>
      <div class="cast-who"><b>${esc(p.seat === 'clerk' ? 'Court clerk (reads the record)' : p.name)}</b><span class="muted small">${esc(SEAT_LABEL[p.seat] || p.role)}</span>
        <div class="seg small"><button class="seg-btn ${p.genderResolved === 'F' ? 'active' : ''}" data-g="F">Woman</button><button class="seg-btn ${p.genderResolved === 'M' ? 'active' : ''}" data-g="M">Man</button></div></div>
      <div class="cast-voice"><select class="v-sel">${opts(v.voiceURI)}</select>
        <div class="sliders"><label>Pitch <input type="range" class="v-pitch" min="0.5" max="1.6" step="0.02" value="${v.pitch ?? 1}"><output>${(v.pitch ?? 1).toFixed(2)}</output></label>
        <label>Speed <input type="range" class="v-rate" min="0.6" max="1.5" step="0.02" value="${v.rate ?? 1}"><output>${(v.rate ?? 1).toFixed(2)}</output></label></div></div>
      <button class="btn small v-test">▶ Test</button></div>`;
  }).join('');
  const save = () => {
    const saved = {};
    $$('#castList .cast-row').forEach(row => {
      const name = row.dataset.name;
      const v = { voiceURI: row.querySelector('.v-sel').value, pitch: +row.querySelector('.v-pitch').value, rate: +row.querySelector('.v-rate').value,
        gender: S.castBy[name]?.genderResolved };
      saved[name] = v;
      S.voices[name] = { voiceURI: v.voiceURI, pitch: v.pitch, rate: v.rate };
    });
    store.set('cast:' + S.show.title, saved);
  };
  $$('#castList .cast-row').forEach(row => {
    const name = row.dataset.name;
    row.querySelectorAll('input[type=range]').forEach(r => r.addEventListener('input', () => { r.nextElementSibling.textContent = (+r.value).toFixed(2); save(); }));
    row.querySelector('.v-sel').addEventListener('change', save);
    row.querySelector('.v-test').addEventListener('click', () => { save(); testVoice(name); });
    row.querySelectorAll('[data-g]').forEach(b => b.addEventListener('click', () => {
      const p = S.castBy[name];
      p.genderResolved = b.dataset.g;
      save();
      // pick a matching voice automatically for this person
      const pick = Speech.assign([p])[name];
      if (pick && pick.voiceURI) row.querySelector('.v-sel').value = pick.voiceURI;
      save();
      refreshPortraits();
      openCast(name);
    }));
  });
  openModal('#castModal');
  const f = $('#castList .cast-row.focus');
  if (f) f.scrollIntoView({ block: 'center' });
}

function refreshPortraits() {
  const keep = S.idx;
  Room.build(S.show, S.cast);
  buildTranscript();
  if (keep >= 0) { Room.setActive(S.show.lines[keep].seat); setStand(keep); renderTranscript(keep); renderCaption(S.show.lines[keep]); }
  Room.lightsOn(S.started);
}

function testVoice(name) {
  Speech.cancel();
  const p = S.castBy[name];
  const who = p.seat === 'clerk' ? 'the court clerk' : String(p.name).replace(/\s*\(.*\)/, '');
  const line = p.seat === 'judge' ? `Order in court. I am ${who}, and I will hear this case.`
    : p.seat === 'clerk' ? 'Exhibit admitted. The belief moves from fifty to seventy two percent.'
    : `My name is ${who}. ${p.seat === 'witness' ? 'I will tell the court what I saw.' : 'May it please the court.'}`;
  Speech.say(line, S.voices[name] || {}, { speed: speed() });
}

// ===================================================================== new hearing
let uploaded = null, runPoll = null, currentRun = null;
const STEP_NAMES = ['Input: case details', 'Structure: case objects and dispute graph', 'Evidence linking (NLU / LLM)', 'Admissibility (CSP)',
  'Law: retrieval and legal certainty', 'Burden of proof', "Planning: each lawyer's path", 'Hearing', 'Investigation', 'Fact decisions', 'Outcome: judgment'];

async function openNew() {
  $('#newForm').classList.remove('hidden');
  $('#runProgress').classList.add('hidden');
  $('#btnRun').classList.remove('hidden');
  $('#btnRun').disabled = false;
  $('#btnCancelNew').textContent = 'Cancel';
  $('#newError').classList.add('hidden');
  openModal('#newModal');
  try {
    const cases = await api('/api/cases');
    $('#caseList').innerHTML = cases.map((c, k) => `<label class="case-item"><input type="radio" name="case" value="${esc(c.file)}" ${k === 0 ? 'checked' : ''}>
      <div><b>${esc(c.title)}</b><span class="muted small">${esc(c.file)}${c.uploaded ? ' · uploaded' : ''}</span></div></label>`).join('') || '<p class="muted">No case files in cases/.</p>';
  } catch (e) { showNewError(e.message); }
}

function showNewError(msg) { const el = $('#newError'); el.textContent = msg; el.classList.remove('hidden'); }

function readUpload(file) {
  const fr = new FileReader();
  fr.onload = () => {
    try {
      const data = JSON.parse(fr.result);
      const need = ['title', 'parties', 'facts', 'witnesses', 'evidence', 'arguments', 'claim'].filter(k => !(k in data));
      if (need.length) throw new Error('This file is missing: ' + need.join(', '));
      uploaded = { name: file.name, data };
      $('#dropText').textContent = file.name;
      $('#uploadInfo').innerHTML = `<b>${esc(data.title)}</b><br>${data.facts.length} facts · ${data.witnesses.length} witnesses · ${data.evidence.length} exhibits · ${data.arguments.length} arguments`;
      $('#newError').classList.add('hidden');
    } catch (e) { uploaded = null; $('#uploadInfo').textContent = ''; showNewError('Cannot use this file: ' + e.message); }
  };
  fr.readAsText(file);
}

async function startRun() {
  const src = $('#newModal .seg-btn.active').dataset.src;
  const body = { llm: $('#llmMode').value, model: $('#llmModel').value.trim(), standard: $('#standard').value, chroma: $('#useChroma').checked };
  if (src === 'upload') {
    if (!uploaded) return showNewError('Choose a case JSON file first.');
    body.case_json = uploaded.data; body.upload_name = uploaded.name;
  } else {
    const r = $('#caseList input[name=case]:checked');
    if (!r) return showNewError('Pick a case.');
    body.case_file = r.value;
  }
  $('#btnRun').disabled = true;
  try {
    const { id } = await api('/api/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    currentRun = id;
    $('#newForm').classList.add('hidden');
    $('#runProgress').classList.remove('hidden');
    $('#btnRun').classList.add('hidden');
    $('#btnCancelNew').textContent = 'Stop run';
    $('#runSteps').innerHTML = STEP_NAMES.map((s, k) => `<li data-step="${k + 1}">${s}</li>`).join('');
    $('#spinner').classList.remove('hidden');
    pollRun(id);
  } catch (e) { $('#btnRun').disabled = false; showNewError(e.message); }
}

function pollRun(id) {
  clearTimeout(runPoll);
  const tick = async () => {
    let st;
    try { st = await api('/api/run_status?id=' + encodeURIComponent(id)); } catch (e) { $('#runState').textContent = e.message; return; }
    $('#runLog').textContent = st.log.join('\n');
    $('#runLog').scrollTop = $('#runLog').scrollHeight;
    $('#runElapsed').textContent = `${Math.round(st.elapsed)} s`;
    let reached = 0;
    for (const l of st.log) { const m = l.match(/^\[\s*(\d{1,2})\]/); if (m) reached = Math.max(reached, +m[1]); }
    $$('#runSteps li').forEach(li => { const k = +li.dataset.step; li.className = k < reached ? 'done' : k === reached ? 'now' : ''; });
    if (st.state === 'running') { $('#runState').textContent = reached ? `Step ${reached} of 11: ${STEP_NAMES[reached - 1]}` : 'Starting the simulator…'; runPoll = setTimeout(tick, 900); return; }
    $('#spinner').classList.add('hidden');
    if (st.state === 'done') {
      $$('#runSteps li').forEach(li => { li.className = 'done'; });
      $('#runState').textContent = 'Finished. Opening the courtroom…';
      currentRun = null;
      await loadRuns(id);
      await loadShow(id);
      setTimeout(() => closeModal('#newModal'), 500);
    } else {
      $('#runState').textContent = st.state === 'cancelled' ? 'The run was stopped.' : 'The simulator stopped with an error. The console output below says why.';
      $('#runProgress details').open = true;
      $('#btnCancelNew').textContent = 'Close';
      currentRun = null;
    }
  };
  tick();
}

// ===================================================================== modals and wiring
function openModal(sel) { $(sel).classList.remove('hidden'); }
function closeModal(sel) { $(sel).classList.add('hidden'); }

function setGraph(on) {
  $('#graphCard').classList.toggle('hidden', !on);
  ['#btnGraph', '#btnGraph2'].forEach(b => { $(b).setAttribute('aria-pressed', on); $(b).classList.toggle('on', on); });
  store.set('graphOn', on);
  if (on) BeliefChart.draw(S.idx);
}

function wire() {
  $('#btnPlay').onclick = toggle;
  $('#btnBegin').onclick = begin;
  $('#btnNext').onclick = () => { $('#caption').classList.remove('waiting'); goTo(S.idx + 1, S.playing || $('#optStep').checked); };
  $('#btnPrev').onclick = () => goTo(S.idx - 1, S.playing);
  const phaseIdx = () => S.show.phases.findIndex(p => S.idx >= p.start && S.idx <= p.end);
  $('#btnNextPhase').onclick = () => { const k = phaseIdx(); if (S.show.phases[k + 1]) goTo(S.show.phases[k + 1].start, S.playing); };
  $('#btnPrevPhase').onclick = () => {
    const k = phaseIdx(), p = S.show.phases[k];
    goTo(S.idx > p.start + 1 || k === 0 ? p.start : S.show.phases[k - 1].start, S.playing);
  };
  $('#seek').addEventListener('input', e => { S.token++; Speech.cancel(); render(+e.target.value, false); });
  $('#seek').addEventListener('change', e => goTo(+e.target.value, S.playing));
  $('#optVoice').addEventListener('change', () => { if (!$('#optVoice').checked) Speech.cancel(); });
  $('#speed').addEventListener('change', () => { if (S.playing) { const k = S.sentence; S.token++; Speech.cancel(); run(++S.token, k, true); } });

  $('#btnGraph').onclick = () => setGraph($('#graphCard').classList.contains('hidden'));
  $('#btnGraph2').onclick = () => setGraph($('#graphCard').classList.contains('hidden'));
  $('#btnGraphClose').onclick = () => setGraph(false);
  $('#optGhost').addEventListener('change', () => BeliefChart.draw(S.idx));
  $('#optTable').addEventListener('change', () => { $('#chartTable').classList.toggle('hidden', !$('#optTable').checked); BeliefChart.drawTable(S.idx); });

  $('#btnNew').onclick = openNew;
  $('#btnCast').onclick = () => S.show && openCast();
  $('#btnHelp').onclick = () => openModal('#helpModal');
  $('#btnReplay').onclick = () => { closeModal('#verdictModal'); S.verdictShown = false; S.lastSplash = null; goTo(0, true); };
  $('#btnResetVoices').onclick = () => { store.set('cast:' + S.show.title, {}); assignVoices(); openCast(); };
  $('#runSelect').addEventListener('change', e => e.target.value && loadShow(e.target.value).catch(err => alertBox(err.message)));
  $('#btnRun').onclick = startRun;
  $('#btnCancelNew').addEventListener('click', () => { if (currentRun) api('/api/cancel?id=' + encodeURIComponent(currentRun), { method: 'POST' }); clearTimeout(runPoll); });

  $$('#newModal .seg-btn').forEach(b => b.addEventListener('click', () => {
    $$('#newModal .seg-btn').forEach(x => x.classList.toggle('active', x === b));
    $('#srcPick').classList.toggle('hidden', b.dataset.src !== 'pick');
    $('#srcUpload').classList.toggle('hidden', b.dataset.src !== 'upload');
  }));
  $('#fileInput').addEventListener('change', e => e.target.files[0] && readUpload(e.target.files[0]));
  const drop = $('#drop');
  ['dragenter', 'dragover'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add('over'); }));
  ['dragleave', 'drop'].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove('over'); }));
  drop.addEventListener('drop', e => e.dataTransfer.files[0] && readUpload(e.dataTransfer.files[0]));

  $$('.tab').forEach(t => t.addEventListener('click', () => {
    $$('.tab').forEach(x => x.classList.toggle('active', x === t));
    $$('.tab-body').forEach(b => b.classList.toggle('hidden', b.id !== 'tab-' + t.dataset.tab));
    if (t.dataset.tab === 'transcript' && S.idx >= 0) renderTranscript(S.idx);
  }));
  $('#trSearch').addEventListener('input', e => {
    const q = e.target.value.trim().toLowerCase();
    $$('#transcript .tr-line').forEach(l => l.classList.toggle('hidden', !!q && !l.textContent.toLowerCase().includes(q)));
  });

  // delegated clicks: chips, people, jump links, voice tests, modal close
  document.addEventListener('click', e => {
    const t = e.target.closest('[data-ref], [data-goto], [data-test], [data-close], [data-page-go], .station .figure, .gal-person');
    if (!t) return;
    if (t.matches('[data-page-go]')) { closeModal('#infoModal'); return Pages.setPage(t.dataset.pageGo); }
    if (t.matches('[data-close]')) { const m = t.closest('.modal'); m && m.classList.add('hidden'); return; }
    if (t.matches('[data-ref]')) return openRef(t.dataset.ref);
    if (t.matches('[data-goto]')) { closeModal('#infoModal'); return goTo(+t.dataset.goto, S.playing); }
    if (t.matches('[data-test]')) return testVoice(t.dataset.test);
    if (t.matches('.gal-person')) return openPerson(t.dataset.name);
    if (t.matches('.figure')) {
      const seat = t.closest('.station').dataset.seat;
      const p = Room.people[seat];
      if (p && S.castBy[p.name]) openPerson(p.name);
      else if (p) openInfo(p.name, `<div class="person"><div class="person-pic">${Portraits.svg(p)}</div><div><p><b>${esc(p.role === 'plaintiff' ? 'Plaintiff (party)' : 'Defendant (party)')}</b></p><p class="muted">Parties sit with their counsel and do not speak in this simulation.</p></div></div>`);
    }
  });
  $$('.modal').forEach(m => m.addEventListener('click', e => { if (e.target === m) m.classList.add('hidden'); }));

  document.addEventListener('keydown', e => {
    if (e.target.matches('input[type=text], input[type=search], textarea, select')) return;
    const open = $$('.modal').find(m => !m.classList.contains('hidden'));
    if (e.key === 'Escape' && open) { open.classList.add('hidden'); return; }
    if (open || !S.show) return;
    if (e.key === ' ') { e.preventDefault(); toggle(); }
    else if (e.key === 'ArrowRight' && e.shiftKey) $('#btnNextPhase').click();
    else if (e.key === 'ArrowLeft' && e.shiftKey) $('#btnPrevPhase').click();
    else if (e.key === 'ArrowRight') { e.preventDefault(); $('#btnNext').click(); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); $('#btnPrev').click(); }
    else if (e.key.toLowerCase() === 'g') setGraph($('#graphCard').classList.contains('hidden'));
    else if (e.key.toLowerCase() === 'm') { $('#optVoice').checked = !$('#optVoice').checked; $('#optVoice').dispatchEvent(new Event('change')); }
    else if (e.key.toLowerCase() === 's') $('#optStep').checked = !$('#optStep').checked;
  });

  // remember options
  ['optVoice', 'optNotes', 'optStep', 'optPhasePause', 'optSfx', 'optFollow', 'optGhost'].forEach(id => {
    const el = document.getElementById(id);
    const v = store.get('opt:' + id, null);
    if (v !== null) el.checked = v;
    el.addEventListener('change', () => store.set('opt:' + id, el.checked));
  });
  const sp = store.get('opt:speed', null);
  if (sp) $('#speed').value = sp;
  $('#speed').addEventListener('change', () => store.set('opt:speed', $('#speed').value));
}

function alertBox(msg) { openInfo('Something went wrong', `<p>${esc(msg)}</p>`); }

async function main() {
  wire();
  Pages.init();
  BeliefChart.init({ onSeek: i => goTo(i, S.playing) });
  Speech.onVoices(() => {
    if (S.show) { assignVoices(); $('#scNote').textContent = voiceNote(); }
    showVoiceTip();
  });
  try {
    const runs = await loadRuns();
    if (runs.length) await loadShow(runs[0].id);
    else openNew();
  } catch (e) { alertBox('Could not load a run: ' + e.message); }
  if (store.get('graphOn', false)) setGraph(true);
}

main();
