# Legal Evidence and Judicial-Reasoning Simulator: Architecture and File Guide

This document explains how the simulator is built, what every file does, and how data moves
through the system. It assumes no prior knowledge of the code. All examples use the shared case,
*NovaTech Client-List Leak* (`cases/novatech_leak.json`).

---

## 1. What the system does, in one paragraph

A fictional dispute (facts, witnesses, evidence, arguments) is loaded from a JSON file. The
simulator then:

1. decides which evidence a court may hear,
2. finds the law that applies,
3. picks each side's best line of argument,
4. plans each side's investigation and hearing moves,
5. estimates how likely each disputed fact is,
6. learns what to investigate next,
7. reads plain-text witness statements and turns them into structured evidence,
8. stages a hearing between AI agents (two lawyers, witnesses, an investigator and a judge), and
9. ends with a written recommendation in which every claim cites an evidence id or a legal authority.

## 2. The five course modules and where each lives

| Module | Brief topic | Main file(s) | Key technique |
|---|---|---|---|
| 1 | Search and constraint satisfaction | `judge_agent.py`, `adversarial_search.py`, `dispute_graph.py` | CSP, minimax with alpha-beta, BFS graph search |
| 2 | Planning | `planner.py` | STRIPS operators, breadth-first plan search, re-planning on events |
| 3 | Reasoning under uncertainty | `bayesian_model.py` | Bayesian updating with reliability-weighted likelihoods |
| 4 | Learning and NLU | `rl_agent.py`, `nlu.py` | Tabular Q-learning; rule-based information extraction |
| 5 | Generative AI agents | `hearing.py`, `llm.py` | Multi-agent dialogue with grounding checks |
| Knowledge base | Retrieval (RAG) | `legal_kb.py`, `build_vector_store.py`, `src/utils/rag_loaders.py` | ChromaDB embeddings; TF-IDF fallback |

## 3. Architecture overview

```mermaid
flowchart TD
    CASE[cases/novatech_leak.json] --> LOADER[case_loader.py]
    LOADER --> SCHEMA[dispute_schema.py<br/>FictionalDispute object]

    SCHEMA --> NLU[nlu.py<br/>statements to evidence]
    SCHEMA --> CSP[judge_agent.py<br/>admissibility CSP]
    KB[(chroma_db/ +<br/>knowledge_base/*.json)] --> RET[legal_kb.py<br/>retrieval]

    CSP --> CAT[adversarial_search.py<br/>categories, counters, minimax]
    CSP --> BAYES[bayesian_model.py<br/>beliefs + legal certainty]
    RET --> BAYES
    CSP --> GRAPH[dispute_graph.py<br/>graph + timeline search]

    BAYES --> PLAN[planner.py<br/>plans + re-planning]
    CSP --> PLAN
    BAYES --> RL[rl_agent.py<br/>Q-learning investigator]

    CAT --> HEAR[hearing.py<br/>multi-agent hearing]
    PLAN --> HEAR
    BAYES --> HEAR
    RL --> HEAR
    GRAPH --> HEAR
    RET --> HEAR
    LLM[llm.py<br/>Ollama + grounding] --> HEAR

    HEAR --> OUT[outputs/results.md<br/>outputs/hearing_transcript.md]
    MAIN[main.py] -.runs everything.-> OUT
```

### 3.1 The core design rule: symbolic decisions, generated words

Every *decision* in the hearing is made by a classical AI module:

| Decision | Made by |
|---|---|
| Which argument to open with | Minimax (Module 1) |
| Whether to object, and how the judge rules | Admissibility CSP (Module 1) |
| Whom to cross-examine, and on what ground | Planner's hearing actions (Module 2) |
| What the court now believes | Bayesian network (Module 3) |
| What to investigate next | RL agent and graph search (Modules 1 and 4) |
| Which law applies | Retrieval from the knowledge base |

The LLM only turns those decisions into courtroom language. Its output is accepted only if it
passes three grounding checks (section 6.11). This matters because a small free model will invent
facts if allowed to; with this split, every conclusion in the final recommendation can be traced
back to an evidence id or an authority.

### 3.2 One shared case object

Every module works on the same `FictionalDispute` object, loaded by `load_case()`. The runner
loads a fresh copy whenever a module would otherwise be affected by another module's changes
(for example, the RL agent temporarily modifies evidence during training).

### 3.3 Graceful fallbacks

The simulator itself needs only the Python standard library. Two optional parts fall back
automatically:

| Optional part | If present | If absent |
|---|---|---|
| Ollama (free local LLM) | Agents speak through the model | Agents speak through grounded templates |
| `chroma_db/` + RAG packages | Retrieval from ~106k vectors plus the local file | Retrieval from `knowledge_base/supplementary_authorities.json` |

---

## 4. The data model (`src/simulator/dispute_schema.py`)

All modules share these dataclasses.

### `Fact`
A factual claim the court must decide.

| Field | Meaning |
|---|---|
| `id`, `description` | e.g. `f_present`, "Ravi was physically in the office at 23:40" |
| `prior_probability` | Belief before any evidence (0.5) |
| `current_probability` | Belief after evidence, written by Module 3 |
| `exclusive_group` | Facts sharing a group are mutually exclusive outcomes of one variable (`f_present` and `f_remote` share `g_location`) |

### `Witness`

| Field | Meaning |
|---|---|
| `reliability_score` | Competence as a witness (used by the CSP) |
| `bias_score` | 0 = neutral, 1 = completely biased (used by Module 3) |
| `hidden_knowledge` | Everything the witness actually knows. Witness agents may speak only from this |
| `statement` | Plain-text statement, the input to NLU |
| `concessions` | What the witness admits under questioning (`trigger` = `cross` or `clarify`, plus the evidence changes it causes) |
| `side`, `appears_in_court` | Who calls them; whether they attend |

### `Evidence`

| Group | Fields |
|---|---|
| Identity | `id`, `type` (Testimony, Document, Digital, Physical), `description`, `offered_by` |
| Logic | `supports_fact`, `contradicts_fact` |
| Source | `source_witness_id` or `custodian` |
| Reliability (Module 3) | `authenticity_score`, `opportunity_to_observe_score`, `time_elapsed_days`, `impeached` |
| Admissibility (Module 1) | `first_hand`, `privileged`, `lawfully_obtained`, `disclosed_before_hearing`, `has_certificate`, written result `is_admissible`, `exclusion_reason` |
| Timeline (graph search) | `event_time` ("23:40" or "23:38-23:52"), `location`, `subject` |
| Persuasion | `persuasiveness_score` (how strongly it would sway a listener) |

### `Argument`

| Field | Meaning |
|---|---|
| `side`, `claim` | e.g. Plaintiff, "Ravi downloaded the list in person from the office" |
| `supported_by_evidence_ids` | Evidence the argument relies on |
| `fact_ids` | Facts that must all be true for the argument to succeed |
| `legal_issue` | Query sent to the knowledge base |
| `retrieved`, `supported_by_precedents` | Authorities found by retrieval |
| `legal_certainty_score` | How clearly the law applies (Module 3) |
| `counters_detected` | Opposing arguments this one attacks (found automatically) |

### `Precedent`
A retrieved authority: `kind` (statute or case), `citation`, `text`, `relevance` (0 to 1) and
`source` (chroma or local).

### `FictionalDispute`
Holds lists of all the above, plus helper lookups (`evidence_by_id`, `fact_by_id`, `witness_by_id`),
`argument_facts()`, which returns each fact an argument needs exactly once, and
`generate_mermaid_graph()`, which draws the whole case.

---

## 5. Processing pipeline (`src/simulator/pipeline.py`)

`main.py` first runs the 11-step pipeline. Each step returns a `StepResult`, and
`outputs/pipeline_report.md` prints them in order.

| Step | What happens | Module |
|---|---|---|
| 1 Input | Read the case file | — |
| 2 Structure | Build the case objects and the dispute graph; find the mutually exclusive facts | 1 |
| 3 Evidence links | The LLM (or rules) decides which fact each item supports or contradicts, choosing only from the given facts; the NLU reads hedges and hearsay | 4 |
| 4 Admissibility | The CSP admits or excludes every item | 1 |
| 5 Law | Retrieve authorities, score legal certainty, detect counters | KB + 3 |
| 6 Burden of proof | Plaintiff: establish every fact its arguments need. Defence: keep those below the threshold, or establish its own facts | — |
| 7 Planning | Each lawyer's planner searches for its plan for every goal | 2 |
| 8 Hearing | Minimax (belief × legal certainty) picks the line; tender → objection → ruling; cross-examination and concessions; **Bayes after every event**; re-planning after every change | 1, 2, 3, 5 |
| 9 Investigation | Timeline clashes among heard evidence; RL on each unresolved fact; ask for an adjournment if an unheard admissible item would settle it | 1, 4 |
| 10 Fact decisions | Accepted (≥ threshold), rejected (≤ 1 − threshold) or unresolved | 3 |
| 11 Outcome | Judgment; or adjourn, admit the new items, re-plan, close and judge again | 5 |

Then, unless `--skip-analysis` is given, `main.py` writes `outputs/results.md`. That file analyses
each module separately on the same case (NLU table, CSP, retrieval, minimax at depth 2 and 3 with
persuasion scoring, Bayes with and without excluded evidence, six planning goals, two re-planning
scenarios, and RL with 3 seeds), so each module can be shown on its own in the report.

---

## 6. File-by-file explanation

### 6.0 `src/simulator/pipeline.py`: the 11-step pipeline

- `Pipeline(case_path, retriever, llm, threshold, rl_episodes, use_proposed_links, from_text)` holds the run.
- It has one method per step: `step_input`, `step_structure`, `step_links`, `step_admissibility`,
  `step_law`, `step_burden`, `step_planning`, and `step_hearing` (which covers steps 8 to 11).
- `burden_of_proof()` turns the arguments into goals for each side.
- `run()` executes the steps in order; `report_markdown()` writes the report.

### 6.1 `main.py`: the end-to-end runner

- Parses the command-line options: `--case`, `--llm`, `--model`, `--chroma-dir`, `--threshold`, `--episodes`, `--from-text`, `--keep-case-links` and `--skip-analysis`.
- Runs the `Pipeline` and writes `outputs/pipeline_report.md` and the transcript. It then runs the per-module analysis, unless `--skip-analysis` is given.
- `fresh()` returns a new case with admissibility, authorities, legal certainty and counters already filled in.
- `apply_nlu()` overwrites each testimony's fact links, hedge score and hearsay flag with what NLU extracted. This is the `--from-text` mode.
- Writes `outputs/results.md` (every module's results as tables) and `outputs/hearing_transcript.md`.

### 6.2 `cases/novatech_leak.json`: the shared case

(`cases/novatech_leak_badge.json` is the same case plus `e_badge`, a building badge-access log that
neither side tenders, `offered_by: "Court"`. It exists to demonstrate adjournment.)

| Part | Contents |
|---|---|
| Facts | `f_access` (account downloaded the file), `f_present` (in office), `f_remote` (used from home) and `f_leak` (sent to NovaTech). `f_present` and `f_remote` are exclusive outcomes |
| Witnesses | Priya (IT admin, neutral); Meena (guard, poor view); Arjun (biased rival); Karan (biased flatmate); anonymous tipster (does not appear) |
| Evidence | 9 items: server log, VPN log, CCTV, guard testimony, Arjun's testimony, an unverified email screenshot, an anonymous tip, a privileged lawyer's memo and Karan's alibi |
| Arguments | p1 (download in person), p2 (emailed it), p3 (motive) and d1 (remote use; someone else had the password) |
| Concessions | Meena admits she never saw the face; Karan admits he fell asleep at about ten |

The case is deliberately built so that persuasive evidence is inadmissible (the email, the tip,
the memo), a digital record contradicts eyewitnesses (the VPN log against the guard), and both
sides have biased witnesses.

### 6.3 `src/simulator/case_loader.py`
`load_case(path)` reads the JSON and builds the dataclasses. Every item starts as admissible; the
CSP decides later. It reads the file as UTF-8, so the file must have no byte-order mark.

### 6.4 `src/simulator/judge_agent.py`: Module 1, the admissibility CSP

Admissibility is treated as a constraint satisfaction problem. Each evidence item is a variable
with domain {admit, exclude}, and it may be admitted only if all of these hold:

| Constraint | Rule | Legal basis (from the knowledge base) |
|---|---|---|
| Relevance | Must support or contradict a fact | BSA s.3 |
| Source | Testimony needs a witness; a record needs a witness or a custodian | — |
| Authenticity | Documents and records need authenticity ≥ 0.4 | BSA s.63 |
| Electronic-record certificate | Digital records and documents need a certificate | BSA s.63; *Anvar P.V.* |
| Hearsay | Testimony must be first-hand | BSA s.55 |
| Competence | The witness's reliability must be ≥ 0.3 | — |
| Privilege | No lawyer–client communications (explicit flag, with a keyword check as a fallback) | BSA s.132 |
| Procedure | Lawfully obtained and disclosed before the hearing | — |

- Bias is not a constraint on purpose: a biased witness may still testify, and bias lowers the weight in Module 3. `bias_threshold` turns it into a constraint for experiments.
- `failed_constraints(ev)` lists every failed rule, not only the first.
- `JudgeAgent.preside_over_admissibility()` writes `is_admissible` and `exclusion_reason` onto each item.
- `rule_on_objection()` is used in the hearing.

Result on the case: the email is excluded (authenticity and certificate), the tip (hearsay and
competence) and the memo (privilege). The other six are admitted.

### 6.5 `src/simulator/adversarial_search.py`: Module 1, categories and minimax

- **`categorize_evidence()`** sorts evidence into four buckets:
  - *golden*: admissible and persuasive (persuasiveness ≥ 0.7)
  - *weak*: admissible but not persuasive
  - *tragic*: persuasive but inadmissible
  - *junk*: neither
- **`detect_counters()`** marks argument A as countering argument B (on the other side) when A's admissible evidence pushes a fact that B needs towards a different outcome. Here, d1 counters p1 because the VPN log pushes the location variable towards "remote".
- **`LegalMinimax`**:
  - Only arguments with at least one admissible item are playable (p2 drops out).
  - Two scoring modes (`scoring=`):
    - `"persuasion"`: an argument's strength is the sum of its admissible evidence's persuasiveness.
    - `"belief"`: its strength is P(all its facts) × legal certainty, from Module 3. The hearing uses this mode.
  - State score = the plaintiff's strengths minus the defence's. A defence argument that counters an argument already played counts double.
  - The plaintiff maximises the score and the defence minimises it, with alpha-beta pruning.
  - Scores are rounded to 6 decimals. Ties go to the argument with higher legal certainty, then to the lower id, so results never depend on floating-point noise.
  - `principal_variation(depth)` returns the whole expected exchange, not only the first move.

Result: at depth 3 both openings end in the same three moves (+0.15). This is a real tie, and the
tie-break prefers p3 because its legal certainty is higher.

### 6.6 `src/simulator/dispute_graph.py`: Module 1, graph search

- **`DisputeGraph`** builds a typed graph. Nodes are witnesses, evidence, facts, arguments and authorities. Edges are *provides*, *supports*, *contradicts*, *excludes* (between rival facts), *used_by*, *needs*, *counters* and *cites*.
- **`shortest_path(a, b)`** uses breadth-first search to explain how two things connect, e.g. `w_karan → e_alibi → f_present → p1`.
- **`evidence_for_fact(f)`** collects the evidence on a fact, including evidence for its rival outcome.
- **`timeline_conflicts()`** finds pairs that place the same person in two locations less than 30 minutes apart. It finds the VPN log against the guard (8 minutes apart) and the guard against the alibi (overlapping).
- **`events_near(time)`** lists the events around a time, in order.

### 6.7 `src/simulator/bayesian_model.py`: Module 3, belief under uncertainty

**Reliability of an item** = authenticity × (1 − bias, testimony only) × opportunity to observe ×
e^(−0.005 × days) × 0.5 if impeached × the consistency factor.

**Consistency factor** (testimony only):
- ×(1 + 0.10 per independent agreeing item, at most 3).
- ×(1 − 0.20 per contradicting item, at most 2), unless a non-testimonial record independently backs the testimony.
- "Independent" means a different witness, or a different record.

**Likelihood ratio.** A perfectly reliable supporting item has P(E | true) = 0.8 and
P(E | false) = 0.2. Lower reliability pulls both towards 0.5:

> LR = (0.5 + 0.3 r) / (0.5 − 0.3 r)

**Variables.** A lone fact is a binary variable. Facts in an `exclusive_group` form one variable with
several outcomes, so their probabilities always add up to 100%. Each item affects each variable
once, so an item that supports `f_remote` and contradicts `f_present` is not counted twice.

**Main methods**

| Method | What it does |
|---|---|
| `compute()` | Posterior for every fact; also records a step-by-step trace |
| `update_beliefs()` | Writes the posteriors to the facts and prints the trace |
| `introduce_evidence(id)` | Adds one item to the record and reports which facts moved |
| `refresh()` | Recomputes after an impeachment or concession |

Only admissible evidence counts unless `admissible_only=False`, which `main.py` uses for the
comparison column.

**`LegalUncertaintyEvaluator`** separates legal uncertainty ("does the rule apply?") from factual
uncertainty:
- Certainty is a noisy-OR over the retrieved authorities. Each is weighted by relevance and type (statute 0.9, case 0.8).
- The best authority counts fully, each further one half, with a cap of 95%.
- If nothing was retrieved, it falls back to counting precedents.

**Other functions**
- `argument_factual_confidence()`: the product of the distinct facts an argument needs. A conjunction is used because all of them must hold.
- `playable_arguments()`: drops arguments with no admissible evidence.
- `generate_confidence_report()`: one row per argument (legal × factual = total). It lists excluded arguments separately.

### 6.8 `src/simulator/planner.py`: Module 2, planning and re-planning

**`PlanState`** is an immutable record of: interviewed witnesses; collected, verified and
timestamp-checked evidence; presented exhibits; objections made; witnesses cross-examined or asked
to clarify; precedents checked; arguments made; and facts established.

**`CourtBelief`** links the planner to Module 3:
- In any state, the court's record is our presented exhibits plus everything the other side tenders.
- Excluded opponent items leave the record only once we object to them.
- Cross-examination and clarification change the weight of testimony exactly as Module 3 would.
- Results are cached by state.

**Actions** (STRIPS style, each with preconditions and effects)

| Action | Precondition | Effect |
|---|---|---|
| `InterviewWitness(w)` | Not yet interviewed | Collects the witness's items |
| `ObtainRecord(e)` | Has a custodian but no witness | Collects the item |
| `VerifyEvidence(e)` | Collected | Verified |
| `VerifyTimestamp(e)` | Digital and verified | Timestamp checked |
| `PresentExhibit(e)` | Verified; admissible; timestamp checked if digital | On the record |
| `RaiseObjection(e)` | An opponent item with CSP grounds | Removed from the record |
| `CrossExamine(w)` | An opposing witness with bias ≥ 0.5 or a poor view | Testimony impeached; "cross" concessions apply |
| `RequestClarification(w)` | The witness has a "clarify" concession | The concession applies |
| `CheckPrecedent(a)` | — | Law checked for the argument |
| `MakeArgument` / `Counterargument(a)` | Precedent checked and all of the argument's facts established | Argument made |
| `EstablishFact(f)` | A presented exhibit supports f, **and** the court's belief in f is at least the threshold | Fact established |

**Goals**
- `Establish(f)`: prove a fact.
- `PreventProof(f)`: the defence keeps a fact below the threshold.
- `Argue(a)`: put an argument to the court.

**Search.** `find_plan(goal, start_state)` runs breadth-first search over only the actions relevant
to the goal's facts, so the search stays small. If no plan exists it records the best belief it
could reach (`best_seen`).

**Re-planning.** `execute_with_replanning(goal, events, fallback_goals)` carries out a plan one step
at a time. After an event (`WitnessChangesStory` or `EvidenceRuledInadmissible`) it re-plans from
the current state, and if the goal has become unreachable it moves to the next fallback goal.

### 6.9 `src/simulator/rl_agent.py`: Module 4, the learning investigator

**`InvestigationEnv` actions**
- `Interview_<w>`
- `Inspect_<e>`
- `InvestigateContradiction_<fact>`: re-questions witnesses whose accounts conflict, applying their concessions
- `ExamineLegalIssue_<arg>`: looks up the law
- `Conclude`

**Rewards**

| Event | Reward |
|---|---|
| Every action | −1 |
| Interview | −3 |
| Inspect | −2 |
| Redundant action | −10 |
| Invalid order | −15 |
| Inspecting an inadmissible item | −10, and no belief gain |
| Information gained | +100 × change in the objective |
| Conclude | +50 × (P − 0.5) / 0.5, plus up to +10 for legal certainty |

The objective is either *advocate* (raise P) or *neutral* (move P away from 50%).

**Court record.** The agent is judged on the record the court will see: what it inspected plus
the other side's admissible evidence. In court-investigator mode (`baseline`), it is everything
already admitted plus what it inspects. This stops it from ignoring evidence that hurts its side.

**Learning**
- `QLearningInvestigator` is tabular Q-learning with ε-greedy exploration. Exploration is limited to actions whose prerequisites hold.
- `train()` runs the episodes (default 3,000); `greedy_rollout()` replays the learned policy.

Learned policies: for f_access, interview Priya, inspect the logs, conclude (P = 74.5%). For f_leak,
interview Arjun, inspect his testimony, conclude (56.7%), never touching the memo.

### 6.10 `src/simulator/nlu.py`: Module 4, natural-language understanding

**`StatementExtractor`** splits a statement into sentences and extracts from each:

| What | Examples |
|---|---|
| People | Names of the witnesses and parties |
| Times | "23:40", "half eleven" → 23:30, "11 pm" → 23:00, "around ten" → 22:00 (night assumed) |
| Relative dates | "two months ago" → 60 days |
| Hedges, mapped to an opportunity score | "never saw his face" 0.3, "maybe" 0.4, "I think" 0.5, "fairly sure" 0.7 |
| Hearsay cues | "someone told me", "apparently" |
| References to records | "the log shows", "CCTV" |
| The fact referred to | Matched by keywords drawn from each fact's description plus a small domain lexicon ("walked in" → in the office, "at home" → remote) |
| Direction | Supports, or contradicts through the rival outcome |

A simple coreference rule lets "I think it was Ravi" continue the previous sentence's event.

**Other functions**
- `draft_testimony(witness)` builds an `Evidence` draft from the strongest first-person claim.
- `compare_with_case()` checks the drafts against the hand-coded testimony (5 of 5 match).
- `EvidenceLinker` decides which fact *every* evidence item supports or contradicts, records and
  documents included. A local LLM is asked first, and its answer is kept only if it names facts from
  the case's own list. Otherwise the keyword rules are used, which agree with the case file on 9 of 10
  items. `--link-evidence` makes a run use these links.
- With an LLM, `_llm_refine()` asks for the same labels as JSON and keeps only labels that name real facts.

### 6.11 `src/simulator/llm.py`: free local LLM and grounding

**`OllamaLLM`** talks to a local Ollama server over HTTP using only the standard library.
- `available()` checks that a model is installed; if `llama3.2` is missing it uses whichever model is.
- `chat_json()` asks for JSON output with a low temperature and a fixed seed.

**`get_llm(mode)`** handles three modes:
- `auto`: Ollama if it is running, otherwise templates
- `ollama`: Ollama is required
- `rule`: templates only

**`check_grounding(text, cites, allowed_ids, knowledge, draft)`** rejects any output that:
1. cites or mentions an id that is not in the case or the knowledge base,
2. (witnesses only) states a time that is in neither the witness's knowledge nor the question,
3. quotes a percentage that the reasoning modules did not compute.

### 6.12 `src/simulator/legal_kb.py`: the knowledge base

| Retriever | How it works |
|---|---|
| `LocalRetriever` | TF-IDF with light stemming over `knowledge_base/supplementary_authorities.json`. Cosine scores are scaled ×1.5 onto a 0 to 1 relevance range |
| `ChromaRetriever` | Opens `chroma_db/` (collection `legal_corpus`, all-MiniLM-L6-v2 embeddings) and turns results into `Precedent`s. Imported lazily, so missing packages do not break the simulator |
| `HybridRetriever` | Merges both and removes duplicates |

- `get_retriever()` picks the best available retriever.
- `retrieve_precedents()` fills each argument's authorities.
- `authorities_for()` finds the rule behind an objection.

### 6.13 `src/simulator/hearing.py`: Module 5, the multi-agent hearing

**`Agent.say()`** builds a grounded draft with its ids. If an LLM is available, the agent asks it to
rewrite the draft in role, at most twice, and keeps the first version that passes
`check_grounding`; otherwise it uses the draft. Every utterance is stored with its citations and
whether the LLM voiced it.

**`Hearing.run()`** goes through six phases, plus an optional seventh:

| Phase | What happens |
|---|---|
| **Opening** | The judge states the case and the burden of proof. The lawyers anticipate the court's beliefs from all disclosed admissible evidence, and minimax (belief scoring) gives the line: p1 → d1 → p3, +0.156. Plaintiff counsel opens with it; defence counsel opens with d1. Each side's starting plans are recorded |
| **Plaintiff case, then defence case** | Witnesses are called in order of their most persuasive admissible item. Counsel asks an open question; the witness answers from their statement; each exhibit is tendered. If the CSP finds grounds, opposing counsel objects (citing the retrieved rule) and the judge sustains it, citing the same rule. Admitted items move the beliefs through `introduce_evidence`. The other side then cross-examines when the planner's grounds apply: the witness makes their concession, the court refreshes its beliefs, and the side that called the witness re-plans |
| **Court investigation** | The investigator reports timeline conflicts among the heard evidence and, for each unresolved fact, what a neutral RL agent (trained on a copy of the case) would do next. If that plan obtains an admissible item not yet heard and settles the fact, it asks for an adjournment |
| **Closing** | Each side states its strongest admitted item, the opposing item that hurt it most (both read from the belief history) and its arguments' factual confidence |
| **Judgment** | The judge lists the per-fact probabilities, excluded items, each side's strongest point and weakness, and the unresolved facts. The claim is established only if a plaintiff argument has every fact it needs at or above the threshold and legal certainty of at least 50% |
| **Adjourned hearing** (step 11, only when requested and the claim is not yet established) | `adjourned_session()`: the investigator produces the new items; the CSP rules on them; Bayes updates; both sides re-plan; then closing and judgment run again. `first_result` keeps the judgment from before the adjournment |

`transcript_markdown()` writes the transcript.

### 6.14 `knowledge_base/supplementary_authorities.json`
Fifteen plain-language summaries: IT Act 2000 ss.43, 43A, 66, 66C and 72A; Bharatiya Sakshya
Adhiniyam 2023 ss.3, 54, 55, 61, 63, 104, 132 and 158 (with the old Evidence Act numbers); *Anvar P.V.
v. P.K. Basheer* (2014); and *Arjun Panditrao Khotkar* (2020). They fill the gap in the original
corpus, which had no cyber or evidence law. They are paraphrases, not the official text.

### 6.15 RAG pipeline scripts (Phase 1 of the project)

| File | Role |
|---|---|
| `download_2000_2025.py` | Downloads Supreme Court judgment PDFs for 2000 to 2025 from the public S3 bucket (resume-safe) |
| `download_metadata_2000_2025.py` | Downloads the matching metadata |
| `normalize_judgments.py` | PDFs to paragraph-level JSON |
| `classify_cases.py` | Tags cases as constitutional, corporate or taxation |
| `count_judgments.py` | Counts judgments in the archives |
| `setup_bare_acts.py` | Downloads bare acts, now including the IT Act, the BSA and the Evidence Act |
| `src/utils/rag_loaders.py` | Splits acts into one document per section (PDF or TXT); loads case paragraphs; loads the supplementary authorities |
| `build_vector_store.py` | Embeds everything into `chroma_db/` |
| `add_authorities_to_chroma.py` | Adds the supplementary authorities to an existing `chroma_db/` |
| `test_retrieval.py` | Sample queries against ChromaDB |

### 6.16 Tests (`tests/test_simulator.py`)
There are 42 standard-library unit tests, grouped by module. Each locks in one fixed issue: for
example, excluded evidence not counted, exclusive facts adding up to 1, the RL agent never reading
the memo, re-planning, and grounding rejections. A final test runs the whole hearing.

### 6.17 Other files

| Path | Role |
|---|---|
| `README.md`, `AGENTS.md` | Project overview and rules for contributors and AI assistants |
| `docs/CHANGES.md` | Every fix, keyed to the issue IDs |
| `docs/HOW_TO_RUN.md` | Running guide, inputs and expected outputs |
| `docs/REPORT.md` | Submission report |
| `docs/scraper_*.md` | Documentation of the original scraper |
| `download.py`, `archive_manager.py`, `process_metadata.py`, `sync_s3*.py`, `package_tar_files.py`, `calculate_dataset_sizes.py`, `check_s3.py`, `src/captcha_solver/`, `src/utils/s3_utils.py`, `src/utils/file_utils.py`, `scripts/`, `dataset_sizes.csv`, `sc-requests.md` | The open-source scraper the project started from. Not used by the simulator |
| `extract.py`, `clean-metadata.py`, `validation_sample.csv`, `RAG_ARCHITECTURE.md` (empty), `discover_domains.py` (empty) | Old or unused files |
| `module*_explanation.md`, `*.tex`, `phase3.md` | The team's earlier write-ups (they quote the old numbers) |

---

## 7. Worked trace: one item through the system

How the guard's testimony `e_guard` ("I think it was Ravi entering around 23:30") travels:

1. **NLU** reads Meena's statement: "half eleven" → 23:30; "I think" → opportunity 0.5; "walked in through the main entrance" → supports `f_present`, which also counts against its rival `f_remote`.
2. **CSP:** first-hand, the witness is competent, it has a source and it is relevant, so it is **admitted**.
3. **Category:** persuasiveness 0.7, so it is *golden*.
4. **Graph:** it conflicts with the VPN log (Ravi at home 8 minutes later) and with the alibi.
5. **Bayes:** reliability = 1.0 × (1 − 0.1) × 0.5 × e^(−0.15) ≈ 0.39, then ×1.1 because the CCTV independently backs it, giving 0.43. That moves P(in office) from 48.4% to 68.6% at that step.
6. **Planner:** the defence's plan includes `CrossExamine(w_guard: opportunity to observe)` and `RequestClarification(w_guard)`.
7. **Hearing:** the defence asks whether she saw the face. Her concession sets the opportunity score to 0.3, P(in office) falls from 81.2% to 77.7% at that point, and the plaintiff re-plans (best reachable belief now 55.0%).
8. **Judgment:** presence ends at 55.0%, listed as unresolved, so argument p1 fails.

## 8. Known limitations

- The probability model is naive Bayes within each variable, and variables are treated as independent (for example, access and presence).
- The likelihood constants (0.8 / 0.2) and the consistency weights are modelling choices, not values estimated from data.
- The NLU rules were written alongside this case's statements; treat them as a demonstration.
- The RL state is a tabular string, so it does not scale to large cases.
- Legal certainty depends on the retrieval relevance calibration.
- Testing against a real Ollama model and against the team's `chroma_db/` still needs to be done on the machine that has them.

---

## 9. Additions after the brief review (25 October)

These additions close the gaps listed in `docs/BRIEF_REVIEW.md`.

| Part | Change |
|---|---|
| Case files | `setting_rules` (Brightline policy clauses 7(a) and 7(b), each listing the facts it requires) and `precedents` (five fictional "High Court of Veridia" cases with a `favours` side). Loaded into `FictionalDispute.case_authorities`. One new item, `e_arjun_email`, has `proves_contents_of: e_email` |
| `legal_kb.py` | `case_retriever(dispute)` indexes the case's own authorities; `retrieve_precedents` searches them together with the general knowledge base, using the legal issue *and* the claim as the query |
| `bayesian_model.py` | `LegalUncertaintyEvaluator` gives weights to setting rules (0.9) and fictional cases (0.8). A retrieved authority that **favours the other side** multiplies certainty by (1 − 0.5 × weight × relevance), and the label says "contested by …" |
| `judge_agent.py` | A binary constraint, "Contents of document" (BSA s.54). It checks the linked document's constraints recursively, so an exclusion propagates |
| `nlu.py` | `extract_counterarguments` (contradiction and retraction kinds, with the arguments attacked); `extract_rule_elements` (facts and conditions such as "lack of permission", "dishonest intent", "breach of contract" found in a legal text); stop-words removed from cues; inflections matched |
| `rl_agent.py` | Reward terms: +5 for the first contradiction discovered, −1 for an irrelevant inspection, +3 for each needed fact getting its first support |
| `adversarial_search.py` | `EvidenceMinimax(dispute, budget=2)`: alternating "lead exhibit X" or "pass" moves, scored by the best argument confidence per side under Module 3 beliefs, with alpha-beta pruning |
| `hearing.py` | The evidence-minimax order decides which witnesses are called first; `re_examine` after cross-examination; `arguments_phase` (presentation, response, rebuttal, citing authorities that favour the speaker); the judgment names each side's strongest **argument** and its major weakness, and states the standard applied |
| `pipeline.py` / `main.py` | Step 3 lists the counterarguments; step 5 lists the rule elements read by NLU; step 8 shows the evidence-minimax order and the arguments exchange; `--standard serious` (70%) or `civil` (50%) |
| `legal_kb.py` (ChromaDB connected) | `find_chroma_dir` (accepts a nested `chroma_db\chroma_db`); `ChromaKeywordRetriever`, which searches ChromaDB's own SQLite FTS5 index when the vector-search packages are missing; per-argument retrieval = general top 3 + up to 2 of the case's fictional authorities; `--no-chroma` |

