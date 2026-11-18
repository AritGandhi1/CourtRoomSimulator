"""End-to-end runner.

First the 11-step pipeline (src/simulator/pipeline.py): input, structure, evidence links,
admissibility, law, burden of proof, planning, hearing, investigation, fact decisions, and the
judgment (or adjournment and later judgment). Then, unless --skip-analysis, a module-by-module
analysis of the same case.

    python main.py                       # offline: templates, local authorities file
    python main.py --llm ollama          # require a local Ollama model
    python main.py --case cases/novatech_leak_badge.json   # a case where the court adjourns
    python main.py --chroma-dir ../chroma_db
    python main.py --from-text           # build testimony from the witness statements (NLU)

Writes outputs/pipeline_report.md, outputs/hearing_transcript.md and outputs/results.md.
"""

import argparse
import json
import copy
import io
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path

from src.simulator.adversarial_search import LegalMinimax, categorize_evidence, detect_counters
from src.simulator.bayesian_model import BayesianBeliefNetwork, LegalUncertaintyEvaluator, generate_confidence_report
from src.simulator.case_loader import DEFAULT_CASE, load_case
from src.simulator.dispute_graph import DisputeGraph, events_near, timeline_conflicts
from src.simulator.hearing import Hearing
from src.simulator.judge_agent import JudgeAgent
from src.simulator.legal_kb import LocalRetriever, get_retriever, retrieve_precedents
from src.simulator.llm import get_llm
from src.simulator.nlu import EvidenceLinker, StatementExtractor, apply_statement_nlu, compare_with_case
from src.simulator.pipeline import Pipeline
from src.simulator.planner import EvidenceRuledInadmissible, Goal, LegalPlanner, WitnessChangesStory
from src.simulator.rl_agent import InvestigationEnv, greedy_rollout, train

OUT = Path(__file__).resolve().parent / "outputs"


def section(md, title):
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")
    md.append(f"\n## {title}\n")


def fresh(case_path, retriever, from_text=False, extractor_llm=None, link=False):
    """A new copy of the case with admissibility and authorities filled in."""
    d = load_case(case_path)
    prepare(d, from_text, link, extractor_llm)
    JudgeAgent("Rao").preside_over_admissibility(d, verbose=False)
    retrieve_precedents(d, retriever, verbose=False)
    LegalUncertaintyEvaluator(d).evaluate_arguments(verbose=False)
    detect_counters(d)
    return d


def prepare(d, from_text=False, link=False, llm=None):
    """Optional text-driven steps: evidence-to-fact links (--link-evidence) and testimony from statements (--from-text)."""
    if link:
        EvidenceLinker.apply(d, EvidenceLinker(d, llm).propose())
    if from_text:
        apply_nlu(d, llm)


apply_nlu = apply_statement_nlu  # kept under its old name


# Plain reason for each admissibility ground, and words the judgment must use when it explains it
GROUND_REASON = {
    "Source": ("no reliable source or custodian vouches for the record", ("source", "custodian")),
    "Authenticity": ("its authenticity was not established", ("authentic",)),
    "Electronic-record certificate": ("it has no certificate for an electronic record", ("certificate",)),
    "Hearsay": ("it is hearsay: it repeats what someone else said", ("hearsay",)),
    "Competence": ("its source cannot give evidence in court", ("competen", "anonymous")),
    "Privilege": ("it is a privileged communication between lawyer and client", ("privilege",)),
    "Procedure": ("it was obtained without following lawful procedure", ("procedure", "consent", "lawful")),
    "Contents of document": ("it describes a document that is not itself in evidence", ("document", "contents")),
    "Bias": ("the witness is too biased to be relied on", ("bias",)),
}
WRONG_REASONS = ("relevan", "lack of evidence", "credibility", "legal representation")  # seen in llama's drafts
JUDGMENT_RETRIES = 2  # the LLM gets the list of problems and rewrites, at most this many times


def write_llm_opinion(pipe, llm, out):
    """The LLM writes the judgment freely, in its own words, from the computed findings.
    Its text is checked (ids, numbers, verdict, names, placeholders, exclusion reasons, standard);
    if a check fails the LLM is told what is wrong and rewrites it. Nothing it writes is edited:
    the attempt with the fewest problems is kept, and the checks are listed underneath."""
    from src.simulator.llm import PERCENT_PATTERN, ids_in_text
    h, d, res = pipe.hearing, pipe.dispute, pipe.hearing.result
    sustained = [r for r in h.rulings if r["ruling"] == "sustained"]
    decision = res["text"].split("Recommendation:", 1)[-1].strip()
    findings = {
        "case_title": d.title, "background": d.background_facts, "parties": d.parties,
        "final_claim": {"id": d.claim_id, "description": d.fact_by_id(d.claim_id).description if d.claim_id else None},
        "standard": h.standard_label, "threshold": f"{h.threshold:.0%}",
        "facts": {f.id: {"description": f.description, "belief": f"{res['probabilities'][f.id]:.1%}"} for f in d.facts},
        "excluded_evidence": {r["evidence"]: {
            "description": d.evidence_by_id(r["evidence"]).description,
            "reason": "; ".join(GROUND_REASON.get(g, (g,))[0] for g in r["grounds"]),
            "authority": r["authority"]} for r in sustained},
        "admitted_evidence": {e.id: e.description for e in d.evidence if e.is_admissible},
        "arguments": [{"id": r["id"], "side": r["side"], "claim": r["claim"], "facts": f"{r['factual']:.1%}",
                       "law": f"{r['legal']:.1%}"} for r in res["arguments"] if not r.get("excluded")],
        "authorities": sorted({p.citation for a in d.arguments for p in a.retrieved if p.relevance >= 0.25}),
        "strongest_arguments": res.get("strongest_arguments"),
        "verdict": "established" if res["claim_established"] else "not established",
        "decision_reason": decision,
    }
    system = ("You are Judge Rao writing the reasoned judgment in a simulated Indian civil case about a fictional dispute. "
              "Write it in your own words, as a judge would: the issue, the evidence admitted and excluded and why, "
              "the findings on each fact, the strongest argument and main weakness of each side, the law, and the decision. "
              "Use only the FINDINGS given; do not invent evidence, people, numbers or authorities. Cite ids in square "
              "brackets, e.g. [e_erp_log]. Rules: write the case title and party names exactly as in 'case_title' and "
              "'parties'; never write placeholders such as [insert date], leave out anything not given; for each "
              "excluded item give the reason in its 'reason' field and no other; the standard of proof is exactly "
              "'standard', name no other standard; the decision must be the 'verdict' for the reason in "
              "'decision_reason'. About 400 to 600 words, in Markdown.")
    allowed = ({f.id for f in d.facts} | {e.id for e in d.evidence} | {a.id for a in d.arguments}
               | {w.id for w in d.witnesses} | {p.id for a in d.arguments for p in a.retrieved})
    known_numbers = set(PERCENT_PATTERN.findall(json.dumps(findings)))

    def problems(text):
        low = text.lower()
        found = []
        unknown = sorted(ids_in_text(text) - allowed)
        if unknown:
            found.append(f"cites ids that are not in the case: {', '.join(unknown)}")
        numbers = sorted(set(PERCENT_PATTERN.findall(text)) - known_numbers)
        if numbers:
            found.append(f"uses percentages that are not in the findings: {', '.join(numbers)}")
        if ("not established" in low) != (not res["claim_established"]):
            found.append(f"does not state the verdict '{findings['verdict']}'")
        for name in [d.title] + list(d.parties.values()):
            if name and name.lower() not in low:
                found.append(f"does not write '{name}' exactly")
        if re.search(r"\[(insert|date|case no|tbd|name)[^\]]*\]", low):
            found.append("contains a placeholder in square brackets")
        for r in sustained:
            lines = [ln for ln in low.splitlines() if r["evidence"] in ln]
            words = [w for g in r["grounds"] for w in GROUND_REASON.get(g, ("", (g.lower(),)))[1]]
            if not lines:
                found.append(f"does not mention the excluded item {r['evidence']}")
            elif (not any(w in ln for ln in lines for w in words)
                  or any(w in ln for ln in lines for w in WRONG_REASONS if w not in " ".join(words))):
                found.append(f"gives the wrong reason for excluding {r['evidence']} "
                             f"(it should be: {findings['excluded_evidence'][r['evidence']]['reason']})")
        for other in ("beyond reasonable doubt", "clear and convincing"):
            if other in low and other not in h.standard_label.lower():
                found.append(f"names a standard of proof that was not applied ('{other}')")
        if len(text.split()) < 150:
            found.append("is too short or cut off")
        return found

    llm.purpose = "free-written judgment"
    user = json.dumps(findings, ensure_ascii=False, indent=1)
    attempts = []
    for _ in range(1 + JUDGMENT_RETRIES):
        if attempts:
            user = (json.dumps(findings, ensure_ascii=False, indent=1) + "\n\nYOUR PREVIOUS DRAFT:\n" + attempts[-1][0]
                    + "\n\nFix these problems and return the whole judgment again:\n- " + "\n- ".join(attempts[-1][1]))
        text = (llm.chat_text(system, user) or "").strip() or "(the model returned nothing)"
        attempts.append((text, problems(text)))
        llm.mark(f"attempt {len(attempts)}: {len(attempts[-1][1])} problem(s)")
        if not attempts[-1][1]:
            break
    text, final = min(attempts, key=lambda a: len(a[1]))
    body = [f"# Judgment written by {llm.name}", "",
            "*This text was written by the model from the computed findings and is reproduced unchanged. "
            "The simulator's own decision is in pipeline_report.md; the checks below compare the two.*", "",
            "---", "", text, "", "---", "", "## Automatic checks of the text above", ""]
    body += [f"- {p}" for p in final] or ["- All checks passed: ids, percentages, verdict, case and party names, "
                                          "no placeholders, exclusion reasons, standard of proof."]
    body += ["", f"Attempts: {len(attempts)} (" + "; ".join(f"{i + 1}: {len(p)} problem(s)" for i, (_, p) in
                                                      enumerate(attempts)) + "). The attempt with the fewest problems is shown."]
    (out / "llm_judgment.md").write_text("\n".join(body) + "\n", encoding="utf-8")
    return {"problems": final, "attempts": len(attempts)}


def write_end_to_end_log(out, args, pipe, retriever, llm, started, seconds, opinion):
    """One file that logs the whole run: settings, every step with its timing and result,
    every LLM call with its purpose, prompt, raw answer and what the simulator did with it."""
    import json
    h = pipe.hearing
    lines = [f"# End-to-end log: {pipe.dispute.title}", "",
             f"- Started: {started}; total time {seconds / 60:.1f} min",
             f"- Command: `{' '.join(['main.py'] + (sys.argv[1:] if len(sys.argv) > 1 else []))}`",
             f"- Case file: `{args.case}`", f"- Knowledge base: {retriever.name}",
             f"- LLM: {llm.name if llm else 'none (templates)'}", f"- Proof threshold: {args.threshold:.0%}", ""]
    lines += ["## 1. Steps", "", "| Step | Took (s) |", "|---|---|"]
    lines += [f"| {s.number}. {s.title} | {s.data.get('seconds', '')} |" for s in pipe.steps]
    lines += ["", "Full results of every step: `pipeline_report.md`.", ""]
    lines += ["## 2. Evidence links (step 3)", "", "| Evidence | Used | Source | Note |", "|---|---|---|---|"]
    for r in next((s.data.get("rows") for s in pipe.steps if s.number == 3), []):
        used = " / ".join(x or "-" for x in r["proposed"]) if r["proposed"] else "case file"
        lines.append(f"| {r['evidence']} | {used} | {r['source']} | {r.get('flag', '')} |")
    lines += ["", "## 3. Hearing lines: draft vs what was said", "",
              "| # | Phase | Speaker | Words used | Reasons LLM rewordings were rejected |", "|---|---|---|---|---|"]
    n = 0
    for u in h.transcript:
        if u.role == "system":
            continue
        n += 1
        lines.append(f"| {n} | {u.phase} | {u.speaker} | {'LLM' if u.via_llm else 'draft'} | "
                     f"{'; '.join(dict.fromkeys(u.rejected)) if u.rejected else ''} |")
    lines += ["", "Each line's draft and final text are in `run_audit.json`.", ""]
    if llm:
        lines += [f"## 4. Every LLM call ({len(llm.log)})", "",
                  "Prompts are shortened here; the full prompts and answers are in `llm_calls.jsonl`.", ""]
        for e in llm.log:
            user = e["user"] if len(e["user"]) <= 600 else e["user"][:600] + " …"
            raw = (e["raw"] or "") if len(e["raw"] or "") <= 800 else e["raw"][:800] + " …"
            lines += [f"### Call {e['n']}: {e['purpose']} ({e['seconds']} s)", "",
                      f"**Verdict:** {e['verdict'] or 'not recorded'}", "", "Prompt (user part):", "", "```", user, "```", "",
                      "Answer:", "", "```", raw, "```", ""]
        if opinion is not None:
            lines += ["## 5. The model's own judgment", "",
                      f"Written to `llm_judgment.md`, unchanged, after {opinion['attempts']} attempt(s). "
                      f"Problems left: {'; '.join(opinion['problems']) or 'none'}.", ""]
    lines += ["## Outcome", "", f"**{'Claim established' if h.result['claim_established'] else 'Claim not established'}**"
              + (" (after adjournment)" if h.adjournment else "") + ".", "", f"> {h.result['text']}", ""]
    (out / "end_to_end_log.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--case", default=str(DEFAULT_CASE))
    ap.add_argument("--llm", choices=["auto", "ollama", "rule"], default="auto")
    ap.add_argument("--model", default="llama3.2")
    ap.add_argument("--chroma-dir", default=None, help="ChromaDB folder (default: ./chroma_db, one nested chroma_db level accepted)")
    ap.add_argument("--no-chroma", action="store_true", help="ignore ChromaDB and use only the local knowledge-base file")
    ap.add_argument("--standard", choices=["serious", "civil"], default="serious",
                    help="serious: balance of probabilities with heightened scrutiny for a serious allegation (70%%); "
                         "civil: plain balance of probabilities (50%%)")
    ap.add_argument("--threshold", type=float, default=None, help="override the threshold set by --standard")
    ap.add_argument("--episodes", type=int, default=3000)
    ap.add_argument("--from-text", action="store_true")
    ap.add_argument("--link-evidence", action="store_true",
                    help="(default) the LLM, or the rules without one, decides which fact each item supports")
    ap.add_argument("--keep-case-links", action="store_true",
                    help="use the case file's supports/contradicts links instead of the proposed ones")
    ap.add_argument("--skip-analysis", action="store_true", help="run only the 11-step pipeline")
    ap.add_argument("--out-dir", default=None, help="folder for the outputs (default: outputs/)")
    ap.add_argument("--no-llm-opinion", action="store_true",
                    help="with an LLM, skip the judgment the model writes freely in its own words")
    args = ap.parse_args(argv)
    args.link_evidence = not args.keep_case_links
    labels = {"serious": "balance of probabilities with heightened scrutiny for a serious allegation (70%)",
              "civil": "balance of probabilities (50%)"}
    if args.threshold is None:
        args.threshold = 0.7 if args.standard == "serious" else 0.5
        standard_label = labels[args.standard]
    else:
        standard_label = f"custom proof threshold ({args.threshold:.0%})"

    md = ["# Legal simulator results", ""]
    retriever = LocalRetriever() if args.no_chroma else get_retriever(args.chroma_dir)
    if args.no_chroma:
        print("[KB] --no-chroma: using the local authorities file only.")
    try:
        llm = get_llm(args.llm, args.model)
    except RuntimeError as exc:  # --llm ollama without a running server: say so plainly, no traceback
        sys.exit(f"[LLM] {exc}")
    md.append(f"- Case: `{Path(args.case).name}`\n- Knowledge base: {retriever.name}\n"
              f"- LLM: {llm.name if llm else 'none (rule-based templates)'}\n- Proof threshold: {args.threshold:.0%}")

    # ================= The 11-step pipeline =================
    print(f"\n{'=' * 70}\nPIPELINE (steps 1 to 11)\n{'=' * 70}")
    pipe = Pipeline(args.case, retriever, llm, threshold=args.threshold, rl_episodes=args.episodes,
                    use_proposed_links=args.link_evidence, from_text=args.from_text, standard_label=standard_label)
    import json
    import time
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    t0 = time.time()
    result = pipe.run()
    out = Path(args.out_dir) if args.out_dir else OUT
    out.mkdir(parents=True, exist_ok=True)
    (out / "pipeline_report.md").write_text(pipe.report_markdown() + "\n", encoding="utf-8")
    (out / "hearing_transcript.md").write_text(pipe.hearing.transcript_markdown(), encoding="utf-8")
    links = next((s.data.get("rows") for s in pipe.steps if s.number == 3), [])
    (out / "run_audit.json").write_text(json.dumps({"evidence_links": links, "hearing": pipe.hearing.audit(),
                                                   "llm": llm.name if llm else None,
                                                   "knowledge_base": retriever.name}, indent=2, default=str),
                                        encoding="utf-8")
    opinion = None
    if llm and not args.no_llm_opinion:
        opinion = write_llm_opinion(pipe, llm, out)
    if llm:
        with (out / "llm_calls.jsonl").open("w", encoding="utf-8") as fh:
            for entry in llm.log:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    write_end_to_end_log(out, args, pipe, retriever, llm, started, time.time() - t0, opinion)
    print(f"[out] Wrote {out}")
    if args.skip_analysis:
        print(f"\nWrote {out / 'pipeline_report.md'} and {out / 'hearing_transcript.md'}")
        return result
    md.append("\nThis file analyses each module separately on the same case. The step-by-step run is in "
              "`outputs/pipeline_report.md`.")

    # ---------------- Module 4 NLU ----------------
    section(md, "Module 4 (NLU): statements to structured evidence")
    d = load_case(args.case)
    x = StatementExtractor(d, llm)
    md.append("| Witness | Sentence | Fact | Direction | Times | Hedge score | First-hand |\n|---|---|---|---|---|---|---|")
    for w in d.witnesses:
        for c in x.extract(w):
            print(f"  {w.id}: {c.fact_id} {c.direction} times={c.times} hedge={c.opportunity} first_hand={c.first_hand} | {c.sentence}")
            md.append(f"| {w.id} | {c.sentence} | {c.fact_id or '-'} | {c.direction or '-'} | {', '.join(c.times) or '-'} "
                      f"| {c.opportunity} | {'yes' if c.first_hand else 'no'} |")
    rows = compare_with_case(d, x)
    ok = sum(r["ok"] for r in rows)
    print(f"  NLU matches the hand-coded testimony on {ok}/{len(rows)} items")
    md.append(f"\nNLU drafts match the hand-coded testimony on **{ok}/{len(rows)}** items.")
    for r in rows:
        if not r["ok"]:
            md.append(f"- `{r['evidence']}` differs: {r.get('checks', r.get('note'))}")

    section(md, "Module 4 (NLU): which fact each evidence item supports")
    linker = EvidenceLinker(load_case(args.case), llm)
    links = linker.propose()
    md.append("| Evidence | Case file (supports / contradicts) | Proposed | By | Agrees |\n|---|---|---|---|---|")
    for r in links:
        show = lambda pair: " / ".join(x or "-" for x in pair) if pair else "no proposal"
        md.append(f"| {r['evidence']} | {show(r['case'])} | {show(r['proposed'])} | {r['source']} | {'yes' if r['agree'] else 'no'} |")
        print(f"  {r['evidence']}: case {r['case']} proposed {r['proposed']} by {r['source']}")
    agree = sum(r["agree"] for r in links)
    md.append(f"\nProposed links agree with the case file on **{agree}/{len(links)}** items"
              + (f"; {linker.llm_rejected} LLM answers were rejected and replaced by the rules." if llm else ".")
              + (" These links are **in use** for this run (`--link-evidence`)." if args.link_evidence
                 else " The case file's links are in use; add `--link-evidence` to use these instead."))
    print(f"  Evidence links agree with the case file on {agree}/{len(links)} items")

    # ---------------- Module 1 ----------------
    section(md, "Module 1: admissibility CSP and evidence categories")
    d = load_case(args.case)
    prepare(d, args.from_text, args.link_evidence, llm)
    verdicts = JudgeAgent("Rao").preside_over_admissibility(d)
    buckets = categorize_evidence(d)
    md.append("| Evidence | Type | Ruling |\n|---|---|---|")
    for e in d.evidence:
        md.append(f"| {e.id} | {e.type} | {'ADMITTED' if verdicts[e.id][0] else 'REJECTED: ' + verdicts[e.id][1]} |")
    md.append("\n" + "\n".join(f"- **{k}**: {', '.join(v) or '-'}" for k, v in buckets.items()))

    section(md, "Phase 2: authorities retrieved for each argument")
    retrieve_precedents(d, retriever)
    LegalUncertaintyEvaluator(d).evaluate_arguments()
    md.append("| Argument | Query | Authorities (relevance) | Legal certainty |\n|---|---|---|---|")
    for a in d.arguments:
        md.append(f"| {a.id} | {a.legal_issue} | " + "<br>".join(f"{p.citation} ({p.relevance:.2f})" for p in a.retrieved)
                  + f" | {a.legal_certainty_score:.1%} |")

    section(md, "Module 1: minimax and graph search")
    mm = LegalMinimax(d)
    counters = {a.id: a.counters_detected for a in d.arguments}
    print(f"  Valid arguments: {[a.id for a in mm.valid_arguments]}; detected counters: {counters}")
    md.append(f"- Arguments in play: {', '.join(a.id for a in mm.valid_arguments)}")
    md.append(f"- Counters detected from the evidence: " + ", ".join(f"{k} counters {v}" for k, v in counters.items() if v))
    for depth in (2, 3):
        score, line = mm.principal_variation(depth)
        print(f"  Depth {depth}: score {score:+.2f}, expected exchange {[a.id for a in line]}")
        md.append(f"- Depth {depth}: score {score:+.2f}, expected exchange {' -> '.join(a.id for a in line)}")
    g = DisputeGraph(d)
    conflicts = timeline_conflicts(d)
    path = g.shortest_path("w_karan", "p1")
    for f in d.facts:
        ev = g.evidence_for_fact(f.id)
        print(f"  Evidence for {f.id}: {ev}")
        md.append(f"- Evidence bearing on `{f.id}`: supports {ev['supports'] or '-'}, against {ev['contradicts'] or '-'}")
    print(f"  Timeline conflicts: {conflicts}")
    md.append(f"- Timeline conflicts: " + "; ".join(f"{c['a']} vs {c['b']} ({c['subject']}, {c['gap_minutes']} min apart)" for c in conflicts))
    md.append(f"- Events within 15 minutes of 23:40: {', '.join(events_near(d, '23:40'))}")
    md.append(f"- How Karan's evidence reaches p1: {' -> '.join(f'{n} ({r})' for n, r in path)}")

    # ---------------- Module 3 ----------------
    section(md, "Module 3: Bayesian belief")
    all_probs = BayesianBeliefNetwork(d, admissible_only=False).compute()
    BayesianBeliefNetwork(d).update_beliefs()
    rows = generate_confidence_report(d, all_evidence_probs=all_probs)
    md.append("| Fact | Admissible evidence only | If excluded evidence were counted |\n|---|---|---|")
    for f in d.facts:
        md.append(f"| {f.id} | {f.current_probability:.1%} | {all_probs[f.id]:.1%} |")
    md.append("\n| Argument | Facts | Legal | Factual | Total |\n|---|---|---|---|---|")
    for r in rows:
        if r.get("excluded"):
            md.append(f"| {r['id']} ({r['side']}) | - | - | - | excluded: no admissible evidence |")
        else:
            md.append(f"| {r['id']} ({r['side']}) | {', '.join(r['facts'])} | {r['legal']:.1%} | {r['factual']:.1%} | {r['total']:.1%} |")
    md.append("\n<details><summary>Dispute graph with final beliefs (Mermaid)</summary>\n\n```mermaid\n"
              + d.generate_mermaid_graph() + "\n```\n</details>")

    # ---------------- Module 2 ----------------
    section(md, "Module 2: planning and re-planning")
    md.append("| Side | Goal | Plan |\n|---|---|---|")
    for side, goal in [("Plaintiff", Goal("establish", "f_access")), ("Plaintiff", Goal("establish", "f_present")),
                       ("Plaintiff", Goal("establish", "f_leak")), ("Defendant", Goal("prevent", "f_leak")),
                       ("Defendant", Goal("prevent", "f_present")), ("Defendant", Goal("establish", "f_remote"))]:
        dd = fresh(args.case, retriever, args.from_text, llm, args.link_evidence)
        planner = LegalPlanner(dd, side, args.threshold, verbose=False)
        plan = planner.find_plan(goal)
        best = ", ".join(f"{k}={v:.1%}" for k, v in planner.best_seen.items())
        txt = " -> ".join(map(str, plan)) if plan else ("already holds" if plan == [] else f"none (best reachable {best})")
        print(f"  {side} {goal}: {txt}")
        md.append(f"| {side} | {goal} | {txt} |")

    scenarios = [
        ("Plaintiff", Goal("establish", "f_present"), 0.6, {3: WitnessChangesStory("w_guard", "clarify")},
         [Goal("establish", "f_access")], "Plaintiff aims for 60% on presence; Meena admits she never saw the face"),
        ("Defendant", Goal("establish", "f_remote"), 0.55, {4: EvidenceRuledInadmissible("e_vpn", "certificate withdrawn")},
         [Goal("prevent", "f_present")], "Defence aims for 55% on remote use; the VPN log is then ruled out"),
    ]
    for side, goal, thr, events, fallbacks, title in scenarios:
        dd = fresh(args.case, retriever, args.from_text, llm, args.link_evidence)
        planner = LegalPlanner(dd, side, thr, verbose=False)
        log = planner.execute_with_replanning(goal, events, fallbacks)
        print(f"\n  Scenario: {title}")
        md.append(f"\n**Scenario: {title}**\n\n```")
        for line in log:
            print("   " + line)
            md.append(line)
        md.append("```")

    # ---------------- Module 4 RL ----------------
    section(md, "Module 4: RL investigator")
    md.append("| Target | Objective | Seed | Learned policy | Reward | Final P |\n|---|---|---|---|---|---|")
    for target in ("f_access", "f_leak", "f_present"):
        for seed in (0, 1, 2):
            dd = fresh(args.case, retriever, args.from_text, llm, args.link_evidence)
            env = InvestigationEnv(dd, target, objective="advocate", side="Plaintiff",
                                   legal_lookup=lambda a, dd=dd: next(x.legal_certainty_score for x in dd.arguments if x.id == a))
            agent = train(env, episodes=args.episodes, seed=seed)
            path, total, prob = greedy_rollout(env, agent)
            print(f"  {target} seed {seed}: {path} reward {total:.1f} P {prob:.1%}")
            md.append(f"| {target} | advocate | {seed} | {' -> '.join(path)} | {total:.1f} | {prob:.1%} |")

    # ---------------- Module 5 (the pipeline's hearing) ----------------
    section(md, "Module 5: multi-agent hearing")
    hearing = pipe.hearing
    md.append("Full transcript: `outputs/hearing_transcript.md`.\n")
    if hearing.adjournment:
        md.append(f"The court **adjourned** to obtain {', '.join(hearing.adjournment['items'])} and then decided the case again.\n")
    md.append("| Fact | Belief at the end of the hearing |\n|---|---|")
    for f, p in result["probabilities"].items():
        md.append(f"| {f} | {p:.1%} |")
    md.append("\n**Rulings:** " + "; ".join(f"{r['evidence']} {r['ruling']}" + (f" ({', '.join(r['grounds'])})" if r['grounds'] else "")
                                       for r in hearing.rulings))
    md.append("\n**Re-planning during the hearing:**")
    for rp in hearing.replans:
        ch = "; ".join(f"{g}: {b} -> {a}" for g, (b, a) in rp["changed"].items()) or "no change"
        md.append(f"- After '{rp['event']}' ({rp['side']}): {ch}")
    md.append(f"\n**Judge's recommendation:** {result['text']}")
    if llm:
        md.append(f"\nLLM calls: {llm.calls}; outputs rejected by the grounding check: {llm.rejections}.")
    (OUT / "results.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nWrote {OUT / 'pipeline_report.md'}, {OUT / 'results.md'} and {OUT / 'hearing_transcript.md'}")
    return result


if __name__ == "__main__":
    main()
