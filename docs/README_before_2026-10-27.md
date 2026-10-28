# Legal Evidence and Judicial-Reasoning Simulator

Group 1 (Legal) course project. The simulator takes a fictional dispute, decides what evidence is
admissible, retrieves the law that applies, plans each side's case, estimates how likely each fact
is, learns what to investigate next, and runs a multi-agent hearing that ends in a written,
cited recommendation.

The worked case is `cases/novatech_leak.json`: Brightline Pvt Ltd says its employee Ravi leaked a
client list to a competitor; Ravi says he was at home.

## Run it

Needs Python 3.13+. The simulator itself uses only the standard library.

```bash
python main.py                 # all five modules, offline
python -m unittest discover tests
```

`main.py` runs the **11-step pipeline**:

1. input
2. structure
3. evidence links (LLM or rules)
4. admissibility
5. law
6. burden of proof
7. each lawyer's plan
8. hearing (minimax, objections, cross-examination, Bayes after every event, re-planning)
9. investigation
10. fact decisions
11. judgment, or an adjournment followed by a later hearing

The results go to `outputs/pipeline_report.md` (step by step) and `outputs/hearing_transcript.md`.
`outputs/results.md` then analyses each module separately for the report.
`python main.py --case cases/novatech_leak_badge.json` runs a variant in which the court adjourns.

Options:

| Flag | Effect |
|---|---|
| `--llm auto` (default) / `ollama` / `rule` | Module 5 agents speak through a local Ollama model if one is running, otherwise through templates |
| `--model llama3.2` | Which Ollama model to use |
| `--chroma-dir PATH` | Use the team's ChromaDB as well as `knowledge_base/` |
| `--from-text` | Build testimony from the witness statements with NLU instead of the hand-coded values |
| `--link-evidence` | (Default now.) The local LLM, or the keyword rules without one, decides which fact each evidence item supports or contradicts |
| `--threshold 0.7` | Belief needed for a fact to count as proven |
| `--keep-case-links` | Use the case file's evidence-to-fact links instead of the proposed ones |
| `--skip-analysis` | Run only the 11-step pipeline |

### Free local LLM (Module 5)

1. Install Ollama from https://ollama.com.
2. `ollama pull llama3.2` (about 2 GB; any chat model works).
3. `python main.py --llm ollama`.

The LLM only words what the reasoning modules decided. Every output is checked: it may cite only
ids that exist in the case or the knowledge base, a witness may not state a time outside their own
knowledge, and nobody may quote a percentage the models did not compute. Rejected outputs fall back
to the grounded template.

### Legal knowledge base (ChromaDB)

The full corpus (Supreme Court judgments plus bare acts, ~106k vectors) is built by
`build_vector_store.py` into `chroma_db/`, which is too large to commit.

The database is now in the project folder (`chroma_db\chroma_db`, found automatically). With no
extra packages, the simulator runs a **keyword search** over the database's built-in full-text
index. Install the RAG packages (`langchain-chroma`, `langchain-huggingface`,
`sentence-transformers`; see `docs/HOW_TO_RUN.md` section 8) to get **vector search**. Use
`--no-chroma` to leave it out.

Without `chroma_db/` the simulator uses `knowledge_base/supplementary_authorities.json`, a small
file of IT Act 2000 and Bharatiya Sakshya Adhiniyam 2023 summaries (the original corpus had
neither). Those summaries are paraphrases; check them against indiacode.nic.in before quoting.

To rebuild the corpus from scratch: `setup_bare_acts.py` (now includes the IT Act and the BSA),
`download_2000_2025.py`, `normalize_judgments.py`, `classify_cases.py`, then `build_vector_store.py`.

## Layout

| Path | What it is |
|---|---|
| `main.py` | Runs the pipeline, then the per-module analysis |
| `src/simulator/pipeline.py` | The 11-step pipeline |
| `cases/` | `novatech_leak.json` (main case) and `novatech_leak_badge.json` (adjournment variant) |
| `src/simulator/dispute_schema.py` | Data model: facts, witnesses, evidence, arguments, authorities |
| `src/simulator/judge_agent.py` | Module 1: admissibility CSP (8 unary constraints + 1 binary) |
| `src/simulator/adversarial_search.py` | Module 1: evidence categories, counter detection, minimax with alpha-beta |
| `src/simulator/dispute_graph.py` | Module 1: graph search and timeline conflicts |
| `src/simulator/planner.py` | Module 2: STRIPS planner with hearing actions and re-planning |
| `src/simulator/bayesian_model.py` | Module 3: Bayesian belief, legal certainty, confidence report |
| `src/simulator/rl_agent.py` | Module 4: Q-learning investigator |
| `src/simulator/nlu.py` | Module 4: statement text to structured evidence |
| `src/simulator/legal_kb.py` | Retrieval from ChromaDB and the local authorities file |
| `src/simulator/llm.py` | Ollama client and grounding checks |
| `src/simulator/hearing.py` | Module 5: multi-agent hearing |
| `tests/` | Regression tests for the fixed issues |
| `knowledge_base/` | IT Act / Evidence Act summaries |
| `docs/` | Change report and the original scraper documentation |

The repository started from the open-source Indian Supreme Court judgments scraper
(`download.py`, `archive_manager.py`, `sync_s3*.py`, `process_metadata.py`, `src/captcha_solver/`,
`scripts/`). Those files are only needed to fetch judgment data; their documentation is in
`docs/scraper_README.md` and `docs/scraper_AGENTS.md`.
