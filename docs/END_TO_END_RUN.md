# Full end-to-end run

This is the complete run as it was actually done between 26 and 27 October 2026: from the Windows PC, to the group's GPU server, to the judgment. It covers what we typed, what went wrong along the way, how each problem was fixed, and the output each step produces.

- **Part A** sets up the GPU server (once).
- **Part B** copies the project to the server (once, plus again when files change).
- **Part C** is a normal run, with the output of every step.
- **Part D** is the problems we hit and their fixes.
- **Part E** is cleanup.
- **Part F** is the same run without a GPU, for checking results anywhere.

| | |
|---|---|
| Server | `shreya@10.10.37.22` (host `sgpu1`), RTX PRO 5000 Blackwell, 48 GB. About 24 GB is already used by other people's vLLM and Python jobs. |
| Our folder | `~/AI_Group1/legal_sim` |
| Conda env | `legal_llm` (Miniconda in `~/miniconda3`) |
| LLM | `gemma4:12b` through Ollama 0.40.11 (official GPU build), private port 11500 |
| Knowledge base | `chroma_db` (4.1 GB, vector search with `all-MiniLM-L6-v2`) + `knowledge_base/supplementary_authorities.json` |
| Case | `cases/novatech_leak.json` |

**Server rules** (from the group): create your own conda env and load the model only into it; don't access other folders on the server; when you're done, remove your processes from memory. Every command below follows them. Everything lives in `~/AI_Group1/legal_sim` or inside the `legal_llm` env, Ollama runs on its own port, and Part E stops it.

---

## Part A. Set up the server (once)

### A1. Install Miniconda in your home folder
`conda` wasn't available on the server (`conda: command not found`), so we installed our own copy. It needs no sudo.

```bash
deactivate                       # only if a venv is active
cd ~
curl -L -o Miniconda3.sh https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
bash Miniconda3.sh -b -p ~/miniconda3
rm Miniconda3.sh
source ~/miniconda3/bin/activate
conda init bash
conda --version
```

### A2. Create the env with Python and the ChromaDB packages
```bash
cd ~/AI_Group1
conda create -n legal_llm --override-channels -c conda-forge python=3.11 zstd -y
conda activate legal_llm
pip install langchain-chroma langchain-huggingface sentence-transformers
which python                     # must be .../miniconda3/envs/legal_llm/bin/python
```

`--override-channels -c conda-forge` stops conda from asking you to accept Anaconda's Terms of Service. The simulator itself uses only standard Python. These three packages are needed only for vector search in `chroma_db`. Don't `pip install -r requirements.txt`: it pulls in the scraper's heavy packages (easyocr, boto3, torch...), which the simulator doesn't use.

### A3. Install the official Ollama build into the env
```bash
cd $CONDA_PREFIX
curl -fL https://ollama.com/download/ollama-linux-amd64.tar.zst | tar --zstd -xf - -C $CONDA_PREFIX
hash -r
which ollama                     # /home/shreya/miniconda3/envs/legal_llm/bin/ollama
ollama --version                 # 0.40.11
ls $CONDA_PREFIX/lib/ollama      # must include cuda_v12 / cuda_v13
```

> **Don't use `conda install ollama`.** We tried that first. The conda-forge build (0.32.15) has CPU libraries only, so Gemma ran at 100% CPU and about 11 tokens/s, and step 3 alone took over 10 minutes. The official build runs on the GPU at about 45–50 tokens/s. Also note that the `.tgz` download now returns 404, because Ollama publishes `.tar.zst`. The server also has a separate system-wide Ollama (client 0.35.1). Always check that `which ollama` points inside the env.

### A4. Keep the settings and model files inside the env
```bash
conda env config vars set \
    OLLAMA_MODELS=$CONDA_PREFIX/ollama_models \
    OLLAMA_HOST=http://127.0.0.1:11500 \
    OLLAMA_CONTEXT_LENGTH=32768 \
    HF_HOME=$CONDA_PREFIX/hf_cache
conda deactivate
conda activate legal_llm
```

- `OLLAMA_MODELS` puts the model inside the env.
- `OLLAMA_HOST` gives us a private port (11500), so we don't collide with anyone else's Ollama. `llm.py` reads this variable, so the simulator finds the server automatically.
- `HF_HOME` keeps the 90 MB embedding model inside the env too.

### A5. Start Ollama and download Gemma
```bash
nohup ollama serve > $CONDA_PREFIX/ollama_serve.log 2>&1 &
sleep 5
grep "inference compute" $CONDA_PREFIX/ollama_serve.log      # should mention CUDA and the RTX PRO 5000
ollama pull gemma4:12b                                        # one time, about 7.6 GB
ollama run gemma4:12b "Say hello in one sentence."
ollama ps                                                     # PROCESSOR: 100% GPU
```

---

## Part B. Copy the project to the server

On the Windows PC, in **PowerShell** (not the SSH window). First create the folder on the server with `mkdir -p ~/AI_Group1/legal_sim`.

```powershell
cd C:\Users\aritg\Downloads\legal_simulator_project
scp -r main.py src knowledge_base cases pyproject.toml shreya@10.10.37.22:~/AI_Group1/legal_sim/
scp -r chroma_db shreya@10.10.37.22:~/AI_Group1/legal_sim/
```

The second command copies 4.1 GB. Only these items are needed. Skip the PDFs, the scraper scripts, `outputs\` and `__pycache__`.

> The first attempt failed with `pyproject.toml: Not a directory`, because the server address was missing at the end of the command. scp then treated the last file as the destination.

Check on the server:
```bash
cd ~/AI_Group1/legal_sim
ls                    # main.py  src  knowledge_base  cases  chroma_db  pyproject.toml
du -sh chroma_db      # about 4.1G
```

When files change on the PC later (for example after the fixes in Part D), copy just those:
```powershell
scp src\simulator\llm.py src\simulator\nlu.py src\simulator\hearing.py shreya@10.10.37.22:~/AI_Group1/legal_sim/src/simulator/
```

---

## Part C. A normal run

### C1. Start
```bash
conda activate legal_llm
cd ~/AI_Group1/legal_sim
nohup ollama serve > $CONDA_PREFIX/ollama_serve.log 2>&1 &
sleep 5
grep -n -E '"think": False|num_predict = 800|outermost' src/simulator/llm.py    # 3 lines = fixes in place
python main.py --llm ollama --model gemma4:12b
```

Optional check that Gemma answers in clean JSON before the long run:
```bash
curl -s $OLLAMA_HOST/api/chat -d '{"model":"gemma4:12b","stream":false,"think":false,"format":"json","options":{"num_predict":800},"messages":[{"role":"user","content":"Reply as JSON: {\"text\": \"one short sentence of greeting\"}"}]}' \
 | python -c "import sys,json; m=json.load(sys.stdin); print('CONTENT:', repr(m['message'].get('content'))); print('THINKING length:', len(m['message'].get('thinking') or '')); print('TOKENS:', m.get('eval_count'))"
```
A short JSON in CONTENT with TOKENS under 100 means the model is ready.

### C2. The console header
```
[KB] Using ChromaDB at /home/shreya/AI_Group1/legal_sim/chroma_db (vector search) plus the local authorities file.
[LLM] Using Ollama (gemma4:12b)
```
On the first run you'll also see `Warning: You are sending unauthenticated requests to the HF Hub`. That's harmless: it's the one-time download of the embedding model. After one successful run you can silence it with `conda env config vars set HF_HUB_OFFLINE=1`.

Then the pipeline prints steps 1 to 11. Below is what each step printed for this case, with the real numbers.

### Step 1. Input
```
Case NovaTech Client-List Leak: Brightline Pvt Ltd says its employee Ravi leaked its confidential client
list to the competitor NovaTech on the night of 12 March, around 23:40. Ravi denies it and says he was at home.
4 facts, 5 witnesses, 10 evidence items, 4 arguments (from novatech_leak.json).
```

### Step 2. Structure
```
Dispute graph: 23 nodes, 35 links.
Mutually exclusive facts: g_location = f_present, f_remote
```

### Step 3. Evidence linking (NLU + Gemma)
This is the first step that calls the LLM, about 15–20 calls. Gemma proposes a fact for each item, and a link changes only if the rules agree.

| Evidence | Supports / contradicts | Same as case file |
|---|---|---|
| e_logs | f_access / - | yes |
| e_vpn | f_remote / f_present | yes |
| e_cctv | f_present / f_remote | yes |
| e_guard | f_present / f_remote | yes |
| e_arjun | f_leak / - | yes |
| e_email | f_leak / - | yes |
| e_arjun_email | f_leak / - | yes |
| e_tip | f_leak / - | yes |
| e_memo | f_leak / - | no (rules read it differently, case file kept) |
| e_alibi | f_remote / f_present | yes |

Also printed:
```
- w_guard: "I think it was Ravi, I'm fairly sure." -> certainty 0.5
- w_anon: "Someone told me Ravi sold the list to NovaTech." -> certainty 1.0, hearsay
Counterarguments found in the testimony:
- w_guard (retraction): "To be honest I never saw his face. I said Ravi because of his height and build." -> attacks p1
- w_karan (retraction): "I fell asleep on the sofa around ten, so I can't actually say where Ravi was at 23:40." -> attacks d1
```

### Step 4. Admissibility (CSP)
| Evidence | Ruling |
|---|---|
| e_logs, e_vpn, e_cctv, e_guard, e_arjun, e_alibi | ADMITTED |
| e_email | EXCLUDED: Failed Authenticity, Electronic-record certificate |
| e_arjun_email | EXCLUDED: Failed Contents of document |
| e_tip | EXCLUDED: Failed Hearsay, Competence |
| e_memo | EXCLUDED: Failed Privilege |

### Step 5. Law
| Argument | Top authority | Legal certainty |
|---|---|---|
| p1 | Section 43, IT Act 2000 | 61.3% |
| p2 | Section 72A, IT Act 2000 | 75.2% |
| p3 | Section 66, IT Act 2000 | 64.4% with ChromaDB (64.1% local only) |
| d1 | Section 66C, IT Act 2000 | 57.5% with ChromaDB (50.6% local only) |

The ChromaDB run finds extra Supreme Court paragraphs for p3 and d1, which is why those two scores are higher than in a local-only run.

### Step 6. Burden of proof
```
Plaintiff: Establish(f_access), Establish(f_present), Establish(f_leak)
Defendant: PreventProof(f_access), PreventProof(f_present), PreventProof(f_leak), Establish(f_remote)
```

### Step 7. Planning
```
Plaintiff | Establish(f_access)      | InterviewWitness(w_it) -> VerifyEvidence(e_logs) -> VerifyTimestamp(e_logs) -> PresentExhibit(e_logs) -> EstablishFact(f_access)
Plaintiff | Establish(f_present)     | none (best reachable f_present=60.2%)
Plaintiff | Establish(f_leak)        | none (best reachable f_leak=66.5%)
Defendant | PreventProof(f_access)   | none (best reachable f_access=74.5%)
Defendant | PreventProof(f_present)  | InterviewWitness(w_it) -> VerifyEvidence(e_vpn) -> VerifyTimestamp(e_vpn) -> PresentExhibit(e_vpn)
Defendant | PreventProof(f_leak)     | RaiseObjection(e_email) -> RaiseObjection(e_arjun_email) -> RaiseObjection(e_tip) -> RaiseObjection(e_memo)
Defendant | Establish(f_remote)      | none (best reachable f_remote=56.9%)
```
"none" means no sequence of actions can get that fact to 70% with the evidence available. That's a result, not an error. It already shows that the plaintiff can't prove f_leak.

### Step 8. Hearing
This is the longest step: 53 spoken lines. With Gemma, each line is one or two LLM calls (about 2–10 s each on the shared GPU). The console marks each line `(LLM)` if Gemma's wording passed the grounding checks, or `(template)` if the draft was used.

```
Minimax line (belief scoring): p3 -> d1 -> p1 (score +0.175).
Evidence minimax (2 lead exhibits each): Plaintiff:e_logs -> Defendant:e_vpn -> Plaintiff:e_cctv -> Defendant:e_alibi.
Rulings: e_logs admitted; e_cctv admitted; e_guard admitted; e_arjun admitted; e_email sustained (Authenticity,
Electronic-record certificate); e_arjun_email sustained (Contents of document); e_tip sustained (Hearsay, Competence);
e_memo sustained (Privilege); e_vpn admitted; e_alibi admitted
Re-planning events: 3. Utterances: 53.
```
In the ChromaDB run, the evidence minimax order came out as e_cctv → e_vpn → e_guard → e_alibi (score +0.031). That's because the legal certainties feeding it were slightly different. The beliefs at the end are the same.

Belief after each event:

| Event | Belief change |
|---|---|
| e_logs admitted | f_access 50.0% → 74.5%; f_leak 47.2% → 60.5% |
| e_cctv admitted | f_present 50.0% → 71.9%; f_remote 50.0% → 28.1% |
| e_guard admitted | f_present 71.9% → 81.2% |
| Meena clarifies on cross-examination | f_present 81.2% → 77.7% |
| e_arjun admitted | f_leak 64.5% → 68.8% |
| Arjun impeached | f_leak 68.8% → 66.7% |
| e_vpn admitted | f_present 77.7% → 56.1%; f_remote 22.3% → 43.9% |
| e_alibi admitted | f_present 56.1% → 46.9%; f_remote 43.9% → 53.1% |
| Karan impeached | f_present 46.9% → 55.0%; f_remote 53.1% → 45.0%; f_leak 62.4% → 63.5% |

### Step 9. Investigation
```
Timeline clashes: e_vpn vs e_guard (8 min); e_guard vs e_alibi (0 min)
Unresolved before investigation: f_present, f_remote, f_leak
- RL on f_present: ExamineLegalIssue_p1 -> Conclude (belief after: 55.0%)
- RL on f_leak: ExamineLegalIssue_p2 -> Conclude (belief after: 63.5%)
No further investigation would settle the unresolved facts.
```

### Step 10. Fact decisions (threshold 70%)
| Fact | Belief | Decision |
|---|---|---|
| f_access: Ravi's account downloaded client_list.xlsx at 23:40 on 12 March | 74.5% | accepted |
| f_present: Ravi was physically in the office at 23:40 | 55.0% | unresolved |
| f_remote: Ravi's account was used from outside the office | 45.0% | unresolved |
| f_leak: Ravi sent the client list to NovaTech | 63.5% | unresolved |

### Step 11. Judgment
> Final claim [f_leak]: 63.5%, from its own evidence 53.3%, adjusted by the facts it depends on (f_access 74.5%, f_present 55.0%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_leak is below 70%.
>
> **Outcome: claim NOT ESTABLISHED.**

After step 11, Gemma writes its own reasoned judgment (`llm_judgment.md`, up to 3 attempts with the automatic checks), and `main.py` runs the per-module analysis for `results.md` (with 3000 RL episodes × 3 seeds × 3 facts). The run ends with:
```
Wrote .../outputs/pipeline_report.md, results.md and hearing_transcript.md
```

### C3. Check how much Gemma voiced
```bash
grep -c "(LLM)" outputs/hearing_transcript.md
grep -c "not valid JSON" outputs/hearing_transcript.md
```
Before the fixes in Part D these were **1** and **52**: Gemma voiced one line out of 53. After the fixes, the first number should be well above 1. The per-line reasons are in `outputs/end_to_end_log.md`, and every raw answer is in `outputs/llm_calls.jsonl`.

### C4. What the transcript looks like
From `outputs/hearing_transcript.md` (template wording shown; with Gemma, an accepted line is reworded with the same facts and ids):

```
## Plaintiff case
Ms. Shah: I tender e_logs: Server access log: client_list.xlsx downloaded by user ravi at 23:40.  [e_logs]
  > e_logs admitted. P(f_access) 50.0% -> 74.5%; P(f_leak) 47.2% -> 60.5%

Mr. Menon: Meena, how much of what you described did you actually see or check yourself?  [e_guard, bsa_s158]
Meena (night guard): To be honest I never saw his face. I said Ravi because of his height and build.  [e_guard]

Ms. Shah: I tender e_email: Unverified screenshot of email from Ravi's Gmail to NovaTech with client_list.xlsx.
Mr. Menon: Objection to e_email: authenticity, electronic-record certificate. See Section 63 (IEA s.65B), BSA 2023.
Judge Rao: Objection sustained. e_email is excluded (authenticity, electronic-record certificate) under
           Section 63 (IEA s.65B), Bharatiya Sakshya Adhiniyam, 2023. The court will not consider it.  [e_email, bsa_s63]

## Defendant case
Ms. Shah: Karan, you are described as Ravi's flatmate. Are you really neutral in this case?  [e_alibi, bsa_s158]
Karan (Ravi's flatmate): I fell asleep on the sofa around ten, so I can't actually say where Ravi was at 23:40.
  > Karan was impeached on cross-examination. P(f_present) 46.9% -> 55.0%; P(f_remote) 53.1% -> 45.0%

## Court investigation
Inspector Iyer: Timeline check: e_vpn and e_guard place Ravi at home and office 8 minutes apart; e_guard and
                e_alibi place Ravi at office and home 0 minutes apart. These accounts cannot all be true.

## Arguments
Ms. Shah: In answer to d1: Ravi downloaded the list in person from the office [p1]. The weak point is that
          f_remote stands at only 45.0%, and the testimony behind it (e_alibi) was impeached;
          Northstar Pvt Ltd v. Bhatia (2020) supports this.
```

When Gemma's rewording is rejected, the line keeps the draft and says why, for example:
```
Judge Rao: Objection sustained. ...
  Model rewordings rejected: not valid JSON - the grounded draft was used
```
This never changes a ruling or a number. The draft is built from the modules' results, so a rejected rewording only means that line wasn't reworded.

### C5. Output files
All in `~/AI_Group1/legal_sim/outputs/`:

| File | Use it for |
|---|---|
| `pipeline_report.md` | The 11 steps as above |
| `hearing_transcript.md` | The full hearing |
| `llm_judgment.md` | Gemma's own written judgment and the checks on it |
| `results.md` | Each module analysed separately |
| `end_to_end_log.md` | Time per step, and LLM accepted/rejected per line with reasons |
| `run_audit.json` | Draft vs final text for every line |
| `llm_calls.jsonl` | Every LLM call: purpose, raw answer, seconds, verdict |

To bring them back to the PC (in PowerShell):
```powershell
scp -r shreya@10.10.37.22:~/AI_Group1/legal_sim/outputs C:\Users\aritg\Downloads\legal_simulator_project\outputs_gemma
```

---

## Part D. Problems we hit, and the fixes

| # | Symptom | Cause | Fix |
|---|---|---|---|
| 1 | `conda: command not found` | No conda on the server | Miniconda in `~/miniconda3` (A1) |
| 2 | Conda asks to accept Terms of Service | Anaconda's default channels | `--override-channels -c conda-forge` |
| 3 | `scp ... pyproject.toml: Not a directory` | Server address missing from the command | Add `shreya@10.10.37.22:~/AI_Group1/legal_sim/` at the end |
| 4 | Stuck after step 2 for 10+ minutes; `ollama ps` says `100% CPU` | conda-forge Ollama 0.32.15 is CPU-only | Removed it, and installed the official 0.40.11 `.tar.zst` into the env (A3) |
| 5 | `curl ... ollama-linux-amd64.tgz` → 404 | Ollama now ships `.tar.zst` | Use the `.tar.zst` URL with `tar --zstd` (needs `zstd` in the env) |
| 6 | HF Hub "unauthenticated requests" warning | First download of the embedding model | Harmless; `HF_HUB_OFFLINE=1` after the first run |
| 7 | Log shows `n_gen 4470` for one answer; steps 3 and 8 very slow | Gemma 4 "thinks" before answering | `"think": False` in every request, and an 800-token cap on JSON answers (`llm.py`) |
| 8 | Almost every hearing line: "Model rewordings rejected: not valid JSON" (1 LLM line of 53) | The server copy of `llm.py` had the cap but not `"think": False`, so thinking used up the 800 tokens and the JSON never arrived | Applied `"think": False` on the server. `chat_json` now also extracts the outermost `{...}` from a reply with extra text |
| 9 | `TypeError: unhashable type: 'list'` in `nlu.py` (step 3) | Gemma returned `"supports": ["f_present"]` | `_ask_llm` takes a one-item list as its id, and treats anything else as invalid (case-file link kept) |
| 10 | (prevented) a crash on `"cites": null` or an odd sentence label | Non-list `cites`; `AttributeError` in `_llm_refine` | `hearing.py` reads `cites` only if it's a list; `nlu.py` catches `AttributeError` |

The code for fixes 7–10, as it is now in `src/simulator/`:

```python
# llm.py, OllamaLLM._post
payload = {"model": self.model,
           "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
           "stream": False, "think": False, "options": {"temperature": temperature, "seed": 7}}
if json_mode:
    payload["format"] = "json"
if json_mode and not num_predict:
    num_predict = 800
if num_predict:
    payload["options"]["num_predict"] = num_predict

# llm.py, OllamaLLM.chat_json
raw = self._post(system, user, temperature, json_mode=True)
if not raw or raw.startswith("<error"):
    return None
try:
    return json.loads(raw)
except ValueError:
    pass
# Some models wrap the JSON in ```json fences or add text around it: keep the outermost {...}
start, end = raw.find("{"), raw.rfind("}")
if start != -1 and end > start:
    try:
        return json.loads(raw[start:end + 1])
    except ValueError:
        return None
return None

# nlu.py, EvidenceLinker._ask_llm
sup, con = out.get("supports"), out.get("contradicts")
# Some models answer with a list (["f_x"]); keep a single id, otherwise treat it as invalid
sup, con = [(x[0] if len(x) == 1 else "") if isinstance(x, list) else x for x in (sup, con)]
sup, con = [x if x is None or isinstance(x, str) else "" for x in (sup, con)]

# hearing.py, Agent.say
cites_out = out.get("cites")
cand_cites = [c for c in cites_out if isinstance(c, str)] if isinstance(cites_out, list) else []
```

To check which fixes the server copy has:
```bash
grep -n -E '"think": False|num_predict = 800|outermost' src/simulator/llm.py   # 3 lines
grep -n "Some models answer with a list" src/simulator/nlu.py                   # 1 line
grep -n "AttributeError" src/simulator/nlu.py                                   # at least 1 line
grep -n "cites_out" src/simulator/hearing.py                                    # at least 1 line
```

To see why a run's LLM lines were rejected:
```bash
python - <<'EOF'
import json, collections
rows = [json.loads(l) for l in open('outputs/llm_calls.jsonl')]
print("calls:", len(rows))
print(collections.Counter((r.get('verdict') or 'none')[:40] for r in rows).most_common(8))
for r in [r for r in rows if 'not valid JSON' in (r.get('verdict') or '')][:3]:
    print('---', r['seconds'], 's:', repr((r['raw'] or '')[:250]))
EOF
```

---

## Part E. Cleanup (every time)

```bash
conda activate legal_llm
ollama stop gemma4:12b                 # unloads the model from the GPU
pkill -u $USER -f ollama               # stops your Ollama server (only your processes)
sleep 2
ps -u $USER -o pid,cmd | grep -i ollama    # only the grep line itself should remain
nvidia-smi                             # no ollama / llama-server process of yours
```
The other users' vLLM and Python processes stay in `nvidia-smi`. That's normal, so don't touch them. Gemma and the settings stay saved in the env. Next time, just do C1.

When the project is over, `conda env remove -n legal_llm` deletes the env, Ollama and the model in one go.

---

## Part F. The same run without a GPU

To check the logic anywhere (it was checked this way in the cloud on 27 October 2026):

```bash
python main.py --llm rule --no-chroma      # about 22 s; same fact beliefs and verdict
python -m unittest tests.test_simulator    # Ran 42 tests ... OK (skipped=2)
```

The step timings from that run (`end_to_end_log.md`): steps 1–6 under 0.1 s each, step 7 (planning) 2.5 s, step 8 (hearing, with RL) 7.3 s. With Gemma, the extra time is almost all LLM calls in steps 3 and 8 and in the written judgment.

To try the adjournment path:
```bash
python main.py --llm rule --no-chroma --case cases/novatech_leak_badge.json --skip-analysis
```
The RL investigator finds the badge log (`Inspect_e_badge -> Conclude`), the court adjourns to obtain it, and at the later hearing f_present rises from 55.0% to 77.5% and f_leak from 63.5% to 66.7%.
