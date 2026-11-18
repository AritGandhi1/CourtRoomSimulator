/* Illustrated portraits, drawn as SVG from a person's name, role and seat.
   The same name always gives the same face, so a person looks the same in every view. */
'use strict';

const Portraits = (() => {
  const SKIN = ['#f0c8a4', '#e3b48e', '#d6a37b', '#c99168', '#b97f57', '#a87049'];
  const HAIR = ['#2a201b', '#33251d', '#1e1916', '#45311f', '#3d2c24'];
  const SOFT = ['#9cc3e6', '#f2b8a2', '#a9d6c2', '#f3d38b', '#c9b6e4', '#f0a8bf', '#b9d58f', '#9fd3dc'];

  const FEMALE_NAMES = /\b(meena|priya|anita|farah|neha|pooja|sunita|kavita|asha|riya|sneha|divya|aisha|ayesha|fatima|lakshmi|radha|sita|geeta|gita|nisha|shreya|ananya|isha|kriti|swati|rekha|rani|maya|zoya|sara|sarah|ritu|deepa|meera|anjali|nandini|aarti|arti|shalini|leela|jaya|uma|tara|pallavi|preeti|seema|shilpa|smita|sonia|tanvi|vandana|mary|anna|emma|olivia|linda|susan|jessica|lisa|emily|grace|hannah|nina|rosa|julia|laura|kate|helen)\b/i;
  const MALE_NAMES = /\b(arjun|karan|ravi|vikram|rohan|suresh|ramesh|rajesh|amit|anil|sunil|rahul|raj|sanjay|vijay|ajay|manoj|deepak|ashok|mahesh|ganesh|naveen|nikhil|kunal|varun|vivek|aditya|akash|harish|prakash|mohan|sohan|kishore|ankit|imran|farhan|salman|john|james|robert|michael|david|peter|paul|mark|tom|thomas|george|daniel|kabir|aryan|dev|yash|manish|pankaj|gaurav|siddharth|om|hari)\b/i;

  function hash(s) {
    let h = 2166136261;
    for (const ch of String(s)) { h ^= ch.codePointAt(0); h = Math.imul(h, 16777619); }
    return h >>> 0;
  }
  function rng(seed) {
    let a = seed || 1;
    return () => { a |= 0; a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }

  /** 'F', 'M' or '' from an explicit setting, a title (Ms., Mr.) or a common first name. */
  function guessGender(person) {
    const v = String(person.voice || person.gender || '').toLowerCase();
    if (/^f|woman|female/.test(v)) return 'F';
    if (/^m|man|male/.test(v)) return 'M';
    const n = String(person.name || '');
    if (/\b(ms|mrs|miss|smt|madam|lady|mx)\b\.?/i.test(n)) return /\bmx\b/i.test(n) ? '' : 'F';
    if (/\b(mr|shri|sir|sri)\b\.?/i.test(n)) return 'M';
    if (FEMALE_NAMES.test(n)) return 'F';
    if (MALE_NAMES.test(n)) return 'M';
    return '';
  }

  /** What the person wears, from where they sit and the words in their name and role. */
  function outfitFor(person) {
    const seat = person.seat, text = `${person.name || ''} ${person.role || ''}`.toLowerCase();
    if (seat === 'judge') return 'robe';
    if (seat === 'plaintiff' || seat === 'defence') return 'advocate';
    if (seat === 'clerk') return 'clerk';
    if (seat === 'investigator' || /inspector|police|constable|officer|detective/.test(text)) return 'police';
    if (/guard|security|watchman/.test(text)) return 'guard';
    if (/doctor|nurse|medical/.test(text)) return 'doctor';
    if (seat === 'company' || /pvt|ltd|inc\b|corp|company|foods|bank|limited|llp/.test(text)) return 'suit';
    if (/director|manager|finance|auditor|accountant|admin|\bit\b|erp|engineer|analyst|colleague|officer|executive|forensic/.test(text)) return 'office';
    return 'casual';
  }

  function needsGlasses(person, r) {
    const text = `${person.name || ''} ${person.role || ''}`.toLowerCase();
    if (/admin|\bit\b|erp|auditor|analyst|engineer|forensic|accountant/.test(text)) return true;
    if (person.seat === 'judge') return true;
    return r() < 0.2;
  }

  function shade(hex, amt) {
    const n = parseInt(hex.slice(1), 16);
    const c = [n >> 16, (n >> 8) & 255, n & 255].map(v => Math.max(0, Math.min(255, Math.round(v + amt))));
    return '#' + c.map(v => v.toString(16).padStart(2, '0')).join('');
  }

  /** Returns SVG markup (viewBox 0 0 100 120) for one person. */
  function svg(person, opts = {}) {
    const r = rng(hash(person.name || 'x'));
    const g = person.genderResolved || guessGender(person) || (r() < 0.5 ? 'F' : 'M');
    const outfit = opts.outfit || outfitFor(person);
    const skin = SKIN[Math.floor(r() * SKIN.length)];
    const skinDark = shade(skin, -22);
    const older = person.seat === 'judge' || r() < 0.15;
    const hair = older ? (person.seat === 'judge' ? '#a7a29c' : '#6d645c') : HAIR[Math.floor(r() * HAIR.length)];
    const soft = SOFT[Math.floor(r() * SOFT.length)];
    const soft2 = SOFT[Math.floor(r() * SOFT.length)];
    const glasses = needsGlasses(person, r);
    const beard = g === 'M' && outfit !== 'robe' && r() < 0.28;
    const hairStyle = g === 'F' ? (r() < 0.45 ? 'bun' : 'long') : (r() < 0.5 ? 'side' : 'short');
    const id = 'p' + hash((person.name || '') + outfit).toString(36);

    const parts = [];
    parts.push(`<defs><clipPath id="${id}c"><rect x="0" y="0" width="100" height="120"/></clipPath></defs><g clip-path="url(#${id}c)">`);

    // hair behind the head
    if (hairStyle === 'long') parts.push(`<path d="M27 46 C24 24 38 14 50 14 C63 14 77 24 73 46 C76 66 75 82 70 92 L30 92 C25 82 24 66 27 46 Z" fill="${hair}"/>`);
    if (hairStyle === 'bun') parts.push(`<circle cx="50" cy="17" r="9" fill="${hair}"/>`);

    // body and clothes
    const torso = 'M8 122 C8 96 26 84 50 84 C74 84 92 96 92 122 Z';
    parts.push(`<rect x="43" y="64" width="14" height="24" rx="5" fill="${skinDark}"/>`);
    switch (outfit) {
      case 'robe':
        parts.push(`<path d="${torso}" fill="#3d404c"/>`,
          `<path d="M30 92 C38 100 44 112 46 122 L54 122 C56 112 62 100 70 92 C62 88 56 86 50 86 C44 86 38 88 30 92 Z" fill="#4a4e5c"/>`,
          `<path d="M41 85 L50 101 L59 85 C56 84 53 83.5 50 83.5 C47 83.5 44 84 41 85 Z" fill="#ffffff"/>`,
          `<rect x="46.6" y="92" width="3" height="14" rx="1" fill="#ffffff"/><rect x="50.4" y="92" width="3" height="14" rx="1" fill="#ffffff"/>`);
        break;
      case 'advocate':
        parts.push(`<path d="${torso}" fill="#363a45"/>`,
          `<path d="M40 85 L50 106 L60 85 C57 84 53.5 83.5 50 83.5 C46.5 83.5 43 84 40 85 Z" fill="#ffffff"/>`,
          `<path d="M40 85 L46 104 L36 122 L28 122 C30 104 34 92 40 85 Z" fill="#2c2f38"/><path d="M60 85 L54 104 L64 122 L72 122 C70 104 66 92 60 85 Z" fill="#2c2f38"/>`,
          `<rect x="46.8" y="93" width="2.8" height="12" rx="1" fill="#ffffff" stroke="#d9d9d9" stroke-width=".4"/><rect x="50.4" y="93" width="2.8" height="12" rx="1" fill="#ffffff" stroke="#d9d9d9" stroke-width=".4"/>`);
        break;
      case 'police':
        parts.push(`<path d="${torso}" fill="#c9a96b"/>`,
          `<path d="M40 85 L50 97 L60 85 C57 84 53 83.5 50 83.5 C47 83.5 43 84 40 85 Z" fill="#b8975a"/>`,
          `<rect x="18" y="92" width="14" height="4" rx="1.5" fill="#a88449"/><rect x="68" y="92" width="14" height="4" rx="1.5" fill="#a88449"/>`,
          `<rect x="30" y="103" width="11" height="9" rx="1.5" fill="none" stroke="#a88449" stroke-width="1"/><rect x="59" y="103" width="11" height="9" rx="1.5" fill="none" stroke="#a88449" stroke-width="1"/>`,
          `<circle cx="64.5" cy="99" r="2.2" fill="#e8c766"/>`, `<line x1="50" y1="97" x2="50" y2="122" stroke="#a88449" stroke-width="1"/>`);
        break;
      case 'guard':
        parts.push(`<path d="${torso}" fill="#5a6c92"/>`,
          `<path d="M40 85 L50 98 L60 85 C57 84 53 83.5 50 83.5 C47 83.5 43 84 40 85 Z" fill="#c9d8ee"/>`,
          `<rect x="58" y="100" width="12" height="6" rx="1.5" fill="#f1e2a6"/>`, `<line x1="50" y1="98" x2="50" y2="122" stroke="#495a7d" stroke-width="1"/>`);
        break;
      case 'clerk':
        parts.push(`<path d="${torso}" fill="#b9c6d4"/>`,
          `<path d="M41 85 L50 104 L59 85 C56 84 53 83.5 50 83.5 C47 83.5 44 84 41 85 Z" fill="#ffffff"/>`,
          g === 'M' ? `<path d="M48.5 90 L51.5 90 L53 108 L50 112 L47 108 Z" fill="#7d93b8"/>` : `<circle cx="50" cy="92" r="1.6" fill="#e7c36a"/>`);
        break;
      case 'doctor':
        parts.push(`<path d="${torso}" fill="#fbfbfb" stroke="#e1e1e1" stroke-width=".6"/>`,
          `<path d="M41 85 L50 102 L59 85 C56 84 53 83.5 50 83.5 C47 83.5 44 84 41 85 Z" fill="${soft}"/>`,
          `<path d="M38 88 C34 104 40 112 46 112" fill="none" stroke="#5d6470" stroke-width="1.5"/><circle cx="46.5" cy="112" r="2.2" fill="#5d6470"/>`);
        break;
      case 'suit':
        parts.push(`<path d="${torso}" fill="#76839a"/>`,
          `<path d="M41 85 L50 104 L59 85 C56 84 53 83.5 50 83.5 C47 83.5 44 84 41 85 Z" fill="#ffffff"/>`,
          g === 'M' ? `<path d="M48.5 89 L51.5 89 L53.5 107 L50 111 L46.5 107 Z" fill="${shade(soft, -50)}"/>` : `<circle cx="50" cy="90" r="1.5" fill="#efe1b0"/>`,
          `<path d="M41 85 L47 103 L38 122 L30 122 C32 104 35 92 41 85 Z" fill="#69768c"/><path d="M59 85 L53 103 L62 122 L70 122 C68 104 65 92 59 85 Z" fill="#69768c"/>`);
        break;
      case 'office': {
        const shirt = soft;
        parts.push(`<path d="${torso}" fill="${shirt}"/>`,
          `<path d="M41 84 L46 94 L50 87 L54 94 L59 84 C56 83.5 53 83.2 50 83.2 C47 83.2 44 83.5 41 84 Z" fill="${shade(shirt, 18)}" stroke="${shade(shirt, -25)}" stroke-width=".5"/>`,
          `<line x1="50" y1="88" x2="50" y2="122" stroke="${shade(shirt, -25)}" stroke-width=".6"/>`);
        if (g === 'M' && r() < 0.5) parts.push(`<path d="M48.6 88 L51.4 88 L53 106 L50 110 L47 106 Z" fill="${shade(soft2, -45)}"/>`);
        if (glasses) parts.push(`<path d="M42 86 L46 108 M58 86 L54 108" stroke="#5470a6" stroke-width="1"/><rect x="43" y="107" width="14" height="9" rx="1.5" fill="#ffffff" stroke="#5470a6" stroke-width=".8"/>`);
        break;
      }
      default: {
        if (g === 'F') {
          parts.push(`<path d="${torso}" fill="${soft}"/>`,
            `<path d="M42 85 C45 90 55 90 58 85" fill="none" stroke="${shade(soft, -30)}" stroke-width="1"/>`,
            `<path d="M66 86 C58 96 40 108 30 122 L40 122 C48 110 62 100 72 92 Z" fill="${shade(soft2, -10)}" opacity=".85"/>`);
        } else {
          parts.push(`<path d="${torso}" fill="${soft}"/>`,
            `<path d="M42 85 C45 91 55 91 58 85" fill="none" stroke="${shade(soft, -30)}" stroke-width="1.2"/>`);
        }
      }
    }

    // head
    parts.push(`<ellipse cx="31.5" cy="50" rx="3.6" ry="5.4" fill="${skinDark}"/><ellipse cx="68.5" cy="50" rx="3.6" ry="5.4" fill="${skinDark}"/>`);
    parts.push(`<ellipse cx="50" cy="48" rx="18.5" ry="22" fill="${skin}"/>`);
    if (beard) parts.push(`<path d="M32 52 C33 68 42 72 50 72 C58 72 67 68 68 52 C64 62 58 64 50 64 C42 64 36 62 32 52 Z" fill="${hair}" opacity=".85"/>`);

    // hair in front
    if (g === 'F') {
      parts.push(`<path d="M31 50 C28 26 40 17 50 17 C61 17 72 26 69 50 C66 37 60 30 52 28 C47 33 39 37 31 50 Z" fill="${hair}"/>`);
    } else if (hairStyle === 'side') {
      parts.push(`<path d="M31.5 45 C30 24 42 18 51 18 C63 18 71 26 68.5 45 C67 36 62 31 56 29 C48 30 40 31 34 38 Z" fill="${hair}"/>`);
    } else {
      parts.push(`<path d="M31.5 44 C31 24 41 19 50 19 C60 19 69 24 68.5 44 C66 34 59 29.5 50 29.5 C41 29.5 34 34 31.5 44 Z" fill="${hair}"/>`);
    }

    // caps
    if (outfit === 'police') parts.push(`<path d="M29 32 C29 20 40 15 50 15 C60 15 71 20 71 32 Z" fill="#b8975a"/><rect x="27" y="30" width="46" height="5" rx="2" fill="#6b5534"/><circle cx="50" cy="24" r="3" fill="#e8c766"/>`);
    if (outfit === 'guard') parts.push(`<path d="M30 33 C30 21 40 16 50 16 C60 16 70 21 70 33 Z" fill="#4d5f86"/><path d="M28 32 L72 32 L76 36 L28 36 Z" fill="#3c4b6d"/><rect x="46" y="22" width="8" height="5" rx="1" fill="#f1e2a6"/>`);

    // face
    const browY = 40.5;
    parts.push(`<path d="M38.5 ${browY} Q43 ${browY - 2.5} 47 ${browY}" stroke="${shade(hair, -5)}" stroke-width="1.6" fill="none" stroke-linecap="round"/>`,
      `<path d="M53 ${browY} Q57 ${browY - 2.5} 61.5 ${browY}" stroke="${shade(hair, -5)}" stroke-width="1.6" fill="none" stroke-linecap="round"/>`);
    parts.push(`<g class="eyes"><ellipse cx="43" cy="47" rx="2.3" ry="2.7" fill="#2a211c"/><ellipse cx="57" cy="47" rx="2.3" ry="2.7" fill="#2a211c"/>`,
      `<circle cx="43.8" cy="46.1" r=".7" fill="#fff"/><circle cx="57.8" cy="46.1" r=".7" fill="#fff"/></g>`);
    if (glasses) parts.push(`<g fill="none" stroke="#4b4f58" stroke-width="1.1"><rect x="36.5" y="42" width="12.5" height="9.5" rx="3.5"/><rect x="51" y="42" width="12.5" height="9.5" rx="3.5"/><path d="M49 46 Q50 45 51 46"/></g>`);
    parts.push(`<path d="M50 49 C49 54 48 56 50.5 57" stroke="${skinDark}" stroke-width="1.2" fill="none" stroke-linecap="round"/>`);
    if (g === 'F') parts.push(`<ellipse cx="39" cy="56" rx="3.4" ry="2" fill="#e9967a" opacity=".22"/><ellipse cx="61" cy="56" rx="3.4" ry="2" fill="#e9967a" opacity=".22"/>`);
    // mouth: a closed smile, plus an open mouth that is animated while the person speaks
    parts.push(`<path class="mouth-closed" d="M44.5 61.5 Q50 65 55.5 61.5" stroke="#9a4f45" stroke-width="1.6" fill="none" stroke-linecap="round"/>`,
      `<ellipse class="mouth-open" cx="50" cy="62.5" rx="4.2" ry="3" fill="#7a3a34"/>`);
    parts.push('</g>');

    return `<svg class="portrait" viewBox="0 0 100 120" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">${parts.join('')}</svg>`;
  }

  return { svg, guessGender, outfitFor, hash };
})();
