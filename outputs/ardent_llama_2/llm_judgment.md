# Judgment written by Ollama (llama3.2)

*This text was written by the model from the computed findings and is reproduced unchanged. The simulator's own decision is in pipeline_report.md; the checks below compare the two.*

---

**Ardent Foods Fake-Vendor Fraud**

**Before the Honorable Judge Rao**

**Case No. 2023-01-001**

**Plaintiff:** Ardent Foods Pvt Ltd
**Defendant:** Vikram Shetty

**Background:**
Ardent Foods Pvt Ltd alleges that its former CFO, Vikram Shetty, approved fourteen invoices worth Rs 1.2 crore from Coastline Traders between 3 and 28 March, that Coastline is a front run by his brother-in-law, and that no goods were ever delivered. Vikram claims that his deputy, Anita, approved the invoices under delegated access while he was travelling, and that Coastline did deliver to the Pune depot.

**Facts Admitted:**

*   Vikram's ERP account approved the fourteen Coastline invoices (f_approved: 72.8%)
*   Vikram personally made the approvals (f_personal: 62.1%)
*   His deputy Anita made the approvals using delegated access (f_delegate: 37.9%)
*   Coastline Traders is a front controlled for Vikram's benefit (f_shell: 88.3%)
*   No goods were delivered against the Coastline invoices (f_no_goods: 90.7%)
*   Coastline delivered goods to the Pune depot (f_delivered: 9.3%)
*   Vikram knowingly diverted company money to Coastline Traders (f_diverted: 80.5%)

**Facts Excluded:**

*   Uncertified screenshot of a WhatsApp chat in which Vikram tells Rohan to send the usual seventy percent (e_whatsapp: its authenticity was not established)
*   Credit bureau report showing Vikram had large overdue personal loans, pulled without his consent (e_credit: it was obtained without following lawful procedure)
*   Company counsel's legal memo assessing Vikram's liability (e_counsel_memo: it is a privileged communication between lawyer and client)
*   Anonymous whistleblower email: the CFO is siphoning money (e_whistle: it is hearsay: it repeats what someone else said; its source cannot give evidence in court)
*   Unsigned delivery challans for the Pune depot prepared by Coastline (e_challans: its authenticity was not established)

**Strongest Arguments:**

*   Plaintiff: Argument p2 (Coastline was a sham vendor that delivered nothing) with a total of 0.27853740183602416 and a weakness that even its weakest fact, f_no_goods, is at 90.7%, although e_rohan points the other way; Saffron Retail v. Kaur (2021) supports this.
*   Defendant: Argument d1 (His deputy approved the invoices under delegated access while he was abroad) with a total of 0.3265017246415828 and a weakness that f_delegate stands at only 37.9%, and the testimony behind it (e_anita) was impeached; Tamarind Exports v. Oberoi (2019) supports this.

**Verdict:**
The claim is not established.

**Decision Reason:**
The law does not clearly attach liability to the plaintiff's argument relying on f_diverted, which is proven on the facts (80.5%), but not with legal certainty of at least 50% (best 49.9%).

---

## Automatic checks of the text above

- All checks passed: ids, percentages, verdict, case and party names, no placeholders, exclusion reasons, standard of proof.

Attempts: 1 (1: 0 problem(s)). The attempt with the fewest problems is shown.
