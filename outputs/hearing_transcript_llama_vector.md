# Hearing transcript: NovaTech Client-List Leak


## Opening

**Judge Rao** *(LLM)*: I hereby open this hearing on the matter of the alleged leak of Brightline Pvt Ltd's confidential client list to NovaTech, with the evidence of the alleged leak being the claim made by Brightline Pvt Ltd and the denial by Ravi. The burden of proof rests with the plaintiff, Brightline Pvt Ltd. I will now hear the arguments of both parties.

**Ms. Shah** *(LLM)*: The plaintiff will prove that Ravi had motive to harm the company, as shown in evidence e_arjun and supported by Section 66 of the Information Technology Act, 2000. Additionally, we will demonstrate that Ravi downloaded the list in person from the office, as stated in p1. This will form the basis of our case. `[e_arjun, itact_s66, p1, p3]`

> *Minimax (depth 3, belief scoring) expected exchange: p3 -> d1 -> p1, score +0.055*

> *Evidence minimax (2 lead exhibits each): P:e_cctv -> D:e_vpn -> P:e_guard -> D:e_alibi, score +0.047*

**Mr. Menon** *(LLM)*: Ladies and gentlemen of the court, the defence case is straightforward. The account was used remotely, raising a possibility that someone else may have had access to Ravi's credentials [d1]. As per Section 66C of the Information Technology Act, 2000, the plaintiff must prove its case beyond a reasonable doubt. `[d1, itact_s66c]`

> *Plaintiff plans at start: Establish(f_access): 5 steps, Establish(f_present): unreachable (best 60.2%), Establish(f_leak): unreachable (best 56.7%)*

> *Defendant plans at start: Establish(f_remote): unreachable (best 56.9%)*


## Plaintiff case

**Ms. Shah** *(LLM)*: Meena, can you confirm the time you saw the hooded figure on the CCTV footage and how it relates to the guard's statement about Ravi entering around 23:30? `[e_cctv, e_guard]`

**Meena (night guard)** *(LLM)*: I recall seeing a man in a grey hoodie enter the premises around half eleven, and I believe it was Ravi, although I'm fairly certain. I provided the CCTV footage to the company as evidence. `[e_cctv, e_guard]`

**Ms. Shah**: I tender e_cctv: CCTV entrance 23:35, hooded figure, face unclear. `[e_cctv]`

> *e_cctv admitted. P(f_present) 50.0% -> 71.9%; P(f_remote) 50.0% -> 28.1%*

**Ms. Shah** *(LLM)*: I formally tender this exhibit to the court, which includes the testimony of Meena, the night guard, stating that she believes Ravi entered the premises around 23:30. `[e_guard]`

> *e_guard admitted. P(f_present) 71.9% -> 81.2%; P(f_remote) 28.1% -> 18.8%*

**Mr. Menon** *(LLM)*: Meena, can you explain why you said you think it was Ravi, yet you didn `[bsa_s158, e_guard]`

**Meena (night guard)** *(LLM)*: I never saw the man's face, but I identified him as Ravi due to his height and build, which I thought was similar to the person in the CCTV recording. `[e_guard]`

> *Meena clarified on cross-examination. P(f_present) 81.2% -> 77.7%; P(f_remote) 18.8% -> 22.3%*

> *Re-planning (Plaintiff) after 'Meena clarified on cross-examination': Establish(f_present) was unreachable (best 60.2%), now unreachable (best 55.0%)*

**Ms. Shah**: Meena, on re-examination: what can you tell the court for certain? `[e_guard]`

**Meena (night guard)** *(LLM)*: I was at the front desk about 30 metres from the entrance when a man in a grey hoodie walked in around 23:30. The poor lighting made it difficult for me to see his face, but I mistakenly identified him as Ravi due to his height and build. I handed over the entrance CCTV recording as evidence [e_guard]. `[e_guard]`

> *Re-examination of Meena: clarification only, no new evidence, beliefs unchanged.*

**Ms. Shah** *(LLM)*: Can you please elaborate on the significance of the server access log entry for user ravi at 23:40, specifically what it reveals about the download of the client_list.xlsx file? `[e_logs]`

**Priya (IT admin)** *(LLM)*: I confirm that the file server log and VPN log show that user ravi downloaded client_list.xlsx at 23:40 on 12 March, and I have personally exported and signed the logs to verify their authenticity. `[e_logs, e_vpn]`

**Ms. Shah**: I tender e_logs: Server access log: client_list.xlsx downloaded by user ravi at 23:40. `[e_logs]`

> *e_logs admitted. P(f_access) 50.0% -> 74.5%*

**Ms. Shah** *(LLM)*: Can you describe the content of the email from Ravi's Gmail to NovaTech with the client list attached, and what you understand by Ravi saying he would make the company pay? `[e_arjun, e_arjun_email, e_email]`

**Arjun (colleague, rival for promotion)** *(LLM)*: I recall Ravi stating in the canteen two months ago that he would make the company pay, and I have a screenshot of an email from his Gmail to NovaTech with the client list attached, which supports his claim. `[e_arjun, e_arjun_email, e_email]`

**Ms. Shah** *(LLM)*: I formally tender this exhibit to the court, which states that Arjun, a colleague and rival for promotion, claimed that Ravi said he would make the company pay. `[e_arjun]`

> *e_arjun admitted. P(f_leak) 50.0% -> 56.7%*

**Ms. Shah**: I tender e_email: Unverified screenshot of email from Ravi's Gmail to NovaTech with client_list.xlsx. `[e_email]`

**Mr. Menon**: Objection to e_email: authenticity, electronic-record certificate. See Section 63 (IEA s.65B), Bharatiya Sakshya Adhiniyam, 2023. `[e_email, bsa_s63]`

**Judge Rao**: Objection sustained. e_email is excluded (authenticity, electronic-record certificate) under Section 63 (IEA s.65B), Bharatiya Sakshya Adhiniyam, 2023. The court will not consider it. `[e_email, bsa_s63]`

> *e_email excluded and not counted.*

**Ms. Shah** *(LLM)*: I formally tender this exhibit to the court, which is a copy of the email from Arjun's testimony, marked as e_arjun_email, as evidence of communication between Ravi and NovaTech. `[e_arjun_email]`

**Mr. Menon**: Objection to e_arjun_email: contents of document. See Section 54 (IEA s.59), Bharatiya Sakshya Adhiniyam, 2023. `[e_arjun_email, bsa_s54]`

**Judge Rao**: Objection sustained. e_arjun_email is excluded (contents of document) under Section 54 (IEA s.59), Bharatiya Sakshya Adhiniyam, 2023. The court will not consider it. `[e_arjun_email, bsa_s54]`

> *e_arjun_email excluded and not counted.*

**Mr. Menon**: Arjun, you are described as colleague, rival for promotion. Are you really neutral in this case? `[e_arjun, bsa_s158]`

**Arjun (colleague, rival for promotion)**: That is right (colleague, rival for promotion). But what I told the court is what I remember. `[e_arjun]`

> *Arjun was impeached on cross-examination. P(f_leak) 56.7% -> 53.3%*

> *Re-planning (Plaintiff) after 'Arjun was impeached on cross-examination': Establish(f_leak) was unreachable (best 56.7%), now unreachable (best 53.3%)*

**Ms. Shah**: Arjun, on re-examination: what can you tell the court for certain? `[e_arjun]`

**Arjun (colleague, rival for promotion)**: About 60 days before the leak, after the bonus announcement, Ravi said in the canteen that he would 'make the company pay'. `[e_arjun]`

> *Re-examination of Arjun: clarification only, no new evidence, beliefs unchanged.*

> *Anonymous tipster does not appear; counsel offers the statement without the witness.*

**Ms. Shah**: I tender e_tip: Anonymous tip: Ravi sold the list. `[e_tip]`

**Mr. Menon**: Objection to e_tip: hearsay, competence. See Section 55 (IEA s.60), Bharatiya Sakshya Adhiniyam, 2023. `[e_tip, bsa_s55]`

**Judge Rao** *(LLM)*: The court rules in favour of the objection, as the anonymous tip falls under Section 55 of the Bharatiya Sakshya Adhiniyam, 2023, which excludes hearsay and incompetent evidence. The evidence is hereby excluded from consideration. [e_tip, bsa_s55] `[bsa_s55, e_tip]`

> *e_tip excluded and not counted.*

**Ms. Shah** *(LLM)*: I formally tender Exhibit A, a company attorney memo assessing Ravi's liability, through the Brightline legal department. `[e_memo]`

**Mr. Menon** *(LLM)*: I object to the exhibit on the grounds that it falls under the privilege of professional communications, as stated in Section 132 of the Bharatiya Sakshya Adhiniyam, 2023. `[bsa_s132, e_memo]`

**Judge Rao** *(LLM)*: The objection is sustained as the memo in question falls under the purview of Section 132 of the Bharatiya Sakshya Adhiniyam, 2023, which protects professional communications from disclosure without client consent. `[bsa_s132, e_memo]`

> *e_memo excluded and not counted.*


## Defendant case

**Mr. Menon** *(LLM)*: Priya, can you confirm the duration of Ravi's VPN session from his home IP during the specified time frame? `[e_vpn]`

**Priya (IT admin)** *(LLM)*: I confirm that the file server log and VPN log show that user ravi downloaded client_list.xlsx at 23:40 on 12 March and was connected to the network from his home IP between 23:38 and 23:52, which I have personally exported and verified. `[e_logs, e_vpn]`

**Mr. Menon**: I tender e_vpn: VPN log: ravi session from home IP 23:38-23:52. `[e_vpn]`

> *e_vpn admitted. P(f_present) 77.7% -> 56.1%; P(f_remote) 22.3% -> 43.9%*

**Mr. Menon**: Karan, please tell the court what you know about this: Karan: Ravi was home watching a match all night. `[e_alibi]`

**Karan (Ravi's flatmate)** *(LLM)*: I was at home with Ravi on 12 March, watching a match all night, and he didn't leave our flat at all. `[e_alibi]`

**Mr. Menon** *(LLM)*: I formally tender this exhibit to the court, which states that Ravi was home watching a match all night, as per Karan's testimony. `[e_alibi]`

> *e_alibi admitted. P(f_present) 56.1% -> 46.9%; P(f_remote) 43.9% -> 53.1%*

**Ms. Shah**: Karan, you are described as Ravi's flatmate. Are you really neutral in this case? `[e_alibi, bsa_s158]`

**Karan (Ravi's flatmate)** *(LLM)*: I was watching the cricket match with Ravi at home, and I fell asleep on the sofa around 22:00, so I don't have any information about Ravi's whereabouts between 22:00 and 06:00. `[e_alibi]`

> *Karan was impeached on cross-examination. P(f_present) 46.9% -> 55.0%; P(f_remote) 53.1% -> 45.0%*

> *Re-planning (Defendant) after 'Karan was impeached on cross-examination': Establish(f_remote) was unreachable (best 56.9%), now unreachable (best 48.9%)*

**Mr. Menon**: Karan, on re-examination: what can you tell the court for certain? `[e_alibi]`

**Karan (Ravi's flatmate)**: Karan and Ravi started watching a cricket match at home at about 20:00 on 12 March. `[e_alibi]`

> *Re-examination of Karan: clarification only, no new evidence, beliefs unchanged.*


## Court investigation

**Inspector Iyer**: Timeline check: e_vpn and e_guard place Ravi at home and office 8 minutes apart; e_guard and e_alibi place Ravi at office and home 0 minutes apart. These accounts cannot all be true. `[e_alibi, e_guard, e_vpn]`

**Inspector Iyer**: On f_present (Ravi was physically in the office at 23:40), no further fact-finding step would change the belief, and the legal issue behind p1 should be examined. After it, the belief is 55.0%, so the fact remains unresolved. `[f_present]`

**Inspector Iyer**: On f_leak (Ravi sent the client list to the competitor NovaTech), no further fact-finding step would change the belief, and the legal issue behind p2 should be examined. After it, the belief is 53.3%, so the fact remains unresolved. `[f_leak]`


## Arguments

> *Minimax on the evidence as heard: p3 -> d1 -> p1, score +0.077*

**Ms. Shah**: Ravi had motive to harm the company [p3]. The facts it needs: f_leak 53.3%; the rule is Section 66, Information Technology Act, 2000. `[p3, itact_s66]`

**Mr. Menon**: Account was used remotely; someone else may have had Ravi's credentials [d1]. The facts it needs: f_remote 45.0%; the rule is Section 66C, Information Technology Act, 2000. `[d1, itact_s66c]`

**Ms. Shah**: In answer to d1: Ravi downloaded the list in person from the office [p1]. The weak point is that f_remote stands at only 45.0%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. `[p1, d1, f_remote, e_alibi, prec_northstar_2020]`

**Mr. Menon** *(LLM)*: The counterargument relies on a flawed assumption that the remote account access increases the risk of unauthorized access, but the evidence from e_vpn suggests otherwise. Furthermore, Apex Data Ltd v. Mehra (2019) [prec_apex_2019] supports the notion that the presence of a VPN can mitigate such risks. As such, the answer p1 does not hold, and the weak point lies in the low percentage of f_present at 55.0%. `[e_vpn, prec_apex_2019]`


## Closing

**Ms. Shah**: Our strongest point is e_logs. The other side relies on e_vpn, but it does not carry the case. p1 rests on facts at 41.0%; p3 rests on facts at 53.3%. `[e_logs, e_vpn, p1, p3]`

**Mr. Menon**: Our strongest point is e_vpn. The other side relies on e_cctv, but it does not carry the case. d1 rests on facts at 45.0%. `[e_vpn, e_cctv, d1]`

> *Argument p2 has no admissible evidence left and is withdrawn from consideration.*


## Judgment

**Judge Rao**: Findings: Ravi's account downloaded client_list.xlsx at 23:40 on 12 March [f_access]: 74.5%; Ravi was physically in the office at 23:40 [f_present]: 55.0%; Ravi's account was used from outside the office (home IP via VPN) [f_remote]: 45.0%; Ravi sent the client list to the competitor NovaTech [f_leak]: 53.3%. Excluded and not considered: e_email, e_arjun_email, e_tip, e_memo. Plaintiff's strongest argument is p3 (Ravi had motive to harm the company; facts 53.3%, law 64.4%). Its major weakness: f_leak stands at only 53.3%, and the testimony behind it (e_arjun) was impeached; Orion Ltd v. Kapoor (2016) supports this. Defence's strongest argument is d1 (Account was used remotely; someone else may have had Ravi's credentials; facts 45.0%, law 57.5%). Its major weakness: f_remote stands at only 45.0%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. Unresolved: f_present, f_remote, f_leak. Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; no plaintiff argument has every fact it needs at or above 70%. `[f_access, f_present, f_remote, f_leak, e_email, e_arjun_email, e_tip, e_memo, p3, e_arjun, prec_orion_2016, d1, e_alibi, prec_northstar_2020]`
