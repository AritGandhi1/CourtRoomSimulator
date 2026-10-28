# Legal Evidence & Judicial-Reasoning Simulator

Group 1 (Legal) course project. The simulator takes one fictional dispute, decides what evidence is admissible, works out what the court should believe, plans each lawyer's moves, runs a full multi-agent hearing, and ends with a judgment (or an adjournment and a later judgment).

The decisions come from five AI modules. A free local LLM (Gemma 4 12B through Ollama on the group's GPU server) only rewords the hearing lines and writes a free-text opinion, and every LLM line is checked against the computed results before it is used.

| Module | Technique | Where |
|---|---|---|
| 1. Search & constraints | Admissibility CSP, minimax with alpha-beta, BFS over a dispute graph, timeline clash checks | `judge_agent.py`, `adversarial_search.py`, `dispute_graph.py` |
| 2. Planning | STRIPS-style actions, BFS planner, re-planning when evidence is excluded or a witness changes story | `planner.py` |
| 3. Uncertainty | Bayesian belief network (likelihood ratios, decay, impeachment, corroboration, Jeffrey's rule) and noisy-OR legal certainty | `bayesian_model.py` |
| 4. Learning & NLU | Q-learning investigator; statement extraction and evidence linking | `rl_agent.py`, `nlu.py` |
| 5. Multi-agent hearing | Judge, two counsel, five witnesses and a court investigator; grounded drafts reworded by an LLM | `hearing.py`, `llm.py` |
| Knowledge base | ChromaDB of Indian Supreme Court judgments 2000–2025 + 8 Acts (~106k chunks), plus 15 IT Act / BSA authorities | `legal_kb.py`, `knowledge_base/` |

The demo case is **NovaTech Client-List Leak** (`cases/novatech_leak.json`): Brightline Pvt Ltd says its employee Ravi leaked its client list to the competitor NovaTech at about 23:40 on 12 March. Ravi says he was at home.

## Result on the demo case

| Fact | Belief | Decision |
|---|---|---|
| f_access: Ravi's account downloaded client_list.xlsx at 23:40 | 74.5% | accepted |
| f_present: Ravi was in the office at 23:40 | 55.0% | unresolved |
| f_remote: the account was used from home via VPN | 45.0% | unresolved |
| f_leak: Ravi sent the list to NovaTech | 63.5% | unresolved |

**Outcome: claim NOT ESTABLISHED** (f_leak 63.5% is below the 70% standard for a serious allegation). Four items were excluded: e_email (Authenticity, Electronic-record certificate), e_arjun_email (Contents of document), e_tip (Hearsay, Competence) and e_memo (Privilege). The same fact beliefs came out of the rule-only run in the cloud and the Chroma + Gemma run on the GPU server.

## Quick start

### 1. Rule mode on any machine (no GPU, no LLM, no ChromaDB)

```bash
cd legal_simulator_project
python main.py --llm rule --no-chroma
python -m unittest tests.test_simulator      # 42 tests, 2 skipped without chromadb
```

Standard Python only. It takes about 20 seconds and writes everything to `outputs/`.

### 2. Full run on the GPU server (Gemma 4 12B + ChromaDB)

This is the setup that was actually used on the shared server (`shreya@10.10.37.22`, RTX PRO 5000 48 GB). It follows the server rules: your own conda env, the model kept inside that env, no other folders touched, and every process stopped afterwards.

```bash
# Once: Miniconda in your home folder
curl -L -o Miniconda3.sh https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3.sh -b -p ~/miniconda3 && rm Miniconda3.sh
source ~/miniconda3/bin/activate && conda init bash

# Once: env with Python, the Chroma packages and the official (GPU) Ollama build
conda create -n legal_llm --override-channels -c conda-forge python=3.11 zstd -y
conda activate legal_llm
pip install langchain-chroma langchain-huggingface sentence-transformers
curl -fL https://ollama.com/download/ollama-linux-amd64.tar.zst | tar --zstd -xf - -C $CONDA_PREFIX
conda env config vars set OLLAMA_MODELS=$CONDA_PREFIX/ollama_models OLLAMA_HOST=http://127.0.0.1:11500 \
    OLLAMA_CONTEXT_LENGTH=32768 HF_HOME=$CONDA_PREFIX/hf_cache
conda deactivate && conda activate legal_llm

# Every run
cd ~/AI_Group1/legal_sim
nohup ollama serve > $CONDA_PREFIX/ollama_serve.log 2>&1 &
sleep 5
ollama pull gemma4:12b          # first time only, ~7.6 GB
python main.py --llm ollama --model gemma4:12b

# Always afterwards: free the GPU
ollama stop gemma4:12b
pkill -u $USER -f ollama
nvidia-smi
```

How the files got to the server, why the conda-forge Ollama build was replaced, and the LLM fixes are all covered step by step in [docs/END_TO_END_RUN.md](docs/END_TO_END_RUN.md).

## Command-line flags (`main.py`)

| Flag | Default | Meaning |
|---|---|---|
| `--case PATH` | `cases/novatech_leak.json` | Case file to run. Also available: `novatech_leak_badge.json`, `ardent_vendor_fraud.json` |
| `--llm auto/ollama/rule` | `auto` | `auto` uses Ollama if it answers, `rule` uses templates only |
| `--model NAME` | `llama3.2` | Ollama model (we use `gemma4:12b`). If it isn't installed, an installed model is used instead |
| `--chroma-dir DIR` | `./chroma_db` | ChromaDB folder (one nested `chroma_db/chroma_db` level is accepted) |
| `--no-chroma` | off | Use only the local TF-IDF knowledge base |
| `--standard serious/civil` | `serious` | 70% (serious allegation) or 50% (plain balance of probabilities) |
| `--threshold X` | none | Override the threshold directly |
| `--episodes N` | 3000 | Q-learning episodes for the investigator |
| `--from-text` | off | Build testimony from the witness statements with NLU instead of the case file |
| `--link-evidence` | on | Let NLU (and the LLM) propose which fact each item supports |
| `--keep-case-links` | off | Keep the case file's links even when NLU proposes others |
| `--skip-analysis` | off | Run only the 11-step pipeline, not the per-module analysis |
| `--out-dir DIR` | `outputs/` | Where to write the outputs |
| `--no-llm-opinion` | off | Skip the free-text LLM judgment |

Environment variables read by `llm.py`: `OLLAMA_HOST` (default `http://localhost:11434`; ours is `http://127.0.0.1:11500`) and `LEGAL_SIM_MODEL`.

## Outputs

| File | What it holds |
|---|---|
| `pipeline_report.md` | Results of all 11 steps, in order |
| `hearing_transcript.md` | The full hearing, with the ids each line relies on and the belief changes |
| `results.md` | Each module analysed on its own (NLU, CSP, retrieval, minimax, Bayes, planning + re-planning, RL over 3 seeds, hearing summary) |
| `end_to_end_log.md` | Timing per step, evidence links, and for every hearing line whether the LLM wording or the draft was used and why |
| `run_audit.json` | Draft and final text of every line, rejections, rulings, beliefs |
| `llm_calls.jsonl` | Every LLM call: purpose, raw answer, seconds, verdict (LLM runs only) |
| `llm_judgment.md` | The LLM's own written opinion, checked against the computed findings (LLM runs only) |

## Project layout

```
legal_simulator_project/
├── main.py                     end-to-end runner (11 steps + per-module analysis)
├── src/simulator/              the simulator (13 modules, standard library only)
├── cases/                      fictional disputes as JSON
├── knowledge_base/             15 IT Act / BSA / SC authorities used without ChromaDB
├── chroma_db/                  vector store of SC judgments + Acts (4.1 GB, not in git)
├── tests/test_simulator.py     42 unit tests
├── build_vector_store.py       builds chroma_db from the corpus
├── add_authorities_to_chroma.py adds knowledge_base/ to an existing chroma_db
├── test_retrieval.py           quick check that chroma_db answers queries
├── download*.py, extract.py, normalize_judgments.py, sync_s3*.py, ...   corpus scraper / S3 pipeline
├── src/utils/                  RAG loaders, S3 and tar helpers
├── src/captcha_solver/         OCR model used by the scraper
└── docs/                       documentation (this set is listed below)
```

## Documentation

- [docs/PROJECT_WALKTHROUGH.md](docs/PROJECT_WALKTHROUGH.md): how the whole system fits together and what happens in each of the 11 steps.
- [docs/FILE_BY_FILE.md](docs/FILE_BY_FILE.md): every file, its classes, functions and constants.
- [docs/END_TO_END_RUN.md](docs/END_TO_END_RUN.md): the full run, from a fresh SSH login on the GPU server to the judgment, with real output and the problems we hit.

## Requirements

- Python 3.11 (the simulator uses only the standard library).
- For ChromaDB retrieval: `langchain-chroma`, `langchain-huggingface`, `sentence-transformers` (the embedding model `all-MiniLM-L6-v2`, ~90 MB, downloads on the first run).
- For the LLM: Ollama 0.40.x and a model such as `gemma4:12b` (about 8 GB of GPU memory). Without it the simulator runs in rule mode.
- `requirements.txt` also lists the scraper's packages (easyocr, boto3, torch...). They aren't needed to run the simulator.
