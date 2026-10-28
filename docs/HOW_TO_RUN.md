# How to Run the Legal Simulator: Inputs, Commands and Expected Outputs

## 1. Requirements

| Need | For | Check with |
|---|---|---|
| Python 3.13 or newer | Everything | `python --version` |
| Nothing else | The simulator, tests and all five modules | — |
| Ollama + a model (optional, free) | LLM-voiced hearing (Module 5) | `ollama list` |
| `uv` + `chroma_db/` (optional) | Retrieval from the full ChromaDB corpus | `uv --version` |

All commands are run from the project folder:

```bash
cd C:\Users\aritg\Downloads\legal_simulator_project
```

## 2. Quick start (2 commands)

```bash
python -m unittest discover tests
```

Expected: `Ran 42 tests in …s` then `OK`.

```bash
python main.py --llm rule
```

Expected: about 5 to 10 seconds of console output ending with
`Wrote …\outputs\pipeline_report.md, …\outputs\results.md and …\outputs\hearing_transcript.md`.

The console first prints the **pipeline**, numbered `[ 1]` to `[11]` (see section 5.0), then
the per-module analysis.

## 3. Command-line options

| Option | Default | Meaning |
|---|---|---|
| `--case PATH` | `cases/novatech_leak.json` | The dispute to simulate |
| `--llm auto/ollama/rule` | `auto` | `auto` uses Ollama if it is running, otherwise templates; `ollama` requires it; `rule` never uses an LLM |
| `--model NAME` | `llama3.2` | Ollama model (falls back to whatever model is installed) |
| `--chroma-dir PATH` | `./chroma_db` if present | Folder of the team's ChromaDB. The environment variable `LEGAL_CHROMA_DIR` also works |
| `--standard serious/civil` | `serious` | Proof standard. `serious` = balance of probabilities with heightened scrutiny for a serious allegation (70%); `civil` = plain balance of probabilities (50%). The verdict differs (see `docs/BRIEF_REVIEW.md`) |
| `--threshold X` | from `--standard` | Override the threshold directly |
| `--episodes N` | `3000` | Q-learning training episodes per run |
| `--from-text` | off | Build testimony from the witness statements with NLU |
| `--link-evidence` | on | The LLM (rules without one) decides which fact each evidence item supports or contradicts. On by default |
| `--keep-case-links` | off | Use the case file's links instead |
| `--skip-analysis` | off | Run only the 11-step pipeline (faster) |

Environment variables: `OLLAMA_HOST` (default `http://localhost:11434`) and `LEGAL_SIM_MODEL`.

## 4. The input: a case file

The only input is a JSON case file. Its shape:

```json
{
  "id": "case_ravi",
  "title": "NovaTech Client-List Leak",
  "domain": "corporate",
  "background_facts": "One-paragraph story of the dispute.",
  "parties": {"Plaintiff": "Brightline Pvt Ltd", "Defendant": "Ravi"},
  "facts": [
    {"id": "f_present", "description": "Ravi was physically in the office at 23:40", "exclusive_group": "g_location"}
  ],
  "witnesses": [
    {"id": "w_guard", "name": "Meena (night guard)", "reliability_score": 0.85, "bias_score": 0.1, "side": "Plaintiff",
     "hidden_knowledge": "Everything she really knows ...",
     "statement": "Around half eleven a man in a grey hoodie walked in ... I think it was Ravi.",
     "concessions": [{"trigger": "clarify", "evidence_id": "e_guard",
                      "text": "I never saw his face.", "changes": {"opportunity_to_observe_score": 0.3}}]}
  ],
  "evidence": [
    {"id": "e_guard", "type": "Testimony", "description": "Guard: I think it was Ravi entering around 23:30",
     "authenticity_score": 1.0, "supports_fact": "f_present", "source_witness_id": "w_guard",
     "persuasiveness_score": 0.7, "time_elapsed_days": 30, "opportunity_to_observe_score": 0.5,
     "event_time": "23:30", "location": "office", "subject": "Ravi", "offered_by": "Plaintiff"}
  ],
  "arguments": [
    {"id": "p1", "side": "Plaintiff", "claim": "Ravi downloaded the list in person from the office",
     "supported_by_evidence_ids": ["e_logs", "e_cctv", "e_guard"], "fact_ids": ["f_access", "f_present"],
     "legal_issue": "employee without permission downloads or copies data from the employer's computer system"}
  ]
}
```

### Field reference

**Facts**

| Field | Required | Values |
|---|---|---|
| `id`, `description` | yes | text |
| `prior_probability` | no | 0 to 1 (default 0.5) |
| `exclusive_group` | no | Same text on facts that cannot both be true |

**Witnesses**

| Field | Required | Values |
|---|---|---|
| `id`, `name`, `reliability_score`, `hidden_knowledge` | yes | Reliability 0 to 1 (below 0.3 the CSP rules the witness incompetent) |
| `bias_score` | no | 0 to 1 |
| `side` | no | `Plaintiff`, `Defendant`, `Neutral` |
| `statement` | no | Plain text for NLU and for the hearing |
| `concessions` | no | `trigger` = `cross` or `clarify`; `changes` = evidence fields to overwrite |
| `appears_in_court` | no | `false` for absent witnesses |

**Evidence**

| Field | Required | Values |
|---|---|---|
| `id`, `type`, `description`, `authenticity_score`, `supports_fact` | yes | type = `Testimony`, `Document`, `Digital`, `Physical` |
| `contradicts_fact` | no | A fact id |
| `source_witness_id` or `custodian` | one is needed | Without either, the CSP fails "Source" |
| `persuasiveness_score` | no | 0 to 1; ≥ 0.7 counts as persuasive |
| `time_elapsed_days`, `opportunity_to_observe_score` | no | Reliability factors |
| `first_hand`, `privileged`, `lawfully_obtained`, `disclosed_before_hearing`, `has_certificate` | no | `true`/`false` admissibility inputs |
| `offered_by` | no | Which side tenders it |
| `event_time`, `location`, `subject` | no | For timeline conflicts ("HH:MM" or "HH:MM-HH:MM") |

**Arguments**

| Field | Required | Values |
|---|---|---|
| `id`, `side`, `claim`, `supported_by_evidence_ids` | yes | — |
| `fact_ids` | no | Facts that must all hold. If missing, they are taken from the evidence |
| `legal_issue` | no | Retrieval query. If missing, the claim is used |

Save files as UTF-8 **without** a byte-order mark. In Notepad choose "UTF-8", not "UTF-8 with BOM".

## 5. Expected output, section by section

### 5.0 The pipeline (`outputs/pipeline_report.md`)

| Step | What you should see for the default case |
|---|---|
| 1 Input | 4 facts, 5 witnesses, 10 evidence items, 4 arguments |
| 2 Structure | Dispute graph: 23 nodes, 35 links; `g_location = f_present, f_remote` |
| 3 Evidence links | A table of links; 9/10 agree with the case file; Meena's certainty 0.5; the tip flagged as hearsay; 5 counterarguments found in the testimony (e.g. Karan's statement attacks p1) |
| 4 Admissibility | e_email, e_arjun_email (binary constraint: contents of document), e_tip and e_memo EXCLUDED; the rest ADMITTED |
| 5 Law | p1: IT Act s.43, 68.6% … d1: s.66C, 58.5%; p1 and d1 counter each other; a table of the policy clauses' elements read by NLU |
| 6 Burden of proof | Plaintiff: Establish(f_access, f_present, f_leak). Defence: PreventProof(the same), Establish(f_remote) |
| 7 Planning | Plaintiff can establish f_access (5 steps); f_present is unreachable (best 60.2%) |
| 8 Hearing | `Minimax line (belief scoring): p1 -> d1 -> p3 (score +0.156)`, every ruling, the evidence-minimax order (`Plaintiff:e_cctv -> Defendant:e_vpn -> ...`), the arguments exchange (presentation, response, rebuttal), and the belief after each event |
| 9 Investigation | Two timeline clashes; RL finds nothing more to investigate; no adjournment |
| 10 Fact decisions | f_access accepted (74.5%); f_present, f_remote and f_leak unresolved |
| 11 Outcome | The judge names each side's strongest argument (p3, d1) and its major weakness, states the standard, and ends `**Outcome: claim NOT ESTABLISHED.**`. With `--standard civil`: `**Outcome: claim ESTABLISHED.**` |

With `--case cases/novatech_leak_badge.json`:
- step 9 shows `Adjournment requested for: e_badge`;
- step 11 shows the first judgment, the adjournment, `f_present: 55.0% -> 77.5%`, `f_leak: 63.5% -> 66.7%` and `**Outcome: claim NOT ESTABLISHED (after adjournment).**` (presence is proven, but the final claim, the leak, stays below 70%)

The sections below describe `outputs/results.md`, the per-module analysis.

The console and `outputs/results.md` show the same results. Below is what you should see with the
default case and `--llm rule`.

### 5.1 Header

```
[KB] No ChromaDB at ...\chroma_db; using the local authorities file only.
[LLM] Rule-based templates (no LLM).
```

### 5.2 Module 4 NLU
A table of every sentence with its fact, direction, times, hedge score and hearsay flag, for example:

| Witness | Sentence | Fact | Times | Hedge |
|---|---|---|---|---|
| w_guard | Around half eleven a man in a grey hoodie walked in … | f_present | 23:30 | 1.0 |
| w_guard | I think it was Ravi, I'm fairly sure. | f_present | – | 0.5 |
| w_anon | Someone told me Ravi sold the list to NovaTech. | f_leak | – | first-hand: **no** |

Then: `NLU drafts match the hand-coded testimony on 5/5 items.`

### 5.2b Evidence-to-fact links
One row per evidence item: the case file's supports / contradicts, what was proposed, and who
proposed it (`llm`, `rules` or `none`). Offline, with the rules, 9 of 10 agree. The memo gets no
proposal because its text names no fact, so it keeps the case file's link. The links are
only *used* when you add `--link-evidence`.

### 5.3 Module 1 admissibility

```
 - Evidence [e_logs] (Digital): ADMITTED | Passes all constraints.
 - Evidence [e_email] (Document): REJECTED | Failed Authenticity, Electronic-record certificate
 - Evidence [e_arjun_email] (Testimony): REJECTED | Failed Contents of document
 - Evidence [e_tip] (Testimony): REJECTED | Failed Hearsay, Competence
 - Evidence [e_memo] (Document): REJECTED | Failed Privilege
 GOLDEN: ['e_logs', 'e_vpn', 'e_guard', 'e_arjun']   WEAK: ['e_cctv', 'e_alibi']
 TRAGIC: ['e_email', 'e_arjun_email', 'e_tip']        JUNK: ['e_memo']
```

### 5.4 Authorities and legal certainty

| Argument | Authorities (relevance) | Legal certainty |
|---|---|---|
| p1 | IT Act s.43 (0.75); Policy cl.7(a) (0.54); SC *Arjun Panditrao Khotkar* (0.51); *Apex Data v. Mehra* (0.47, against) | 68.6% |
| p2 | IT Act s.72A (0.65); Policy cl.7(b) (0.58); SC *Tata Consultancy Services v. Cyrus Investments* (0.51) | 80.3% |
| p3 | IT Act s.66 (0.73); SC *R.N. Popli v. CBI* (0.67); *Orion v. Kapoor* (0.47, against) | 68.3% |
| d1 | IT Act s.66C (0.70); *Northstar v. Bhatia* (0.63, against); SC *Taj Mahal Hotel v. United India Insurance* (0.50) | 58.5% |

These numbers are with `chroma_db/` in the project folder (keyword search). With `--no-chroma`,
the Supreme Court rows disappear and the certainties are lower.

"Against" marks a fictional precedent favouring the other side; it lowers the argument's certainty.

### 5.5 Minimax and graph search

```
Valid arguments: ['p1', 'p3', 'd1']; detected counters: p1 <-> d1
Depth 2: score -0.60     Depth 3: score +0.15, expected exchange ['p1', 'd1', 'p3']
(persuasion scoring; the hearing uses belief scoring, so step 8 shows +0.156)
Timeline conflicts: e_vpn vs e_guard (8 min apart); e_guard vs e_alibi (0 min apart)
```

### 5.6 Module 3 beliefs

| Fact | Admissible only | If excluded evidence were counted |
|---|---|---|
| f_access | 74.5% | 74.5% |
| f_present | 52.3% | 52.3% |
| f_remote | 47.7% | 47.7% |
| f_leak | 56.7% | 94.3% |

| Argument | Factual | Total |
|---|---|---|
| p1 | 38.9% | 26.7% |
| p3 | 56.7% | 38.7% |
| d1 | 47.7% | 27.9% |
| p2 | excluded | — |

### 5.7 Module 2 plans

| Side | Goal | Plan |
|---|---|---|
| Plaintiff | Establish(f_access) | Interview w_it → Verify e_logs → VerifyTimestamp → Present → Establish |
| Plaintiff | Establish(f_present) | none (best reachable 60.2%) |
| Defendant | PreventProof(f_leak) | RaiseObjection(e_tip), RaiseObjection(e_memo) |

The two re-planning scenarios follow, each with an `EVENT:` line and the new plan or fallback.

### 5.8 Module 4 RL
Nine rows (three facts × three seeds). Typical:
`f_access: Interview_w_it -> Inspect_e_logs -> Conclude, reward ≈ 44, P 74.5%`.
No row should contain `Inspect_e_memo`. Small differences between seeds are normal.

### 5.9 Module 5 hearing
The hearing is written to `outputs/hearing_transcript.md`. It has seven phases: opening, plaintiff
case, defendant case, court investigation, arguments, closing and judgment. Lines to look for:

```
Mr. Menon: Objection to e_email: authenticity, electronic-record certificate. See Section 63 ...
Judge Rao: Objection sustained. e_email is excluded ...
Mr. Menon: Objection to e_arjun_email: contents of document. See Section 54 ...
Meena (night guard): To be honest I never saw his face. ...
Ms. Shah: Meena, on re-examination: what can you tell the court for certain?
Mr. Menon: In answer to p1: ... The weak point is that f_present stands at only 55.0% ... Apex Data Ltd v. Mehra (2019) supports this.
Ms. Shah: In rebuttal on p1: the answer d1 does not hold. ... Northstar Pvt Ltd v. Bhatia (2020) supports this.
Judge Rao: Findings: ... Plaintiff's strongest argument is p3 ... Its major weakness: ... Defence's strongest argument is d1 ...
... Recommendation: the claim is not established; ...
```

## 6. Output files

| File | Contents |
|---|---|
| `outputs/pipeline_report.md` | The 11 steps of the run, each with its result |
| `outputs/results.md` | Every module's results as tables, the re-planning logs, and a Mermaid graph of the case with the final beliefs (paste it into mermaid.live to see it) |
| `outputs/hearing_transcript.md` | The full hearing; court-record notes in italics, citations in brackets, and `(LLM)` on lines the model voiced |
| `outputs/run_log.txt` | Only when you redirect the console: `python main.py > outputs\run_log.txt` |

## 7. The full setup: llama3.2 + vector search (installed on this laptop)

Everything is now installed:
- **Ollama** with `llama3.2` (3.2B parameters; runs on the CPU, because there is no GPU);
- **vector-search packages** in Python 3.12: chromadb 1.5.9, langchain-chroma, langchain-huggingface and sentence-transformers.

Use `py -3.12` for the complete run; plain `python` (3.14) lacks the vector-search packages and
falls back to keyword search.

```bash
py -3.12 main.py --llm ollama --skip-analysis
```

| What | Expected |
|---|---|
| Time | About **16 minutes** on this laptop. Loading the embedding model takes about 1 minute; most of the rest is llama3.2 on the CPU. Without `--skip-analysis`, add a few minutes |
| Header | `[KB] Using ChromaDB at …\chroma_db\chroma_db (vector search) …` and `[LLM] Using Ollama (llama3.2) …` |
| Step 3 | Links agreed by the LLM and the rules show as `llm+rules`. When llama3.2 disagrees with the rules (it tends to link the CCTV and the guard to "used from home"), the rules' link is kept and the row says `LLM said …; not applied, check by hand` |
| Hearing | About half the lines are voiced by the model, marked `(LLM)`. The rest fall back to the grounded draft, because the model's rewording failed a check |
| Result | (Run before the final-claim change.) Fact beliefs 74.5%, 55.0%, 45.0%, 53.3% and verdict **not established**. Legal certainty differs a little, because vector search returns different Supreme Court paragraphs |

Saved outputs from a real run: `outputs/pipeline_report_llama_vector.md` and
`outputs/hearing_transcript_llama_vector.md`.

**Safety checks on every model output.** These were tightened after the first real run showed what
llama3.2 gets wrong. A rewording is rejected, and the grounded draft is used instead, if it:
- cites an id the draft did not cite (real but irrelevant ids were the main problem);
- keeps less than half of the draft's key words (meaning drift, e.g. a lawyer speaking as Ravi);
- adds a "not", "no" or "never" (a defence lawyer once argued against his own case);
- drops or invents a percentage, or (for a witness) states a time they don't know.

The judge's final recommendation must keep every number, so in practice it stays as the exact draft.

To watch Ollama while it runs: `ollama ps` (model loaded, CPU/GPU), and
`Get-Content "$env:LOCALAPPDATA\Ollama\server.log" -Wait -Tail 30`.

If you see `Ollama is not reachable`, start the Ollama app or run `ollama serve`.

## 8. Running with the team's ChromaDB

**Already set up on this laptop.** `chroma_db\chroma_db\chroma.sqlite3` is in the project folder
(collection `legal_corpus`, 105,924 chunks, 384-dimension MiniLM vectors). The code finds it
automatically, including the nested `chroma_db\chroma_db` folder, so `python main.py` uses it with
no options. The first console line says:

```
[KB] Using ChromaDB at ...\chroma_db\chroma_db (keyword search (vector search unavailable: ModuleNotFoundError)) plus the local authorities file.
```

There are two ways the simulator searches ChromaDB:

| Mode | Needs | How it searches |
|---|---|---|
| **Keyword search** (current) | nothing extra | ChromaDB keeps every chunk's text in SQLite with a full-text index. The simulator runs a BM25 keyword search on it and scores each hit by how much of the query it covers |
| **Vector search** | the RAG packages and the MiniLM model | Meaning-based similarity on the stored embeddings, as `build_vector_store.py` intended |

To switch to vector search (about 2–3 GB of downloads), run:

```bash
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install langchain-chroma langchain-huggingface sentence-transformers
python main.py
```

The header then says `(vector search)`. Optionally, run
`python add_authorities_to_chroma.py --db-dir chroma_db\chroma_db` to add the IT Act and BSA summaries
to the database itself; it writes to the database, so keep a copy first.

Other options:
- `--chroma-dir PATH` points to a database elsewhere.
- `--no-chroma` ignores it and uses only the local file.

What to expect: Supreme Court paragraphs appear among each argument's authorities, cited by case title
when the paragraph contains it (e.g. *Arjun Panditrao Khotkar v. Kailash Kushanrao Gorantyal* (2020)),
otherwise as `SC case <id> (<year>), paras a-b`. The corpus covers constitutional, corporate and tax
cases, so for this data-leak case the hits are loosely related. They raise legal certainty slightly;
they never lower it, because they carry no "favours" side.

If you see `Could not open ChromaDB`, the simulator carries on with the local file, and the message
gives the reason.

## 9. Running single modules

```bash
python -m src.simulator.adversarial_search   # categories, counters, minimax
python -m src.simulator.planner              # plaintiff plans for three facts
python -m src.simulator.rl_agent             # trains and replays the investigator
```

To use a module in your own Python code:

```python
from src.simulator.case_loader import load_case
from src.simulator.judge_agent import JudgeAgent
from src.simulator.bayesian_model import BayesianBeliefNetwork

d = load_case()
JudgeAgent("Rao").preside_over_admissibility(d)
print(BayesianBeliefNetwork(d).compute())   # {'f_access': 0.745..., 'f_present': 0.523..., ...}
```

## 10. Experiments to try (and what should happen)

| Change in `cases/novatech_leak.json` | Expected effect |
|---|---|
| Add `"has_certificate": false` to `e_vpn` | The VPN log is excluded; P(f_present) rises to 78.0%; the plaintiff's planner now establishes presence, with a step `RaiseObjection(e_vpn: Electronic-record certificate)` |
| Set `w_arjun` `bias_score` to `0.0` | Arjun's testimony gains weight; f_leak rises; he is no longer cross-examined for bias |
| Remove `"privileged": true` from `e_memo` | The memo is still excluded, because its description contains "attorney" (the keyword fallback) |
| Remove Karan's concession | His alibi keeps its weight; presence ends lower |
| `--standard civil` | Threshold 50%: the final claim f_leak (63.5%) passes and the claim is **established** |
| `--from-text`, after editing a `statement` (e.g. "I clearly saw Ravi") | NLU sets the hedge to 1.0 and the guard testimony weighs more |

Run the tests again after editing the case. Some tests check the default numbers, so they will fail
on purpose for a changed case. Restore the file to get back to 42/42.

## 11. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `JSONDecodeError: Unexpected UTF-8 BOM` | The case file was saved with a BOM | Re-save it as plain UTF-8 |
| `ModuleNotFoundError: src` | Run from the wrong folder | `cd` into the project folder first |
| Garbled ✓ or ⚖ characters in the console | Windows console encoding | Run `set PYTHONIOENCODING=utf-8` (cmd) or `$env:PYTHONIOENCODING='utf-8'` (PowerShell) |
| RL policies differ from the expected output | Different seed or episode count | Use the default `--episodes 3000`; seeds 0 to 2 are fixed |
| Hearing lines all `(template)` with `--llm auto` | Ollama is not running | Start Ollama, or ignore it (templates are fine) |
