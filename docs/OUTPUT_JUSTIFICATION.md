# Output Justification: How Every Value in the llama3.2 Run Was Produced

This document explains the outputs of the real end-to-end run, **as they are**:

- `outputs/pipeline_report_llama_vector.md`
- `outputs/hearing_transcript_llama_vector.md`

They came from one command, with no human intervention during the run:

```bash
py -3.12 main.py --llm ollama --skip-analysis
```

That run used llama3.2 through Ollama, vector search over the team's ChromaDB, and the case file
`cases/novatech_leak.json`.

> **Note (26 October):** this run was made *before* the final-claim change (see `docs/CHANGES.md`).
> In it, the leak is 53.3% from its own evidence only. With the current code, the leak also depends
> on access and presence, and comes out at 63.5%; the verdict is the same.

**How this document was checked.** The run was **not** repeated. Every number below was recomputed
by hand from the formulas in the code. A side script (it writes nothing to `outputs/`) re-ran the
same code *without* the LLM to read off intermediate values; every value it produced matches the
saved report. The LLM never changes a number (section 1), which is why that is possible.

---

## 1. Who did what: the division of labour

| Decision or value | Produced by | LLM involved? |
|---|---|---|
| Which facts are in dispute, and the arguments | Case file (author's input) | No |
| Which fact each evidence item supports | LLM proposes; the rule-based NLU checks | **Yes**, but only applied where the rules agree (section 3) |
| Admitted or excluded | Admissibility CSP (`judge_agent.py`) | No |
| Laws and precedents for each argument | Vector search over ChromaDB, the local statute file, and the case's fictional authorities | No (embeddings, not the chat model) |
| Legal certainty, % per argument | Noisy-OR formula (`bayesian_model.py`) | No |
| Each side's plan | Planner, breadth-first search (`planner.py`) | No |
| Which argument to open with, order of exhibits | Minimax (`adversarial_search.py`) | No |
| Who is cross-examined, and on what ground | Planner's impeachment grounds | No |
| What each witness concedes | Case file (`concessions`) | No |
| Belief in each fact after each event | Bayesian network (`bayesian_model.py`) | No |
| What to investigate next | Q-learning agent (`rl_agent.py`) | No |
| Verdict, strongest argument, weaknesses | Judgment logic (`hearing.py`) | No |
| **The wording of each line in the hearing** | Pipeline draft, optionally reworded by the LLM | **Yes**, for 25 of 53 lines (section 9) |

In short, **llama3.2 influenced two things**: a proposal for each evidence link (checked), and the
phrasing of 25 lines. Every number, ruling and decision comes from the code.

---

## 2. Step 1–2: Input and structure

- The case file supplies 4 facts, 5 witnesses, 10 evidence items and 4 arguments.
- `f_present` and `f_remote` share the exclusive group `g_location`, so their probabilities always
  add up to 100%.
- The dispute graph has 23 nodes (5 witnesses + 4 facts + 10 evidence + 4 arguments) and 35 links.

---

## 3. Step 3: How the LLM's evidence links were handled

For each item, llama3.2 was sent the fact list and the item's text, and asked for
`{"supports": …, "contradicts": …}`. The rule-based NLU read the same text independently.

| Evidence | llama3.2 said | Rules said | Used | Why |
|---|---|---|---|---|
| e_logs | f_access | f_access | f_access | Both agree (`llm+rules`) |
| e_vpn | f_remote / f_present | same | same | Both agree |
| e_cctv | **f_remote** / f_present | f_present / f_remote | **rules** | Disagreement: the LLM's link was flagged "check by hand" and not applied |
| e_guard | **f_remote** / f_present | f_present / f_remote | **rules** | Disagreement, flagged |
| e_arjun | f_leak | f_leak | f_leak | Both agree |
| e_email | **f_remote** / f_present | f_leak | **rules** | Disagreement, flagged |
| e_arjun_email | f_leak | f_leak | f_leak | Both agree |
| e_tip | **f_remote** / f_present | f_leak | **rules** | Disagreement, flagged |
| e_memo | f_leak | *(no reading)* | f_leak (LLM) | The rules found no fact in "attorney memo", so the LLM's answer was used |
| e_alibi | f_remote / f_present | same | same | Both agree |

**Result:** all 10 links in use match the case file. Without this check, llama3.2's four wrong
links would have put "in the office" at 8.6%, as happened in the first real run.

---

## 4. Step 4: Admissibility (CSP)

Each item has to satisfy every constraint. The failures:

| Item | Failed constraint | The rule in the code |
|---|---|---|
| e_email | Authenticity, certificate | authenticity 0.35 < 0.4, and `has_certificate` is false |
| e_arjun_email | Contents of document (binary) | it describes e_email, which itself failed |
| e_tip | Hearsay, competence | `first_hand` is false; the tipster's reliability 0.2 < 0.3 |
| e_memo | Privilege | `privileged` is true |

The other six items pass every constraint and are admitted.

---

## 5. Step 5: Legal certainty, calculated

**Retrieval.** For each argument the query is "legal issue + claim". It goes to:
- **ChromaDB vector search** (MiniLM embeddings, cosine relevance),
- the local IT Act/BSA file (TF-IDF),
- the case's fictional authorities (TF-IDF; at most 2 per argument).

**Formula.**
1. Keep authorities with relevance ≥ 0.25.
2. Weight each one: statute or setting rule 0.9, case 0.8.
3. Supportive authorities are combined by **noisy-OR**: `1 − Π(1 − w·r)`. The best counts fully;
   each further one counts half.
4. Each **adverse** authority (one that favours the other side) multiplies the result by
   `(1 − 0.5·w·r)`.

### p1, download in person: **61.3%**

Retrieved:

| Authority | Relevance | Used? |
|---|---|---|
| IT Act s.43 | 0.752 | yes |
| Policy cl.7(a) | 0.537 | yes |
| *Apex Data v. Mehra* | 0.469 | yes; **favours the defence** |
| *Engineering Analysis Centre v. CIT* (SC, from ChromaDB) | 0.248 | no, below 0.25 |
| IT Act s.66 | 0.245 | no, below 0.25 |

Calculation:
- s.43: 0.9 × 0.752 = 0.677. cl.7(a): 0.9 × 0.537 = 0.483, counted at half.
- Supportive: 1 − (1 − 0.677)(1 − 0.242) = 1 − 0.323 × 0.758 = **0.755**
- Adverse *Apex*: × (1 − 0.5 × 0.8 × 0.469) = × 0.812 → **0.613**

### p2, emailed it: **81.1%**

Inputs (all supportive):
- s.72A: 0.9 × 0.652 = 0.587
- cl.7(b): 0.9 × 0.581 = 0.523 (half: 0.261)
- cl.7(a): 0.9 × 0.419 = 0.377 (half: 0.189)
- Arbitration Act s.70 (ChromaDB): 0.9 × 0.297 = 0.267 (half: 0.134)
- SC case paragraph (ChromaDB): 0.8 × 0.293 = 0.234 (half: 0.117)

Result: 1 − 0.413 × 0.739 × 0.811 × 0.866 × 0.883 = **0.811**. No adverse authority.

(p2 is excluded later anyway, because none of its evidence is admissible.)

### p3, motive: **64.4%**

Supportive:
- s.66: 0.9 × 0.729 = 0.656
- cl.7(b): 0.361 (half)
- SC 2009 paragraph: 0.293 (half)
- *Iridium India v. Motorola* (SC): 0.286 (half)

Combined: 1 − 0.344 × 0.820 × 0.854 × 0.857 = **0.794**.

Adverse: *Orion v. Kapoor* (motive alone cannot prove disclosure): × (1 − 0.5 × 0.8 × 0.473) = × 0.811 → **0.644**.

### d1, remote use: **57.5%**

Supportive:
- s.66C: 0.9 × 0.702 = 0.632
- two SC paragraphs: 0.310 and 0.308 (half)
- *Zenith v. Rao*: 0.253 (half; it favours the defence, the same side as d1)

Combined: 1 − 0.368 × 0.845 × 0.846 × 0.874 = **0.770**.

Adverse: *Northstar v. Bhatia* (a bare claim of third-party use is not enough): × (1 − 0.5 × 0.8 × 0.634) = × 0.746 → **0.575**.

---

## 6. Step 7: Plans (why "unreachable")

The planner declares a fact **established** only when the court's belief reaches 70% on the record,
and the record includes the other side's evidence.

- **f_access:** the server log alone gives 74.5% (section 8), so the plaintiff has a 5-step plan.
- **f_present:** even with the CCTV and the guard presented, and Karan cross-examined, the VPN log
  holds it at **60.2%** at best. No plan exists.
- **f_leak:** Arjun's testimony alone gives at most **56.7%**. No plan exists.
- **The defence's plans:** the defence can keep f_present below 70% by presenting the VPN log. It can
  keep f_leak below 70% by objecting to the email, the tip and the memo.

---

## 7. Step 8: Strategy (minimax), calculated

An argument's strength is P(all its facts) × legal certainty. A defence argument that counters a
plaintiff argument already played counts **double**.

**At the opening**, the lawyers foresee the beliefs from all admissible evidence:
f_access 74.5%, f_present 52.3%, f_remote 47.7%, f_leak 56.7%.

| Argument | Strength |
|---|---|
| p1 | 0.745 × 0.523 × 0.613 = 0.239 |
| p3 | 0.567 × 0.644 = 0.365 |
| d1 | 0.477 × 0.575 = 0.274 |

The line p3 → d1 → p1 scores 0.365 + 0.239 − 2 × 0.274 = **+0.055**. d1 counts double because it
counters p1, which is played in the same line.

The opposite order, p1 → d1 → p3, contains the same three arguments and gets the same score. The
tie goes to the higher legal certainty, p3 (64.4% > 61.3%). That is why plaintiff counsel opened
with **motive**. This differs from the template-only run, where keyword search gave p1 the higher
certainty.

**Order of exhibits.** A second minimax over evidence, with two lead exhibits per side, gave
Plaintiff e_cctv → Defence e_vpn → Plaintiff e_guard → Defence e_alibi. So Meena was called before
Priya.

**Arguments phase.** This used the beliefs actually reached in the hearing:

| Argument | Strength |
|---|---|
| p1 | 0.745 × 0.550 × 0.613 = 0.251 |
| p3 | 0.533 × 0.644 = 0.343 |
| d1 | 0.450 × 0.575 = 0.259 |

The line was p3 (presentation), then d1 (presentation; it does not counter p3), then p1 (presented
as a *response*, because p1 counters d1). The defence then **rebutted** with *Apex Data* and the VPN
log.

---

## 8. Step 8: Every belief change, calculated

**Reliability of an item:**

> r = authenticity × (1 − bias, testimony only) × opportunity × e^(−0.005·days) × (0.5 if impeached) × consistency

**Likelihood ratio:**

> LR = (0.5 + 0.3r) / (0.5 − 0.3r)

The odds of the outcome the item favours are multiplied by LR. The decay factor e^(−0.005 × 30) is 0.861.

| Event (in hearing order) | Reliability r | LR | Calculation | Result |
|---|---|---|---|---|
| e_cctv admitted | 0.85 × 0.861 = 0.732 | 2.565 | odds(present) 1 → 2.565 | **71.9%** |
| e_guard admitted | 1 × 0.9 × 0.5 × 0.861 = 0.387; × 1.1, because the CCTV backs it = 0.426 | 1.687 | 2.565 × 1.687 = 4.326 | **81.2%** |
| Meena clarifies (opportunity 0.5 → 0.3) | 0.9 × 0.3 × 0.861 × 1.1 = 0.256 | 1.362 | 2.565 × 1.362 = 3.494 | **77.7%** |
| e_logs admitted | 0.95 × 0.861 = 0.818 | 2.926 | odds(access) 1 → 2.926 | **74.5%** |
| e_arjun admitted | 1 × (1 − 0.7) × 1 × 0.741 (60 days) = 0.222 | 1.308 | odds(leak) → 1.308 | **56.7%** |
| Arjun impeached for bias (× 0.5) | 0.111 | 1.143 | odds(leak) → 1.143 | **53.3%** |
| e_vpn admitted (favours remote) | 0.9 × 0.861 = 0.775 | 2.737 | odds(present) 3.494 / 2.737 = 1.277 | **56.1%** |
| e_alibi admitted (favours remote) | 1 × 0.4 × 0.8 × 0.861 = 0.275; × 1.1, because the VPN log backs it = 0.303 | 1.444 | 1.277 / 1.444 = 0.884 | **46.9%** |
| Karan impeached (× 0.5) and concedes (opportunity 0.8 → 0.2) | 0.4 × 0.2 × 0.861 × 0.5 × 1.1 = 0.038 | 1.047 | 1.277 / 1.047 = 1.220 | **55.0%** |

f_remote is always 1 − f_present (45.0% at the end). The excluded items (email, Arjun's account of
it, tip, memo) contribute nothing.

---

## 9. Step 8: The transcript, line by line: whose words?

Each line starts as a **draft** written by the code from the decisions above. llama3.2 was asked to
reword it. A rewording was **kept** only if it passed every check:
- it cites only ids the draft cites;
- it keeps at least 50% of the draft's key words;
- it adds no "not", "no" or "never";
- it keeps every percentage and invents none;
- a witness states no time outside their knowledge.

Otherwise the draft was used. The draft for each line was confirmed with the side script.

| # | Phase | Speaker | Words used | Note |
|---|---|---|---|---|
| 0 | Opening | Judge | **LLM** | Same content: case, parties, burden of proof |
| 1 | Opening | Ms. Shah | **LLM** | Opens with p3, then p1, citing s.66, as minimax chose |
| 2 | Opening | Mr. Menon | **LLM** | d1 with s.66C. It says "raising a possibility", which matches the draft |
| 3 | Plaintiff case | Ms. Shah → Meena | **LLM** | The question is reworded |
| 4 | | Meena | **LLM** | Her statement, reworded. "although I'm fairly certain" is clumsy but not wrong |
| 5 | | Ms. Shah tenders e_cctv | Draft | |
| 6 | | Ms. Shah tenders e_guard | **LLM** | |
| 7 | | Mr. Menon cross-examines Meena | **LLM** | The question is cut short in the output ("yet you didn"): a model truncation that the checks did not catch |
| 8 | | Meena concedes | **LLM** | The concession is from the case file; the wording is the model's |
| 9 | | Ms. Shah re-examines | Draft | |
| 10 | | Meena (re-examination) | **LLM** | Adds the 30 metres and the poor lighting, both from her own `hidden_knowledge`, so allowed |
| 11–12 | | Ms. Shah / Priya | **LLM** | Priya's line says both logs show the download; strictly only the server log does. A small wording inaccuracy, with no effect on any number |
| 13 | | tender e_logs | Draft | |
| 14–16 | | Ms. Shah / Arjun / tender | **LLM** | |
| 17–19 | | e_email: tender, objection, ruling | Draft | |
| 20 | | tender e_arjun_email | **LLM** | It calls it "a copy of the email". In fact it is Arjun's spoken account, but the ruling (line 22) is computed correctly |
| 21–28 | | objections, Arjun's cross- and re-examination, e_tip | Draft | |
| 29 | | Judge on e_tip | **LLM** | Same ruling and section (s.55) |
| 30–32 | | e_memo: tender, objection, ruling | **LLM** | Same ruling and section (s.132) |
| 33–34 | Defence case | Mr. Menon / Priya | **LLM** | |
| 35–36 | | tender e_vpn, question to Karan | Draft | |
| 37–38 | | Karan / tender e_alibi | **LLM** | Karan keeps to his statement, as intended |
| 39 | | Ms. Shah cross-examines Karan | Draft | |
| 40 | | Karan concedes | **LLM** | "fell asleep … around 22:00". The time is in his `hidden_knowledge`, so it was accepted |
| 41–42 | | re-examination | Draft | |
| 43–45 | Investigation | Inspector Iyer | Draft | |
| 46–48 | Arguments | presentations and the response | Draft | The model's rewordings failed the checks, so the drafts were kept |
| 49 | Arguments | Mr. Menon's rebuttal | **LLM** | **Weakest line.** The draft says p1 fails because f_present is only 55.0% and the VPN log points the other way (*Apex Data*). The model's version keeps those ids and words but argues it confusingly. It passed the checks; its meaning is only loosely kept |
| 50–51 | Closing | both sides | Draft | |
| 52 | Judgment | Judge | Draft | The judgment must keep every number, so the exact draft stands |

**Totals:** 25 lines in the model's words, 28 drafts. The exact reason each of the 28 rewordings was
rejected was **not saved** by that run, so it cannot be recovered from the files. The checks that can
reject a line are listed above.

**What the transcript does not depend on.** Even where the wording came from llama3.2, the facts
in it (rulings, sections, concessions, probabilities) came from the code. Lines 7, 12, 20 and 49 show
where the model's phrasing was imperfect. None of them changes a ruling, belief or the verdict.

---

## 10. Step 9: Investigation

- **Timeline:**
  - The guard (office, 23:30) and the VPN log (home, 23:38) are 8 minutes apart, which is less than
    the 30 minutes treated as possible travel.
  - The guard and the alibi (home, 20:00–06:00) overlap in time.
- **RL:** a neutral Q-learning agent was trained on a copy of the case, starting from everything
  already admitted. Every admissible item has already been heard, so no inspection can move the
  belief. The best policy is to examine the law (+10 × certainty at the conclusion, minus the cost)
  and conclude. So it reports that no further fact-finding step would change the belief, and **no
  adjournment** is requested.

---

## 11. Steps 10–11: Fact decisions and the verdict

| Fact | Belief | Rule | Decision |
|---|---|---|---|
| f_access | 74.5% | ≥ 70% | accepted |
| f_present | 55.0% | between 30% and 70% | unresolved |
| f_remote | 45.0% | between 30% and 70% | unresolved |
| f_leak | 53.3% | between 30% and 70% | unresolved |

**Verdict rule.** The claim is established only if some plaintiff argument has *every* fact it needs
at or above 70%, and legal certainty of at least 50%.
- p1 needs f_present (55.0%): fails.
- p3 needs f_leak (53.3%): fails.
- p2 has no admissible evidence.

So the claim is **not established**.

**Strongest arguments.** Total = facts × law:
- p3: 0.533 × 0.644 = **0.343**, which beats p1 at 0.745 × 0.550 × 0.613 = 0.251.
- d1: 0.450 × 0.575 = 0.259.

**Major weaknesses.** Each is the argument's lowest fact, the reason it is low, and an authority
favouring the other side:
- **p3:** f_leak at 53.3%; Arjun's testimony was impeached; *Orion v. Kapoor* applies.
- **d1:** f_remote at 45.0%; Karan's alibi was impeached; *Northstar v. Bhatia* applies.

---

## 12. Can you reproduce it?

- **The numbers:** yes, exactly. Run `py -3.12 main.py --llm rule --skip-analysis` (no LLM, same
  vector search). The beliefs, certainties, plans, rulings and verdict are identical, because none
  of them depends on the LLM.
- **The wording:** run the original command again. Ollama is called with a fixed seed and low
  temperature, so the wording should be very close, though exact repeatability is not guaranteed on
  every machine.
