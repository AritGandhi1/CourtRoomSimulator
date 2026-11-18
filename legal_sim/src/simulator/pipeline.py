"""The end-to-end pipeline: one case in, one judgment (or adjournment and later judgment) out.

Steps, in order:
 1. Input            read the case file
 2. Structure        build the case objects and the dispute graph
 3. Evidence links   LLM (or rules) decides which fact each item supports or contradicts
 4. Admissibility    the judge's CSP admits or excludes every item
 5. Law              retrieve authorities and score legal certainty per argument
 6. Burden of proof  which facts each side must prove or keep unproven
 7. Planning         each lawyer's planner finds its sequence of actions
 8. Hearing          minimax-led arguments, objections, cross-examination, Bayes after every event,
                     re-planning when something changes
 9. Investigation    the neutral investigator: timeline clashes and RL on unresolved facts
10. Fact decisions   accepted if belief >= threshold, rejected if <= 1 - threshold, else unresolved
11. Outcome          judgment, or adjournment for the investigation that would settle it, then judgment

Each step returns a `StepResult` so the report shows what every stage produced.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from src.simulator.adversarial_search import detect_counters
from src.simulator.bayesian_model import LegalUncertaintyEvaluator
from src.simulator.case_loader import DEFAULT_CASE, load_case
from src.simulator.dispute_graph import DisputeGraph, timeline_conflicts
from src.simulator.dispute_schema import FictionalDispute
from src.simulator.hearing import Hearing
from src.simulator.judge_agent import JudgeAgent
from src.simulator.legal_kb import retrieve_precedents
from src.simulator.nlu import EvidenceLinker, StatementExtractor, apply_statement_nlu, extract_counterarguments, extract_rule_elements
from src.simulator.planner import Goal, LegalPlanner, other_side


@dataclass
class StepResult:
    number: int
    title: str
    lines: List[str] = field(default_factory=list)  # Markdown lines for the report
    data: Dict = field(default_factory=dict)


class Pipeline:
    def __init__(self, case_path=DEFAULT_CASE, retriever=None, llm=None, threshold: float = 0.7,
                 rl_episodes: int = 3000, use_proposed_links: bool = True, from_text: bool = False,
                 verbose: bool = True, standard_label: str = ""):
        self.standard_label = standard_label
        self.from_text = from_text
        self.case_path = Path(case_path)
        self.retriever = retriever
        self.llm = llm
        self.threshold = threshold
        self.rl_episodes = rl_episodes
        self.use_proposed_links = use_proposed_links
        self.verbose = verbose
        self.steps: List[StepResult] = []
        self.dispute: Optional[FictionalDispute] = None
        self.hearing: Optional[Hearing] = None

    def _log(self, step: StepResult):
        import time
        now = time.time()
        step.data["seconds"] = round(now - getattr(self, "_t", now), 1)
        self._t = now
        self.steps.append(step)
        if self.verbose:
            print(f"\n[{step.number:>2}] {step.title}")
            for line in step.lines:
                if not line.startswith("|---"):
                    print("     " + line)

    # 1
    def step_input(self):
        d = load_case(self.case_path)
        self.dispute = d
        lines = [f"Case **{d.title}**: {d.background_facts}",
                 f"{len(d.facts)} facts, {len(d.witnesses)} witnesses, {len(d.evidence)} evidence items, "
                 f"{len(d.arguments)} arguments (from `{self.case_path.name}`)."]
        self._log(StepResult(1, "Input: case details", lines))

    # 2
    def step_structure(self):
        d = self.dispute
        graph = DisputeGraph(d)
        groups = sorted({f.exclusive_group for f in d.facts if f.exclusive_group})
        lines = [f"Dispute graph: {len(graph.nodes)} nodes, {sum(len(v) for v in graph.edges.values()) // 2} links.",
                 "Mutually exclusive facts: " + ("; ".join(
                     f"{g} = {', '.join(f.id for f in d.facts if f.exclusive_group == g)}" for g in groups) or "none")]
        self._log(StepResult(2, "Structure: case objects and dispute graph", lines, {"graph": graph}))

    # 3
    def step_links(self):
        d = self.dispute
        linker = EvidenceLinker(d, self.llm)
        rows = linker.propose()
        if self.use_proposed_links:
            EvidenceLinker.apply(d, rows)
        if self.from_text:
            apply_statement_nlu(d, self.llm)
        x = StatementExtractor(d, self.llm)
        lines = ["| Evidence | Supports / contradicts (in use) | Proposed by | Same as case file |", "|---|---|---|---|"]
        for r in rows:
            ev = d.evidence_by_id(r["evidence"])
            lines.append(f"| {ev.id} | {ev.supports_fact or '-'} / {ev.contradicts_fact or '-'} | {r['source']} | "
                         f"{'yes' if r['agree'] else 'no'}{' (' + r['flag'] + ')' if r.get('flag') else ''} |")
        hedged = []
        for w in d.witnesses:
            for c in x.extract(w):
                if c.opportunity < 1.0 or not c.first_hand:
                    hedged.append(f"{w.id}: \"{c.sentence}\" -> certainty {c.opportunity}{'' if c.first_hand else ', hearsay'}")
        lines.append("")
        changed = sum(1 for r in rows if r["source"] in ("llm+rules", "llm (trusted)") and not r["agree"])
        flagged = sum(1 for r in rows if r.get("flag"))
        lines.append(f"A link is changed only when the {'LLM and the rules agree' if self.llm else 'rules and an LLM agree (no LLM in this run)'}; "
                     f"otherwise the case file's link is kept. Changed: {changed}. Flagged for a human to check: {flagged}. "
                     f"{sum(r['agree'] for r in rows)}/{len(rows)} readings agree with the case file.")
        lines += [f"- {h}" for h in hedged]
        no_cues = [f.id for f in d.facts if not f.cues]
        by_llm = [f for f in d.facts if getattr(f, "cues_by_llm", False)]
        if by_llm:
            lines += ["", "Cue phrases written by the LLM (the case gave none for these facts):"]
            lines += [f"- {f.id}: {', '.join(f.cues)}" for f in by_llm]
        if no_cues:
            lines += ["", f"No cue phrases for {', '.join(no_cues)}: matched on their description words only."]
        counters = extract_counterarguments(d, x)
        if counters:
            lines += ["", "Counterarguments found in the testimony:"]
            lines += [f"- {c['witness']} ({c['kind']}, {c['origin']}): \"{c['text']}\" -> attacks {', '.join(c['attacks'])}"
                      for c in counters]
        self._log(StepResult(3, "Evidence linking (NLU / LLM)", lines, {"rows": rows, "counters": counters}))

    # 4
    def step_admissibility(self):
        verdicts = JudgeAgent("Rao").preside_over_admissibility(self.dispute, verbose=False)
        lines = ["| Evidence | Ruling |", "|---|---|"]
        lines += [f"| {e_id} | {'ADMITTED' if ok else 'EXCLUDED: ' + why} |" for e_id, (ok, why) in verdicts.items()]
        self._log(StepResult(4, "Admissibility (CSP)", lines, {"verdicts": verdicts}))

    # 5
    def step_law(self):
        d = self.dispute
        retrieve_precedents(d, self.retriever, verbose=False)
        LegalUncertaintyEvaluator(d).evaluate_arguments(verbose=False)
        detect_counters(d)
        lines = ["| Argument | Top authority | Legal certainty | Counters |", "|---|---|---|---|"]
        for a in d.arguments:
            top = a.retrieved[0].citation if a.retrieved else "-"
            lines.append(f"| {a.id} | {top} | {a.legal_certainty_score:.1%} | {', '.join(a.counters_detected) or '-'} |")
        rules = [a for a in d.case_authorities if a.get("kind") == "setting_rule"]
        if rules:
            lines += ["", "Rules of the fictional setting, read by NLU (elements found in the text vs declared):", "",
                      "| Rule | Declared elements | Found by NLU | Other conditions |", "|---|---|---|---|"]
            x = StatementExtractor(d)
            for r in rules:
                found = extract_rule_elements(r["text"], d, x)
                lines.append(f"| {r['section']}, {r['act']} | {', '.join(r.get('elements', [])) or '-'} | "
                             f"{', '.join(found['facts']) or '-'} | {', '.join(found['conditions']) or '-'} |")
        self._log(StepResult(5, "Law: retrieval and legal certainty", lines))

    # 6
    def burden_of_proof(self) -> Dict[str, List[Goal]]:
        """The plaintiff must prove every fact its arguments need; the defence must keep those
        unproven, or prove the facts its own arguments need."""
        d = self.dispute
        p_facts, d_facts = [], []
        for a in d.arguments:
            target = p_facts if a.side == "Plaintiff" else d_facts
            target.extend(f for f in d.argument_facts(a, admissible_only=False) if f not in target)
        return {"Plaintiff": [Goal("establish", f) for f in p_facts],
                "Defendant": [Goal("prevent", f) for f in p_facts] + [Goal("establish", f) for f in d_facts]}

    def step_burden(self):
        goals = self.burden_of_proof()
        lines = [f"- **{side}**: " + ", ".join(map(str, g)) for side, g in goals.items()]
        self._log(StepResult(6, "Burden of proof: who must prove what", lines, {"goals": goals}))

    # 7
    def step_planning(self):
        goals = self.steps[-1].data["goals"]
        lines = ["| Side | Goal | Plan |", "|---|---|---|"]
        plans = {}
        for side, gs in goals.items():
            for g in gs:
                planner = LegalPlanner(self.dispute, side, self.threshold, verbose=False)
                plan = planner.find_plan(g)
                best = ", ".join(f"{k}={v:.1%}" for k, v in planner.best_seen.items())
                txt = (" -> ".join(map(str, plan)) if plan else "already holds") if plan is not None \
                    else f"none (best reachable {best})"
                plans[(side, str(g))] = plan
                lines.append(f"| {side} | {g} | {txt} |")
        self._log(StepResult(7, "Planning: each lawyer's path", lines, {"plans": plans}))

    # 8-11
    def step_hearing(self):
        h = Hearing(self.dispute, self.retriever, self.llm, threshold=self.threshold,
                    rl_episodes=self.rl_episodes, verbose=False, standard_label=self.standard_label)
        self.hearing = h
        result = h.run()
        n = lambda phase: sum(1 for u in h.transcript if u.phase == phase and u.role != "system")
        lines = [f"Minimax line ({h.minimax_scoring} scoring): {' -> '.join(h.minimax_line)} (score {h.minimax_score:+.3f}).",
                 "Rulings: " + "; ".join(f"{r['evidence']} {r['ruling']}" + (f" ({', '.join(r['grounds'])})" if r['grounds'] else "")
                                       for r in h.rulings),
                 f"Re-planning events: {len(h.replans)}. Utterances: {sum(1 for u in h.transcript if u.role != 'system')}.",
                 "Evidence minimax (2 lead exhibits each): " + " -> ".join(f"{s}:{e or 'pass'}" for s, e in h.evidence_plan) + ".",
                 "Arguments exchange: " + "; ".join(f"{x['side']} {x['kind']} {x['argument']}"
                                                    + (f" (answers {x['answers']})" if x['answers'] else "")
                                                    for x in h.exchange) + "."]
        lines.append("")
        lines.append("Belief after each event:")
        for phase, note in h.notes:
            if "->" in note and ("admitted" in note or "cross-examination" in note or "clarified" in note):
                lines.append(f"- *{phase}*: {note}")
        self._log(StepResult(8, "Hearing", lines))

        inv = h.investigation
        lines = [f"Timeline clashes: " + ("; ".join(f"{c['a']} vs {c['b']} ({c['gap_minutes']} min)" for c in inv['conflicts']) or "none"),
                 f"Unresolved before investigation: {', '.join(inv['unresolved']) or 'none'}"]
        for f, r in inv["rl"].items():
            lines.append(f"- RL on {f}: {' -> '.join(r['path'])} (belief after: {r['final_p']:.1%})")
        lines.append(f"Adjournment requested for: {', '.join(inv['adjourn_items'])}" if inv["adjourn_items"]
                     else "No further investigation would settle the unresolved facts.")
        self._log(StepResult(9, "Investigation", lines))

        probs = result["probabilities"]
        lines = ["| Fact | Belief | Decision |", "|---|---|---|"]
        for f in self.dispute.facts:
            p = probs[f.id]
            dec = "accepted" if p >= self.threshold else ("rejected" if p <= 1 - self.threshold else "unresolved")
            lines.append(f"| {f.id}: {f.description} | {p:.1%} | {dec} |")
        self._log(StepResult(10, f"Fact decisions (threshold {self.threshold:.0%})", lines))

        lines = []
        if h.adjournment:
            before, after = h.adjournment["before"], h.adjournment["after"]
            lines.append(f"First judgment: claim {'established' if h.first_result['claim_established'] else 'not established'}. "
                         f"The court adjourned to obtain {', '.join(h.adjournment['items'])}.")
            lines += [f"- {f}: {before[f]:.1%} -> {after[f]:.1%}" for f in after if abs(after[f] - before[f]) > 1e-9]
            lines.append("Later hearing judgment:")
        lines.append(f"> {result['text']}")
        lines.append(f"**Outcome: claim {'ESTABLISHED' if result['claim_established'] else 'NOT ESTABLISHED'}"
                     f"{' (after adjournment)' if h.adjournment else ''}.**")
        self._log(StepResult(11, "Outcome: judgment" + (" after adjournment" if h.adjournment else ""), lines,
                             {"result": result}))
        return result

    def run(self) -> Dict:
        import time
        self._t = time.time()
        self.step_input()
        self.step_structure()
        self.step_links()
        self.step_admissibility()
        self.step_law()
        self.step_burden()
        self.step_planning()
        return self.step_hearing()

    def report_markdown(self) -> str:
        out = [f"# Pipeline run: {self.dispute.title}", "",
               "Steps 1 to 11 of the simulator, in order. The hearing transcript is in `hearing_transcript.md`.", ""]
        for s in self.steps:
            out += [f"## Step {s.number}. {s.title}", ""] + s.lines + [""]
        return "\n".join(out)
