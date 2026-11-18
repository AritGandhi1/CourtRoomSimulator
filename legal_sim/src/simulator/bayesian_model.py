import math
from typing import Dict, Iterable, List, Optional, Tuple
from src.simulator.dispute_schema import FictionalDispute, Evidence, Fact, Witness, Argument

# Likelihoods of seeing a perfectly reliable item that points at a true / false fact
P_E_GIVEN_TRUE = 0.8
P_E_GIVEN_FALSE = 0.2
DECAY_CONSTANT = 0.005  # Memory fades: e^(-k * days)
IMPEACHMENT_FACTOR = 0.5  # Successful cross-examination halves a testimony's weight
CORROBORATION_BONUS = 0.10  # Per independent agreeing item (max 3)
CONTRADICTION_PENALTY = 0.20  # Per contradicting item (max 2), unless independently corroborated


class BayesianBeliefNetwork:
    """
    Module 3: Reasoning under Uncertainty.
    Updates the probability of Factual claims based on Evidence reliability factors.

    Changes from the first version (issue IDs from issues_and_plan.md):
    - B1: only admissible evidence counts unless `admissible_only=False`.
    - B5: facts sharing an `exclusive_group` are one variable with several outcomes,
      so their probabilities always sum to 100%.
    - B7: witness bias only discounts testimony, not records a witness hands over.
    - A9: testimony gains weight when independently corroborated and loses weight
      when contradicted without independent corroboration.
    - A10: `introduce_evidence()` adds one item at a time and reports the change.
    """

    def __init__(self, dispute: FictionalDispute, admissible_only: bool = True,
                 evidence_ids: Optional[Iterable[str]] = None):
        self.dispute = dispute
        self.admissible_only = admissible_only
        self.witness_map = {w.id: w for w in dispute.witnesses}
        self.fact_map = {f.id: f for f in dispute.facts}
        # The pool of evidence the court has heard. None = everything in the case.
        self.heard: Optional[List[str]] = list(evidence_ids) if evidence_ids is not None else None
        self.trace: Dict[str, List[Tuple[str, str, float, Dict[str, float]]]] = {}
        self.history: List[Dict] = []

    # ---------- evidence pool ----------
    def pool(self) -> List[Evidence]:
        items = self.dispute.evidence
        if self.heard is not None:
            order = {e_id: i for i, e_id in enumerate(self.heard)}
            items = sorted((e for e in items if e.id in order), key=lambda e: order[e.id])
        if self.admissible_only:
            items = [e for e in items if e.is_admissible]
        return items

    # ---------- variables ----------
    def variables(self) -> Dict[str, List[str]]:
        """Maps each variable to its outcome facts. A lone fact is a binary variable."""
        out: Dict[str, List[str]] = {}
        for f in self.dispute.facts:
            key = f.exclusive_group or f.id
            out.setdefault(key, []).append(f.id)
        return out

    def _var_of(self, fact_id: str) -> Optional[str]:
        fact = self.fact_map.get(fact_id)
        if not fact:
            return None
        return fact.exclusive_group or fact.id

    def effects(self, ev: Evidence) -> Dict[str, Tuple[str, int]]:
        """Per variable: (outcome fact, +1 favours it / -1 disfavours it). One effect per variable,
        so an item that supports f_remote and contradicts f_present is counted once."""
        out: Dict[str, Tuple[str, int]] = {}
        if ev.supports_fact and self._var_of(ev.supports_fact):
            out[self._var_of(ev.supports_fact)] = (ev.supports_fact, +1)
        if ev.contradicts_fact and self._var_of(ev.contradicts_fact):
            var = self._var_of(ev.contradicts_fact)
            if var not in out:
                out[var] = (ev.contradicts_fact, -1)
        return out

    def _leaning(self, ev: Evidence, var: str) -> Optional[str]:
        """Which outcome of `var` an item pushes towards (for agreement checks)."""
        eff = self.effects(ev).get(var)
        if not eff:
            return None
        fact_id, sign = eff
        outcomes = self.variables()[var]
        if sign > 0:
            return fact_id
        if len(outcomes) == 2:
            return next(o for o in outcomes if o != fact_id)
        if len(outcomes) == 1:
            return "not:" + fact_id
        return None

    @staticmethod
    def _origin(ev: Evidence) -> str:
        # Two testimonies from one witness are not independent; a recording is its own origin
        return ev.source_witness_id if ev.type == "Testimony" else ev.id

    # ---------- reliability ----------
    def base_reliability(self, ev: Evidence) -> float:
        reliability = ev.authenticity_score
        if ev.type == "Testimony" and ev.source_witness_id:
            witness = self.witness_map[ev.source_witness_id]
            reliability *= (1.0 - witness.bias_score)
        reliability *= ev.opportunity_to_observe_score
        reliability *= math.exp(-DECAY_CONSTANT * ev.time_elapsed_days)
        if ev.impeached:
            reliability *= IMPEACHMENT_FACTOR
        return max(0.0, min(1.0, reliability))

    def consistency_factor(self, ev: Evidence, pool: List[Evidence]) -> float:
        """A9: corroboration by independent items raises testimony weight; contradiction lowers it
        unless a non-testimonial item independently backs the witness."""
        if ev.type != "Testimony":
            return 1.0
        agree, disagree, physical_backing = 0, 0, False
        for var in self.effects(ev):
            lean = self._leaning(ev, var)
            for other in pool:
                if other.id == ev.id or self._origin(other) == self._origin(ev):
                    continue
                other_lean = self._leaning(other, var)
                if other_lean is None:
                    continue
                if other_lean == lean:
                    agree += 1
                    physical_backing |= other.type != "Testimony"
                else:
                    disagree += 1
        factor = 1.0 + CORROBORATION_BONUS * min(agree, 3)
        if disagree and not physical_backing:
            factor *= 1.0 - CONTRADICTION_PENALTY * min(disagree, 2)
        return factor

    def calculate_evidence_reliability(self, ev: Evidence, pool: Optional[List[Evidence]] = None) -> float:
        pool = self.pool() if pool is None else pool
        return max(0.0, min(1.0, self.base_reliability(ev) * self.consistency_factor(ev, pool)))

    @staticmethod
    def likelihood_ratio(reliability: float) -> float:
        # If reliability is low (noise), probabilities converge to 0.5 (meaningless)
        p_true = 0.5 + (P_E_GIVEN_TRUE - 0.5) * reliability
        p_false = 0.5 + (P_E_GIVEN_FALSE - 0.5) * reliability
        return p_true / p_false

    # ---------- inference ----------
    def compute(self) -> Dict[str, float]:
        """Posterior for every fact given the current pool. Does not modify the dispute."""
        pool = self.pool()
        posts: Dict[str, float] = {}
        self.trace = {}
        for var, outcomes in self.variables().items():
            facts = [self.fact_map[o] for o in outcomes]
            if len(facts) == 1:
                weights = {facts[0].id: facts[0].prior_probability, "not": 1.0 - facts[0].prior_probability}
            else:
                total = sum(f.prior_probability for f in facts)
                weights = {f.id: f.prior_probability / total for f in facts}
            steps = []
            for ev in pool:
                eff = self.effects(ev).get(var)
                if not eff:
                    continue
                fact_id, sign = eff
                r = self.calculate_evidence_reliability(ev, pool)
                lr = self.likelihood_ratio(r)
                weights[fact_id] *= lr if sign > 0 else 1.0 / lr
                z = sum(weights.values())
                snapshot = {k: v / z for k, v in weights.items() if k != "not"}
                steps.append((ev.id, "supports" if sign > 0 else "contradicts", r, snapshot))
            z = sum(weights.values())
            for f in facts:
                posts[f.id] = weights[f.id] / z
            self.trace[var] = steps
        self.direct = dict(posts)  # belief from each fact's own evidence, before dependencies
        return self._apply_dependencies(posts)

    def _apply_dependencies(self, posts: Dict[str, float]) -> Dict[str, float]:
        """Facts that depend on lower facts (e.g. the final claim "Ravi sent the list" depends on
        "his account downloaded it" and "he was in the office").

        Jeffrey's rule: the lower facts are uncertain, so average over every combination of them
        being true or false, weighted by their current beliefs:
            P(fact) = sum over states  P(state) x P(fact | own evidence, state)
        where P(fact | own evidence, state) multiplies the fact's own-evidence odds by the
        `if_true` / `if_false` factor of each lower fact. Lower facts are updated first, so a
        change anywhere below flows up to the claim."""
        from itertools import product
        self.dependency_trace = {}
        done = set()

        def resolve(fid, stack=()):
            if fid in done or fid not in self.fact_map:
                return
            if fid in stack:
                raise ValueError(f"circular dependency at {fid}")
            deps = [d for d in self.fact_map[fid].depends_on if d.get("fact") in self.fact_map]
            for d in deps:
                resolve(d["fact"], stack + (fid,))
            if deps:
                p0 = min(max(posts[fid], 1e-9), 1 - 1e-9)
                odds = p0 / (1 - p0)
                total = 0.0
                for states in product((True, False), repeat=len(deps)):
                    weight, lr = 1.0, 1.0
                    for d, true in zip(deps, states):
                        q = posts[d["fact"]]
                        weight *= q if true else 1 - q
                        lr *= float(d.get("if_true", 1.0)) if true else float(d.get("if_false", 1.0))
                    o = odds * lr
                    total += weight * o / (1 + o)
                self.dependency_trace[fid] = {"own_evidence": p0, "after_dependencies": total,
                                              "depends_on": {d["fact"]: posts[d["fact"]] for d in deps}}
                posts[fid] = total
            done.add(fid)

        for fid in list(posts):
            resolve(fid)
        return posts

    def update_beliefs(self, verbose: bool = True) -> Dict[str, float]:
        """
        Applies Bayes' Theorem to update the current_probability of all Facts.
        """
        posts = self.compute()
        for fid, p in posts.items():
            self.fact_map[fid].current_probability = p
        if verbose:
            mode = "admissible evidence only" if self.admissible_only else "ALL evidence (incl. excluded)"
            print(f"\n--- MODULE 3: BAYESIAN FACTUAL UNCERTAINTY UPDATE ({mode}) ---")
            for var, outcomes in self.variables().items():
                label = " / ".join(outcomes)
                print(f"\nVariable [{var}] outcomes: {label}")
                for f_id in outcomes:
                    print(f"  -> Prior {f_id}: {self.fact_map[f_id].prior_probability:.1%}")
                for ev_id, direction, r, snap in self.trace[var]:
                    shown = ", ".join(f"{k}={v:.1%}" for k, v in snap.items())
                    print(f"  + {ev_id} ({direction}) | Reliability: {r:.2f} | {shown}")
                for f_id in outcomes:
                    print(f"  => Final {f_id}: {posts[f_id]:.1%}")
        return posts

    def introduce_evidence(self, ev_id: str, verbose: bool = True) -> Dict[str, Tuple[float, float]]:
        """A10: add one item to the court record and update beliefs incrementally.
        Returns {fact_id: (before, after)} for facts that moved."""
        before = self.compute()
        if self.heard is None:
            self.heard = []
        if ev_id not in self.heard:
            self.heard.append(ev_id)
        after = self.update_beliefs(verbose=False)
        moved = {f: (before[f], after[f]) for f in after if abs(after[f] - before[f]) > 1e-9}
        ev = self.dispute.evidence_by_id(ev_id)
        self.history.append({"evidence": ev_id, "admissible": ev.is_admissible, "moved": moved})
        if verbose:
            if not moved:
                why = "excluded, not counted" if (self.admissible_only and not ev.is_admissible) else "no change"
                print(f"  [Bayes] {ev_id}: {why}")
            for f, (b, a) in moved.items():
                print(f"  [Bayes] {ev_id}: P({f}) {b:.1%} -> {a:.1%}")
        return moved

    def refresh(self) -> Dict[str, float]:
        """Recompute after something about existing items changed (impeachment, concession, exclusion)."""
        return self.update_beliefs(verbose=False)


class LegalUncertaintyEvaluator:
    """
    Distinguishes Legal Uncertainty (Rule Application) from Factual Uncertainty.

    A11: certainty now comes from what the knowledge base returned for the argument's
    legal issue: a noisy-OR over retrieved authorities, each weighted by retrieval
    relevance and by the kind of authority (statute > Supreme Court case > other). The best
    authority counts fully; each further one counts half, because extra loosely related hits
    should not make a rule look settled.
    Arguments with no retrieved authority fall back to the old precedent-count rule.
    """
    AUTHORITY_WEIGHT = {"statute": 0.9, "setting_rule": 0.9, "case": 0.8, "fictional_case": 0.8}
    ADVERSE_FACTOR = 0.5  # How much an authority favouring the other side cuts certainty
    MIN_RELEVANCE = 0.25
    CAP = 0.95

    def __init__(self, dispute: FictionalDispute):
        self.dispute = dispute

    def certainty_from_retrieval(self, arg: Argument) -> Tuple[float, str]:
        relevant = [p for p in arg.retrieved if p.relevance >= self.MIN_RELEVANCE]
        # Authorities that favour the other side count against the argument, not for it
        adverse = [p for p in relevant if p.favours and p.favours != arg.side]
        useful = [p for p in relevant if p not in adverse]
        if not useful:
            return 0.10, "No relevant authority retrieved (Highly Uncertain)"
        useful.sort(key=lambda p: -self.AUTHORITY_WEIGHT.get(p.kind, 0.5) * p.relevance)
        miss = 1.0
        for i, p in enumerate(useful):
            miss *= 1.0 - self.AUTHORITY_WEIGHT.get(p.kind, 0.5) * p.relevance * (1.0 if i == 0 else 0.5)
        certainty = min(self.CAP, 1.0 - miss)
        for p in adverse:
            certainty *= 1.0 - self.ADVERSE_FACTOR * self.AUTHORITY_WEIGHT.get(p.kind, 0.5) * p.relevance
        if certainty >= 0.75:
            label = "Well-supported rule"
        elif certainty >= 0.5:
            label = "Arguable rule (Moderate)"
        else:
            label = "Weak or novel application (Uncertain)"
        if adverse:
            label += "; contested by " + ", ".join(p.citation for p in adverse)
        return certainty, label

    @staticmethod
    def certainty_from_count(arg: Argument) -> Tuple[float, str]:
        precedent_count = len(arg.supported_by_precedents)
        if precedent_count >= 3:
            return 0.95, "Established Precedent (Strong)"
        if precedent_count == 2:
            return 0.70, "Disputed Rule (Moderate)"
        if precedent_count == 1:
            return 0.40, "Novel/Weak Application (Uncertain)"
        return 0.10, "No Precedent (Highly Uncertain)"

    def evaluate_arguments(self, verbose: bool = True):
        if verbose:
            print("\n--- MODULE 3: LEGAL UNCERTAINTY (RULE APPLICATION) ---")
        for arg in self.dispute.arguments:
            if arg.retrieved:
                certainty, label = self.certainty_from_retrieval(arg)
                basis = ", ".join(f"{p.citation} ({p.relevance:.2f})" for p in arg.retrieved)
            else:
                certainty, label = self.certainty_from_count(arg)
                basis = f"{len(arg.supported_by_precedents)} precedents (count rule)"
            arg.legal_certainty_score = certainty
            if verbose:
                print(f"Argument [{arg.id}] '{arg.claim}'")
                print(f"  -> Legal Certainty: {certainty:.1%} ({label}) | {basis}")


def argument_factual_confidence(dispute: FictionalDispute, arg: Argument) -> Optional[float]:
    """Probability that every fact the argument needs is true (B8: each fact once).
    Facts are treated as independent across variables; outcomes of one exclusive group
    cannot both hold, so the product is 0 in that case."""
    facts = dispute.argument_facts(arg)
    if not facts:
        return None
    groups = [dispute.fact_by_id(f).exclusive_group for f in facts if dispute.fact_by_id(f).exclusive_group]
    if len(groups) != len(set(groups)):
        return 0.0
    prob = 1.0
    for f in facts:
        prob *= dispute.fact_by_id(f).current_probability
    return prob


def playable_arguments(dispute: FictionalDispute) -> Tuple[List[Argument], List[Argument]]:
    """B4: an argument stays in play only if at least one of its evidence items is admissible."""
    ok, dropped = [], []
    for arg in dispute.arguments:
        if any(dispute.evidence_by_id(e).is_admissible for e in arg.supported_by_evidence_ids):
            ok.append(arg)
        else:
            dropped.append(arg)
    return ok, dropped


def generate_confidence_report(dispute: FictionalDispute, verbose: bool = True,
                               all_evidence_probs: Optional[Dict[str, float]] = None) -> List[Dict]:
    """Returns one row per argument. `all_evidence_probs` (optional) adds the B1 comparison column."""
    rows = []
    ok, dropped = playable_arguments(dispute)
    if verbose:
        print("\n=======================================================")
        print(" FINAL JUDICIAL CONFIDENCE REPORT")
        print("=======================================================")
    for arg in ok:
        fact_conf = argument_factual_confidence(dispute, arg)
        total = None if fact_conf is None else fact_conf * arg.legal_certainty_score
        row = {"id": arg.id, "side": arg.side, "claim": arg.claim, "legal": arg.legal_certainty_score,
               "factual": fact_conf, "total": total, "facts": dispute.argument_facts(arg)}
        if all_evidence_probs is not None:
            prob = 1.0
            for f in row["facts"]:
                prob *= all_evidence_probs[f]
            row["factual_with_excluded"] = prob
        rows.append(row)
        if verbose:
            print(f"\nArgument [{arg.id}]: {arg.claim} ({arg.side})")
            print(f" - Facts needed: {', '.join(row['facts'])}")
            print(f" - Legal Rule Certainty: {arg.legal_certainty_score:.1%}")
            if fact_conf is None:
                print(" - No factual anchors found.")
            else:
                print(f" - Underlying Factual Confidence: {fact_conf:.1%}")
                if "factual_with_excluded" in row:
                    print(f"   (would be {row['factual_with_excluded']:.1%} if excluded evidence were counted)")
                print(f" => Total Argument Confidence: {total:.1%}")
    for arg in dropped:
        rows.append({"id": arg.id, "side": arg.side, "claim": arg.claim, "excluded": True})
        if verbose:
            print(f"\nArgument [{arg.id}] EXCLUDED: no admissible evidence supports '{arg.claim}'")
    return rows
