from collections import deque
from dataclasses import dataclass, replace
from typing import Callable, Dict, FrozenSet, List, Optional, Tuple
from src.simulator.dispute_schema import FictionalDispute, Evidence, Witness
from src.simulator.judge_agent import AdmissibilityCSP
from src.simulator.bayesian_model import BayesianBeliefNetwork

DEFAULT_THRESHOLD = 0.7  # Belief needed before a fact counts as established
IMPEACHMENT_BIAS = 0.5  # Bias at or above this is a ground for cross-examination
IMPEACHMENT_OPPORTUNITY = 0.6  # Opportunity to observe below this is a ground too


def other_side(side: str) -> str:
    return "Defendant" if side == "Plaintiff" else "Plaintiff"


# --- STATE REPRESENTATION ---
@dataclass(frozen=True)
class PlanState:
    """Immutable state representation for the search algorithm."""
    interviewed_witnesses: FrozenSet[str] = frozenset()
    collected_evidence: FrozenSet[str] = frozenset()
    verified_evidence: FrozenSet[str] = frozenset()
    presented_exhibits: FrozenSet[str] = frozenset()
    established_facts: FrozenSet[str] = frozenset()
    timestamps_verified: FrozenSet[str] = frozenset()
    objected: FrozenSet[str] = frozenset()  # Opponent items excluded after our objection
    cross_examined: FrozenSet[str] = frozenset()  # Opponent witnesses impeached
    clarified: FrozenSet[str] = frozenset()  # Witnesses asked to clarify a hedged statement
    precedents_checked: FrozenSet[str] = frozenset()
    arguments_made: FrozenSet[str] = frozenset()

    def add(self, field_name: str, item: str) -> "PlanState":
        return replace(self, **{field_name: getattr(self, field_name) | {item}})


# --- BELIEF ORACLE (links Module 2 to Module 3, fixes B3) ---
class CourtBelief:
    """What the court would believe in a plan state.

    The record is our presented exhibits plus everything the other side tenders. Excluded
    opponent items only leave the record once we object (or the judge has already ruled
    them out), so objections matter. Cross-examination and clarification change the weight
    of the witness's testimony exactly as Module 3 models it.
    """

    def __init__(self, dispute: FictionalDispute, side: str):
        self.dispute = dispute
        self.side = side
        self.ruled_out: set = set()  # Items the judge excluded during the hearing (events)
        self._cache: Dict[Tuple, Dict[str, float]] = {}

    def invalidate(self):
        self._cache.clear()

    def record(self, state: PlanState) -> List[str]:
        opp = [e.id for e in self.dispute.evidence
               if e.offered_by == other_side(self.side) and e.id not in state.objected]
        ids = list(state.presented_exhibits) + opp
        return [i for i in ids if i not in self.ruled_out]

    def _adjusted(self, ev: Evidence, state: PlanState) -> Evidence:
        w_id = ev.source_witness_id
        if ev.type != "Testimony" or not w_id:
            return ev
        changes = {}
        if w_id in state.cross_examined:
            changes["impeached"] = True
        witness = self.dispute.witness_by_id(w_id)
        for c in witness.concessions:
            if c.evidence_id != ev.id:
                continue
            if (c.trigger == "cross" and w_id in state.cross_examined) or \
               (c.trigger == "clarify" and w_id in state.clarified):
                changes.update(c.changes)
        return replace(ev, **changes) if changes else ev

    def posteriors(self, state: PlanState) -> Dict[str, float]:
        key = (frozenset(self.record(state)), state.cross_examined, state.clarified)
        if key not in self._cache:
            view = replace(self.dispute, evidence=[self._adjusted(e, state) for e in self.dispute.evidence])
            # Inadmissible opponent items count until objected to; our own exhibits are always admissible
            net = BayesianBeliefNetwork(view, admissible_only=False, evidence_ids=self.record(state))
            self._cache[key] = net.compute()
        return self._cache[key]


# --- ACTIONS (STRIPS-style Operators) ---
class Action:
    def __init__(self, name: str, cost: float = 1.0):
        self.name = name
        self.cost = cost

    def check_preconditions(self, state: PlanState, planner: "LegalPlanner") -> bool:
        raise NotImplementedError

    def apply_effects(self, state: PlanState, planner: "LegalPlanner") -> PlanState:
        raise NotImplementedError

    def __repr__(self):
        return self.name


class InterviewWitness(Action):
    def __init__(self, witness_id: str):
        super().__init__(f"InterviewWitness({witness_id})")
        self.witness_id = witness_id

    def check_preconditions(self, state, planner) -> bool:
        return self.witness_id not in state.interviewed_witnesses

    def apply_effects(self, state, planner) -> PlanState:
        # Effect: Witness is interviewed. We instantly "collect" any evidence they provide.
        collected = {ev.id for ev in planner.dispute.evidence if ev.source_witness_id == self.witness_id}
        return replace(state, interviewed_witnesses=state.interviewed_witnesses | {self.witness_id},
                       collected_evidence=state.collected_evidence | collected)


class ObtainRecord(Action):
    """Records with a custodian but no witness (e.g. a document from a department)."""
    def __init__(self, evidence_id: str):
        super().__init__(f"ObtainRecord({evidence_id})")
        self.evidence_id = evidence_id

    def check_preconditions(self, state, planner) -> bool:
        return self.evidence_id not in state.collected_evidence

    def apply_effects(self, state, planner) -> PlanState:
        return state.add("collected_evidence", self.evidence_id)


class VerifyEvidence(Action):
    def __init__(self, evidence_id: str):
        super().__init__(f"VerifyEvidence({evidence_id})")
        self.evidence_id = evidence_id

    def check_preconditions(self, state, planner) -> bool:
        return self.evidence_id in state.collected_evidence and self.evidence_id not in state.verified_evidence

    def apply_effects(self, state, planner) -> PlanState:
        return state.add("verified_evidence", self.evidence_id)


class VerifyTimestamp(Action):
    """Digital records must have their timestamps checked (and certified) before they are tendered."""
    def __init__(self, evidence_id: str):
        super().__init__(f"VerifyTimestamp({evidence_id})")
        self.evidence_id = evidence_id

    def check_preconditions(self, state, planner) -> bool:
        return self.evidence_id in state.verified_evidence and self.evidence_id not in state.timestamps_verified

    def apply_effects(self, state, planner) -> PlanState:
        return state.add("timestamps_verified", self.evidence_id)


class PresentExhibit(Action):
    def __init__(self, evidence_id: str, is_admissible: bool, is_digital: bool = False):
        super().__init__(f"PresentExhibit({evidence_id})")
        self.evidence_id = evidence_id
        self.is_admissible = is_admissible
        self.is_digital = is_digital

    def check_preconditions(self, state, planner) -> bool:
        # MODULE 1 INTERACTION: Cannot present if it is not verified OR if Judge deemed it inadmissible!
        if self.is_digital and self.evidence_id not in state.timestamps_verified:
            return False
        return (self.evidence_id in state.verified_evidence and self.evidence_id not in state.presented_exhibits
                and self.is_admissible and self.evidence_id not in planner.belief.ruled_out)

    def apply_effects(self, state, planner) -> PlanState:
        return state.add("presented_exhibits", self.evidence_id)


class RaiseObjection(Action):
    """Object to an opponent's exhibit. Sustained only if the CSP excludes it."""
    def __init__(self, evidence_id: str, grounds: List[str]):
        super().__init__(f"RaiseObjection({evidence_id}: {', '.join(grounds)})")
        self.evidence_id = evidence_id

    def check_preconditions(self, state, planner) -> bool:
        return self.evidence_id not in state.objected

    def apply_effects(self, state, planner) -> PlanState:
        return state.add("objected", self.evidence_id)


class CrossExamine(Action):
    """Question an opposing witness on a ground for impeachment (bias or poor opportunity)."""
    def __init__(self, witness_id: str, ground: str):
        super().__init__(f"CrossExamine({witness_id}: {ground})")
        self.witness_id = witness_id

    def check_preconditions(self, state, planner) -> bool:
        return self.witness_id not in state.cross_examined

    def apply_effects(self, state, planner) -> PlanState:
        return state.add("cross_examined", self.witness_id)


class RequestClarification(Action):
    def __init__(self, witness_id: str):
        super().__init__(f"RequestClarification({witness_id})")
        self.witness_id = witness_id

    def check_preconditions(self, state, planner) -> bool:
        return self.witness_id not in state.clarified

    def apply_effects(self, state, planner) -> PlanState:
        return state.add("clarified", self.witness_id)


class CheckPrecedent(Action):
    def __init__(self, argument_id: str):
        super().__init__(f"CheckPrecedent({argument_id})")
        self.argument_id = argument_id

    def check_preconditions(self, state, planner) -> bool:
        return self.argument_id not in state.precedents_checked

    def apply_effects(self, state, planner) -> PlanState:
        return state.add("precedents_checked", self.argument_id)


class MakeArgument(Action):
    """Put an argument to the court. Labelled a counterargument when it answers the other side."""
    def __init__(self, argument_id: str, fact_ids: List[str], counters: List[str]):
        label = "Counterargument" if counters else "MakeArgument"
        super().__init__(f"{label}({argument_id})")
        self.argument_id = argument_id
        self.fact_ids = fact_ids

    def check_preconditions(self, state, planner) -> bool:
        return (self.argument_id in state.precedents_checked and self.argument_id not in state.arguments_made
                and all(f in state.established_facts for f in self.fact_ids))

    def apply_effects(self, state, planner) -> PlanState:
        return state.add("arguments_made", self.argument_id)


class EstablishFact(Action):
    """B3: a fact is established only when the court's belief, given the whole record
    (including the other side's contradicting evidence), reaches the threshold."""
    def __init__(self, fact_id: str):
        super().__init__(f"EstablishFact({fact_id})")
        self.fact_id = fact_id

    def check_preconditions(self, state, planner) -> bool:
        if self.fact_id in state.established_facts:
            return False
        supports = any(planner.dispute.evidence_by_id(e).supports_fact == self.fact_id for e in state.presented_exhibits)
        return supports and planner.belief.posteriors(state)[self.fact_id] >= planner.threshold

    def apply_effects(self, state, planner) -> PlanState:
        return state.add("established_facts", self.fact_id)


# --- GOALS ---
@dataclass(frozen=True)
class Goal:
    kind: str  # "establish", "prevent" (keep a fact below the threshold) or "argue"
    target: str

    def __str__(self):
        return {"establish": "Establish", "prevent": "PreventProof", "argue": "Argue"}[self.kind] + f"({self.target})"


# --- THE PLANNER ---
class LegalPlanner:
    def __init__(self, dispute: FictionalDispute, side: str = "Plaintiff", threshold: float = DEFAULT_THRESHOLD,
                 verbose: bool = True):
        self.dispute = dispute
        self.side = side
        self.threshold = threshold
        self.verbose = verbose
        self.belief = CourtBelief(dispute, side)
        self.best_seen: Dict[str, float] = {}
        # RUN MODULE 1 CSP: Pre-compute admissibility for all evidence using Judge logic
        self.csp = AdmissibilityCSP(dispute)
        verdicts = self.csp.evaluate_evidence()
        self.admissibility_map = {ev.id: verdicts[ev.id][0] for ev in dispute.evidence}

    # ----- relevance (keeps the search small) -----
    def _variable_facts(self, fact_id: str) -> List[str]:
        f = self.dispute.fact_by_id(fact_id)
        if not f.exclusive_group:
            return [f.id]
        return [g.id for g in self.dispute.facts if g.exclusive_group == f.exclusive_group]

    def _goal_facts(self, goal: Goal) -> List[str]:
        if goal.kind == "argue":
            arg = next(a for a in self.dispute.arguments if a.id == goal.target)
            return self.dispute.argument_facts(arg)
        return [goal.target]

    def _relevant_evidence(self, goal: Goal) -> List[Evidence]:
        facts = set()
        todo = list(self._goal_facts(goal))
        while todo:  # include the lower facts a goal depends on, e.g. access and presence for the leak
            f = todo.pop()
            if f in facts:
                continue
            facts.update(self._variable_facts(f))
            todo += [d["fact"] for d in self.dispute.fact_by_id(f).depends_on if d.get("fact")]
        return [e for e in self.dispute.evidence if e.supports_fact in facts or e.contradicts_fact in facts]

    def _generate_all_possible_actions(self, goal: Goal) -> List[Action]:
        actions: List[Action] = []
        relevant = self._relevant_evidence(goal)
        mine = [e for e in relevant if e.offered_by == self.side]
        theirs = [e for e in relevant if e.offered_by != self.side]
        for w_id in dict.fromkeys(e.source_witness_id for e in mine if e.source_witness_id):
            actions.append(InterviewWitness(w_id))
        for ev in mine:
            if not ev.source_witness_id:
                actions.append(ObtainRecord(ev.id))
            actions.append(VerifyEvidence(ev.id))
            if ev.type == "Digital":
                actions.append(VerifyTimestamp(ev.id))
            admissible = self.admissibility_map[ev.id] and ev.is_admissible
            actions.append(PresentExhibit(ev.id, admissible, ev.type == "Digital"))
        for ev in theirs:
            grounds = self.csp.failed_constraints(ev)
            if grounds:
                actions.append(RaiseObjection(ev.id, grounds))
        for w in self.dispute.witnesses:
            testimony = [e for e in theirs if e.type == "Testimony" and e.source_witness_id == w.id]
            if not testimony:
                continue
            ground = None
            if w.bias_score >= IMPEACHMENT_BIAS:
                ground = f"bias {w.bias_score}"
            elif any(e.opportunity_to_observe_score < IMPEACHMENT_OPPORTUNITY for e in testimony):
                ground = "opportunity to observe"
            if ground:
                actions.append(CrossExamine(w.id, ground))
        relevant_ids = {e.id for e in relevant}
        for w in self.dispute.witnesses:
            if any(c.trigger == "clarify" and c.evidence_id in relevant_ids for c in w.concessions):
                actions.append(RequestClarification(w.id))
        for f in self._goal_facts(goal):
            actions.append(EstablishFact(f))
        if goal.kind == "argue":
            arg = next(a for a in self.dispute.arguments if a.id == goal.target)
            actions.append(CheckPrecedent(arg.id))
            actions.append(MakeArgument(arg.id, self.dispute.argument_facts(arg), arg.counters_detected))
        return actions

    def goal_reached(self, state: PlanState, goal: Goal) -> bool:
        if goal.kind == "establish":
            return goal.target in state.established_facts
        if goal.kind == "argue":
            return goal.target in state.arguments_made
        return self.belief.posteriors(state)[goal.target] < self.threshold

    def find_plan(self, target, start_state: Optional[PlanState] = None, max_states: int = 200000) -> Optional[List[Action]]:
        """Breadth-First Search for the shortest plan from `start_state` (A5: any state, not only empty).
        `target` is a Goal, or a fact id meaning Goal("establish", fact)."""
        goal = target if isinstance(target, Goal) else Goal("establish", target)
        initial_state = start_state or PlanState()
        queue = deque([(initial_state, [])])
        visited = {initial_state}
        all_actions = self._generate_all_possible_actions(goal)
        watch = self._goal_facts(goal)
        self.best_seen = {f: 0.0 if goal.kind != "prevent" else 1.0 for f in watch}

        if self.verbose:
            print(f"\nPLANNER ({self.side}): searching for a plan to {goal}...")

        while queue and len(visited) < max_states:
            state, plan = queue.popleft()
            post = self.belief.posteriors(state)
            for f in watch:
                if goal.kind == "prevent":
                    self.best_seen[f] = min(self.best_seen[f], post[f])
                else:
                    self.best_seen[f] = max(self.best_seen[f], post[f])

            # Goal Check
            if self.goal_reached(state, goal):
                return plan

            # Expand State
            for action in all_actions:
                if action.check_preconditions(state, self):
                    new_state = action.apply_effects(state, self)
                    if new_state not in visited:
                        visited.add(new_state)
                        queue.append((new_state, plan + [action]))

        return None  # No plan found

    # ----- execution with re-planning (A5) -----
    def execute_with_replanning(self, goal: Goal, events: Dict[int, "PlanEvent"],
                                fallback_goals: Optional[List[Goal]] = None, max_steps: int = 30) -> List[str]:
        """Execute a plan one step at a time. When an event fires, re-plan from the current state.
        If the goal becomes unreachable, try the fallback goals in order."""
        log: List[str] = []
        goals = [goal] + list(fallback_goals or [])
        state = PlanState()
        step = 0
        current = goals.pop(0)
        plan = self.find_plan(current, state)
        log.append(f"Initial plan for {current}: {plan if plan is not None else 'NONE'}")
        while step < max_steps:
            if plan is None:
                best = ", ".join(f"{f}={p:.1%}" for f, p in self.best_seen.items())
                log.append(f"  {current} is not achievable (best reachable belief: {best}).")
                if not goals:
                    break
                current = goals.pop(0)
                plan = self.find_plan(current, state)
                log.append(f"  Falling back to {current}: {plan if plan is not None else 'NONE'}")
                continue
            if not plan:
                log.append(f"  Goal {current} reached after {step} steps.")
                break
            action = plan.pop(0)
            if not action.check_preconditions(state, self):
                log.append(f"  Step {step + 1}: {action} no longer possible; re-planning.")
                plan = self.find_plan(current, state)
                log.append(f"  New plan: {plan if plan is not None else 'NONE'}")
                continue
            state = action.apply_effects(state, self)
            step += 1
            post = self.belief.posteriors(state)
            beliefs = ", ".join(f"P({f})={post[f]:.1%}" for f in self._goal_facts(current))
            log.append(f"  Step {step}: {action}   [{beliefs}]")
            if step in events:
                event = events[step]
                log.append(f"  EVENT: {event.describe()}")
                event.apply(self)
                self.belief.invalidate()
                plan = self.find_plan(current, state)
                if plan is not None and not plan:
                    log.append("  Goal still holds after the event.")
                    break
                log.append(f"  Re-planned from current state: {plan if plan is not None else 'NONE'}")
        return log


# --- EVENTS THAT TRIGGER RE-PLANNING ---
class PlanEvent:
    def describe(self) -> str:
        raise NotImplementedError

    def apply(self, planner: LegalPlanner):
        raise NotImplementedError


class EvidenceRuledInadmissible(PlanEvent):
    def __init__(self, evidence_id: str, reason: str):
        self.evidence_id, self.reason = evidence_id, reason

    def describe(self):
        return f"Judge rules {self.evidence_id} inadmissible ({self.reason})"

    def apply(self, planner):
        ev = planner.dispute.evidence_by_id(self.evidence_id)
        ev.is_admissible = False
        ev.exclusion_reason = self.reason
        planner.admissibility_map[ev.id] = False
        planner.belief.ruled_out.add(ev.id)


class WitnessChangesStory(PlanEvent):
    """A witness's concession becomes part of the record whatever the plan does."""
    def __init__(self, witness_id: str, trigger: str):
        self.witness_id, self.trigger = witness_id, trigger

    def describe(self):
        return f"{self.witness_id} changes their account ({self.trigger})"

    def apply(self, planner):
        w = planner.dispute.witness_by_id(self.witness_id)
        for c in w.concessions:
            if c.trigger == self.trigger:
                ev = planner.dispute.evidence_by_id(c.evidence_id)
                for k, v in c.changes.items():
                    setattr(ev, k, v)


if __name__ == "__main__":
    from src.simulator.case_loader import load_case

    dispute = load_case()
    planner = LegalPlanner(dispute, "Plaintiff")
    for fact in ["f_access", "f_present", "f_leak"]:
        plan = planner.find_plan(fact)
        if plan:
            print("PLAN FOUND:")
            for i, step in enumerate(plan, 1):
                print(f"  Step {i}: {step}")
        else:
            best = ", ".join(f"{f}={p:.1%}" for f, p in planner.best_seen.items())
            print(f"NO PLAN FOUND. Best reachable belief: {best}")
