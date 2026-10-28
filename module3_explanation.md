# Module 3: Reasoning under Uncertainty

## Overview
Module 3 tackles the reality that testimony and evidence are rarely 100% reliable. It introduces a `BayesianBeliefNetwork` to dynamically recalculate the probability of a factual claim being true based on the mathematical reliability of the evidence.

## 1. Reliability Decay (`calculate_evidence_reliability`)
* **Logic:** This function takes a piece of `Evidence` and calculates a single reliability multiplier (between $0.0$ and $1.0$). It mathematically penalizes the evidence based on the constraints outlined in the PDF.
  * *Authenticity:* Acts as the baseline (e.g., 0.95).
  * *Witness Bias:* If the evidence is testimony, `reliability = reliability * (1.0 - witness.bias_score)`. A highly biased witness (0.8) crushes the reliability to 20% of its original value.
  * *Opportunity to Observe:* Direct multiplication by the `opportunity_to_observe_score` (e.g., 0.5 for a bad view).
  * *Time Elapsed:* Implements an exponential decay curve: $e^{-k \times t}$, where $t$ is days elapsed and $k$ is a small decay constant (e.g., 0.005). Memory fades over time, mathematically pulling the multiplier down.

## 2. Bayesian Update Loop (`update_beliefs`)
* **Logic:** Updates the `current_probability` of all `Fact` objects using Bayes' Theorem.
  * 1. Groups all evidence by the fact they support or contradict.
  * 2. Extracts the `prior_probability` of the Fact (default 50\%) and converts it to Odds ($Odds = P / (1 - P)$).
  * 3. **Likelihood Ratio (LR) Calculation:** 
       It assigns a base probability of the evidence existing if the fact is True ($0.8$) vs False ($0.2$). 
       It then "softens" these probabilities based on the reliability multiplier. If reliability is near $0.0$, both probabilities converge to $0.5$ (meaning random noise).
  * 4. Multiplies the `current_odds` by the $LR$.
  * 5. Converts the final odds back into a percentage ($P = Odds / (1 + Odds)$) and saves it to `Fact.current_probability`.

## 3. Distinguishing Factual vs Legal Uncertainty
* **`LegalUncertaintyEvaluator.evaluate_arguments()`:**
  * *Logic:* The PDF explicitly requires separating factual uncertainty from legal rule uncertainty. This function looks at the `Argument` object. Instead of applying Bayes math, it evaluates "Legal Uncertainty" by checking the length of `supported_by_precedents` (which are pulled from the ChromaDB Vector Database we built in Phase 1). More matching cases = Higher Legal Certainty.
* **`generate_confidence_report()`:**
  * *Logic:* Aggregates the two distinct uncertainties. It averages the `current_probability` of all underlying facts (Factual Confidence) and multiplies it by the `legal_certainty_score` (Legal Confidence) to output a single, holistic confidence metric for the judge's final recommendation.

## Interconnectedness (Tying back to Schema and Vectors)
Module 3 is heavily integrated with the foundational schema. It continuously reads the `supports_fact` and `source_witness_id` strings defined in Module 1 to traverse the graph. Furthermore, its Legal Uncertainty logic relies entirely on the Dual-Corpus RAG pipeline we built at the beginning of the project (mapping real Supreme Court precedents from ChromaDB to arguments).

