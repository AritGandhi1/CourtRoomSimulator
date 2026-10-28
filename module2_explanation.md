# Module 2: Planning

## Overview
Module 2 shifts the simulation away from the courtroom and into the *investigation* phase. It formulates the legal investigation as a classical Artificial Intelligence State-Space Planning problem (similar to STRIPS/PDDL).

## 1. State Representation
* **`PlanState` (Dataclass):**
  * *Logic:* A completely immutable representation of a single moment in the investigation. It uses Python `FrozenSet`s to track: `interviewed_witnesses`, `collected_evidence`, `verified_evidence`, `presented_exhibits`, and `established_facts`. Immutability is critical so the BFS search tree can safely hash and track visited states without side effects.

## 2. Action Operators (The Rules of Physics)
Every action in the planner inherits from a base `Action` class containing `check_preconditions()` and `apply_effects()`.

* **`InterviewWitness` Action:**
  * *Precondition:* Witness ID is not in `interviewed_witnesses`.
  * *Effect:* Adds Witness to `interviewed`. Automatically scans the `FictionalDispute` graph and adds all Evidence connected to this witness into `collected_evidence`.
* **`VerifyEvidence` Action:**
  * *Precondition:* Evidence ID is in `collected_evidence` but not yet in `verified_evidence`.
  * *Effect:* Moves the Evidence to `verified_evidence`.
* **`PresentExhibit` Action:**
  * *Precondition:* Evidence is verified, NOT yet presented, **AND `is_admissible == True`**. 
  * *Effect:* Moves the Evidence to `presented_exhibits`.
* **`EstablishFact` Action:**
  * *Precondition:* An exhibit has been presented that has a `supports_fact` linking to the target fact.
  * *Effect:* Adds the target fact to `established_facts`.

## 3. The Search Algorithm (`planner.py`)
* **`_generate_all_possible_actions(self)`:** 
  * *Logic:* Scans the `FictionalDispute` schema and instantiates a combinatorial list of every possible action the lawyer could theoretically take (e.g., Interview Bob, Interview Alice, Verify Log, Present Log, etc.).
* **`find_plan(target_fact)`:** 
  * *Logic:* Implements a Breadth-First Search (BFS). 
  * 1. It initializes the `queue` with an empty `PlanState` and an empty `plan` list.
  * 2. It loops through the queue, checking if `target_fact` exists in `state.established_facts`. If yes, it returns the sequence of actions.
  * 3. If not, it iterates through all possible actions. If `action.check_preconditions()` returns True for the current state, it generates a new hypothetical state using `apply_effects()` and pushes it to the queue.

## Interconnectedness (Tying back to Module 1)
Module 2 relies heavily on the `AdmissibilityCSP` from Module 1. Inside the `LegalPlanner.__init__()` function, the planner runs the Judge Agent's CSP on all evidence *before* the search begins. 
It stores these verdicts in an `admissibility_map`. When the BFS algorithm tries to explore a path involving `PresentExhibit`, it checks the map. If the evidence was deemed inadmissible by the CSP (e.g., Bob's testimony was hearsay), the precondition fails. This forces the BFS algorithm to backtrack and search for a completely different path (e.g., interviewing Alice instead) to establish the fact.

