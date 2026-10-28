# Hearing transcript: Ardent Foods Fake-Vendor Fraud


## Opening

**Judge Rao** *(LLM)*: This court will hear Ardent Foods Fake-Vendor Fraud. The dispute revolves around fourteen invoices worth Rs 1.2 crore from Coastline Traders, which Vikram Shetty, the former CFO of Ardent Foods, approved between 3 and 28 March. The burden of proof lies with the plaintiff, Ardent Foods Pvt Ltd.

**Ms. Shah** *(LLM)*: Ladies and gentlemen of the court, the plaintiff will demonstrate through evidence from e_erp_log, e_device_log, e_roc, and e_bank_trail that Vikram personally approved payments to a company secretly run for his benefit, as stated in Rule 4 of the Ardent Foods Delegation of Financial Powers. Furthermore, we will present proof that Coastline was indeed a sham vendor that delivered nothing, as shown in [p2]. `[e_erp_log, e_device_log, e_roc, e_bank_trail, p1, p2, rule_ardent_fin_4]`

> *Minimax (depth 3, belief scoring) expected exchange: p1 -> d1 -> p2, score -0.366*

> *Evidence minimax (2 lead exhibits each): P:e_device_log -> D:e_travel -> P:e_audit -> D:e_anita, score -0.183*

**Mr. Menon** *(LLM)*: Ladies and gentlemen of the court, the defence case is straightforward. The plaintiff must prove its case, and in this instance, the evidence [d1] suggests that the defendant's deputy approved the invoices under delegated access while the defendant was abroad, as per the terms of the agreement. This fact is supported by the precedent set in Kestrel Foods v. Banerjee (2020) [prec_kestrel_2020]. `[d1, prec_kestrel_2020]`

**Mr. Menon** *(LLM)*: Ladies and gentlemen of the court, the defence case is straightforward: Coastline genuinely delivered goods to the Pune depot, as evidenced by [d2]. We will demonstrate that the plaintiff's claims are unfounded and that the burden of proof lies with them. `[d2, chroma:2021_9_177_188_EN:5]`

> *Plaintiff plans at start: Establish(f_approved): 5 steps, Establish(f_personal): unreachable (best 62.1%), Establish(f_shell): 4 steps, Establish(f_no_goods): 5 steps, Establish(f_diverted): unreachable (best 57.3%)*

> *Defendant plans at start: Establish(f_delegate): unreachable (best 47.7%), Establish(f_delivered): unreachable (best 9.8%)*


## Plaintiff case

**Ms. Shah** *(LLM)*: Can you please elaborate on the fact that user vshetty approved fourteen Coastline invoices between 3rd and 28th March, and also approve eleven transactions from Vikram's laptop while connected to a VPN from a Singapore hotel IP? `[e_device_log, e_erp_log]`

**Farah (ERP administrator)**: The ERP approval log shows all fourteen Coastline invoices approved by user vshetty in March. The device log shows eleven approvals came from Vikram's own laptop over VPN from Singapore. I exported the logs myself and signed the certificate. `[e_erp_log, e_device_log]`
<sub>Model rewordings rejected: unknown ids ['e_logs']; unknown ids ['[e_logs]'] - the grounded draft was used</sub>

**Ms. Shah** *(LLM)*: I formally tender the exhibit e_erp_log: ERP approval log: fourteen Coastline invoices approved by user vshetty between 3 and 28 March, as per the context provided by Farah, the ERP administrator. `[e_erp_log]`

> *e_erp_log admitted. P(f_approved) 50.0% -> 72.8%; P(f_diverted) 44.9% -> 51.9%*

**Ms. Shah**: I tender e_device_log: Device log: eleven approvals from Vikram's own laptop over VPN from a Singapore hotel IP. `[e_device_log]`
<sub>Model rewordings rejected: unknown ids ['[e_device_log]'] - the grounded draft was used</sub>

> *e_device_log admitted. P(f_personal) 50.0% -> 71.6%; P(f_delegate) 50.0% -> 28.4%; P(f_diverted) 51.9% -> 55.3%*

**Ms. Shah** *(LLM)*: Can you explain to the court why the consecutive invoice numbers and lack of delivery challans in the forensic audit report suggest a potential discrepancy in the company's inventory management? `[e_audit]`

**Neha (forensic auditor)** *(LLM)*: I have reviewed the fourteen Coastline invoices and found that they have consecutive numbers, which raises a red flag for potential discrepancies in the billing process. Furthermore, the absence of delivery challans or transport receipts suggests that goods may not have been delivered as claimed. This lack of matching stock in the books further supports my concerns about the accuracy of the company's inventory records. `[e_audit]`

**Ms. Shah** *(LLM)*: I formally tender the exhibit e_audit: Forensic audit report: consecutive invoice numbers, no delivery challans, no matching stock, as per the instructions of Neha, the forensic auditor. `[e_audit]`
<sub>Model rewordings rejected: unknown ids ['[e_audit]']</sub>

> *e_audit admitted. P(f_no_goods) 50.0% -> 74.4%; P(f_delivered) 50.0% -> 25.6%; P(f_diverted) 55.3% -> 62.7%*

**Ms. Shah** *(LLM)*: I formally tender this exhibit to the court, which is a copy of the Company registry record [e_roc] that confirms Coastline's sole director is Rohan, Vikram's brother-in-law, as stated. `[e_roc]`

> *e_roc admitted. P(f_shell) 50.0% -> 74.5%; P(f_diverted) 62.7% -> 72.0%*

**Ms. Shah** *(LLM)*: I formally tender this exhibit to the court, which is a bank trail showing that Coastline transferred Rs 80 lakh to the Shetty Family Trust within a week of payment, as per the bank's records [e_bank_trail]. `[e_bank_trail]`

> *e_bank_trail admitted. P(f_shell) 74.5% -> 88.9%; P(f_diverted) 72.0% -> 77.4%*

**Ms. Shah**: I tender e_whatsapp: Uncertified screenshot of a WhatsApp chat in which Vikram tells Rohan to send the usual seventy percent. `[e_whatsapp]`
<sub>Model rewordings rejected: unknown ids ['[e_logs]'] - the grounded draft was used</sub>

**Mr. Menon** *(LLM)*: I object to the exhibit on the grounds of authenticity and electronic-record certificate, as the WhatsApp screenshot lacks a certificate identifying the record and the device that produced it, signed by a person in charge of the computer or device and an expert. `[bsa_s63, e_whatsapp]`

**Judge Rao** *(LLM)*: The objection is sustained. The WhatsApp screenshot is excluded as it lacks authenticity and an electronic-record certificate, in contravention of Section 63 of the Bharatiya Sakshya Adhiniyam, 2023. The court will not consider the exhibit. `[bsa_s63, e_whatsapp]`

> *e_whatsapp excluded and not counted.*

**Ms. Shah**: I tender e_credit: Credit bureau report showing Vikram had large overdue personal loans, pulled without his consent. `[e_credit]`
<sub>Model rewordings rejected: unknown ids ['[e_logs]'] - the grounded draft was used</sub>

**Mr. Menon**: Objection to e_credit: procedure. See Section 3 (IEA s.5), Bharatiya Sakshya Adhiniyam, 2023. `[e_credit, bsa_s3]`
<sub>Model rewordings rejected: drifted from the draft (kept 14% of its key words); unknown ids ['IEA s.5, bsa_s3']; unknown ids ['IEA s.5'] - the grounded draft was used</sub>

**Judge Rao** *(LLM)*: The objection is sustained. The court finds that the credit bureau report was pulled without Vikram's consent, which is a violation of Section 3 of the Bharatiya Sakshya Adhiniyam, 2023. As per the authority, evidence may be given of facts in issue and relevant facts, and the court will not consider the report. `[bsa_s3, e_credit]`
<sub>Model rewordings rejected: adds a negation not in the draft</sub>

> *e_credit excluded and not counted.*

**Ms. Shah** *(LLM)*: I formally tender Exhibit A, Company counsel's legal memo assessing Vikram's liability, on behalf of Ardent Foods Pvt Ltd's legal department. `[e_counsel_memo]`

**Mr. Menon** *(LLM)*: I move the court to reject the exhibit as privileged under Section 132 of the Bharatiya Sakshya Adhiniyam, 2023, as it falls within the scope of professional communications between the company counsel and Vikram. `[bsa_s132, e_counsel_memo]`

**Judge Rao** *(LLM)*: The objection is sustained as the legal memo is privileged under Section 132 of the Bharatiya Sakshya Adhiniyam, 2023, as it falls under the scope of professional communications protected by law. `[bsa_s132, e_counsel_memo]`

> *e_counsel_memo excluded and not counted.*

**Ms. Shah** *(LLM)*: Suresh, can you confirm that the Goods-received register at the main warehouse shows no entries for Coastline goods, and do you also confirm that Coastline goods have never arrived at this warehouse? `[e_grn, e_warehouse]`

**Suresh (warehouse manager)** *(LLM)*: I am stating that we have not received any Coastline goods, as our goods-received register does not show any entries for Coastline goods at all. `[e_grn, e_warehouse]`

**Ms. Shah** *(LLM)*: I formally tender this exhibit to the court, which is the Goods-received register: no Coastline entries at the main warehouse, as per the statement of Suresh, the warehouse manager. `[e_grn]`

> *e_grn admitted. P(f_no_goods) 74.4% -> 87.6%; P(f_delivered) 25.6% -> 12.4%; P(f_diverted) 77.4% -> 81.0%*

**Ms. Shah**: I tender e_warehouse: Suresh: no Coastline goods ever arrived. `[e_warehouse]`
<sub>Model rewordings rejected: unknown ids ['[e_warehouse]'] - the grounded draft was used</sub>

> *e_warehouse admitted. P(f_no_goods) 87.6% -> 95.2%; P(f_delivered) 12.4% -> 4.8%; P(f_diverted) 81.0% -> 83.0%*

**Mr. Menon**: Suresh, how much of what you described did you actually see or check yourself? `[e_warehouse, bsa_s158]`
<sub>Model rewordings rejected: drifted from the draft (kept 17% of its key words) - the grounded draft was used</sub>

**Suresh (warehouse manager)**: I should be clear that I only checked the main Mumbai warehouse. I never looked at the Pune depot. `[e_warehouse]`
<sub>Model rewordings rejected: adds a negation not in the draft - the grounded draft was used</sub>

> *Suresh clarified on cross-examination. P(f_no_goods) 95.2% -> 91.2%; P(f_delivered) 4.8% -> 8.8%; P(f_diverted) 83.0% -> 82.0%*

> *Re-planning (Plaintiff) after 'Suresh clarified on cross-examination': plans unchanged*

**Ms. Shah**: Suresh, on re-examination: what can you tell the court for certain? `[e_warehouse]`
<sub>Model rewordings rejected: not valid JSON - the grounded draft was used</sub>

**Suresh (warehouse manager)** *(LLM)*: I can confirm that no Coastline consignment was ever received at our Mumbai warehouse and the goods-received register shows no such entries. `[e_warehouse]`

> *Re-examination of Suresh: clarification only, no new evidence, beliefs unchanged.*

> *Anonymous whistleblower does not appear; counsel offers the statement without the witness.*

**Ms. Shah**: I tender e_whistle: Anonymous whistleblower email: the CFO is siphoning money. `[e_whistle]`
<sub>Model rewordings rejected: unknown ids ['[e_logs]'] - the grounded draft was used</sub>

**Mr. Menon**: Objection to e_whistle: hearsay, competence. See Section 55 (IEA s.60), Bharatiya Sakshya Adhiniyam, 2023. `[e_whistle, bsa_s55]`
<sub>Model rewordings rejected: adds a negation not in the draft - the grounded draft was used</sub>

**Judge Rao**: Objection sustained. e_whistle is excluded (hearsay, competence) under Section 55 (IEA s.60), Bharatiya Sakshya Adhiniyam, 2023. The court will not consider it. `[e_whistle, bsa_s55]`
<sub>Model rewordings rejected: unknown ids ['e_logs'] - the grounded draft was used</sub>

> *e_whistle excluded and not counted.*


## Defendant case

**Mr. Menon**: I tender e_travel: Travel desk record: Vikram was in Singapore from 10 to 17 March, which shows where he was but not who used his login. `[e_travel]`
<sub>Model rewordings rejected: drifted from the draft (kept 40% of its key words); unknown ids ['e_logs']; unknown ids ['[e_travel]'] - the grounded draft was used</sub>

> *e_travel admitted. P(f_personal) 71.6% -> 64.0%; P(f_delegate) 28.4% -> 36.0%; P(f_diverted) 82.0% -> 81.1%*

**Mr. Menon** *(LLM)*: Can you confirm that you approved the Coastline invoices using delegated access while Vikram was abroad, as stated in your testimony? `[e_anita]`

**Anita (deputy finance manager)**: I approved the Coastline invoices using my delegated access while Vikram was abroad. `[e_anita]`
<sub>Model rewordings rejected: unknown ids ['[e_anita]', 'e_logs'] - the grounded draft was used</sub>

**Mr. Menon**: I tender e_anita: Anita: I approved the Coastline invoices using delegated access while Vikram was abroad. `[e_anita]`
<sub>Model rewordings rejected: unknown ids ['e_logs'] - the grounded draft was used</sub>

> *e_anita admitted. P(f_personal) 64.0% -> 52.3%; P(f_delegate) 36.0% -> 47.7%; P(f_diverted) 81.1% -> 79.7%*

**Ms. Shah** *(LLM)*: Anita, as a deputy finance manager, isn `[bsa_s158, e_anita]`

**Anita (deputy finance manager)**: Only three of the fourteen were approved by me. The other eleven came from Vikram's own laptop. `[e_anita]`
<sub>Model rewordings rejected: unknown ids ['e_logs']; adds a negation not in the draft; drifted from the draft (kept 25% of its key words) - the grounded draft was used</sub>

> *Anita was impeached on cross-examination. P(f_personal) 52.3% -> 62.1%; P(f_delegate) 47.7% -> 37.9%; P(f_diverted) 79.7% -> 80.8%*

> *Re-planning (Defendant) after 'Anita was impeached on cross-examination': Establish(f_delegate) was unreachable (best 47.7%), now unreachable (best 37.9%)*

> *Re-planning (Defendant) after 'Anita was impeached on cross-examination': Establish(f_delivered) was unreachable (best 9.8%), now unreachable (best 11.6%)*

**Mr. Menon**: Anita, on re-examination: what can you tell the court for certain? `[e_anita]`
<sub>Model rewordings rejected: not valid JSON - the grounded draft was used</sub>

**Anita (deputy finance manager)**: She approved three Coastline invoices herself on 21 and 28 March on Vikram's instruction. `[e_anita]`
<sub>Model rewordings rejected: unknown ids ['e_logs']; unknown ids ['[e_anita]', 'e_logs'] - the grounded draft was used</sub>

> *Re-examination of Anita: clarification only, no new evidence, beliefs unchanged.*

**Mr. Menon**: Rohan, please tell the court what you know about this: Rohan: Coastline delivered goods to the Pune depot and Vikram has no stake in it; Unsigned delivery challans for the Pune depot prepared by Coastline. `[e_rohan, e_challans]`
<sub>Model rewordings rejected: drifted from the draft (kept 31% of its key words) - the grounded draft was used</sub>

**Rohan (Coastline director, Vikram's brother-in-law)** *(LLM)*: I confirm that Coastline is my business and I am its director, and I can assure that Vikram has no stake in it. We have delivered goods to the Pune depot, as evident from the unsigned delivery challans prepared by Coastline. These challans serve as proof of our delivery, [e_challans]. `[e_rohan]`

**Mr. Menon** *(LLM)*: I formally tender this exhibit to the court, which states that Rohan: Coastline delivered goods to the Pune depot and Vikram has no stake in it, as per the testimony of Rohan, the director of Coastline and Vikram's brother-in-law. `[e_rohan]`

> *e_rohan admitted. P(f_shell) 88.9% -> 87.7%; P(f_no_goods) 91.2% -> 90.2%; P(f_delivered) 8.8% -> 9.8%; P(f_diverted) 80.8% -> 80.1%*

**Mr. Menon**: I tender e_challans: Unsigned delivery challans for the Pune depot prepared by Coastline. `[e_challans]`
<sub>Model rewordings rejected: unknown ids ['[e_logs]'] - the grounded draft was used</sub>

**Ms. Shah** *(LLM)*: I object to the exhibit on the grounds of authenticity, as the certificate required under Section 63 of the Bharatiya Sakshya Adhiniyam, 2023, is missing, which is a crucial piece of evidence to establish the authenticity of the unsigned delivery challans. `[bsa_s63, e_challans]`
<sub>Model rewordings rejected: adds a negation not in the draft</sub>

**Judge Rao** *(LLM)*: The objection is sustained. The electronic challans, e_challans, are excluded from evidence due to concerns over authenticity, as per Section 63 of the Bharatiya Sakshya Adhiniyam, 2023. The court will not consider this exhibit. `[bsa_s63, e_challans]`

> *e_challans excluded and not counted.*

**Ms. Shah**: Rohan, you are described as Coastline director, Vikram's brother-in-law. Are you really neutral in this case? `[e_rohan, bsa_s158]`
<sub>Model rewordings rejected: not valid JSON; drifted from the draft (kept 44% of its key words) - the grounded draft was used</sub>

**Rohan (Coastline director, Vikram's brother-in-law)**: That is right (Coastline director, Vikram's brother-in-law). But what I told the court is what I remember. `[e_rohan]`
<sub>Model rewordings rejected: adds a negation not in the draft; drifted from the draft (kept 12% of its key words) - the grounded draft was used</sub>

> *Rohan was impeached on cross-examination. P(f_shell) 87.7% -> 88.3%; P(f_no_goods) 90.2% -> 90.7%; P(f_delivered) 9.8% -> 9.3%; P(f_diverted) 80.1% -> 80.5%*

> *Re-planning (Defendant) after 'Rohan was impeached on cross-examination': Establish(f_delivered) was unreachable (best 11.6%), now unreachable (best 11.0%)*

**Mr. Menon**: Rohan, on re-examination: what can you tell the court for certain? `[e_rohan]`
<sub>Model rewordings rejected: not valid JSON - the grounded draft was used</sub>

**Rohan (Coastline director, Vikram's brother-in-law)**: Rohan is Coastline's sole director and Vikram's brother-in-law. `[e_rohan]`
<sub>Model rewordings rejected: adds a negation not in the draft; unknown ids ['e_logs'] - the grounded draft was used</sub>

> *Re-examination of Rohan: clarification only, no new evidence, beliefs unchanged.*


## Court investigation

**Inspector Iyer**: On f_personal (Vikram personally made the approvals), no further fact-finding step would change the belief. After it, the belief is 62.1%, so the fact remains unresolved. `[f_personal]`
<sub>Model rewordings rejected: unknown ids ['context/fact', 'draft/allowed_ids']; unknown ids ['context', 'e_logs'] - the grounded draft was used</sub>


## Arguments

> *Minimax on the evidence as heard: p1 -> d1 -> p2, score -0.175*

**Ms. Shah**: Vikram personally approved payments to a company secretly run for his benefit [p1]. The facts it needs: f_approved 72.8%, f_personal 62.1%, f_shell 88.3%; the rule is Rule 4, Ardent Foods Delegation of Financial Powers (fictional). `[p1, rule_ardent_fin_4]`
<sub>Model rewordings rejected: adds a negation not in the draft; dropped computed numbers ['62.1%', '72.8%', '88.3%'] - the grounded draft was used</sub>

**Mr. Menon**: In answer to p1: His deputy approved the invoices under delegated access while he was abroad [d1]. The weak point is that f_personal stands at only 62.1%, because e_anita points the other way; Kestrel Foods v. Banerjee (2020) supports this. `[d1, p1, f_personal, e_anita, prec_kestrel_2020]`
<sub>Model rewordings rejected: adds a negation not in the draft - the grounded draft was used</sub>

**Ms. Shah** *(LLM)*: We argue that the facts clearly support the claim that Coastline was indeed a sham vendor, as evidenced by the 90.7% f_no_goods rate [f_no_goods], which is a clear indication of a lack of delivery [p2]. Furthermore, the relevant rule from SC case 2020_11_706_785_EN (2020) in paras 75-76 provides the necessary legal framework to support our argument [chroma:2020_11_706_785_EN:75]. `[f_no_goods, p2, chroma:2020_11_706_785_EN:75]`

**Ms. Shah** *(LLM)*: While the deputy's approval of the invoices may seem like a mitigating factor, it is crucial to note that the fact that the delegate's access was only 37.9% [f_delegate] and the testimony behind it was impeached [e_anita] raises significant doubts about the legitimacy of the payments. Furthermore, the Supreme Court's ruling in Tamarind Exports v. Oberoi (2019) [prec_tamarind_2019] supports the notion that a mere 37.9% approval is not sufficient to validate the payments. As such, the counterargument falls short in addressing the core issue of Vikram's personal approval of the payments. `[f_delegate, e_anita, prec_tamarind_2019]`
<sub>Model rewordings rejected: adds a negation not in the draft; unknown ids ['e_logs']</sub>


## Closing

**Ms. Shah**: Our strongest point is e_roc. The other side relies on e_anita, but it does not carry the case. p1 rests on facts at 39.9%; p2 rests on facts at 90.7%. `[e_roc, e_anita, p1, p2]`
<sub>Model rewordings rejected: drifted from the draft (kept 36% of its key words); drifted from the draft (kept 45% of its key words) - the grounded draft was used</sub>

**Mr. Menon**: Our strongest point is e_anita. The other side relies on e_audit, but it does not carry the case. d1 rests on facts at 37.9%; d2 rests on facts at 9.3%. `[e_anita, e_audit, d1, d2]`
<sub>Model rewordings rejected: unknown ids ['e_logs']; drifted from the draft (kept 33% of its key words); dropped computed numbers ['37.9%', '9.3%'] - the grounded draft was used</sub>

> *Argument p3 has no admissible evidence left and is withdrawn from consideration.*

> *Argument p4 has no admissible evidence left and is withdrawn from consideration.*


## Judgment

**Judge Rao** *(LLM)*: Findings: Vikram's ERP account approved the fourteen Coastline invoices [f_approved]: 72.8%; Vikram personally made the approvals [f_personal]: 62.1%; His deputy Anita made the approvals using delegated access [f_delegate]: 37.9%; Coastline Traders is a front controlled for Vikram's benefit [f_shell]: 88.3%; No goods were delivered against the Coastline invoices [f_no_goods]: 90.7%; Coastline delivered goods to the Pune depot [f_delivered]: 9.3%; Vikram knowingly diverted company money to Coastline Traders [f_diverted]: 80.5%. Excluded and not considered: e_whatsapp, e_credit, e_counsel_memo, e_whistle, e_challans. Plaintiff's strongest argument is p2 (Coastline was a sham vendor that delivered nothing; facts 90.7%, law 30.7%). Its major weakness: even its weakest fact, f_no_goods, is at 90.7%, although e_rohan points the other way; Saffron Retail v. Kaur (2021) supports this. Defence's strongest argument is d1 (His deputy approved the invoices under delegated access while he was abroad; facts 37.9%, law 86.2%). Its major weakness: f_delegate stands at only 37.9%, and the testimony behind it (e_anita) was impeached; Tamarind Exports v. Oberoi (2019) supports this. Unresolved: f_personal, f_delegate. Final claim [f_diverted] (Vikram knowingly diverted company money to Coastline Traders): 80.5%, from its own evidence 50.0%, adjusted by the facts it depends on (f_approved 72.8%, f_personal 62.1%, f_shell 88.3%, f_no_goods 90.7%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_diverted is proven on the facts (80.5%), but no plaintiff argument relying on it has legal certainty of at least 50% (best 49.9%), so the law does not clearly attach liability. `[d1, e_anita, e_challans, e_counsel_memo, e_credit, e_rohan, e_whatsapp, e_whistle, f_approved, f_delegate, f_delivered, f_diverted, f_no_goods, f_personal, f_shell, p2, prec_saffron_2021, prec_tamarind_2019]`
