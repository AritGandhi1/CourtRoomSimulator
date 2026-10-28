# File-by-file guide

Every file in the project, what it does, and its main classes, functions and constants, as they are in the code on 27 October 2026. Line counts are from that version. For how the pieces work together, read [PROJECT_WALKTHROUGH.md](PROJECT_WALKTHROUGH.md) first.

The project has three parts:

1. **The simulator**: `main.py`, `src/simulator/` (13 files), `cases/`, `knowledge_base/`, `tests/`. It uses the Python standard library only. ChromaDB and Ollama are optional.
2. **The RAG layer** that builds and checks `chroma_db/`: `build_vector_store.py`, `add_authorities_to_chroma.py`, `test_retrieval.py`, `src/utils/rag_loaders.py`, `setup_bare_acts.py`.
3. **The corpus pipeline** that scraped and stored the Supreme Court judgments: `download*.py`, `extract.py`, `normalize_judgments.py`, `sync_s3*.py` and others.

---

## Part 1. The simulator

### `main.py` (460 lines): the end-to-end runner

This is the file you run. It parses the flags, picks the knowledge base and the LLM, runs the 11-step pipeline, writes the outputs, and then (unless `--skip-analysis`) analyses each module on its own into `results.md`.

| Piece | What it does |
|---|---|
| `main(argv)` | Parses the flags (see the README table). Sets the threshold: 70% for `--standard serious` (default), 50% for `civil`, or `--threshold`. Picks the retriever (`LocalRetriever` with `--no-chroma`, else `get_retriever`) and the LLM (`get_llm`). Runs `Pipeline(...).run()`. Writes `pipeline_report.md`, `hearing_transcript.md`, `run_audit.json`, `llm_judgment.md`, `llm_calls.jsonl` and `end_to_end_log.md`, then the per-module analysis into `results.md`. |
| `fresh(case_path, retriever, ...)` / `prepare(d, ...)` | Load an untouched copy of the case, link evidence, retrieve authorities. Each analysis section starts from a fresh copy so modules don't affect each other. |
| `write_llm_opinion(pipe, llm, out)` | Gives the LLM the computed findings (facts with beliefs, admitted and excluded items with reasons, arguments with fact and law scores, authorities, verdict) and asks it to write a 400–600 word judgment as Judge Rao. `problems(text)` checks the result for unknown ids, invented percentages, the wrong verdict, misspelt case or party names, `[insert ...]` placeholders, wrong exclusion reasons, a wrong standard of proof, and length under 150 words. On problems, the model is shown its draft and the list and rewrites it, up to `JUDGMENT_RETRIES = 2` more times. The attempt with the fewest problems is saved unchanged, with the checks listed under it. |
| `GROUND_REASON` | Plain-English reason and key words for each exclusion ground (used to brief the LLM and to check its text). |
| `WRONG_REASONS` | Reasons llama3.2 used to invent ("relevance", "lack of evidence", "credibility"...). They count as wrong unless they are the real ground. |
| `write_end_to_end_log(...)` | Writes `end_to_end_log.md`: the command, the knowledge base, the LLM, time per step, the evidence-link table, and for each hearing line whether the LLM wording or the draft was used and why. |

### `src/simulator/pipeline.py` (257 lines): the 11 steps

| Piece | What it does |
|---|---|
| `StepResult` | Number, title, Markdown lines and data for one step. |
| `Pipeline.__init__` | Holds the case path, retriever, LLM, threshold, RL episodes, whether to use proposed links, `from_text`, and the standard label. |
| `step_input` (1) | `load_case`, and counts facts, witnesses, evidence and arguments. |
| `step_structure` (2) | Builds a `DisputeGraph` and lists the exclusive groups. |
| `step_links` (3) | `EvidenceLinker.propose()` / `apply()`, optional `apply_statement_nlu`, hedges and hearsay from `StatementExtractor`, counterarguments from `extract_counterarguments`. |
| `step_admissibility` (4) | `JudgeAgent("Rao").preside_over_admissibility()`, the CSP verdict table. |
| `step_law` (5) | `retrieve_precedents`, `LegalUncertaintyEvaluator.evaluate_arguments`, `detect_counters`, and the elements NLU reads out of each fictional setting rule. |
| `burden_of_proof` / `step_burden` (6) | The plaintiff must establish every fact its arguments need. The defence must prevent those, or establish its own facts. Returns `Goal`s. |
| `step_planning` (7) | One `LegalPlanner.find_plan(goal)` per goal. Prints "none (best reachable X%)" when no plan reaches the threshold. |
| `step_hearing` (8–11) | Runs `Hearing(...).run()`, then reports step 8 (minimax line, rulings, re-plans, belief changes), step 9 (timeline clashes, RL paths, adjournment), step 10 (accepted ≥ threshold, rejected ≤ 1 − threshold, otherwise unresolved) and step 11 (the judgment, with the first judgment and belief changes if the court adjourned). |
| `run()` / `report_markdown()` | Runs steps 1–11 in order and renders `pipeline_report.md`. |

### `src/simulator/dispute_schema.py` (175 lines): the data model

Plain dataclasses shared by every module.

| Class | Key fields |
|---|---|
| `Witness` | `id`, `name`, `reliability_score` (competence, used by the CSP), `hidden_knowledge` (all a witness agent may say), `bias_score` 0–1, `side`, `statement` (NLU input), `appears_in_court`, `concessions` |
| `Concession` | `trigger` ("cross" or "clarify"), `text`, `evidence_id`, `changes` (for example `{"opportunity_to_observe_score": 0.3}`) |
| `Evidence` | `type` (Testimony / Document / Digital / Physical), `description`, `authenticity_score`, `supports_fact`, `contradicts_fact`, `source_witness_id`, `persuasiveness_score`, `time_elapsed_days`, `opportunity_to_observe_score`, CSP inputs (`custodian`, `first_hand`, `privileged`, `lawfully_obtained`, `disclosed_before_hearing`, `has_certificate`, `proves_contents_of`), `offered_by`, timeline data (`event_time`, `location`, `subject`), `impeached`, `is_admissible`, `exclusion_reason` |
| `Fact` | `prior_probability` (0.5), `current_probability`, `exclusive_group`, `depends_on` (`[{"fact", "if_true", "if_false"}]` likelihood ratios) |
| `Precedent` | A retrieved authority: `kind` (statute / case / setting_rule / fictional_case), `citation`, `text`, `relevance` 0–1, `source` (chroma / local / case), `favours`, `elements` |
| `Argument` | `side`, `claim`, `supported_by_evidence_ids`, `fact_ids`, `legal_issue` (the retrieval query), `legal_certainty_score`, `retrieved`, `counters_detected` |
| `FictionalDispute` | Everything above plus `parties`, `case_authorities` and `claim_id` (the final claim). Helpers: `evidence_by_id`, `fact_by_id`, `witness_by_id`, `argument_facts` (each fact counted once), `generate_mermaid_graph`. |

`EVIDENCE_TYPES = ("Testimony", "Document", "Digital", "Physical")`.

### `src/simulator/case_loader.py` (39 lines)

`load_case(path)` reads a case JSON and returns a fresh `FictionalDispute` through `dispute_from_dict`. Call it again whenever you need an untouched copy. `DEFAULT_CASE` points to `cases/novatech_leak.json`.

### `src/simulator/judge_agent.py` (140 lines): Module 1, admissibility CSP

| Piece | What it does |
|---|---|
| `AdmissibilityCSP` | One variable per evidence item, domain {admit, exclude}. Nine constraints, all checked so the judge can cite every failed ground: Relevance, Source, Authenticity (≥ 0.4 for non-testimony), Electronic-record certificate (digital and document items), Hearsay (testimony must be first-hand), Competence (witness reliability ≥ 0.3), Privilege (flag, or `PRIVILEGE_KEYWORDS` in a document), Procedure (lawfully obtained and disclosed), and the binary **Contents of document** (an oral account of a document stands or falls with the document, checked recursively). Bias is not a constraint unless `bias_threshold` is passed for experiments. |
| `failed_constraints(ev)` / `evaluate_evidence()` | The failed grounds for one item / `{id: (admissible, reasons)}` for all of them. |
| `JudgeAgent.preside_over_admissibility` | Runs the CSP and sets `is_admissible` and `exclusion_reason` on every item. |
| `JudgeAgent.rule_on_objection` | Returns (sustained, grounds). An objection is sustained only if the CSP excludes the item. |

### `src/simulator/adversarial_search.py` (271 lines): Module 1, adversarial search

| Piece | What it does |
|---|---|
| `categorize_evidence` | Sorts items into persuasive only, admissible only, and both. |
| `detect_counters` | Argument A counters argument B (other side) when A's admissible evidence pushes one of B's facts the other way. Here: d1 ↔ p1. |
| `LegalMinimax(dispute, scoring)` | Minimax with alpha-beta over which argument each side plays. The plaintiff maximises. `scoring="persuasion"` sums the persuasiveness of admissible evidence. `scoring="belief"` uses P(all facts) × legal certainty from Module 3. A defence argument that directly counters a played plaintiff argument counts double. Scores are rounded to `SCORE_DECIMALS = 6` so float noise can't break ties. `principal_variation` returns the whole expected exchange (p3 → d1 → p1). |
| `EvidenceMinimax(dispute, budget=2)` | Minimax over which admissible exhibits each side leads with (at most 2 each, or pass). A position's value is the plaintiff's best argument minus the defence's best, using the Bayesian posterior given the items presented. `best_order` gives the sequence (P:e_logs → D:e_vpn → P:e_cctv → D:e_alibi). |

### `src/simulator/dispute_graph.py` (166 lines): Module 1, graph search

| Piece | What it does |
|---|---|
| `DisputeGraph` | Nodes for witnesses, evidence, facts and arguments, plus the authorities they cite, joined by labelled links (provides, supports, contradicts, excludes, used_by, needs, counters, cites; each also stored in reverse). `shortest_path` (BFS), `evidence_for_fact` (including evidence about the rival outcome), `reachable(node, kinds, max_hops)`. |
| `timeline_conflicts(dispute)` | Pairs of items that put the same person in two different places with less than `TRAVEL_MINUTES = 30` between them. Here: e_vpn vs e_guard (8 min) and e_guard vs e_alibi (0 min). |
| `events_near(dispute, time, minutes)` | Events close to a given time, across witnesses. |

### `src/simulator/bayesian_model.py` (398 lines): Module 3, uncertainty

| Constant | Value | Meaning |
|---|---|---|
| `P_E_GIVEN_TRUE` / `P_E_GIVEN_FALSE` | 0.8 / 0.2 | A perfectly reliable item pointing at a true / false fact |
| `DECAY_CONSTANT` | 0.005 | Memory fades as e^(−0.005·days) |
| `IMPEACHMENT_FACTOR` | 0.5 | Successful cross-examination halves a testimony's weight |
| `CORROBORATION_BONUS` | 0.10 | Per agreeing item from another source (max 3) |
| `CONTRADICTION_PENALTY` | 0.20 | Per contradicting item (max 2), unless a non-testimonial item backs the witness |

| Piece | What it does |
|---|---|
| `BayesianBeliefNetwork(dispute, admissible_only, evidence_ids)` | `variables()` groups exclusive facts into one variable. `base_reliability` = authenticity × (1 − bias) × opportunity × decay × impeachment. `consistency_factor` applies corroboration and contradiction. `likelihood_ratio(r)` = (0.5 + 0.3r) / (0.5 − 0.3r). `compute()` multiplies odds per variable, normalises exclusive groups, then `_apply_dependencies` uses Jeffrey's rule for facts that depend on others (f_leak on f_access and f_present). `update_beliefs`, `introduce_evidence` (one item at a time, used in the hearing) and `refresh` (after an impeachment or concession). |
| `LegalUncertaintyEvaluator` | Legal certainty from retrieval: noisy-OR over authorities with relevance ≥ `MIN_RELEVANCE = 0.25`, weighted by `AUTHORITY_WEIGHT` (statute and setting rule 0.9, case and fictional case 0.8); the best counts fully, the rest half; capped at `CAP = 0.95`; each authority favouring the other side multiplies by (1 − `ADVERSE_FACTOR` 0.5 × weight × relevance). With nothing retrieved, it falls back to counting precedents. |
| `argument_factual_confidence` | P(every fact the argument needs is true). |
| `playable_arguments` | An argument stays in play only while at least one of its items is admissible (p2 is withdrawn in the NovaTech hearing). |
| `generate_confidence_report` | One row per argument with factual and legal scores. |

### `src/simulator/planner.py` (496 lines): Module 2, planning

| Piece | What it does |
|---|---|
| Constants | `DEFAULT_THRESHOLD = 0.7`, `IMPEACHMENT_BIAS = 0.5` (bias at or above this is a ground for cross-examination), `IMPEACHMENT_OPPORTUNITY = 0.6` (opportunity below this is a ground too) |
| `PlanState` | Immutable sets of propositions (interviewed, obtained, verified, presented, objected, established...). |
| `CourtBelief` | Runs the Bayesian network on a plan state and caches the result, so the planner knows what the court would believe after a sequence of actions. |
| Actions (`Action` subclasses) | `InterviewWitness`, `ObtainRecord` (records with a custodian), `VerifyEvidence`, `VerifyTimestamp` (digital records), `PresentExhibit`, `RaiseObjection` (sustained only if the CSP excludes the item), `CrossExamine` (on bias or poor opportunity), `RequestClarification`, `CheckPrecedent`, `MakeArgument`, `EstablishFact` (only when the belief, given the whole record, reaches the threshold). Each has `check_preconditions` and `apply_effects`. |
| `Goal` | `establish` or `prevent` a fact. |
| `LegalPlanner(dispute, side, threshold)` | `find_plan(goal, start_state)` is breadth-first search for the shortest plan. `best_seen` records the best belief reached when no plan exists. `execute_with_replanning(goal, events)` runs a plan step by step and re-plans when an event fires. |
| Events | `EvidenceRuledInadmissible`, `WitnessChangesStory` (a concession enters the record whatever the plan does). |
| `other_side(side)` | Plaintiff ↔ Defendant. |

### `src/simulator/rl_agent.py` (311 lines): Module 4, reinforcement learning

| Piece | What it does |
|---|---|
| Reward constants | Costs: `STEP_COST` 1, `INTERVIEW_COST` 3, `INSPECT_COST` 2, `CONTRADICTION_COST` 3, `LEGAL_COST` 2. Penalties: `REDUNDANT_PENALTY` 10, `INVALID_PENALTY` 15, `INADMISSIBLE_PENALTY` 10, `IRRELEVANT_PENALTY` 1. Bonuses: `CONTRADICTION_BONUS` 5, `PROGRESS_BONUS` 3, `LEGAL_BONUS` 10. Terminal reward scale `CONCLUDE_SCALE` 50. |
| `InvestigationEnv(dispute, target_fact_id, objective, ...)` | Actions: `Interview_<witness>`, `Inspect_<evidence>`, `InvestigateContradiction_<fact>`, `ExamineLegalIssue_<argument>`, `Conclude`. The state is the set of interviewed witnesses, inspected items and flags. Belief moves only on admissible evidence. `objective="advocate"` rewards raising P(target); `"neutral"` (the court investigator) rewards a confident answer either way. `valid_actions()` filters out actions whose prerequisites don't hold. |
| `QLearningInvestigator` | Tabular Q-learning (alpha, gamma 0.9, epsilon-greedy with decay). |
| `train(env, episodes=3000, max_steps=12, seed=0)` | Training loop (alpha 0.2, epsilon decay 0.998). |
| `greedy_rollout(env, agent)` | Runs the learned policy: (actions, total reward, final P). |

### `src/simulator/nlu.py` (428 lines): Module 4, language understanding

| Piece | What it does |
|---|---|
| Patterns | `HEDGES` (for example "I think" → 0.5 certainty), `HEARSAY` ("someone told me", "I heard", "apparently"...), `RECORD_CUES`, `LEXICON` (words that point at each kind of fact), `INABILITY` ("can't say", "fell asleep"...), `RULE_CONDITIONS`, `NUMBER_WORDS`. |
| `extract_times`, `extract_days_ago` | "23:40", "half eleven" → 23:30, "two months ago" → days. |
| `Claim` / `StatementExtractor` | Splits a statement into sentences and gives each a fact, direction, times, hedge score and first-hand flag. `_llm_refine` asks the LLM to label each sentence and keeps a label only if it names a real fact (any malformed answer, including `TypeError`, `KeyError`, `ValueError`, `IndexError` or `AttributeError`, is counted as rejected). `draft_testimony` builds a testimony item from the strongest first-person claim. |
| `compare_with_case` | Checks the NLU drafts against the hand-coded testimony (5/5 match on NovaTech). |
| `EvidenceLinker(dispute, llm)` | `propose()` gives one row per item: the case file's link, the rules' reading, the LLM's reading (`_ask_llm`), the link in use, and a flag. A link changes only when the LLM and the rules agree. `_complete` makes "supports f_present" also mean "contradicts f_remote" for exclusive pairs. **Gemma fix:** `_ask_llm` accepts `["f_x"]` (a one-item list) as `"f_x"` and treats any other non-string as invalid, so the case-file link is kept. `apply()` writes the links into the dispute. |
| `apply_statement_nlu` | `--from-text`: rebuild testimony links, hedges and hearsay flags from the statements. |
| `extract_counterarguments` | Retractions and contradictions in testimony, and which argument they attack. |
| `extract_rule_elements` | Reads a legal text (a policy clause, statute or precedent) and lists the facts and other conditions it requires. |

### `src/simulator/legal_kb.py` (293 lines): Phase 2, knowledge base

| Piece | What it does |
|---|---|
| `LocalRetriever` | TF-IDF over `knowledge_base/supplementary_authorities.json` (or any list of documents). No packages needed. |
| `ChromaRetriever` | Vector search on `chroma_db/` (collection `legal_corpus`, embeddings `all-MiniLM-L6-v2`). Needs `langchain-chroma`, `langchain-huggingface` and `sentence-transformers`. `_case_citation` pulls a readable case title out of a Supreme Court paragraph. |
| `ChromaKeywordRetriever` | Fallback when the packages are missing: BM25 keyword search on Chroma's built-in SQLite FTS5 index (`embedding_fulltext_search`), read-only. Scores are scaled by 0.8 to stay comparable. |
| `HybridRetriever` | Merges several retrievers, keeps the best score per document, and returns the top k. |
| `find_chroma_dir` / `get_retriever(chroma_dir)` | Find `chroma.sqlite3` (accepting one nested `chroma_db/chroma_db`), and build vector + local, keyword + local, or local only. Also reads `LEGAL_CHROMA_DIR`. Prints which one it used (`[KB] Using ChromaDB at ... (vector search) plus the local authorities file.`). |
| `case_retriever` / `with_case_authorities` | Index the case file's fictional rules and precedents, and always add up to `CASE_AUTHORITIES_PER_ARGUMENT = 2` of them with relevance ≥ `MIN_CASE_RELEVANCE = 0.25`. |
| `retrieve_precedents(dispute, retriever)` | Fills each argument's `retrieved` list from its `legal_issue`. |
| `authorities_for(...)` | Small helper the hearing uses to cite the rule behind an objection or impeachment. |

### `src/simulator/llm.py` (185 lines): the free local LLM

| Piece | What it does |
|---|---|
| `DEFAULT_HOST` / `DEFAULT_MODEL` | From `OLLAMA_HOST` (else `http://localhost:11434`) and `LEGAL_SIM_MODEL` (else `llama3.2`). |
| `OllamaLLM.available()` | Asks `/api/tags`. If the requested model isn't installed, it uses the first installed one. |
| `OllamaLLM._post(...)` | One `/api/chat` request with `"stream": False`, **`"think": False`** (Gemma fix), `temperature` and `seed: 7`. JSON mode adds `"format": "json"` and **caps the answer at `num_predict = 800`** (Gemma fix). Every call is logged (`n`, `purpose`, `system`, `user`, `raw`, `seconds`, `verdict`). Errors become `<error: Name>`. Timeout 120 s. |
| `chat_json(system, user)` | Returns a dict or None. **Gemma fix:** if the reply isn't pure JSON, it extracts the outermost `{...}` and tries again. |
| `chat_text(system, user)` | Free text for the written judgment: up to 1500 tokens, 1200 s timeout (long answers on a CPU are slow). |
| `mark(verdict)` | Records what the caller did with the last answer (accepted, or rejected and why). |
| `get_llm(mode, model)` | `auto` (Ollama if it answers, else None), `ollama` (required, a clear error if not running) or `rule` (None). |
| `ID_PATTERN`, `TIME_PATTERN`, `PERCENT_PATTERN`, `ids_in_text`, `content_words` | Find ids (`e_…`, `f_…`, `w_…`, `p1`, `d1`, `itact_s…`, `bsa_s…`, `sc_…`, `prec_…`, `rule_…`), times and percentages in text. |
| `check_grounding(text, cites, allowed_ids, knowledge, draft, min_overlap, keep_numbers)` | The guard on every LLM line. Rejects extra negations, keeping less than `min_overlap` of the draft's key words, dropped or invented percentages, ids outside `allowed_ids`, times a witness doesn't know, and empty text. Returns (ok, problems). |

### `src/simulator/hearing.py` (713 lines): Module 5, the multi-agent hearing

| Piece | What it does |
|---|---|
| `GROUND_QUERIES` | The knowledge-base query used to find the authority for each exclusion ground. |
| `Utterance` | phase, speaker, role, text, cites, `via_llm`, `rejected` reasons, draft. |
| `Agent(name, role, hearing, knowledge)` | `say(draft, cites, instruction, context, allowed)`: if there is an LLM, asks it (2 attempts) to reword the draft in this agent's voice as `{"text", "cites"}`, and accepts the wording only if `check_grounding` passes with `MIN_OVERLAP = 0.5`. Otherwise the draft is spoken. **Gemma fix:** `cites` is read only when it is a list. A witness's `knowledge` is their `hidden_knowledge`, so they can't invent times. |
| `Hearing.__init__` | Builds the agents (Judge Rao, Ms. Shah, Mr. Menon, each witness, Inspector Iyer), the Bayesian network, the planner per side, minimax and evidence minimax. |
| `tender`, `examine`, `cross_examine`, `re_examine` | Present an exhibit (the other side objects if its planner says so, and the judge rules with the CSP and cites a retrieved authority); examination-in-chief; cross-examination on the planner's grounds, which may draw out a concession and impeach the item; re-examination to clarify. Each step updates and records the beliefs. |
| `opening`, `case_for(side)` | Opening statements in minimax order, then each side's case in evidence-minimax order. |
| `investigate` | Timeline conflicts plus the RL investigator on each unresolved fact. Decides whether to adjourn and for which items. |
| `arguments_phase`, `closing` | Arguments ordered by minimax on the live beliefs, each answer naming the opponent's weak point (`_weak_point`) with a supporting precedent; closings from `_strength_and_weakness`. |
| `judgment` | Findings, exclusions, each side's strongest argument and weakness, the final claim with dependencies, the standard and the decision. |
| `adjourned_session` | The "later hearing": admits what the investigator obtained, both sides re-plan, and a new judgment is given. |
| `run()`, `audit()`, `transcript_markdown()` | Runs all phases. `audit()` returns every line with draft, final text, `via_llm` and rejection reasons (into `run_audit.json`). `transcript_markdown()` writes `hearing_transcript.md`. |

---

## Part 2. Data, cases and tests

| File | What it is |
|---|---|
| `cases/novatech_leak.json` | The demo case: 4 facts, 5 witnesses, 10 evidence items, 4 arguments, 2 policy clauses, 5 fictional precedents, claim `f_leak`. |
| `cases/novatech_leak_badge.json` | The same case with an 11th item, `e_badge` (badge-access log), that neither side has looked at. The RL investigator finds it, the court adjourns, and f_present rises from 55.0% to 77.5%. |
| `cases/ardent_vendor_fraud.json` | A second domain: a fake-vendor fraud at Ardent Foods. |
| `knowledge_base/supplementary_authorities.json` | 15 authorities: IT Act ss. 43, 43A, 66, 66C, 72A; BSA 2023 ss. 3, 54, 55, 61, 63, 104, 132, 158; *Anvar P.V. v. P.K. Basheer* (2014); *Arjun Panditrao Khotkar* (2020). They fill the gap for electronic evidence and data theft in the Chroma corpus. |
| `tests/test_simulator.py` | 42 unit tests across the CSP, minimax, graph, Bayes, planner, RL, NLU, retrieval, grounding checks, hearing and pipeline. The 2 Chroma tests are skipped when there is no `chroma_db`. Run with `python -m unittest tests.test_simulator`. |
| `outputs/` | Written by each run (see the README). The older `*_chromadb.md`, `*_llama_vector.md`, `*_badge.md` and `ardent_llama*/` files are kept from earlier runs. |

---

## Part 3. The RAG layer (building `chroma_db`)

| File | What it does |
|---|---|
| `build_vector_store.py` (59 lines) | Builds `chroma_db/` from scratch: loads the statutes, the case-law corpus and the supplementary file with `src/utils/rag_loaders.py`, embeds with `all-MiniLM-L6-v2`, and stores into collection `legal_corpus` in batches (`--db-dir`, `--batch-size 5000`). |
| `add_authorities_to_chroma.py` (33 lines) | Adds `knowledge_base/supplementary_authorities.json` to an existing `chroma_db` without a rebuild (ids `supp::<authority_id>`, safe to run twice). |
| `test_retrieval.py` (51 lines) | Sanity check: opens `chroma_db` and runs two sample queries (cheque bounce under NI Act s.138; Article 32 writs). |
| `src/utils/rag_loaders.py` (176 lines) | LangChain loaders: `StatutoryCorpusLoader` (Acts, split by section), `CaseLawCorpusLoader` (normalised judgments), `load_supplementary_documents`. |
| `setup_bare_acts.py` (173 lines) | Downloads the bare Acts from Indian Kanoon, keeping only the "entire Act" text, written atomically. |
| `RAG_ARCHITECTURE.md`, `FILL_BARE_ACTS.md`, `UPDATE_LOADERS.md` | Notes on the RAG design and how the Acts were filled in. |

---

## Part 4. The corpus pipeline (Supreme Court judgments)

These scripts produced the judgments that went into `chroma_db`. The simulator doesn't import any of them.

| File | What it does |
|---|---|
| `download.py` (1508 lines) | The main scraper for Supreme Court judgments by date range, with tracking of what is done; solves the site's captcha with `src/captcha_solver/`. |
| `download_2000_2025.py`, `download_metadata_2000_2025.py` | Year-by-year downloads of judgments and their metadata for 2000–2025. |
| `extract.py` (563 lines) | Rebuilds paragraphs from page images or text pages (page numbers, paragraph starts, validation). |
| `normalize_judgments.py` (416 lines) | Converts judgment PDFs or extracted pages to JSON: clean text, title, statutes and precedents cited, topics, metadata. |
| `classify_cases.py`, `clean-metadata.py`, `process_metadata.py` | Classify the extracted judgments, clean the metadata tables, and process judgment metadata held in the S3 bucket. |
| `count_judgments.py`, `calculate_dataset_sizes.py`, `dataset_sizes.csv`, `validation_sample.csv` | Counts and sizes of the dataset, and a validation sample. |
| `archive_manager.py`, `package_tar_files.py`, `sync_s3.py`, `sync_s3_fill.py`, `check_s3.py`, `scripts/backfill_individual_s3_objects.py` | Package judgments into tar archives with index files, sync them to S3, fill gaps in five-year chunks, and backfill individual objects. |
| `src/utils/s3_utils.py`, `src/utils/file_utils.py` | S3 upload and index helpers; tar helpers. |
| `src/captcha_solver/main.py`, `tokenizer_base.py` | The OCR model and tokenizer used to read captchas. |
| `docs/scraper_README.md`, `docs/scraper_AGENTS.md`, `sc-requests.md` | Notes on the scraper. |
| `discover_domains.py` | Empty placeholder. |

---

## Part 5. Configuration and other documents

| File | What it is |
|---|---|
| `pyproject.toml`, `uv.lock`, `.python-version` | Project metadata and locked dependencies for `uv` (Python 3.11). |
| `requirements.txt` | Scraper and RAG packages (pandas, boto3, easyocr, torch, langchain-*, sentence-transformers...). Not needed for the simulator. On the GPU server we installed only `langchain-chroma langchain-huggingface sentence-transformers`. |
| `.gitignore`, `.pre-commit-config.yaml`, `LICENSE.md` | Repository settings. |
| `AGENTS.md`, `CLAUDE.md` | Notes for coding assistants working in the repo. |
| `AI.pdf` | The course brief. |
| `module1_explanation.md`, `module2_explanation.md`, `module3_explanation.md`, `phase3.md`, `module1_report.tex`, `module2_3_report.tex`, `project_report.tex` | Earlier write-ups per module, and the LaTeX reports. |
| `docs/ARCHITECTURE.md`, `CODE_WALKTHROUGH.md`, `END_TO_END_EXAMPLE.md`, `HOW_TO_RUN.md`, `CHANGES.md`, `REPORT.md`, `BRIEF_REVIEW.md`, `OUTPUT_JUSTIFICATION.md`, `ARDENT_OUTPUT_EXPLANATION.md` | Earlier documentation. This set (`README.md`, `PROJECT_WALKTHROUGH.md`, `FILE_BY_FILE.md`, `END_TO_END_RUN.md`) supersedes them where they differ, because it reflects the GPU server setup and the Gemma fixes. |
