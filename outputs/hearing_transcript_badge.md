# Hearing transcript: NovaTech Client-List Leak (with undiscovered badge log)


## Opening

**Judge Rao**: This court will hear NovaTech Client-List Leak (with undiscovered badge log). Brightline Pvt Ltd says its employee Ravi leaked its confidential client list to the competitor NovaTech on the night of 12 March, around 23:40. Ravi denies it and says he was at home. Neither side has looked at the building's badge-access system. The burden of proof is on the plaintiff.

**Ms. Shah**: The plaintiff will prove this: Ravi downloaded the list in person from the office [p1], relying on e_logs, e_cctv, e_guard and Section 43, Information Technology Act, 2000. We will also show this: Ravi had motive to harm the company [p3]. `[p1, p3, itact_s43]`

> *Minimax (depth 3, belief scoring) expected exchange: p1 -> d1 -> p3, score +0.156*

> *Evidence minimax (2 lead exhibits each): P:e_logs -> D:e_vpn -> P:e_cctv -> D:e_alibi, score +0.048*

**Mr. Menon**: The defence case is this: Account was used remotely; someone else may have had Ravi's credentials [d1]. The plaintiff must prove its case; see Section 66C, Information Technology Act, 2000. `[d1, itact_s66c]`

> *Plaintiff plans at start: Establish(f_access): 5 steps, Establish(f_present): unreachable (best 60.2%), Establish(f_leak): unreachable (best 66.5%)*

> *Defendant plans at start: Establish(f_remote): unreachable (best 56.9%)*


## Plaintiff case

**Ms. Shah**: Priya, please tell the court what you know about this: Server access log: client_list.xlsx downloaded by user ravi at 23:40. `[e_logs]`

**Priya (IT admin)**: At 23:40 on 12 March the file server log shows client_list.xlsx downloaded by user ravi. The VPN log shows ravi connected from his home IP between 23:38 and 23:52. I exported both logs myself and signed the certificate. `[e_logs, e_vpn]`

**Ms. Shah**: I tender e_logs: Server access log: client_list.xlsx downloaded by user ravi at 23:40. `[e_logs]`

> *e_logs admitted. P(f_access) 50.0% -> 74.5%; P(f_leak) 47.2% -> 60.5%*

**Ms. Shah**: Meena, please tell the court what you know about this: CCTV entrance 23:35, hooded figure, face unclear; Guard: I think it was Ravi entering around 23:30. `[e_cctv, e_guard]`

**Meena (night guard)**: Around half eleven a man in a grey hoodie walked in through the main entrance. I think it was Ravi, I'm fairly sure. I gave the CCTV recording to the company. `[e_cctv, e_guard]`

**Ms. Shah**: I tender e_cctv: CCTV entrance 23:35, hooded figure, face unclear. `[e_cctv]`

> *e_cctv admitted. P(f_present) 50.0% -> 71.9%; P(f_remote) 50.0% -> 28.1%; P(f_leak) 60.5% -> 63.6%*

**Ms. Shah**: I tender e_guard: Guard: I think it was Ravi entering around 23:30. `[e_guard]`

> *e_guard admitted. P(f_present) 71.9% -> 81.2%; P(f_remote) 28.1% -> 18.8%; P(f_leak) 63.6% -> 65.0%*

**Mr. Menon**: Meena, you said you think it was Ravi. Did you actually see his face? `[e_guard, bsa_s158]`

**Meena (night guard)**: To be honest I never saw his face. I said Ravi because of his height and build. `[e_guard]`

> *Meena clarified on cross-examination. P(f_present) 81.2% -> 77.7%; P(f_remote) 18.8% -> 22.3%; P(f_leak) 65.0% -> 64.5%*

> *Re-planning (Plaintiff) after 'Meena clarified on cross-examination': Establish(f_present) was unreachable (best 60.2%), now unreachable (best 55.0%)*

> *Re-planning (Plaintiff) after 'Meena clarified on cross-examination': Establish(f_leak) was unreachable (best 66.5%), now unreachable (best 65.8%)*

**Ms. Shah**: Meena, on re-examination: what can you tell the court for certain? `[e_guard]`

**Meena (night guard)**: Around 23:30 a man in a grey hoodie walked in. `[e_guard]`

> *Re-examination of Meena: clarification only, no new evidence, beliefs unchanged.*

**Ms. Shah**: Arjun, please tell the court what you know about this: Arjun: Ravi said he would make the company pay; Unverified screenshot of email from Ravi's Gmail to NovaTech with client_list.xlsx; Arjun: I saw an email from Ravi's Gmail to NovaTech with the client list attached. `[e_arjun, e_email, e_arjun_email]`

**Arjun (colleague, rival for promotion)**: Two months ago Ravi told me in the canteen that he would make the company pay. Later I got a screenshot of an email from Ravi's Gmail to NovaTech with the client list attached. `[e_arjun, e_email, e_arjun_email]`

**Ms. Shah**: I tender e_arjun: Arjun: Ravi said he would make the company pay. `[e_arjun]`

> *e_arjun admitted. P(f_leak) 64.5% -> 68.8%*

**Ms. Shah**: I tender e_email: Unverified screenshot of email from Ravi's Gmail to NovaTech with client_list.xlsx. `[e_email]`

**Mr. Menon**: Objection to e_email: authenticity, electronic-record certificate. See Section 63 (IEA s.65B), Bharatiya Sakshya Adhiniyam, 2023. `[e_email, bsa_s63]`

**Judge Rao**: Objection sustained. e_email is excluded (authenticity, electronic-record certificate) under Section 63 (IEA s.65B), Bharatiya Sakshya Adhiniyam, 2023. The court will not consider it. `[e_email, bsa_s63]`

> *e_email excluded and not counted.*

**Ms. Shah**: I tender e_arjun_email: Arjun: I saw an email from Ravi's Gmail to NovaTech with the client list attached. `[e_arjun_email]`

**Mr. Menon**: Objection to e_arjun_email: contents of document. See Section 54 (IEA s.59), Bharatiya Sakshya Adhiniyam, 2023. `[e_arjun_email, bsa_s54]`

**Judge Rao**: Objection sustained. e_arjun_email is excluded (contents of document) under Section 54 (IEA s.59), Bharatiya Sakshya Adhiniyam, 2023. The court will not consider it. `[e_arjun_email, bsa_s54]`

> *e_arjun_email excluded and not counted.*

**Mr. Menon**: Arjun, you are described as colleague, rival for promotion. Are you really neutral in this case? `[e_arjun, bsa_s158]`

**Arjun (colleague, rival for promotion)**: That is right (colleague, rival for promotion). But what I told the court is what I remember. `[e_arjun]`

> *Arjun was impeached on cross-examination. P(f_leak) 68.8% -> 66.7%*

> *Re-planning (Plaintiff) after 'Arjun was impeached on cross-examination': Establish(f_leak) was unreachable (best 65.8%), now unreachable (best 63.5%)*

**Ms. Shah**: Arjun, on re-examination: what can you tell the court for certain? `[e_arjun]`

**Arjun (colleague, rival for promotion)**: About 60 days before the leak, after the bonus announcement, Ravi said in the canteen that he would 'make the company pay'. `[e_arjun]`

> *Re-examination of Arjun: clarification only, no new evidence, beliefs unchanged.*

> *Anonymous tipster does not appear; counsel offers the statement without the witness.*

**Ms. Shah**: I tender e_tip: Anonymous tip: Ravi sold the list. `[e_tip]`

**Mr. Menon**: Objection to e_tip: hearsay, competence. See Section 55 (IEA s.60), Bharatiya Sakshya Adhiniyam, 2023. `[e_tip, bsa_s55]`

**Judge Rao**: Objection sustained. e_tip is excluded (hearsay, competence) under Section 55 (IEA s.60), Bharatiya Sakshya Adhiniyam, 2023. The court will not consider it. `[e_tip, bsa_s55]`

> *e_tip excluded and not counted.*

**Ms. Shah**: I tender e_memo: Company attorney memo assessing Ravi's liability. `[e_memo]`

**Mr. Menon**: Objection to e_memo: privilege. See Section 132 (IEA s.126), Bharatiya Sakshya Adhiniyam, 2023. `[e_memo, bsa_s132]`

**Judge Rao**: Objection sustained. e_memo is excluded (privilege) under Section 132 (IEA s.126), Bharatiya Sakshya Adhiniyam, 2023. The court will not consider it. `[e_memo, bsa_s132]`

> *e_memo excluded and not counted.*


## Defendant case

**Mr. Menon**: Priya, please tell the court what you know about this: VPN log: ravi session from home IP 23:38-23:52. `[e_vpn]`

**Priya (IT admin)**: At 23:40 on 12 March the file server log shows client_list.xlsx downloaded by user ravi. The VPN log shows ravi connected from his home IP between 23:38 and 23:52. I exported both logs myself and signed the certificate. `[e_logs, e_vpn]`

**Mr. Menon**: I tender e_vpn: VPN log: ravi session from home IP 23:38-23:52. `[e_vpn]`

> *e_vpn admitted. P(f_present) 77.7% -> 56.1%; P(f_remote) 22.3% -> 43.9%; P(f_leak) 66.7% -> 63.7%*

**Mr. Menon**: Karan, please tell the court what you know about this: Karan: Ravi was home watching a match all night. `[e_alibi]`

**Karan (Ravi's flatmate)**: Ravi was at home with me watching the match all night on 12 March. He never went out. `[e_alibi]`

**Mr. Menon**: I tender e_alibi: Karan: Ravi was home watching a match all night. `[e_alibi]`

> *e_alibi admitted. P(f_present) 56.1% -> 46.9%; P(f_remote) 43.9% -> 53.1%; P(f_leak) 63.7% -> 62.4%*

**Ms. Shah**: Karan, you are described as Ravi's flatmate. Are you really neutral in this case? `[e_alibi, bsa_s158]`

**Karan (Ravi's flatmate)**: I fell asleep on the sofa around ten, so I can't actually say where Ravi was at 23:40. `[e_alibi]`

> *Karan was impeached on cross-examination. P(f_present) 46.9% -> 55.0%; P(f_remote) 53.1% -> 45.0%; P(f_leak) 62.4% -> 63.5%*

> *Re-planning (Defendant) after 'Karan was impeached on cross-examination': Establish(f_remote) was unreachable (best 56.9%), now unreachable (best 48.9%)*

**Mr. Menon**: Karan, on re-examination: what can you tell the court for certain? `[e_alibi]`

**Karan (Ravi's flatmate)**: Karan and Ravi started watching a cricket match at home at about 20:00 on 12 March. `[e_alibi]`

> *Re-examination of Karan: clarification only, no new evidence, beliefs unchanged.*


## Court investigation

**Inspector Iyer**: Timeline check: e_vpn and e_guard place Ravi at home and office 8 minutes apart; e_guard and e_alibi place Ravi at office and home 0 minutes apart. These accounts cannot all be true. `[e_alibi, e_guard, e_vpn]`

**Inspector Iyer**: On f_present (Ravi was physically in the office at 23:40), the learned next steps are Inspect_e_badge, and the legal issue behind p1 should be examined. After it, the belief is 77.5%, so the fact is resolved. I ask for an adjournment to obtain e_badge. `[f_present]`

**Inspector Iyer**: On f_leak (Ravi sent the client list to the competitor NovaTech), no further fact-finding step would change the belief, and the legal issue behind p3 should be examined. After it, the belief is 63.5%, so the fact remains unresolved. `[f_leak]`


## Arguments

> *Minimax on the evidence as heard: p1 -> d1 -> p3, score +0.188*

**Ms. Shah**: Ravi downloaded the list in person from the office [p1]. The facts it needs: f_access 74.5%, f_present 55.0%; the rule is Section 43, Information Technology Act, 2000. `[p1, itact_s43]`

**Mr. Menon**: In answer to p1: Account was used remotely; someone else may have had Ravi's credentials [d1]. The weak point is that f_present stands at only 55.0%, because e_vpn points the other way; Apex Data Ltd v. Mehra (2019) supports this. `[d1, p1, f_present, e_vpn, prec_apex_2019]`

**Ms. Shah**: Ravi had motive to harm the company [p3]. The facts it needs: f_leak 63.5%; the rule is Section 66, Information Technology Act, 2000. `[p3, itact_s66]`

**Ms. Shah**: In rebuttal on p1: the answer d1 does not hold. The weak point is that f_remote stands at only 45.0%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. `[p1, d1, f_remote, e_alibi, prec_northstar_2020]`


## Closing

**Ms. Shah**: Our strongest point is e_logs. The other side relies on e_vpn, but it does not carry the case. p1 rests on facts at 41.0%; p3 rests on facts at 63.5%. `[e_logs, e_vpn, p1, p3]`

**Mr. Menon**: Our strongest point is e_vpn. The other side relies on e_cctv, but it does not carry the case. d1 rests on facts at 45.0%. `[e_vpn, e_cctv, d1]`

> *Argument p2 has no admissible evidence left and is withdrawn from consideration.*


## Judgment

**Judge Rao**: Findings: Ravi's account downloaded client_list.xlsx at 23:40 on 12 March [f_access]: 74.5%; Ravi was physically in the office at 23:40 [f_present]: 55.0%; Ravi's account was used from outside the office (home IP via VPN) [f_remote]: 45.0%; Ravi sent the client list to the competitor NovaTech [f_leak]: 63.5%. Excluded and not considered: e_email, e_arjun_email, e_tip, e_memo. Plaintiff's strongest argument is p3 (Ravi had motive to harm the company; facts 63.5%, law 68.3%). Its major weakness: f_leak stands at only 63.5%, and the testimony behind it (e_arjun) was impeached; Orion Ltd v. Kapoor (2016) supports this. Defence's strongest argument is d1 (Account was used remotely; someone else may have had Ravi's credentials; facts 45.0%, law 58.5%). Its major weakness: f_remote stands at only 45.0%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. Unresolved: f_present, f_remote, f_leak. Final claim [f_leak] (Ravi sent the client list to the competitor NovaTech): 63.5%, from its own evidence 53.3%, adjusted by the facts it depends on (f_access 74.5%, f_present 55.0%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_leak is below 70%. `[f_access, f_present, f_remote, f_leak, e_email, e_arjun_email, e_tip, e_memo, p3, e_arjun, prec_orion_2016, d1, e_alibi, prec_northstar_2020]`


## Adjourned hearing

**Judge Rao**: The hearing was adjourned so the court investigator could obtain e_badge. The court now resumes with that evidence. `[e_badge]`

**Inspector Iyer**: I produce e_badge: Building access log: Ravi's staff badge swiped at the main entrance at 23:33, obtained from Building security office. `[e_badge]`

> *e_badge admitted. P(f_present) 55.0% -> 77.5%; P(f_remote) 45.0% -> 22.5%; P(f_leak) 63.5% -> 66.7%*

> *Re-planning (Plaintiff) after 'new evidence e_badge admitted after adjournment': plans unchanged*

> *Re-planning (Defendant) after 'new evidence e_badge admitted after adjournment': plans unchanged*


## Arguments

> *Minimax on the evidence as heard: p1 -> d1 -> p3, score +0.588*

**Ms. Shah**: Ravi downloaded the list in person from the office [p1]. The facts it needs: f_access 74.5%, f_present 77.5%; the rule is Section 43, Information Technology Act, 2000. `[p1, itact_s43]`

**Mr. Menon**: In answer to p1: Account was used remotely; someone else may have had Ravi's credentials [d1]. The weak point is that f_access stands at only 74.5%; Apex Data Ltd v. Mehra (2019) supports this. `[d1, p1, f_access, prec_apex_2019]`

**Ms. Shah**: Ravi had motive to harm the company [p3]. The facts it needs: f_leak 66.7%; the rule is Section 66, Information Technology Act, 2000. `[p3, itact_s66]`

**Ms. Shah**: In rebuttal on p1: the answer d1 does not hold. The weak point is that f_remote stands at only 22.5%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. `[p1, d1, f_remote, e_alibi, prec_northstar_2020]`

**Ms. Shah**: In rebuttal on p1: the answer d1 does not hold. The weak point is that f_remote stands at only 22.5%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. `[p1, d1, f_remote, e_alibi, prec_northstar_2020]`


## Closing

**Ms. Shah**: Our strongest point is e_logs. The other side relies on e_vpn, but it does not carry the case. p1 rests on facts at 57.7%; p3 rests on facts at 66.7%. `[e_logs, e_vpn, p1, p3]`

**Mr. Menon**: Our strongest point is e_vpn. The other side relies on e_badge, but it does not carry the case. d1 rests on facts at 22.5%. `[e_vpn, e_badge, d1]`

> *Argument p2 has no admissible evidence left and is withdrawn from consideration.*


## Judgment

**Judge Rao**: Findings: Ravi's account downloaded client_list.xlsx at 23:40 on 12 March [f_access]: 74.5%; Ravi was physically in the office at 23:40 [f_present]: 77.5%; Ravi's account was used from outside the office (home IP via VPN) [f_remote]: 22.5%; Ravi sent the client list to the competitor NovaTech [f_leak]: 66.7%. Excluded and not considered: e_email, e_arjun_email, e_tip, e_memo. Plaintiff's strongest argument is p3 (Ravi had motive to harm the company; facts 66.7%, law 68.3%). Its major weakness: f_leak stands at only 66.7%, and the testimony behind it (e_arjun) was impeached; Orion Ltd v. Kapoor (2016) supports this. Defence's strongest argument is d1 (Account was used remotely; someone else may have had Ravi's credentials; facts 22.5%, law 58.5%). Its major weakness: f_remote stands at only 22.5%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. Unresolved: f_leak. Final claim [f_leak] (Ravi sent the client list to the competitor NovaTech): 66.7%, from its own evidence 53.3%, adjusted by the facts it depends on (f_access 74.5%, f_present 77.5%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_leak is below 70%. `[f_access, f_present, f_remote, f_leak, e_email, e_arjun_email, e_tip, e_memo, p3, e_arjun, prec_orion_2016, d1, e_alibi, prec_northstar_2020]`
