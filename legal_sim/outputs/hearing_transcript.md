# Hearing transcript: NovaTech Client-List Leak


## Opening

**Judge Rao** *(LLM)*: This court will hear the case of NovaTech Client-List Leak. Brightline Pvt Ltd alleges that its employee Ravi leaked a confidential client list to NovaTech on 12 March at approximately 23:40, though Ravi denies this and claims he was at home. The burden of proof lies with the plaintiff.

**Ms. Shah** *(LLM)*: The plaintiff will demonstrate that Ravi had a motive to harm the company [p3], based on e_arjun and Section 66, Information Technology Act, 2000 [itact_s66]. We will also establish that Ravi downloaded the list in person from the office [p1]. `[p3, e_arjun, itact_s66, p1]`

> *Minimax (depth 3, belief scoring) expected exchange: p3 -> d1 -> p1, score +0.111*

> *Evidence minimax (2 lead exhibits each): P:e_cctv -> D:e_vpn -> P:e_guard -> D:e_alibi, score +0.031*

**Mr. Menon** *(LLM)*: The defense contends that the account was accessed remotely and that another individual may have possessed Ravi's credentials [d1]. The plaintiff bears the burden of proof under Section 66C of the Information Technology Act, 2000 [itact_s66c]. `[d1, itact_s66c]`

> *Plaintiff plans at start: Establish(f_access): 5 steps, Establish(f_present): unreachable (best 60.2%), Establish(f_leak): unreachable (best 66.5%)*

> *Defendant plans at start: Establish(f_remote): unreachable (best 56.9%)*


## Plaintiff case

**Ms. Shah** *(LLM)*: Meena, please describe what you observed regarding the CCTV entrance at 23:35 involving a hooded figure with an unclear face [e_cctv]. Additionally, please state your observation regarding the belief that Ravi entered around 23:30 [e_guard]. `[e_cctv, e_guard]`

**Meena (night guard)** *(LLM)*: A man wearing a grey hoodie entered through the main entrance at around half eleven. I am fairly sure that it was Ravi. I provided the company with the CCTV recording. `[e_guard]`

**Ms. Shah** *(LLM)*: I formally tender exhibit e_cctv, which shows a hooded figure at the entrance at 23:35 with an unclear face. This evidence is being submitted through the night guard, Meena. `[e_cctv]`

> *e_cctv admitted. P(f_present) 50.0% -> 71.9%; P(f_remote) 50.0% -> 28.1%; P(f_leak) 47.2% -> 50.2%*

**Ms. Shah** *(LLM)*: I formally tender exhibit e_guard, which contains the statement by the night guard, Meena, regarding Ravi entering around 23:30. [e_guard] `[e_guard]`

> *e_guard admitted. P(f_present) 71.9% -> 81.2%; P(f_remote) 28.1% -> 18.8%; P(f_leak) 50.2% -> 51.5%*

**Mr. Menon** *(LLM)*: Ms. Meena, how much of what you described did you actually see or check yourself? [e_guard] `[e_guard]`

**Meena (night guard)** *(LLM)*: To be honest, I never saw his face. I identified him as Ravi because of his height and build. `[e_guard]`

> *Meena clarified on cross-examination. P(f_present) 81.2% -> 77.7%; P(f_remote) 18.8% -> 22.3%; P(f_leak) 51.5% -> 51.0%*

> *Re-planning (Plaintiff) after 'Meena clarified on cross-examination': Establish(f_present) was unreachable (best 60.2%), now unreachable (best 55.0%)*

> *Re-planning (Plaintiff) after 'Meena clarified on cross-examination': Establish(f_leak) was unreachable (best 66.5%), now unreachable (best 65.8%)*

**Ms. Shah** *(LLM)*: Meena, I ask you to tell the court what you can state with certainty [e_guard]. `[e_guard]`

**Meena (night guard)** *(LLM)*: At approximately 23:30, a man wearing a grey hoodie entered the premises [e_guard]. `[e_guard]`

> *Re-examination of Meena: clarification only, no new evidence, beliefs unchanged.*

**Ms. Shah** *(LLM)*: Priya, please describe to the court what you know regarding the server access log showing that user ravi downloaded client_list.xlsx at 23:40. [e_logs] `[e_logs]`

**Priya (IT admin)** *(LLM)*: The file server log indicates that user ravi downloaded client_list.xlsx at 23:40 on 12 March [e_logs]. I personally exported both the file server and VPN logs, which show ravi connected from his home IP between 23:38 and 23:52 [e_logs, e_vpn]. I also signed the certificate for these logs. `[e_logs, e_vpn]`

**Ms. Shah** *(LLM)*: I formally tender e_logs, which is the server access log showing client_list.xlsx was downloaded by user ravi at 23:40. This evidence is submitted through Priya, the IT admin. `[e_logs]`

> *e_logs admitted. P(f_access) 50.0% -> 74.5%; P(f_leak) 51.0% -> 64.5%*

**Ms. Shah** *(LLM)*: Mr. Arjun, please describe what you know regarding Ravi's statement about making the company pay [e_arjun]. Furthermore, can you explain the email you saw from Ravi's Gmail to NovaTech which included the client list attached [e_arjun_email, e_email]? `[e_arjun, e_arjun_email, e_email]`

**Arjun (colleague, rival for promotion)** *(LLM)*: Ravi told me in the canteen two months ago that he would make the company pay [e_arjun]. I later received a screenshot of an email from Ravi's Gmail to NovaTech that included the client list [e_arjun_email, e_email]. `[e_arjun, e_arjun_email, e_email]`

**Ms. Shah** *(LLM)*: I formally tender exhibit e_arjun to the court. This evidence contains a statement from Arjun, a colleague and rival for promotion, who stated that Ravi said he would make the company pay [e_arjun]. `[e_arjun]`

> *e_arjun admitted. P(f_leak) 64.5% -> 68.8%*

**Ms. Shah** *(LLM)*: I formally tender e_email, which is an unverified screenshot of an email from Ravi's Gmail to NovaTech containing client_list.xlsx. [e_email] `[e_email]`

**Mr. Menon** *(LLM)*: I object to the admissibility of e_email on the grounds of authenticity and the lack of an electronic-record certificate. This uncertified screenshot fails to satisfy the requirements of Section 63 (IEA s.65B), Bharatiya Sakshya Adhiniyam, 2023. `[e_email, bsa_s63]`

**Judge Rao** *(LLM)*: The objection is sustained. I am excluding e_email because it lacks the required authenticity and electronic-record certificate under Section 63 (IEA s.65B), Bharatiya Sakshya Adhiniyam, 2023. The court will not consider this evidence. `[bsa_s63, e_email]`

> *e_email excluded and not counted.*

**Ms. Shah** *(LLM)*: I formally tender exhibit e_arjun_email to the court. This evidence contains a statement from Arjun, a colleague and rival for promotion, who saw an email from Ravi's Gmail to NovaTech with the client list attached [e_arjun_email]. `[e_arjun_email]`

**Mr. Menon**: Objection to e_arjun_email: contents of document. See Section 54 (IEA s.59), Bharatiya Sakshya Adhiniyam, 2023. `[e_arjun_email, bsa_s54]`
<sub>Model rewordings rejected: adds a negation not in the draft - the grounded draft was used</sub>

**Judge Rao** *(LLM)*: I sustain the objection. The testimony in e_arjun_email is excluded because it describes the contents of a document, which is prohibited under Section 54 (IEA s.59) of the Bharatiya Sakshya Adhiniyam, 2023 [bsa_s54]. The court will not consider this evidence. `[e_arjun_email, bsa_s54]`

> *e_arjun_email excluded and not counted.*

**Mr. Menon** *(LLM)*: Mr. Arjun, you are described as a colleague and a rival for promotion [e_arjun]. Given this rivalry, can you truly be considered neutral in this case? `[e_arjun, bsa_s158]`

**Arjun (colleague, rival for promotion)** *(LLM)*: That is correct, I am a colleague and a rival for promotion. However, I am only providing the court with what I remember [e_arjun]. `[e_arjun]`

> *Arjun was impeached on cross-examination. P(f_leak) 68.8% -> 66.7%*

> *Re-planning (Plaintiff) after 'Arjun was impeached on cross-examination': Establish(f_leak) was unreachable (best 65.8%), now unreachable (best 63.5%)*

**Ms. Shah** *(LLM)*: Arjun, what can you tell the court for certain? [e_arjun] `[e_arjun]`

**Arjun (colleague, rival for promotion)** *(LLM)*: Approximately 60 days before the leak, following the announcement of the bonus, Ravi stated in the canteen that he would 'make the company pay' [e_arjun]. `[e_arjun]`

> *Re-examination of Arjun: clarification only, no new evidence, beliefs unchanged.*

> *Anonymous tipster does not appear; counsel offers the statement without the witness.*

**Ms. Shah** *(LLM)*: I formally tender the evidence regarding the anonymous tip that Ravi sold the list [e_tip]. `[e_tip]`

**Mr. Menon** *(LLM)*: I object to exhibit e_tip on the grounds of hearsay and competence. This evidence is inadmissible under Section 55 (IEA s.60), Bharatiya Sakshya Adhiniyam, 2023 [bsa_s55]. `[e_tip, bsa_s55]`

**Judge Rao** *(LLM)*: I sustain the objection. The evidence in e_tip is excluded because it constitutes hearsay and lacks competence under Section 55 (IEA s.60), Bharatiya Sakshya Adhiniyam, 2023. This court will not consider the tip. `[e_tip, bsa_s55]`

> *e_tip excluded and not counted.*

**Ms. Shah** *(LLM)*: I formally tender e_memo, which is the company attorney memo assessing Ravi's liability. This document is submitted through the Brightline legal department. `[e_memo]`

**Mr. Menon** *(LLM)*: I object to the admission of e_memo on the grounds of privilege. This is supported by Section 132 (IEA s.126) of the Bharatiya Sakshya Adhiniyam, 2023. `[e_memo, bsa_s132]`

**Judge Rao** *(LLM)*: The objection is sustained. The court excludes e_memo because it is privileged under Section 132 (IEA s.126), Bharatiya Sakshya Adhiniyam, 2023 [bsa_s132]. This document will not be considered by the court [e_memo]. `[bsa_s132, e_memo]`

> *e_memo excluded and not counted.*


## Defendant case

**Mr. Menon** *(LLM)*: Priya, please describe what you know regarding the VPN log showing Ravi's session from a home IP between 23:38 and 23:52. [e_vpn] `[e_vpn]`

**Priya (IT admin)**: At 23:40 on 12 March the file server log shows client_list.xlsx downloaded by user ravi. The VPN log shows ravi connected from his home IP between 23:38 and 23:52. I exported both logs myself and signed the certificate. `[e_logs, e_vpn]`
<sub>Model rewordings rejected: drifted from the draft (kept 47% of its key words) - the grounded draft was used</sub>

**Mr. Menon** *(LLM)*: I formally tender the VPN log showing Ravi's session from his home IP from 23:38-23:52 [e_vpn]. `[e_vpn]`

> *e_vpn admitted. P(f_present) 77.7% -> 56.1%; P(f_remote) 22.3% -> 43.9%; P(f_leak) 66.7% -> 63.7%*

**Mr. Menon** *(LLM)*: Karan, please describe to the court what you know regarding Ravi's whereabouts during that time. Specifically, can you confirm that Ravi was at home watching a match all night [e_alibi]? `[e_alibi]`

**Karan (Ravi's flatmate)** *(LLM)*: Ravi stayed at home with me to watch the match all night on 12 March. He did not go out at any time. `[e_alibi]`

**Mr. Menon** *(LLM)*: I formally tender the evidence provided by Karan, who states that Ravi was home watching a match all night [e_alibi]. `[e_alibi]`

> *e_alibi admitted. P(f_present) 56.1% -> 46.9%; P(f_remote) 43.9% -> 53.1%; P(f_leak) 63.7% -> 62.4%*

**Ms. Shah** *(LLM)*: Karan, you are described as Ravi's flatmate [e_alibi]. Given this relationship, are you truly neutral in this case? `[e_alibi]`

**Karan (Ravi's flatmate)**: I fell asleep on the sofa around ten, so I can't actually say where Ravi was at 23:40. `[e_alibi]`
<sub>Model rewordings rejected: adds a negation not in the draft - the grounded draft was used</sub>

> *Karan was impeached on cross-examination. P(f_present) 46.9% -> 55.0%; P(f_remote) 53.1% -> 45.0%; P(f_leak) 62.4% -> 63.5%*

> *Re-planning (Defendant) after 'Karan was impeached on cross-examination': Establish(f_remote) was unreachable (best 56.9%), now unreachable (best 48.9%)*

**Mr. Menon** *(LLM)*: Karan, I ask you to tell the court what you can state with certainty [e_alibi]. `[e_alibi]`

**Karan (Ravi's flatmate)** *(LLM)*: Ravi and I began watching a cricket match at home at approximately 20:00 on 12 March. [e_alibi] `[e_alibi]`

> *Re-examination of Karan: clarification only, no new evidence, beliefs unchanged.*


## Court investigation

**Inspector Iyer** *(LLM)*: I have identified timeline conflicts regarding Ravi's movements. Records e_vpn and e_guard show him at home and office 8 minutes apart [e_vpn, e_guard], while e_guard and e_alibi place him at office and home 0 minutes apart [e_guard, e_alibi]. These accounts cannot all be true. `[e_vpn, e_guard, e_alibi]`

**Inspector Iyer** *(LLM)*: Based on f_present, no additional fact-finding steps would alter the current belief. The legal issue regarding p1 must be examined, after which the belief stands at 55.0% and the fact remains unresolved. `[f_present, p1]`

**Inspector Iyer** *(LLM)*: No further fact-finding steps would change the belief regarding f_leak, where Ravi sent the client list to the competitor NovaTech [f_leak]. The legal issue behind p2 should be examined [p2]. After this, the belief is 63.5%, and the fact remains unresolved. `[f_leak, p2]`


## Arguments

> *Minimax on the evidence as heard: p3 -> d1 -> p1, score +0.142*

**Ms. Shah** *(LLM)*: Ravi possessed a motive to harm the company [p3]. This is supported by the fact of a 63.5% leak [f_leak] under the rule of Section 66, Information Technology Act, 2000 [itact_s66]. `[p3, f_leak, itact_s66]`

**Mr. Menon** *(LLM)*: The account was accessed remotely, suggesting that a third party may have obtained Ravi's credentials [d1]. This is supported by the fact that remote usage occurred at 45.0% [f_remote]. The applicable legal framework is Section 66C of the Information Technology Act, 2000 [itact_s66c]. `[d1, f_remote, itact_s66c]`

**Ms. Shah** *(LLM)*: In response to d1, Ravi downloaded the list in person from the office [p1]. The weakness is that f_remote is only 45.0% and the testimony in e_alibi was impeached. This is supported by Northstar Pvt Ltd v. Bhatia (2020) [prec_northstar_2020]. `[d1, p1, f_remote, e_alibi, prec_northstar_2020]`

**Mr. Menon**: In rebuttal on d1: the answer p1 does not hold. The weak point is that f_present stands at only 55.0%, because e_vpn points the other way; Apex Data Ltd v. Mehra (2019) supports this. `[d1, p1, f_present, e_vpn, prec_apex_2019]`
<sub>Model rewordings rejected: drifted from the draft (kept 33% of its key words) - the grounded draft was used</sub>


## Closing

**Ms. Shah** *(LLM)*: Our strongest point is e_logs [e_logs]. The other side relies on e_vpn [e_vpn], but it does not carry the case. p1 rests on facts at 41.0% [p1], and p3 rests on facts at 63.5% [p3]. `[e_logs, e_vpn, p1, p3]`

**Mr. Menon** *(LLM)*: Our strongest point is e_vpn. The other side relies on e_cctv, but it does not carry the case. d1 rests on facts at 45.0%. `[e_vpn, e_cctv, d1]`

> *Argument p2 has no admissible evidence left and is withdrawn from consideration.*


## Judgment

**Judge Rao**: Findings: Ravi's account downloaded client_list.xlsx at 23:40 on 12 March [f_access]: 74.5%; Ravi was physically in the office at 23:40 [f_present]: 55.0%; Ravi's account was used from outside the office (home IP via VPN) [f_remote]: 45.0%; Ravi sent the client list to the competitor NovaTech [f_leak]: 63.5%. Excluded and not considered: e_email, e_arjun_email, e_tip, e_memo. Plaintiff's strongest argument is p3 (Ravi had motive to harm the company; facts 63.5%, law 64.4%). Its major weakness: f_leak stands at only 63.5%, and the testimony behind it (e_arjun) was impeached; Orion Ltd v. Kapoor (2016) supports this. Defence's strongest argument is d1 (Account was used remotely; someone else may have had Ravi's credentials; facts 45.0%, law 57.5%). Its major weakness: f_remote stands at only 45.0%, and the testimony behind it (e_alibi) was impeached; Northstar Pvt Ltd v. Bhatia (2020) supports this. Unresolved: f_present, f_remote, f_leak. Final claim [f_leak] (Ravi sent the client list to the competitor NovaTech): 63.5%, from its own evidence 53.3%, adjusted by the facts it depends on (f_access 74.5%, f_present 55.0%). Standard applied: balance of probabilities with heightened scrutiny for a serious allegation (70%). Recommendation: the claim is not established; f_leak is below 70%. `[f_access, f_present, f_remote, f_leak, e_email, e_arjun_email, e_tip, e_memo, p3, e_arjun, prec_orion_2016, d1, e_alibi, prec_northstar_2020]`
<sub>Model rewordings rejected: drifted from the draft (kept 33% of its key words); dropped computed numbers ['53.3%', '57.5%', '64.4%']; drifted from the draft (kept 39% of its key words) - the grounded draft was used</sub>
