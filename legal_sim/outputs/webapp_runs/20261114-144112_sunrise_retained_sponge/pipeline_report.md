# Pipeline run: Sunrise Hospital Retained-Sponge Negligence

Steps 1 to 11 of the simulator, in order. The hearing transcript is in `hearing_transcript.md`.

## Step 1. Input: case details

Case **Sunrise Hospital Retained-Sponge Negligence**: Meera Iyer, a 46-year-old schoolteacher, had her gallbladder removed by Dr Mehta at Sunrise Hospital, Nagpur, on 4 June. She was discharged on 7 June but developed fever and abdominal pain. A CT scan on 2 July showed a surgical sponge inside her abdomen, and on 5 July Dr Sen at City Care Clinic removed it from a pus-filled abscess. Meera says Dr Mehta left the operating theatre before the wound was closed, the sponge count was never done, and she needed a second operation and six weeks off work. Dr Mehta says he personally counted and closed, that the sponge must have entered during a dressing procedure at Lotus Clinic on 20 June, and that her uncontrolled diabetes caused the abscess.
8 facts, 7 witnesses, 18 evidence items, 7 arguments (from `sunrise_retained_sponge.json`).

## Step 2. Structure: case objects and dispute graph

Dispute graph: 40 nodes, 60 links.
Mutually exclusive facts: g_cause = f_harm, f_diabetes; g_count = f_count_skipped, f_count_done; g_source = f_first_surgery, f_second_surgery

## Step 3. Evidence linking (NLU / LLM)

| Evidence | Supports / contradicts (in use) | Proposed by | Same as case file |
|---|---|---|---|
| e_ct_scan | f_retained / - | case file | no (rules said f_first_surgery / f_second_surgery; case file kept, check by hand) |
| e_kapoor | f_retained / - | case file (rules agree) | yes |
| e_histopath | f_first_surgery / f_second_surgery | case file (rules agree) | yes |
| e_sen | f_harm / f_diabetes | case file (rules agree) | yes |
| e_lata | f_count_skipped / f_count_done | case file (rules agree) | yes |
| e_cctv | f_count_skipped / f_count_done | case file | no (rules said f_first_surgery / f_second_surgery; case file kept, check by hand) |
| e_ramesh | f_count_skipped / f_count_done | case file | no (rules said f_harm / f_diabetes; case file kept, check by hand) |
| e_audit_copy | f_count_skipped / f_count_done | case file | no (rules said f_first_surgery / f_second_surgery; case file kept, check by hand) |
| e_phone_recording | f_negligent / - | case file | no (rules said f_first_surgery / f_second_surgery; case file kept, check by hand) |
| e_insurer_letter | f_negligent / - | case file | no (rules said f_first_surgery / f_second_surgery; case file kept, check by hand) |
| e_count_sheet | f_count_done / f_count_skipped | case file (rules agree) | yes |
| e_ot_register | f_count_done / f_count_skipped | case file | no (rules said f_count_skipped / f_count_done; case file kept, check by hand) |
| e_mehta | f_count_done / f_count_skipped | case file (rules agree) | yes |
| e_rao | f_count_done / f_count_skipped | case file (rules agree) | yes |
| e_lotus_record | f_second_surgery / f_first_surgery | case file (rules agree) | yes |
| e_late_xray | f_second_surgery / f_first_surgery | case file | no (rules said f_first_surgery / f_second_surgery; case file kept, check by hand) |
| e_bhatt | f_second_surgery / f_first_surgery | case file (rules agree) | yes |
| e_hba1c | f_diabetes / f_harm | case file (rules agree) | yes |

A link is changed only when the rules and an LLM agree (no LLM in this run); otherwise the case file's link is kept. Changed: 0. Flagged for a human to check: 8. 10/18 readings agree with the case file.

No cue phrases for f_negligent: matched on their description words only.

Counterarguments found in the testimony:
- w_sen (contradiction, statement): "On 5 July I had to operate and found a gauze sponge with an abscess around it, deep in the gallbladder bed." -> attacks d3
- w_sen (contradiction, statement): "The pus was wrapped around the sponge, and the sponge caused the infection." -> attacks d3
- w_sen (contradiction, statement): "It still carried a Sunrise batch tag SH-0604." -> attacks d2
- w_lata (contradiction, statement): "Dr Mehta left the theatre at about 11:15, before closing, and Dr Rao closed the wound." -> attacks d1
- w_lata (contradiction, statement): "The final count was never completed and I was one sponge short." -> attacks d1
- w_lata (contradiction, statement): "The count sheet was filled in later that evening." -> attacks d1
- w_ramesh (contradiction, statement): "A ward boy told me that the nurses said one sponge was missing after the operation." -> attacks d3
- w_mehta (contradiction, statement): "I counted the sponges and closed the wound myself." -> attacks p2
- w_mehta (contradiction, statement): "The count was correct." -> attacks p2
- w_mehta (contradiction, statement): "Her poorly controlled diabetes explains the infection." -> attacks p3
- w_mehta (contradiction, concession): "I accept I was called to Theatre 1 at about 11:15 and left before the final closure. Dr Rao closed, and I did not see the final count myself." -> attacks p2
- w_rao (contradiction, statement): "The count sheet records twenty in and twenty out, so the count was correct when I closed." -> attacks p2
- w_rao (contradiction, concession): "I did not do the count myself. Sister Lata mentioned it was one short, and I relied on the sheet afterwards." -> attacks p2
- w_bhatt (contradiction, statement): "A sponge can be left in any later procedure, such as at Lotus Clinic on 20 June." -> attacks p1
- w_bhatt (contradiction, statement): "Her diabetes and high HbA1c make an abscess likely without any sponge." -> attacks p3
- w_bhatt (contradiction, concession): "I have not examined the sponge. If it carries a Sunrise batch tag and lay deep in the gallbladder bed, a shallow skin dressing could not have put it there." -> attacks p1

## Step 4. Admissibility (CSP)

| Evidence | Ruling |
|---|---|
| e_ct_scan | ADMITTED |
| e_kapoor | ADMITTED |
| e_histopath | ADMITTED |
| e_sen | ADMITTED |
| e_lata | ADMITTED |
| e_cctv | ADMITTED |
| e_ramesh | EXCLUDED: Failed Hearsay |
| e_audit_copy | EXCLUDED: Failed Procedure |
| e_phone_recording | EXCLUDED: Failed Electronic-record certificate |
| e_insurer_letter | EXCLUDED: Failed Privilege |
| e_count_sheet | ADMITTED |
| e_ot_register | ADMITTED |
| e_mehta | ADMITTED |
| e_rao | ADMITTED |
| e_lotus_record | ADMITTED |
| e_late_xray | EXCLUDED: Failed Procedure |
| e_bhatt | ADMITTED |
| e_hba1c | ADMITTED |

## Step 5. Law: retrieval and legal certainty

| Argument | Top authority | Legal certainty | Counters |
|---|---|---|---|
| p1 | Anand v. Riverside Hospital (2015) | 73.5% | d2 |
| p2 | Dr. P.B. Desai V. State Of Maharashtra & Anr. (C (2013), Supreme Court, paras 1-1 | 83.5% | d1 |
| p3 | Maharaja Agrasen Hospital & Ors. V. Master Rishabh Sharma & Ors. (2019), Supreme Court, paras 11-12 | 71.3% | d3 |
| p4 | Malay Kumar Ganguly V. Dr. Sukumar Mukherjee And Others (C (2009), Supreme Court, paras 1-1 | 75.8% | - |
| d1 | Malay Kumar Ganguly V. Dr. Sukumar Mukherjee And Others (C (2009), Supreme Court, paras 1-1 | 79.6% | p2 |
| d2 | Malay Kumar Ganguly V. Dr. Sukumar Mukherjee And Others (C (2009), Supreme Court, paras 1-1 | 71.0% | p1 |
| d3 | SC case 2025_10_26_43_EN (2025), paras 1-1 | 74.6% | p3 |

Rules of the fictional setting, read by NLU (elements found in the text vs declared):

| Rule | Declared elements | Found by NLU | Other conditions |
|---|---|---|---|
| Rule 7, Veridia Medical Council Surgical Safety Code (fictional) | f_count_skipped, f_first_surgery | f_count_skipped | - |
| Section 2(11), Veridia Patient Protection Act (fictional) | f_retained, f_harm | f_first_surgery | - |

## Step 6. Burden of proof: who must prove what

- **Plaintiff**: Establish(f_retained), Establish(f_first_surgery), Establish(f_count_skipped), Establish(f_harm), Establish(f_negligent)
- **Defendant**: PreventProof(f_retained), PreventProof(f_first_surgery), PreventProof(f_count_skipped), PreventProof(f_harm), PreventProof(f_negligent), Establish(f_count_done), Establish(f_second_surgery), Establish(f_diabetes)

## Step 7. Planning: each lawyer's path

| Side | Goal | Plan |
|---|---|---|
| Plaintiff | Establish(f_retained) | InterviewWitness(w_kapoor) -> VerifyEvidence(e_ct_scan) -> VerifyTimestamp(e_ct_scan) -> PresentExhibit(e_ct_scan) -> VerifyEvidence(e_kapoor) -> PresentExhibit(e_kapoor) -> EstablishFact(f_retained) |
| Plaintiff | Establish(f_first_surgery) | none (best reachable f_first_surgery=58.1%) |
| Plaintiff | Establish(f_count_skipped) | none (best reachable f_count_skipped=53.4%) |
| Plaintiff | Establish(f_harm) | none (best reachable f_harm=49.0%) |
| Plaintiff | Establish(f_negligent) | none (best reachable f_negligent=36.4%) |
| Defendant | PreventProof(f_retained) | none (best reachable f_retained=80.3%) |
| Defendant | PreventProof(f_first_surgery) | already holds |
| Defendant | PreventProof(f_count_skipped) | ObtainRecord(e_ot_register) -> VerifyEvidence(e_ot_register) -> PresentExhibit(e_ot_register) -> RaiseObjection(e_audit_copy: Procedure) |
| Defendant | PreventProof(f_harm) | already holds |
| Defendant | PreventProof(f_negligent) | RaiseObjection(e_audit_copy: Procedure) -> RaiseObjection(e_insurer_letter: Privilege) |
| Defendant | Establish(f_count_done) | none (best reachable f_count_done=54.6%) |
| Defendant | Establish(f_second_surgery) | none (best reachable f_second_surgery=49.8%) |
| Defendant | Establish(f_diabetes) | none (best reachable f_diabetes=51.0%) |

## Step 8. Hearing

Minimax line (belief scoring): p1 -> d2 -> p2 (score -0.031).
Rulings: e_lata admitted; e_histopath admitted; e_cctv admitted; e_audit_copy sustained (Procedure); e_phone_recording sustained (Electronic-record certificate); e_insurer_letter sustained (Privilege); e_ct_scan admitted; e_kapoor admitted; e_sen admitted; e_ramesh sustained (Hearsay); e_count_sheet admitted; e_ot_register admitted; e_lotus_record admitted; e_late_xray sustained (Procedure); e_hba1c admitted; e_mehta admitted; e_bhatt admitted; e_rao admitted
Re-planning events: 3. Utterances: 74.
Evidence minimax (2 lead exhibits each): Plaintiff:e_lata -> Defendant:e_ot_register -> Plaintiff:e_cctv -> Defendant:e_hba1c.
Arguments exchange: Plaintiff presentation p1; Defendant response d2 (answers p1); Plaintiff presentation p2; Plaintiff rebuttal p1 (answers d2).

Belief after each event:
- *Plaintiff case*: e_lata admitted. P(f_count_skipped) 50.0% -> 60.2%; P(f_count_done) 50.0% -> 39.8%; P(f_negligent) 36.1% -> 37.7%
- *Plaintiff case*: e_histopath admitted. P(f_first_surgery) 50.0% -> 65.2%; P(f_second_surgery) 50.0% -> 34.8%; P(f_negligent) 37.7% -> 42.9%
- *Plaintiff case*: e_cctv admitted. P(f_count_skipped) 60.2% -> 72.9%; P(f_count_done) 39.8% -> 27.1%; P(f_negligent) 42.9% -> 44.9%
- *Plaintiff case*: e_ct_scan admitted. P(f_retained) 50.0% -> 65.6%; P(f_negligent) 44.9% -> 52.8%
- *Plaintiff case*: e_kapoor admitted. P(f_retained) 65.6% -> 80.3%; P(f_negligent) 52.8% -> 60.2%
- *Plaintiff case*: e_sen admitted. P(f_harm) 50.0% -> 65.2%; P(f_diabetes) 50.0% -> 34.8%; P(f_negligent) 60.2% -> 63.6%
- *Defendant case*: e_count_sheet admitted. P(f_count_skipped) 72.9% -> 66.1%; P(f_count_done) 27.1% -> 33.9%; P(f_negligent) 63.6% -> 62.5%
- *Defendant case*: e_ot_register admitted. P(f_count_skipped) 66.1% -> 54.9%; P(f_count_done) 33.9% -> 45.1%; P(f_negligent) 62.5% -> 60.6%
- *Defendant case*: e_lotus_record admitted. P(f_first_surgery) 65.2% -> 60.2%; P(f_second_surgery) 34.8% -> 39.8%; P(f_negligent) 60.6% -> 58.6%
- *Defendant case*: e_hba1c admitted. P(f_harm) 65.2% -> 49.0%; P(f_diabetes) 34.8% -> 51.0%; P(f_negligent) 58.6% -> 54.7%
- *Defendant case*: e_mehta admitted. P(f_count_skipped) 54.9% -> 51.7%; P(f_count_done) 45.1% -> 48.3%; P(f_negligent) 54.7% -> 54.2%
- *Defendant case*: Dr Mehta was impeached on cross-examination. P(f_count_skipped) 51.7% -> 54.5%; P(f_count_done) 48.3% -> 45.5%; P(f_negligent) 54.2% -> 54.7%
- *Defendant case*: e_bhatt admitted. P(f_first_surgery) 60.2% -> 50.2%; P(f_second_surgery) 39.8% -> 49.8%; P(f_negligent) 54.7% -> 50.6%
- *Defendant case*: Dr Bhatt clarified on cross-examination. P(f_first_surgery) 50.2% -> 58.1%; P(f_second_surgery) 49.8% -> 41.9%; P(f_negligent) 50.6% -> 53.8%
- *Defendant case*: e_rao admitted. P(f_count_skipped) 54.5% -> 48.4%; P(f_count_done) 45.5% -> 51.6%; P(f_negligent) 53.8% -> 52.8%
- *Defendant case*: Dr Rao was impeached on cross-examination. P(f_count_skipped) 48.4% -> 53.4%; P(f_count_done) 51.6% -> 46.6%; P(f_negligent) 52.8% -> 53.6%

## Step 9. Investigation

Timeline clashes: e_cctv vs e_ot_register (0 min)
Unresolved before investigation: f_first_surgery, f_second_surgery, f_count_skipped, f_count_done, f_harm, f_diabetes, f_negligent
- RL on f_first_surgery: Conclude (belief after: 58.1%)
- RL on f_count_skipped: Conclude (belief after: 53.4%)
- RL on f_harm: Conclude (belief after: 49.0%)
- RL on f_negligent: Conclude (belief after: 53.6%)
No further investigation would settle the unresolved facts.

## Step 10. Fact decisions (threshold 70%)

| Fact | Belief | Decision |
|---|---|---|
| f_retained: A surgical sponge was left inside Meera's abdomen | 80.3% | accepted |
| f_first_surgery: The sponge was left during Dr Mehta's gallbladder surgery at Sunrise Hospital on 4 June | 58.1% | unresolved |
| f_second_surgery: The sponge entered during the dressing procedure at Lotus Clinic on 20 June | 41.9% | unresolved |
| f_count_skipped: The sponge count before closing the wound was not properly done because Dr Mehta left the theatre | 53.4% | unresolved |
| f_count_done: The sponge count before closing was properly done and recorded | 46.6% | unresolved |
| f_harm: The retained sponge caused the abscess and the second operation | 49.0% | unresolved |
| f_diabetes: Meera's uncontrolled diabetes caused the abscess | 51.0% | unresolved |
| f_negligent: Dr Mehta's negligence in the 4 June surgery caused Meera's injury | 53.6% | unresolved |

## Step 11. Outcome: judgment

> Findings: A surgical sponge was left inside Meera's abdomen [f_retained]: 80.3%; The sponge was left during Dr Mehta's gallbladder surgery at Sunrise Hospital on 4 June [f_first_surgery]: 58.1%; The sponge entered during the dressing procedure at Lotus Clinic on 20 June [f_second_surgery]: 41.9%; The sponge count before closing the wound was not properly done because Dr Mehta left the theatre [f_count_skipped]: 53.4%; The sponge count before closing was properly done and recorded [f_count_done]: 46.6%; The retained sponge caused the abscess and the second operation [f_harm]: 49.0%; Meera's uncontrolled diabetes caused the abscess [f_diabetes]: 51.0%; Dr Mehta's negligence in the 4 June surgery caused Meera's injury [f_negligent]: 53.6%. Excluded and not considered: e_audit_copy, e_phone_recording, e_insurer_letter, e_ramesh, e_late_xray. Plaintiff's strongest argument is p2 (Dr Mehta left before closing and the sponge count was never done; facts 53.4%, law 83.5%). Its major weakness: f_count_skipped stands at only 53.4%, because e_ot_register points the other way; Desai v. Fernandes (2019) supports this. Defence's strongest argument is d3 (Meera's uncontrolled diabetes, not any sponge, caused the abscess; facts 51.0%, law 74.6%). Its major weakness: f_diabetes stands at only 51.0%, because e_sen points the other way; Anand v. Riverside Hospital (2015) supports this. Unresolved: f_first_surgery, f_second_surgery, f_count_skipped, f_count_done, f_harm, f_diabetes, f_negligent. Final claim [f_negligent] (Dr Mehta's negligence in the 4 June surgery caused Meera's injury): 53.6%, from its own evidence 50.0%, adjusted by the facts it depends on (f_retained 80.3%, f_first_surgery 58.1%, f_count_skipped 53.4%, f_harm 49.0%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_negligent is below 70%.
**Outcome: claim NOT ESTABLISHED.**

