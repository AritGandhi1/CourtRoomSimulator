"""Module 4 NLU: turn plain-text witness statements into structured case data (fixes A3).

For each sentence the extractor finds people, times, relative dates, hedges ("I think",
"fairly sure"), hearsay cues ("someone told me") and the fact the sentence speaks to,
with its direction (supports, or contradicts through a mutually exclusive rival).
The result is a draft `Evidence` entry, so a case can be built from text instead of
hand-written tables.

Rule-based by default (standard library only). With a local LLM (Ollama) it can ask
the model for the same JSON and keeps the answer only if it passes validation.
"""

import json
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from src.simulator.dispute_schema import Evidence, FictionalDispute, Witness

NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
                "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}

# Hedge phrase -> opportunity-to-observe score (lower = less certain perception)
HEDGES = [
    (r"\bnever saw (?:his|her|their) face\b|\bcouldn'?t see\b|\bcould not see\b", 0.3),
    (r"\bmaybe\b|\bmight have\b|\bnot sure\b", 0.4),
    (r"\bi think\b|\bi believe\b", 0.5),
    (r"\bfairly sure\b|\bpretty sure\b|\bprobably\b", 0.7),
]
HEARSAY = r"\bsomeone told me\b|\bi heard (?:that|from)\b|\brumou?r\b|\bapparently\b|\bthey say\b"
RECORD_CUES = r"\blogs? shows?\b|\brecord(?:s|ing)? shows?\b|\bthe log\b|\bscreenshot\b|\bcctv\b"

# Phrases in which a witness admits they cannot vouch for what they said
INABILITY = r"\bcan'?t (?:actually )?say\b|\bcannot say\b|\bdon'?t know\b|\bnever saw\b|\bnot sure\b|\bfell asleep\b"
# Elements of a legal rule that are not facts in the case (mental state, authorisation)
RULE_CONDITIONS = {
    "lack of permission": r"without (?:the )?(?:written )?(?:permission|approval|consent)",
    "dishonest or fraudulent intent": r"dishonestly|fraudulently|intent to cause wrongful",
    "breach of contract": r"breach(?:es)? (?:of )?(?:the )?(?:employment )?contract|in breach of",
    "certificate required": r"certificate",
}


@dataclass
class Claim:
    sentence: str
    fact_id: Optional[str]
    direction: Optional[str]  # "supports" / "contradicts"
    score: float
    persons: List[str] = field(default_factory=list)
    times: List[str] = field(default_factory=list)
    days_ago: Optional[int] = None
    opportunity: float = 1.0
    first_hand: bool = True
    refers_to_record: bool = False


def _sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def extract_times(sentence: str, night: bool = True) -> List[str]:
    out = []
    for h, m in re.findall(r"\b(\d{1,2})[:.](\d{2})\b", sentence):
        out.append(f"{int(h):02d}:{m}")
    for word in re.findall(r"\bhalf (\w+)\b", sentence.lower()):  # British "half eleven" = 11:30
        if word in NUMBER_WORDS:
            h = NUMBER_WORDS[word] + (12 if night and NUMBER_WORDS[word] < 12 else 0)
            out.append(f"{h % 24:02d}:30")
    for word, ampm in re.findall(r"\b(\d{1,2}|\w+) ?(am|pm|o'clock)\b", sentence.lower()):
        h = NUMBER_WORDS.get(word) or (int(word) if word.isdigit() else None)
        if h is not None:
            h = h + 12 if (ampm == "pm" or (ampm == "o'clock" and night)) and h < 12 else h
            out.append(f"{h:02d}:00")
    for word in re.findall(r"\b(?:around|about|at) (\w+)\b(?! (?:days|weeks|months|metres|minutes))", sentence.lower()):
        if word in NUMBER_WORDS and not any(t.endswith(":30") for t in out):
            h = NUMBER_WORDS[word] + (12 if night and NUMBER_WORDS[word] < 12 else 0)
            out.append(f"{h % 24:02d}:00")
    return list(dict.fromkeys(out))


def extract_days_ago(sentence: str) -> Optional[int]:
    m = re.search(r"\b(\w+) (day|week|month|year)s? ago\b", sentence.lower())
    if not m:
        return None
    n = NUMBER_WORDS.get(m.group(1)) or (int(m.group(1)) if m.group(1).isdigit() else 1)
    return n * {"day": 1, "week": 7, "month": 30, "year": 365}[m.group(2)]


CUE_STOP = {"from", "with", "that", "this", "into", "were", "have", "been", "which", "their", "there", "then",
            "than", "when", "what", "while", "also", "over", "about", "used"}


# "outside the office", "never deleted", "without permission": the word after a negation is something the
# fact rules out, so it must not become a cue for the fact
NEGATED_WORD = (r"\b(?:not|never|no|without|outside|away from|except|didn'?t|wasn'?t|isn'?t)"
                r"(?: (?:in|at|from|the|his|her|their|any|a|an))* ([a-z_]+)")


def _fact_cues(description: str, names: List[str], extra: Optional[List[str]] = None) -> List[str]:
    """A fact's cue words: the meaningful words of its description, plus the case's own phrases."""
    low = description.lower()
    skip = {n.lower() for n in names} | CUE_STOP | set(re.findall(NEGATED_WORD, low))
    cues = [w for w in re.findall(r"[a-z_]+", low) if len(w) > 3 and w not in skip]
    for c in extra or []:
        c = c.strip().lower()
        if c and c not in cues:
            cues.append(c)
    return cues


def _clean_cues(value, names: List[str]) -> List[str]:
    """Keep only short plain phrases from an LLM answer: 1-4 words, letters only, no names."""
    if isinstance(value, str):  # some models answer "a, b, c" instead of a list
        value = value.split(",")
    if not isinstance(value, list):
        return []
    skip = {n.lower() for n in names}
    out = []
    for c in value:
        if not isinstance(c, str):
            continue
        c = re.sub(r"\s+", " ", c.strip().lower())
        if (re.fullmatch(r"[a-z][a-z' -]*", c) and 1 <= len(c.split()) <= 4 and len(c) <= 40
                and c not in skip and c not in out):
            out.append(c)
    return out[:8]


def ensure_cues(dispute: FictionalDispute, llm=None) -> Dict[str, List[str]]:
    """Give facts without author-written cues a few phrases from the LLM, once per case.

    One call covers every such fact. The phrases are stored on the fact (so every later reader of the
    case uses them) and returned, so the report can show which ones the LLM wrote. Without an LLM,
    or when the answer is unusable, those facts keep matching on their description words only."""
    todo = [f for f in dispute.facts if not f.cues and not getattr(f, "cues_asked", False)]
    if not llm or not todo:
        return {}
    for f in todo:
        f.cues_asked = True  # ask once, even if the answer is rejected
    names = sorted({w.name.split(" (")[0] for w in dispute.witnesses} | set(dispute.parties.values()))
    system = ("You help a court simulator recognise which fact a witness is talking about. For each fact, "
              "give 5 to 8 short phrases (1 to 4 words, lower case) that a witness might say instead of the "
              "fact's own words. No names of people. Answer with JSON only: {\"cues\": {\"fact id\": [\"phrase\", ...]}}")
    user = json.dumps({"background": dispute.background_facts,
                       "facts": {f.id: f.description for f in todo}}, ensure_ascii=False)
    llm.purpose = "NLU cue phrases for facts without cues"
    out = llm.chat_json(system, user)
    answer = out.get("cues") if isinstance(out, dict) else None
    if not isinstance(answer, dict):
        getattr(llm, "mark", lambda v: None)("rejected: not valid JSON")
        return {}
    written = {}
    for f in todo:
        cues = _clean_cues(answer.get(f.id), names)
        if cues:
            f.cues, f.cues_by_llm = cues, True
            written[f.id] = cues
    getattr(llm, "mark", lambda v: None)(f"cues kept for {len(written)} of {len(todo)} facts")
    return written


class StatementExtractor:
    def __init__(self, dispute: FictionalDispute, llm=None):
        self.dispute = dispute
        self.llm = llm
        self.persons = sorted({w.name.split(" (")[0] for w in dispute.witnesses} | set(dispute.parties.values()))
        self.accused = dispute.parties.get("Defendant")
        if llm:
            ensure_cues(dispute, llm)
        # Names are not cues: "Ravi" appears in every fact, so it says nothing about which one
        self.fact_cues = {f.id: _fact_cues(f.description, self.persons, f.cues) for f in dispute.facts}
        self.rivals = {}
        for f in dispute.facts:
            if f.exclusive_group:
                self.rivals[f.id] = [g.id for g in dispute.facts if g.exclusive_group == f.exclusive_group and g.id != f.id]
        self.llm_used = 0
        self.llm_rejected = 0

    def _match_fact(self, sentence: str):
        s = sentence.lower()
        scores = {}
        for f_id, cues in self.fact_cues.items():
            # A cue also matches its simple inflections ("download" matches "downloads", "downloaded")
            scores[f_id] = sum(1.0 if " " in c else 0.5 for c in cues
                               if re.search(r"\b" + re.escape(c) + r"(?:s|es|ed|ing)?\b", s))
        best = max(scores, key=scores.get)
        if scores[best] == 0:
            return None, None, 0.0
        # A negation inside a cue phrase ("never went out" = at home) is part of the cue, not a denial
        rest = s
        for c in self.fact_cues[best]:
            if " " in c:
                rest = re.sub(r"\b" + re.escape(c) + r"\b", " ", rest)
        negated = re.search(r"\b(not|never|wasn'?t|didn'?t)\b", rest)
        direction = "contradicts" if negated else "supports"
        return best, direction, scores[best]

    def extract_sentence(self, sentence: str) -> Claim:
        fact_id, direction, score = self._match_fact(sentence)
        low = sentence.lower()
        opportunity = 1.0
        for pattern, value in HEDGES:
            if re.search(pattern, low):
                opportunity = min(opportunity, value)
        return Claim(
            sentence=sentence, fact_id=fact_id, direction=direction, score=score,
            persons=[p for p in self.persons if re.search(r"\b" + re.escape(p) + r"\b", sentence)],
            times=extract_times(sentence), days_ago=extract_days_ago(sentence), opportunity=opportunity,
            first_hand=not re.search(HEARSAY, low), refers_to_record=bool(re.search(RECORD_CUES, low)),
        )

    def extract(self, witness: Witness) -> List[Claim]:
        claims = [self.extract_sentence(s) for s in _sentences(witness.statement)]
        # Simple coreference: "I think it was Ravi" continues the previous sentence's event
        for prev, cur in zip(claims, claims[1:]):
            if cur.fact_id is None and prev.fact_id and not cur.refers_to_record and re.search(r"\b(it|he|that)\b", cur.sentence.lower()):
                cur.fact_id, cur.direction, cur.score = prev.fact_id, prev.direction, 0.1
        if self.llm:
            claims = self._llm_refine(witness, claims)
        return claims

    def _llm_refine(self, witness: Witness, claims: List[Claim]) -> List[Claim]:
        """Ask the LLM to label each sentence; keep a label only if it names a real fact."""
        facts = {f.id: f.description for f in self.dispute.facts}
        system = ("You extract structured facts from witness statements for a court simulator. "
                  "Answer with JSON only: {\"items\": [{\"index\": int, \"fact_id\": str or null, "
                  "\"direction\": \"supports\" or \"contradicts\", \"hedged\": bool, \"hearsay\": bool}]}. "
                  "Use only the fact ids given.")
        user = json.dumps({"facts": facts, "sentences": [c.sentence for c in claims]})
        self.llm_used += 1
        self.llm.purpose = f"NLU sentence labels: {witness.id}"
        out = self.llm.chat_json(system, user)
        try:
            for item in out["items"]:
                c = claims[int(item["index"])]
                if item.get("fact_id") in facts and item.get("direction") in ("supports", "contradicts"):
                    c.fact_id, c.direction = item["fact_id"], item["direction"]
                if item.get("hearsay") is True:
                    c.first_hand = False
        except (TypeError, KeyError, ValueError, IndexError, AttributeError):
            self.llm_rejected += 1
        return claims

    def draft_testimony(self, witness: Witness, case_day_offset: int = 30, hint: Optional[str] = None) -> Optional[Evidence]:
        """Build the witness's testimony evidence from the strongest first-person claim.
        `hint` (e.g. an evidence description) picks the sentence it is about when a witness gives
        several pieces of testimony."""
        every = [c for c in self.extract(witness) if c.fact_id]
        claims = [c for c in every if not c.refers_to_record]
        if hint:
            words = set(re.findall(r"[a-z]{4,}", hint.lower()))
            claims = every
        if not claims:
            return None
        if hint:
            main = max(claims, key=lambda c: (len(words & set(re.findall(r"[a-z]{4,}", c.sentence.lower()))), c.score))
            claims = [c for c in claims if c.fact_id == main.fact_id]
        else:
            main = max(claims, key=lambda c: c.score)
        fact_id, direction = main.fact_id, main.direction
        supports, contradicts = (fact_id, None) if direction == "supports" else (None, fact_id)
        if supports and supports in self.rivals and len(self.rivals[supports]) == 1:
            contradicts = self.rivals[supports][0]
        times = [t for c in claims for t in c.times]
        return Evidence(
            id=f"nlu_{witness.id}", type="Testimony", description=main.sentence, is_admissible=True,
            authenticity_score=1.0, supports_fact=supports or "", contradicts_fact=contradicts,
            source_witness_id=witness.id, time_elapsed_days=main.days_ago or case_day_offset,
            opportunity_to_observe_score=min(c.opportunity for c in claims),
            first_hand=all(c.first_hand for c in claims), event_time=times[0] if times else None,
            subject=self.accused if self.accused in main.persons else None,
        )


def compare_with_case(dispute: FictionalDispute, extractor: StatementExtractor) -> List[Dict]:
    """Check NLU drafts against the hand-coded testimony in the case file."""
    rows = []
    for ev in dispute.evidence:
        if ev.type != "Testimony" or not ev.source_witness_id:
            continue
        witness = dispute.witness_by_id(ev.source_witness_id)
        draft = extractor.draft_testimony(witness, hint=ev.description)
        if draft is None:
            rows.append({"evidence": ev.id, "ok": False, "note": "nothing extracted"})
            continue
        rival_only = (draft.supports_fact == ev.supports_fact and ev.contradicts_fact is None
                      and draft.contradicts_fact in extractor.rivals.get(ev.supports_fact, []))
        checks = {
            "fact": draft.supports_fact == ev.supports_fact,
            # Contradicting the only rival outcome is the same statement in the Bayesian model
            "contradicts": draft.contradicts_fact == ev.contradicts_fact or rival_only,
            "first_hand": draft.first_hand == ev.first_hand,
            "opportunity": abs(draft.opportunity_to_observe_score - ev.opportunity_to_observe_score) <= 0.21,
        }
        # Only check the age when the sentence used says when it happened ("two months ago")
        if extractor.extract_sentence(draft.description).days_ago:
            checks["days"] = draft.time_elapsed_days == ev.time_elapsed_days
        rows.append({"evidence": ev.id, "ok": all(checks.values()), "checks": checks,
                     "extracted": {"supports": draft.supports_fact, "contradicts": draft.contradicts_fact,
                                   "opportunity": draft.opportunity_to_observe_score, "first_hand": draft.first_hand,
                                   "days": draft.time_elapsed_days, "time": draft.event_time}})
    return rows


class EvidenceLinker:
    """Decide which fact each evidence item supports or contradicts.

    With a local LLM, the model is asked for every item (records and documents as well as testimony).
    Its answer is kept only if it names facts from the case's own list; otherwise, and when no LLM
    is running, the keyword rules above are used. The case author's fact list is never changed.
    """

    def __init__(self, dispute: FictionalDispute, llm=None, trust_llm: bool = False):
        self.dispute = dispute
        self.llm = llm
        self.trust_llm = trust_llm
        if llm:
            ensure_cues(dispute, llm)  # before the rules are built, so they use the LLM's phrases too
        self.rules = StatementExtractor(dispute)
        self.facts = {f.id: f.description for f in dispute.facts}
        self.groups = {f.id: f.exclusive_group for f in dispute.facts if f.exclusive_group}
        self.llm_rejected = 0

    def _complete(self, supports: Optional[str], contradicts: Optional[str]):
        """Supporting one of exactly two rival facts means contradicting the other (as Module 3 assumes)."""
        rivals = self.rules.rivals
        if supports and not contradicts and len(rivals.get(supports, [])) == 1:
            contradicts = rivals[supports][0]
        if contradicts and not supports and len(rivals.get(contradicts, [])) == 1:
            supports = rivals[contradicts][0]
        return supports, contradicts

    def _ask_llm(self, ev: Evidence) -> Optional[Tuple[Optional[str], Optional[str]]]:
        text = ev.description
        if ev.type == "Testimony" and ev.source_witness_id:
            text += " | Witness statement: " + self.dispute.witness_by_id(ev.source_witness_id).statement
        system = ("You link court evidence to the facts in issue. Choose only from the fact ids given. "
                  "An item supports a fact if it makes the fact more likely and contradicts it if it makes it "
                  "less likely. Use null when the item says nothing about any fact. Answer with JSON only: "
                  "{\"supports\": fact id or null, \"contradicts\": fact id or null}")
        user = json.dumps({"facts": self.facts, "mutually_exclusive": self.groups,
                           "evidence_type": ev.type, "evidence": text})
        self.llm.purpose = f"evidence link: {ev.id}"
        out = self.llm.chat_json(system, user)
        if not isinstance(out, dict):
            self.llm_rejected += 1
            getattr(self.llm, "mark", lambda v: None)("rejected: not valid JSON")
            return None
        sup, con = out.get("supports"), out.get("contradicts")
        # Some models answer with a list (["f_x"]); keep a single id, otherwise treat it as invalid
        sup, con = [(x[0] if len(x) == 1 else "") if isinstance(x, list) else x for x in (sup, con)]
        sup, con = [x if x is None or isinstance(x, str) else "" for x in (sup, con)]
        valid = all(x is None or x in self.facts for x in (sup, con)) and (sup or con) and sup != con
        if not valid:
            self.llm_rejected += 1
            getattr(self.llm, "mark", lambda v: None)("rejected: names a fact not in the case, or no fact")
            return None
        getattr(self.llm, "mark", lambda v: None)(f"valid answer: supports {sup}, contradicts {con} (then compared with the rules)")
        return sup, con

    def _ask_rules(self, ev: Evidence) -> Optional[Tuple[Optional[str], Optional[str]]]:
        if ev.type == "Testimony" and ev.source_witness_id:
            draft = self.rules.draft_testimony(self.dispute.witness_by_id(ev.source_witness_id))
            if draft and draft.supports_fact:
                return draft.supports_fact, draft.contradicts_fact
        fact_id, direction, _ = self.rules._match_fact(ev.description)
        if not fact_id:
            return None
        return (fact_id, None) if direction == "supports" else (None, fact_id)

    def propose(self) -> List[Dict]:
        """One row per evidence item: what the case file says, what was proposed, and by whom.

        A link is changed only when two independent readings agree: the LLM's and the rule-based
        NLU's. Otherwise the case author's link stands, and any reading that differs is flagged for a
        human to check (unless `trust_llm` is set). On the NovaTech run, llama3.2 linked the CCTV to
        "used from home"; on a new case without cue phrases, the rules misread several items.
        Neither may silently change the beliefs."""
        rows = []
        for ev in self.dispute.evidence:
            raw = self._ask_llm(ev) if self.llm else None
            llm = self._complete(*raw) if raw else None
            rules = self._ask_rules(ev)
            rules = self._complete(*rules) if rules else None
            flag = ""
            case = self._complete(ev.supports_fact or None, ev.contradicts_fact)
            if llm and rules and llm == rules:
                proposed, source = llm, "llm+rules"  # two independent readings agree
            elif llm and self.trust_llm:
                proposed, source = llm, "llm (trusted)"
            else:
                proposed, source = case, "case file"
                said = []
                if llm and llm != case:
                    said.append(f"LLM said {llm[0] or '-'} / {llm[1] or '-'}")
                if rules and rules != case:
                    said.append(f"rules said {rules[0] or '-'} / {rules[1] or '-'}")
                if said:
                    flag = "; ".join(said) + "; case file kept, check by hand"
                elif llm or rules:
                    source = "case file (" + ("LLM and rules agree" if llm and rules else "LLM agrees" if llm else "rules agree") + ")"
            rows.append({"evidence": ev.id, "case": case, "proposed": proposed, "source": source,
                         "agree": (llm or rules) == case if (llm or rules) else False, "flag": flag})
        return rows

    @staticmethod
    def apply(dispute: FictionalDispute, rows: List[Dict]):
        """Use the proposed links; items with no proposal keep the case file's links."""
        for r in rows:
            if r["proposed"]:
                ev = dispute.evidence_by_id(r["evidence"])
                ev.supports_fact, ev.contradicts_fact = r["proposed"][0] or "", r["proposed"][1]


def apply_statement_nlu(dispute: FictionalDispute, llm=None):
    """--from-text: replace each testimony's fact links, hedge score and hearsay flag with what NLU
    extracts from the witness's statement."""
    x = StatementExtractor(dispute, llm)
    for ev in dispute.evidence:
        if ev.type != "Testimony" or not ev.source_witness_id:
            continue
        draft = x.draft_testimony(dispute.witness_by_id(ev.source_witness_id), ev.time_elapsed_days, hint=ev.description)
        if draft:
            ev.supports_fact, ev.contradicts_fact = draft.supports_fact, draft.contradicts_fact
            ev.opportunity_to_observe_score, ev.first_hand = draft.opportunity_to_observe_score, draft.first_hand


def extract_counterarguments(dispute: FictionalDispute, extractor: Optional[StatementExtractor] = None) -> List[Dict]:
    """Counterarguments found in testimony text (brief, Module 4).

    Two kinds:
    - *contradiction*: a sentence pushes a fact towards an outcome that another argument does not need
      (Karan: "Ravi was at home" attacks p1, which needs Ravi in the office);
    - *retraction*: a witness admits they cannot vouch for their own account ("I fell asleep",
      "I never saw his face"), which attacks every argument relying on that witness's evidence.
    Statements and concession texts are both read.
    """
    x = extractor or StatementExtractor(dispute)
    needs = {}
    for a in dispute.arguments:
        req = {}
        for f in dispute.argument_facts(a, admissible_only=False):
            fact = dispute.fact_by_id(f)
            req[fact.exclusive_group or f] = f
        needs[a.id] = req
    out = []
    for w in dispute.witnesses:
        texts = [(s, "statement") for s in _sentences(w.statement)] + [(c.text, "concession") for c in w.concessions]
        relied_on = [a.id for a in dispute.arguments
                     if any(dispute.evidence_by_id(e).source_witness_id == w.id for e in a.supported_by_evidence_ids)]
        for text, origin in texts:
            c = x.extract_sentence(text)
            if re.search(INABILITY, text.lower()):
                if relied_on:
                    out.append({"witness": w.id, "text": text, "origin": origin, "kind": "retraction",
                                "fact": c.fact_id, "attacks": relied_on})
                continue
            if not c.fact_id or c.refers_to_record:
                continue
            fact = dispute.fact_by_id(c.fact_id)
            var = fact.exclusive_group or fact.id
            rivals = x.rivals.get(c.fact_id, [])
            pushed = c.fact_id if c.direction == "supports" else (rivals[0] if len(rivals) == 1 else "not:" + c.fact_id)
            attacks = [a for a, req in needs.items() if var in req and req[var] != pushed]
            if attacks:
                out.append({"witness": w.id, "text": text, "origin": origin, "kind": "contradiction",
                            "fact": pushed, "attacks": attacks})
    return out


def extract_rule_elements(text: str, dispute: FictionalDispute, extractor: Optional[StatementExtractor] = None) -> Dict:
    """Read a legal text (statute, policy clause, precedent) and list what it requires:
    facts of the case it speaks to, plus conditions the case model does not represent as facts."""
    x = extractor or StatementExtractor(dispute)
    facts = []
    for clause in re.split(r"[.;:]|,|\bor\b|\band\b", text):
        f, direction, score = x._match_fact(clause)
        if f and f not in facts:
            facts.append(f)
    conditions = [name for name, pat in RULE_CONDITIONS.items() if re.search(pat, text.lower())]
    return {"facts": facts, "conditions": conditions}

