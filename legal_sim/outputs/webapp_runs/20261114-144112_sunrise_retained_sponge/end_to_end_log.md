# End-to-end log: Sunrise Hospital Retained-Sponge Negligence

- Started: 2026-11-14 14:41:17; total time 1.1 min
- Command: `main.py --case C:\Users\aritg\Downloads\legal_sim_from_server\legal_sim\cases\sunrise_retained_sponge.json --skip-analysis --llm auto --out-dir C:\Users\aritg\Downloads\legal_sim_from_server\legal_sim\outputs\webapp_runs\20261114-144112_sunrise_retained_sponge --standard serious`
- Case file: `C:\Users\aritg\Downloads\legal_sim_from_server\legal_sim\cases\sunrise_retained_sponge.json`
- Knowledge base: ChromaDB legal_corpus at C:\Users\aritg\Downloads\legal_sim_from_server\legal_sim\chroma_db\chroma_db (keyword search) + local TF-IDF (knowledge_base/supplementary_authorities.json)
- LLM: none (templates)
- Proof threshold: 70%

## 1. Steps

| Step | Took (s) |
|---|---|
| 1. Input: case details | 0.0 |
| 2. Structure: case objects and dispute graph | 0.0 |
| 3. Evidence linking (NLU / LLM) | 0.1 |
| 4. Admissibility (CSP) | 0.0 |
| 5. Law: retrieval and legal certainty | 22.0 |
| 6. Burden of proof: who must prove what | 0.0 |
| 7. Planning: each lawyer's path | 13.6 |
| 8. Hearing | 31.8 |
| 9. Investigation | 0.0 |
| 10. Fact decisions (threshold 70%) | 0.0 |
| 11. Outcome: judgment | 0.0 |

Full results of every step: `pipeline_report.md`.

## 2. Evidence links (step 3)

| Evidence | Used | Source | Note |
|---|---|---|---|
| e_ct_scan | f_retained / - | case file | rules said f_first_surgery / f_second_surgery; case file kept, check by hand |
| e_kapoor | f_retained / - | case file (rules agree) |  |
| e_histopath | f_first_surgery / f_second_surgery | case file (rules agree) |  |
| e_sen | f_harm / f_diabetes | case file (rules agree) |  |
| e_lata | f_count_skipped / f_count_done | case file (rules agree) |  |
| e_cctv | f_count_skipped / f_count_done | case file | rules said f_first_surgery / f_second_surgery; case file kept, check by hand |
| e_ramesh | f_count_skipped / f_count_done | case file | rules said f_harm / f_diabetes; case file kept, check by hand |
| e_audit_copy | f_count_skipped / f_count_done | case file | rules said f_first_surgery / f_second_surgery; case file kept, check by hand |
| e_phone_recording | f_negligent / - | case file | rules said f_first_surgery / f_second_surgery; case file kept, check by hand |
| e_insurer_letter | f_negligent / - | case file | rules said f_first_surgery / f_second_surgery; case file kept, check by hand |
| e_count_sheet | f_count_done / f_count_skipped | case file (rules agree) |  |
| e_ot_register | f_count_done / f_count_skipped | case file | rules said f_count_skipped / f_count_done; case file kept, check by hand |
| e_mehta | f_count_done / f_count_skipped | case file (rules agree) |  |
| e_rao | f_count_done / f_count_skipped | case file (rules agree) |  |
| e_lotus_record | f_second_surgery / f_first_surgery | case file (rules agree) |  |
| e_late_xray | f_second_surgery / f_first_surgery | case file | rules said f_first_surgery / f_second_surgery; case file kept, check by hand |
| e_bhatt | f_second_surgery / f_first_surgery | case file (rules agree) |  |
| e_hba1c | f_diabetes / f_harm | case file (rules agree) |  |

## 3. Hearing lines: draft vs what was said

| # | Phase | Speaker | Words used | Reasons LLM rewordings were rejected |
|---|---|---|---|---|
| 1 | Opening | Judge Rao | draft |  |
| 2 | Opening | Ms. Shah | draft |  |
| 3 | Opening | Mr. Menon | draft |  |
| 4 | Opening | Mr. Menon | draft |  |
| 5 | Opening | Mr. Menon | draft |  |
| 6 | Plaintiff case | Ms. Shah | draft |  |
| 7 | Plaintiff case | Sister Lata (scrub nurse) | draft |  |
| 8 | Plaintiff case | Ms. Shah | draft |  |
| 9 | Plaintiff case | Mr. Menon | draft |  |
| 10 | Plaintiff case | Ms. Shah | draft |  |
| 11 | Plaintiff case | Ms. Shah | draft |  |
| 12 | Plaintiff case | Ms. Shah | draft |  |
| 13 | Plaintiff case | Mr. Menon | draft |  |
| 14 | Plaintiff case | Judge Rao | draft |  |
| 15 | Plaintiff case | Ms. Shah | draft |  |
| 16 | Plaintiff case | Mr. Menon | draft |  |
| 17 | Plaintiff case | Judge Rao | draft |  |
| 18 | Plaintiff case | Ms. Shah | draft |  |
| 19 | Plaintiff case | Mr. Menon | draft |  |
| 20 | Plaintiff case | Judge Rao | draft |  |
| 21 | Plaintiff case | Ms. Shah | draft |  |
| 22 | Plaintiff case | Dr Kapoor (radiologist) | draft |  |
| 23 | Plaintiff case | Ms. Shah | draft |  |
| 24 | Plaintiff case | Ms. Shah | draft |  |
| 25 | Plaintiff case | Mr. Menon | draft |  |
| 26 | Plaintiff case | Ms. Shah | draft |  |
| 27 | Plaintiff case | Dr Sen (surgeon at City Care Clinic) | draft |  |
| 28 | Plaintiff case | Ms. Shah | draft |  |
| 29 | Plaintiff case | Mr. Menon | draft |  |
| 30 | Plaintiff case | Ms. Shah | draft |  |
| 31 | Plaintiff case | Ramesh (Meera's husband) | draft |  |
| 32 | Plaintiff case | Ms. Shah | draft |  |
| 33 | Plaintiff case | Mr. Menon | draft |  |
| 34 | Plaintiff case | Judge Rao | draft |  |
| 35 | Defendant case | Mr. Menon | draft |  |
| 36 | Defendant case | Mr. Menon | draft |  |
| 37 | Defendant case | Mr. Menon | draft |  |
| 38 | Defendant case | Mr. Menon | draft |  |
| 39 | Defendant case | Ms. Shah | draft |  |
| 40 | Defendant case | Judge Rao | draft |  |
| 41 | Defendant case | Mr. Menon | draft |  |
| 42 | Defendant case | Mr. Menon | draft |  |
| 43 | Defendant case | Dr Mehta (operating surgeon) | draft |  |
| 44 | Defendant case | Mr. Menon | draft |  |
| 45 | Defendant case | Ms. Shah | draft |  |
| 46 | Defendant case | Dr Mehta (operating surgeon) | draft |  |
| 47 | Defendant case | Mr. Menon | draft |  |
| 48 | Defendant case | Dr Mehta (operating surgeon) | draft |  |
| 49 | Defendant case | Mr. Menon | draft |  |
| 50 | Defendant case | Dr Bhatt (defence expert, general surgeon) | draft |  |
| 51 | Defendant case | Mr. Menon | draft |  |
| 52 | Defendant case | Ms. Shah | draft |  |
| 53 | Defendant case | Dr Bhatt (defence expert, general surgeon) | draft |  |
| 54 | Defendant case | Mr. Menon | draft |  |
| 55 | Defendant case | Dr Bhatt (defence expert, general surgeon) | draft |  |
| 56 | Defendant case | Mr. Menon | draft |  |
| 57 | Defendant case | Dr Rao (surgical resident) | draft |  |
| 58 | Defendant case | Mr. Menon | draft |  |
| 59 | Defendant case | Ms. Shah | draft |  |
| 60 | Defendant case | Dr Rao (surgical resident) | draft |  |
| 61 | Defendant case | Mr. Menon | draft |  |
| 62 | Defendant case | Dr Rao (surgical resident) | draft |  |
| 63 | Court investigation | Inspector Iyer | draft |  |
| 64 | Court investigation | Inspector Iyer | draft |  |
| 65 | Court investigation | Inspector Iyer | draft |  |
| 66 | Court investigation | Inspector Iyer | draft |  |
| 67 | Court investigation | Inspector Iyer | draft |  |
| 68 | Arguments | Ms. Shah | draft |  |
| 69 | Arguments | Mr. Menon | draft |  |
| 70 | Arguments | Ms. Shah | draft |  |
| 71 | Arguments | Ms. Shah | draft |  |
| 72 | Closing | Ms. Shah | draft |  |
| 73 | Closing | Mr. Menon | draft |  |
| 74 | Judgment | Judge Rao | draft |  |

Each line's draft and final text are in `run_audit.json`.

## Outcome

**Claim not established**.

> Findings: A surgical sponge was left inside Meera's abdomen [f_retained]: 80.3%; The sponge was left during Dr Mehta's gallbladder surgery at Sunrise Hospital on 4 June [f_first_surgery]: 58.1%; The sponge entered during the dressing procedure at Lotus Clinic on 20 June [f_second_surgery]: 41.9%; The sponge count before closing the wound was not properly done because Dr Mehta left the theatre [f_count_skipped]: 53.4%; The sponge count before closing was properly done and recorded [f_count_done]: 46.6%; The retained sponge caused the abscess and the second operation [f_harm]: 49.0%; Meera's uncontrolled diabetes caused the abscess [f_diabetes]: 51.0%; Dr Mehta's negligence in the 4 June surgery caused Meera's injury [f_negligent]: 53.6%. Excluded and not considered: e_audit_copy, e_phone_recording, e_insurer_letter, e_ramesh, e_late_xray. Plaintiff's strongest argument is p2 (Dr Mehta left before closing and the sponge count was never done; facts 53.4%, law 83.5%). Its major weakness: f_count_skipped stands at only 53.4%, because e_ot_register points the other way; Desai v. Fernandes (2019) supports this. Defence's strongest argument is d3 (Meera's uncontrolled diabetes, not any sponge, caused the abscess; facts 51.0%, law 74.6%). Its major weakness: f_diabetes stands at only 51.0%, because e_sen points the other way; Anand v. Riverside Hospital (2015) supports this. Unresolved: f_first_surgery, f_second_surgery, f_count_skipped, f_count_done, f_harm, f_diabetes, f_negligent. Final claim [f_negligent] (Dr Mehta's negligence in the 4 June surgery caused Meera's injury): 53.6%, from its own evidence 50.0%, adjusted by the facts it depends on (f_retained 80.3%, f_first_surgery 58.1%, f_count_skipped 53.4%, f_harm 49.0%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_negligent is below 70%.

