# End-to-End Example: The NovaTech Client-List Leak, from Input to Verdict

This follows one case through the simulator's 11-step pipeline. Every number below is real output
from:

```bash
python main.py --llm rule
```

The step-by-step output is in `outputs/pipeline_report.md`, and the full hearing is in
`outputs/hearing_transcript.md`. Section 12 shows a second case in which the court adjourns.

```mermaid
flowchart LR
    S1[1 Input] --> S2[2 Structure] --> S3[3 Evidence links] --> S4[4 Admissibility] --> S5[5 Law]
    S5 --> S6[6 Burden of proof] --> S7[7 Planning] --> S8[8 Hearing<br/>minimax + Bayes + re-planning]
    S8 --> S9[9 Investigation] --> S10[10 Fact decisions] --> S11{11 Outcome}
    S11 -->|settled| J[Judgment]
    S11 -->|investigation would settle it| A[Adjourn] --> L[Later hearing] --> J
```

---

## Step 1. Input: the case details

The only input is `cases/novatech_leak.json`.

**The story.** Brightline Pvt Ltd says its employee Ravi leaked its confidential client list to the
competitor NovaTech on 12 March, at about 23:40. Ravi says he was at home.

**The facts the court must decide.** We give these; the system never invents facts. Each starts at
50%.

| Id | Fact | Note |
|---|---|---|
| `f_access` | Ravi's account downloaded client_list.xlsx at 23:40 | |
| `f_present` | Ravi was physically in the office at 23:40 | Cannot both be true with `f_remote` |
| `f_remote` | Ravi's account was used from outside the office | Cannot both be true with `f_present` |
| `f_leak` | Ravi sent the client list to NovaTech | |

**The witnesses**

| Id | Who | Reliability | Bias | Side | Statement (abridged) |
|---|---|---|---|---|---|
| `w_it` | Priya, IT admin | 0.90 | 0.0 | Plaintiff | "The file server log shows client_list.xlsx downloaded by user ravi … The VPN log shows ravi connected from his home IP …" |
| `w_guard` | Meena, night guard | 0.85 | 0.1 | Plaintiff | "Around half eleven a man in a grey hoodie walked in … I think it was Ravi, I'm fairly sure." |
| `w_arjun` | Arjun, colleague and rival | 0.60 | 0.7 | Plaintiff | "Two months ago Ravi told me … he would make the company pay." |
| `w_karan` | Karan, Ravi's flatmate | 0.70 | 0.6 | Defendant | "Ravi was at home with me watching the match all night." |
| `w_anon` | Anonymous tipster | 0.20 | 0.5 | Plaintiff (absent) | "Someone told me Ravi sold the list to NovaTech." |

Two witnesses have **hidden concessions**, things they admit only when questioned:
- Meena, if asked to clarify: "I never saw his face."
- Karan, under cross-examination: "I fell asleep around ten."

**The evidence (10 items)**

| Id | Type | What | Offered by |
|---|---|---|---|
| `e_logs` | Digital | Server log: file downloaded by user *ravi* at 23:40 | Plaintiff |
| `e_vpn` | Digital | VPN log: *ravi* connected from home IP, 23:38 to 23:52 | Defendant |
| `e_cctv` | Digital | CCTV at 23:35, hooded figure, face unclear | Plaintiff |
| `e_guard` | Testimony | Meena: "I think it was Ravi" | Plaintiff |
| `e_arjun` | Testimony | Arjun: "he would make the company pay" | Plaintiff |
| `e_email` | Document | **Unverified** screenshot of an email to NovaTech (no certificate) | Plaintiff |
| `e_arjun_email` | Testimony | Arjun: "I saw an email from Ravi to NovaTech" (an oral account of `e_email`) | Plaintiff |
| `e_tip` | Testimony | Anonymous tip (second-hand) | Plaintiff |
| `e_memo` | Document | Company lawyer's memo on Ravi's liability (**privileged**) | Plaintiff |
| `e_alibi` | Testimony | Karan: "Ravi was home all night" | Defendant |

**The arguments**

| Id | Side | Claim | Needs |
|---|---|---|---|
| p1 | Plaintiff | Ravi downloaded the list **in person** | `f_access` **and** `f_present` |
| p2 | Plaintiff | Ravi **emailed** it to NovaTech | `f_leak` |
| p3 | Plaintiff | Ravi had **motive** | `f_leak` |
| d1 | Defendant | The account was used **remotely**; someone else may have had his password | `f_remote` |

## Step 2. Structure

- The JSON becomes the shared case objects, and a dispute graph with **23 nodes and 35 links**
  (witness → evidence → fact ← argument → authority).
- The location facts form one group: `g_location` = `f_present`, `f_remote`. Their probabilities
  will always add up to 100%.

## Step 3. Evidence links (NLU / LLM)

Here the system decides which fact each item supports or contradicts. With Ollama running, the LLM
decides; here the keyword rules do. In both cases, only facts from step 1 are allowed.

| Evidence | Supports / contradicts | Same as the case file |
|---|---|---|
| e_logs | f_access | yes |
| e_vpn | f_remote / f_present | yes |
| e_cctv, e_guard | f_present / f_remote | yes |
| e_arjun, e_email, e_arjun_email, e_tip | f_leak | yes |
| e_alibi | f_remote / f_present | yes |
| e_memo | no proposal (its text names no fact), so it keeps the case file's link | no |

The NLU also reads how sure each witness is, spots hearsay, and **extracts counterarguments from the
testimony**:
- Meena: "I think it was Ravi, I'm fairly sure" → certainty **0.5**
- Tipster: "Someone told me …" → **hearsay**
- Karan: "Ravi was at home with me …" → *contradiction*, attacks **p1**
- Karan, when cross-examined: "I fell asleep … can't actually say where Ravi was" → *retraction*, attacks **d1**
- Meena, when asked to clarify: "I never saw his face" → *retraction*, attacks **p1**

## Step 4. Admissibility (the judge's CSP)

Each item is checked against 9 constraints. Eight are *unary*: relevance, source, authenticity,
electronic-record certificate, hearsay, competence, privilege and procedure. One is *binary*,
"contents of document": an oral account of what a document says stands or falls with the document
itself.

| Item | Ruling | Why |
|---|---|---|
| e_logs, e_vpn, e_cctv | ADMITTED | Digital, authentic, certified |
| e_guard, e_arjun, e_alibi | ADMITTED | First-hand testimony from competent witnesses. Bias lowers weight later; it is not a reason to exclude |
| e_email | **EXCLUDED** | Authenticity 0.35 < 0.4; no electronic-record certificate (BSA s.63) |
| e_arjun_email | **EXCLUDED** | Binary constraint: it describes the contents of e_email, which is excluded (BSA s.54) |
| e_tip | **EXCLUDED** | Hearsay; incompetent source (reliability 0.2) |
| e_memo | **EXCLUDED** | Privileged lawyer–client communication (BSA s.132) |

## Step 5. Law

The knowledge base holds four kinds of authority:
- **real Supreme Court judgments** from the team's ChromaDB (`chroma_db/`, 105,924 chunks);
- real Indian statutes (IT Act, BSA);
- the **fictional setting's rules**, i.e. the company's information-security policy, clauses 7(a) and 7(b);
- **fictional precedents** from the "High Court of Veridia".

A precedent that favours the *other* side lowers an argument's legal certainty.

| Argument | Authorities retrieved (relevance) | Legal certainty | Counters |
|---|---|---|---|
| p1 | IT Act s.43 (0.75); Policy cl.7(a) (0.54); SC: *Arjun Panditrao Khotkar* (2020) (0.51); *Apex Data v. Mehra* (0.47, **against** p1) | 68.6% | d1 |
| p2 | IT Act s.72A (0.65); Policy cl.7(b) (0.58); SC: *Tata Consultancy Services v. Cyrus Investments* (2021) (0.51) | 80.3% | – |
| p3 | IT Act s.66 (0.73); SC: *R.N. Popli v. CBI* (2003) (0.67); *Orion v. Kapoor* (0.47, **against** p3) | 68.3% | – |
| d1 | IT Act s.66C (0.70); *Northstar v. Bhatia* (0.63, **against** d1); SC: *Taj Mahal Hotel v. United India Insurance* (2019) (0.50) | 58.5% | p1 |

The Supreme Court hits come from a keyword search of ChromaDB (no extra packages installed). The
corpus has no data-leak cases, so they are only loosely related (e.g. *Arjun Panditrao* is about
electronic-record certificates). They can only add certainty, because a real judgment has no
"favours" label.

d1 counters p1 because the VPN log behind d1 pushes "location" towards *remote*, while p1 needs
*present*. The NLU also reads the policy clauses and lists the elements each one requires.
`outputs/pipeline_report.md` shows its findings next to the declared elements.

## Step 6. Burden of proof: who must prove what

This comes from the arguments, not from guessing.

- **Plaintiff** must establish `f_access`, `f_present` and `f_leak` (everything its arguments need).
- **Defence** must keep each of those **below 70%** (`PreventProof`), or establish its own `f_remote`.

## Step 7. Planning: each lawyer's path

A fact counts as established only when the court's belief, including the other side's evidence,
reaches 70%.

| Side | Goal | Plan |
|---|---|---|
| Plaintiff | Establish f_access | InterviewWitness(Priya) → VerifyEvidence(e_logs) → VerifyTimestamp → PresentExhibit → EstablishFact |
| Plaintiff | Establish f_present | **none**: best reachable belief 60.2% |
| Plaintiff | Establish f_leak | **none**: best 56.7% |
| Defence | PreventProof f_access | **none**: the server log keeps it at 74.5% |
| Defence | PreventProof f_present | Interview Priya → verify → check timestamp → **present the VPN log** |
| Defence | PreventProof f_leak | RaiseObjection(e_email) → RaiseObjection(e_tip) → RaiseObjection(e_memo) |
| Defence | Establish f_remote | **none**: best 56.9% |

## Step 8. The hearing

**Opening: two minimax searches.** Both sides know all the evidence (full disclosure), so the
lawyers anticipate how the court will weigh it.

*1. Which arguments, and in what order.* Each argument is scored as belief × legal certainty, and a
counter counts double.

| Move | Score |
|---|---|
| p1, in person | 74.5% × 52.3% × 68.6% = +0.267 |
| d1 answers p1 (counter, so doubled) | − 2 × 47.7% × 58.5% = − 0.558 |
| p3, motive (f_leak foreseen at 65.4% with its dependencies) | 65.4% × 68.3% = +0.447 |
| **Best line: p1 → d1 → p3** | **+0.156** |

*2. Which evidence to lead with* (each side may lead 2 exhibits). The best line is
Plaintiff: e_logs → Defence: e_vpn → Plaintiff: e_cctv → Defence: e_alibi. The server log now
leads, because it also lifts the final claim through `f_access`. So Priya is called first; the
table below groups the events by fact, so its order differs from the hearing's.

**How every belief update below is computed (Bayes).** Each item's reliability is

> authenticity × (1 − bias, testimony only) × opportunity to observe × memory decay

adjusted for corroboration and contradiction. The odds are then multiplied by

> LR = (0.5 + 0.3r) / (0.5 − 0.3r)

For example, the server log's reliability is 0.95 × e^(−0.15) = 0.82, which takes `f_access` from
50% to **74.5%**.

**Plaintiff case: evidence, objections, cross- and re-examination**

| Moment | Belief |
|---|---|
| e_cctv, then e_guard admitted | P(f_present) 50.0% → 71.9% → **81.2%** |
| Meena asked to clarify: *"I never saw his face."* | P(f_present) 81.2% → 77.7%, then the plaintiff re-plans |
| Meena re-examined: "Around 23:30 a man in a grey hoodie walked in." | clarification only, no change |
| e_logs admitted | P(f_access) 50.0% → **74.5%** |
| e_arjun admitted | f_leak's own evidence 50.0% → 56.7% (the final claim, with its lower facts, goes 64.5% → 68.8%) |
| e_email → objection (BSA s.63) → **sustained** | no change |
| e_arjun_email → objection (contents of document, BSA s.54) → **sustained** | no change |
| Arjun cross-examined for bias → impeached | f_leak's own evidence 56.7% → **53.3%**, then the plaintiff re-plans |
| e_tip → objection (hearsay, BSA s.55) → sustained | no change |
| e_memo → objection (privilege, BSA s.132) → sustained | no change |

**Defence case**

| Moment | Belief |
|---|---|
| e_vpn admitted | P(f_present) 77.7% → **56.1%** |
| e_alibi admitted | P(f_present) → 46.9%, P(f_remote) → 53.1% |
| Karan cross-examined: *"I fell asleep around ten."* | P(f_present) → **55.0%**, P(f_remote) → **45.0%**, then the defence re-plans |
| Karan re-examined | clarification only, no change |

**Why admissibility mattered.** If the excluded items had been counted, P(f_leak) would have been
**94.3%** instead of 65.4% (both before the hearing, with the dependencies applied).

## Step 9. Investigation

The neutral court investigator does two things.

- **Timeline clashes** (graph search):
  - The guard puts Ravi in the office at 23:30, and the VPN log puts his account at home at 23:38: **8 minutes apart**.
  - The guard and the alibi also contradict each other.
- **RL on the unresolved facts:** a Q-learning agent, starting from everything already admitted,
  learns that **no further fact-finding step would change the belief** in `f_present` (55.0%) or
  `f_leak` (63.5%). Its reward counts information gained, uncertainty reduced, contradictions
  discovered, relevance, progress towards a complete argument, and cost.

There is no adjournment, because nothing left to investigate would settle the case.

**Arguments: presentation, answer and rebuttal.** Minimax is run again on the beliefs as they now
stand: p1 → d1 → p3 (+0.188).

> **Ms. Shah:** Ravi downloaded the list in person from the office [p1]. The facts it needs:
> f_access 74.5%, f_present 55.0%; the rule is Section 43, IT Act.
>
> **Mr. Menon:** In answer to p1: account was used remotely [d1]. The weak point is that f_present
> stands at only 55.0%, because e_vpn points the other way; *Apex Data v. Mehra* supports this.
>
> **Ms. Shah:** Ravi had motive [p3]. The facts it needs: f_leak 63.5%; the rule is Section 66, IT Act.
>
> **Ms. Shah (rebuttal):** The answer d1 does not hold. The weak point is that f_remote stands at only
> 45.0%, and the testimony behind it (e_alibi) was impeached; *Northstar v. Bhatia* supports this.

## Step 10. Fact decisions (threshold 70%)

| Fact | Belief | Decision |
|---|---|---|
| f_access: account downloaded the file | 74.5% | **accepted** |
| f_present: in the office | 55.0% | unresolved |
| f_remote: used from outside | 45.0% | unresolved |
| f_leak: sent the list to NovaTech (**the final claim**) | 63.5% | unresolved |

## Step 11. Outcome: judgment

**The case turns on one final claim**, `f_leak` ("Ravi sent the client list to NovaTech"), named
in the case file as `"claim": "f_leak"`. The other facts are lower facts: they feed into it but do
not decide the case by themselves.

The leak **depends on** two lower facts, with strengths written in the case file:

| Lower fact | If true, the leak becomes | If false, the leak becomes |
|---|---|---|
| f_access (his account downloaded the list) | 2.5× more likely | 0.2× (he could hardly send what he never had) |
| f_present (he was personally there) | 1.8× more likely | 0.8× (someone else may have used the account) |

The belief in the leak is worked out with **Jeffrey's rule**. Take the leak's own evidence (Arjun,
impeached: **53.3%**). Average it over the four true/false combinations of access and presence,
each weighted by its current belief (74.5% and 55.0%). The result is **63.5%**.

So proving access and presence *raises* the leak, but cannot prove it alone.


As the brief asks, the judge discusses each side's **strongest argument and its major weakness**:

> Findings: f_access 74.5%; f_present 55.0%; f_remote 45.0%; f_leak 63.5%. Excluded and not
> considered: e_email, e_arjun_email, e_tip, e_memo.
>
> **Plaintiff's strongest argument is p3** (Ravi had motive; facts 63.5%, law 68.3%). Its major
> weakness: f_leak stands at only 63.5%, the testimony behind it (e_arjun) was impeached, and
> *Orion Ltd v. Kapoor* (2016) holds that motive alone cannot prove disclosure.
>
> **Defence's strongest argument is d1** (account used remotely; facts 45.0%, law 58.5%). Its major
> weakness: f_remote stands at only 45.0%, the testimony behind it (e_alibi) was impeached, and
> *Northstar v. Bhatia* (2020) holds that a bare suggestion of third-party use is not enough.
>
> Unresolved: f_present, f_remote, f_leak. Standard applied: balance of probabilities with
> heightened scrutiny for a serious allegation (70%). **Recommendation: the claim is not
> established.**

The verdict turns only on the final claim: 63.5% is below 70%, so **not established**.

**In plain words.** The evidence shows Ravi's *account* downloaded the file. It does not show that
Ravi was there, because the VPN log contradicts the guard. It does not show that he sent the list
anywhere: the email and Arjun's account of it were rightly excluded, and motive from a rival is not
enough. The defence's own theory is not proven either.

**Under the plain civil standard** (`--standard civil`, 50%), every one of those facts passes, and
the claim is **established**. Which standard applies is a legal choice; see `docs/BRIEF_REVIEW.md`.

---

## 12. Second example: the court adjourns

Run:

```bash
python main.py --case cases/novatech_leak_badge.json
```

This is the same case plus **one item that neither side tendered**: the building's badge-access log
(`e_badge`, "Ravi's staff badge swiped at the main entrance at 23:33", custodian: building security,
offered by: the court).

Steps 1 to 8 run as before, with the same beliefs, ending at P(f_present) = 55.0%. Then:

- **Step 9.** The RL investigator learns that **inspecting e_badge** would settle presence, and
  requests an **adjournment** to obtain it.
- **Step 11, first judgment:** the claim is not established. The court adjourns.
- **Later hearing:**
  - The investigator produces e_badge, and the CSP admits it.
  - **P(f_present) 55.0% → 77.5%** and P(f_remote) 45.0% → 22.5%.
  - Both sides re-plan.
- **Final judgment:** presence is now **accepted** (77.5%), which lifts the final claim from 63.5% to
  **66.7%**, still below 70%. **The claim is not established**. Proving that Ravi was in the office
  does not prove that he sent the list, which is exactly what the final-claim model is for.

This shows the last step of the flow: when key facts are unresolved and further investigation would
settle them, the court adjourns, admits the new evidence, and decides again.

---

## Files produced

| File | Contents |
|---|---|
| `outputs/pipeline_report.md` | Steps 1 to 11, as above |
| `outputs/hearing_transcript.md` | The full hearing, every line with its citations |
| `outputs/results.md` | Each module analysed separately on the same case, for the report |
