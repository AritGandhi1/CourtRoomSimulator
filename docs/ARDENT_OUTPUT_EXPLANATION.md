# Ardent Foods case: explanation of the llama3.2 run

This file is written by me (Claude). It explains the saved run in `outputs/ardent_llama/` without changing or re-running it. Every number below was recomputed from the saved files (`run_audit.json`, `llm_calls.jsonl`, `pipeline_report.md`) and the case file `cases/ardent_vendor_fraud.json`, and each one matches what the run printed.

## 1. Which file is what

| File | Written by | What it holds |
|---|---|---|
| `cases/ardent_vendor_fraud.json` | me (input) | The case: 7 facts, 6 witnesses, 15 evidence items, 6 arguments, 2 fictional rules, 4 fictional precedents |
| `outputs/ardent_llama/end_to_end_log.md` | the pipeline | Every step with timings, every evidence link, every hearing line (draft and llama version, with why a version was rejected), every LLM call with prompt, answer and verdict |
| `outputs/ardent_llama/llm_calls.jsonl` | the pipeline | The raw record of all 114 calls to llama3.2, one JSON object per line |
| `outputs/ardent_llama/console_log.txt` | the pipeline | What the terminal printed during the run |
| `outputs/ardent_llama/llm_judgment.md` | **llama3.2** | A free-written judgment. The text is the model's, unchanged; only the automatic checks at the bottom were added by the code |
| `outputs/ardent_llama/hearing_transcript.md` | pipeline + llama3.2 | The hearing. 32 of the 59 lines are llama's wording; the other 27 are the pipeline's own drafts because llama's version failed a check |
| `outputs/ardent_llama/pipeline_report.md` | the pipeline | Steps 1 to 11 and the decision |
| `docs/ARDENT_OUTPUT_EXPLANATION.md` | me | This file |

Command used (Python 3.12 with the ChromaDB vector store, Ollama running llama3.2 on CPU):

```bash
py -3.12 main.py --case cases/ardent_vendor_fraud.json --llm ollama --out-dir outputs/ardent_llama
```

The run took about 31 minutes, almost all of it waiting for llama (114 calls, 1975 s in total).

**One thing to disclose.** The free-written judgment call timed out at the old 120-second limit during the run. I raised the limit for that call to 1200 s in `llm.py` and produced `llm_judgment.md` with a follow-up script that sent llama the same findings the run had computed (I checked they were identical) and appended that call to `llm_calls.jsonl` with a note. The wording is still entirely llama's.

## 2. The case in one paragraph

Ardent Foods says its former CFO, Vikram Shetty, approved fourteen invoices (Rs 1.2 crore) from Coastline Traders, a front run by his brother-in-law Rohan, and that nothing was ever delivered. Vikram says his deputy Anita approved them under delegated access while he was in Singapore, and that Coastline delivered to the Pune depot.

The **final claim** is `f_diverted` ("Vikram knowingly diverted company money to Coastline Traders"). It depends on four lower facts:

| Lower fact | If true, multiply claim odds by | If false |
|---|---|---|
| f_approved: his ERP account approved the invoices | 2.0 | 0.3 |
| f_personal: he made the approvals himself | 1.6 | 0.6 |
| f_shell: Coastline is a front for his benefit | 3.0 | 0.3 |
| f_no_goods: nothing was delivered | 2.5 | 0.4 |

Two pairs are mutually exclusive: `f_personal` / `f_delegate` (who approved) and `f_no_goods` / `f_delivered` (were goods delivered).

## 3. Step by step, with the numbers

### Step 3: Evidence linking (llama + rules)

llama3.2 and the rule-based NLU each read every evidence description and proposed which fact it supports. A link is only changed when both agree; otherwise the case file's link is kept and flagged.

- 0 links changed, 5 flagged for a human to check, 8 of 15 readings agreed with the case file.
- Example of why the policy matters: llama said Suresh's warehouse testimony (`e_warehouse`) was about who approved the invoices (`f_personal`). That is wrong; it is about deliveries. Because the rules disagreed, the case-file link (`f_no_goods`) was kept.

### Step 4: Admissibility (CSP)

Five items were excluded, each by the constraint it failed:

| Evidence | Failed | Authority quoted |
|---|---|---|
| e_whatsapp (screenshot) | Authenticity, electronic-record certificate | BSA s.63 |
| e_credit (credit report) | Procedure (pulled without consent) | BSA s.3 |
| e_counsel_memo | Privilege | BSA s.132 |
| e_whistle (anonymous tip) | Hearsay, competence | BSA s.55 |
| e_challans (defence's delivery challans) | Authenticity (no certificate) | BSA s.63 |

Excluded items never enter the Bayesian numbers. That is why arguments p3 (WhatsApp share of payments) and p4 (motive from debt) are marked as relying only on excluded evidence.

### Step 5: Law and legal certainty

For each argument, the retriever returned the case's own fictional authorities plus top hits from ChromaDB and the local knowledge base. Legal certainty is a noisy-OR over the helpful authorities, then cut for each authority that favours the other side:

```
miss = Π (1 − weight × relevance × (1 for the best one, 0.5 for the rest))
certainty = 1 − miss
for each adverse authority: certainty × (1 − 0.5 × weight × relevance)
weight: statute / setting rule 0.9, case 0.8;  authorities below relevance 0.25 are ignored
```

**p1** (Vikram approved payments to his own front):
- Rule 4 (0.9 × 0.44), Raghavender paras 69-70 (0.8 × 0.32 × 0.5), Umesh (0.8 × 0.306 × 0.5), Raghavender paras 71-72 (0.8 × 0.303 × 0.5)
- miss = 0.604 × 0.872 × 0.878 × 0.879 = 0.406, so certainty 0.594
- Kestrel Foods v. Banerjee favours the defence (relevance 0.399): 0.594 × (1 − 0.5 × 0.8 × 0.399) = **0.499 (49.9%)**

**p2** (Coastline was a sham that delivered nothing):
- SC case 2020_11_706_785 (0.8 × 0.334), Tamarind Exports (0.8 × 0.308 × 0.5); the two statutes are below 0.25 and ignored
- miss = 0.733 × 0.877 = 0.643, so certainty 0.357
- Saffron Retail v. Kaur favours the defence (0.353): 0.357 × 0.859 = **0.307 (30.7%)**

**d1** (deputy approved under delegation) gets **86.2%** because Kestrel Foods matches it with relevance 0.93.

These two numbers decide the case (see section 4).

### Step 6 and 7: Burden and planning

The plaintiff must establish f_approved, f_personal, f_shell, f_no_goods and f_diverted; the defence must establish f_delegate and f_delivered or stop the plaintiff's facts. The STRIPS planner found plans for f_approved (5 steps), f_shell (4) and f_no_goods (5), and said f_personal (best 62.1%) and f_diverted (best 57.3% at planning time) could not be pushed past 70% with the available actions alone. The defence's own facts were unreachable (f_delegate at best 47.7%, f_delivered 9.8%).

### Step 8: Hearing

**Minimax** chose the order of arguments: p1 → d1 → p2, score −0.366 (negative means the defence holds slightly the better position before evidence is weighed). A second minimax picked lead exhibits: plaintiff e_device_log, defence e_travel, plaintiff e_audit, defence e_anita.

**Reliability of each piece of evidence** (computed after cross-examination):

```
reliability = authenticity × (1 − bias, testimony only) × opportunity × e^(−0.005 × days) × 0.5 if impeached × consistency
LR = (0.5 + 0.3r) / (0.5 − 0.3r)
```

| Evidence | Points to | Reliability | LR | Why it is that size |
|---|---|---|---|---|
| e_erp_log | f_approved | 0.759 | 2.67 | 0.95 × e^(−0.225) |
| e_device_log | f_personal | 0.719 | 2.52 | laptop + Singapore VPN log |
| e_audit | f_no_goods | 0.814 | 2.91 | forensic audit, 20 days old |
| e_roc | f_shell | 0.818 | 2.93 | company registry |
| e_bank_trail | f_shell | 0.775 | 2.74 | Rs 80 lakh to family trust |
| e_grn | f_no_goods | 0.696 | 2.43 | goods register |
| e_warehouse | f_no_goods | 0.314 | 1.47 | Suresh conceded he only checked Mumbai, so opportunity fell to 0.4 |
| e_travel | f_delegate | 0.288 | 1.42 | shows where he was, not who used his login (opportunity 0.4) |
| e_anita | f_delegate | 0.066 | 1.08 | bias 0.5, conceded only 3 of 14 were hers (opportunity 0.3), impeached |
| e_rohan | f_delivered | 0.049 | 1.06 | bias 0.8, impeached, inconsistent (0.6) |

**Bayes, fact by fact** (prior 50%, odds multiplied by each LR; exclusive pairs share one set of odds):

- f_approved: 1 × 2.671 = 2.671 odds, so **72.8%**
- f_personal vs f_delegate: 2.516 / 1.417 / 1.082 = 1.641 odds, so f_personal **62.1%**, f_delegate **37.9%**
- f_shell: 2.926 × 2.737 / 1.061 (Rohan contradicts) = 7.55 odds, so **88.3%**
- f_no_goods vs f_delivered: 2.911 × 2.434 × 1.465 / 1.061 = 9.78 odds, so f_no_goods **90.7%**, f_delivered **9.3%**

**Final claim by Jeffrey's rule.** `f_diverted` has no admissible evidence of its own (WhatsApp and the tip were excluded), so it starts at 50%. The code then averages over all 16 true/false combinations of the four lower facts, weighting each by its probability. Two of the sixteen:

- all four true: weight 0.728 × 0.621 × 0.883 × 0.907 = 0.362; odds 1 × 2.0 × 1.6 × 3.0 × 2.5 = 24, so 96.0%
- all four false: weight 0.272 × 0.379 × 0.117 × 0.093 = 0.0011; odds 0.3 × 0.6 × 0.3 × 0.4 = 0.0216, so 2.1%

Summing all sixteen gives **80.5%**. The belief trail in `pipeline_report.md` shows it rising as each exhibit came in (44.9% → 51.9% → 55.3% → 62.7% → 72.0% → 77.4% → 81.0% → 83.0%), then easing as Suresh's concession and the defence evidence arrived, ending at 80.5%.

**Arguments phase**: p1 presented, d1 answers it, p2 presented, p1 rebuttal against d1. Strength = legal certainty × factual support: p1 0.199, p2 0.279, d1 0.327, d2 0.046. So the strongest plaintiff argument is p2 (facts 90.7%, law 30.7%) and the strongest defence argument is d1 (facts 37.9%, law 86.2%).

### Step 9: Investigation

f_personal (62.1%) and f_delegate (37.9%) stayed below 70%. The Q-learning investigator looked for an action that could settle them and chose "Conclude": no remaining action was worth its cost. No timeline clashes, no adjournment.

### Steps 10 and 11: Decision

The claim is established only if both hold:

1. the final claim f_diverted is at least 70% (serious-allegation standard): **80.5%, met**;
2. some plaintiff argument relying on f_diverted or its lower facts has legal certainty of at least 50%: **best is p1 at 49.9%, not met** (p2 is 30.7%).

**Outcome: claim NOT ESTABLISHED.** The facts are proven, but the retrieved law does not clearly attach liability to them, because Kestrel Foods and Saffron Retail (both favouring the defence) cut the certainty of p1 and p2.

**This is a knife-edge result.** p1 missed by 0.1 point. In an earlier quick run with keyword search instead of vector search, p2's retrieval scores were different and its certainty came out at 57.3%, which made the claim established. So the verdict here depends on which authorities the retriever ranks highest. A human reviewer should treat this as "facts proven, law borderline", not as a firm acquittal.

## 4. What llama3.2 actually did

| Purpose | Calls | Used |
|---|---|---|
| Evidence linking | 15 | 0 changes (only used where the rules agreed, and they agreed with the case file) |
| Sentence labels for testimony (NLU) | 6 | as a second opinion on certainty/hearsay labels |
| Rewording hearing lines | 91 | 32 accepted |
| Free-written judgment | 2 | 1 timed out, 1 is `llm_judgment.md` |
| **Total** | **114** | 1975 s |

**Why 59 of the 91 hearing rewordings were rejected.** One rejected call can fail several checks:

| Check failed | Times |
|---|---|
| Cited an id not in the pipeline's draft | 35 |
| Added a negation the draft did not have (changes the meaning) | 15 |
| Answer was not valid JSON | 10 |
| Drifted from the draft (less than half the key words kept) | 10 |
| Named a fact that is not in the case | 8 |
| Dropped computed numbers | 3 |

When a rewording is rejected, the hearing uses the pipeline's own draft, so nothing the court "says" is invented.

**What the checks do not catch.** They check ids, numbers, negations and word overlap, not meaning. A few accepted lines are weaker than their drafts:

- Line 26 (defence cross-examining Suresh): the draft asked about "Ravi", which is wrong for this case. That came from a NovaTech-specific question hard-coded in `hearing.py`, not from llama. llama then made it worse ("your bias towards him is 0.2"). **I fixed the code** (`src/simulator/hearing.py:288` now asks "how much of what you described did you actually see or check yourself?"); the saved run is unchanged, and all 42 tests still pass.
- Line 37 (plaintiff cross-examining Anita) was cut off mid-word ("isn"), because llama stopped early and the text still passed the checks.
- Line 42 (Rohan) cites the excluded `e_challans`. The id exists in the case, so the check let it through, but the exhibit was already excluded and the court did not count it.

## 5. Reading llama's judgment (`llm_judgment.md`)

The automatic checks pass: every id exists, every percentage is one the pipeline computed, and it states the same verdict (not established). Read as a judgment, though, it has errors a human should correct:

- "AR Dent Foods" instead of Ardent Foods, and placeholders "[insert case no]", "[insert date]".
- It gives wrong reasons for exclusions: e_credit was excluded for procedure (pulled without consent), not "lack of relevance"; e_counsel_memo for privilege, not "legal representation".
- Its verdict paragraph says p2 "relies on the weakest fact, f_no_goods, which is at 90.7%", which reads as if 90.7% were a weakness. The real reason is the law: no plaintiff argument reached 50% legal certainty (p1 49.9%, p2 30.7%).
- Its conclusion talks about "clear and convincing evidence", which is not the standard the simulator applied (balance of probabilities with 70% for a serious allegation).

The decision itself always comes from the pipeline (`pipeline_report.md`, step 11); llama only words it.

## 6. How to check any of this yourself

- Every LLM call: `outputs/ardent_llama/llm_calls.jsonl` (purpose, prompt, answer, accepted or rejected and why), or the readable version in `end_to_end_log.md`.
- Every hearing line with its draft: `run_audit.json` → `hearing`.
- Belief after each event: `pipeline_report.md`, step 8.
