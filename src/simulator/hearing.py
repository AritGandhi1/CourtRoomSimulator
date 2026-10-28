"""Module 5: the multi-agent hearing (fixes A1).

Agents: plaintiff counsel, defence counsel, witnesses, a court investigator and the judge.

Design rule: the *decisions* come from Modules 1-4 and the *words* come from the LLM.
- Which argument to open with: minimax (Module 1).
- Whether to object and how the judge rules: the admissibility CSP (Module 1).
- Whom to cross-examine and on what ground: the planner's hearing actions (Module 2).
- What the court believes after each exhibit or concession: the Bayesian network (Module 3).
- What to investigate next on an unresolved fact: the RL investigator and graph search (Modules 1, 4).
- Which law applies: retrieval from the knowledge base (Phase 2).

Each agent first builds a grounded draft (with the ids it relies on). If a local LLM is
available it rewrites the draft in the agent's voice; the output is accepted only if it
cites known ids, invents no times (witnesses) and quotes no numbers that the models did
not produce. Otherwise the draft itself is used, so the hearing always runs.
"""

import copy
import json
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from src.simulator.adversarial_search import EvidenceMinimax, LegalMinimax, detect_counters
from src.simulator.bayesian_model import (BayesianBeliefNetwork, LegalUncertaintyEvaluator, generate_confidence_report,
                                          playable_arguments)
from src.simulator.dispute_graph import timeline_conflicts
from src.simulator.dispute_schema import Evidence, FictionalDispute, Witness
from src.simulator.judge_agent import AdmissibilityCSP, JudgeAgent
from src.simulator.legal_kb import authorities_for
from src.simulator.llm import check_grounding, ids_in_text
from src.simulator.planner import IMPEACHMENT_BIAS, IMPEACHMENT_OPPORTUNITY, Goal, LegalPlanner, other_side
from src.simulator.rl_agent import InvestigationEnv, greedy_rollout, train

GROUND_QUERIES = {
    "Relevance": "evidence may be given of facts in issue and relevant facts",
    "Source": "electronic record certificate person in charge of the computer",
    "Authenticity": "uncertified screenshot printout electronic record certificate admissibility",
    "Electronic-record certificate": "uncertified screenshot printout electronic record certificate admissibility",
    "Hearsay": "oral evidence must be direct hearsay anonymous tip",
    "Competence": "oral evidence must be direct hearsay anonymous tip",
    "Privilege": "privileged communication advocate lawyer client legal memo",
    "Procedure": "evidence may be given of facts in issue and relevant facts",
    "Contents of document": "facts except contents of documents may be proved by oral evidence",
}


@dataclass
class Utterance:
    phase: str
    speaker: str
    role: str
    text: str
    cites: List[str] = field(default_factory=list)
    via_llm: bool = False
    rejected: List[str] = field(default_factory=list)
    draft: str = ""  # what the reasoning modules decided to say, before any LLM rewording


class Agent:
    def __init__(self, name: str, role: str, hearing: "Hearing", knowledge: Optional[str] = None):
        self.name, self.role, self.hearing, self.knowledge = name, role, hearing, knowledge

    MIN_OVERLAP = 0.5  # a rewording must keep at least half of the draft's key words

    def say(self, draft: str, cites: List[str], instruction: str, context: Dict, allowed: Optional[Set[str]] = None,
            keep_numbers: bool = True) -> Utterance:
        h = self.hearing
        # Only what the draft itself cites may be cited: every id must be relevant, not merely real
        allowed = set(allowed) if allowed is not None else (set(cites) | ids_in_text(draft))
        text, final_cites, via_llm, rejected = draft, list(cites), False, []
        if h.llm is not None:
            system = (f"You are {self.name}, the {self.role} in a simulated Indian civil hearing about a fictional dispute. "
                      f"Speak only as {self.name}, in the first person; never speak as another person. Rephrase DRAFT "
                      "without changing its meaning or who says what. "
                      "Speak in at most three sentences, in plain courtroom English. Use ONLY the information in CONTEXT "
                      "and DRAFT. Keep every number from DRAFT exactly and add no new numbers, names, dates or times. "
                      "Cite evidence, fact, argument and authority ids in square brackets, e.g. [e_logs]. "
                      'Reply as JSON: {"text": "...", "cites": ["id", ...]}')
            user = json.dumps({"task": instruction, "context": context, "draft": draft,
                               "allowed_ids": sorted(allowed)}, ensure_ascii=False)
            h.llm.purpose = f"hearing line: {self.name} ({h.phase})"
            for _ in range(2):
                out = h.llm.chat_json(system, user)
                if not isinstance(out, dict) or not isinstance(out.get("text"), str):
                    rejected.append("not valid JSON")
                    h.llm.mark("rejected: not valid JSON")
                    continue
                cites_out = out.get("cites")
                cand_cites = [c for c in cites_out if isinstance(c, str)] if isinstance(cites_out, list) else []
                ok, problems = check_grounding(out["text"], cand_cites, allowed, self.knowledge, draft,
                                               min_overlap=self.MIN_OVERLAP, keep_numbers=keep_numbers)
                if ok:
                    text, final_cites, via_llm = out["text"], cand_cites or final_cites, True
                    h.llm.mark("accepted")
                    break
                h.llm.mark("rejected: " + "; ".join(problems))
                rejected.extend(problems)
            if rejected:
                h.llm.rejections += len(rejected)
        u = Utterance(h.phase, self.name, self.role, text, final_cites, via_llm, rejected, draft)
        h.transcript.append(u)
        if h.verbose:
            mark = "" if not h.llm else (" (LLM)" if via_llm else " (template)")
            cite = f"  [{', '.join(final_cites)}]" if final_cites else ""
            print(f"  {self.name}{mark}: {text}{cite}")
        return u


class Hearing:
    def __init__(self, dispute: FictionalDispute, retriever, llm=None, threshold: float = 0.7,
                 rl_episodes: int = 3000, verbose: bool = True, minimax_scoring: str = "belief",
                 standard_label: str = ""):
        self.dispute = dispute
        self.standard_label = standard_label or f"proof threshold {threshold:.0%}"
        self.evidence_plan: List[Tuple[str, Optional[str]]] = []  # minimax order for leading evidence
        self.exchange: List[Dict] = []  # the arguments phase: presentations, responses, rebuttals
        self.minimax_scoring = minimax_scoring
        self.adjournment: Optional[Dict] = None  # set when the court adjourns for more investigation
        self.first_result: Optional[Dict] = None  # the judgment before an adjournment, if any
        self.retriever = retriever
        self.llm = llm
        self.threshold = threshold
        self.rl_episodes = rl_episodes
        self.verbose = verbose
        self.phase = ""
        self.transcript: List[Utterance] = []
        self.notes: List[Tuple[str, str]] = []  # (phase, system note) for belief updates and re-plans
        self.rulings: List[Dict] = []
        self.replans: List[Dict] = []
        self.investigation: Dict = {}

        self.judge_logic = JudgeAgent("Rao")
        self.csp = AdmissibilityCSP(dispute)
        self.judge = Agent("Judge Rao", "presiding judge", self)
        self.counsel = {"Plaintiff": Agent("Ms. Shah", f"counsel for the plaintiff {dispute.parties.get('Plaintiff', '')}", self),
                        "Defendant": Agent("Mr. Menon", f"counsel for the defendant {dispute.parties.get('Defendant', '')}", self)}
        self.witness_agents = {w.id: Agent(w.name, "witness who may only speak from their own knowledge", self, w.hidden_knowledge)
                               for w in dispute.witnesses}
        self.investigator = Agent("Inspector Iyer", "court-appointed investigator", self)
        self.known_ids = ({e.id for e in dispute.evidence} | {f.id for f in dispute.facts} | {w.id for w in dispute.witnesses}
                          | {a.id for a in dispute.arguments} | {p.id for a in dispute.arguments for p in a.retrieved})
        # Everyone starts at the prior; beliefs move only as admitted evidence is heard
        self.bayes = BayesianBeliefNetwork(dispute, admissible_only=True, evidence_ids=[])
        self.bayes.update_beliefs(verbose=False)
        # Counsel anticipate admissibility before the hearing (lawyers know the rules)
        self._pre_admissible = {e_id: ok for e_id, (ok, _) in self.csp.evaluate_evidence().items()}

    # ---------- helpers ----------
    def _phase(self, name: str):
        self.phase = name
        if self.verbose:
            print(f"\n=== {name} ===")

    def _note(self, text: str):
        self.notes.append((self.phase, text))
        self.transcript.append(Utterance(self.phase, "[court record]", "system", text))
        if self.verbose:
            print(f"    · {text}")

    def _cite_authority(self, topic: str, k: int = 1):
        found = authorities_for(self.retriever, topic, k)
        for p in found:
            self.known_ids.add(p.id)
        return found

    @staticmethod
    def _supportive(arg) -> list:
        """Retrieved authorities that do not favour the other side."""
        return [p for p in arg.retrieved if not p.favours or p.favours == arg.side]

    def _favouring(self, side: str, args) -> list:
        """Authorities retrieved for any of `args` that favour `side`."""
        seen, out = set(), []
        for a in args:
            for p in a.retrieved:
                if p.favours == side and p.id not in seen:
                    seen.add(p.id)
                    out.append(p)
        return out

    def _probs(self) -> Dict[str, float]:
        return {f.id: f.current_probability for f in self.dispute.facts}

    def _belief_line(self, moved: Dict[str, Tuple[float, float]]) -> str:
        return "; ".join(f"P({f}) {b:.1%} -> {a:.1%}" for f, (b, a) in moved.items())

    def _goals_for(self, side: str) -> List[Goal]:
        if side == "Plaintiff":
            facts = []
            for a in self.dispute.arguments:
                if a.side == "Plaintiff":
                    facts.extend(f for f in self.dispute.argument_facts(a, admissible_only=False) if f not in facts)
            return [Goal("establish", f) for f in facts]
        facts = [f for a in self.dispute.arguments if a.side == "Defendant"
                 for f in self.dispute.argument_facts(a, admissible_only=False)]
        return [Goal("establish", f) for f in dict.fromkeys(facts)]

    def _plan_snapshot(self, side: str) -> Dict[str, str]:
        out = {}
        for goal in self._goals_for(side):
            planner = LegalPlanner(self.dispute, side, self.threshold, verbose=False)
            plan = planner.find_plan(goal)
            best = max(planner.best_seen.values()) if planner.best_seen else 0.0
            out[str(goal)] = (f"{len(plan)} steps" if plan is not None else f"unreachable (best {best:.1%})")
        return out

    def _replan_after(self, event: str, side: str):
        before = self.plans_at_start[side]
        after = self._plan_snapshot(side)
        changed = {g: (before.get(g), a) for g, a in after.items() if before.get(g) != a}
        self.replans.append({"event": event, "side": side, "changed": changed, "after": after})
        if changed:
            for g, (b, a) in changed.items():
                self._note(f"Re-planning ({side}) after '{event}': {g} was {b}, now {a}")
        else:
            self._note(f"Re-planning ({side}) after '{event}': plans unchanged")
        self.plans_at_start[side] = after

    # ---------- exhibits and objections ----------
    def tender(self, side: str, ev: Evidence, via: str):
        counsel, opponent = self.counsel[side], self.counsel[other_side(side)]
        counsel.say(f"I tender {ev.id}: {ev.description}.", [ev.id],
                    "Formally tender this exhibit to the court.", {"exhibit": ev.description, "through": via})
        grounds = self.csp.failed_constraints(ev)
        if grounds:
            auth = self._cite_authority(GROUND_QUERIES.get(grounds[0], grounds[0]))
            auth_ids = [p.id for p in auth]
            auth_txt = "; ".join(p.citation for p in auth)
            opponent.say(f"Objection to {ev.id}: {', '.join(grounds).lower()}. See {auth_txt}.", [ev.id] + auth_ids,
                         "Raise an objection to the exhibit on the stated grounds.",
                         {"exhibit": ev.description, "grounds": grounds, "authority": [p.text for p in auth]})
            sustained, why = self.judge_logic.rule_on_objection(self.dispute, ev)
            ev.is_admissible = not sustained
            ev.exclusion_reason = "Failed " + ", ".join(why) if sustained else ""
            self.judge.say(f"Objection sustained. {ev.id} is excluded ({', '.join(why).lower()}) under {auth_txt}. "
                           "The court will not consider it.", [ev.id] + auth_ids,
                           "Rule on the objection and give the reason.",
                           {"exhibit": ev.description, "failed_constraints": why, "authority": [p.text for p in auth]})
            self.rulings.append({"evidence": ev.id, "objected_by": other_side(side), "ruling": "sustained",
                                 "grounds": why, "authority": [p.citation for p in auth]})
        else:
            ev.is_admissible = True
            self.rulings.append({"evidence": ev.id, "objected_by": None, "ruling": "admitted", "grounds": [], "authority": []})
        moved = self.bayes.introduce_evidence(ev.id, verbose=False)
        if ev.is_admissible:
            self._note(f"{ev.id} admitted. " + (self._belief_line(moved) or "No change in belief."))
        else:
            self._note(f"{ev.id} excluded and not counted.")

    # ---------- examination ----------
    def examine(self, side: str, witness: Witness, items: List[Evidence]):
        counsel = self.counsel[side]
        wa = self.witness_agents[witness.id]
        topics = "; ".join(e.description for e in items) or "what you saw"
        counsel.say(f"{witness.name.split(' (')[0]}, please tell the court what you know about this: {topics}.",
                    [e.id for e in items], "Ask the witness an open question on direct examination.",
                    {"witness": witness.name, "topics": [e.description for e in items]})
        own_ids = [e.id for e in self.dispute.evidence if e.source_witness_id == witness.id]
        # On direct examination the witness gives their statement; what they hold back (e.g. Karan
        # falling asleep) comes out only under cross-examination, so only the statement is in context
        wa.say(witness.statement, own_ids, "Answer the question with your statement, in your own words.",
               {"your_statement": witness.statement, "question_topics": [e.description for e in items]},
               allowed=set(own_ids))
        for ev in items:
            self.tender(side, ev, witness.name)

    def cross_examine(self, side: str, witness: Witness):
        """`side` is the cross-examining party. Uses the planner's grounds for impeachment."""
        counsel = self.counsel[side]
        wa = self.witness_agents[witness.id]
        testimony = [e for e in self.dispute.evidence if e.source_witness_id == witness.id and e.type == "Testimony"
                     and e.is_admissible and e.id in (self.bayes.heard or [])]
        if not testimony:
            return
        clarify = [c for c in witness.concessions if c.trigger == "clarify" and c.evidence_id in {e.id for e in testimony}]
        cross = [c for c in witness.concessions if c.trigger == "cross" and c.evidence_id in {e.id for e in testimony}]
        bias_ground = witness.bias_score >= IMPEACHMENT_BIAS
        sight_ground = any(e.opportunity_to_observe_score < IMPEACHMENT_OPPORTUNITY for e in testimony)
        if not (clarify or cross or bias_ground or sight_ground):
            counsel.say("No questions for this witness.", [], "Decline to cross-examine.", {})
            return
        auth = self._cite_authority("impeaching credit of witness bias interest inconsistent statements")
        auth_ids = [p.id for p in auth]
        name = witness.name.split(" (")[0]
        role = witness.name.split(" (")[1].rstrip(")") if " (" in witness.name else "a witness"
        if clarify:
            question = f"{name}, how much of what you described did you actually see or check yourself?"
        elif bias_ground:
            question = f"{name}, you are described as {role}. Are you really neutral in this case?"
        else:
            question = f"{name}, how well could you actually see what you describe?"
        counsel.say(question, [e.id for e in testimony] + auth_ids, "Cross-examine the witness on credibility.",
                    {"witness": witness.name, "bias": witness.bias_score, "authority": [p.text for p in auth]})
        concessions = clarify + cross
        if concessions:
            for c in concessions:
                wa.say(c.text, [c.evidence_id], "Answer honestly from your knowledge; admit what is true.",
                       {"your_knowledge": witness.hidden_knowledge, "question": question}, allowed={c.evidence_id})
                ev = self.dispute.evidence_by_id(c.evidence_id)
                for k, v in c.changes.items():
                    setattr(ev, k, v)
        else:
            wa.say(f"That is right ({role}). But what I told the court is what I remember.", [e.id for e in testimony],
                   "Answer honestly from your knowledge.", {"your_knowledge": witness.hidden_knowledge, "question": question},
                   allowed={e.id for e in testimony})
        if bias_ground or cross:
            for e in testimony:
                e.impeached = True
        before = self._probs()
        self.bayes.refresh()
        after = self._probs()
        moved = {f: (before[f], after[f]) for f in after if abs(after[f] - before[f]) > 1e-9}
        event = f"{name} {'clarified' if clarify else 'was impeached'} on cross-examination"
        self._note(f"{event}. " + (self._belief_line(moved) or "No change in belief."))
        calling = witness.side if witness.side in ("Plaintiff", "Defendant") else other_side(side)
        self._replan_after(event, calling)
        self.re_examine(calling, witness, testimony)

    def re_examine(self, side: str, witness: Witness, testimony: List[Evidence]):
        """Re-examination by the side that called the witness: it may clarify what came out in
        cross-examination but not introduce new matter, so beliefs do not change."""
        name = witness.name.split(" (")[0]
        words = set(w for e in testimony for w in re.findall(r"[a-z]{4,}", e.description.lower()))
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", witness.hidden_knowledge) if s.strip()]
        answer = max(sentences, key=lambda s: len(words & set(re.findall(r"[a-z]{4,}", s.lower())))) if sentences else ""
        if not answer:
            return
        self.counsel[side].say(f"{name}, on re-examination: what can you tell the court for certain?",
                               [e.id for e in testimony], "Re-examine your own witness to clarify, without new matter.",
                               {"witness": witness.name})
        self.witness_agents[witness.id].say(answer, [e.id for e in testimony], "Answer only from your own knowledge.",
                                            {"your_knowledge": witness.hidden_knowledge}, allowed={e.id for e in testimony})
        self._note(f"Re-examination of {name}: clarification only, no new evidence, beliefs unchanged.")

    # ---------- phases ----------
    def opening(self):
        self._phase("Opening")
        d = self.dispute
        self.judge.say(f"This court will hear {d.title}. {d.background_facts} The burden of proof is on the plaintiff.",
                       [], "Open the hearing.", {"background": d.background_facts})
        # Lawyers anticipate exclusions and, with full disclosure, how the court will weigh the evidence.
        # Minimax then works on that anticipated view (belief-based scoring by default).
        view = copy.deepcopy(d)
        for e in view.evidence:
            e.is_admissible = self._pre_admissible[e.id]
        BayesianBeliefNetwork(view, evidence_ids=[e.id for e in view.evidence if e.offered_by in ("Plaintiff", "Defendant")]
                              ).update_beliefs(verbose=False)
        mm = LegalMinimax(view, scoring=self.minimax_scoring)
        score, line = mm.principal_variation(3)
        self.minimax_line = [a.id for a in line]
        self.minimax_score = score
        p_line = [a for a in line if a.side == "Plaintiff"]
        lead = p_line[0] if p_line else None
        if lead:
            pivot = p_line[1] if len(p_line) > 1 else None
            auth = self._supportive(lead)[:1]
            draft = (f"The plaintiff will prove this: {lead.claim} [{lead.id}], relying on "
                     f"{', '.join(e for e in lead.supported_by_evidence_ids if self._pre_admissible[e])}"
                     + (f" and {auth[0].citation}" if auth else "") + ".")
            if pivot:
                draft += f" We will also show this: {pivot.claim} [{pivot.id}]."
            self.counsel["Plaintiff"].say(draft, [lead.id] + ([pivot.id] if pivot else []) + [p.id for p in auth],
                                          "Give a short opening statement.", {"arguments": [lead.claim] + ([pivot.claim] if pivot else [])})
        self._note(f"Minimax (depth 3, {self.minimax_scoring} scoring) expected exchange: "
                   f"{' -> '.join(self.minimax_line)}, score {score:+.3f}")
        # Minimax over evidence: which exhibits each side should lead when court time is limited
        em_score, self.evidence_plan = EvidenceMinimax(view, budget=2).best_order()
        self._note("Evidence minimax (2 lead exhibits each): " + " -> ".join(
            f"{s[0]}:{e or 'pass'}" for s, e in self.evidence_plan) + f", score {em_score:+.3f}")
        d_args = [a for a in d.arguments if a.side == "Defendant"]
        for a in d_args:
            auth = self._supportive(a)[:1]
            self.counsel["Defendant"].say(
                f"The defence case is this: {a.claim} [{a.id}]. The plaintiff must prove its case"
                + (f"; see {auth[0].citation}" if auth else "") + ".", [a.id] + [p.id for p in auth],
                "Give a short opening statement for the defence.", {"argument": a.claim})
        self.plans_at_start = {s: self._plan_snapshot(s) for s in ("Plaintiff", "Defendant")}
        for s, plans in self.plans_at_start.items():
            self._note(f"{s} plans at start: " + ", ".join(f"{g}: {p}" for g, p in plans.items()))

    def case_for(self, side: str):
        self._phase(f"{side} case")
        d = self.dispute
        items = [e for e in d.evidence if e.offered_by == side]
        by_witness: Dict[str, List[Evidence]] = {}
        for e in items:
            by_witness.setdefault(e.source_witness_id or "", []).append(e)
        # Call first the witnesses holding the exhibits evidence-minimax says to lead with,
        # then the rest by their most persuasive admissible item
        lead = [e for s, e in self.evidence_plan if s == side and e]
        def priority(w):
            ranks = [lead.index(e.id) for e in by_witness[w] if e.id in lead]
            return (min(ranks) if ranks else len(lead),
                    -max(e.persuasiveness_score * self._pre_admissible[e.id] for e in by_witness[w]))
        order = sorted(by_witness, key=priority)
        for w_id in order:
            evs = by_witness[w_id]
            if not w_id:
                for ev in evs:
                    self.tender(side, ev, ev.custodian or "the record")
                continue
            witness = d.witness_by_id(w_id)
            if not witness.appears_in_court:
                self._note(f"{witness.name} does not appear; counsel offers the statement without the witness.")
                for ev in evs:
                    self.tender(side, ev, "a written statement")
                continue
            self.examine(side, witness, evs)
            self.cross_examine(other_side(side), witness)

    def investigate(self):
        self._phase("Court investigation")
        unresolved = [f for f in self.dispute.facts if 1 - self.threshold < f.current_probability < self.threshold
                      and not (f.exclusive_group and any(g.current_probability >= self.threshold for g in self.dispute.facts
                                                         if g.exclusive_group == f.exclusive_group))]
        heard_ids = set(self.bayes.heard or [])
        conflicts = [c for c in timeline_conflicts(self.dispute) if c["a"] in heard_ids and c["b"] in heard_ids]
        self.investigation = {"unresolved": [f.id for f in unresolved], "conflicts": conflicts, "rl": {}, "adjourn_items": []}
        if conflicts:
            parts = [f"{c['a']} and {c['b']} place {c['subject']} at {c['where'][0]} and {c['where'][1]} "
                     f"{c['gap_minutes']} minutes apart" for c in conflicts]
            self.investigator.say("Timeline check: " + "; ".join(parts) + ". These accounts cannot all be true.",
                                  sorted({c["a"] for c in conflicts} | {c["b"] for c in conflicts}),
                                  "Report the timeline conflicts you found.", {"conflicts": conflicts})
        seen_groups = set()
        for fact in unresolved:
            if fact.exclusive_group in seen_groups and fact.exclusive_group:
                continue
            seen_groups.add(fact.exclusive_group)
            sandbox = copy.deepcopy(self.dispute)
            # The court investigator starts from everything already admitted, so it cannot cherry-pick
            heard = [e for e in (self.bayes.heard or []) if self.dispute.evidence_by_id(e).is_admissible]
            env = InvestigationEnv(sandbox, fact.id, objective="neutral", baseline=heard,
                                   legal_lookup=lambda a: next(x.legal_certainty_score for x in self.dispute.arguments if x.id == a))
            agent = train(env, episodes=self.rl_episodes)
            path, reward, prob = greedy_rollout(env, agent)
            self.investigation["rl"][fact.id] = {"path": path, "reward": reward, "final_p": prob}
            # Admissible items the court has not heard yet that the learned investigation would obtain
            new_items = [a.split("_", 1)[1] for a in path if a.startswith("Inspect_")]
            new_items = [e for e in new_items if e not in heard and env.admissible.get(e)]
            resolves = prob >= self.threshold or prob <= 1 - self.threshold
            if new_items and resolves:
                self.investigation["adjourn_items"].extend(e for e in new_items if e not in self.investigation["adjourn_items"])
            fact_steps = [p for p in path if p != "Conclude" and not p.startswith("ExamineLegalIssue")]
            legal_steps = [p.split("_", 1)[1] for p in path if p.startswith("ExamineLegalIssue")]
            plan_txt = (f"the learned next steps are {', '.join(fact_steps)}" if fact_steps
                        else "no further fact-finding step would change the belief")
            if legal_steps:
                plan_txt += f", and the legal issue behind {', '.join(legal_steps)} should be examined"
            self.investigator.say(
                f"On {fact.id} ({fact.description}), {plan_txt}. "
                f"After it, the belief is {prob:.1%}, so the fact {'remains unresolved' if 0.3 < prob < self.threshold else 'is resolved'}."
                + (f" I ask for an adjournment to obtain {', '.join(new_items)}." if new_items and resolves else ""),
                [fact.id], "Report what further investigation would show.", {"fact": fact.description})

    # ---------- arguments: presentation, response, rebuttal ----------
    def _fact_line(self, arg) -> str:
        return ", ".join(f"{f} {self.dispute.fact_by_id(f).current_probability:.1%}" for f in self.dispute.argument_facts(arg))

    def _weak_point(self, target, by_side: str) -> Tuple[str, List[str]]:
        """What `by_side` can say against argument `target`: its weakest fact and why, plus authority."""
        facts = self.dispute.argument_facts(target)
        if not facts:
            return "", []
        weakest = min(facts, key=lambda f: self.dispute.fact_by_id(f).current_probability)
        p = self.dispute.fact_by_id(weakest).current_probability
        cites = [weakest]
        own_items = [self.dispute.evidence_by_id(e) for e in target.supported_by_evidence_ids]
        impeached = [e.id for e in own_items if e.is_admissible and e.impeached and e.supports_fact == weakest]
        hurt, worst = None, 0.0
        for h in self.bayes.history:
            ev = self.dispute.evidence_by_id(h["evidence"])
            if ev.offered_by == by_side and ev.is_admissible and weakest in h["moved"]:
                b, a = h["moved"][weakest]
                if a - b < worst:
                    hurt, worst = ev.id, a - b
        text = f"{weakest} stands at only {p:.1%}" if p < self.threshold else f"even its weakest fact, {weakest}, is at {p:.1%}"
        if impeached:
            text += f", and the testimony behind it ({', '.join(impeached)}) was impeached"
            cites += impeached
        elif hurt:
            text += (f", because {hurt} points the other way" if p < self.threshold
                     else f", although {hurt} points the other way")
            cites.append(hurt)
        auth = self._favouring(by_side, [target] + [a for a in self.dispute.arguments if a.side == by_side])
        if auth:
            text += f"; {auth[0].citation} supports this"
            cites.append(auth[0].id)
        return text, cites

    def arguments_phase(self):
        """Lawyers argue on the evidence as heard: minimax (on the live beliefs) picks the order,
        counter-arguments answer the arguments they attack, and each attacked argument gets a rebuttal."""
        self._phase("Arguments")
        LegalUncertaintyEvaluator(self.dispute).evaluate_arguments(verbose=False)
        mm = LegalMinimax(self.dispute, scoring="belief")
        score, line = mm.principal_variation(3)
        self._note(f"Minimax on the evidence as heard: {' -> '.join(a.id for a in line)}, score {score:+.3f}")
        played = []
        for arg in line:
            targets = [p for p in played if p.id in arg.counters_detected and p.side != arg.side]
            auth = self._supportive(arg)[:1]
            if targets:
                t = targets[-1]
                weak, wc = self._weak_point(t, arg.side)
                draft = (f"In answer to {t.id}: {arg.claim} [{arg.id}]. The weak point is that {weak}." if weak
                         else f"In answer to {t.id}: {arg.claim} [{arg.id}].")
                cites = [arg.id, t.id] + wc
                kind = "response"
            else:
                draft = (f"{arg.claim} [{arg.id}]. The facts it needs: {self._fact_line(arg)}"
                         + (f"; the rule is {auth[0].citation}" if auth else "") + ".")
                cites = [arg.id] + [p.id for p in auth]
                kind = "presentation"
            self.counsel[arg.side].say(draft, list(dict.fromkeys(cites)), "Present or answer an argument.", {"argument": arg.claim})
            self.exchange.append({"kind": kind, "side": arg.side, "argument": arg.id,
                                  "answers": targets[-1].id if targets else None})
            played.append(arg)
        # Rebuttal: every argument that was answered gets a reply from its own side
        for rec in list(self.exchange):
            if rec["kind"] != "response":
                continue
            target = next(a for a in self.dispute.arguments if a.id == rec["answers"])
            counter = next(a for a in self.dispute.arguments if a.id == rec["argument"])
            weak, wc = self._weak_point(counter, target.side)
            if not weak:
                continue
            self.counsel[target.side].say(f"In rebuttal on {target.id}: the answer {counter.id} does not hold. "
                                          f"The weak point is that {weak}.", list(dict.fromkeys([target.id, counter.id] + wc)),
                                          "Rebut the counterargument.", {"argument": target.claim, "counter": counter.claim})
            self.exchange.append({"kind": "rebuttal", "side": target.side, "argument": target.id, "answers": counter.id})

    def closing(self):
        self._phase("Closing")
        ok, dropped = playable_arguments(self.dispute)
        for side in ("Plaintiff", "Defendant"):
            mine = [a for a in ok if a.side == side]
            best_item, worst_item = self._strength_and_weakness(side)
            parts = []
            for a in mine:
                fp = 1.0
                for f in self.dispute.argument_facts(a):
                    fp *= self.dispute.fact_by_id(f).current_probability
                parts.append(f"{a.id} rests on facts at {fp:.1%}")
            draft = f"Our strongest point is {best_item}." if best_item else "We rely on the burden of proof."
            if worst_item:
                draft += f" The other side relies on {worst_item}, but it does not carry the case."
            if parts:
                draft += " " + "; ".join(parts) + "."
            cites = [x for x in (best_item, worst_item) if x] + [a.id for a in mine]
            self.counsel[side].say(draft, cites, "Give a short closing argument.", {"arguments": [a.claim for a in mine]})
        for a in dropped:
            self._note(f"Argument {a.id} has no admissible evidence left and is withdrawn from consideration.")

    def _strength_and_weakness(self, side: str) -> Tuple[Optional[str], Optional[str]]:
        """Strongest admitted item for a side and the opposing item that hurt it most (from belief history)."""
        my_facts = {f for a in self.dispute.arguments if a.side == side for f in self.dispute.argument_facts(a)}
        best, best_gain, worst, worst_loss = None, 0.0, None, 0.0
        for h in self.bayes.history:
            ev = self.dispute.evidence_by_id(h["evidence"])
            if not ev.is_admissible:
                continue
            change = sum(a - b for f, (b, a) in h["moved"].items() if f in my_facts)
            if ev.offered_by == side and change > best_gain:
                best, best_gain = ev.id, change
            if ev.offered_by != side and change < worst_loss:
                worst, worst_loss = ev.id, change
        return best, worst

    def judgment(self) -> Dict:
        self._phase("Judgment")
        LegalUncertaintyEvaluator(self.dispute).evaluate_arguments(verbose=False)
        rows = generate_confidence_report(self.dispute, verbose=False)
        probs = self._probs()
        # Same rule as the fact decisions: neither proven (>= threshold) nor disproven (<= 1 - threshold)
        unresolved = [f for f, p in probs.items() if 1 - self.threshold < p < self.threshold]
        established = [f for f, p in probs.items() if p >= self.threshold]
        p_rows = [r for r in rows if r["side"] == "Plaintiff" and not r.get("excluded")]
        claim_id = self.dispute.claim_id
        claim_line = ""
        if claim_id:
            # One final claim decides the case. Its belief already includes the lower facts it depends on.
            # Arguments relying on the claim itself or on the lower facts it depends on
            below, todo = set(), [claim_id]
            while todo:
                f = todo.pop()
                if f not in below:
                    below.add(f)
                    todo += [x["fact"] for x in self.dispute.fact_by_id(f).depends_on if x.get("fact")]
            relying = [r for r in p_rows if below & set(r["facts"])]
            legal_ok = any(r["legal"] >= 0.5 for r in relying)
            claim_ok = probs[claim_id] >= self.threshold and legal_ok
            best_legal = max((r["legal"] for r in relying), default=0.0)
            if probs[claim_id] < self.threshold:
                claim_failure = f"Recommendation: the claim is not established; {claim_id} is below {self.threshold:.0%}"
            else:
                claim_failure = (f"Recommendation: the claim is not established; {claim_id} is proven on the facts "
                                 f"({probs[claim_id]:.1%}), but no plaintiff argument relying on it has legal certainty "
                                 f"of at least 50% (best {best_legal:.1%}), so the law does not clearly attach liability")
            dep = getattr(self.bayes, "dependency_trace", {}).get(claim_id)
            claim_line = f"Final claim [{claim_id}] ({self.dispute.fact_by_id(claim_id).description}): {probs[claim_id]:.1%}"
            if dep:
                claim_line += (f", from its own evidence {dep['own_evidence']:.1%}, adjusted by the facts it depends on ("
                               + ", ".join(f"{f} {q:.1%}" for f, q in dep["depends_on"].items()) + ")")
            claim_line += ". "
        else:
            claim_ok = any(all(probs[f] >= self.threshold for f in r["facts"]) and r["legal"] >= 0.5 for r in p_rows)
        lines = []
        for f in self.dispute.facts:
            lines.append(f"{f.description} [{f.id}]: {probs[f.id]:.1%}")
        best_p, weak_p = self._strength_and_weakness("Plaintiff")
        best_d, weak_d = self._strength_and_weakness("Defendant")
        excluded = [r["evidence"] for r in self.rulings if r["ruling"] == "sustained"]
        # Brief: the judge discusses the strongest argument and the major weakness of each side
        side_text, side_cites, strongest_args = [], [], {}
        for side, label in (("Plaintiff", "Plaintiff"), ("Defendant", "Defence")):
            mine = [r for r in rows if r["side"] == side and not r.get("excluded") and r.get("total") is not None]
            if not mine:
                continue
            top = max(mine, key=lambda r: r["total"])
            arg = next(a for a in self.dispute.arguments if a.id == top["id"])
            weak, wc = self._weak_point(arg, other_side(side))
            strongest_args[side] = {"argument": arg.id, "total": top["total"], "weakness": weak}
            side_text.append(f"{label}'s strongest argument is {arg.id} ({arg.claim}; facts {top['factual']:.1%}, "
                             f"law {top['legal']:.1%}). Its major weakness: {weak}.")
            side_cites += [arg.id] + wc
        draft = ("Findings: " + "; ".join(lines) + ". "
                 + (f"Excluded and not considered: {', '.join(excluded)}. " if excluded else "")
                 + " ".join(side_text) + " "
                 + (f"Unresolved: {', '.join(unresolved)}. " if unresolved else "")
                 + claim_line
                 + f"Standard applied: {self.standard_label}. "
                 + ("Recommendation: the claim is established." if claim_ok else
                    (claim_failure + "." if claim_id else
                     f"Recommendation: the claim is not established; no plaintiff argument has every fact it needs at or above {self.threshold:.0%}.")))
        cites = list(dict.fromkeys([f.id for f in self.dispute.facts] + excluded + side_cites))
        self.judge.say(draft, cites, "Deliver the final written recommendation.", {"findings": lines}, keep_numbers=True)
        return {"probabilities": probs, "arguments": rows, "established": established, "unresolved": unresolved,
                "claim_established": claim_ok, "strongest": {"Plaintiff": best_p, "Defendant": best_d},
                "strongest_arguments": strongest_args,
                "weakness": {"Plaintiff": weak_p, "Defendant": weak_d}, "excluded": excluded, "text": draft}

    def adjourned_session(self, items: List[str]):
        """Step 11 'later hearing': the court admits what the investigator obtained, both sides re-plan,
        and the case is argued and decided again."""
        self._phase("Adjourned hearing")
        self.judge.say(f"The hearing was adjourned so the court investigator could obtain {', '.join(items)}. "
                       "The court now resumes with that evidence.", list(items), "Resume the adjourned hearing.",
                       {"items": [self.dispute.evidence_by_id(e).description for e in items]})
        for e_id in items:
            ev = self.dispute.evidence_by_id(e_id)
            self.investigator.say(f"I produce {ev.id}: {ev.description}, obtained from {ev.custodian or ev.source_witness_id or 'the record'}.",
                                  [ev.id], "Produce the new evidence to the court.", {"exhibit": ev.description})
            grounds = self.csp.failed_constraints(ev)
            ev.is_admissible = not grounds
            if grounds:
                ev.exclusion_reason = "Failed " + ", ".join(grounds)
                self.judge.say(f"{ev.id} is excluded ({', '.join(grounds).lower()}).", [ev.id],
                               "Rule on the new evidence.", {"failed_constraints": grounds})
            self.rulings.append({"evidence": ev.id, "objected_by": None, "ruling": "admitted" if not grounds else "sustained",
                                 "grounds": grounds, "authority": []})
            moved = self.bayes.introduce_evidence(ev.id, verbose=False)
            self._note(f"{ev.id} {'admitted' if not grounds else 'excluded'}. " + (self._belief_line(moved) or "No change in belief."))
        for side in ("Plaintiff", "Defendant"):
            self._replan_after(f"new evidence {', '.join(items)} admitted after adjournment", side)

    def run(self) -> Dict:
        detect_counters(self.dispute)
        self.opening()
        self.case_for("Plaintiff")
        self.case_for("Defendant")
        self.investigate()
        self.arguments_phase()
        self.closing()
        self.result = self.judgment()
        items = self.investigation.get("adjourn_items") or []
        if items and not self.result["claim_established"]:
            # Step 11: rather than decide on unresolved facts, adjourn once for the investigation that would settle them
            self.first_result = self.result
            self.adjournment = {"items": list(items), "before": dict(self.result["probabilities"])}
            self.adjourned_session(items)
            self.arguments_phase()
            self.closing()
            self.result = self.judgment()
            self.adjournment["after"] = dict(self.result["probabilities"])
        self.result["adjourned"] = self.adjournment is not None
        return self.result

    # ---------- output ----------
    def audit(self) -> List[Dict]:
        """Every line with its draft, the final text, whether the LLM voiced it and why attempts failed."""
        return [{"phase": u.phase, "speaker": u.speaker, "role": u.role, "draft": u.draft, "final": u.text,
                 "via_llm": u.via_llm, "rejected": u.rejected, "cites": u.cites} for u in self.transcript]

    def transcript_markdown(self) -> str:
        out, phase = [f"# Hearing transcript: {self.dispute.title}", ""], None
        for u in self.transcript:
            if u.phase != phase:
                phase = u.phase
                out += ["", f"## {phase}", ""]
            if u.role == "system":
                out.append(f"> *{u.text}*")
            else:
                cite = f" `[{', '.join(u.cites)}]`" if u.cites else ""
                src = " *(LLM)*" if u.via_llm else ""
                out.append(f"**{u.speaker}**{src}: {u.text}{cite}")
                if self.llm is not None and u.rejected:
                    out.append(f"<sub>Model rewordings rejected: {'; '.join(dict.fromkeys(u.rejected))}"
                               f"{'' if u.via_llm else ' - the grounded draft was used'}</sub>")
            out.append("")
        return "\n".join(out)
