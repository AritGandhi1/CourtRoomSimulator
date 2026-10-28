# Legal Evidence and Judicial-Reasoning Simulator

**Course project report: Group 1 (Legal)**

*Team members: [add names and roll numbers]*  ·  *Course: [add course name and code]*  ·  *Date: [add date]*

---

## Abstract

We present a simulator that reasons about fictional legal disputes the way a court does: it decides
which evidence may be heard, retrieves the applicable law, chooses arguments for both sides, plans
investigations and hearing moves, estimates the probability of each disputed fact, learns what to
investigate next, extracts structured evidence from witness statements, and stages a hearing between
AI agents that ends in a cited recommendation.

The system combines five families of AI techniques: constraint satisfaction and adversarial search;
classical planning with re-planning; Bayesian reasoning; reinforcement learning with rule-based NLU;
and LLM-based multi-agent dialogue. A retrieval layer over Indian statutes and Supreme Court
judgments supplies the law.

A design principle runs through all of it. The classical modules make every decision, and the
language model only phrases them, under checks that reject invented evidence, numbers or times.

On a data-leak case built to contain conflicting witnesses, persuasive-but-inadmissible evidence and
digital records contradicting eyewitnesses, the simulator excludes four improper items. It finds
access from the employee's account likely (74.5%), but leaves physical presence (55.0%) and the leak
itself, the final claim (63.5%), unresolved, and recommends that the claim is not established under a heightened
standard for a serious allegation (70%). Under the plain civil balance of probabilities (50%), the
same beliefs would establish it; the report discusses this choice.

## 1. Introduction

Legal decisions turn on three kinds of uncertainty:

- **Admissibility:** may the court consider this item at all?
- **Factual uncertainty:** did it happen?
- **Legal uncertainty:** does the rule apply?

Human judges handle these separately. A persuasive item that the court must ignore is not weak
evidence; it is no evidence. A simulator that blends these questions produces confident but
unjustified conclusions.

The brief asked for a simulator that, for a fictional dispute, organises the evidence, finds the
relevant law, builds the best arguments for both sides, runs a hearing, and makes a recommendation
traceable to evidence and citations. It is organised in five modules:

| Module | Requirement |
|---|---|
| 1 | Graphs of evidence and arguments; search over them; minimax for the two sides; admissibility as a CSP; persuasive vs admissible evidence |
| 2 | Investigation and hearing as planning, with re-planning when circumstances change |
| 3 | Bayesian reliability of witnesses and documents; updating with new evidence; factual vs legal uncertainty |
| 4 | An RL agent that learns what to investigate; NLU from testimony |
| 5 | A multi-agent hearing (lawyers, witnesses, investigator, judge) grounded in evidence and citations |

## 2. Legal knowledge base

**Corpus.** Supreme Court of India judgments from 2000 to 2025 were downloaded from the public AWS
Open Data bucket and converted to paragraph-level JSON. Using keyword rules, they were classified
into the constitutional, corporate and taxation domains. Bare acts were split into one document per
section. Everything was embedded with *all-MiniLM-L6-v2* into a ChromaDB collection: 12,619 statute
chunks and 93,305 case chunks, 105,924 vectors in total.

**Gap and fix.** The corpus contained no cyber or evidence law, so the brief's own example (a data
leak) had nothing to retrieve. We added fifteen authorities as a supplementary file, and added them
to the build and download scripts:

- IT Act 2000 ss.43, 43A, 66, 66C, 72A
- Bharatiya Sakshya Adhiniyam (BSA) 2023 ss.3, 55, 61, 63, 104, 132, 158
- *Anvar P.V. v. P.K. Basheer* (2014)
- *Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal* (2020)

**Retrieval.** Arguments query ChromaDB when it is available. A TF-IDF retriever over the
supplementary file is always available, so the simulator runs on any machine.

## 3. System design

```mermaid
flowchart LR
    C[Case JSON] --> N[NLU]
    C --> CSP[Admissibility CSP]
    KB[(Knowledge base)] --> R[Retrieval]
    CSP --> M[Minimax + graph search]
    CSP --> B[Bayesian network]
    R --> B
    B --> P[Planner + re-planning]
    B --> RL[RL investigator]
    M & P & B & RL & R --> H[Multi-agent hearing]
    LLM[Local LLM + grounding] --> H
    H --> V[Recommendation + transcript]
```

A run follows an 11-step pipeline:

1. input
2. structure
3. evidence-to-fact linking (LLM or rules, restricted to the given facts)
4. admissibility
5. law
6. burden of proof
7. each lawyer's plan
8. hearing, with minimax, objections, cross-examination, a Bayesian update after every event, and re-planning
9. investigation
10. fact decisions
11. judgment, or adjournment followed by a later hearing

All modules share one data model (facts, witnesses, evidence, arguments and authorities) and one
case file. A single runner executes the pipeline and writes the results and the hearing transcript.
The simulator itself uses only the Python standard library. A free local LLM (Ollama) and the
ChromaDB corpus are optional; each falls back automatically (to templates and to the supplementary
file respectively).

## 4. Methods

### 4.1 Module 1: search and constraint satisfaction

**Admissibility CSP.** Each item is a variable with domain {admit, exclude} under eight unary constraints and one binary constraint:

1. relevance (BSA s.3)
2. a traceable source
3. authenticity ≥ 0.4
4. a certificate for electronic records (BSA s.63; *Anvar*)
5. first-hand oral evidence (BSA s.55)
6. witness competence (reliability ≥ 0.3)
7. no privileged communications (BSA s.132)
8. procedural regularity (lawfully obtained, disclosed in time)
9. *binary*: an oral account of a document's contents is admissible only if the document is (BSA s.54). Its check recurses into the linked item, which propagates exclusions the way arc consistency does

All violated constraints are reported. Witness bias is deliberately not a constraint: Indian law
lets an interested witness testify and leaves credibility to be weighed, which Module 3 does.

**Persuasive vs admissible.** Crossing admissibility with persuasiveness (≥ 0.7) gives four
categories: golden (admissible and persuasive), weak, tragic (persuasive but excluded) and junk.

**Graph search.** The case is a typed graph (witness –provides→ evidence –supports/contradicts→ fact
←needs– argument –cites→ authority).
- Breadth-first search explains how any two nodes connect, and collects the evidence bearing on a fact, including evidence for its rival outcome.
- A timeline search flags pairs of items that place the same person in two locations less than 30 minutes apart.

**Adversarial search.**
- Counter-arguments are detected automatically: A counters B when A's admissible evidence pushes a fact B needs towards another outcome.
- Minimax with alpha-beta pruning scores a courtroom state as the plaintiff's argument strengths minus the defence's, doubling a defence argument that answers a played plaintiff argument. In the hearing, an argument's strength is P(its facts) × legal certainty (belief scoring); a persuasion-based score is reported for comparison.
- Ties are broken by legal certainty, so the result is deterministic.

### 4.2 Module 2: planning

The investigation and the hearing are a STRIPS-style planning problem.

**Actions.** `InterviewWitness`, `ObtainRecord`, `VerifyEvidence`, `VerifyTimestamp`,
`PresentExhibit`, `RaiseObjection`, `CrossExamine`, `RequestClarification`, `CheckPrecedent`,
`MakeArgument`/`Counterargument` and `EstablishFact`. Each has preconditions and effects; for
example, digital exhibits need a timestamp check before they are presented.

**Goals.** Establish a fact, prevent proof of a fact (the defence's goal), or argue a point.

**Link to Module 3.** `EstablishFact` succeeds only when the court's Bayesian belief reaches the
proof threshold (0.7). The belief is computed over the whole record: our exhibits plus everything the
other side tenders, minus items excluded by our objections, and adjusted for any cross-examination.
A fact is therefore never "proven" by one exhibit while contradicting evidence is ignored.

**Search and re-planning.** Breadth-first search over the relevant actions finds the shortest plan;
if none exists, it reports the best belief reachable. During execution, events (a witness changes
their account; an exhibit is ruled inadmissible) trigger re-planning from the current state. If the
goal has become unreachable, the planner falls back to the next goal.

### 4.3 Module 3: reasoning under uncertainty

**Reliability of an item**

> r = authenticity × (1 − bias)\* × opportunity × e^(−0.005·days) × 0.5\*\* × consistency\*

\* testimony only  ·  \*\* if impeached

**Consistency.** Testimony gains 10% for each independent corroborating item (at most 3). It loses
20% for each contradicting item (at most 2), unless a non-testimonial record independently backs it.

**Update.** Each item updates its variable with likelihood ratio LR = (0.5 + 0.3r)/(0.5 − 0.3r),
so an unreliable item (r → 0) has no effect. Mutually exclusive facts (in the office / used
remotely) form one categorical variable, so their probabilities add up to 1. Only admissible evidence
counts. Items can be introduced one at a time, so the hearing shows how each item moves each belief.

**Legal uncertainty** is measured separately: a noisy-OR over the retrieved authorities, weighted by
retrieval relevance and authority type, with the best authority counted fully and the rest at half
weight.

**Final claim and dependent facts.** The case names one final claim, `f_leak`; the verdict turns
on it alone (≥ 70%). A fact may depend on lower facts, each with a factor applied if the lower fact is
true or false (leak: access 2.5 / 0.2; presence 1.8 / 0.8). Its belief is computed with **Jeffrey's
rule**: P(claim) = Σ over the true/false states of the lower facts of P(state) × P(claim | its own
evidence, state). A change in any lower fact therefore flows up to the claim.

**Argument confidence** = P(all its facts) × legal certainty.

### 4.4 Module 4: reinforcement learning and NLU

**Environment.** An investigator chooses among: interview a witness, inspect an item, investigate a
contradiction (re-question witnesses whose accounts conflict), examine a legal issue, or conclude.

**Rewards**

| Event | Reward |
|---|---|
| Every action | −1 step cost, plus the action's own cost |
| Redundant or out-of-order action | penalty |
| Inspecting inadmissible evidence | −10 and no belief gain |
| Change in belief about the target | +100 × Δ objective |
| Concluding | 50 × (P − 0.5)/0.5 (smooth, no threshold cliff) |
| First discovery of a contradiction on the target | +5 |
| Inspecting an item irrelevant to the target | −1 |
| A needed fact of a relevant argument gets its first support (progress towards a complete argument) | +3 per fact |

The agent is judged on the record the court will actually see, which includes the other side's
evidence, so it cannot improve its score by not looking. It is trained with tabular Q-learning
(ε-greedy, 3,000 episodes, exploration limited to valid actions).

**NLU.** A rule-based extractor reads each witness statement and finds:
- names and times ("half eleven" → 23:30), and relative dates ("two months ago" → 60 days),
- hedges, mapped to an opportunity-to-observe score ("I think" → 0.5, "never saw his face" → 0.3),
- hearsay cues ("someone told me"),
- the fact a sentence speaks to, with its direction (support, or contradiction through the rival outcome).

It produces draft testimony entries; an LLM can refine the labels, but only valid fact ids are kept.
The NLU also extracts **counterarguments** from testimony: a sentence that pushes a fact another
argument needs the other way (*contradiction*), or a witness admitting they cannot vouch for their
account (*retraction*). It also reads **legal texts** (the fictional policy clauses and statutes)
to list the facts and conditions each rule requires.

### 4.5 Module 5: multi-agent hearing

**Agents.** Plaintiff counsel, defence counsel, one agent per witness, a court investigator and the
judge.

**Phases.** Opening, plaintiff case, defence case, investigation, arguments, closing and judgment (plus an adjourned session when needed).

**How decisions are made.**
- Counsel open with the minimax line. A second minimax over **evidence** (each side may lead two exhibits) sets which witnesses are called first.
- Opposing counsel object when the CSP finds grounds, citing the retrieved rule, and the judge rules the same way.
- Cross-examination follows the planner's grounds. Witnesses answer only from their hidden knowledge and make their recorded concessions, which trigger belief updates and re-planning.
- After cross-examination, the calling side **re-examines** (clarification only, no new matter).
- The investigator reports timeline conflicts and what an RL agent would investigate next.
- **Arguments phase:** minimax on the live beliefs orders the arguments; a counter-argument answers the argument it attacks, pointing to its weakest fact and an authority that favours its side; the attacked side then **rebuts**.
- The judge states every belief and the excluded items, names **each side's strongest argument and its major weakness**, states the standard of proof, and recommends a verdict.

**Grounding.** Each agent writes a draft from the modules' results. A local LLM may rephrase it, but
the output is rejected (falling back to the draft) if it:
- cites an unknown id,
- has a witness state a time outside their knowledge, or
- quotes a number the models did not compute.

## 5. Case study: the NovaTech client-list leak

Brightline Pvt Ltd alleges that its employee Ravi leaked a client list to a competitor at about 23:40
on 12 March. Ravi says he was at home.

| Category | Items |
|---|---|
| **Evidence** | Server log (download by Ravi's account); VPN log (Ravi's account connected from his home IP); entrance CCTV (hooded figure); guard's identification (poor light, 30 m); colleague's report of a threat (biased rival); unverified email screenshot; the colleague's oral account of that email; anonymous tip; company lawyer's memo; flatmate's alibi (biased) |
| **Fictional law** | Brightline Information Security Policy clauses 7(a) and 7(b); five fictional High Court of Veridia precedents, two favouring each side and one neutral |
| **Arguments** | p1: downloaded in person · p2: emailed it · p3: had motive · d1: account used remotely by someone else |

## 6. Results

### 6.1 Admissibility and categories

| Item | Ruling | Category |
|---|---|---|
| Server log, VPN log | Admitted | Golden |
| Guard's identification, colleague's testimony | Admitted | Golden |
| CCTV, alibi | Admitted | Weak |
| Email screenshot | Excluded: authenticity, no s.63 certificate | Tragic |
| Colleague's oral account of the email | Excluded: binary constraint, contents of an excluded document (s.54 BSA) | Tragic |
| Anonymous tip | Excluded: hearsay, incompetent source | Tragic |
| Lawyer's memo | Excluded: privilege (s.132 BSA) | Junk |

### 6.2 Law retrieved

| Argument | Authorities retrieved | Legal certainty |
|---|---|---|
| p1 | IT Act s.43; Policy cl.7(a); SC *Arjun Panditrao Khotkar* (2020); *Apex Data v. Mehra* (against) | 68.6% |
| p2 | IT Act s.72A; Policy cl.7(b); SC *Tata Consultancy Services v. Cyrus Investments* (2021) | 80.3% |
| p3 | IT Act s.66; SC *R.N. Popli v. CBI* (2003); *Orion v. Kapoor* (against) | 68.3% |
| d1 | IT Act s.66C; *Northstar v. Bhatia* (against); SC *Taj Mahal Hotel v. United India Insurance* (2019) | 58.5% |

Supreme Court paragraphs are retrieved from the team's ChromaDB (105,924 chunks). The corpus covers
constitutional, corporate and tax cases, so for a data-leak dispute the hits are only loosely related.
This is the corpus gap (C2) that the supplementary IT Act/BSA file and the fictional authorities fill.

A fictional precedent favouring the other side lowers certainty: *Orion* (motive alone cannot prove
disclosure) takes p3 down, and *Northstar* (a bare suggestion of third-party use is not enough)
takes d1 down.

### 6.3 Beliefs before the hearing (admissible evidence only)

| Fact | Belief | With excluded evidence (for comparison) |
|---|---|---|
| Account downloaded the file | 74.5% | 74.5% |
| Ravi physically in the office | 52.3% | 52.3% |
| Account used remotely | 47.7% | 47.7% |
| Ravi sent the list to NovaTech | 56.7% | **94.3%** |

The comparison column shows why admissibility must come before belief. The excluded items would have
lifted the leak from a near coin-flip to apparent near-certainty.

### 6.4 Adversarial search and graph search

- p2 drops out (no admissible evidence), and d1 is detected as countering p1.
- Persuasion scoring: at depth 2 the plaintiff's best is −0.60; at depth 3 it is +0.15 (p1 → d1 → p3).
- Belief scoring (used in the hearing): p1 → d1 → p3, +0.156. Open with the in-person download, absorb the remote-access defence, and follow up with motive.
- Minimax over evidence (two exhibits each): Plaintiff e_cctv → Defence e_vpn → Plaintiff e_guard → Defence e_alibi.
- Timeline search flags the guard's sighting (office, 23:30) against the VPN session (home, 23:38) and against the alibi.

### 6.5 Planning and re-planning

| Side | Goal | Outcome |
|---|---|---|
| Plaintiff | Establish access | 5-step plan (interview IT admin → verify log → check timestamp → present → establish) |
| Plaintiff | Establish presence | No plan; best reachable belief 60.2% |
| Defence | Prevent proof of the leak | Object to the email, the tip and the memo |
| Defence | Prevent proof of presence | Present the VPN log |

Re-planning scenario 1: with a 60% target for presence, the guard's admission that she never saw the
face drops the best reachable belief to 55.0%, and the plaintiff falls back to proving access,
which succeeds.

Re-planning scenario 2: when the VPN log is ruled out, both of the defence's goals become
unreachable.

### 6.6 Reinforcement learning

| Target | Learned policy (3 seeds) | Final belief |
|---|---|---|
| Access | Interview IT admin, inspect log, conclude | 74.5% |
| Leak | Interview colleague, inspect testimony, conclude; never the privileged memo | 56.7% |
| Presence | Interview guard, inspect CCTV, investigate the contradiction, inspect testimony, conclude | 52 to 59% |

### 6.7 NLU

The extracted drafts match the hand-coded testimony on 5 of 5 items. Five counterarguments are found in the testimony (e.g. Karan's alibi attacks p1; his admission that he fell asleep attacks d1). Running the whole pipeline from
the plain-text statements (`--from-text`) gives the same verdict.

### 6.8 Adjournment

With an extra badge-access log that neither side tendered (`cases/novatech_leak_badge.json`), the
investigator's RL agent learns that inspecting it would settle presence. The court adjourns and
admits the log. Presence rises from 55.0% to 77.5%, which lifts the final claim (the leak) from 63.5%
to 66.7%, still short of 70%. So the claim is **not established even after adjournment**. This shows the final step of the
pipeline: decide when the facts are settled, adjourn when investigation could settle them.

### 6.9 The hearing

**Rulings:** the email screenshot, the colleague's oral account of it, the tip and the memo are
excluded on objection, each ruling citing its authority; the other six items are admitted.

**Cross-examination:**
- The colleague's testimony is impeached for bias (the leak's own evidence: 56.7% → 53.3%).
- The guard admits she never saw the face (presence: 81.2% → 77.7% at that point).
- The flatmate admits he fell asleep at about ten (remote: 53.1% → 45.0%).

Each concession triggered re-planning.

**Final beliefs:** access 74.5%, presence 55.0%, remote 45.0%; the final claim (leak) 63.5% (own evidence 53.3%, raised by access and presence through its dependencies).

**Recommendation (judge):**
> Plaintiff's strongest argument is p3 (motive; facts 63.5%, law 68.3%). Its major weakness:
> f_leak stands at only 63.5%, the testimony behind it was impeached, and *Orion Ltd v. Kapoor*
> supports this. Defence's strongest argument is d1 (remote use; facts 45.0%, law 58.5%). Its major
> weakness: f_remote stands at only 45.0%, the alibi was impeached, and *Northstar v. Bhatia* supports
> this. Standard applied: balance of probabilities with heightened scrutiny for a serious allegation
> (70%). Recommendation: the claim is not established.

Before the judgment, the **arguments phase** ran p1 → d1 (answering p1, citing *Apex Data*) → p3,
followed by the plaintiff's rebuttal of d1 (citing *Northstar*).

### 6.10 Verification

- 42 automated tests cover each module, the full hearing and the 11-step pipeline (including adjournment); all pass.
- The LLM path was exercised against a test server that deliberately returned invented evidence ids, numbers and times. The grounding check rejected 19 of 64 outputs and fell back to grounded templates, and the verdict was unchanged.
- **Real end-to-end run:** llama3.2 (via Ollama, on CPU) plus vector search over the 105,924-chunk ChromaDB, in about 16 minutes. The first real run showed that a small model mislinks evidence (e.g. the CCTV to "used from home") and drifts in meaning when rewording. After adding agreement-with-rules for links and stricter rewording checks, the final run reproduced the same beliefs and verdict: 25 of 53 hearing lines were voiced by the model, and the rest fell back to grounded drafts. This is the strongest argument for the design: the model narrates, the symbolic modules decide.

## 7. Discussion

**Why the verdict is right for this case.** The only strong admissible evidence (the server log)
shows that Ravi's *account* downloaded the file. It does not show that Ravi did it, and the VPN log
puts the account at his home. The eyewitness case for presence weakens under cross-examination, and
the evidence that Ravi passed the file on was either excluded or came from a biased witness. A
careful court would find the claim not proven, and would also find the defence's alternative (someone
else used the credentials) unproven. The simulator reaches exactly this two-sided uncertainty and
explains it.

**Integration matters more than any single module.** Several errors in our first version came from
modules ignoring each other:
- The belief model counted excluded evidence (the leak at 89.7% instead of 56.7%).
- The planner declared a contested fact proven from one exhibit.
- The RL agent learned to "win" by reading the privileged memo.

Each was fixed by making one module consult another: the CSP gates the beliefs, the beliefs gate
the planner, and admissibility gates the RL rewards.

**LLMs as narrators, not reasoners.** Restricting the LLM to wording keeps the system auditable.
Every number in the judgment can be reproduced from the case file, and a free local model is enough.

## 8. Limitations

- **Probability model.** Within a variable, items are treated as conditionally independent, and variables are independent of each other. The likelihood constants and consistency weights are modelling choices, not estimates from data.
- **Legal certainty** depends on the calibration of retrieval relevance.
- **The NLU rules** were developed alongside this case's statements, so results on other cases will be lower.
- **The tabular RL agent** does not scale to large cases.
- **The supplementary statute summaries** are paraphrases. Full-corpus retrieval needs the ChromaDB folder and its packages.
- **Standard of proof.** The default 70% models heightened scrutiny for a serious allegation; plain civil cases use the balance of probabilities (`--standard civil`, 50%), under which this claim is established.
- **Court practice.** Objections are ruled on immediately, the investigator abstracts powers that a civil court exercises differently (commissions, summons), and civil and criminal provisions of the IT Act appear together. These are simplifications.

## 9. Future work

- A proper Bayesian network with dependencies between facts (e.g. access → presence).
- Learning the likelihoods from annotated judgments.
- Function approximation for the RL agent.
- An LLM-based NLU evaluated on a held-out set of statements.
- Objections argued between agents over several rounds, and objections reserved to the final judgment as in Indian trial practice.
- Multi-case evaluation.

## 10. Conclusion

The simulator meets all five module requirements on one shared case and connects them into a single
pipeline. It turns a messy dispute into a hearing whose outcome, admissibility rulings and beliefs
can each be traced to evidence and legal authority. Its central lesson is that legal reasoning
systems must keep admissibility, factual uncertainty and legal uncertainty separate, and let
symbolic reasoning, not a language model, decide.

## References

1. S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed., Pearson, 2021 (CSP, adversarial search, planning, Bayesian reasoning, reinforcement learning).
2. R. S. Sutton and A. G. Barto, *Reinforcement Learning: An Introduction*, 2nd ed., MIT Press, 2018.
3. The Information Technology Act, 2000 (India).
4. The Bharatiya Sakshya Adhiniyam, 2023 (India); the Indian Evidence Act, 1872.
5. *Anvar P.V. v. P.K. Basheer*, (2014) 10 SCC 473.
6. *Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal*, (2020) 7 SCC 1.
7. Indian Supreme Court Judgments dataset, AWS Open Data Registry (`s3://indian-supreme-court-judgments`), CC-BY-4.0.
8. N. Reimers and I. Gurevych, "Sentence-BERT", EMNLP 2019 (the all-MiniLM-L6-v2 embedding model family).
9. Chroma vector database; LangChain; Ollama (local LLM runtime).

## Appendix A: How to reproduce

```bash
python -m unittest discover tests
python main.py --llm rule
```

Outputs: `outputs/results.md` and `outputs/hearing_transcript.md`. See `docs/HOW_TO_RUN.md` for all
options, and `docs/ARCHITECTURE.md` for a file-by-file explanation.

## Appendix B: Issue log

Every defect found during development (B1 to B11, C1 to C6) and every missing requirement (A1 to
A12), with the fix and the before/after numbers, is listed in `docs/CHANGES.md`.
