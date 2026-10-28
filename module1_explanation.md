# Module 1: Search and Constraint Satisfaction

## Overview
Module 1 establishes the foundational data structures of the fictional dispute, filters evidence based on legal admissibility using a Constraint Satisfaction Problem (CSP), and employs an adversarial Minimax search to simulate a courtroom argument.

## 1. Graph Representation (`dispute_schema.py`)
This file defines the strict Object-Oriented schema mapping directly to the project's requirements for an "evidence, precedent, legal-rule, and argument graph."

* **`Evidence`, `Witness`, `Fact`, `Argument` (Dataclasses):** 
  * *Logic:* These classes store the state. Crucially, `Argument` contains a list of `supported_by_evidence_ids` and `supported_by_precedents` (linking to our ChromaDB Vector Database).
* **`generate_mermaid_graph(self)`:** 
  * *Logic:* Iterates over all witnesses, evidence, and arguments in the `FictionalDispute` to output a dynamically generated Markdown string in Mermaid.js syntax. It creates visual nodes (e.g., green borders for reliable witnesses) and directional edges showing exactly how evidence supports claims.

## 2. Admissibility CSP (`judge_agent.py`)
This script acts as the "Judge", filtering out illegal or irrelevant evidence. It treats admissibility strictly as a Constraint Satisfaction Problem.

* **`_constraint_relevance(ev)`:** Returns `True` only if the evidence explicitly maps to a factual claim (`supports_fact`).
* **`_constraint_authenticity(ev)`:** Returns `True` if digital/physical evidence has an authenticity score $\ge 0.4$.
* **`_constraint_hearsay(ev)`:** Returns `False` if the evidence is "Testimony", but the linked witness has a `reliability_score < 0.3`.
* **`_constraint_privilege(ev)`:** A heuristic string-matching function. Returns `False` if document descriptions contain "attorney" or "privileged".
* **`evaluate_evidence(self)`:** 
  * *Logic:* The core CSP solver loop. It runs every piece of evidence in the dispute through all four constraints. If *any* constraint fails, it marks the evidence as `False` (Inadmissible) and records the exact reason for the failure.

## 3. Adversarial Search (`adversarial_search.py`)
This script selects the optimal legal arguments anticipating counter-attacks.

* **`categorize_evidence(dispute)`:** 
  * *Logic:* First calls `evaluate_evidence()` from the CSP. It then cross-references the CSP output (Admissibility) with the evidence's `persuasiveness_score`. It buckets evidence into 4 lists: Golden (Admissible+Persuasive), Weak, Tragic (Inadmissible+Persuasive), and Junk.
* **`LegalMinimax.evaluate_state(p_played, d_played)`:** 
  * *Logic:* The heuristic evaluation function for the zero-sum game. Plaintiff arguments add their persuasiveness score to the total. Defendant arguments subtract. **Crucial logic:** If a Defendant argument explicitly targets/counters a Plaintiff argument, a $2.0x$ multiplier penalty is applied to the Plaintiff's score.
* **`LegalMinimax.minimax(..., depth, is_maximizing)`:** 
  * *Logic:* A classic recursive look-ahead tree search. The Plaintiff (Maximizer) iterates through all available *Admissible* arguments to maximize the score. The recursive call simulates the Defendant (Minimizer) picking the best counter-argument. It returns the theoretically optimal Opening Argument.

## Interconnectedness
Module 1 is the gatekeeper. The `AdmissibilityCSP` updates the `is_admissible` boolean on the Evidence objects. The `LegalMinimax` algorithm explicitly checks this boolean—if evidence fails the CSP, the Minimax search prunes that branch and the Lawyer agent is forbidden from playing that argument.

