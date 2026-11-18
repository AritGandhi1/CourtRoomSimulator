# End-to-end log: NovaTech Client-List Leak

- Started: 2026-11-12 13:41:45; total time 0.7 min
- Command: `main.py --case /sessions/rcw-013cazoif3uublhfbkxuze2g/mnt/legal_sim_from_server/legal_sim/cases/novatech_leak.json --skip-analysis --llm rule --out-dir /sessions/rcw-013cazoif3uublhfbkxuze2g/mnt/legal_sim_from_server/legal_sim/outputs/webapp_runs/20261112-134145_novatech_leak`
- Case file: `/sessions/rcw-013cazoif3uublhfbkxuze2g/mnt/legal_sim_from_server/legal_sim/cases/novatech_leak.json`
- Knowledge base: ChromaDB legal_corpus at /sessions/rcw-013cazoif3uublhfbkxuze2g/mnt/legal_sim_from_server/legal_sim/chroma_db/chroma_db (keyword search) + local TF-IDF (knowledge_base/supplementary_authorities.json)
- LLM: none (templates)
- Proof threshold: 70%

## 1. Steps

| Step | Took (s) |
|---|---|
| 1. Input: case details | 0.0 |
| 2. Structure: case objects and dispute graph | 0.0 |
| 3. Evidence linking (NLU / LLM) | 0.0 |
| 4. Admissibility (CSP) | 0.0 |
| 5. Law: retrieval and legal certainty | 20.9 |
| 6. Burden of proof: who must prove what | 0.0 |
| 7. Planning: each lawyer's path | 1.5 |
| 8. Hearing | 19.4 |
| 9. Investigation | 0.0 |
| 10. Fact decisions (threshold 70%) | 0.0 |
| 11. Outcome: judgment | 0.0 |

Full results of every step: `pipeline_report.md`.

## 2. Evidence links (step 3)

| Evidence | Used | Source | Note |
|---|---|---|---|
| e_logs | f_access / - | case file (rules agree) |  |
| e_vpn | f_remote / f_present | case file (rules agree) |  |
| e_cctv | f_present / f_remote | case file (rules agree) |  |
| e_guard | f_present / f_remote | case file (rules agree) |  |
| e_arjun | f_leak / - | case file (rules agree) |  |
| e_email | f_leak / - | case file (rules agree) |  |
| e_arjun_email | f_leak / - | case file (rules agree) |  |
| e_tip | f_leak / - | case file (rules agree) |  |
| e_memo | f_leak / - | case file |  |
| e_alibi | f_remote / f_present | case file (rules agree) |  |

## 3. Hearing lines: draft vs what was said

| # | Phase | Speaker | Words used | Reasons LLM rewordings were rejected |
|---|---|---|---|---|
| 1 | Opening | Judge Rao | draft |  |
| 2 | Opening | Ms. Shah | draft |  |
| 3 | Opening | Mr. Menon | draft |  |
| 4 | Plaintiff case | Ms. Shah | draft |  |
| 5 | Plaintiff case | Priya (IT admin) | draft |  |
| 6 | Plaintiff case | Ms. Shah | draft |  |
| 7 | Plaintiff case | Ms. Shah | draft |  |
| 8 | Plaintiff case | Meena (night guard) | draft |  |
| 9 | Plaintiff case | Ms. Shah | draft |  |
| 10 | Plaintiff case | Ms. Shah | draft |  |
| 11 | Plaintiff case | Mr. Menon | draft |  |
| 12 | Plaintiff case | Meena (night guard) | draft |  |
| 13 | Plaintiff case | Ms. Shah | draft |  |
| 14 | Plaintiff case | Meena (night guard) | draft |  |
| 15 | Plaintiff case | Ms. Shah | draft |  |
| 16 | Plaintiff case | Arjun (colleague, rival for promotion) | draft |  |
| 17 | Plaintiff case | Ms. Shah | draft |  |
| 18 | Plaintiff case | Ms. Shah | draft |  |
| 19 | Plaintiff case | Mr. Menon | draft |  |
| 20 | Plaintiff case | Judge Rao | draft |  |
| 21 | Plaintiff case | Ms. Shah | draft |  |
| 22 | Plaintiff case | Mr. Menon | draft |  |
| 23 | Plaintiff case | Judge Rao | draft |  |
| 24 | Plaintiff case | Mr. Menon | draft |  |
| 25 | Plaintiff case | Arjun (colleague, rival for promotion) | draft |  |
| 26 | Plaintiff case | Ms. Shah | draft |  |
| 27 | Plaintiff case | Arjun (colleague, rival for promotion) | draft |  |
| 28 | Plaintiff case | Ms. Shah | draft |  |
| 29 | Plaintiff case | Mr. Menon | draft |  |
| 30 | Plaintiff case | Judge Rao | draft |  |
| 31 | Plaintiff case | Ms. Shah | draft |  |
| 32 | Plaintiff case | Mr. Menon | draft |  |
| 33 | Plaintiff case | Judge Rao | draft |  |
| 34 | Defendant case | Mr. Menon | draft |  |
| 35 | Defendant case | Priya (IT admin) | draft |  |
| 36 | Defendant case | Mr. Menon | draft |  |
| 37 | Defendant case | Mr. Menon | draft |  |
| 38 | Defendant case | Karan (Ravi's flatmate) | draft |  |
| 39 | Defendant case | Mr. Menon | draft |  |
| 40 | Defendant case | Ms. Shah | draft |  |
| 41 | Defendant case | Karan (Ravi's flatmate) | draft |  |
| 42 | Defendant case | Mr. Menon | draft |  |
| 43 | Defendant case | Karan (Ravi's flatmate) | draft |  |
| 44 | Court investigation | Inspector Iyer | draft |  |
| 45 | Court investigation | Inspector Iyer | draft |  |
| 46 | Court investigation | Inspector Iyer | draft |  |
| 47 | Arguments | Ms. Shah | draft |  |
| 48 | Arguments | Mr. Menon | draft |  |
| 49 | Arguments | Ms. Shah | draft |  |
| 50 | Arguments | Ms. Shah | draft |  |
| 51 | Closing | Ms. Shah | draft |  |
| 52 | Closing | Mr. Menon | draft |  |
| 53 | Judgment | Judge Rao | draft |  |

Each line's draft and final text are in `run_audit.json`.

## Outcome

**Claim not established**.

> Findings: Ravi's account downloaded client_list.xlsx at 23:40 on 12 March [f_access]: 74.5%; Ravi was physically in the office at 23:40 [f_present]: 55.0%; Ravi's account was used from outside the office (home IP via VPN) [f_remote]: 45.0%; Ravi sent the client list to the competitor NovaTech [f_leak]: 63.5%. Excluded and not considered: e_email, e_arjun_email, e_tip, e_memo. Plaintiff's strongest argument is p3 (Ravi had motive to harm the company; facts 63.5%, law 68.3%). Its major weakness: f_leak stands at only 63.5%, and the testimony behind it (e_arjun) was impeached; Orion Ltd v. Kapoor (2016) supports this. Defence's strongest argument is d1 (Account was used remotely; someone else may have had Ravi's credentials; facts 45.0%, law 58.5%). Its major weakness: f_remote stands at only 45.0%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. Unresolved: f_present, f_remote, f_leak. Final claim [f_leak] (Ravi sent the client list to the competitor NovaTech): 63.5%, from its own evidence 53.3%, adjusted by the facts it depends on (f_access 74.5%, f_present 55.0%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_leak is below 70%.

