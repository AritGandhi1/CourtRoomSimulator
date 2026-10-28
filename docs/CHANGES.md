# Change report: legal simulator fixes (23 October 2026)

Every change below is keyed to the issue IDs in `issues_and_plan.md`. All numbers come from
`python main.py --llm rule` on `cases/novatech_leak.json` (full output in `outputs/results.md`,
`outputs/hearing_transcript.md` and `outputs/run_log.txt`). `python -m unittest discover tests`
runs 30 regression tests, one or more per issue; all pass.

A backup of the folder as it was before the reorganisation is at
`C:\Users\aritg\Downloads\legal_simulator_project_backup_2026-10-23.zip`.

## Summary of results, before and after

| What | Before | After | Why it changed |
|---|---|---|---|
| P(Ravi leaked the list) | 89.7% | **56.7%** (53.3% after Arjun is cross-examined) | Excluded evidence no longer counts (B1) |
| P(in office) + P(remote) | 49.2% + 79.3% = 128% | 52.3% + 47.7% = **100%** | One variable with two outcomes (B5) |
| P(Ravi's account downloaded the file) | 74.5% | 74.5% | Unchanged; the only evidence is the server log |
| RL on "leak" | Reads the privileged memo, concludes | Interviews Arjun, inspects his testimony, concludes | Admissibility in the environment (B2) |
| RL on "access" | Never concludes, reward −57 | Interview Priya, inspect logs, conclude, reward +41 to +45 | Smooth reward and step cost (B6) |
| Planner on "in office" | "Established" from the CCTV alone | No plan; best reachable belief 60.2% | EstablishFact needs the Bayesian belief (B3) |
| Final report | p2 shown at 35.9% | p2 marked excluded | Arguments need admissible evidence (B4) |
| Module 5 | Not built | Full hearing with 5 agent roles, objections, cross-examination, re-planning and a cited recommendation | A1 |
| Verdict | None | "Claim not established": access is likely (74.5%) but presence (55.0%) and leak (53.3%) stay unresolved | Matches the expected verdict in `worked_example.md` §7 |

---

## A. Missing pieces against the brief

### A1. Multi-agent hearing (Module 5) — done
New file `src/simulator/hearing.py`.
- **Agents:** plaintiff counsel, defence counsel, one agent per witness, a court investigator and the judge.
- **Phases:** opening, plaintiff case, defence case, court investigation, closing, judgment.
- **Who decides what:** the reasoning modules make every decision and the LLM only words it.
  - Minimax chooses the opening line.
  - The admissibility CSP decides each objection and the ruling.
  - The planner's grounds (bias ≥ 0.5, or opportunity to observe < 0.6) decide who is cross-examined.
  - The Bayesian network moves the beliefs after every exhibit and concession.
  - The RL agent and the graph search drive the investigator.
  - Retrieval supplies the authority for every objection and argument.
- **Witnesses** speak only from `hidden_knowledge`. Under cross-examination they make the concessions written in the case file. For example, Meena says she never saw the face, and Karan says he fell asleep at about ten.
- **Grounding** (`llm.check_grounding`). An LLM output is rejected when it does any of these:
  - cites an id that does not exist,
  - (witnesses only) states a time outside the witness's own knowledge,
  - quotes a percentage the models did not compute.

  After two rejections the grounded template is used instead.
- **Final recommendation:** per-fact probabilities, the excluded items, the strongest point and main weakness of each side (taken from the belief history), the unresolved facts and the verdict.
- **Why this design:** a small free local model will invent facts. Keeping decisions in the symbolic modules makes every conclusion traceable to an evidence id or an authority, which is what the brief asks for.

### A2. The simulator uses the legal database — done (local file verified; ChromaDB path written but not run)
New file `src/simulator/legal_kb.py`.
- `retrieve_precedents()` queries the knowledge base with each argument's `legal_issue`. It fills `supported_by_precedents` with real citations instead of the fictional placeholders.
- `ChromaRetriever` opens `chroma_db/`. It uses the `legal_corpus` collection and the same MiniLM embeddings as `build_vector_store.py`.
- `HybridRetriever` merges ChromaDB results with the local authorities file.
- If ChromaDB is missing or the packages are not installed, `get_retriever()` falls back to the local file.

**Not verified:** the ChromaDB branch. The RAG packages are not installed on this laptop and `chroma_db/` is not here, so that path has never run. The local path is verified.

### A3. NLU — done
New file `src/simulator/nlu.py`. It is rule-based, with an optional LLM refinement whose answers are validated.

From each sentence of a witness statement it extracts:
- people and times, including "half eleven" → 23:30 and "11 pm" → 23:00,
- relative dates ("two months ago" → 60 days),
- hedges, which become the opportunity-to-observe score ("I think" → 0.5, "never saw his face" → 0.3),
- hearsay cues ("someone told me") and references to records,
- the fact the sentence is about, and whether it supports it or contradicts it through the rival outcome.

It then drafts a testimony `Evidence` entry. On the case's four testimonies the drafts match the hand-coded values on 4 of 4. `--from-text` builds the case from the statements instead of the hand-coded values, and gives the same verdict.

**Caveat:** I wrote the statements and the rules together. One extra test uses wording the rules were not written for, and it passes. That is still a small test set, so describe the NLU in the report as a demonstration, not a measured accuracy.

### A4. Shared case and single runner — done
- `cases/novatech_leak.json` holds the Ravi case, and `src/simulator/case_loader.py` loads it.
- `main.py` runs NLU → CSP → retrieval → minimax and graph search → Bayes → planning and re-planning → RL → hearing.
- `main.py` writes `outputs/results.md` and `outputs/hearing_transcript.md`.
- Each module's `__main__` demo now loads the same case instead of a private toy case.

### A5. Re-planning — done
- `LegalPlanner.find_plan(goal, start_state)` can now plan from any state.
- `execute_with_replanning(goal, events, fallback_goals)` runs one step at a time. When an event fires it re-plans, and if the goal is no longer reachable it falls back to the next goal.
- There are two kinds of event: `WitnessChangesStory` and `EvidenceRuledInadmissible`.

Scenario 1. The plaintiff targets 60% on presence. Meena then admits she never saw the face, the best reachable belief drops to 55.0%, and the plan falls back to proving access, which succeeds at 74.5%.

Scenario 2. The defence targets 55% on remote use. The VPN log is then ruled out, and both the goal and its fallback become unreachable.

In the hearing, every concession triggers a re-plan for the side that called the witness (3 re-plans in the run).

### A6. Hearing actions in the planner — done
New actions:
- `RaiseObjection`, which only succeeds when the CSP excludes the item,
- `CrossExamine`, which needs a ground (bias or poor view),
- `RequestClarification`,
- `VerifyTimestamp`, which digital exhibits now need before they are presented,
- `CheckPrecedent`,
- `MakeArgument` / `Counterargument`,
- `ObtainRecord`, for documents that have a custodian but no witness.

There are also new goals: `PreventProof(f)`, the defence's goal of keeping a fact below the threshold, and `Argue(arg)`.

Examples:
- The defence keeps "leak" unproven with two objections (the tip and the memo).
- The plaintiff's 60% plan for presence includes `CrossExamine(w_karan: bias 0.6)`.

### A7. Graph search — done
New file `src/simulator/dispute_graph.py`.
- The case becomes a typed graph of witnesses, evidence, facts, arguments and authorities.
- `shortest_path` (BFS) finds how two nodes connect, e.g. Karan → alibi → contradicts presence → needed by p1.
- `evidence_for_fact` collects the evidence on a fact, including evidence for its rival outcome.
- `timeline_conflicts` finds the same person in two places too close in time. It found the VPN vs the guard (8 minutes apart) and the guard vs the alibi.
- `events_near` lists the events around a given time.

### A8. CSP constraints — done
`judge_agent.py` now has 8 constraints:
- relevance,
- **source** (a witness or a custodian),
- authenticity,
- **electronic-record certificate** (s.63 BSA),
- **hearsay** (first-hand only),
- competence (what the old "hearsay" check actually tested),
- privilege (an explicit flag, with the keyword check as a fallback),
- **procedure** (lawfully obtained, disclosed before the hearing).

Every failed constraint is reported, not just the first. The email now fails on authenticity and on the missing certificate.

### A9. Corroboration and contradiction — done
`BayesianBeliefNetwork.consistency_factor`:
- Testimony gets +10% for each independent agreeing item (at most 3).
- It loses 20% for each contradicting item (at most 2), unless a non-testimonial record independently backs it.

This is the rule `phase3.md` planned. Example: the guard's testimony is backed by the CCTV, so the factor is 1.1.

### A10. Step-by-step evidence update — done
- `introduce_evidence(ev_id)` adds one item and reports how each fact moved.
- `refresh()` recomputes after an impeachment or a concession.
- The hearing uses these, so the transcript shows lines like "P(f_present) 77.7% → 56.1%" as each item is admitted.

### A11. Legal certainty from retrieval — done
`LegalUncertaintyEvaluator.certainty_from_retrieval` is a noisy-OR over the retrieved authorities.
- Each authority is weighted by its relevance and its type (statute 0.9, case 0.8).
- The best authority counts fully, each further one half, with a cap of 95%.
- The old precedent-count rule is kept as a fallback.

Results: p1 68.6%, p2 80.3%, p3 68.3%, d1 58.5%.

**Caveat:** the TF-IDF scores are scaled ×1.5 to sit near embedding similarities. This calibration is a judgment call; state it in the report.

### A12. RL actions — done
- `InvestigateContradiction_<fact>` re-questions witnesses whose accounts conflict, and their concessions enter the record.
- `ExamineLegalIssue_<arg>` looks up the law, worth up to +10 at conclusion.

The `f_present` agent learns to use `InvestigateContradiction`.

## B. Wrong results

| ID | Fix | Where | Result now |
|---|---|---|---|
| B1 | Bayes counts admissible evidence only by default. `admissible_only=False` gives the comparison column | `bayesian_model.py` | Leak 56.7% (94.3% if excluded items were counted) |
| B2 | Inspecting an excluded item gives no belief gain and a −10 penalty. Every item must have a source | `rl_agent.py` | 0 of 3 seeds touch the memo |
| B2b (new) | The RL agent was judged only on what it chose to inspect, so it skipped the VPN log. It is now judged on the court record, which also holds the other side's admissible evidence | `rl_agent.py` | The agent can no longer cherry-pick |
| B3 | `EstablishFact` needs the belief on the whole record (including the other side's contradicting items) to be at least the threshold | `planner.py` (`CourtBelief`) | "In office": no plan, best 60.2% |
| B4 | `playable_arguments()` drops arguments with no admissible evidence from the report | `bayesian_model.py` | p2 is listed as excluded |
| B5 | Facts in the same `exclusive_group` form one categorical variable. An item that supports one outcome and contradicts the other counts once | `bayesian_model.py` | 52.3% + 47.7% = 100% |
| B6 | Conclude pays 50 × (P − 0.5) / 0.5 with no cliff, and every action costs 1 | `rl_agent.py` | Concludes at 74.5% |
| B7 | Witness bias applies to testimony only | `bayesian_model.py` | CCTV reliability 0.73 (was 0.66) |
| B8 | An argument's factual confidence is the product of its distinct facts (each fact needed once), not an average over evidence | `bayesian_model.py`, `dispute_schema.py` | p1 = 74.5% × 52.3% = 38.9% |
| B9 | Scores are rounded to 6 decimals. Ties go to the argument with higher legal certainty, then the lower id. Alpha-beta pruning added | `adversarial_search.py` | Deterministic; see the note below |
| B10 | `detect_counters()` finds counters from the evidence links, so `counters_argument_id` is no longer typed by hand | `adversarial_search.py` | Finds d1 ↔ p1 |
| B11 | Bias stays out of the CSP on purpose, and this is documented in the class. `bias_threshold` turns it on for experiments | `judge_agent.py` | Arjun is admitted; his weight is cut in Module 3 |

**Note on B9.** At depth 3 both openings end in the same set of three moves, so both score +0.15. The tie-break then prefers p3, because its retrieved authority (s.66) scores higher. Without retrieval, the order falls back to the lower id, p1. The report should say this is a real tie, not a strategic preference.

## C. Code and data

| ID | Fix |
|---|---|
| C1 | The planner demo was rewritten on the shared case (the `bias=""` crash is gone). A test confirms `Witness` rejects `bias=` |
| C2 | Added `knowledge_base/supplementary_authorities.json`, 14 summaries: IT Act ss.43, 43A, 66, 66C, 72A; BSA ss.3, 55, 61, 63, 104, 132, 158; *Anvar P.V.* (2014); *Arjun Panditrao* (2020). **These are my paraphrases; check the section numbers and wording against indiacode.nic.in before quoting.** `setup_bare_acts.py` now also fetches the IT Act, the BSA and the Evidence Act. `rag_loaders.py` reads `.txt` as well as `.pdf` (the setup script saves `.txt`, but the loader only read PDFs). `build_vector_store.py` ingests the summaries. A new `add_authorities_to_chroma.py` adds them to an existing `chroma_db` without a rebuild |
| C3 | The README documents how to get and use `chroma_db/` (`--chroma-dir`, or the `LEGAL_CHROMA_DIR` environment variable). The simulator runs without it |
| C4 | Added the RAG packages to `requirements.txt`. `pyproject.toml` was already complete |
| C5 | `download_2000_2025.py` now starts at 2000. It skips files already downloaded, so re-running is safe |
| C6 | `.gitignore` now excludes `chroma_db/`, `bare_acts/`, `sc_filtered/`, `sc_2000_2025/`, `normalized_2000_2025*/`, `paragraphs/` and `data/` |

## D. Housekeeping

| ID | Status |
|---|---|
| D1 | Done. `README.md` and `AGENTS.md` now describe the simulator. The scraper versions are kept as `docs/scraper_README.md` and `docs/scraper_AGENTS.md`. The `pyproject.toml` name is now `legal-dispute-simulator`; `uv sync` will refresh `uv.lock` |
| D2 | **Not done; needs your OK.** Moving the scraper files into `scraper/` was blocked by this session's safety check. Nothing was moved |
| D3 | **Not done; needs your OK.** Same reason: `extract.py`, `clean-metadata.py`, `validation_sample.csv`, and the empty `RAG_ARCHITECTURE.md` and `discover_domains.py` were going into `archive/` |
| D4 | **Not done; needs your OK.** The old session cookies in `sc-requests.md` are still there |
| D5 | Done. `tests/test_simulator.py`, 30 tests, standard library only |

## Added 26 October: one final claim, with dependent facts

Arit pointed out a flaw. Proving access and presence would have "established the claim" through p1,
yet neither fact shows that Ravi *sent* the list. Now:

- **One final claim** is named in the case file: `"claim": "f_leak"`. The verdict is "established"
  only if the claim reaches the threshold (70%), with legal certainty ≥ 50% for an argument relying
  on it. The other facts are lower facts.
- **Facts can depend on lower facts** (`depends_on`, with `if_true` and `if_false` factors). The
  leak depends on access (2.5 / 0.2) and presence (1.8 / 0.8). Its belief is computed with
  **Jeffrey's rule** over the true/false states of the lower facts, so any change in a lower fact
  moves the claim. The factors are inputs in the case file; change them to change how much each
  lower fact matters.
- The **judgment** states the claim's belief from its own evidence and after the dependencies.
- The **planner** now considers the evidence on a goal's lower facts, so it can try to raise the leak
  by proving access.

**Results (quick run):**
- The leak goes from 53.3% (own evidence) to **63.5%** after the dependencies, so the verdict is
  **not established**.
- With `--standard civil` (50%), it is established.
- In the badge-log case, presence is proven (77.5%), which lifts the leak only to **66.7%**, so the
  verdict is now **not established** (before this change it said established).
- 42 tests pass, including a hand check of Jeffrey's rule.

`outputs/*_llama_vector.md` and `docs/OUTPUT_JUSTIFICATION.md` describe the run before this change
and were not re-run.

## Added 25 October: real end-to-end run (llama3.2 + vector search)

- **Installed:** Ollama with llama3.2 (installed by Arit). The vector-search packages went into
  Python 3.12 (chromadb 1.5.9, langchain-chroma 1.1.0, langchain-huggingface 1.2.3,
  sentence-transformers 6.2.0; torch 2.6 was already there). The ChromaDB vector index files were
  backed up first to `Downloads\chroma_index_backup_2026-10-25`.
- **Command:** `py -3.12 main.py --llm ollama` now runs everything for real: vector search over
  ChromaDB and llama3.2 for the agents and the evidence links.

**First real run (37 min):** no errors, but llama3.2 got things wrong that the earlier checks did
not catch.
- It linked the CCTV, the guard's testimony, the email and the tip to "used from home". That
  moved presence to 8.6% and remote use to 91.4%.
- Some reworded lines cited real but irrelevant ids.
- One lawyer spoke as Ravi, and the judge dropped the per-fact numbers.

**Fixes:**
- **Evidence links:** the LLM's link is applied only when the rule-based reading agrees, or when the
  rules have none. Disagreements are flagged in step 3 and not applied (`EvidenceLinker(trust_llm=False)`).
- **Rewording checks** (`llm.check_grounding`):
  - only ids the draft cites may be cited;
  - at least 50% of the draft's key words must be kept;
  - no added negations;
  - no dropped percentages.
- **Prompt:** "speak only as yourself, do not change the meaning".
- **Witnesses on direct examination** get only their statement. Their hidden knowledge comes out
  only under cross-examination, as with Karan.

**Final real run (16 min):**
- All 10 links are correct (4 llama3.2 disagreements flagged).
- Facts are 74.5% / 55.0% / 45.0% / 53.3%, and the verdict is **not established**.
- 25 of 53 lines were voiced by the model; the rest fell back to the grounded draft.
- The objections and rulings read naturally. Arguments-phase lines are the weakest, and the checks
  reject many of them.
- Outputs: `outputs/*_llama_vector.md`.

## Added 25 October: the team's ChromaDB connected

Arit copied the friend's `chroma_db` into the project as `chroma_db\chroma_db`. It was checked
read-only: the collection is `legal_corpus`, with 384-dimension vectors and 105,924 chunks (12,619
statute sections + 93,305 case paragraphs), which matches the project report.

- **Path:** `legal_kb.find_chroma_dir` accepts the folder or one nested `chroma_db` level, so no path
  needs to be typed.
- **No-install search:** the RAG packages (LangChain, sentence-transformers) are not installed in the
  Python that runs the project. `ChromaKeywordRetriever` therefore searches the database's own SQLite
  full-text index (FTS5, BM25) using only the standard library, and scores hits by query coverage
  (× 0.8). `ChromaRetriever` (vector search) is used automatically once the packages are installed.
  Results are cached per query.
- **Case titles:** Supreme Court hits are cited by case title when the paragraph contains one.
- **Fictional law is not crowded out:** each argument now takes the top 3 from the general knowledge
  base plus up to 2 of the case's own fictional authorities.
- **`--no-chroma`** runs without the database.

**Effect on this case:**
- Legal certainty is now p1 68.6%, p2 80.3%, p3 68.3%, d1 58.5%.
- The minimax line is still p1 → d1 → p3 (+0.156).
- Fact beliefs and the verdict are unchanged.
- The retrieved Supreme Court cases (*Arjun Panditrao Khotkar*, *R.N. Popli v. CBI*, *Tata Consultancy
  Services v. Cyrus Investments*, *Taj Mahal Hotel v. United India Insurance*) are only loosely
  related, because the corpus has no data-leak cases.

**Verified:** the full pipeline runs with the database in about 14 seconds; 38 tests pass. Vector
search over the database is still untested, because the packages are not installed.

## Added 25 October: closing the gaps found against the brief

These items come from `docs/BRIEF_REVIEW.md`. 38 tests pass (8 new).

| Gap | What was built | Where |
|---|---|---|
| Judge must discuss each side's **strongest argument and major weakness** | The judgment picks each side's best argument (facts × law) and names its weakest fact, the reason (impeached testimony, or the opposing item that hurt it), and an authority that cuts against it | `hearing.judgment`, `_weak_point` |
| Lawyers must **respond to counterarguments** | A new **arguments phase**: minimax on the live beliefs orders the arguments; a counter answers the argument it attacks; the attacked side rebuts. Also **re-examination** after cross-examination | `hearing.arguments_phase`, `re_examine` |
| Minimax over **evidence**, not only arguments | `EvidenceMinimax`: each side may lead two exhibits; the position is scored by Module 3's beliefs. Its order decides which witnesses are called first | `adversarial_search.py` |
| NLU must extract **counterarguments** and read **legal documents** | `extract_counterarguments` (contradictions and retractions in testimony, with the arguments they attack); `extract_rule_elements` (facts and conditions a legal text requires) | `nlu.py`; shown in pipeline steps 3 and 5 |
| **Fictional precedents** and setting rules | The case files now hold the Brightline policy clauses 7(a) and 7(b) and five fictional Veridia precedents (two for each side, one neutral). They are searched together with the general knowledge base, and **precedents favouring the other side lower legal certainty** | `cases/*.json`, `legal_kb.case_retriever`, `LegalUncertaintyEvaluator` |
| CSP was unary only | A **binary** constraint, "contents of document": an oral account of a document stands or falls with the document (BSA s.54, added to the knowledge base). A new item, `e_arjun_email`, is excluded through it | `judge_agent.py` |
| RL reward missing brief terms | +5 for first discovering a contradiction, −1 for inspecting an irrelevant item, +3 for each needed fact that gets its first support | `rl_agent.py` |
| Proof standard | `--standard serious` (default, 70%) or `--standard civil` (balance of probabilities, 50%). The judgment states which standard was applied. Under `civil`, the main case is **established** | `main.py`, `Hearing(standard_label=…)` |

Other changes:
- The NLU fact cues now ignore common words and match simple inflections ("downloads" matches "download").
- `draft_testimony` can pick the sentence that a given evidence item is about.
- The judge's "unresolved" list now uses the same rule as the fact decisions.

**Numbers that changed:**
- Legal certainty: p1 68.6%, p2 80.3%, p3 68.3%, d1 58.5% (adverse precedents and fictional rules are now retrieved).
- The hearing's minimax line is now **p1 → d1 → p3 (+0.156)**.
- f_leak "if excluded evidence counted" is 94.3%, because there is one more excluded item.

The fact beliefs and the verdict under the default standard are unchanged.

## Added 24 October: the full 11-step pipeline

The run now follows the agreed flow from start to finish. `src/simulator/pipeline.py` executes
these steps in order and writes `outputs/pipeline_report.md`:

1. input
2. structure
3. evidence links (LLM or rules, on by default)
4. admissibility
5. law
6. burden of proof
7. each lawyer's plan
8. hearing
9. investigation
10. fact decisions
11. judgment, or adjournment followed by a later hearing

New pieces:
- **Burden of proof (step 6)** is derived from the arguments. The plaintiff must establish what its
  arguments need; the defence must keep those facts unproven or establish its own.
- **Belief-based minimax (step 8).** `LegalMinimax(scoring="belief")` scores an argument as
  P(its facts) × legal certainty. The lawyers anticipate those beliefs from all disclosed admissible
  evidence. The line is p1 → d1 → p3, +0.156. The per-module analysis keeps the persuasion scoring
  for comparison.
- **Adjournment (step 11).** If the RL investigator finds an admissible item that has not been heard
  and that would settle an unresolved fact, the court adjourns, admits it, re-plans, and judges
  again. `cases/novatech_leak_badge.json` adds such an item (a badge-access log): presence rises from
  55.0% to 77.5%, and the claim becomes established after adjournment. The main case does not
  adjourn, because nothing would settle it.
- **Timeline clashes** in the investigation now use only evidence that has been heard.
- **New options:** `--keep-case-links` (use the file's links) and `--skip-analysis` (pipeline only).
  `outputs/results.md` remains as the per-module analysis.
- **Tests:** 4 new tests (30 in total): all 11 steps in order with the right verdict, burden of
  proof, adjournment with the later hearing, and belief scoring. All pass. The pipeline was also run
  against the fake Ollama server.

## Added 24 October: LLM linking of evidence to facts

`nlu.EvidenceLinker` decides which fact each evidence item supports or contradicts. It covers
records and documents too, not only testimony.

- **How:** with Ollama running, the model is asked about each item, given the case's fact list. An
  answer naming a fact that is not in the list is rejected, and the keyword rules are used instead.
  Without Ollama, only the rules are used.
- **Facts are still the author's input.** The model can only link to existing facts.
- **Visible:** `results.md` shows a table comparing the proposals with the case file. The rules
  agree on 9 of 10 items.
- **Opt-in:** `--link-evidence` makes the run use the proposals.
- **Tested** offline and against the fake Ollama server. An invented fact id was rejected, and a
  deliberately wrong link showed up as a disagreement. Three new tests were added.

## Added 26 October: the LLM's own judgment, checked and retried

`main.py` writes `llm_judgment.md` on every run with an LLM (skip it with `--no-llm-opinion`). The
first real llama3.2 run (Ardent case, `outputs/ardent_llama/`) showed two problems.

- **Timeout.** Writing about 600 words on CPU took longer than the 120 s limit for short calls.
  `llm.chat_text` now waits up to 1200 s, so the file is produced in the same run.
- **Mistakes in the text.** llama misspelled the company, left "[insert case no]" placeholders, gave
  wrong reasons for exclusions ("lack of relevance" for evidence excluded on procedure) and named a
  standard that was not applied ("clear and convincing"). Now:
  - the findings sent to the model include the exact case title and party names, a plain reason for
    each exclusion, and the sentence that decides the case;
  - the prompt tells it to copy names exactly, write no placeholders, use only the given reasons and
    name no other standard;
  - `write_llm_opinion` checks the text for unknown ids, invented percentages, the wrong verdict,
    misspelled title or party names, placeholders, wrong exclusion reasons, other standards of proof
    and a cut-off text. If anything fails, the model gets its draft back with the list of problems
    and rewrites it, up to 2 more times. The attempt with the fewest problems is kept, unedited,
    and any problem left is listed at the bottom of the file.
- **Tested** with a fake LLM: llama's saved judgment fails 9 checks and triggers both retries; a
  correct text passes on the first attempt.

Also fixed: a cross-examination question had "Ravi" from the NovaTech case written into
`hearing.py`; it now asks every witness "how much of what you described did you actually see or
check yourself?".

## What was verified, and how

- `python -m unittest discover tests`: 40 of 40 pass.
- `python main.py --llm rule`: full run in about 6 seconds; outputs are in `outputs/`.
- `python main.py --llm rule --from-text`: same verdict.
- `python main.py --llm ollama` against a **fake** Ollama server (a script that returns rewrites, plus deliberately bad outputs with an invented id, a made-up 99% and an invented time):
  - 64 LLM calls; 19 bad outputs were rejected by the grounding check.
  - In a separate hearing-only run against the same fake server, 37 of 40 utterances were voiced by the "LLM" and the other 3 fell back to templates.
  - This proves the code path and the checks. **It does not show how a real model writes.** Ollama is not installed here.
- The module demos (`python -m src.simulator.planner`, `adversarial_search`, `rl_agent`) all run.

## What is still open

1. **Real LLM run.** Install Ollama, run `ollama pull llama3.2`, then `python main.py --llm ollama`, and read the transcript.
2. **ChromaDB.** Copy your friend's `chroma_db/` into the project folder, run `uv sync`, then `python add_authorities_to_chroma.py` and `python main.py --chroma-dir ./chroma_db`. This path is untested.
3. **Legal text.** Check the 14 authority summaries against the official text.
4. **D2 to D4.** Move the scraper files and remove the cookies, if you approve.
5. **Write-ups.** `module1_report.tex`, `module2_3_report.tex` and the `module*_explanation.md` files still quote the old numbers (for example 89.7%). They are your team's text, so I left them for you to update from `outputs/results.md`.
