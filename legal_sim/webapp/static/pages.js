/* The extra tabs: Explanations (why each line happened + the 11 pipeline steps),
   Dispute graph (exhibits -> facts <- arguments -> law), People & exhibits (rich cards).
   Uses globals from app.js (S, esc, chip, goTo, openRef, openPerson) at call time. */
'use strict';

const Pages = (() => {
  const MODULES = {
    csp: { name: 'Module 1 · Admissibility (CSP)', cls: 'm-csp' },
    minimax: { name: 'Module 1 · Adversarial search (minimax)', cls: 'm-csp' },
    plan: { name: 'Module 2 · Planning', cls: 'm-plan' },
    bayes: { name: 'Module 3 · Bayesian belief update', cls: 'm-bayes' },
    rl: { name: 'Module 4 · RL investigator', cls: 'm-rl' },
    nlu: { name: 'Module 4 · NLU', cls: 'm-rl' },
    agent: { name: 'Module 5 · LLM agents', cls: 'm-agent' },
    judge: { name: 'Judge agent · decision', cls: 'm-judge' },
    law: { name: 'Law retrieval · legal certainty', cls: 'm-law' },
  };
  let page = 'courtroom', stepShown = null;

  // ------------------------------------------------------------------ tiny markdown renderer
  function inline(s) {
    return esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>')
      .replace(/(^|[\s(])\*([^*]+)\*/g, '$1<i>$2</i>');
  }
  function markdown(md) {
    const out = [], lines = String(md || '').split('\n');
    for (let k = 0; k < lines.length; k++) {
      const l = lines[k];
      if (/^\s*\|/.test(l)) {
        const rows = [];
        while (k < lines.length && /^\s*\|/.test(lines[k])) rows.push(lines[k++]);
        k--;
        const cells = r => r.trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim());
        const body = rows.filter(r => !/^\s*\|[\s:|-]+\|\s*$/.test(r));
        const [head, ...rest] = body;
        out.push(`<div class="md-table"><table><thead><tr>${cells(head).map(c => `<th>${inline(c)}</th>`).join('')}</tr></thead><tbody>${rest.map(r => `<tr>${cells(r).map(c => `<td>${inline(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`);
      } else if (/^\s*- /.test(l)) {
        const items = [];
        while (k < lines.length && /^\s*- /.test(lines[k])) items.push(lines[k++].replace(/^\s*- /, ''));
        k--;
        out.push(`<ul>${items.map(i => `<li>${inline(i)}</li>`).join('')}</ul>`);
      } else if (/^>\s?/.test(l)) out.push(`<blockquote>${inline(l.replace(/^>\s?/, ''))}</blockquote>`);
      else if (/^#{1,4}\s/.test(l)) out.push(`<h5>${inline(l.replace(/^#+\s/, ''))}</h5>`);
      else if (l.trim()) out.push(`<p>${inline(l)}</p>`);
    }
    return out.join('');
  }

  // ------------------------------------------------------------------ why did this line happen?
  const pct = v => (v == null ? '?' : `${(+v).toFixed(1)}%`);
  const ev = id => S.show.evidence.find(e => e.id === id);
  const fact = id => S.show.facts.find(f => f.id === id);
  const arg = id => S.show.arguments.find(a => a.id === id);
  const person = name => S.castBy[name];
  const firstName = n => String(n || '').replace(/\s*\(.*\)/, '').replace(/^(Mr|Ms|Mrs|Dr|Inspector|Judge)\.?\s+/i, '').trim();

  function changeTable(changes) {
    if (!changes.length) return '';
    return `<table class="why-table"><thead><tr><th>Fact</th><th>Before</th><th>After</th><th>Change</th></tr></thead><tbody>${changes.map(c =>
      `<tr><td>${chip(c.fact)} ${esc(fact(c.fact)?.description || '')}</td><td>${pct(c.from)}</td><td><b>${pct(c.to)}</b></td><td class="${c.to >= c.from ? 'up' : 'down'}">${c.to >= c.from ? '▲ +' : '▼ '}${(c.to - c.from).toFixed(1)}</td></tr>`).join('')}</tbody></table>`;
  }

  function exclusiveNote(changes) {
    const ids = new Set(changes.map(c => c.fact));
    return (S.show.exclusive || []).filter(g => g.facts.filter(f => ids.has(f)).length >= 2)
      .map(g => `<p>${g.facts.map(chip).join(' and ')} are mutually exclusive (group <code>${esc(g.group)}</code>): exactly one can be true, so when one rises the other falls by the same amount and they always add up to 100%.</p>`).join('');
  }

  function claimNote(changes) {
    const c = changes.find(x => x.fact === S.show.claim);
    if (!c || changes.length < 2) return '';
    return `<p>The claim ${chip(S.show.claim)} moves too, even though this exhibit is not about it directly, because the claim depends on the facts it builds on (the dispute graph from step 2).</p>`;
  }

  function wording(line) {
    if (line.kind === 'note') return '';
    let html = '';
    if (line.via_llm) {
      html += `<p>The words were written by the LLM from a grounded draft. A grounding check then made sure it kept the draft's key words, numbers and citations, and added nothing new.</p>`;
      if (line.draft && line.draft.trim() !== line.text.trim()) html += `<details class="draft"><summary>Show the draft the reasoning modules produced</summary><p>${esc(line.draft)}</p></details>`;
    } else if (S.show.llm) {
      html += `<p>This line uses the grounded template written by the reasoning modules. The LLM's rewording was not used.</p>`;
    } else {
      html += `<p>This run used rule-based templates (no LLM), so this is the exact draft the reasoning modules produced.</p>`;
    }
    if (line.rejected && line.rejected.length) html += `<p class="warn">LLM rewordings rejected by the grounding check: ${line.rejected.map(esc).join('; ')}.</p>`;
    return `<div class="why-sub"><h5>How the words were made</h5>${html}</div>`;
  }

  function lawFor(cites) {
    const args = cites.map(arg).filter(Boolean).filter(a => a.authority);
    if (!args.length) return '';
    return `<div class="why-sub"><h5>Law behind the arguments (step 5)</h5><ul>${args.map(a => `<li>${chip(a.id)} ${esc(a.claim)}: top authority <b>${esc(a.authority)}</b>, legal certainty <b>${a.certainty}%</b>${a.counters && a.counters.length ? `, it answers ${a.counters.map(chip).join(' ')}` : ''}.</li>`).join('')}</ul></div>`;
  }

  /** Returns { mod, title, html, step } for one line. */
  function explain(line) {
    const t = line.text, show = S.show;
    let m;
    if (line.kind === 'note') {
      if ((m = t.match(/^(\w+) admitted/))) {
        const e = ev(m[1]);
        const link = e ? `It ${e.supports ? `supports ${chip(e.supports)}` : ''}${e.supports && e.contradicts ? ' and ' : ''}${e.contradicts ? `goes against ${chip(e.contradicts)}` : ''} (the link from step 3).` : '';
        return { mod: 'bayes', step: 8, title: `${m[1]} is admitted, so the beliefs are updated`,
          html: `<p>The admissibility check (CSP, step 4) found no rule that ${chip(m[1])} breaks, so the court admits it. ${link}</p>
            <p>The Bayesian model then updates each fact the exhibit is linked to. How far a belief moves depends on the exhibit's authenticity${e?.authenticity != null ? ` (${Math.round(e.authenticity * 100)}%)` : ''} and persuasiveness${e?.persuasiveness != null ? ` (${Math.round(e.persuasiveness * 100)}%)` : ''}, and on how reliable its witness is.</p>
            ${changeTable(line.changes)}${exclusiveNote(line.changes)}${claimNote(line.changes)}` };
      }
      if ((m = t.match(/^(\w+) excluded/))) {
        const r = (show.rulings || {})[m[1]] || '';
        return { mod: 'csp', step: 4, title: `${m[1]} is excluded`,
          html: `<p>The constraint solver checked ${chip(m[1])} against the rules of evidence before the hearing (step 4). It failed: <b>${esc(r.replace(/^EXCLUDED:\s*/, '') || 'a rule of evidence')}</b>.</p>
            <p>An excluded exhibit is never counted, so no belief changes. In the hearing the other side objects, quoting the failed rule, and the judge sustains the objection.</p>` };
      }
      if (/^\S+ (was impeached|clarified)/i.test(t)) {
        const who = t.split(' ')[0];
        const p = show.cast.find(c => firstName(c.name) === who);
        const conc = (p?.concessions || []).map(c => `<li>“${esc(c.text)}” <span class="muted">(${esc(c.trigger)}, about ${chip(c.evidence)})</span></li>`).join('');
        return { mod: 'bayes', step: 8, title: `${who} ${/impeached/i.test(t) ? 'was impeached' : 'clarified'} on cross-examination`,
          html: `<p>Cross-examination made the witness concede something. The simulator lowers how much their evidence is trusted (for example their opportunity to observe), and the Bayesian model recomputes the beliefs with the weaker evidence.</p>
            ${conc ? `<p>What the witness conceded:</p><ul>${conc}</ul>` : ''}${changeTable(line.changes)}${exclusiveNote(line.changes)}` };
      }
      if (/minimax/i.test(t)) {
        const seq = (t.match(/:\s*(.+?),\s*score/) || [])[1] || '';
        const score = (t.match(/score\s*([+-]?[\d.]+)/) || [])[1];
        return { mod: 'minimax', step: 8, title: 'The lawyers choose their order of play',
          html: `<p>Minimax treats the hearing as a two-player game. The plaintiff picks the move that is best for it, assuming the defence then picks its own best reply, and so on for a few moves. Each final position is scored by the beliefs it would produce.</p>
            <p>Expected sequence: <b>${esc(seq)}</b>. Score <b>${esc(score ?? '?')}</b>: above 0 favours the plaintiff, below 0 favours the defence.</p>` };
      }
      if (/re-planning/i.test(t)) {
        return { mod: 'plan', step: 7, title: 'A lawyer re-plans after the beliefs changed',
          html: `<p>Each lawyer has goals such as <code>Establish(f_present)</code> (step 6) and a plan to reach them (step 7). When a belief moves, the planner searches again with the new numbers.</p>
            <p>"unreachable (best X%)" means that even the best remaining sequence of actions cannot push that fact past the ${show.threshold}% threshold. X is the highest it could get.</p><p class="quote">${esc(t)}</p>` };
      }
      if (/plans at start/i.test(t)) {
        return { mod: 'plan', step: 7, title: 'Each side\'s plan before the hearing',
          html: `<p>The planner (breadth-first search over actions such as InterviewWitness, VerifyEvidence, PresentExhibit and RaiseObjection) looks for a sequence that reaches each goal. "N steps" means a plan was found. "unreachable" means no plan gets the fact above the threshold.</p><p class="quote">${esc(t)}</p>` };
      }
      if (/withdrawn/i.test(t)) return { mod: 'csp', step: 8, title: 'An argument is withdrawn', html: `<p>Every exhibit this argument relied on was excluded, so nothing admissible supports it and it is dropped.</p>` };
      if (/re-examination/i.test(t)) return { mod: 'agent', step: 8, title: 'Re-examination', html: `<p>The witness's own counsel asks them to restate what they know for certain. No new evidence comes in, so the beliefs stay the same.</p>` };
      return { mod: 'agent', step: 8, title: t.split(/\.\s/)[0].slice(0, 80), html: `<p class="quote">${esc(t)}</p>` };
    }

    // spoken lines
    const p = person(line.speaker) || {};
    if (line.seat === 'judge' && /findings/i.test(t)) {
      return { mod: 'judge', step: 11, title: 'gives the judgment',
        html: `<p>The judge compares every final belief with the proof threshold (<b>${show.threshold}%</b>, step 10). A fact at or above it is accepted, and the claim ${chip(show.claim)} must reach it for the plaintiff to win.</p>
          <p>The claim's final belief comes from its own evidence and is then adjusted by the facts it depends on. The strongest argument on each side is the one with the best mix of fact belief and legal certainty (step 5).</p>
          <p>Outcome: <b>${esc(show.outcome)}</b>.</p>${wording(line)}` };
    }
    if (line.seat === 'judge' && /sustain|overrul/i.test(t)) {
      const e = line.cites.find(c => ev(c));
      return { mod: 'csp', step: 4, title: 'rules on the objection',
        html: `<p>The ruling follows the admissibility check from step 4${e ? `: ${chip(e)} failed <b>${esc(((show.rulings || {})[e] || '').replace(/^EXCLUDED:\s*/, ''))}</b>` : ''}. A sustained objection means the exhibit is excluded and never counted.</p>${wording(line)}` };
    }
    if (line.seat === 'judge') {
      return { mod: 'agent', step: 1, title: 'opens the hearing', html: `<p>The judge states the case from step 1 and says who carries the burden of proof (step 6).</p>${wording(line)}` };
    }
    if (line.tag === 'objection') {
      const e = line.cites.find(c => ev(c));
      return { mod: 'plan', step: 7, title: `objects to ${line.cites.find(c => ev(c)) || 'an exhibit'}`,
        html: `<p>The defence plan includes <code>RaiseObjection(${esc(e || '…')})</code> (step 7), because the CSP found this exhibit breaks a rule${e ? `: <b>${esc(((show.rulings || {})[e] || '').replace(/^EXCLUDED:\s*/, ''))}</b>` : ''}. The objection cites the legal section behind that rule.</p>${wording(line)}` };
    }
    if (line.seat === 'investigator') {
      const st = (show.steps || []).find(s => s.number === 9);
      return { mod: 'rl', step: 9, title: 'investigates the open facts',
        html: `<p>After both cases, a reinforcement-learning agent (Q-learning) chooses fact-finding actions for each fact that is still unresolved. It is rewarded when a fact gets settled. It also checks the timeline for clashes between exhibits.</p>
          ${st ? `<div class="md">${markdown(st.markdown)}</div>` : ''}${wording(line)}` };
    }
    if (line.seat === 'witness') {
      const conc = (p.concessions || []).find(c => c.text && t.toLowerCase().includes(c.text.toLowerCase().slice(0, 25)));
      return { mod: 'agent', step: 8, title: conc ? 'answers, and makes a concession' : 'answers from own knowledge',
        html: `<p>A witness agent may only speak from its own knowledge (its hidden knowledge in the case file) and cannot invent facts.${p.reliability != null ? ` Reliability <b>${Math.round(p.reliability * 100)}%</b>, bias <b>${Math.round((p.bias || 0) * 100)}%</b>. These scores weigh their evidence in the Bayesian model.` : ''}</p>
          ${conc ? `<p class="warn">This answer is a concession (${esc(conc.trigger)}). It will lower trust in ${chip(conc.evidence)}.</p>` : ''}${wording(line)}` };
    }
    // counsel
    const side = line.seat === 'plaintiff' ? 'plaintiff' : 'defence';
    let what = 'Counsel follows their side\'s plan from step 7.', act = 'speaks';
    const exId = line.cites.find(c => ev(c));
    if (/tender/i.test(t)) { act = `tenders ${exId || 'an exhibit'}`; what = 'Counsel tenders an exhibit, which is the PresentExhibit action in their plan (step 7). Whether it is counted depends on the admissibility check (step 4).'; }
    else if (/how much of what you|actually see|yourself|cross/i.test(t)) { act = 'cross-examines'; what = 'Cross-examination: the other side tests the witness to bring out what they did not see or check themselves.'; }
    else if (/what you can state with certainty|re-exam/i.test(t)) { act = 're-examines'; what = 'Re-examination: counsel asks their own witness to restate only what they know for certain.'; }
    else if (/please (describe|tell)|^\w+, /i.test(t)) { act = 'examines a witness'; what = 'Counsel examines a witness (the InterviewWitness action in their plan). The question is built from the exhibits that witness can speak to.'; }
    else if (line.phase === 'Arguments') { act = 'argues'; what = 'Counsel argues in the order minimax chose, answering the other side\'s strongest argument.'; }
    else if (line.phase === 'Closing') { act = 'closes'; what = 'Closing: counsel names their strongest admitted exhibit and the fact beliefs behind each argument.'; }
    else if (line.phase === 'Opening') { act = 'opens'; what = 'Opening: counsel states their arguments and the law they rely on.'; }
    return { mod: line.phase === 'Arguments' ? 'minimax' : 'agent', step: line.phase === 'Arguments' || line.phase === 'Opening' ? 5 : 8,
      title: `${act} (for the ${side})`, html: `<p>${what}</p>${lawFor(line.cites)}${wording(line)}` };
  }

  // ------------------------------------------------------------------ Explanations tab
  function buildExplain() {
    const show = S.show;
    $('#stepChips').innerHTML = (show.steps || []).map(s => `<button class="step-chip" data-step="${s.number}" title="${esc(s.title)}"><b>${s.number}</b> ${esc(s.title.split(':')[0])}</button>`).join('');
    $$('#stepChips .step-chip').forEach(b => b.addEventListener('click', () => { $('#optStepFollow').checked = false; showStep(+b.dataset.step); }));
    showStep(1);
    if (!(show.steps || []).length) $('#stepBody').innerHTML = '<p class="muted">This run has no pipeline_report.md, so the steps cannot be shown.</p>';
    $('#explainList').innerHTML = show.lines.map(l => {
      const x = explain(l);
      return `<button class="ex-line" data-i="${l.i}"><span class="tr-num">${l.i + 1}</span><span class="mod-dot ${MODULES[x.mod].cls}"></span><span class="ex-l-text"><b>${esc(l.kind === 'note' ? 'Court record' : l.speaker)}</b> ${esc(x.title)}</span></button>`;
    }).join('');
    $$('#explainList .ex-line').forEach(b => b.addEventListener('click', () => goTo(+b.dataset.i, S.playing)));
    $('#moduleKey').innerHTML = Object.values(MODULES).filter((m, k, a) => a.findIndex(x => x.name === m.name) === k)
      .map(m => `<span><i class="mod-dot ${m.cls}"></i>${esc(m.name)}</span>`).join('');
  }

  function showStep(n) {
    const st = (S.show.steps || []).find(s => s.number === n);
    if (!st) return;
    stepShown = n;
    $$('#stepChips .step-chip').forEach(b => b.classList.toggle('active', +b.dataset.step === n));
    $('#stepBody').innerHTML = `<h4>Step ${st.number}. ${esc(st.title)}</h4><div class="md">${markdown(st.markdown)}</div>`;
  }

  function updateExplain(i) {
    if (i < 0) { $('#whyBody').innerHTML = '<p class="muted">Start the hearing or click a line on the right to see why it happened.</p>'; return; }
    const line = S.show.lines[i], x = explain(line), mod = MODULES[x.mod];
    $('#whyBody').innerHTML = `<div class="why-head"><span class="mod-badge ${mod.cls}">${esc(mod.name)}</span><span class="muted small">Line ${i + 1} · ${esc(line.phase)} · step ${x.step}</span></div>
      <h3 class="why-title">${esc(line.kind === 'note' ? x.title : `${line.speaker} ${x.title}`)}</h3>
      <div class="why-line"><b>${esc(line.kind === 'note' ? 'Court record' : line.speaker)}:</b> ${esc(line.text.replace(/\s*\[[^\]]*\]/g, ''))}</div>
      ${x.html}
      <p class="small"><button class="link" data-showstep="${x.step}">Open step ${x.step} of the pipeline →</button></p>`;
    $$('#whyBody [data-showstep]').forEach(b => b.addEventListener('click', () => { showStep(+b.dataset.showstep); $('#stepCard').scrollIntoView({ behavior: 'smooth', block: 'start' }); }));
    if ($('#optStepFollow').checked && x.step !== stepShown) showStep(x.step);
    $$('#explainList .ex-line').forEach(b => b.classList.toggle('current', +b.dataset.i === i));
    const cur = $(`#explainList .ex-line[data-i="${i}"]`);
    if (cur && page === 'explain') { const box = $('#explainList'); box.scrollTo({ top: cur.offsetTop - box.offsetTop - box.clientHeight / 3, behavior: 'smooth' }); }
  }

  // ------------------------------------------------------------------ Dispute graph tab
  let graphFocus = null;
  function graphModel() {
    const show = S.show;
    const lawNames = [...new Set(show.arguments.map(a => a.authority).filter(Boolean))];
    const nodes = [], edges = [];
    show.evidence.forEach(e => nodes.push({ id: e.id, col: 0, kind: 'ev', label: e.description }));
    show.facts.forEach(f => nodes.push({ id: f.id, col: 1, kind: 'fact', label: f.description }));
    show.arguments.forEach(a => nodes.push({ id: a.id, col: 2, kind: 'arg', side: a.side, label: a.claim }));
    lawNames.forEach((n, k) => nodes.push({ id: 'law' + k, col: 3, kind: 'law', label: n, title: n }));
    show.evidence.forEach(e => {
      if (e.supports) edges.push({ a: e.id, b: e.supports, kind: 'sup' });
      if (e.contradicts) edges.push({ a: e.id, b: e.contradicts, kind: 'con' });
    });
    show.arguments.forEach(a => {
      (a.facts || []).forEach(f => edges.push({ a: f, b: a.id, kind: 'rest' }));
      if (a.authority) edges.push({ a: a.id, b: 'law' + lawNames.indexOf(a.authority), kind: 'law', label: `${a.certainty}%` });
    });
    return { nodes, edges };
  }

  function drawGraph(i) {
    const show = S.show;
    if (!show || page !== 'graph') return;
    const svg = $('#dgraph'), box = $('#dgraphBox');
    const { nodes, edges } = graphModel();
    const W = Math.max(760, box.clientWidth);
    const cols = [0, 1, 2, 3].map(c => nodes.filter(n => n.col === c));
    const rowH = 46, top = 44;
    const H = top + Math.max(...cols.map(c => c.length)) * rowH + 16;
    const colX = [0.02, 0.30, 0.56, 0.80].map(f => f * W), colW = [0.235, 0.21, 0.2, 0.19].map(f => f * W);
    cols.forEach((c, k) => {
      const off = top + ((Math.max(...cols.map(x => x.length)) - c.length) * rowH) / 2;
      c.forEach((n, r) => { n.x = colX[k]; n.y = off + r * rowH; n.w = colW[k]; n.h = 36; });
    });
    const byId = Object.fromEntries(nodes.map(n => [n.id, n]));
    const exStatus = i >= 0 ? S.exhibitAt[i] : {};
    const beliefs = i >= 0 ? S.beliefAt[i] : show.initial;
    const line = i >= 0 ? show.lines[i] : null;
    const hot = new Set(line ? [...line.cites, ...line.changes.map(c => c.fact), ...(line.text.match(/\b(e_\w+|f_\w+|[pd]\d+)\b/g) || [])] : []);
    const related = new Set();
    if (graphFocus) { related.add(graphFocus); edges.forEach(e => { if (e.a === graphFocus) related.add(e.b); if (e.b === graphFocus) related.add(e.a); }); }

    let html = `<defs><marker id="arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L8 4 L0 8 z" fill="#9aa1ab"/></marker></defs>`;
    ['Exhibits', 'Facts (live belief)', 'Arguments', 'Top legal authority'].forEach((t, k) => {
      html += `<text x="${colX[k]}" y="22" class="dg-colhead">${t}</text>`;
    });
    for (const e of edges) {
      const A = byId[e.a], B = byId[e.b];
      if (!A || !B) continue;
      const left = A.col < B.col ? A : B, right = A.col < B.col ? B : A;
      const x1 = left.x + left.w, y1 = left.y + left.h / 2, x2 = right.x, y2 = right.y + right.h / 2;
      const excluded = (A.kind === 'ev' && exStatus[A.id] === 'excluded');
      const dim = graphFocus ? !(related.has(e.a) && related.has(e.b) && (e.a === graphFocus || e.b === graphFocus)) : false;
      const mx = (x1 + x2) / 2;
      html += `<path d="M${x1} ${y1} C${mx} ${y1}, ${mx} ${y2}, ${x2} ${y2}" class="dg-edge ${e.kind} ${excluded ? 'cut' : ''} ${dim ? 'dim' : ''}"/>`;
      if (e.label && !dim) html += `<text x="${x2 - 6}" y="${y2 - 6}" text-anchor="end" class="dg-elabel">${esc(e.label)}</text>`;
    }
    for (const n of nodes) {
      const dim = graphFocus && !related.has(n.id);
      let cls = `dg-node ${n.kind}`, sub = '';
      if (n.kind === 'ev') {
        const st = exStatus[n.id];
        cls += ' ' + (st || 'unheard');
        sub = st === 'admitted' ? '✓ admitted' : st === 'excluded' ? '✕ excluded' : st === 'tendered' ? 'tendered' : 'not heard yet';
      }
      if (n.kind === 'arg') cls += n.side === 'Plaintiff' ? ' p' : ' d';
      if (hot.has(n.id)) cls += ' hot';
      if (dim) cls += ' dim';
      const label = String(n.title || n.label || '');
      const maxChars = Math.floor((n.w - (n.kind === 'law' ? 12 : 70)) / 6.3);
      const short = label.length > maxChars ? label.slice(0, Math.max(4, maxChars - 1)) + '…' : label;
      html += `<g class="${cls}" data-node="${esc(n.id)}" transform="translate(${n.x} ${n.y})"><title>${esc(n.id)}: ${esc(label)}</title>
        <rect width="${n.w}" height="${n.h}" rx="8"/>`;
      if (n.kind === 'fact') {
        const v = beliefs[n.id] ?? 50;
        html += `<rect class="dg-bar-bg" x="8" y="${n.h - 8}" width="${n.w - 16}" height="4" rx="2"/><rect class="dg-bar" x="8" y="${n.h - 8}" width="${(n.w - 16) * v / 100}" height="4" rx="2" fill="${BeliefChart.colorOf(show, n.id)}"/>
          <line x1="${8 + (n.w - 16) * show.threshold / 100}" x2="${8 + (n.w - 16) * show.threshold / 100}" y1="${n.h - 10}" y2="${n.h - 2}" stroke="#8a6a3a" stroke-width="1.5"/>
          <text x="8" y="15" class="dg-id">${esc(n.id)}</text><text x="${n.w - 8}" y="15" text-anchor="end" class="dg-val">${v.toFixed(1)}%</text>`;
      } else if (n.kind === 'law') {
        html += `<text x="8" y="22" class="dg-label">${esc(short)}</text>`;
      } else {
        html += `<text x="8" y="15" class="dg-id">${esc(n.id)}</text><text x="8" y="29" class="dg-label">${esc(short)}</text>`;
        if (sub) html += `<text x="${n.w - 8}" y="15" text-anchor="end" class="dg-sub">${sub}</text>`;
      }
      html += `</g>`;
    }
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.setAttribute('width', W); svg.setAttribute('height', H);
    svg.innerHTML = html;
    svg.querySelectorAll('.dg-node').forEach(g => {
      g.addEventListener('click', () => { const id = g.dataset.node; graphFocus = graphFocus === id ? null : id; drawGraph(S.idx); nodeDetail(id); });
    });
  }

  function nodeDetail(id) {
    const show = S.show, box = $('#dgDetail');
    if (!graphFocus) { box.innerHTML = '<p class="muted">Click a box to highlight its links and read about it. Click it again to clear.</p>'; return; }
    if (id.startsWith('law')) {
      const name = graphModel().nodes.find(n => n.id === id)?.label;
      const args = show.arguments.filter(a => a.authority === name);
      box.innerHTML = `<h4>${esc(name)}</h4><p>Found by law retrieval (step 5) as the best match for: ${args.map(a => `${chip(a.id)} (certainty ${a.certainty}%)`).join(', ')}.</p><p class="muted small">Legal certainty is how well the retrieved law fits the argument's legal issue.</p>`;
      return;
    }
    const e = ev(id), f = fact(id), a = arg(id);
    if (e) box.innerHTML = `<h4>${chip(id)} exhibit</h4><p>${esc(e.description)}</p><p>${e.supports ? `Supports ${chip(e.supports)}. ` : ''}${e.contradicts ? `Goes against ${chip(e.contradicts)}.` : ''}</p><p>Admissibility: <b>${esc((show.rulings || {})[id] || '?')}</b></p><p><button class="btn small" data-ref="${esc(id)}">Full exhibit card</button></p>`;
    else if (f) box.innerHTML = `<h4>${chip(id)} fact</h4><p>${esc(f.description)}</p><p>Belief now <b>${pct((S.idx >= 0 ? S.beliefAt[S.idx] : show.initial)[id])}</b>${S.idx >= show.lines.length - 1 ? `, final decision <b>${esc(show.decisions[id] || '')}</b>` : ''}.</p><p>Exhibits for it: ${show.evidence.filter(x => x.supports === id).map(x => chip(x.id)).join(' ') || 'none'}. Against it: ${show.evidence.filter(x => x.contradicts === id).map(x => chip(x.id)).join(' ') || 'none'}.</p>`;
    else if (a) box.innerHTML = `<h4>${chip(id)} ${esc(a.side)} argument</h4><p>${esc(a.claim)}</p><p>Rests on facts ${a.facts.map(chip).join(' ')}. Uses exhibits ${a.evidence.map(chip).join(' ')}.</p><p>Legal issue: ${esc(a.legal_issue)}</p>${a.authority ? `<p>Top authority <b>${esc(a.authority)}</b>, certainty <b>${a.certainty}%</b>${a.counters?.length ? `. It answers ${a.counters.map(chip).join(' ')}` : ''}.</p>` : ''}`;
  }

  // ------------------------------------------------------------------ People & exhibits tab
  function impactOf(id) {
    const l = S.show.lines.find(x => x.kind === 'note' && new RegExp('^' + id + ' admitted').test(x.text));
    return l ? l.changes : [];
  }

  function meter(label, v, tone) {
    if (v == null) return '';
    return `<div class="meter"><span>${label}</span><div class="m-bar"><div style="width:${v * 100}%;background:${tone}"></div></div><b>${Math.round(v * 100)}%</b></div>`;
  }

  function buildPeople() {
    const show = S.show;
    const people = S.cast.filter(p => p.seat !== 'clerk');
    $('#peopleGrid').innerHTML = people.map(p => {
      const lines = show.lines.filter(l => l.speaker === p.name);
      const events = show.lines.filter(l => l.i <= S.idx && l.kind === 'note' && /^\S+ (was impeached|clarified)/i.test(l.text) && l.text.startsWith(firstName(p.name) + ' '));
      return `<div class="pcard">
        <div class="pc-top"><div class="pc-pic">${Portraits.svg(p)}</div><div><b>${esc(p.name)}</b><div class="muted small">${esc(SEAT_LABEL[p.seat] || p.role)}${p.side ? ' · ' + esc(p.side) : ''}${p.absent ? ' · does not appear in court' : ''}</div>
          <div class="small">Speaks ${lines.length} time${lines.length === 1 ? '' : 's'}</div></div></div>
        ${meter('Reliability', p.reliability, '#1baf7a')}${meter('Bias', p.bias, '#eb6834')}
        ${p.statement ? `<h5>Their statement</h5><p class="quote">“${esc(p.statement)}”</p>` : ''}
        ${p.hidden_knowledge ? `<details><summary>What they actually know (hidden knowledge)</summary><p>${esc(p.hidden_knowledge)}</p></details>` : ''}
        ${(p.concessions || []).length ? `<h5>What they concede when pressed</h5><ul>${p.concessions.map(c => `<li>“${esc(c.text)}” <span class="muted small">(${esc(c.trigger)}, ${chip(c.evidence)})</span></li>`).join('')}</ul>` : ''}
        ${events.length ? `<h5>In the hearing</h5><ul>${events.map(l => `<li><button class="link" data-goto="${l.i}">Line ${l.i + 1}</button> ${esc(l.text.split('.')[0])}: ${l.changes.map(c => `${c.fact} ${c.to >= c.from ? '▲' : '▼'}${Math.abs(c.to - c.from).toFixed(1)}`).join(', ')}</li>`).join('')}</ul>` : ''}
        ${(p.exhibits || []).length ? `<h5>Exhibits they are the source of</h5><div class="chips">${p.exhibits.map(chip).join(' ')}</div>` : ''}
        <div class="row">${lines.length ? `<button class="btn small" data-goto="${lines[0].i}">First line</button>` : ''}${lines.length ? `<button class="btn small" data-test="${esc(p.name)}">Hear voice</button>` : ''}</div>
      </div>`;
    }).join('');
  }

  function updatePeopleExhibits(i) {
    const show = S.show;
    const st = i >= 0 ? S.exhibitAt[i] : {};
    $('#exhibitGrid').innerHTML = show.evidence.map(e => {
      const ruling = (show.rulings || {})[e.id] || '';
      const impact = impactOf(e.id);
      const heard = st[e.id];
      const changed = e.link_same === false;
      const usedBy = show.arguments.filter(a => a.evidence.includes(e.id));
      return `<div class="xcard ${heard || 'unheard'}">
        <div class="xc-top"><b>${esc(e.id)}</b><span class="ex-type">${esc(e.type)}</span><span class="ex-status ${heard || ''}">${heard === 'admitted' ? '✓ Admitted' : heard === 'excluded' ? '✕ Excluded' : heard === 'tendered' ? 'Tendered' : 'Not heard yet'}</span></div>
        <p>${esc(e.description)}</p>
        <div class="small muted">Offered by ${esc(e.offered_by || '?')}${e.source_witness ? ` through ${esc(e.source_witness)}` : ''}${e.event_time ? ` · time ${esc(e.event_time)}` : ''}${e.location ? ` · ${esc(e.location)}` : ''}${e.days_old != null ? ` · ${e.days_old} days old` : ''}</div>
        ${meter('Authenticity', e.authenticity, '#2a78d6')}${meter('Persuasive', e.persuasiveness, '#7a5cc4')}
        <p class="small">${e.supports ? `Supports ${chip(e.supports)} ` : ''}${e.contradicts ? `· against ${chip(e.contradicts)}` : ''}${changed ? ' <span class="warn">(differs from the case file; step 3)</span>' : ''}${e.link_by ? `<br><span class="muted">Link proposed by: ${esc(e.link_by)}</span>` : ''}</p>
        <p class="small">CSP ruling (step 4): <b class="${/^EXCLUDED/.test(ruling) ? 'down' : 'up'}">${esc(ruling || '?')}</b></p>
        ${impact.length && heard === 'admitted' ? `<p class="small">When admitted: ${impact.map(c => `${chip(c.fact)} ${pct(c.from)} → <b>${pct(c.to)}</b>`).join(', ')}</p>` : impact.length ? '<p class="small muted">Its effect on the beliefs shows once it is admitted.</p>' : ''}
        ${usedBy.length ? `<p class="small">Used by arguments ${usedBy.map(a => chip(a.id)).join(' ')}</p>` : ''}
      </div>`;
    }).join('');
  }

  // ------------------------------------------------------------------ tabs and mini player
  function setPage(p) {
    page = p;
    store.set('page', p);
    $$('.page-tab').forEach(t => t.classList.toggle('active', t.dataset.page === p));
    $$('.page').forEach(el => el.classList.toggle('hidden', el.id !== 'page-' + p));
    $('#miniPlayer').classList.toggle('hidden', p === 'courtroom');
    if (S.show) update(S.idx);
    if (p === 'courtroom') BeliefChart.draw(S.idx);
  }

  function updateMini(i) {
    const line = i >= 0 ? S.show.lines[i] : null;
    const p = line && S.castBy[line.speaker];
    $('#miniPic').innerHTML = p ? Portraits.svg(p) : '';
    $('#miniWho').textContent = line ? (line.kind === 'note' ? 'Court record' : line.speaker) : 'Not started';
    $('#miniText').textContent = line ? line.text.replace(/\s*\[[^\]]*\]/g, '') : 'Press play to start the hearing.';
    $('#miniPos').textContent = line ? `Line ${i + 1} of ${S.show.lines.length} · ${line.phase}` : '';
    $('#miniPlay').innerHTML = S.playing ? '<svg viewBox="0 0 24 24"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg>' : '<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>';
  }

  function build() {
    graphFocus = null;
    buildExplain();
    buildPeople();
    nodeDetail(null);
    update(-1);
  }

  function update(i) {
    if (!S.show) return;
    updateMini(i);
    if (page === 'explain') updateExplain(i);
    if (page === 'graph') drawGraph(i);
    if (page === 'people') { buildPeople(); updatePeopleExhibits(i); }
  }

  function init() {
    $$('.page-tab').forEach(t => t.addEventListener('click', () => setPage(t.dataset.page)));
    $('#miniPlay').addEventListener('click', () => { toggle(); updateMini(S.idx); });
    $('#miniPrev').addEventListener('click', () => goTo(S.idx - 1, S.playing));
    $('#miniNext').addEventListener('click', () => goTo(S.idx + 1, S.playing));
    window.addEventListener('resize', () => page === 'graph' && drawGraph(S.idx));
    const saved = store.get('page', 'courtroom');
    setPage(['courtroom', 'explain', 'graph', 'people'].includes(saved) ? saved : 'courtroom');
  }

  return { init, build, update, setPage, explain, markdown, get page() { return page; } };
})();
