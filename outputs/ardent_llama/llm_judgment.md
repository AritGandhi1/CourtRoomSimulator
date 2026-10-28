# Judgment written by Ollama (llama3.2)

*This text was written by the model from the computed findings and is reproduced unchanged. The simulator's own decision is in pipeline_report.md; the checks below compare the two.*

---

**AR Dent Foods Pvt Ltd vs Vikram Shetty**

**Case No:** [insert case no]

**Date:** [insert date]

**Before:** Judge Rao

**Reasoned Judgment:**

This civil case was filed by Ardent Foods Pvt Ltd against Vikram Shetty, the former CFO of the company, alleging that Vikram knowingly diverted company money to Coastline Traders, a front run by his brother-in-law. The plaintiff claimed that Vikram personally approved payments to a company secretly run for his benefit, while Coastline was a sham vendor that delivered nothing.

**Findings:**

1. **f_approved**: Vikram's ERP account approved the fourteen Coastline invoices. Belief: 72.8%
2. **f_personal**: Vikram personally made the approvals. Belief: 62.1%
3. **f_delegate**: His deputy Anita made the approvals using delegated access. Belief: 37.9%
4. **f_shell**: Coastline Traders is a front controlled for Vikram's benefit. Belief: 88.3%
5. **f_no_goods**: No goods were delivered against the Coastline invoices. Belief: 90.7%
6. **f_delivered**: Coastline delivered goods to the Pune depot. Belief: 9.3%
7. **f_diverted**: Vikram knowingly diverted company money to Coastline Traders. Belief: 80.5%

**Excluded Evidence:**

* e_whatsapp: Authenticity and Electronic-record certificate excluded due to lack of evidence.
* e_credit: Procedure excluded due to lack of relevance.
* e_counsel_memo: Privilege excluded due to legal representation.
* e_whistle: Hearsay and Competence excluded due to lack of credibility.
* e_challans: Authenticity excluded due to lack of evidence.

**Admitted Evidence:**

* e_erp_log: ERP approval log showing fourteen Coastline invoices approved by user vshetty between 3 and 28 March.
* e_device_log: Device log showing eleven approvals from Vikram's own laptop over VPN from a Singapore hotel IP.
* e_roc: Company registry record showing Coastline's sole director is Rohan, Vikram's brother-in-law.
* e_bank_trail: Bank trail showing Coastline transferred Rs 80 lakh to the Shetty Family Trust within a week of payment.
* e_grn: Goods-received register showing no Coastline entries at the main warehouse.
* e_warehouse: Suresh testifying that no Coastline goods ever arrived.
* e_audit: Forensic audit report showing consecutive invoice numbers, no delivery challans, and no matching stock.
* e_travel: Travel desk record showing Vikram was in Singapore from 10 to 17 March.
* e_anita: Anita testifying that she approved the Coastline invoices using delegated access while Vikram was abroad.
* e_rohan: Rohan testifying that Coastline delivered goods to the Pune depot and Vikram has no stake in it.

**Strongest Arguments:**

* Plaintiff: p2 (Coastline was a sham vendor that delivered nothing; facts 90.7%, law 30.7%). Its major weakness: even its weakest fact, f_no_goods, is at 90.7%, although e_rohan points the other way; Saffron Retail v. Kaur (2021) supports this.
* Defendant: d1 (His deputy approved the invoices under delegated access while he was abroad; facts 37.9%, law 86.2%). Its major weakness: f_delegate stands at only 37.9%, and the testimony behind it (e_anita) was impeached; Tamarind Exports v. Oberoi (2019) supports this.

**Verdict:**

The claim is not established. While the evidence supports the fact that Vikram's ERP account approved the fourteen Coastline invoices (f_approved: 72.8%) and that no goods were delivered against the Coastline invoices (f_no_goods: 90.7%), the plaintiff's strongest argument relies on the weakest fact, f_no_goods, which is at 90.7%. The law does not clearly attach liability to this fact, and the plaintiff's argument relying on it does not meet the standard of at least 50% legal certainty. Therefore, the claim is not established.

**Conclusion:**

This case highlights the importance of establishing the facts of a case with clear and convincing evidence. While the plaintiff presented strong evidence supporting the fact that Coastline Traders was a sham vendor, the defendant's strongest argument relied on a fact that was not supported by clear and convincing evidence. Ultimately, the law does not clearly attach liability to this fact, and the claim is not established.

---

## Automatic checks of the text above

- Ids cited that do not exist in the case: none
- Percentages not present in the findings: none
- States the same verdict as the simulator (not established): yes
