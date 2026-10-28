from typing import Callable, Dict, List, Optional, Tuple
from src.simulator.dispute_schema import FictionalDispute, Evidence

PRIVILEGE_KEYWORDS = ["attorney", "lawyer", "privileged", "confidential legal"]


class AdmissibilityCSP:
    """Module 1: admissibility as a constraint satisfaction problem.

    Variables are evidence items, each with domain {admit, exclude}. An item may take
    the value "admit" only if it satisfies every constraint below. All failing
    constraints are recorded (not just the first) so the judge can cite each ground.

    Most constraints are unary (they look at one item). "Contents of document" is a binary
    constraint between two variables: an oral account of a document's contents (Arjun describing
    the email) may be admitted only if the document itself is admitted. Its check recurses into
    the document's own constraints, which propagates exclusions along these links the way arc
    consistency does.

    Bias is deliberately NOT a constraint here (B11): a biased witness is still
    competent to testify; bias lowers weight in Module 3 instead. Pass
    `bias_threshold` to turn it into a hard constraint for experiments.
    """

    def __init__(self, dispute: FictionalDispute, bias_threshold: Optional[float] = None):
        self.dispute = dispute
        self.witness_map = {w.id: w for w in dispute.witnesses}
        self.bias_threshold = bias_threshold
        self.constraints: List[Tuple[str, Callable[[Evidence], bool]]] = [
            ("Relevance", self._constraint_relevance),
            ("Source", self._constraint_source),
            ("Authenticity", self._constraint_authenticity),
            ("Electronic-record certificate", self._constraint_certificate),
            ("Hearsay", self._constraint_hearsay),
            ("Competence", self._constraint_competence),
            ("Privilege", self._constraint_privilege),
            ("Procedure", self._constraint_procedure),
            ("Contents of document", self._constraint_document_contents),
        ]
        if bias_threshold is not None:
            self.constraints.append(("Bias", self._constraint_bias))

    def _constraint_relevance(self, ev: Evidence) -> bool:
        return bool(ev.supports_fact or ev.contradicts_fact)

    def _constraint_source(self, ev: Evidence) -> bool:
        # Every item needs a traceable source: a witness who gives it, or a custodian of the record
        if ev.type == "Testimony":
            return bool(ev.source_witness_id)
        return bool(ev.source_witness_id or ev.custodian)

    def _constraint_authenticity(self, ev: Evidence) -> bool:
        if ev.type in ['Digital', 'Physical', 'Document']:
            return ev.authenticity_score >= 0.4
        return True

    def _constraint_certificate(self, ev: Evidence) -> bool:
        # Electronic records are proved with a certificate (s.63 BSA 2023 / old s.65B Evidence Act)
        if ev.type in ['Digital', 'Document']:
            return ev.has_certificate
        return True

    def _constraint_hearsay(self, ev: Evidence) -> bool:
        # Oral evidence must be direct: the speaker must have perceived the fact themselves
        if ev.type == 'Testimony':
            return ev.first_hand
        return True

    def _constraint_competence(self, ev: Evidence) -> bool:
        if ev.type == 'Testimony' and ev.source_witness_id:
            witness = self.witness_map.get(ev.source_witness_id)
            if witness and witness.reliability_score < 0.3:
                return False
        return True

    def _constraint_privilege(self, ev: Evidence) -> bool:
        if ev.privileged:
            return False
        if ev.type == 'Document':
            if any(kw in ev.description.lower() for kw in PRIVILEGE_KEYWORDS):
                return False
        return True

    def _constraint_procedure(self, ev: Evidence) -> bool:
        return ev.lawfully_obtained and ev.disclosed_before_hearing

    def _constraint_document_contents(self, ev: Evidence, _seen=None) -> bool:
        # Binary: oral evidence of what a document says stands or falls with the document (BSA s.54)
        if not ev.proves_contents_of:
            return True
        seen = (_seen or set()) | {ev.id}
        doc = next((e for e in self.dispute.evidence if e.id == ev.proves_contents_of), None)
        if doc is None or doc.id in seen:
            return False
        unary_ok = all(check(doc) for name, check in self.constraints if name != "Contents of document")
        return unary_ok and self._constraint_document_contents(doc, seen)

    def _constraint_bias(self, ev: Evidence) -> bool:
        if ev.type == 'Testimony' and ev.source_witness_id:
            witness = self.witness_map.get(ev.source_witness_id)
            return not (witness and witness.bias_score > self.bias_threshold)
        return True

    def failed_constraints(self, ev: Evidence) -> List[str]:
        return [name for name, check in self.constraints if not check(ev)]

    def evaluate_evidence(self) -> Dict[str, Tuple[bool, str]]:
        results = {}
        for ev in self.dispute.evidence:
            failed = self.failed_constraints(ev)
            if failed:
                results[ev.id] = (False, "Failed " + ", ".join(failed))
            else:
                results[ev.id] = (True, "Passes all constraints.")
        return results


class JudgeAgent:
    def __init__(self, name: str):
        self.name = name

    def preside_over_admissibility(self, dispute: FictionalDispute, verbose: bool = True):
        if verbose:
            print(f"\n Judge {self.name} is reviewing the evidence...")
        csp = AdmissibilityCSP(dispute)
        verdicts = csp.evaluate_evidence()

        for ev in dispute.evidence:
            is_admissible, reason = verdicts[ev.id]
            ev.is_admissible = is_admissible
            ev.exclusion_reason = "" if is_admissible else reason
            status = "ADMITTED" if is_admissible else "REJECTED"
            if verbose:
                print(f" - Evidence [{ev.id}] ({ev.type}): {status} | {reason}")
        return verdicts

    def rule_on_objection(self, dispute: FictionalDispute, ev: Evidence) -> Tuple[bool, List[str]]:
        """Returns (sustained, grounds). An objection is sustained when the CSP excludes the item."""
        grounds = AdmissibilityCSP(dispute).failed_constraints(ev)
        return bool(grounds), grounds
