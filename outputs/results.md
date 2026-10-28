# Legal simulator results

- Case: `novatech_leak.json`
- Knowledge base: ChromaDB legal_corpus at C:\Users\aritg\Downloads\legal_simulator_project\chroma_db\chroma_db (keyword search) + local TF-IDF (knowledge_base/supplementary_authorities.json)
- LLM: none (rule-based templates)
- Proof threshold: 70%

This file analyses each module separately on the same case. The step-by-step run is in `outputs/pipeline_report.md`.

## Module 4 (NLU): statements to structured evidence

| Witness | Sentence | Fact | Direction | Times | Hedge score | First-hand |
|---|---|---|---|---|---|---|
| w_it | At 23:40 on 12 March the file server log shows client_list.xlsx downloaded by user ravi. | f_access | supports | 23:40 | 1.0 | yes |
| w_it | The VPN log shows ravi connected from his home IP between 23:38 and 23:52. | f_remote | supports | 23:38, 23:52 | 1.0 | yes |
| w_it | I exported both logs myself and signed the certificate. | - | - | - | 1.0 | yes |
| w_guard | Around half eleven a man in a grey hoodie walked in through the main entrance. | f_present | supports | 23:30 | 1.0 | yes |
| w_guard | I think it was Ravi, I'm fairly sure. | f_present | supports | - | 0.5 | yes |
| w_guard | I gave the CCTV recording to the company. | - | - | - | 1.0 | yes |
| w_arjun | Two months ago Ravi told me in the canteen that he would make the company pay. | f_leak | supports | - | 1.0 | yes |
| w_arjun | Later I got a screenshot of an email from Ravi's Gmail to NovaTech with the client list attached. | f_leak | supports | - | 1.0 | yes |
| w_karan | Ravi was at home with me watching the match all night on 12 March. | f_remote | supports | - | 1.0 | yes |
| w_karan | He never went out. | f_remote | supports | - | 1.0 | yes |
| w_anon | Someone told me Ravi sold the list to NovaTech. | f_leak | supports | - | 1.0 | no |

NLU drafts match the hand-coded testimony on **5/5** items.

## Module 4 (NLU): which fact each evidence item supports

| Evidence | Case file (supports / contradicts) | Proposed | By | Agrees |
|---|---|---|---|---|
| e_logs | f_access / - | f_access / - | rules | yes |
| e_vpn | f_remote / f_present | f_remote / f_present | rules | yes |
| e_cctv | f_present / f_remote | f_present / f_remote | rules | yes |
| e_guard | f_present / f_remote | f_present / f_remote | rules | yes |
| e_arjun | f_leak / - | f_leak / - | rules | yes |
| e_email | f_leak / - | f_leak / - | rules | yes |
| e_arjun_email | f_leak / - | f_leak / - | rules | yes |
| e_tip | f_leak / - | f_leak / - | rules | yes |
| e_memo | f_leak / - | no proposal | none | no |
| e_alibi | f_remote / f_present | f_remote / f_present | rules | yes |

Proposed links agree with the case file on **9/10** items. These links are **in use** for this run (`--link-evidence`).

## Module 1: admissibility CSP and evidence categories

| Evidence | Type | Ruling |
|---|---|---|
| e_logs | Digital | ADMITTED |
| e_vpn | Digital | ADMITTED |
| e_cctv | Digital | ADMITTED |
| e_guard | Testimony | ADMITTED |
| e_arjun | Testimony | ADMITTED |
| e_email | Document | REJECTED: Failed Authenticity, Electronic-record certificate |
| e_arjun_email | Testimony | REJECTED: Failed Contents of document |
| e_tip | Testimony | REJECTED: Failed Hearsay, Competence |
| e_memo | Document | REJECTED: Failed Privilege |
| e_alibi | Testimony | ADMITTED |

- **golden**: e_logs, e_vpn, e_guard, e_arjun
- **weak**: e_cctv, e_alibi
- **tragic**: e_email, e_arjun_email, e_tip
- **junk**: e_memo

## Phase 2: authorities retrieved for each argument

| Argument | Query | Authorities (relevance) | Legal certainty |
|---|---|---|---|
| p1 | employee without permission downloads or copies data from the employer's computer system | Section 43, Information Technology Act, 2000 (0.75)<br>Clause 7(a), Brightline Information Security Policy (fictional) (0.54)<br>Arjun Panditrao Khotkar V. Kailash Kushanrao Gorantyal & Ors. (2020), Supreme Court, paras 73-73 (0.51)<br>SC case 2024_11_325_339_EN (2024), paras 1-1 (0.51)<br>Apex Data Ltd v. Mehra (2019) (0.47) | 68.6% |
| p2 | dishonest disclosure of confidential data to a competitor in breach of contract | Section 72A, Information Technology Act, 2000 (0.65)<br>Clause 7(b), Brightline Information Security Policy (fictional) (0.58)<br>Tata Consultancy Services Limited V. Cyrus Investments Pvt. Ltd. And Ors. (2021), Supreme Court, paras 5-6 (0.51)<br>Clause 7(a), Brightline Information Security Policy (fictional) (0.42)<br>Section 66, Information Technology Act, 2000 (0.17) | 80.3% |
| p3 | dishonest or fraudulent act of copying data with intent to cause wrongful loss | Section 66, Information Technology Act, 2000 (0.73)<br>R.N. Popli V. C.B.I. (M.B. Shah, J.) (2003), Supreme Court, paras 5-6 (0.67)<br>SC case 2009_7_784_816_EN (2009), paras 20-21 (0.60)<br>Orion Ltd v. Kapoor (2016) (0.47)<br>Clause 7(b), Brightline Information Security Policy (fictional) (0.40) | 68.3% |
| d1 | fraudulent use of another person's password, identity theft, burden of proof on the plaintiff | Section 66C, Information Technology Act, 2000 (0.70)<br>Northstar Pvt Ltd v. Bhatia (2020) (0.63)<br>Taj Mahal Hotel V. United India Insurance Company Ltd. (2019), Supreme Court, paras 18-19 (0.50)<br>Laxmikant V. Patel V. Chetanbhai Shah And Anr. December (?), Supreme Court, paras 1-1 (0.40)<br>Zenith Systems v. Rao (2021) (0.32) | 58.5% |

## Module 1: minimax and graph search

- Arguments in play: p1, p3, d1
- Counters detected from the evidence: p1 counters ['d1'], d1 counters ['p1']
- Depth 2: score -0.60, expected exchange p1 -> d1
- Depth 3: score +0.15, expected exchange p1 -> d1 -> p3
- Evidence bearing on `f_access`: supports ['e_logs'], against -
- Evidence bearing on `f_present`: supports ['e_cctv', 'e_guard'], against ['e_vpn', 'e_alibi']
- Evidence bearing on `f_remote`: supports ['e_vpn', 'e_alibi'], against ['e_cctv', 'e_guard']
- Evidence bearing on `f_leak`: supports ['e_arjun'], against -
- Timeline conflicts: e_vpn vs e_guard (Ravi, 8 min apart); e_guard vs e_alibi (Ravi, 0 min apart)
- Events within 15 minutes of 23:40: e_alibi, e_guard, e_cctv, e_vpn, e_logs
- How Karan's evidence reaches p1: w_karan (start) -> e_alibi (provides) -> f_present (contradicts) -> p1 (inverse:needs)

## Module 3: Bayesian belief

| Fact | Admissible evidence only | If excluded evidence were counted |
|---|---|---|
| f_access | 74.5% | 74.5% |
| f_present | 52.3% | 52.3% |
| f_remote | 47.7% | 47.7% |
| f_leak | 65.4% | 94.3% |

| Argument | Facts | Legal | Factual | Total |
|---|---|---|---|---|
| p1 (Plaintiff) | f_access, f_present | 68.6% | 38.9% | 26.7% |
| p3 (Plaintiff) | f_leak | 68.3% | 65.4% | 44.7% |
| d1 (Defendant) | f_remote | 58.5% | 47.7% | 27.9% |
| p2 (Plaintiff) | - | - | - | excluded: no admissible evidence |

<details><summary>Dispute graph with final beliefs (Mermaid)</summary>

```mermaid
graph TD
    %% Case Info
    Case["NovaTech Client-List Leak"]
    Case --> EV[Evidence Pool]
    Case --> WIT[Witness Pool]
    Case --> FACT[Facts in issue]
    Case --> ARG[Arguments]
    WIT --> W_w_it(["Priya (IT admin) <br> Bias: 0.0"])
    style W_w_it stroke:green,stroke-width:2px
    WIT --> W_w_guard(["Meena (night guard) <br> Bias: 0.1"])
    style W_w_guard stroke:green,stroke-width:2px
    WIT --> W_w_arjun(["Arjun (colleague, rival for promotion) <br> Bias: 0.7"])
    style W_w_arjun stroke:red,stroke-width:2px
    WIT --> W_w_karan(["Karan (Ravi's flatmate) <br> Bias: 0.6"])
    style W_w_karan stroke:red,stroke-width:2px
    WIT --> W_w_anon(["Anonymous tipster <br> Bias: 0.5"])
    style W_w_anon stroke:red,stroke-width:2px
    FACT --> F_f_access["Ravi's account downloaded client_list.xlsx at 23:40 on 12 March <br> P=75%"]
    FACT --> F_f_present["Ravi was physically in the office at 23:40 <br> P=52%"]
    FACT --> F_f_remote["Ravi's account was used from outside the office (home IP via VPN) <br> P=48%"]
    FACT --> F_f_leak["Ravi sent the client list to the competitor NovaTech <br> P=65%"]
    EV --> E_e_logs[["Server access log: client_list.xlsx downloaded by user ravi at 23:40"]]
    W_w_it -.Provides.-> E_e_logs
    E_e_logs -->|supports| F_f_access
    EV --> E_e_vpn[["VPN log: ravi session from home IP 23:38-23:52"]]
    W_w_it -.Provides.-> E_e_vpn
    E_e_vpn -->|supports| F_f_remote
    E_e_vpn -.->|contradicts| F_f_present
    EV --> E_e_cctv[["CCTV entrance 23:35, hooded figure, face unclear"]]
    W_w_guard -.Provides.-> E_e_cctv
    E_e_cctv -->|supports| F_f_present
    E_e_cctv -.->|contradicts| F_f_remote
    EV --> E_e_guard[["Guard: I think it was Ravi entering around 23:30"]]
    W_w_guard -.Provides.-> E_e_guard
    E_e_guard -->|supports| F_f_present
    E_e_guard -.->|contradicts| F_f_remote
    EV --> E_e_arjun[["Arjun: Ravi said he would make the company pay"]]
    W_w_arjun -.Provides.-> E_e_arjun
    E_e_arjun -->|supports| F_f_leak
    EV --> E_e_email(("Unverified screenshot of email from Ravi's Gmail to NovaTech with client_list.xlsx"))
    W_w_arjun -.Provides.-> E_e_email
    E_e_email -->|supports| F_f_leak
    EV --> E_e_arjun_email(("Arjun: I saw an email from Ravi's Gmail to NovaTech with the client list attached"))
    W_w_arjun -.Provides.-> E_e_arjun_email
    E_e_arjun_email -->|supports| F_f_leak
    EV --> E_e_tip(("Anonymous tip: Ravi sold the list"))
    W_w_anon -.Provides.-> E_e_tip
    E_e_tip -->|supports| F_f_leak
    EV --> E_e_memo(("Company attorney memo assessing Ravi's liability"))
    E_e_memo -->|supports| F_f_leak
    EV --> E_e_alibi[["Karan: Ravi was home watching a match all night"]]
    W_w_karan -.Provides.-> E_e_alibi
    E_e_alibi -->|supports| F_f_remote
    E_e_alibi -.->|contradicts| F_f_present
    ARG --> A_p1{"Plaintiff: Ravi downloaded the list in person from the office"}
    E_e_logs ==>|Supports| A_p1
    E_e_cctv ==>|Supports| A_p1
    E_e_guard ==>|Supports| A_p1
    A_p1 -.->|counters| A_d1
    ARG --> A_p2{"Plaintiff: Ravi emailed the list to NovaTech"}
    E_e_email ==>|Supports| A_p2
    E_e_arjun_email ==>|Supports| A_p2
    ARG --> A_p3{"Plaintiff: Ravi had motive to harm the company"}
    E_e_arjun ==>|Supports| A_p3
    ARG --> A_d1{"Defendant: Account was used remotely; someone else may have had Ravi's credentials"}
    E_e_vpn ==>|Supports| A_d1
    E_e_alibi ==>|Supports| A_d1
    A_d1 -.->|counters| A_p1
```
</details>

## Module 2: planning and re-planning

| Side | Goal | Plan |
|---|---|---|
| Plaintiff | Establish(f_access) | InterviewWitness(w_it) -> VerifyEvidence(e_logs) -> VerifyTimestamp(e_logs) -> PresentExhibit(e_logs) -> EstablishFact(f_access) |
| Plaintiff | Establish(f_present) | none (best reachable f_present=60.2%) |
| Plaintiff | Establish(f_leak) | none (best reachable f_leak=66.5%) |
| Defendant | PreventProof(f_leak) | RaiseObjection(e_email: Authenticity, Electronic-record certificate) -> RaiseObjection(e_arjun_email: Contents of document) -> RaiseObjection(e_tip: Hearsay, Competence) -> RaiseObjection(e_memo: Privilege) |
| Defendant | PreventProof(f_present) | InterviewWitness(w_it) -> VerifyEvidence(e_vpn) -> VerifyTimestamp(e_vpn) -> PresentExhibit(e_vpn) |
| Defendant | Establish(f_remote) | none (best reachable f_remote=56.9%) |

**Scenario: Plaintiff aims for 60% on presence; Meena admits she never saw the face**

```
Initial plan for Establish(f_present): [InterviewWitness(w_guard), VerifyEvidence(e_cctv), VerifyTimestamp(e_cctv), PresentExhibit(e_cctv), VerifyEvidence(e_guard), PresentExhibit(e_guard), CrossExamine(w_karan: bias 0.6), EstablishFact(f_present)]
  Step 1: InterviewWitness(w_guard)   [P(f_present)=20.2%]
  Step 2: VerifyEvidence(e_cctv)   [P(f_present)=20.2%]
  Step 3: VerifyTimestamp(e_cctv)   [P(f_present)=20.2%]
  EVENT: w_guard changes their account (clarify)
  Re-planned from current state: NONE
  Establish(f_present) is not achievable (best reachable belief: f_present=55.0%).
  Falling back to Establish(f_access): [InterviewWitness(w_it), VerifyEvidence(e_logs), VerifyTimestamp(e_logs), PresentExhibit(e_logs), EstablishFact(f_access)]
  Step 4: InterviewWitness(w_it)   [P(f_access)=50.0%]
  Step 5: VerifyEvidence(e_logs)   [P(f_access)=50.0%]
  Step 6: VerifyTimestamp(e_logs)   [P(f_access)=50.0%]
  Step 7: PresentExhibit(e_logs)   [P(f_access)=74.5%]
  Step 8: EstablishFact(f_access)   [P(f_access)=74.5%]
  Goal Establish(f_access) reached after 8 steps.
```

**Scenario: Defence aims for 55% on remote use; the VPN log is then ruled out**

```
Initial plan for Establish(f_remote): [InterviewWitness(w_it), InterviewWitness(w_karan), VerifyEvidence(e_vpn), VerifyTimestamp(e_vpn), PresentExhibit(e_vpn), VerifyEvidence(e_alibi), PresentExhibit(e_alibi), CrossExamine(w_guard: opportunity to observe), RequestClarification(w_guard), EstablishFact(f_remote)]
  Step 1: InterviewWitness(w_it)   [P(f_remote)=18.8%]
  Step 2: InterviewWitness(w_karan)   [P(f_remote)=18.8%]
  Step 3: VerifyEvidence(e_vpn)   [P(f_remote)=18.8%]
  Step 4: VerifyTimestamp(e_vpn)   [P(f_remote)=18.8%]
  EVENT: Judge rules e_vpn inadmissible (certificate withdrawn)
  Re-planned from current state: NONE
  Establish(f_remote) is not achievable (best reachable belief: f_remote=29.0%).
  Falling back to PreventProof(f_present): NONE
  PreventProof(f_present) is not achievable (best reachable belief: f_present=71.0%).
```

## Module 4: RL investigator

| Target | Objective | Seed | Learned policy | Reward | Final P |
|---|---|---|---|---|---|
| f_access | advocate | 0 | Interview_w_it -> Inspect_e_logs -> Conclude | 44.1 | 74.5% |
| f_access | advocate | 1 | Interview_w_it -> Inspect_e_logs -> ExamineLegalIssue_p1 -> Conclude | 47.9 | 74.5% |
| f_access | advocate | 2 | Interview_w_it -> Inspect_e_logs -> Conclude | 44.1 | 74.5% |
| f_leak | advocate | 0 | Interview_w_it -> Inspect_e_logs -> ExamineLegalIssue_p2 -> Conclude | 15.3 | 56.1% |
| f_leak | advocate | 1 | Interview_w_it -> Inspect_e_logs -> Conclude | 10.2 | 56.1% |
| f_leak | advocate | 2 | Interview_w_it -> Inspect_e_logs -> ExamineLegalIssue_p2 -> Conclude | 15.3 | 56.1% |
| f_present | advocate | 0 | Interview_w_guard -> Inspect_e_cctv -> Inspect_e_guard -> ExamineLegalIssue_p1 -> Conclude | 35.2 | 52.3% |
| f_present | advocate | 1 | Interview_w_guard -> Inspect_e_cctv -> InvestigateContradiction_f_present -> Inspect_e_guard -> ExamineLegalIssue_p1 -> Conclude | 44.8 | 59.1% |
| f_present | advocate | 2 | Interview_w_guard -> Inspect_e_cctv -> Inspect_e_guard -> ExamineLegalIssue_p1 -> Conclude | 35.2 | 52.3% |

## Module 5: multi-agent hearing

Full transcript: `outputs/hearing_transcript.md`.

| Fact | Belief at the end of the hearing |
|---|---|
| f_access | 74.5% |
| f_present | 55.0% |
| f_remote | 45.0% |
| f_leak | 63.5% |

**Rulings:** e_logs admitted; e_cctv admitted; e_guard admitted; e_arjun admitted; e_email sustained (Authenticity, Electronic-record certificate); e_arjun_email sustained (Contents of document); e_tip sustained (Hearsay, Competence); e_memo sustained (Privilege); e_vpn admitted; e_alibi admitted

**Re-planning during the hearing:**
- After 'Meena clarified on cross-examination' (Plaintiff): Establish(f_present): unreachable (best 60.2%) -> unreachable (best 55.0%); Establish(f_leak): unreachable (best 66.5%) -> unreachable (best 65.8%)
- After 'Arjun was impeached on cross-examination' (Plaintiff): Establish(f_leak): unreachable (best 65.8%) -> unreachable (best 63.5%)
- After 'Karan was impeached on cross-examination' (Defendant): Establish(f_remote): unreachable (best 56.9%) -> unreachable (best 48.9%)

**Judge's recommendation:** Findings: Ravi's account downloaded client_list.xlsx at 23:40 on 12 March [f_access]: 74.5%; Ravi was physically in the office at 23:40 [f_present]: 55.0%; Ravi's account was used from outside the office (home IP via VPN) [f_remote]: 45.0%; Ravi sent the client list to the competitor NovaTech [f_leak]: 63.5%. Excluded and not considered: e_email, e_arjun_email, e_tip, e_memo. Plaintiff's strongest argument is p3 (Ravi had motive to harm the company; facts 63.5%, law 68.3%). Its major weakness: f_leak stands at only 63.5%, and the testimony behind it (e_arjun) was impeached; Orion Ltd v. Kapoor (2016) supports this. Defence's strongest argument is d1 (Account was used remotely; someone else may have had Ravi's credentials; facts 45.0%, law 58.5%). Its major weakness: f_remote stands at only 45.0%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. Unresolved: f_present, f_remote, f_leak. Final claim [f_leak] (Ravi sent the client list to the competitor NovaTech): 63.5%, from its own evidence 53.3%, adjusted by the facts it depends on (f_access 74.5%, f_present 55.0%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_leak is below 70%.
