from typing import Dict, List, Optional, Tuple
from src.simulator.dispute_schema import FictionalDispute, Evidence, Argument
from src.simulator.judge_agent import AdmissibilityCSP

SCORE_DECIMALS = 6  # B9: round scores so float noise cannot decide a tie


def categorize_evidence(dispute: FictionalDispute, verbose: bool = True) -> Dict[str, List[str]]:
    """
    Module 1 Requirement: Distinguish between persuasive, admissible, and evidence that satisfies both.
    """
    # First, run the CSP to determine admissibility
    csp = AdmissibilityCSP(dispute)
    verdicts = csp.evaluate_evidence()

    buckets = {"golden": [], "weak": [], "tragic": [], "junk": []}
    for ev in dispute.evidence:
        is_adm, reason = verdicts[ev.id]
        ev.is_admissible = is_adm  # Update state
        ev.exclusion_reason = "" if is_adm else reason
        is_persuasive = ev.persuasiveness_score >= 0.7
        if is_adm and is_persuasive:
            buckets["golden"].append(ev.id)   # Admissible AND Persuasive
        elif is_adm:
            buckets["weak"].append(ev.id)     # Admissible BUT Weak
        elif is_persuasive:
            buckets["tragic"].append(ev.id)   # Inadmissible BUT Persuasive
        else:
            buckets["junk"].append(ev.id)     # Inadmissible AND Weak

    if verbose:
        print("\n--- MODULE 1: EVIDENCE CATEGORIZATION ---")
        print(f" GOLDEN (Admissible & Persuasive): {buckets['golden']}")
        print(f" WEAK (Admissible but Weak): {buckets['weak']}")
        print(f" TRAGIC (Inadmissible but Persuasive): {buckets['tragic']}")
        print(f" JUNK (Inadmissible & Weak): {buckets['junk']}")
        print("-----------------------------------------\n")
    return buckets


def _fact_leaning(dispute: FictionalDispute, ev: Evidence) -> List[Tuple[str, str]]:
    """(variable, favoured outcome) pairs an item pushes towards. Mirrors the Bayesian model."""
    facts = {f.id: f for f in dispute.facts}
    groups: Dict[str, List[str]] = {}
    for f in dispute.facts:
        groups.setdefault(f.exclusive_group or f.id, []).append(f.id)
    out = []
    if ev.supports_fact in facts:
        f = facts[ev.supports_fact]
        out.append((f.exclusive_group or f.id, f.id))
    if ev.contradicts_fact in facts:
        f = facts[ev.contradicts_fact]
        var = f.exclusive_group or f.id
        if all(v != var for v, _ in out):
            others = [o for o in groups[var] if o != f.id]
            out.append((var, others[0] if len(others) == 1 else "not:" + f.id))
    return out


def detect_counters(dispute: FictionalDispute) -> Dict[str, List[str]]:
    """B10: argument A counters argument B (other side) when A's admissible evidence pushes
    a fact that B needs towards a different outcome. Replaces hand-typed counters."""
    needs: Dict[str, Dict[str, str]] = {}
    for arg in dispute.arguments:
        req = {}
        for f_id in dispute.argument_facts(arg):
            f = dispute.fact_by_id(f_id)
            req[f.exclusive_group or f.id] = f.id
        needs[arg.id] = req
    result: Dict[str, List[str]] = {a.id: [] for a in dispute.arguments}
    for a in dispute.arguments:
        pushes = set()
        for e_id in a.supported_by_evidence_ids:
            ev = dispute.evidence_by_id(e_id)
            if ev.is_admissible:
                pushes.update(_fact_leaning(dispute, ev))
        for b in dispute.arguments:
            if b.side == a.side:
                continue
            for var, outcome in pushes:
                if var in needs[b.id] and needs[b.id][var] != outcome:
                    result[a.id].append(b.id)
                    break
    for a in dispute.arguments:
        a.counters_detected = result[a.id]
    return result


class LegalMinimax:
    """
    Module 1 Requirement: Adversarial Search (Minimax with alpha-beta pruning) for argument selection.
    Zero-Sum Game where Plaintiff tries to maximize score, Defendant tries to minimize.

    `scoring` decides how strong an argument is:
    - "persuasion": sum of the persuasiveness of its admissible evidence (how a listener is swayed)
    - "belief": P(all its facts hold) x legal certainty, from Module 3 (how a court should weigh it).
      Uses each fact's current_probability, so run the Bayesian network first.
    """
    def __init__(self, dispute: FictionalDispute, scoring: str = "persuasion"):
        self.dispute = dispute
        self.scoring = scoring
        self.ev_map = {e.id: e for e in dispute.evidence}
        self.nodes_expanded = 0

        # Only arguments with admissible evidence can be played, and only that evidence counts
        self.valid_arguments = [
            arg for arg in dispute.arguments
            if any(self.ev_map[e_id].is_admissible for e_id in arg.supported_by_evidence_ids)
        ]
        detect_counters(dispute)

    def _arg_strength(self, arg: Argument) -> float:
        if self.scoring == "belief":
            from src.simulator.bayesian_model import argument_factual_confidence
            factual = argument_factual_confidence(self.dispute, arg) or 0.0
            return factual * arg.legal_certainty_score
        return sum(self.ev_map[e].persuasiveness_score for e in arg.supported_by_evidence_ids
                   if self.ev_map[e].is_admissible)

    def evaluate_state(self, p_played: List[Argument], d_played: List[Argument]) -> float:
        """Heuristic evaluation of the courtroom state."""
        score = 0.0
        p_ids = {p.id for p in p_played}
        for arg in p_played:
            score += self._arg_strength(arg)
        # The plaintiff moves first, so the defence is always the side replying to a played argument
        for arg in d_played:
            s = self._arg_strength(arg)
            # If Defendant directly counters a Plaintiff argument, double the damage!
            if set(arg.counters_detected) & p_ids:
                s *= 2.0
            score -= s
        return round(score, SCORE_DECIMALS)

    def _tie_key(self, arg: Argument) -> Tuple[float, str]:
        # B9: deterministic tie-break. Prefer higher legal certainty, then the earlier id.
        return (-arg.legal_certainty_score, arg.id)

    def minimax(self, p_played: List[Argument], d_played: List[Argument],
                remaining_args: List[Argument], depth: int, is_maximizing: bool,
                alpha: float = float('-inf'), beta: float = float('inf')) -> Tuple[float, Optional[Argument]]:
        self.nodes_expanded += 1
        # Terminal node
        if depth == 0 or not remaining_args:
            return self.evaluate_state(p_played, d_played), None

        side = 'Plaintiff' if is_maximizing else 'Defendant'
        moves = sorted([a for a in remaining_args if a.side == side], key=self._tie_key)
        if not moves:
            # A side with nothing left passes; the other side may still move
            other = [a for a in remaining_args if a.side != side]
            if not other:
                return self.evaluate_state(p_played, d_played), None
            score, _ = self.minimax(p_played, d_played, remaining_args, depth - 1, not is_maximizing, alpha, beta)
            return score, None

        best_move = None
        best = float('-inf') if is_maximizing else float('inf')
        for move in moves:
            new_rem = [a for a in remaining_args if a.id != move.id]
            if is_maximizing:
                score, _ = self.minimax(p_played + [move], d_played, new_rem, depth - 1, False, alpha, beta)
                if score > best:  # strict: ties keep the earlier (preferred) move
                    best, best_move = score, move
                alpha = max(alpha, best)
            else:
                score, _ = self.minimax(p_played, d_played + [move], new_rem, depth - 1, True, alpha, beta)
                if score < best:
                    best, best_move = score, move
                beta = min(beta, best)
            if beta <= alpha:
                break
        return best, best_move

    def principal_variation(self, depth: int, first_mover_maximizing: bool = True) -> Tuple[float, List[Argument]]:
        """The full expected exchange (both sides' best replies), not only the opening move."""
        p, d, rem = [], [], list(self.valid_arguments)
        line: List[Argument] = []
        maximizing = first_mover_maximizing
        score, _ = self.minimax([], [], rem, depth, maximizing)
        for remaining_depth in range(depth, 0, -1):
            _, move = self.minimax(p, d, rem, remaining_depth, maximizing)
            if move is None:
                maximizing = not maximizing
                continue
            line.append(move)
            (p if move.side == "Plaintiff" else d).append(move)
            rem = [a for a in rem if a.id != move.id]
            maximizing = not maximizing
        return score, line


class EvidenceMinimax:
    """Minimax over *evidence* (brief: "each side selects arguments or evidence").

    Each side may lead at most `budget` of its own admissible items (court time is limited).
    Players alternate; a move is "present item X" or "pass". A position is scored with Module 3:
    the court's belief given the items presented so far, turned into each side's best argument
    (P(all its facts) x legal certainty). Score = plaintiff's best - defence's best.
    The answer is the order in which each side should lead its evidence.
    """

    def __init__(self, dispute: FictionalDispute, budget: int = 2):
        from src.simulator.bayesian_model import BayesianBeliefNetwork  # local: avoids a module cycle
        self._net = BayesianBeliefNetwork
        self.dispute = dispute
        self.budget = budget
        self.items = {side: [e for e in dispute.evidence if e.offered_by == side and e.is_admissible]
                      for side in ("Plaintiff", "Defendant")}
        self.playable = [a for a in dispute.arguments
                         if any(dispute.evidence_by_id(e).is_admissible for e in a.supported_by_evidence_ids)]
        self._cache: Dict[frozenset, float] = {}
        self.nodes_expanded = 0

    def evaluate(self, presented: List[str]) -> float:
        key = frozenset(presented)
        if key not in self._cache:
            post = self._net(self.dispute, admissible_only=True, evidence_ids=list(presented)).compute()
            best = {"Plaintiff": 0.0, "Defendant": 0.0}
            for a in self.playable:
                facts = self.dispute.argument_facts(a)
                if not facts:
                    continue
                conf = a.legal_certainty_score
                for f in facts:
                    conf *= post[f]
                best[a.side] = max(best[a.side], conf)
            self._cache[key] = round(best["Plaintiff"] - best["Defendant"], SCORE_DECIMALS)
        return self._cache[key]

    def _search(self, presented, used, maximizing, depth, alpha, beta):
        self.nodes_expanded += 1
        if depth == 0:
            return self.evaluate(presented), []
        side = "Plaintiff" if maximizing else "Defendant"
        moves = [e.id for e in self.items[side] if e.id not in presented] if used[side] < self.budget else []
        moves.append(None)  # passing is always allowed
        best_score = float("-inf") if maximizing else float("inf")
        best_line: List[Optional[str]] = []
        for m in moves:
            nxt = presented + [m] if m else presented
            nused = dict(used, **{side: used[side] + (1 if m else 0)})
            score, line = self._search(nxt, nused, not maximizing, depth - 1, alpha, beta)
            if (maximizing and score > best_score) or (not maximizing and score < best_score):
                best_score, best_line = score, [(side, m)] + line
            if maximizing:
                alpha = max(alpha, best_score)
            else:
                beta = min(beta, best_score)
            if beta <= alpha:
                break
        return best_score, best_line

    def best_order(self):
        """(score, [(side, evidence id or None for pass), ...]) for 2 x budget moves, plaintiff first."""
        return self._search([], {"Plaintiff": 0, "Defendant": 0}, True, 2 * self.budget,
                            float("-inf"), float("inf"))


if __name__ == "__main__":
    from src.simulator.case_loader import load_case

    dispute = load_case()
    categorize_evidence(dispute)
    print("--- MODULE 1: MINIMAX ADVERSARIAL SEARCH ---")
    search_engine = LegalMinimax(dispute)
    print(f"Valid arguments: {[a.id for a in search_engine.valid_arguments]}")
    print(f"Detected counters: { {a.id: a.counters_detected for a in dispute.arguments} }")
    for depth in (2, 3):
        score, line = search_engine.principal_variation(depth)
        print(f"Depth {depth}: score {score:+.2f}, expected exchange {[a.id for a in line]}")
