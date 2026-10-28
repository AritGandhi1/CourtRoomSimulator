# Phase 3 Blueprint: Reasoning under Uncertainty

## 🧠 The Core Concept: Bayesian Updating in Law
In a courtroom, nothing is 100% certain. When a witness testifies, or a document is presented, the judge doesn't instantly believe the fact is 100% true. Instead, they assign a **probability** to it.

To satisfy Module 3, we will implement a **Bayesian Belief Network**. 
Bayes' Theorem allows our AI to start with a "prior belief" (e.g., 50% chance the employee leaked the data) and dynamically update that probability every time a new piece of evidence is presented.

The formula we will implement in Python is:
`P(Fact | Evidence) = [P(Evidence | Fact) * P(Fact)] / P(Evidence)`

### Handling the Reliability Factors (As required by the PDF)
The PDF specifically states that our reliability estimate must depend on specific factors. We will mathematically adjust the strength of the evidence (`P(Evidence | Fact)`) using modifiers:
1. **Bias:** If a witness has a high bias score (e.g., a disgruntled ex-employee), their testimony mathematically carries less weight.
2. **Opportunity to Observe:** A witness who was in the room has a modifier of `1.0`. A witness looking through a blurry window has a modifier of `0.5`.
3. **Time Elapsed:** Memory fades. A testimony about an event 5 years ago will have a decay penalty applied to its reliability.
4. **Source Authenticity:** For documents/digital logs, the initial authenticity score acts as the upper limit of its reliability.
5. **Contradictions:** If two witnesses say opposite things, the Bayesian network will penalize the reliability of *both* unless one is corroborated by independent physical evidence.

---

## 🛠️ The 5 Implementation Steps

### Step 1: Expand the Schema
We will slightly update our `dispute_schema.py` to add probabilistic fields:
* `Fact`: Needs a `current_probability` (starts at 0.5).
* `Evidence`: Needs `time_elapsed_days`, `opportunity_to_observe_score`.

### Step 2: Build the `BayesianBeliefNetwork` (bayesian_model.py)
We will create a Python class that takes a `FictionalDispute`. It will loop through every established `Fact`, gather all the `Evidence` connected to it, and calculate the final posterior probability (e.g., "There is an 87.4% mathematical probability that the leak occurred").

### Step 3: Implement Dynamic Updating
The model must update its beliefs "when new testimony or evidence is introduced." We will write a function `introduce_evidence(evidence)` that recalculates the entire probability tree instantly, simulating a trial progressing day by day.

### Step 4: Factual vs. Legal Uncertainty
The PDF requires distinguishing between:
1. *Factual Uncertainty:* "Did the employee send the email?" (Handled by the Bayesian Network).
2. *Legal Uncertainty:* "Does this act violate the IT Act?" (Handled by checking how many Precedents we successfully retrieved from our ChromaDB in Module 1).

### Step 5: The Final Recommendation Generator
We will output a "Confidence Report". Instead of saying "The employee is guilty", the system will output: 
> *"The factual claim 'Data was leaked' is supported with 92% confidence (Strong). The legal rule 'Section 43 IT Act' applies with 60% confidence (Moderate). Recommendation: Plaintiff wins."*

