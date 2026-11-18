/* Text to speech with the browser's own voices (Web Speech API), one distinct voice per person.
   Microsoft Edge on Windows offers the best voices ("Online (Natural)", including Indian English
   voices such as Neerja and Prabhat). Chrome offers Google voices plus the Windows ones. */
'use strict';

const Speech = (() => {
  const synth = window.speechSynthesis;
  let voices = [];
  const listeners = [];
  let lastCancel = 0;
  const live = new Set();      // keep utterances referenced (Chrome drops events of collected ones)

  const FEMALE = /zira|hazel|susan|heera|neerja|aria|jenny|sonia|libby|natasha|clara|emma|ava|michelle|samantha|karen|moira|tessa|fiona|veena|kalpana|swara|female|linda|catherine|elizabeth|sarah|maisie|mia|molly|hollie|abbi|bella|isla|emily|nancy|jane|ashley|amber|cora|monica|sara\b|victoria|allison|serena|kate|joanna|salli|kimberly|ivy|kendra|raveena|aditi|shruti|ananya|aashi|kajal|google us english|zoe|rosa|ada|eva|nova|shimmer|lily|hannah|olivia|ivy|freya|jessa|leah|aisha/i;
  const MALE = /david|mark|george|ravi|prabhat|guy|ryan|thomas|william|liam|christopher|eric|roger|steffan|brian|andrew|davis|tony|jason|daniel|alex|fred|oliver|arthur|rishi|\bmale|james|matthew|brandon|jacob|elliot|alfie|ethan|noah|aarav|kunal|hemant|madhur|valluvar|richard|sean|connor|mitchell|duncan|wayne|aaron|lee|neil|ralph|rocko|grandpa|reed|eddy|kai|luca|derek|dennis|ollie/i;

  function refresh() {
    voices = (synth ? synth.getVoices() : []).slice();
    listeners.forEach(fn => fn(voices));
  }
  if (synth) {
    refresh();
    synth.addEventListener?.('voiceschanged', refresh);
    if (!('onvoiceschanged' in synth) || !voices.length) {
      let tries = 0;
      const t = setInterval(() => { refresh(); if (voices.length || ++tries > 20) clearInterval(t); }, 250);
    }
  }

  const english = () => voices.filter(v => /^en([-_]|$)/i.test(v.lang));
  const usable = () => (english().length ? english() : voices);

  function genderOf(v) {
    const n = v.name;
    if (FEMALE.test(n) && !MALE.test(n)) return 'F';
    if (MALE.test(n) && !FEMALE.test(n)) return 'M';
    if (/female/i.test(n)) return 'F';
    if (/\bmale/i.test(n)) return 'M';
    return '';
  }

  function quality(v) {
    const n = v.name.toLowerCase();
    let s = 0;
    if (/natural|neural|online|premium|enhanced/.test(n)) s += 5;
    if (/google/.test(n)) s += 2;
    if (/en[-_]in/i.test(v.lang)) s += 3;
    else if (/en[-_]gb/i.test(v.lang)) s += 1.5;
    else if (/en[-_](us|au|ie|ca|nz)/i.test(v.lang)) s += 1;
    if (v.localService === false) s += 0.5;
    if (/espeak|compact|novelty|whisper|bad news|bells|boing|bubbles|cellos|jester|organ|superstar|trinoids|zarvox|albert|hysterical|wobble/.test(n)) s -= 8;
    return s;
  }

  const ROLE_TUNING = {   // base rate / pitch per seat, so the room sounds varied
    judge: { rate: 0.9, pitch: 0.92 },
    plaintiff: { rate: 1.0, pitch: 1.0 },
    defence: { rate: 1.02, pitch: 0.98 },
    witness: { rate: 0.97, pitch: 1.04 },
    investigator: { rate: 0.96, pitch: 0.95 },
    clerk: { rate: 1.05, pitch: 1.0 },
  };
  const REUSE_PITCH = [1, 0.86, 1.14, 0.78, 1.22, 0.92, 1.08];

  /** Picks a voice for every cast member: different voices first, then the same voice at a different pitch. */
  function assign(cast) {
    const pool = usable().map(v => ({ v, g: genderOf(v), q: quality(v), used: 0 })).sort((a, b) => b.q - a.q);
    const out = {};
    for (const p of cast) {
      const want = p.genderResolved;
      let cands = pool.filter(x => x.g === want);
      let fallback = false;
      if (!cands.length) { cands = pool.filter(x => !x.g); }
      if (!cands.length) { cands = pool; fallback = true; }
      let best = null;
      for (const c of cands) {     // fewest uses first, then quality
        if (!best || c.used < best.used || (c.used === best.used && c.q > best.q)) best = c;
      }
      const tune = ROLE_TUNING[p.seat] || ROLE_TUNING.witness;
      let pitch = tune.pitch, rate = tune.rate;
      if (best) {
        pitch *= REUSE_PITCH[best.used % REUSE_PITCH.length];
        if (fallback && best.g && best.g !== want) pitch *= want === 'F' ? 1.25 : 0.8;
        best.used++;
      }
      out[p.name] = { voiceURI: best ? best.v.voiceURI : '', pitch: +pitch.toFixed(2), rate: +rate.toFixed(2) };
    }
    return out;
  }

  function byURI(uri) {
    return voices.find(v => v.voiceURI === uri) || null;
  }

  /** Speaks one piece of text. Resolves when it ends, errors or is cancelled. */
  function say(text, setting, handlers = {}) {
    return new Promise(resolve => {
      if (!synth || !text.trim()) return resolve('empty');
      const u = new SpeechSynthesisUtterance(text);
      const v = byURI(setting.voiceURI);
      if (v) { u.voice = v; u.lang = v.lang; } else { u.lang = 'en-IN'; }
      u.rate = Math.max(0.3, Math.min(2.5, (setting.rate || 1) * (handlers.speed || 1)));
      u.pitch = Math.max(0, Math.min(2, setting.pitch || 1));
      u.volume = handlers.volume ?? 1;
      let done = false;
      const words = text.split(/\s+/).length;
      const limit = (words / (2.6 * u.rate)) * 1000 * 2 + 4000;  // watchdog in case 'end' never fires
      const finish = why => { if (done) return; done = true; clearTimeout(dog); live.delete(u); resolve(why); };
      const dog = setTimeout(() => finish('timeout'), limit);
      u.onstart = () => handlers.onStart && handlers.onStart();
      u.onend = () => finish('end');
      u.onerror = e => finish(e.error || 'error');
      u.onboundary = e => { if (e.name === 'word' || e.name === undefined) handlers.onWord && handlers.onWord(e.charIndex); };
      live.add(u);
      // a short gap after a cancel lets the voice start cleanly instead of clipping the first word
      const go = () => { synth.speak(u); if (synth.paused) synth.resume(); };
      if (Date.now() - lastCancel < 200 || synth.speaking || synth.pending) { if (synth.speaking || synth.pending) synth.cancel(); setTimeout(go, 180); }
      else go();
    });
  }

  function cancel() { if (synth) { synth.cancel(); lastCancel = Date.now(); } }

  return {
    supported: !!synth,
    get voices() { return usable(); },
    get allVoices() { return voices; },
    onVoices(fn) { listeners.push(fn); if (voices.length) fn(voices); },
    genderOf, quality, assign, say, cancel, byURI,
  };
})();
