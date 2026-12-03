# Legal Dispute Simulator

An AI course project that follows a fictional civil dispute from a case file to a reasoned judgment. Two simulated lawyers present evidence, witnesses can qualify their testimony under cross-examination, an investigator examines unresolved facts, and a judge rules on the final claim. Each ruling and change in belief can be traced through a written report or replayed in a browser courtroom.

The default case illustrates the question the simulator is designed to answer. Brightline can show that Ravi's account downloaded its client list. Can it also show that Ravi sent the list to a competitor? The simulator represents those propositions as separate facts. That distinction makes it possible to see exactly where the plaintiff's evidence falls short.

## Run the project

Use **Python 3.13 or later**, the version range declared in the project metadata. The rules-only simulator, local authority search, and browser server use the Python standard library. A fresh checkout can run the example below without installing packages, downloading a model, or obtaining a database. The interface uses plain HTML, CSS, and JavaScript and has no frontend build step.

### Generate a hearing

Start in the repository root. The first command enters the application directory. Run all subsequent commands in this README from that directory.

```sh
cd legal_sim
python -X utf8 main.py --case cases/novatech_leak.json --llm rule --no-chroma --skip-analysis --out-dir outputs/review
```

Open `outputs/review/pipeline_report.md` and read steps 4, 10, and 11 for the exclusions, fact decisions, and verdict. Open `outputs/review/hearing_transcript.md` to see how the court reached them. This command writes to a separate review folder so the archived submission examples remain available. A successful run creates four files and ends with **claim NOT ESTABLISHED** for this case at the default 70% threshold.

### Replay the courtroom

```sh
python webapp/server.py
```

Open [the local courtroom](http://127.0.0.1:8000/) if a browser does not open automatically. Select **Last command-line run (outputs/)** from **Replay**, then press **Begin hearing** to watch the bundled NovaTech hearing. Use **New hearing** to pick or upload a case, choose **Rules only**, and run it through the same pipeline. The server shows progress while the case runs. Playback then follows the completed record. Stop the server with `Ctrl+C`.

| During playback | What to look for |
|---|---|
| Courtroom and transcript | Select a line or phase to jump to it. The speaker, caption, exhibit references, and fact beliefs follow the selected line. |
| Explanations | Inspect the module responsible for a line, the underlying draft, and any rejected model wording. |
| Dispute graph | Follow an exhibit to a fact, then to an argument and its authority. Watch an exhibit change status when the judge rules. |
| People & exhibits | Inspect a witness's statement and concessions or an exhibit's source, admissibility, and effect on belief. |
| Live graph and voices | Press `G` for the belief history, `Space` to pause, and the arrow keys to move one line. Voice availability depends on the browser and operating system. |

The replay selector reads the main `outputs/` audit and audited runs under `outputs/webapp_runs/`. A custom CLI directory such as `outputs/review/` is for inspecting files directly. For port conflicts, use `python webapp/server.py --port 8010` and open the printed address. Add `--no-browser` to suppress automatic launch. [Courtroom controls and voice settings](legal_sim/webapp/README.md)

## Case studies

Each file supplies the facts in dispute, the people and evidence available to the court, the arguments each side may make, and the fact that determines the verdict.

| Case file | Question before the court | Facts | Witnesses | Exhibits | Arguments |
|---|---|---:|---:|---:|---:|
| [NovaTech client-list leak](legal_sim/cases/novatech_leak.json) | Did Ravi send the list, given an account download, conflicting location evidence, and disputed testimony? | 4 | 5 | 10 | 4 |
| [NovaTech badge-log variant](legal_sim/cases/novatech_leak_badge.json) | Would obtaining an undiscovered badge record justify an adjournment and change the findings? | 4 | 5 | 11 | 4 |
| [Ardent Foods vendor fraud](legal_sim/cases/ardent_vendor_fraud.json) | Did the former CFO divert money through a related vendor, or do delegation and deliveries explain the invoices? | 7 | 6 | 15 | 6 |
| [Sunrise Hospital retained sponge](legal_sim/cases/sunrise_retained_sponge.json) | Do the operative record, competing accounts of closure, and later treatment establish the negligence claim? | 8 | 7 | 18 | 7 |

To explore the investigation branch, repeat the baseline run with the badge variant and compare the two reports at steps 9–11.

```sh
python -X utf8 main.py --case cases/novatech_leak_badge.json --llm rule --no-chroma --skip-analysis --out-dir outputs/badge-review
```

With these settings the court adjourns to obtain `e_badge`. The later hearing updates the findings, but the leak claim still falls below 70%. The badge record bears on presence. Sending the list is a separate proposition.

## How the simulator reaches a judgment

The CLI and web app share one engine. The web server starts `main.py` as a subprocess and converts the resulting files into a replay. The pipeline collects a numbered result for each stage. [Pipeline implementation](legal_sim/src/simulator/pipeline.py) · [Hearing orchestration](legal_sim/src/simulator/hearing.py)

| Step | Operation | What the report explains |
|---:|---|---|
| 1 | Load the case | Reads the JSON into typed facts, witnesses, exhibits, and arguments. Identifies the parties and the final claim. |
| 2 | Build the dispute graph | Connects case entities and identifies groups of mutually exclusive facts, such as competing locations. |
| 3 | Interpret evidence | Reads descriptions and witness statements, proposes supporting or contradicting links, and records disagreements. Statement analysis also identifies hedging, reported speech, and potential counterarguments. |
| 4 | Rule on admissibility | A constraint satisfaction problem (CSP) tests each exhibit and records every failed condition. An oral account of a document's contents can depend on the admissibility of the document itself. |
| 5 | Retrieve authorities | Searches using each argument's legal issue and claim. Scores legal support from the relevance, type, and direction of the retrieved authorities. |
| 6 | Assign the burdens | Creates goals for the plaintiff to establish facts and for the defendant to keep those facts below threshold or establish facts supporting the defence. |
| 7 | Plan each side's actions | A breadth-first search explores actions with prerequisites, such as obtaining, verifying, and presenting a record. Reports a plan, an already satisfied goal, or the best belief reached during an unsuccessful search. |
| 8 | Conduct the hearing | Counsel select arguments and lead exhibits, witnesses testify, and the judge hears objections. Admission, impeachment, or a concession can change beliefs and trigger replanning. |
| 9 | Investigate | Checks the heard evidence for timeline clashes. A neutral investigator uses Q-learning to explore actions on unresolved facts, starting from the admitted record. |
| 10 | Decide each fact | Compares final belief with the configured proof threshold and labels each fact accepted, rejected, or unresolved. |
| 11 | Decide the claim | Applies the threshold to the case's designated claim. If the first decision falls short and investigation identifies fresh admissible material that would resolve an outstanding fact, the court can adjourn, hear it, and decide again. |

### What the scores mean

**Admissibility** decides whether the court may count an item. The judge checks relevance, source, authenticity, certification, hearsay, competence, privilege, procedure, and dependence on another document. For example, in NovaTech the court excludes the email and then excludes a witness's account of its contents. A witness's bias ordinarily reduces the weight of admitted testimony. [Admissibility constraints](legal_sim/src/simulator/judge_agent.py)

**Factual belief** measures how strongly the evidence heard so far supports a proposition within the model. The Bayesian update starts with the fact's prior and applies likelihood ratios for supporting and contradicting items. Authenticity, opportunity to observe, elapsed time, bias, impeachment, and independent corroboration affect the weight. Mutually exclusive outcomes share a normalized distribution. A claim with `depends_on` also incorporates the beliefs of its underlying facts. [Bayesian model](legal_sim/src/simulator/bayesian_model.py)

**Legal certainty** measures how well retrieved authorities support an argument. The strongest relevant authority gets full weight, additional authorities contribute less, and authorities favouring the other side discount the score. Counsel can use factual confidence and legal certainty together to rank arguments. Minimax with alpha–beta pruning anticipates the opponent's reply, and a separate evidence search chooses lead exhibits. The judge ultimately applies the threshold to the final claim's factual belief. [Authority retrieval](legal_sim/src/simulator/legal_kb.py) · [Adversarial search](legal_sim/src/simulator/adversarial_search.py)

**Investigation reward** scores possible next actions, including interviews, inspections, examining a legal issue, and concluding. Actions cost time in the model. Relevant discoveries, contradictions, and changes in confidence can earn rewards. During the hearing the investigator seeks a confident answer in either direction. The extended analysis also demonstrates an investigator acting for one side. [Investigation environment and Q-learning](legal_sim/src/simulator/rl_agent.py)

### Worked result from the submission

In the archived NovaTech run, the court accepted that Ravi's account downloaded the file. The competing explanations for who used it remained unresolved. The leak claim received **53.3%** from its direct evidence and **63.5%** after the model incorporated access and presence. That left the plaintiff below the configured **70%** threshold.

| Proposition | Final belief | Decision |
|---|---:|---|
| Ravi's account downloaded the spreadsheet (`f_access`) | 74.5% | Accepted |
| Ravi was physically present (`f_present`) | 55.0% | Unresolved |
| The account was used remotely (`f_remote`) | 45.0% | Unresolved |
| Ravi sent the list to NovaTech (`f_leak`) | 63.5% | Unresolved. The claim was not established. |

For threshold `T`, the engine first accepts beliefs at or above `T`, then rejects beliefs at or below `1 − T`. Values between those bounds remain unresolved. The archived run used Ollama and a Chroma database. Its log identifies the model and retrieval source for readers comparing dialogue or authority rankings with a rules-only run. [Worked report](legal_sim/outputs/pipeline_report.md) · [Transcript](legal_sim/outputs/hearing_transcript.md) · [Run settings](legal_sim/outputs/end_to_end_log.md)

## Configuration and optional components

| CLI option | Behaviour |
|---|---|
| `--case PATH` | Selects a case JSON. The default is `cases/novatech_leak.json`. |
| `--standard serious` or `--standard civil` | Sets the simulator's proof threshold to 70% (default) or 50%. `--threshold 0.8`, for example, overrides the preset with 80%. These are modelling choices for the exercise. |
| `--episodes N` | Sets the number of training episodes for the investigator. Default 3000. A smaller budget can change the learned policy and the investigation outcome. |
| `--llm rule`, `auto`, or `ollama` | Uses templates, tries local Ollama with template fallback (CLI default), or requires a reachable Ollama instance with a pulled model. `--model NAME` requests a model, default `llama3.2`. |
| `--no-llm-opinion` | Skips the optional free-written model judgment while retaining the rest of an LLM-assisted run. |
| `--no-chroma` or `--chroma-dir PATH` | Uses the bundled authority file or points retrieval at an existing Chroma database. Case-specific rules and precedents can participate in either mode. |
| `--link-evidence` or `--keep-case-links` | The default link proposal stage changes an authored link only when the rule-based and model readings agree. Rules-only runs retain the authored links. The keep option uses the case links even when another proposal is available. |
| `--from-text` | Rebuilds testimony links, opportunity scores, and first-hand flags from witness statements after the evidence-linking stage. |
| `--skip-analysis` | Runs all eleven stages and writes the hearing artifacts. Omitting this flag also runs the extended module demonstrations. |
| `--out-dir PATH` | Chooses the hearing artifact directory. Defaults to `legal_sim/outputs/`. The extended module report always goes to `legal_sim/outputs/results.md`. |

**Extended analysis.** Run `python -X utf8 main.py --llm rule --no-chroma` to generate the additional NovaTech demonstrations of graph queries, minimax depths, Bayesian comparisons with excluded evidence, replanning scenarios, and investigator policies across seeds. Some demonstrations reference NovaTech-specific fact and witness IDs. Use `--skip-analysis` for the general pipeline on other cases. Run `python main.py --help` for the parser's full option list.

**Ollama.** With Ollama installed and running locally, use `ollama pull llama3.2`, then `python -X utf8 main.py --llm ollama --model llama3.2 --no-chroma --skip-analysis --out-dir outputs/model-review`. The client uses `http://localhost:11434` by default and reads `OLLAMA_HOST` for another address. Inspect the recorded model name because the client can select an installed model if the requested model family is absent. The model assists text interpretation and courtroom wording. Grounding checks compare generated lines against the draft and case record. The optional model-written judgment gets up to two revisions, and the saved version lists any remaining check failures. [Model client and grounding checks](legal_sim/src/simulator/llm.py)

**Knowledge base.** Local search ranks the bundled plain-language authority summaries using TF–IDF cosine similarity. The retriever separately searches the rules and fictional precedents declared in each case. With an existing `legal_corpus` Chroma collection, it can combine local results with vector matches using `all-MiniLM-L6-v2`. The vector path requires the LangChain Chroma and Hugging Face integrations and embedding dependencies listed in the project metadata. If vector search cannot initialize, the retriever tries the database's SQLite full-text index, then falls back to the bundled file. The submission includes the Chroma index and demo videos via Git LFS. The SQLite file is stored as a lossless ZIP split across two LFS objects to fit the 2 GiB per-file limit. To restore it after cloning, run the following commands from `legal_sim/`. The retriever detects the extracted database automatically. Use `--chroma-dir` or `LEGAL_CHROMA_DIR` to select another copy. [Bundled summaries](legal_sim/knowledge_base/supplementary_authorities.json) · [Dependency list](legal_sim/pyproject.toml)

```sh
git lfs pull
python restore_chroma.py
```

After the LFS download, allow 7 GB of free space on the project drive for restoration. The helper joins the parts temporarily, extracts the database, and checks its contents. The extracted `chroma.sqlite3` is 4,207,620,096 bytes. Its SHA-256 is `8ced691806229734c55d9439ba40dff4139a1d263ab33175240ad563bea3211d`. The rules-only quick start can run before extraction. The demo recordings are in `docs/demo/` at the repository root.

## Case-file format

Start from a supplied JSON file to retain the expected field names. Use unique IDs and update all references when renaming a fact, exhibit, witness, or argument. The loader maps the JSON directly to Python dataclasses. [Default case](legal_sim/cases/novatech_leak.json) · [Loader](legal_sim/src/simulator/case_loader.py) · [Field definitions and defaults](legal_sim/src/simulator/dispute_schema.py)

| Field | What a case author supplies |
|---|---|
| `id`, `title`, `domain`, `background_facts`, `parties` | Identify the case, explain the dispute, and map `Plaintiff` and `Defendant` to display names. |
| `facts`, `claim` | Give each proposition an ID and description. Set `claim` to the ID of the final proposition. Optional fields include a prior (default 0.5), cue phrases, an exclusive group, and dependencies with `fact`, `if_true`, and `if_false` likelihood factors. Keep dependencies acyclic. |
| `witnesses` | Supply ID, name, reliability score, and hidden knowledge. Statements, side, bias, court attendance, and concessions describe how testimony can change. A concession names its trigger, affected exhibit, and field changes. |
| `evidence` | Supply ID, type (`Testimony`, `Document`, `Digital`, or `Physical`), description, authenticity score, and `supports_fact`. Use `contradicts_fact` for an opposing link. A source witness or custodian, certificate and procedure flags, event time, location, and subject drive the applicable checks. The loader initializes `is_admissible`. |
| `arguments` | Supply ID, side, claim text, and `supported_by_evidence_ids`. Use `fact_ids` for required propositions and `legal_issue` for retrieval. The engine populates `supported_by_precedents`. |
| `setting_rules`, `precedents` | Optional authorities specific to the fictional setting. These can name required facts or identify the side a precedent favours. |

To run a new case, save it under `cases/` and pass its path with `--case`, or upload the JSON through **New hearing**. The web server expects a case object with a title, parties, claim, and non-empty fact, witness, evidence, and argument lists. The loader also requires the top-level `id`. Uploaded files are stored under `cases/uploaded/`.

## Output files and reproducibility

| Artifact | How to use it |
|---|---|
| [pipeline_report.md](legal_sim/outputs/pipeline_report.md) | Read the eleven stages in order. Contains evidence-link decisions, rulings, plans, investigation, fact beliefs, and the computed outcome. |
| [hearing_transcript.md](legal_sim/outputs/hearing_transcript.md) | Follow the hearing chronologically and connect dialogue to exhibits and changes in belief. |
| [run_audit.json](legal_sim/outputs/run_audit.json) | Inspect the structured hearing record, evidence-link proposals, model and retrieval source. The browser builds its replay from this record and the related report and case file. |
| [end_to_end_log.md](legal_sim/outputs/end_to_end_log.md) | Check the case, settings, timings, evidence links, and how each spoken line was produced. |
| [llm_calls.jsonl](legal_sim/outputs/llm_calls.jsonl) and [llm_judgment.md](legal_sim/outputs/llm_judgment.md) | Model runs record prompts and responses, one call per JSON line. The opinion file contains the selected model draft and validation results when opinion generation is enabled. |
| `results.md` | Additional module-by-module analysis generated by the full CLI run. |
| [webapp_runs/](legal_sim/outputs/webapp_runs/) | Timestamped browser runs with `webapp_meta.json` recording the command and case path. A completed run has a `run_audit.json` and appears in Replay. |

Use a fresh output directory for each comparison. The CLI overwrites files it produces and can leave optional artifacts from an earlier run in a reused directory. When comparing results, record the case, threshold, episode count, text/link settings, retrieval source, and actual model. The repository includes saved examples for inspection. The offline quick start provides an end-to-end smoke check.

## Repository guide

| Location | Responsibility |
|---|---|
| [legal_sim/main.py](legal_sim/main.py) | CLI configuration, pipeline and analysis entry point, report writing, and checks on the model-written opinion. |
| [legal_sim/src/simulator/](legal_sim/src/simulator/) | Simulation engine. Alongside the modules described above, `dispute_graph.py` handles graph and timeline queries, `nlu.py` extracts statements and evidence links, and `planner.py` implements action search and replanning. |
| [legal_sim/cases/](legal_sim/cases/) and [knowledge_base/](legal_sim/knowledge_base/) | Fictional disputes and the shared retrieval corpus. |
| [legal_sim/webapp/server.py](legal_sim/webapp/server.py) | Standard-library HTTP server, case uploads, background CLI jobs, progress, cancellation, and assembly of saved hearings for replay. |
| [legal_sim/webapp/static/](legal_sim/webapp/static/) | HTML and CSS for the interface. JavaScript handles playback (`app.js`), courtroom and portraits (`room.js`, `portraits.js`), speech, belief charts, and supporting views. |
| [legal_sim/outputs/](legal_sim/outputs/) | Saved CLI artifacts and browser runs. |
| [legal_sim/src/utils/](legal_sim/src/utils/) and [captcha_solver/](legal_sim/src/captcha_solver/) | Auxiliary corpus loaders, archive and S3 helpers, and image-text recognition code. The offline hearing runs independently of these utilities. |

The web interface reads `GET /api/cases`, `GET /api/case?file=…`, and `GET /api/runs` to populate its selectors. It submits `POST /api/run` with a selected `case_file` or uploaded `case_json`, polls `GET /api/run_status?id=…`, and can stop a job with `POST /api/cancel?id=…`. A finished run is loaded through `GET /api/show?run=…`.

## Scope and limitations

The cases, witnesses, concessions, and available evidence are authored in advance. The investigator searches within that material. Belief percentages depend on chosen priors, likelihoods, reliability adjustments, and independence assumptions. They describe the model's state during a fictional hearing and have no demonstrated calibration against real court outcomes. Retrieval scores measure text relevance, and the bundled legal materials include project-authored summaries and fictional authorities. The project's intended use is to study and inspect AI reasoning in a controlled dispute.
