from dataclasses import dataclass, field
from typing import Dict, List, Optional

EVIDENCE_TYPES = ("Testimony", "Document", "Digital", "Physical")


@dataclass
class Concession:
    """Something a witness admits under questioning (Module 2/5 re-planning trigger).

    `trigger` is the hearing action that draws it out ("cross" or "clarify").
    `changes` maps evidence-field names to new values, e.g. {"opportunity_to_observe_score": 0.3}.
    """
    trigger: str
    text: str
    evidence_id: str
    changes: Dict[str, float] = field(default_factory=dict)


@dataclass
class Witness:
    id: str
    name: str
    reliability_score: float  # Base competence of the witness (used by the CSP)
    hidden_knowledge: str  # Everything the witness actually knows; witness agents may only speak from this
    bias_score: float = 0.0  # Module 3: 0.0 (unbiased) to 1.0 (completely biased)
    side: str = "Neutral"  # Which party is expected to call the witness
    statement: str = ""  # Plain-text statement, the input to NLU (Module 4)
    appears_in_court: bool = True
    concessions: List[Concession] = field(default_factory=list)


@dataclass
class Evidence:
    id: str
    type: str  # One of EVIDENCE_TYPES
    description: str
    is_admissible: bool
    authenticity_score: float
    supports_fact: str
    contradicts_fact: Optional[str] = None
    source_witness_id: Optional[str] = None
    persuasiveness_score: float = 0.0
    # Module 3 probabilistic factors
    time_elapsed_days: int = 0
    opportunity_to_observe_score: float = 1.0  # 0.0 (couldn't see) to 1.0 (clear view)
    # Module 1 CSP inputs (source and procedural constraints)
    custodian: Optional[str] = None  # Who kept a document/record when no witness hands it over
    first_hand: bool = True  # Testimony: did the speaker perceive it themselves? (hearsay rule)
    privileged: bool = False  # Lawyer-client communication
    lawfully_obtained: bool = True
    disclosed_before_hearing: bool = True
    has_certificate: bool = True  # Electronic records need a s.63 BSA certificate
    offered_by: str = "Plaintiff"  # Which side tenders the item
    # Event data for the graph's timeline search (Module 1)
    event_time: Optional[str] = None  # "HH:MM" or "HH:MM-HH:MM"
    location: Optional[str] = None
    subject: Optional[str] = None  # Person the item places somewhere
    impeached: bool = False  # Set when cross-examination succeeds
    proves_contents_of: Optional[str] = None  # Oral account of a document's contents (binary CSP constraint)
    exclusion_reason: str = ""


@dataclass
class Fact:
    """Module 3: Factual claims with tracked Bayesian probabilities."""
    id: str
    description: str
    prior_probability: float = 0.5
    current_probability: float = 0.5
    # Facts sharing a group are mutually exclusive, exhaustive outcomes of one variable
    exclusive_group: Optional[str] = None
    # Lower facts this fact depends on: [{"fact": id, "if_true": LR, "if_false": LR}]. How much
    # more (or less) likely this fact is when the lower fact is true / false.
    depends_on: List[Dict] = field(default_factory=list)
    # Extra phrases a witness might use for this fact ("watching the match" for being at home).
    # Written by the case author; if empty and an LLM is running, NLU asks the LLM once (nlu.ensure_cues).
    cues: List[str] = field(default_factory=list)


@dataclass
class Precedent:
    """A legal authority retrieved from the knowledge base (Phase 2)."""
    id: str
    title: str
    kind: str  # "statute" or "case"
    citation: str
    text: str
    relevance: float  # Retrieval similarity, 0..1
    source: str = "local"  # "chroma", "local" or "case"
    favours: Optional[str] = None  # Side an authority helps, if it takes a side (fictional precedents)
    elements: List[str] = field(default_factory=list)  # Facts a rule requires (fictional setting rules)


@dataclass
class Argument:
    id: str
    side: str
    claim: str
    supported_by_evidence_ids: List[str]
    supported_by_precedents: List[str]
    counters_argument_id: Optional[str] = None
    legal_certainty_score: float = 0.0  # Legal uncertainty vs factual uncertainty
    fact_ids: List[str] = field(default_factory=list)  # Facts the claim needs (all must hold)
    legal_issue: str = ""  # Query used to retrieve authorities
    retrieved: List[Precedent] = field(default_factory=list)
    counters_detected: List[str] = field(default_factory=list)


@dataclass
class FictionalDispute:
    id: str
    title: str
    domain: str
    background_facts: str
    facts: List[Fact] = field(default_factory=list)
    witnesses: List[Witness] = field(default_factory=list)
    evidence: List[Evidence] = field(default_factory=list)
    arguments: List[Argument] = field(default_factory=list)
    parties: Dict[str, str] = field(default_factory=dict)
    # Fictional setting rules and precedents that belong to this case's legal world
    case_authorities: List[Dict] = field(default_factory=list)
    # The final claim the plaintiff must prove (a fact id); the verdict turns on it alone
    claim_id: Optional[str] = None

    def evidence_by_id(self, ev_id: str) -> Evidence:
        return next(e for e in self.evidence if e.id == ev_id)

    def fact_by_id(self, fact_id: str) -> Fact:
        return next(f for f in self.facts if f.id == fact_id)

    def witness_by_id(self, w_id: str) -> Witness:
        return next(w for w in self.witnesses if w.id == w_id)

    def argument_facts(self, arg: Argument, admissible_only: bool = True) -> List[str]:
        """Distinct facts an argument relies on (fixes B8: no double counting)."""
        if arg.fact_ids:
            return list(dict.fromkeys(arg.fact_ids))
        out = []
        for ev_id in arg.supported_by_evidence_ids:
            ev = self.evidence_by_id(ev_id)
            if admissible_only and not ev.is_admissible:
                continue
            if ev.supports_fact and ev.supports_fact not in out:
                out.append(ev.supports_fact)
        return out

    def generate_mermaid_graph(self) -> str:
        def label(text: str) -> str:
            return text.replace('"', "'")

        lines = ["graph TD", "    %% Case Info", f'    Case["{label(self.title)}"]']
        lines.append("    Case --> EV[Evidence Pool]")
        lines.append("    Case --> WIT[Witness Pool]")
        lines.append("    Case --> FACT[Facts in issue]")
        lines.append("    Case --> ARG[Arguments]")
        for w in self.witnesses:
            color = "green" if w.reliability_score > 0.7 else "red"
            lines.append(f'    WIT --> W_{w.id}(["{label(w.name)} <br> Bias: {w.bias_score}"])')
            lines.append(f"    style W_{w.id} stroke:{color},stroke-width:2px")
        for f in self.facts:
            lines.append(f'    FACT --> F_{f.id}["{label(f.description)} <br> P={f.current_probability:.0%}"]')
        for e in self.evidence:
            shape_start, shape_end = ("[[", "]]") if e.is_admissible else ("((", "))")
            lines.append(f'    EV --> E_{e.id}{shape_start}"{label(e.description)}"{shape_end}')
            if e.source_witness_id:
                lines.append(f"    W_{e.source_witness_id} -.Provides.-> E_{e.id}")
            if e.supports_fact:
                lines.append(f"    E_{e.id} -->|supports| F_{e.supports_fact}")
            if e.contradicts_fact:
                lines.append(f"    E_{e.id} -.->|contradicts| F_{e.contradicts_fact}")
        for a in self.arguments:
            lines.append(f'    ARG --> A_{a.id}{{"{a.side}: {label(a.claim)}"}}')
            for ev_id in a.supported_by_evidence_ids:
                lines.append(f"    E_{ev_id} ==>|Supports| A_{a.id}")
            for target in a.counters_detected or ([a.counters_argument_id] if a.counters_argument_id else []):
                lines.append(f"    A_{a.id} -.->|counters| A_{target}")
        return "\n".join(lines)
