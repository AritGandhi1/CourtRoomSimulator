# Review: Does the Simulator Match the Brief, and Does It Model a Court Accurately?

The source is the project brief, `Group 1-Legal.pdf`. Note that `AI.pdf` in the project folder is
not the brief; it is a printout of `worked_example.md`. The code was checked as it stands now.

> **Update, 25 October.** Gaps 2 to 8 below have been built (see the "Added 25 October" section in
> `docs/CHANGES.md`). A `--standard serious|civil` option now makes the proof standard an explicit
> choice. Gap 1 is now closed too: Ollama with llama3.2 is installed, and a full run with real LLM agents and vector search over ChromaDB has been done (see `docs/CHANGES.md`, "real end-to-end run").
> The tables below still show the state at the time of review.

**Short answer.** The project covers every module the brief asks for, and most requirements are
fully met. There are eight gaps against the brief (section 1), the biggest being that Module 5 is only
truly *generative* when a local LLM is running. As a model of the judicial system it is a reasonable
**simplified simulation**, not an accurate one. The biggest legal inaccuracy is the 70% proof
threshold: Indian civil cases are decided on the *balance of probabilities* (section 2).

Ratings: ✅ met · 🟡 partly met · ❌ not met

---

## 1. Requirement by requirement

### Module 1: Search and constraint satisfaction

| The brief asks for | Status | Where / note |
|---|---|---|
| Interconnected evidence, precedent, legal-rule and argument graphs | 🟡 | `dispute_graph.py` links witnesses, evidence, facts, arguments and retrieved authorities in one graph. There is no separate rule graph (e.g. "s.43 needs: access + no permission") |
| Search to retrieve relevant evidence | ✅ | `evidence_for_fact`, `shortest_path` (BFS) |
| Discover connections among events | ✅ | `timeline_conflicts`, `events_near` |
| Identify precedents / legal rules for the disputed issues | ✅ | `legal_kb.py` retrieval (TF-IDF locally, ChromaDB when available) |
| Minimax: each side selects **arguments or evidence**, anticipating counterarguments | 🟡 | Minimax with alpha-beta over **arguments**, with automatic counter detection. It does not choose individual evidence items |
| Admissibility as a CSP: relevance, authenticity, source, privilege, procedural requirements | ✅ | 8 constraints in `judge_agent.py`. All of them are *unary* (one item at a time), so it is a fairly simple CSP. A binary constraint, such as "a copy needs the original or a certificate", would make it a stronger CSP |
| Persuasive vs admissible vs both | ✅ | Golden, weak, tragic and junk categories |

### Module 2: Planning

| The brief asks for | Status | Where / note |
|---|---|---|
| Collect a document, verify a timestamp, interview a witness, check a precedent, present an exhibit, raise an objection, question a witness, introduce a counterargument, request clarification | ✅ | All nine exist as STRIPS actions in `planner.py` |
| Clear preconditions and effects | ✅ | `check_preconditions` and `apply_effects` on each action |
| Dependencies (verify before use; establish a fact before applying a rule) | ✅ | Verify → present, timestamp → present, facts established → `MakeArgument` |
| Re-plan when new evidence emerges, a witness changes a statement, or an item becomes inadmissible | ✅ | `execute_with_replanning` events, plus re-planning in the hearing and after an adjournment |

### Module 3: Reasoning under uncertainty

| The brief asks for | Status | Where / note |
|---|---|---|
| Probabilistic reliability of witnesses, documents and digital records | ✅ | `bayesian_model.py` |
| Factors: consistency with independent evidence, bias, opportunity to observe, authenticity, contradictions, time elapsed | ✅ | All six are in the reliability formula |
| Update beliefs as new evidence arrives | ✅ | `introduce_evidence`, called after every admitted item in the hearing |
| Separate "did it happen?" from "does the rule apply?" | ✅ | Factual probability vs legal certainty |
| Final recommendation states how strongly each factual claim is supported | ✅ | The judgment lists every fact with its probability |

### Module 4: Reinforcement learning and NLU

| The brief asks for | Status | Where / note |
|---|---|---|
| Decide which witness to question, document to inspect, contradiction to investigate, legal issue to examine | ✅ | Interview, Inspect, InvestigateContradiction, ExamineLegalIssue |
| Reward: information gained, reduced uncertainty, **discovery of contradictions**, **relevance**, cost, **progress towards a complete argument** | 🟡 | Information gain, uncertainty reduction (neutral mode) and cost are in. Discovering a contradiction is not rewarded by itself. Relevance is only implicit (irrelevant items gain nothing). "Progress towards a complete argument" is only a small bonus for examining the law |
| Q-learning, SARSA or a bandit | ✅ | Tabular Q-learning |
| NLU extracts claims, entities, events, temporal information and supporting evidence | ✅ | `nlu.py` (rule-based; an LLM can label when Ollama runs) |
| NLU extracts **counterarguments** and reads **legal documents** | ❌ | Counters are found from the evidence structure, not extracted from text. Legal documents are not parsed |
| The RL agent works on the structured representation | ✅ | |

### Module 5: Generative AI

| The brief asks for | Status | Where / note |
|---|---|---|
| Specialised lawyer, witness, investigator and judge agents | ✅ | `hearing.py` |
| **Generative** multi-agent simulation | 🟡 | Real LLM output only when Ollama is running. Without it the agents speak through templates. **Run with Ollama for the submission and demo** |
| Lawyers present arguments, question witnesses, challenge evidence | ✅ | Openings, examination, cross-examination, objections |
| Lawyers **respond to counterarguments** | 🟡 | The closing names the other side's best item, but there is no rebuttal exchange (argument, reply, rebuttal) |
| Witnesses answer from their knowledge and reliability profile, without revealing what they do not know | ✅ / 🟡 | Answers come only from `hidden_knowledge`, and the grounding checks block invented ids and times. The reliability profile changes how the answer is *weighed*, not how the witness *speaks* |
| Judge controls the hearing, evaluates objections, identifies unresolved issues, writes the recommendation | ✅ | |
| Grounded in the evidence, legal rules and **fictional precedents** in the system | 🟡 | Grounded and checked. However, the system uses real Indian statutes and two real Supreme Court cases, and has no *fictional* precedents for the fictional legal setting the brief mentions |
| Every important conclusion traceable to evidence and citations | ✅ | Each line carries ids; unknown ids are rejected |
| Judge discusses **the strongest argument and the major weakness of each side** | 🟡 | The judge names each side's strongest *evidence item* and the opposing item that hurt it most. It should name the strongest *argument* (e.g. p1) and its weakness, as the brief says |

**Summary: 8 gaps against the brief**

1. Module 5 is only generative with Ollama.
2. The judge discusses items, not arguments.
3. There is no rebuttal round between the lawyers.
4. Minimax selects arguments only.
5. NLU does not extract counterarguments or read legal documents.
6. There are no fictional precedents or setting rules.
7. The CSP has unary constraints only.
8. The RL reward lacks contradiction-discovery and argument-completeness terms.

Items 2 to 8 can be built; item 1 needs Ollama installed on the demo machine.

---

## 2. Does it represent the judicial system accurately?

It is a **reasonable simplified simulation**. The core legal ideas are right, but several parts
simplify or differ from how an Indian court actually works.

### What it gets right
- **Burden of proof is on the plaintiff** (BSA s.104). If the facts are not proven, the claim fails even when the defence's own story is unproven too.
- **Admissibility comes before weight.** Excluded evidence is ignored entirely, however persuasive it is.
- **Electronic records need a certificate** (BSA s.63; *Anvar P.V.*; *Arjun Panditrao*). The uncertified email screenshot is excluded.
- **Hearsay** (BSA s.55) and **lawyer–client privilege** (BSA s.132) are applied.
- **An interested or biased witness is not excluded**: their evidence is admitted but weighed with caution. That matches how Indian courts treat interested witnesses.
- **Order of proceedings:** the plaintiff's evidence comes first, then the defence's, each witness is cross-examined by the other side, and arguments come at the end.
- **Fact and law are kept separate**, and the outcome is a reasoned recommendation, which matches the brief's "not replace legal professionals".

### Where it differs from a real court

| # | Simplification | Real position | Impact |
|---|---|---|---|
| 1 | **Proof threshold of 70%** | Civil cases are decided on the **balance of probabilities**, i.e. more likely than not (> 50%), decided fact by fact. Courts expect clearer evidence for serious allegations, but there is no fixed 70% | **Big.** Run with `--threshold 0.5` and the result **flips to "claim established"**: access 74.5%, presence 55.0% and leak 53.3% all pass 50%. The 70% can only be defended as "heightened scrutiny for a serious allegation", and that should be stated explicitly |
| 2 | **Probabilities and formulas** | Judges weigh evidence qualitatively, not with likelihood ratios | Fine for a simulator, but say clearly that the numbers model reasoning; courts do not use them |
| 3 | **Forum** | A claim for compensation under IT Act s.43 is ordinarily heard by the **Adjudicating Officer** under s.46, not a civil court. ss.66/66C/72A are criminal offences, tried with a different standard (beyond reasonable doubt) | Mixing civil and criminal provisions in one claim is a simplification. Pick one track for the write-up: a civil claim under s.43 and contract, or a criminal prosecution |
| 4 | **Objections ruled immediately** | Indian trial courts often record an admissibility objection and decide it at the final stage (*Bipin Shantilal Panchal v. State of Gujarat*, 2001) | Small. Immediate rulings are a valid design choice, but mention it |
| 5 | **No re-examination** | After cross-examination, the calling party may re-examine to clarify | Small. Could be added as a hearing step |
| 6 | **Court investigator and adjournment** | Civil courts have no investigator. The nearest equivalents are a commissioner for local investigation (CPC Order XXVI), summons for documents, and the judge's power to ask questions or order production | The investigator agent is required by the brief, so keep it, but describe it as an abstraction of these powers |
| 7 | **Privilege of a company lawyer's memo** | Whether an **in-house** lawyer's advice is privileged under s.132 is a contested point in Indian law | Check it before relying on it in the report. A memo from an external advocate is the safer example |
| 8 | **Witness behaviour** | Real witnesses are inconsistent, evasive or mistaken in many ways | Concessions are pre-written in the case file; acceptable for a controlled simulation |
| 9 | **Statute text** | The supplementary authorities are paraphrases | Check them against the official text before quoting |

---

## 3. Recommendations

**For the submission, at minimum**
- Run the demo with **Ollama** so that Module 5 is genuinely generative.
- Decide the proof standard. Either switch to **balance of probabilities (0.5)**, or keep 0.7 and state why. Section 2 explains the effect of each.
- In the report, describe the forum and the numbers as simplifications (rows 2, 3 and 6 above).

**Code changes that close the brief gaps** (each is moderate in size)
- The judge names each side's strongest **argument** and its major weakness.
- Add a **rebuttal round**: argument, reply and rebuttal, chosen by minimax, plus a re-examination step.
- Let minimax choose **evidence** as moves as well as arguments.
- Add a small set of **fictional precedents and setting rules** to the knowledge base, with the elements each rule needs.
- Add a **binary constraint** to the CSP.
- Add RL rewards for **discovering a contradiction** and for **completing an argument's facts**.
- Have the NLU extract **counterarguments** ("but", "however", denials) from statements.
