import random
from typing import Callable, Dict, List, Optional, Tuple
from src.simulator.dispute_schema import FictionalDispute, Witness, Evidence, Fact
from src.simulator.bayesian_model import BayesianBeliefNetwork
from src.simulator.judge_agent import AdmissibilityCSP

# Costs and penalties (all negative rewards)
STEP_COST = 1.0  # B6: every action costs something, so wandering is never free
INTERVIEW_COST = 3.0
INSPECT_COST = 2.0
CONTRADICTION_COST = 3.0
LEGAL_COST = 2.0
REDUNDANT_PENALTY = 10.0
INVALID_PENALTY = 15.0
INADMISSIBLE_PENALTY = 10.0  # B2: reading excluded evidence gains nothing and is penalised
CONCLUDE_SCALE = 50.0  # B6: smooth terminal reward instead of a 0.75 cliff
LEGAL_BONUS = 10.0
# Brief, Module 4 reward terms
CONTRADICTION_BONUS = 5.0  # first time the record shows accounts pointing different ways on the target
IRRELEVANT_PENALTY = 1.0  # inspecting an item that says nothing about the target
PROGRESS_BONUS = 3.0  # each fact of a relevant argument that gets its first supporting item


class InvestigationEnv:
    """The RL Environment representing the legal investigation.

    Fixes against the first version:
    - B2: belief only moves on admissible evidence (the CSP decides), and inspecting an
      excluded item is penalised, so "read the privileged memo" no longer pays.
    - B6: conclude reward is smooth in P and every step has a cost.
    - A12: two new actions, InvestigateContradiction (re-question witnesses whose accounts
      conflict on the target) and ExamineLegalIssue (look up the law for an argument).
    - Reward terms named in the brief: information gained (belief change), cost, discovery of a
      contradiction, relevance of the inspected item, and progress towards a complete argument
      (a needed fact receiving its first supporting evidence).

    `objective` is "advocate" (raise P of the target fact, the original behaviour) or
    "neutral" (reach a confident answer either way, as a court-appointed investigator would).
    """

    def __init__(self, dispute: FictionalDispute, target_fact_id: str, objective: str = "advocate",
                 legal_lookup: Optional[Callable[[str], float]] = None, side: str = "Plaintiff",
                 baseline: Optional[List[str]] = None):
        self.dispute = dispute
        self.side = side
        self.baseline = baseline  # Items already on the court record (court investigator mode)
        self.target_fact_id = target_fact_id
        self.objective = objective
        self.legal_lookup = legal_lookup
        verdicts = AdmissibilityCSP(dispute).evaluate_evidence()
        self.admissible = {e_id: ok for e_id, (ok, _) in verdicts.items()}
        for e in dispute.evidence:
            e.is_admissible = self.admissible[e.id]
        self._originals = {e.id: (e.opportunity_to_observe_score, e.impeached) for e in dispute.evidence}
        target = dispute.fact_by_id(target_fact_id)
        self._variable = [f.id for f in dispute.facts
                          if (target.exclusive_group and f.exclusive_group == target.exclusive_group) or f.id == target.id]
        self.relevant_args = [a.id for a in dispute.arguments if target_fact_id in dispute.argument_facts(a, admissible_only=False)]
        self.needed_facts = {f for a in dispute.arguments if a.id in self.relevant_args
                             for f in dispute.argument_facts(a, admissible_only=False)}
        self.actions = ([f"Interview_{w.id}" for w in dispute.witnesses]
                        + [f"Inspect_{e.id}" for e in dispute.evidence]
                        + [f"InvestigateContradiction_{target_fact_id}"]
                        + [f"ExamineLegalIssue_{a}" for a in self.relevant_args]
                        + ["Conclude"])
        self.reset()

    def reset(self):
        """Resets the environment for a new training episode."""
        self.interviewed_witnesses = set()
        self.inspected_evidence = set()
        self.contradiction_checked = False
        self.legal_certainty = 0.0
        self.examined_args = set()
        for e in self.dispute.evidence:
            e.opportunity_to_observe_score, e.impeached = self._originals[e.id]
        # Reset factual probabilities to prior (50%)
        for fact in self.dispute.facts:
            fact.current_probability = fact.prior_probability
        self.prob = self._recompute()
        self.contradiction_found = self._has_conflict()
        self.supported_facts = self._supported()
        return self._get_state()

    def _get_state(self) -> str:
        """Returns a string representation of the current state for the Q-Table."""
        w_state = ",".join(sorted(self.interviewed_witnesses))
        e_state = ",".join(sorted(self.inspected_evidence))
        flags = f"C{int(self.contradiction_checked)}L{','.join(sorted(self.examined_args))}"
        return f"W:[{w_state}]_E:[{e_state}]_{flags}"

    def _value(self, p: float) -> float:
        return p if self.objective == "advocate" else abs(p - 0.5)

    def record(self) -> List[str]:
        """What the court will hear: our admissible findings plus the other side's admissible evidence.
        Judging the investigation on this record stops the agent from cherry-picking (ignoring the VPN log)."""
        if self.baseline is not None:
            return list(self.baseline) + [e for e in sorted(self.inspected_evidence) if e not in self.baseline]
        theirs = [e.id for e in self.dispute.evidence if e.offered_by != self.side and self.admissible[e.id]]
        return sorted(self.inspected_evidence) + [e for e in theirs if e not in self.inspected_evidence]

    def _recompute(self) -> float:
        net = BayesianBeliefNetwork(self.dispute, admissible_only=True, evidence_ids=self.record())
        posts = net.update_beliefs(verbose=False)
        return posts[self.target_fact_id]

    def _belief_reward(self) -> float:
        old = self.prob
        self.prob = self._recompute()
        # Information gained (or lost) about the target, in both directions
        return (self._value(self.prob) - self._value(old)) * 100.0

    def _supported(self) -> set:
        """Needed facts that already have at least one admissible supporting item on the record."""
        return {self.dispute.evidence_by_id(e).supports_fact for e in self.record()
                if self.admissible[e] and self.dispute.evidence_by_id(e).supports_fact in self.needed_facts}

    def _has_conflict(self) -> bool:
        items = [self.dispute.evidence_by_id(e) for e in self.record() if self.admissible[e]]
        leanings = {e.supports_fact if e.supports_fact in self._variable else "not:" + e.contradicts_fact
                    for e in items if e.supports_fact in self._variable or e.contradicts_fact in self._variable}
        return len(leanings) >= 2

    def _conflicting_testimony(self) -> List[Evidence]:
        items = [self.dispute.evidence_by_id(e) for e in self.record() if self.admissible[e]]
        on_var = [e for e in items if e.supports_fact in self._variable or e.contradicts_fact in self._variable]
        leanings = set()
        for e in on_var:
            if e.supports_fact in self._variable:
                leanings.add(e.supports_fact)
            else:
                leanings.add("not:" + e.contradicts_fact)
        if len(leanings) < 2:
            return []
        return [e for e in on_var if e.type == "Testimony"]

    def valid_actions(self) -> List[str]:
        """Actions whose prerequisites hold (used to focus exploration; invalid ones stay penalised)."""
        out = []
        for a in self.actions:
            kind, _, target = a.partition("_")
            if kind == "Interview" and target in self.interviewed_witnesses:
                continue
            if kind == "Inspect":
                ev = self.dispute.evidence_by_id(target)
                if target in self.inspected_evidence:
                    continue
                if ev.source_witness_id and ev.source_witness_id not in self.interviewed_witnesses:
                    continue
                if not ev.source_witness_id and not ev.custodian:
                    continue
            if kind == "InvestigateContradiction" and (self.contradiction_checked or not self._conflicting_testimony()):
                continue
            if kind == "ExamineLegalIssue" and target in self.examined_args:
                continue
            out.append(a)
        return out

    def step(self, action: str) -> Tuple[str, float, bool]:
        """Executes an action, returning (next_state, reward, done)."""
        reward = -STEP_COST
        done = False

        if action == "Conclude":
            done = True
            if self.objective == "advocate":
                reward += CONCLUDE_SCALE * (self.prob - 0.5) / 0.5
            else:
                reward += CONCLUDE_SCALE * abs(self.prob - 0.5) / 0.5
            reward += LEGAL_BONUS * self.legal_certainty
            return self._get_state(), reward, done

        action_type, target = action.split("_", 1)

        if action_type == "Interview":
            reward -= INTERVIEW_COST
            if target in self.interviewed_witnesses:
                reward -= REDUNDANT_PENALTY  # Penalty for redundant work
            else:
                self.interviewed_witnesses.add(target)

        elif action_type == "Inspect":
            reward -= INSPECT_COST
            ev = self.dispute.evidence_by_id(target)
            if target in self.inspected_evidence:
                reward -= REDUNDANT_PENALTY
            elif ev.source_witness_id and ev.source_witness_id not in self.interviewed_witnesses:
                reward -= INVALID_PENALTY  # Must collect it from the witness first
            elif not ev.source_witness_id and not ev.custodian:
                reward -= INVALID_PENALTY  # No traceable source at all
            else:
                self.inspected_evidence.add(target)
                if not self.admissible[target]:
                    reward -= INADMISSIBLE_PENALTY  # Excluded: the court will not hear it
                else:
                    # MODULE 3 INTEGRATION: reward = information gained about the target
                    reward += self._belief_reward()
                    if ev.supports_fact not in self._variable and ev.contradicts_fact not in self._variable:
                        reward -= IRRELEVANT_PENALTY  # says nothing about the target
                    if not self.contradiction_found and self._has_conflict():
                        self.contradiction_found = True
                        reward += CONTRADICTION_BONUS  # discovered accounts that disagree
                    now = self._supported()
                    reward += PROGRESS_BONUS * len(now - self.supported_facts)  # argument closer to complete
                    self.supported_facts = now

        elif action_type == "InvestigateContradiction":
            reward -= CONTRADICTION_COST
            conflicting = self._conflicting_testimony()
            if self.contradiction_checked or not conflicting:
                reward -= INVALID_PENALTY if not conflicting else REDUNDANT_PENALTY
            else:
                self.contradiction_checked = True
                # Re-question the witnesses in conflict: whatever they concede becomes part of the record
                for ev in conflicting:
                    witness = self.dispute.witness_by_id(ev.source_witness_id)
                    for c in witness.concessions:
                        if c.evidence_id == ev.id:
                            for k, v in c.changes.items():
                                setattr(ev, k, v)
                reward += self._belief_reward()

        elif action_type == "ExamineLegalIssue":
            reward -= LEGAL_COST
            if target in self.examined_args:
                reward -= REDUNDANT_PENALTY
            else:
                self.examined_args.add(target)
                if self.legal_lookup:
                    self.legal_certainty = max(self.legal_certainty, self.legal_lookup(target))

        return self._get_state(), reward, done


class QLearningInvestigator:
    def __init__(self, actions: List[str], alpha=0.1, gamma=0.9, epsilon=1.0, epsilon_decay=0.99, epsilon_min=0.01):
        self.q_table: Dict[str, Dict[str, float]] = {}
        self.actions = actions
        self.alpha = alpha       # Learning rate
        self.gamma = gamma       # Discount factor
        self.epsilon = epsilon   # Exploration rate
        self.epsilon_decay = epsilon_decay
        self.epsilon_min = epsilon_min

    def get_q_value(self, state: str, action: str) -> float:
        if state not in self.q_table:
            self.q_table[state] = {a: 0.0 for a in self.actions}
        return self.q_table[state][action]

    def choose_action(self, state: str, valid: Optional[List[str]] = None) -> str:
        # Epsilon-greedy action selection; exploration is limited to valid actions when given
        if random.uniform(0, 1) < self.epsilon:
            return random.choice(valid or self.actions)  # Explore
        return self.best_action(state)

    def best_action(self, state: str) -> str:
        if state not in self.q_table:
            self.q_table[state] = {a: 0.0 for a in self.actions}
        q = self.q_table[state]
        return max(self.actions, key=lambda a: (q[a], -self.actions.index(a)))

    def learn(self, state: str, action: str, reward: float, next_state: str, done: bool):
        current_q = self.get_q_value(state, action)
        max_next_q = 0.0 if done else max(self.get_q_value(next_state, a) for a in self.actions)
        # Q-Learning Bellman Equation
        self.q_table[state][action] = current_q + self.alpha * (reward + self.gamma * max_next_q - current_q)

    def decay_epsilon(self):
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay


def train(env: InvestigationEnv, episodes: int = 3000, max_steps: int = 12, seed: int = 0) -> QLearningInvestigator:
    random.seed(seed)
    agent = QLearningInvestigator(env.actions, alpha=0.2, epsilon_decay=0.998)
    for _ in range(episodes):
        state = env.reset()
        done, n = False, 0
        while not done and n < max_steps:  # Max steps per episode to prevent infinite loops
            action = agent.choose_action(state, env.valid_actions())
            next_state, reward, done = env.step(action)
            agent.learn(state, action, reward, next_state, done)
            state = next_state
            n += 1
        agent.decay_epsilon()
    return agent


def greedy_rollout(env: InvestigationEnv, agent: QLearningInvestigator, max_steps: int = 12) -> Tuple[List[str], float, float]:
    """Run the learned policy without exploration. Returns (actions, total reward, final P(target))."""
    state = env.reset()
    done, n, total, path = False, 0, 0.0, []
    while not done and n < max_steps:
        action = agent.best_action(state)
        path.append(action)
        state, reward, done = env.step(action)
        total += reward
        n += 1
    return path, total, env.prob


if __name__ == "__main__":
    from src.simulator.case_loader import load_case

    for target in ("f_access", "f_leak", "f_present"):
        dispute = load_case()
        env = InvestigationEnv(dispute, target)
        agent = train(env)
        path, total, prob = greedy_rollout(env, agent)
        print(f"{target}: {path} reward {total:.1f}, final P {prob:.1%}")
