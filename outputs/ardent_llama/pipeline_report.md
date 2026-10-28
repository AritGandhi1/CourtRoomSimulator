# Pipeline run: Ardent Foods Fake-Vendor Fraud

Steps 1 to 11 of the simulator, in order. The hearing transcript is in `hearing_transcript.md`.

## Step 1. Input: case details

Case **Ardent Foods Fake-Vendor Fraud**: Ardent Foods Pvt Ltd says its former CFO, Vikram Shetty, approved fourteen invoices worth Rs 1.2 crore from Coastline Traders between 3 and 28 March, that Coastline is a front run by his brother-in-law, and that no goods were ever delivered. Vikram says his deputy approved the invoices under delegated access while he was travelling, and that Coastline did deliver to the Pune depot.
7 facts, 6 witnesses, 15 evidence items, 6 arguments (from `ardent_vendor_fraud.json`).

## Step 2. Structure: case objects and dispute graph

Dispute graph: 34 nodes, 49 links.
Mutually exclusive facts: g_approver = f_personal, f_delegate; g_goods = f_no_goods, f_delivered

## Step 3. Evidence linking (NLU / LLM)

| Evidence | Supports / contradicts (in use) | Proposed by | Same as case file |
|---|---|---|---|
| e_erp_log | f_approved / - | case file (rules agree) | yes |
| e_device_log | f_personal / f_delegate | case file (rules agree) | yes |
| e_roc | f_shell / - | case file | no (rules said f_diverted / -; case file kept, check by hand) |
| e_bank_trail | f_shell / - | case file | no (rules said f_approved / -; case file kept, check by hand) |
| e_grn | f_no_goods / f_delivered | llm+rules | yes |
| e_warehouse | f_no_goods / f_delivered | case file | no (LLM said f_personal / f_delegate; case file kept, check by hand) |
| e_audit | f_no_goods / f_delivered | case file | no |
| e_whatsapp | f_diverted / - | case file (LLM agrees) | yes |
| e_whistle | f_diverted / - | case file (rules agree) | yes |
| e_credit | f_diverted / - | case file (LLM agrees) | yes |
| e_counsel_memo | f_diverted / - | case file (rules agree) | yes |
| e_travel | f_delegate / f_personal | case file | no |
| e_anita | f_delegate / f_personal | case file | no (rules said f_approved / -; case file kept, check by hand) |
| e_rohan | f_delivered / f_shell | case file | no (rules said f_delivered / f_no_goods; case file kept, check by hand) |
| e_challans | f_delivered / f_no_goods | case file (rules agree) | yes |

A link is changed only when the LLM and the rules agree; otherwise the case file's link is kept. Changed: 0. Flagged for a human to check: 5. 8/15 readings agree with the case file.
- w_anon: "Someone told me the CFO is siphoning money through a fake vendor." -> certainty 1.0, hearsay

Counterarguments found in the testimony:
- w_warehouse (contradiction, statement): "No Coastline goods ever arrived." -> attacks d2
- w_warehouse (contradiction, statement): "Our goods-received register has no Coastline entries at all." -> attacks d2
- w_warehouse (contradiction, concession): "I should be clear that I only checked the main Mumbai warehouse. I never looked at the Pune depot." -> attacks d2
- w_rohan (contradiction, statement): "We delivered the goods to the Pune depot." -> attacks p2

## Step 4. Admissibility (CSP)

| Evidence | Ruling |
|---|---|
| e_erp_log | ADMITTED |
| e_device_log | ADMITTED |
| e_roc | ADMITTED |
| e_bank_trail | ADMITTED |
| e_grn | ADMITTED |
| e_warehouse | ADMITTED |
| e_audit | ADMITTED |
| e_whatsapp | EXCLUDED: Failed Authenticity, Electronic-record certificate |
| e_whistle | EXCLUDED: Failed Hearsay, Competence |
| e_credit | EXCLUDED: Failed Procedure |
| e_counsel_memo | EXCLUDED: Failed Privilege |
| e_travel | ADMITTED |
| e_anita | ADMITTED |
| e_rohan | ADMITTED |
| e_challans | EXCLUDED: Failed Authenticity |

## Step 5. Law: retrieval and legal certainty

| Argument | Top authority | Legal certainty | Counters |
|---|---|---|---|
| p1 | Rule 4, Ardent Foods Delegation of Financial Powers (fictional) | 49.9% | d1 |
| p2 | Saffron Retail v. Kaur (2021) | 30.7% | d2 |
| p3 | Meridian Mills v. Sarin (2018) | 47.5% | - |
| p4 | N. Raghavender V. State Of Andhra Pradesh, Cbi (2021), Supreme Court, paras 71-72 | 58.1% | - |
| d1 | Kestrel Foods v. Banerjee (2020) | 86.2% | p1 |
| d2 | SC case 2021_9_177_188_EN (2021), paras 5-6 | 49.8% | p1, p2 |

Rules of the fictional setting, read by NLU (elements found in the text vs declared):

| Rule | Declared elements | Found by NLU | Other conditions |
|---|---|---|---|
| Rule 4, Ardent Foods Delegation of Financial Powers (fictional) | f_approved, f_shell | f_approved | - |
| Clause 9, Ardent Foods Procurement Policy (fictional) | f_no_goods, f_approved | f_no_goods | - |

## Step 6. Burden of proof: who must prove what

- **Plaintiff**: Establish(f_approved), Establish(f_personal), Establish(f_shell), Establish(f_no_goods), Establish(f_diverted)
- **Defendant**: PreventProof(f_approved), PreventProof(f_personal), PreventProof(f_shell), PreventProof(f_no_goods), PreventProof(f_diverted), Establish(f_delegate), Establish(f_delivered)

## Step 7. Planning: each lawyer's path

| Side | Goal | Plan |
|---|---|---|
| Plaintiff | Establish(f_approved) | InterviewWitness(w_it) -> VerifyEvidence(e_erp_log) -> VerifyTimestamp(e_erp_log) -> PresentExhibit(e_erp_log) -> EstablishFact(f_approved) |
| Plaintiff | Establish(f_personal) | none (best reachable f_personal=62.1%) |
| Plaintiff | Establish(f_shell) | ObtainRecord(e_roc) -> VerifyEvidence(e_roc) -> PresentExhibit(e_roc) -> EstablishFact(f_shell) |
| Plaintiff | Establish(f_no_goods) | InterviewWitness(w_auditor) -> VerifyEvidence(e_audit) -> PresentExhibit(e_audit) -> RaiseObjection(e_challans: Authenticity) -> EstablishFact(f_no_goods) |
| Plaintiff | Establish(f_diverted) | none (best reachable f_diverted=57.3%) |
| Defendant | PreventProof(f_approved) | none (best reachable f_approved=72.8%) |
| Defendant | PreventProof(f_personal) | InterviewWitness(w_anita) -> VerifyEvidence(e_anita) -> PresentExhibit(e_anita) |
| Defendant | PreventProof(f_shell) | none (best reachable f_shell=87.7%) |
| Defendant | PreventProof(f_no_goods) | none (best reachable f_no_goods=90.2%) |
| Defendant | PreventProof(f_diverted) | none (best reachable f_diverted=78.9%) |
| Defendant | Establish(f_delegate) | none (best reachable f_delegate=47.7%) |
| Defendant | Establish(f_delivered) | none (best reachable f_delivered=9.8%) |

## Step 8. Hearing

Minimax line (belief scoring): p1 -> d1 -> p2 (score -0.366).
Rulings: e_erp_log admitted; e_device_log admitted; e_audit admitted; e_roc admitted; e_bank_trail admitted; e_whatsapp sustained (Authenticity, Electronic-record certificate); e_credit sustained (Procedure); e_counsel_memo sustained (Privilege); e_grn admitted; e_warehouse admitted; e_whistle sustained (Hearsay, Competence); e_travel admitted; e_anita admitted; e_rohan admitted; e_challans sustained (Authenticity)
Re-planning events: 3. Utterances: 59.
Evidence minimax (2 lead exhibits each): Plaintiff:e_device_log -> Defendant:e_travel -> Plaintiff:e_audit -> Defendant:e_anita.
Arguments exchange: Plaintiff presentation p1; Defendant response d1 (answers p1); Plaintiff presentation p2; Plaintiff rebuttal p1 (answers d1).

Belief after each event:
- *Plaintiff case*: e_erp_log admitted. P(f_approved) 50.0% -> 72.8%; P(f_diverted) 44.9% -> 51.9%
- *Plaintiff case*: e_device_log admitted. P(f_personal) 50.0% -> 71.6%; P(f_delegate) 50.0% -> 28.4%; P(f_diverted) 51.9% -> 55.3%
- *Plaintiff case*: e_audit admitted. P(f_no_goods) 50.0% -> 74.4%; P(f_delivered) 50.0% -> 25.6%; P(f_diverted) 55.3% -> 62.7%
- *Plaintiff case*: e_roc admitted. P(f_shell) 50.0% -> 74.5%; P(f_diverted) 62.7% -> 72.0%
- *Plaintiff case*: e_bank_trail admitted. P(f_shell) 74.5% -> 88.9%; P(f_diverted) 72.0% -> 77.4%
- *Plaintiff case*: e_grn admitted. P(f_no_goods) 74.4% -> 87.6%; P(f_delivered) 25.6% -> 12.4%; P(f_diverted) 77.4% -> 81.0%
- *Plaintiff case*: e_warehouse admitted. P(f_no_goods) 87.6% -> 95.2%; P(f_delivered) 12.4% -> 4.8%; P(f_diverted) 81.0% -> 83.0%
- *Plaintiff case*: Suresh clarified on cross-examination. P(f_no_goods) 95.2% -> 91.2%; P(f_delivered) 4.8% -> 8.8%; P(f_diverted) 83.0% -> 82.0%
- *Defendant case*: e_travel admitted. P(f_personal) 71.6% -> 64.0%; P(f_delegate) 28.4% -> 36.0%; P(f_diverted) 82.0% -> 81.1%
- *Defendant case*: e_anita admitted. P(f_personal) 64.0% -> 52.3%; P(f_delegate) 36.0% -> 47.7%; P(f_diverted) 81.1% -> 79.7%
- *Defendant case*: Anita was impeached on cross-examination. P(f_personal) 52.3% -> 62.1%; P(f_delegate) 47.7% -> 37.9%; P(f_diverted) 79.7% -> 80.8%
- *Defendant case*: e_rohan admitted. P(f_shell) 88.9% -> 87.7%; P(f_no_goods) 91.2% -> 90.2%; P(f_delivered) 8.8% -> 9.8%; P(f_diverted) 80.8% -> 80.1%
- *Defendant case*: Rohan was impeached on cross-examination. P(f_shell) 87.7% -> 88.3%; P(f_no_goods) 90.2% -> 90.7%; P(f_delivered) 9.8% -> 9.3%; P(f_diverted) 80.1% -> 80.5%

## Step 9. Investigation

Timeline clashes: none
Unresolved before investigation: f_personal, f_delegate
- RL on f_personal: Conclude (belief after: 62.1%)
No further investigation would settle the unresolved facts.

## Step 10. Fact decisions (threshold 70%)

| Fact | Belief | Decision |
|---|---|---|
| f_approved: Vikram's ERP account approved the fourteen Coastline invoices | 72.8% | accepted |
| f_personal: Vikram personally made the approvals | 62.1% | unresolved |
| f_delegate: His deputy Anita made the approvals using delegated access | 37.9% | unresolved |
| f_shell: Coastline Traders is a front controlled for Vikram's benefit | 88.3% | accepted |
| f_no_goods: No goods were delivered against the Coastline invoices | 90.7% | accepted |
| f_delivered: Coastline delivered goods to the Pune depot | 9.3% | rejected |
| f_diverted: Vikram knowingly diverted company money to Coastline Traders | 80.5% | accepted |

## Step 11. Outcome: judgment

> Findings: Vikram's ERP account approved the fourteen Coastline invoices [f_approved]: 72.8%; Vikram personally made the approvals [f_personal]: 62.1%; His deputy Anita made the approvals using delegated access [f_delegate]: 37.9%; Coastline Traders is a front controlled for Vikram's benefit [f_shell]: 88.3%; No goods were delivered against the Coastline invoices [f_no_goods]: 90.7%; Coastline delivered goods to the Pune depot [f_delivered]: 9.3%; Vikram knowingly diverted company money to Coastline Traders [f_diverted]: 80.5%. Excluded and not considered: e_whatsapp, e_credit, e_counsel_memo, e_whistle, e_challans. Plaintiff's strongest argument is p2 (Coastline was a sham vendor that delivered nothing; facts 90.7%, law 30.7%). Its major weakness: even its weakest fact, f_no_goods, is at 90.7%, although e_rohan points the other way; Saffron Retail v. Kaur (2021) supports this. Defence's strongest argument is d1 (His deputy approved the invoices under delegated access while he was abroad; facts 37.9%, law 86.2%). Its major weakness: f_delegate stands at only 37.9%, and the testimony behind it (e_anita) was impeached; Tamarind Exports v. Oberoi (2019) supports this. Unresolved: f_personal, f_delegate. Final claim [f_diverted] (Vikram knowingly diverted company money to Coastline Traders): 80.5%, from its own evidence 50.0%, adjusted by the facts it depends on (f_approved 72.8%, f_personal 62.1%, f_shell 88.3%, f_no_goods 90.7%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_diverted is proven on the facts (80.5%), but no plaintiff argument relying on it has legal certainty of at least 50% (best 49.9%), so the law does not clearly attach liability.
**Outcome: claim NOT ESTABLISHED.**

