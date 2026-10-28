# Pipeline run: NovaTech Client-List Leak (with undiscovered badge log)

Steps 1 to 11 of the simulator, in order. The hearing transcript is in `hearing_transcript.md`.

## Step 1. Input: case details

Case **NovaTech Client-List Leak (with undiscovered badge log)**: Brightline Pvt Ltd says its employee Ravi leaked its confidential client list to the competitor NovaTech on the night of 12 March, around 23:40. Ravi denies it and says he was at home. Neither side has looked at the building's badge-access system.
4 facts, 5 witnesses, 11 evidence items, 4 arguments (from `novatech_leak_badge.json`).

## Step 2. Structure: case objects and dispute graph

Dispute graph: 24 nodes, 36 links.
Mutually exclusive facts: g_location = f_present, f_remote

## Step 3. Evidence linking (NLU / LLM)

| Evidence | Supports / contradicts (in use) | Proposed by | Same as case file |
|---|---|---|---|
| e_logs | f_access / - | rules | yes |
| e_vpn | f_remote / f_present | rules | yes |
| e_cctv | f_present / f_remote | rules | yes |
| e_guard | f_present / f_remote | rules | yes |
| e_arjun | f_leak / - | rules | yes |
| e_email | f_leak / - | rules | yes |
| e_arjun_email | f_leak / - | rules | yes |
| e_tip | f_leak / - | rules | yes |
| e_memo | f_leak / - | none | no |
| e_alibi | f_remote / f_present | rules | yes |
| e_badge | f_present / f_remote | rules | yes |

Links from the rules are in use; 10/11 agree with the case file.
- w_guard: "I think it was Ravi, I'm fairly sure." -> certainty 0.5
- w_anon: "Someone told me Ravi sold the list to NovaTech." -> certainty 1.0, hearsay

Counterarguments found in the testimony:
- w_guard (contradiction, statement): "Around half eleven a man in a grey hoodie walked in through the main entrance." -> attacks d1
- w_guard (retraction, concession): "To be honest I never saw his face. I said Ravi because of his height and build." -> attacks p1
- w_karan (contradiction, statement): "Ravi was at home with me watching the match all night on 12 March." -> attacks p1
- w_karan (contradiction, statement): "He never went out." -> attacks p1
- w_karan (retraction, concession): "I fell asleep on the sofa around ten, so I can't actually say where Ravi was at 23:40." -> attacks d1

## Step 4. Admissibility (CSP)

| Evidence | Ruling |
|---|---|
| e_logs | ADMITTED |
| e_vpn | ADMITTED |
| e_cctv | ADMITTED |
| e_guard | ADMITTED |
| e_arjun | ADMITTED |
| e_email | EXCLUDED: Failed Authenticity, Electronic-record certificate |
| e_arjun_email | EXCLUDED: Failed Contents of document |
| e_tip | EXCLUDED: Failed Hearsay, Competence |
| e_memo | EXCLUDED: Failed Privilege |
| e_alibi | ADMITTED |
| e_badge | ADMITTED |

## Step 5. Law: retrieval and legal certainty

| Argument | Top authority | Legal certainty | Counters |
|---|---|---|---|
| p1 | Section 43, Information Technology Act, 2000 | 68.6% | d1 |
| p2 | Section 72A, Information Technology Act, 2000 | 80.3% | - |
| p3 | Section 66, Information Technology Act, 2000 | 68.3% | - |
| d1 | Section 66C, Information Technology Act, 2000 | 58.5% | p1 |

Rules of the fictional setting, read by NLU (elements found in the text vs declared):

| Rule | Declared elements | Found by NLU | Other conditions |
|---|---|---|---|
| Clause 7(a), Brightline Information Security Policy (fictional) | f_access, f_present | f_access, f_leak | lack of permission, breach of contract |
| Clause 7(b), Brightline Information Security Policy (fictional) | f_leak | f_leak, f_remote | breach of contract |

## Step 6. Burden of proof: who must prove what

- **Plaintiff**: Establish(f_access), Establish(f_present), Establish(f_leak)
- **Defendant**: PreventProof(f_access), PreventProof(f_present), PreventProof(f_leak), Establish(f_remote)

## Step 7. Planning: each lawyer's path

| Side | Goal | Plan |
|---|---|---|
| Plaintiff | Establish(f_access) | InterviewWitness(w_it) -> VerifyEvidence(e_logs) -> VerifyTimestamp(e_logs) -> PresentExhibit(e_logs) -> EstablishFact(f_access) |
| Plaintiff | Establish(f_present) | none (best reachable f_present=60.2%) |
| Plaintiff | Establish(f_leak) | none (best reachable f_leak=66.5%) |
| Defendant | PreventProof(f_access) | none (best reachable f_access=74.5%) |
| Defendant | PreventProof(f_present) | InterviewWitness(w_it) -> VerifyEvidence(e_vpn) -> VerifyTimestamp(e_vpn) -> PresentExhibit(e_vpn) |
| Defendant | PreventProof(f_leak) | RaiseObjection(e_email: Authenticity, Electronic-record certificate) -> RaiseObjection(e_arjun_email: Contents of document) -> RaiseObjection(e_tip: Hearsay, Competence) -> RaiseObjection(e_memo: Privilege) |
| Defendant | Establish(f_remote) | none (best reachable f_remote=56.9%) |

## Step 8. Hearing

Minimax line (belief scoring): p1 -> d1 -> p3 (score +0.156).
Rulings: e_logs admitted; e_cctv admitted; e_guard admitted; e_arjun admitted; e_email sustained (Authenticity, Electronic-record certificate); e_arjun_email sustained (Contents of document); e_tip sustained (Hearsay, Competence); e_memo sustained (Privilege); e_vpn admitted; e_alibi admitted; e_badge admitted
Re-planning events: 5. Utterances: 63.
Evidence minimax (2 lead exhibits each): Plaintiff:e_logs -> Defendant:e_vpn -> Plaintiff:e_cctv -> Defendant:e_alibi.
Arguments exchange: Plaintiff presentation p1; Defendant response d1 (answers p1); Plaintiff presentation p3; Plaintiff rebuttal p1 (answers d1); Plaintiff presentation p1; Defendant response d1 (answers p1); Plaintiff presentation p3; Plaintiff rebuttal p1 (answers d1); Plaintiff rebuttal p1 (answers d1).

Belief after each event:
- *Plaintiff case*: e_logs admitted. P(f_access) 50.0% -> 74.5%; P(f_leak) 47.2% -> 60.5%
- *Plaintiff case*: e_cctv admitted. P(f_present) 50.0% -> 71.9%; P(f_remote) 50.0% -> 28.1%; P(f_leak) 60.5% -> 63.6%
- *Plaintiff case*: e_guard admitted. P(f_present) 71.9% -> 81.2%; P(f_remote) 28.1% -> 18.8%; P(f_leak) 63.6% -> 65.0%
- *Plaintiff case*: Meena clarified on cross-examination. P(f_present) 81.2% -> 77.7%; P(f_remote) 18.8% -> 22.3%; P(f_leak) 65.0% -> 64.5%
- *Plaintiff case*: e_arjun admitted. P(f_leak) 64.5% -> 68.8%
- *Plaintiff case*: Arjun was impeached on cross-examination. P(f_leak) 68.8% -> 66.7%
- *Defendant case*: e_vpn admitted. P(f_present) 77.7% -> 56.1%; P(f_remote) 22.3% -> 43.9%; P(f_leak) 66.7% -> 63.7%
- *Defendant case*: e_alibi admitted. P(f_present) 56.1% -> 46.9%; P(f_remote) 43.9% -> 53.1%; P(f_leak) 63.7% -> 62.4%
- *Defendant case*: Karan was impeached on cross-examination. P(f_present) 46.9% -> 55.0%; P(f_remote) 53.1% -> 45.0%; P(f_leak) 62.4% -> 63.5%
- *Adjourned hearing*: e_badge admitted. P(f_present) 55.0% -> 77.5%; P(f_remote) 45.0% -> 22.5%; P(f_leak) 63.5% -> 66.7%

## Step 9. Investigation

Timeline clashes: e_vpn vs e_guard (8 min); e_guard vs e_alibi (0 min)
Unresolved before investigation: f_present, f_remote, f_leak
- RL on f_present: Inspect_e_badge -> ExamineLegalIssue_p1 -> Conclude (belief after: 77.5%)
- RL on f_leak: ExamineLegalIssue_p3 -> Conclude (belief after: 63.5%)
Adjournment requested for: e_badge

## Step 10. Fact decisions (threshold 70%)

| Fact | Belief | Decision |
|---|---|---|
| f_access: Ravi's account downloaded client_list.xlsx at 23:40 on 12 March | 74.5% | accepted |
| f_present: Ravi was physically in the office at 23:40 | 77.5% | accepted |
| f_remote: Ravi's account was used from outside the office (home IP via VPN) | 22.5% | rejected |
| f_leak: Ravi sent the client list to the competitor NovaTech | 66.7% | unresolved |

## Step 11. Outcome: judgment after adjournment

First judgment: claim not established. The court adjourned to obtain e_badge.
- f_present: 55.0% -> 77.5%
- f_remote: 45.0% -> 22.5%
- f_leak: 63.5% -> 66.7%
Later hearing judgment:
> Findings: Ravi's account downloaded client_list.xlsx at 23:40 on 12 March [f_access]: 74.5%; Ravi was physically in the office at 23:40 [f_present]: 77.5%; Ravi's account was used from outside the office (home IP via VPN) [f_remote]: 22.5%; Ravi sent the client list to the competitor NovaTech [f_leak]: 66.7%. Excluded and not considered: e_email, e_arjun_email, e_tip, e_memo. Plaintiff's strongest argument is p3 (Ravi had motive to harm the company; facts 66.7%, law 68.3%). Its major weakness: f_leak stands at only 66.7%, and the testimony behind it (e_arjun) was impeached; Orion Ltd v. Kapoor (2016) supports this. Defence's strongest argument is d1 (Account was used remotely; someone else may have had Ravi's credentials; facts 22.5%, law 58.5%). Its major weakness: f_remote stands at only 22.5%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. Unresolved: f_leak. Final claim [f_leak] (Ravi sent the client list to the competitor NovaTech): 66.7%, from its own evidence 53.3%, adjusted by the facts it depends on (f_access 74.5%, f_present 77.5%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_leak is below 70%.
**Outcome: claim NOT ESTABLISHED (after adjournment).**

