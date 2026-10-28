# Project walkthrough

This document explains how the simulator works as one system: what goes in, what each module decides, how the hearing is staged, where the LLM fits, and what comes out. The file-level detail is in [FILE_BY_FILE.md](FILE_BY_FILE.md), and a real run with its output is in [END_TO_END_RUN.md](END_TO_END_RUN.md).

All numbers below come from the NovaTech case (`cases/novatech_leak.json`) run on 27 October 2026.

---

## 1. What the project is

The course brief ("Group 1 – Legal") asks for a simulator of a legal dispute built from five AI modules:

1. Search and constraint satisfaction
2. Planning
3. Reasoning under uncertainty
4. Learning (reinforcement learning) and language understanding
5. Multi-agent interaction with LLM agents

The project has two halves:

- **The knowledge base.** Indian Supreme Court judgments from 2000 to 2025 and 8 Acts, scraped, cleaned, chunked and embedded into ChromaDB (about 106,000 chunks, 4.1 GB, collection `legal_corpus`, embeddings from `all-MiniLM-L6-v2`). A small hand-written file, `knowledge_base/supplementary_authorities.json`, adds 15 authorities (IT Act ss. 43, 43A, 66, 66C, 72A; BSA ss. 3, 54, 55, 61, 63, 104, 132, 158; *Anvar P.V.* 2014 and *Arjun Panditrao Khotkar* 2020) so the simulator also works without ChromaDB.
- **The simulator** (`src/simulator/`, run by `main.py`). It takes one fictional case and runs it from the pleadings to the judgment.

The design rule that holds everything together:

> **The decisions come from Modules 1–4. The words come from the LLM.**

Every ruling, belief, plan and verdict is computed by an algorithm you can inspect. The LLM (Gemma 4 12B on the GPU server) only turns each computed result into natural courtroom English, and its wording is thrown away if it changes the meaning.

---

## 2. The case

`cases/novatech_leak.json` describes one dispute in full:

| Part | Content |
|---|---|
| Background | Brightline Pvt Ltd says its employee Ravi leaked its confidential client list to the competitor NovaTech at about 23:40 on 12 March. Ravi denies it and says he was at home. |
| Facts (4) | `f_access` (Ravi's account downloaded client_list.xlsx at 23:40), `f_present` (he was physically in the office), `f_remote` (the account was used from home via VPN), `f_leak` (he sent the list to NovaTech). `f_present` and `f_remote` are in the exclusive group `g_location`: only one can be true. `f_leak` depends on `f_access` and `f_present`. |
| Witnesses (5) | Priya (IT admin), Meena (night guard), Arjun (colleague and rival for promotion), Karan (Ravi's flatmate), an anonymous tipster. Each has a plain-text statement, a reliability score and a bias score. |
| Evidence (10) | `e_logs` (server log), `e_vpn` (VPN log), `e_cctv` (entrance camera), `e_guard` (guard's identification), `e_arjun` (Arjun: Ravi said he'd make the company pay), `e_email` (uncertified screenshot of an email to NovaTech), `e_arjun_email` (Arjun describing that email), `e_tip` (anonymous tip), `e_memo` (company lawyer's memo), `e_alibi` (Karan's alibi). |
| Arguments (4) | Plaintiff: `p1` (downloaded in person from the office: f_access + f_present), `p2` (breach of confidentiality: f_leak), `p3` (motive: f_leak). Defence: `d1` (account used remotely, someone else may have had the credentials: f_remote). |
| Setting rules | `rule_policy_7a`, `rule_policy_7b`: clauses of Brightline's fictional information-security policy. |
| Precedents (5) | Fictional: *Apex Data v. Mehra* (2019), *Orion v. Kapoor* (2016), *Iyer* (2018), *Zenith* (2021), *Northstar v. Bhatia* (2020). |
| Claim | `f_leak`: the fact the plaintiff must finally prove. |

Two more cases use the same format: `novatech_leak_badge.json` (the same case plus a badge log that only an investigation can find, which exercises the adjournment path) and `ardent_vendor_fraud.json` (a fake-vendor fraud at Ardent Foods).

---

## 3. The 11 steps

`main.py` builds a `Pipeline` (`src/simulator/pipeline.py`) and calls `run()`. Each step prints to the console and is written to `outputs/pipeline_report.md`.

### Step 1. Input
`case_loader.load_case()` reads the JSON into the dataclasses of `dispute_schema.py` (`FictionalDispute`, `Fact`, `Witness`, `Evidence`, `Argument`, `Precedent`). Result: 4 facts, 5 witnesses, 10 evidence items, 4 arguments.

### Step 2. Structure (Module 1, graph search)
`DisputeGraph` turns the case into a graph of witnesses, evidence, facts and arguments (23 nodes, 35 links). BFS over it answers "which evidence bears on this fact?" and "how is this witness connected to this argument?". It also records the exclusive group `g_location = f_present, f_remote`.

### Step 3. Evidence linking (Module 4, NLU)
`EvidenceLinker` reads each evidence description and each witness statement, and proposes which fact the item supports and which it contradicts. Rules (a lexicon and cue words) give one reading, and the LLM, if present, gives another. **A link only changes when the LLM and the rules agree.** Otherwise the case file's link is kept, and disagreements are flagged for a human. `StatementExtractor` also measures how sure each witness sounds ("I think it was Ravi, I'm fairly sure" gets certainty 0.5) and spots hearsay ("Someone told me..." is marked not first-hand). `extract_counterarguments` finds retractions and contradictions in the testimony. For example, Meena's "I never saw his face" attacks `p1`, and Karan's "I fell asleep on the sofa around ten" attacks `d1`.

In this run, 9 of 10 readings agree with the case file and no link was changed.

### Step 4. Admissibility (Module 1, CSP)
`AdmissibilityCSP` treats each evidence item as a variable with domain {admit, exclude}. An item is admitted only if it passes every constraint:

| Constraint | An item fails it when... |
|---|---|
| Relevance | it supports or contradicts no fact |
| Source | it has no witness who gives it (testimony), or no witness or custodian (records) |
| Authenticity | it is a digital, physical or document item with authenticity below 0.4 |
| Electronic-record certificate | it is a digital record or document without a certificate (s.63 BSA, old s.65B) |
| Hearsay | it is testimony the witness did not perceive first-hand |
| Competence | it is testimony from a witness with reliability below 0.3 |
| Privilege | it is marked privileged, or is a document mentioning an attorney, lawyer or privileged advice |
| Procedure | it was not lawfully obtained or not disclosed before the hearing |
| Contents of document (binary) | it is an oral account of a document that itself fails a constraint (s.54 BSA) |

When an item is excluded at the hearing, the judge cites an authority found by searching the knowledge base for that ground (`GROUND_QUERIES` in `hearing.py`), so the cited section comes from retrieval, not from a fixed table.

The last constraint links two variables: Arjun's account of the email (`e_arjun_email`) can only be admitted if the email (`e_email`) is. Excluding the screenshot therefore excludes the oral account too, the way arc consistency propagates. Bias is deliberately **not** a constraint, because a biased witness is still competent. Bias lowers weight in Module 3 instead.

Result: 6 admitted, 4 excluded (e_email: Authenticity + Certificate; e_arjun_email: Contents of document; e_tip: Hearsay + Competence; e_memo: Privilege).

### Step 5. Law (knowledge base + Module 3)
For each argument, `retrieve_precedents` searches the knowledge base. With ChromaDB available, `HybridRetriever` merges vector search over the judgments with TF-IDF over the 15 supplementary authorities. The case's own fictional rules and precedents are always considered too (up to 2 per argument, minimum relevance 0.25). `LegalUncertaintyEvaluator` then turns the retrieved authorities into a **legal certainty** with noisy-OR. Each authority with relevance of at least 0.25 contributes its relevance times a type weight (statute or setting rule 0.9, case 0.8). The best authority counts fully and each further one counts half. The total is capped at 95%, and each authority that favours the other side cuts it by a factor of (1 − 0.5 × weight × relevance). An argument with nothing relevant gets 10%.

| Argument | Top authority | Legal certainty (local KB) | (Chroma + Gemma run) |
|---|---|---|---|
| p1 | IT Act s.43 | 61.3% | |
| p2 | IT Act s.72A | 75.2% | |
| p3 | IT Act s.66 | 64.1% | 64.4% |
| d1 | IT Act s.66C | 50.6% | 57.5% |

`detect_counters` finds which arguments answer each other (here `d1` counters `p1`).

### Step 6. Burden of proof
The plaintiff must establish every fact its arguments need (`f_access`, `f_present`, `f_leak`). The defence must prevent each of those from being proven, or establish its own fact (`f_remote`). These become the planning goals.

### Step 7. Planning (Module 2)
`LegalPlanner` runs breadth-first search over STRIPS-style actions: InterviewWitness, ObtainRecord, VerifyEvidence, VerifyTimestamp, PresentExhibit, RaiseObjection, CrossExamine, RequestClarification, CheckPrecedent, MakeArgument and EstablishFact. Each action has preconditions and effects on a `PlanState`. A `CourtBelief` oracle (the Bayesian network from Module 3) says what the court would believe after each step, so a goal "Establish(f)" is reached only when the belief in f gets to 70%.

| Side | Goal | Plan found |
|---|---|---|
| Plaintiff | Establish(f_access) | InterviewWitness(w_it) → VerifyEvidence(e_logs) → VerifyTimestamp(e_logs) → PresentExhibit(e_logs) → EstablishFact(f_access) |
| Plaintiff | Establish(f_present) | none (best reachable 60.2%) |
| Plaintiff | Establish(f_leak) | none (best reachable 66.5%) |
| Defendant | PreventProof(f_access) | none (best reachable 74.5%) |
| Defendant | PreventProof(f_present) | InterviewWitness(w_it) → VerifyEvidence(e_vpn) → VerifyTimestamp(e_vpn) → PresentExhibit(e_vpn) |
| Defendant | PreventProof(f_leak) | RaiseObjection on e_email, e_arjun_email, e_tip, e_memo |
| Defendant | Establish(f_remote) | none (best reachable 56.9%) |

"none" is a real result, not a failure. It means no sequence of legal actions can push that fact past the threshold with the evidence that exists. That is why the plaintiff's final claim ends up unproven.

`execute_with_replanning` re-plans when the world changes mid-hearing. Two events are modelled: `EvidenceRuledInadmissible` and `WitnessChangesStory`. Three re-planning events happened in this run.

### Step 8. The hearing (Module 5, using Modules 1–4)
`Hearing.run()` stages a full hearing with these agents:

- **Judge Rao** rules on objections using the CSP, and gives the judgment.
- **Ms. Shah** (plaintiff counsel) and **Mr. Menon** (defence counsel) present evidence, object and cross-examine.
- **Witnesses**: Priya, Meena, Arjun, Karan. Each knows only their own statement.
- **Inspector Iyer** is the court-appointed investigator.

The phases are Opening, Plaintiff case, Defendant case, Court investigation, Arguments, Closing and Judgment, plus an adjourned session if the court orders more investigation. Each decision inside the hearing comes from a module:

| Decision | Made by |
|---|---|
| Which argument to open with, and the expected exchange | `LegalMinimax`, depth 3, alpha-beta, belief scoring: p3 → d1 → p1 (score +0.175) |
| Which exhibits to lead with | `EvidenceMinimax`, 2 lead exhibits each: P:e_logs → D:e_vpn → P:e_cctv → D:e_alibi |
| Whether to object, and the ruling | the admissibility CSP |
| Whom to cross-examine, and on what ground | the planner's impeachment rules (bias ≥ 0.5 or opportunity to observe < 0.6) |
| What the court believes after each exhibit or concession | the Bayesian network |
| What to investigate when a fact is unresolved | RL investigator + timeline conflicts from the dispute graph |
| Which law to cite | knowledge-base retrieval |

Belief changes during the hearing:

| Event | Change |
|---|---|
| e_logs admitted | f_access 50.0% → 74.5%; f_leak 47.2% → 60.5% |
| e_cctv admitted | f_present 50.0% → 71.9% |
| e_guard admitted | f_present 71.9% → 81.2% |
| Meena concedes she never saw his face | f_present 81.2% → 77.7% |
| e_arjun admitted | f_leak 64.5% → 68.8% |
| Arjun impeached (rival for promotion) | f_leak 68.8% → 66.7% |
| e_vpn admitted | f_present 77.7% → 56.1%; f_remote 22.3% → 43.9% |
| e_alibi admitted | f_present 56.1% → 46.9% |
| Karan impeached (fell asleep at ten) | f_present 46.9% → 55.0%; f_remote 53.1% → 45.0% |

### Step 9. Investigation (Module 4 RL + Module 1 graph)
`timeline_conflicts` finds events that can't both be true given 30 minutes of travel: e_vpn vs e_guard (8 min apart) and e_guard vs e_alibi (0 min). For each unresolved fact, a Q-learning agent (`InvestigationEnv` + `QLearningInvestigator`, 3000 episodes) learns which inquiries would move the belief. Here every learned path ends with `Conclude` almost at once (for example, ExamineLegalIssue_p1 → Conclude). The investigator correctly sees that nothing left in the record would settle the facts, so no adjournment is ordered. In `novatech_leak_badge.json` it learns Inspect_e_badge → Conclude, the court adjourns to obtain the badge log, and at the adjourned hearing f_present rises from 55.0% to 77.5% and f_leak from 63.5% to 66.7%.

### Step 10. Fact decisions
A fact is **accepted** at or above the threshold (70% for a serious allegation), **rejected** at or below 30%, and **unresolved** in between.

| Fact | Belief | Decision |
|---|---|---|
| f_access | 74.5% | accepted |
| f_present | 55.0% | unresolved |
| f_remote | 45.0% | unresolved |
| f_leak | 63.5% | unresolved |

### Step 11. Judgment
Judge Rao gives the findings, lists the excluded items, names each side's strongest argument and its main weakness (with a supporting precedent), and applies the standard. Here the final claim `f_leak` is 63.5%: 53.3% from its own evidence, raised by the facts it depends on (f_access 74.5%, f_present 55.0%) through Jeffrey's rule. It is below 70%, so **the claim is not established**.

With an LLM, `main.py` then asks the model to write its own reasoned judgment from the same findings (`llm_judgment.md`). The text is checked for unknown ids, invented percentages, the wrong verdict, misspelt party names, placeholders, wrong exclusion reasons and the wrong standard of proof. If a check fails, the model gets the list of problems and rewrites, up to 2 more times.

---

## 4. How belief is computed (Module 3)

The Bayesian network in `bayesian_model.py` works in odds:

1. Each admitted item has a base reliability = authenticity × (1 − witness bias, for testimony) × opportunity to observe × memory decay `e^(-0.005·days)`. An impeached testimony counts half.
2. Testimony is adjusted for consistency: +10% for each agreeing item from a different source (up to 3), and −20% for each contradicting item (up to 2) unless a non-testimonial item backs the witness.
3. The likelihood ratio is LR = (0.5 + 0.3·r) / (0.5 − 0.3·r) for reliability r, which runs from 1 (r = 0, pure noise) to 4 (r = 1, P(E|true) = 0.8 and P(E|false) = 0.2). Supporting items multiply the odds, and contradicting items divide them.
4. Facts in an exclusive group are normalised against each other (f_present + f_remote = 100%).
5. A fact that depends on others (`f_leak`) is updated with Jeffrey's rule from its parents' beliefs: f_access (×2.5 if true, ×0.2 if false) and f_present (×1.8 / ×0.8).

Legal certainty (how well the law supports an argument) is kept separate from factual confidence (how well the facts are proven). The judgment reports both: "facts 63.5%, law 64.1%".

---

## 5. Where the LLM fits (Module 5)

```
 Modules 1–4 compute the move ──► hearing.py builds a grounded DRAFT with the ids it relies on
                                          │
                              LLM available? ── no ──► the draft is spoken
                                          │ yes
                                          ▼
               chat_json(system, {task, context, draft, allowed_ids}) ── up to 2 attempts
                                          │
                     check_grounding(text, cites, allowed ids, witness knowledge, draft)
                        • cites only ids the draft itself relies on
                        • no times the witness doesn't know
                        • no percentages the modules didn't produce, none dropped
                        • no extra "not / never / no" (meaning flip)
                        • keeps at least 50% of the draft's key words
                                          │
                       passes ──► the LLM's wording is spoken (marked "(LLM)" on the console)
                       fails  ──► the draft is spoken, and the reasons are logged
```

This is why the hearing always reaches the same verdict with or without the LLM, and why a weak or misbehaving model can only make the transcript less fluent, never wrong. Every call, raw answer and verdict is logged in `outputs/llm_calls.jsonl`. The per-line outcome is in `end_to_end_log.md` and `run_audit.json`.

The LLM is also used in two other places. In step 3 it is the second opinion on evidence links, and a link changes only when it agrees with the rules. After step 11 it writes the free-text judgment.

### Choice of model
The default in the code is `llama3.2` (3B). For better English we ran `gemma4:12b` (Q4, about 8 GB of VRAM) through Ollama on the group GPU server, because it is free, fits next to the other jobs on the 48 GB card, and runs at about 45–50 tokens per second there. Three things had to change for Gemma to work. They are now in the code:

| Problem seen | Cause | Fix (in `llm.py` / `nlu.py` / `hearing.py`) |
|---|---|---|
| One answer ran to 4,470 tokens; step 3 crawled | Gemma 4 "thinks" before answering | `"think": False` in every request, and a cap of 800 tokens for JSON answers |
| Almost every hearing line said "Model rewordings rejected: not valid JSON" | The server copy still let Gemma think, so the 800 tokens ran out before the JSON. Some replies also came wrapped in extra text | thinking off; `chat_json` now extracts the outermost `{...}` if the reply isn't pure JSON |
| `TypeError: unhashable type: 'list'` in step 3 | Gemma answered `"supports": ["f_present"]` instead of `"f_present"` | `nlu.py` accepts a one-item list and treats anything else as invalid (falls back to the case file); `AttributeError` is also caught |
| (prevented) a crash on `"cites": null` | a non-list `cites` | `hearing.py` only reads `cites` when it is a list |

---

## 6. What `main.py` adds after the pipeline

Unless `--skip-analysis` is given, `main.py` reruns each module on a fresh copy of the case and writes `results.md`:

- **Module 4 NLU**: every sentence of every statement with its fact, direction, times, hedge score and first-hand flag (the NLU drafts match the hand-coded testimony on 5/5 items), plus the proposed evidence links.
- **Module 1**: CSP verdicts with all failed constraints, evidence categories, minimax lines under both scorings, BFS paths and timeline conflicts.
- **Phase 2**: authorities retrieved for each argument with relevance scores.
- **Module 3**: the reliability, likelihood ratio and posterior of each item and fact.
- **Module 2**: the plans, plus two re-planning scenarios (evidence ruled inadmissible; a witness changes story).
- **Module 4 RL**: learned investigation paths for f_access, f_leak and f_present over seeds 0–2.
- **Module 5**: a hearing summary.

---

## 7. Running it

| Where | Command | Time |
|---|---|---|
| Any machine, no LLM | `python main.py --llm rule --no-chroma` | about 20 s |
| GPU server, ChromaDB + Gemma | `python main.py --llm ollama --model gemma4:12b` | a few minutes, almost all of it LLM calls |
| Tests | `python -m unittest tests.test_simulator` | 42 tests (2 skipped without ChromaDB) |

The GPU server setup, step by step, is in [END_TO_END_RUN.md](END_TO_END_RUN.md).
