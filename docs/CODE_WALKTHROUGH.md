# Code Walkthrough: Every File, Class and Function Explained

This document goes through the simulator's source code one file at a time. For every class and
function it explains:

- **what it is for** (why it was written),
- **inputs and output**,
- **how it works**, step by step,
- **the Python syntax it uses**, with the actual line(s) quoted.

Part A is a short Python primer covering every language feature the code uses, so the later
sections can simply point back to it (for example, "see A.4"). Parts B to N follow the order in
which data flows through the system.

To jump to any item, search the file for its name (for example `def find_plan` or `class Hearing`).

## Contents

- [Part A. Python syntax used in this project](#part-a-python-syntax-used-in-this-project)
- [Part B. `dispute_schema.py`: the data model](#part-b-dispute_schemapy-the-data-model)
- [Part C. `case_loader.py`: reading the case file](#part-c-case_loaderpy-reading-the-case-file)
- [Part D. `judge_agent.py`: admissibility CSP (Module 1)](#part-d-judge_agentpy-admissibility-csp-module-1)
- [Part E. `adversarial_search.py`: categories, counters, minimax (Module 1)](#part-e-adversarial_searchpy-categories-counters-minimax-module-1)
- [Part F. `dispute_graph.py`: graph and timeline search (Module 1)](#part-f-dispute_graphpy-graph-and-timeline-search-module-1)
- [Part G. `bayesian_model.py`: belief under uncertainty (Module 3)](#part-g-bayesian_modelpy-belief-under-uncertainty-module-3)
- [Part H. `planner.py`: planning and re-planning (Module 2)](#part-h-plannerpy-planning-and-re-planning-module-2)
- [Part I. `rl_agent.py`: the learning investigator (Module 4)](#part-i-rl_agentpy-the-learning-investigator-module-4)
- [Part J. `nlu.py`: statements to evidence (Module 4)](#part-j-nlupy-statements-to-evidence-module-4)
- [Part K. `legal_kb.py`: the knowledge base](#part-k-legal_kbpy-the-knowledge-base)
- [Part L. `llm.py`: local LLM and grounding checks](#part-l-llmpy-local-llm-and-grounding-checks)
- [Part M. `hearing.py`: the multi-agent hearing (Module 5)](#part-m-hearingpy-the-multi-agent-hearing-module-5)
- [Part N. `main.py`, the RAG scripts and the tests](#part-n-mainpy-the-rag-scripts-and-the-tests)
- [Part O. `pipeline.py`: the 11-step pipeline](#part-o-pipelinepy-the-11-step-pipeline)
- [Part P. Additions after the brief review](#part-p-additions-after-the-brief-review)

---

## Part A. Python syntax used in this project

### A.1 Imports

```python
from typing import Dict, List, Optional
from src.simulator.dispute_schema import FictionalDispute, Evidence
import math
```

- `import math` loads a whole module; you then write `math.exp(...)`.
- `from X import a, b` loads only the names `a` and `b`, so you write `a` directly.
- `src.simulator.dispute_schema` is a *dotted path*: folder `src` → folder `simulator` → file
  `dispute_schema.py`. That is why every command is run from the project folder: Python finds `src/`
  relative to where you start it.

### A.2 Type hints

```python
def load_case(path: Union[str, Path] = DEFAULT_CASE) -> FictionalDispute:
```

- `path: Union[str, Path]` says the argument may be a string or a `Path`.
- `-> FictionalDispute` says what the function returns.
- `= DEFAULT_CASE` gives a default value, so `load_case()` works with no argument.
- Hints are documentation: Python does not enforce them at run time.

| Hint | Meaning |
|---|---|
| `List[str]` | a list of strings |
| `Dict[str, float]` | a dictionary from strings to floats |
| `Tuple[bool, str]` | a pair of a bool and a string |
| `Tuple[str, ...]` | a tuple of any length, all strings |
| `Optional[X]` | either X or `None` |
| `FrozenSet[str]` | an unchangeable set of strings |
| `Callable[[str], float]` | a function taking a string and returning a float |
| `Iterable[str]` | anything you can loop over that yields strings |
| `str \| Path` | newer spelling of `Union[str, Path]` (used in `rag_loaders.py`) |
| `"LegalPlanner"` (in quotes) | a *forward reference*: the class is defined later in the file |

### A.3 Classes, `self` and `__init__`

```python
class JudgeAgent:
    def __init__(self, name: str):
        self.name = name
```

- `class` defines a new type.
- `__init__` runs when you create an object: `JudgeAgent("Rao")`.
- `self` is the object being created or used. `self.name = name` stores the value on the object,
  so other methods can read `self.name` later.
- A *method* is a function defined inside a class. It always receives `self` first.

### A.4 Dataclasses

```python
from dataclasses import dataclass, field

@dataclass
class Fact:
    id: str
    description: str
    prior_probability: float = 0.5
```

- `@dataclass` is a *decorator* (a line starting with `@` that modifies the class below it). It
  writes `__init__`, `__repr__` and `__eq__` for you from the listed fields, so `Fact("f1", "text")`
  just works.
- Fields without a default must come before fields with one.
- `field(default_factory=list)` gives each object its *own* new empty list. Writing `= []` directly
  is an error for dataclasses, because a mutable default would be shared by every object.
- `@dataclass(frozen=True)` makes objects read-only and hashable, so they can be put in a `set` or
  used as dictionary keys. The planner needs this for its `visited` set (H.3).
- `dataclasses.replace(obj, field=new)` makes a copy with some fields changed and leaves the
  original untouched.

### A.5 Inheritance and abstract methods

```python
class Action:
    def check_preconditions(self, state, planner) -> bool:
        raise NotImplementedError

class InterviewWitness(Action):
    def check_preconditions(self, state, planner) -> bool:
        return self.witness_id not in state.interviewed_witnesses
```

- `class InterviewWitness(Action)` means `InterviewWitness` *inherits* from `Action`.
- `super().__init__(...)` calls the parent's `__init__`.
- The parent's `raise NotImplementedError` forces every child class to supply its own version.
- Code that holds "some `Action`" can then call `action.check_preconditions(...)` without knowing
  which kind it is (*polymorphism*).

### A.6 Special methods and decorators

| Syntax | Meaning |
|---|---|
| `def __repr__(self)` | the text shown when the object is printed inside a list, e.g. `[InterviewWitness(w_it), ...]` |
| `def __str__(self)` | the text from `str(obj)` and `print(obj)` |
| `@staticmethod` | a method that does not use `self`; called as `ClassName.method(...)` or `self.method(...)` |
| `@property` | lets a method be read like a field: `llm.name` instead of `llm.name()` |

### A.7 Strings

- **f-strings** put expressions inside `{}`: `f"P({f}) {b:.1%}"`.
  - `:.1%` formats 0.745 as `74.5%`.
  - `:.2f` gives two decimals; `:+.2f` always shows the sign (`+0.15`).
  - `:02d` pads with zeros (`9` becomes `09`).
- **Methods:**
  - `s.lower()` converts to lower case.
  - `s.strip()` removes spaces at both ends.
  - `s.split(",")` makes a list by cutting at commas.
  - `s.split("_", 1)` cuts only at the first `_`.
  - `s.partition("_")` returns `(before, "_", after)`.
  - `s.startswith(...)` and `s.endswith(...)` test the start or end.
  - `s.replace(a, b)` substitutes text.
  - `", ".join(list)` glues a list together with a separator.
- **Escapes:** `"\n"` is a newline. A string prefixed with `r` (`r"\d+"`) is a *raw string*: the
  backslashes are kept as typed, which regular expressions need.
- **Long strings** in parentheses are joined automatically:

  ```python
  ("a "
   "b")   # == "a b"
  ```

### A.8 Comprehensions and generator expressions

```python
[e.id for e in d.evidence if e.is_admissible]        # list comprehension
{w.id: w for w in dispute.witnesses}                 # dict comprehension
{e.id for e in relevant}                             # set comprehension
sum(p.relevance for p in found)                      # generator expression (no brackets)
any(c.trigger == "clarify" for c in w.concessions)   # True if at least one matches
all(...)                                             # True if every one matches
```

Read them as "*expression* **for** each *item* **in** *collection* **if** *condition*". They replace a
three- or four-line loop with one line.

### A.9 Useful built-ins

| Built-in | Use in this project |
|---|---|
| `next(x for x in items if cond)` | the first matching item (raises `StopIteration` if none; `next(..., None)` returns `None` instead) |
| `dict.fromkeys(list)` | removes duplicates while keeping order: `list(dict.fromkeys(["a", "b", "a"]))` gives `["a", "b"]` |
| `sorted(items, key=f)` | a new sorted list, ordered by `f(item)`; `key=lambda e: -score(e)` sorts largest first |
| `max(items, key=f)` | the item with the largest `f(item)` |
| `zip(a, b)` | walks two lists in step: `for prev, cur in zip(claims, claims[1:])` gives neighbouring pairs |
| `enumerate(items)` | gives `(index, item)` pairs |
| `isinstance(x, dict)` | checks a type |
| `lambda a: expr` | a tiny unnamed function |
| `x if cond else y` | conditional expression |
| `a, b = pair` | tuple unpacking; `for k, v in d.items()` loops over a dictionary's keys and values |
| `*rest`, `**kw` | `Evidence(**e)` passes a dictionary's keys as named arguments |

### A.10 Sets, dictionaries and their operators

| Expression | Meaning |
|---|---|
| `a \| b` | union of two sets |
| `a & b` | intersection |
| `a - b` | difference |
| `x in s` | membership test (fast for sets and dictionaries) |
| `d.get(k, default)` | the value, or `default` if `k` is missing |
| `d.setdefault(k, []).append(x)` | create an empty list the first time a key is seen, then add to it |
| `frozenset()` | an unchangeable set (hashable, so it can sit inside a frozen dataclass) |
| `collections.Counter(list)` | counts occurrences: `Counter(["a", "a", "b"])` gives `{"a": 2, "b": 1}` |
| `collections.deque` | a list with fast `popleft()`, used as the breadth-first-search queue |

### A.11 Control flow and errors

- `for … : … break` leaves the loop early; `continue` skips to the next item.
- `while queue and len(visited) < max_states:` loops while both conditions hold.
- Error handling:

  ```python
  try:
      ...
  except (URLError, OSError) as exc:
      ...
  ```

  This catches only the listed error types. `raise ValueError("msg")` creates an error yourself.
- `with Path(path).open(encoding="utf-8") as fh:` opens a file and closes it automatically, even if
  an error happens inside the block.
- `if __name__ == "__main__":` is true only when the file is run directly
  (`python -m src.simulator.planner`), not when it is imported by another module. It holds each
  module's small demo.

### A.12 Standard-library modules used

| Module | Used for |
|---|---|
| `json` | `json.load(file)` reads JSON into dicts and lists; `json.dumps(obj)` writes a JSON string |
| `pathlib.Path` | file paths: `Path(__file__).resolve().parents[2]` is "two folders above this file"; `/` joins paths; `.read_text()`, `.write_text()`, `.glob("**/*.pdf")` |
| `math` | `math.exp`, `math.log`, `math.sqrt` |
| `random` | `random.seed`, `random.uniform`, `random.choice` (RL exploration) |
| `re` | regular expressions (Part J) |
| `copy.deepcopy` | a full independent copy of the case (the hearing's RL sandbox) |
| `collections` | `deque` and `Counter` |
| `argparse` | command-line options in `main.py` |
| `urllib.request` | HTTP calls to Ollama without installing anything |
| `unittest` | the test suite |
| `contextlib.redirect_stdout` | imported in `main.py` but not currently used |

---

## Part B. `dispute_schema.py`: the data model

**Purpose.** It defines the vocabulary every other file uses (facts, witnesses, evidence,
arguments, authorities and the dispute that holds them). It contains no algorithms, only data
shapes and a few lookups.

**Syntax overall.** Every class is a `@dataclass` (A.4). Optional fields use `Optional[...] = None`,
and lists use `field(default_factory=list)`.

### `EVIDENCE_TYPES` (constant)
`("Testimony", "Document", "Digital", "Physical")` is a *tuple* (an unchangeable list) documenting
the allowed values of `Evidence.type`.

### `class Concession`
- **What:** something a witness admits when questioned: Meena's "I never saw his face", or Karan's
  "I fell asleep around ten".
- **Fields:**
  - `trigger`: `"cross"` (comes out under cross-examination) or `"clarify"` (comes out when asked to clarify).
  - `text`: what the witness says.
  - `evidence_id`: which testimony it changes.
  - `changes`: a dictionary of evidence fields to overwrite, e.g. `{"opportunity_to_observe_score": 0.3}`.
- **Why:** it gives the planner (Module 2), the RL agent (Module 4) and the hearing (Module 5) one
  shared, data-driven way to model "a witness changed their story".

### `class Witness`
- **Fields:**
  - `reliability_score`: competence, used by the CSP.
  - `hidden_knowledge`: the only text a witness agent may speak from.
  - `bias_score`: used by the Bayesian model.
  - `side`: who calls the witness.
  - `statement`: plain-text input for the NLU.
  - `concessions`: a list of `Concession`.
  - `appears_in_court`: `False` for the anonymous tipster.
- **Syntax:** `concessions: List[Concession] = field(default_factory=list)` gives each witness its own list.

### `class Evidence`
- **Fields, in groups:**
  - *Identity and logic:* `id`, `type`, `description`, `supports_fact`, `contradicts_fact`.
  - *Source:* `source_witness_id` or `custodian`.
  - *Reliability inputs:* `authenticity_score`, `time_elapsed_days`, `opportunity_to_observe_score`, `impeached`.
  - *Admissibility inputs:* `first_hand`, `privileged`, `lawfully_obtained`, `disclosed_before_hearing`, `has_certificate`.
  - *Outputs written by the judge:* `is_admissible`, `exclusion_reason`.
  - *Timeline data:* `event_time`, `location`, `subject`.
  - *Side and persuasion:* `offered_by`, `persuasiveness_score`.
- **Why so many fields:** each constraint and factor the brief names needs a concrete input. Keeping
  them on the item means every module reads the same values.

### `class Fact`
- `prior_probability` and `current_probability` (both 0.5 at the start).
- `exclusive_group`: facts with the same group name are mutually exclusive outcomes of one variable
  (`f_present` and `f_remote` share `g_location`).

### `class Precedent`
- One retrieved authority: `kind` (`"statute"` or `"case"`), `citation`, `text`,
  `relevance` (0 to 1) and `source` (`"chroma"` or `"local"`).

### `class Argument`
- **Fields:**
  - `supported_by_evidence_ids`: the evidence the argument relies on.
  - `fact_ids`: the facts that must all hold.
  - `legal_issue`: the retrieval query.
  - `retrieved` and `supported_by_precedents`: filled by retrieval.
  - `legal_certainty_score`: filled by Module 3.
  - `counters_detected`: filled by `detect_counters`.
  - `counters_argument_id`: the old hand-typed field, kept so old code still loads.

### `class FictionalDispute`
Holds everything: lists of facts, witnesses, evidence and arguments, plus the `parties` dictionary.

**`evidence_by_id`, `fact_by_id`, `witness_by_id`**
- **What:** look an item up by its id.
- **How:** `return next(e for e in self.evidence if e.id == ev_id)`. This returns the first match;
  see A.9 for `next` with a generator.
- **Note:** if the id does not exist, `next` raises `StopIteration`. That is intended, because
  asking for a missing id is a bug.

**`argument_facts(self, arg, admissible_only=True)`**
- **What:** the list of distinct facts an argument relies on. This fixes B8 (double counting).
- **How:**
  - If `arg.fact_ids` was given, return it with duplicates removed: `list(dict.fromkeys(arg.fact_ids))` (A.9).
  - Otherwise walk the argument's evidence, skip inadmissible items when asked, and collect each
    `supports_fact` once (`if ev.supports_fact and ev.supports_fact not in out`).

**`generate_mermaid_graph(self)`**
- **What:** text in the Mermaid diagram language that draws the case.
- **How:**
  - Builds a list `lines` and appends one line per node or edge, then returns `"\n".join(lines)`.
  - Witness borders are green when reliability is above 0.7, otherwise red.
  - Admissible evidence is drawn as `[[box]]`, excluded evidence as `((circle))`. The shape is
    chosen with a conditional expression:
    `("[[", "]]") if e.is_admissible else ("((", "))")`, unpacked into `shape_start, shape_end`.
  - Facts show their current probability (`{f.current_probability:.0%}`).
  - Arrows are drawn for *Provides*, *supports*, *contradicts*, *Supports* (evidence to argument) and *counters*.
- **Syntax:**
  - The inner `def label(text)` is a *nested function*, defined inside the method and used only there.
    It swaps `"` for `'` so that labels do not break Mermaid.
  - `{{` inside an f-string produces a literal `{`. Mermaid uses `{...}` for diamond-shaped nodes,
    so `f'{{"{a.side}: ..."}}'` writes `{"Plaintiff: ..."}`.

---

## Part C. `case_loader.py`: reading the case file

**Purpose.** It turns `cases/novatech_leak.json` into dataclass objects, so that every module starts
from the same case (fix A4).

### `DEFAULT_CASE`
`Path(__file__).resolve().parents[2] / "cases" / "novatech_leak.json"`
- `__file__` is this file's path.
- `.resolve()` makes it absolute.
- `.parents[2]` goes up two folders (`simulator` → `src` → the project folder).
- `/` joins path parts.

The result is the case path wherever you run Python from.

### `dispute_from_dict(data: dict)`
- **What:** builds a `FictionalDispute` from a dictionary that has already been read from JSON.
- **How:**
  1. `facts = [Fact(**f) for f in data.get("facts", [])]`: `**f` passes the JSON keys as named
     arguments (A.9), so a JSON key must match a field name exactly.
  2. Witnesses: copy each dictionary (`w = dict(w)`, so the input is not modified), turn its
     concessions into `Concession` objects, then build the `Witness(**w)`.
  3. `Evidence(is_admissible=True, **e)`: every item starts admissible. The judge decides later.
  4. `Argument(supported_by_precedents=[], **a)`: retrieval fills the precedents later.
- **Syntax:** `data.get("facts", [])` returns an empty list if the key is missing (A.10).

### `load_case(path=DEFAULT_CASE)`
- **What:** opens the JSON file and returns a **fresh** dispute object. It is called again whenever a
  module needs an untouched copy.
- **How:** `with Path(path).open(encoding="utf-8") as fh:` then `dispute_from_dict(json.load(fh))`.
- **Note:** a file saved "UTF-8 with BOM" fails here with `JSONDecodeError: Unexpected UTF-8 BOM`.

---

## Part D. `judge_agent.py`: admissibility CSP (Module 1)

**Purpose.** It decides whether each item of evidence may be heard. The task is modelled as a
constraint satisfaction problem: each item is a variable with domain {admit, exclude}, and admit is
allowed only if every constraint holds.

### `PRIVILEGE_KEYWORDS`
Words that mark a document as a lawyer's communication. It is the fallback when `privileged` was not set.

### `class AdmissibilityCSP`

**`__init__(self, dispute, bias_threshold=None)`**
- Stores the dispute.
- Builds `self.witness_map = {w.id: w for w in dispute.witnesses}`, a dictionary for fast lookup (A.8).
- Builds `self.constraints`, a **list of (name, function) pairs**:

  ```python
  self.constraints = [("Relevance", self._constraint_relevance), ("Source", self._constraint_source), ...]
  ```

  `self._constraint_relevance` without brackets is the method *itself*, not a call. Storing
  functions in a list lets `failed_constraints` loop over them generically.
- If `bias_threshold` is given, it appends a bias constraint (an experiment option; fix B11).

**The constraint methods.** Each takes an `Evidence` and returns `True` if the rule holds.
The leading `_` in each name is a convention meaning "internal, not for outside use".

| Method | Rule |
|---|---|
| `_constraint_relevance` | `bool(ev.supports_fact or ev.contradicts_fact)`: `or` returns the first non-empty value, and `bool()` turns it into True/False |
| `_constraint_source` | testimony needs `source_witness_id`; other types need a witness or a `custodian` |
| `_constraint_authenticity` | for `Digital`, `Physical` and `Document`: `authenticity_score >= 0.4` |
| `_constraint_certificate` | `Digital` and `Document` items need `has_certificate` (BSA s.63) |
| `_constraint_hearsay` | testimony must be `first_hand` |
| `_constraint_competence` | a testifying witness needs `reliability_score >= 0.3` |
| `_constraint_privilege` | fails if `ev.privileged`, or if a document's description contains a privilege keyword: `any(kw in ev.description.lower() for kw in PRIVILEGE_KEYWORDS)` |
| `_constraint_procedure` | `ev.lawfully_obtained and ev.disclosed_before_hearing` |
| `_constraint_bias` | only when turned on: testimony fails if the witness's bias is above the threshold |

**`failed_constraints(self, ev)`**
- **What:** the names of every constraint the item breaks.
- **How:** `[name for name, check in self.constraints if not check(ev)]`. It unpacks each
  (name, function) pair and calls the function.

**`evaluate_evidence(self)`**
- **Returns:** `{evidence_id: (True/False, reason)}`. The reason is `"Passes all constraints."` or
  `"Failed Authenticity, Electronic-record certificate"`.

### `class JudgeAgent`

**`preside_over_admissibility(self, dispute, verbose=True)`**
- Runs the CSP and writes `ev.is_admissible` and `ev.exclusion_reason` onto every item.
- Prints `ADMITTED` or `REJECTED` lines when `verbose`.
- Returns the verdicts.

**`rule_on_objection(self, dispute, ev)`**
- **Returns:** `(sustained, grounds)`. An objection is sustained exactly when the CSP finds grounds:
  `return bool(grounds), grounds`.
- **Used by:** the hearing (Part M).

---

## Part E. `adversarial_search.py`: categories, counters, minimax (Module 1)

### `SCORE_DECIMALS = 6`
Scores are rounded to 6 decimals, so floating-point noise cannot decide a tie (fix B9).

### `categorize_evidence(dispute, verbose=True)`
- **What:** sorts the evidence into the brief's "persuasive vs admissible" categories.
- **How:**
  1. Runs the CSP and writes `is_admissible` onto each item.
  2. `is_persuasive = ev.persuasiveness_score >= 0.7`.
  3. An `if / elif / else` chain places each id in one of four lists inside a dictionary:
     golden (both), weak (admissible only), tragic (persuasive only) or junk (neither).
- **Returns:** the `buckets` dictionary, e.g. `{"golden": [...], "weak": [...], ...}`.

### `_fact_leaning(dispute, ev)`
- **What:** the (variable, favoured outcome) pairs an item pushes towards. It mirrors the Bayesian
  model's logic in a small form.
- **How:**
  - Builds `groups` (exclusive group → its facts) with `setdefault` (A.10).
  - "Supports f" means it favours f.
  - "Contradicts f" means it favours f's rival if there is exactly one, otherwise `"not:f"`.
  - The `if all(v != var for v, _ in out)` check ensures each variable is counted once. The `_`
    is a name for a value you do not need.

### `detect_counters(dispute)`
- **What:** works out which arguments attack which, instead of having them typed by hand (fix B10).
- **How:**
  1. `needs[arg.id]` maps each variable the argument depends on to the outcome it needs.
  2. For each argument A, the set `pushes` holds what A's admissible evidence pushes towards.
     `pushes.update(...)` adds several items to a set.
  3. A counters every argument B on the other side that needs a different outcome on any variable A pushes.
  4. The result is written to `a.counters_detected` and also returned.
- **On the case:** d1 pushes the location towards "remote" and p1 needs "present", so d1 counters
  p1. The reverse also holds.

### `class LegalMinimax`

**`__init__(self, dispute, scoring="persuasion")`**
- `scoring` picks how an argument's strength is measured: `"persuasion"` or `"belief"` (see `_arg_strength`).
- Builds `ev_map`.
- Keeps only arguments with at least one admissible item:
  `any(self.ev_map[e_id].is_admissible for e_id in ...)`.
- Calls `detect_counters`.
- `nodes_expanded` counts calls, which is useful for showing how much alpha-beta pruning saves.

**`_arg_strength(self, arg)`**
- *persuasion:* the sum of the persuasiveness of the argument's **admissible** evidence (a generator inside `sum`).
- *belief:* `argument_factual_confidence(...) × arg.legal_certainty_score`. This is the probability
  that all the argument's facts hold, times how clearly the law applies.
- The import of `argument_factual_confidence` sits **inside** the function. `bayesian_model` does not
  import this file, but a local import keeps the two modules loosely coupled.
- The hearing uses belief scoring on the beliefs the lawyers anticipate from all disclosed admissible evidence.

**`evaluate_state(self, p_played, d_played)`**
- **What:** the heuristic score of a courtroom position. Positive favours the plaintiff.
- **How:**
  - Add each plaintiff argument's strength.
  - Subtract each defence argument's strength, doubled when it counters a plaintiff argument
    already played: `if set(arg.counters_detected) & p_ids:` (set intersection, A.10).
  - `round(score, SCORE_DECIMALS)`.

**`_tie_key(self, arg)`**
- `(-arg.legal_certainty_score, arg.id)`: a tuple used as a sort key.
- Python compares tuples element by element. The minus sign makes higher certainty sort first;
  the id breaks any remaining tie.

**`minimax(self, p_played, d_played, remaining_args, depth, is_maximizing, alpha, beta)`**
- **What:** recursive minimax with alpha-beta pruning.
- **Returns:** `(best score, best move)`.
- **How:**
  1. *Terminal test:* when `depth == 0` or no arguments remain, return the evaluation and no move.
  2. `moves` = this side's remaining arguments, sorted by `_tie_key`.
  3. If this side has no moves, it *passes*: recurse with `not is_maximizing` and one less depth.
  4. Otherwise try each move:
     - Build the new state (`p_played + [move]` makes a **new** list, so the caller's list is unchanged).
     - Recurse, alternating `is_maximizing`.
     - Keep the best score. `score > best` is a *strict* comparison, so on a tie the earlier move in
       sorted order is kept, which is what makes the result deterministic.
     - Update `alpha` (maximiser) or `beta` (minimiser).
     - `if beta <= alpha: break` is the alpha-beta cut-off: the opponent would never allow this
       line, so the remaining moves need not be searched.
- **Syntax:** `float('-inf')` and `float('inf')` are minus and plus infinity, the starting values for
  max and min.

**`principal_variation(self, depth, first_mover_maximizing=True)`**
- **What:** the whole expected exchange (e.g. p1 → d1 → p3), not only the first move.
- **How:** repeatedly call `minimax` from the current position with decreasing depth, play the
  returned move, remove it from `rem` and switch sides.

### `if __name__ == "__main__":` demo
Loads the shared case, categorises the evidence, prints the valid arguments and detected counters,
and prints the principal variation at depths 2 and 3.

---

## Part F. `dispute_graph.py`: graph and timeline search (Module 1)

**Purpose.** It represents the case as a graph and *searches* it (fix A7). Before this file, the graph
was only drawn.

### `TRAVEL_MINUTES = 30`
Two sightings of one person in different places less than 30 minutes apart are treated as conflicting.

### `class DisputeGraph`

**`__init__`**
- `self.nodes` maps each node id to its kind (`"witness"`, `"evidence"`, ...).
- `self.edges` is an *adjacency list*: each node maps to a list of `(neighbour, relation)` pairs.
- Calls `_build()`.

**`_add_edge(self, a, b, rel)`**
Adds `a → b` with relation `rel`, and `b → a` with `"inverse:" + rel`, so search can follow links in
both directions. Uses `setdefault(a, []).append(...)` (A.10).

**`_build(self)`**
- Adds the nodes, then the edges:
  - *provides* (witness → evidence)
  - *supports* and *contradicts* (evidence → fact)
  - *excludes* between facts in the same group
  - *used_by* (evidence → argument)
  - *needs* (argument → fact)
  - *counters* (argument → argument)
  - *cites* (argument → authority)
- The loop `for i, a in enumerate(members): for b in members[i + 1:]:` visits each **pair** once.
  `members[i + 1:]` is a *slice*: all items after position i.

**`neighbours(self, node)`**
`self.edges.get(node, [])` returns an empty list for unknown nodes.

**`shortest_path(self, start, goal, skip_inadmissible=False)`**
- **What:** breadth-first search for the shortest chain from `start` to `goal`.
- **Returns:** a list of `(node, relation used)` steps, or `None`.
- **How:**
  - The queue holds `(node, path_so_far)`.
  - `popleft()` takes the oldest entry; this first-in-first-out order is what makes it
    *breadth*-first, and therefore shortest.
  - `seen` stops the search from revisiting nodes.
  - `skip_inadmissible` treats excluded evidence as a wall.
- **Example:** `w_karan → e_alibi → f_present → p1`.

**`evidence_for_fact(self, fact_id, admissible_only=True)`**
- **Returns:** `{"supports": [...], "contradicts": [...]}`.
- Evidence that *supports a rival* outcome (found through the `excludes` edges) is also listed as
  contradicting. For example, the VPN log supports "remote", so it counts against "present".

**`reachable(self, start, kinds, max_hops=3)`**
A level-by-level expansion that collects nodes of the given kinds within `max_hops` steps. For
example, `reachable("w_karan", ("argument",))` shows which arguments a witness can affect.

### Time helpers

| Function | What it does |
|---|---|
| `_minutes("23:40")` | returns `23 * 60 + 40 = 1420`; `h, m = hhmm.strip().split(":")` unpacks the two parts |
| `_window(ev)` | turns `"23:38-23:52"` into `(1418, 1432)`. A single time becomes `(t, t)`. If the end is before the start (crossing midnight, like `20:00-06:00`), it adds `24 * 60` to the end |
| `_gap(a, b)` | minutes between two windows, or 0 if they overlap |

### `timeline_conflicts(dispute, admissible_only=True)`
- **What:** pairs of items that place the same `subject` in different `location`s with a gap under `TRAVEL_MINUTES`.
- **How:** a double loop over pairs (as in `_build`), skipping pairs with a different subject or the same location.
- **Returns:** a list of dictionaries with `a`, `b`, `subject`, `gap_minutes` and `where`.
- **On the case:** the VPN log against the guard (8 minutes), and the guard against the alibi (0, overlapping).

### `events_near(dispute, hhmm, minutes=15)`
The evidence ids whose time window lies within `minutes` of a time, sorted by start time. It builds
`(start, id)` pairs, sorts them, and returns only the ids.

---

## Part G. `bayesian_model.py`: belief under uncertainty (Module 3)

**Purpose.** It works out how likely each fact is, given the admissible evidence and how reliable
each item is. It also measures *legal* certainty separately and combines the two into a confidence
figure for each argument.

### Constants

| Name | Value | Meaning |
|---|---|---|
| `P_E_GIVEN_TRUE` / `P_E_GIVEN_FALSE` | 0.8 / 0.2 | how likely a perfectly reliable supporting item is if the fact is true / false |
| `DECAY_CONSTANT` | 0.005 | memory fades: e^(−0.005 × days) |
| `IMPEACHMENT_FACTOR` | 0.5 | weight multiplier after a successful cross-examination |
| `CORROBORATION_BONUS` | 0.10 | +10% weight per independent agreeing item |
| `CONTRADICTION_PENALTY` | 0.20 | −20% weight per contradicting item |

Writing these as named constants in capital letters (a Python convention) keeps the "magic numbers"
in one visible place, so they can be explained in the report and tuned.

### `class BayesianBeliefNetwork`

**`__init__(self, dispute, admissible_only=True, evidence_ids=None)`**
- `admissible_only=True` is fix B1: excluded evidence is ignored by default.
- `evidence_ids` is the court record so far. `None` means "all the evidence in the case"; an empty
  list means "nothing heard yet" (the hearing starts this way).
- `self.trace` stores the step-by-step updates for printing, and `self.history` stores what each
  `introduce_evidence` call changed.
- **Syntax:** `list(evidence_ids) if evidence_ids is not None else None` is a conditional expression.
  `is not None` is the correct way to test for `None`.

**`pool(self)`**
- **Returns:** the evidence items currently counted.
- If there is a record, the items are kept **in the order they were heard**:
  `order = {e_id: i for i, e_id in enumerate(self.heard)}`, then `sorted(..., key=lambda e: order[e.id])`.
- If `admissible_only`, excluded items are filtered out.

**`variables(self)`**
- **Returns:** `{variable: [outcome facts]}`. A lone fact becomes a variable with one outcome; facts
  sharing an `exclusive_group` become one variable with several outcomes. This is fix B5.
- **Syntax:** `key = f.exclusive_group or f.id` uses the group name if there is one, otherwise the fact id.

**`_var_of(self, fact_id)`**
The variable a fact belongs to, or `None` if the id is unknown.

**`effects(self, ev)`**
- **Returns:** `{variable: (outcome, +1 or −1)}`. `+1` means the item favours that outcome; `−1`
  means it disfavours it.
- **Key rule:** there is only **one effect per variable**. The VPN log supports `f_remote` *and*
  contradicts `f_present`; both describe the same variable, so it is counted once
  (`if var not in out`). Without this, it would be double-counted.

**`_leaning(self, ev, var)`**
- **What:** which outcome an item pushes towards, so two items can be compared to see whether they agree.
- For a two-outcome variable, "−1 on present" means "leans remote". For a lone fact, `"not:" + id`.

**`_origin(ev)`, a `@staticmethod`**
- **What:** where an item really comes from, used to judge *independence*.
- Testimony comes from its witness. Any other item is its own origin, so the CCTV counts as
  independent of Meena's testimony even though Meena handed it over.

**`base_reliability(self, ev)`**
- **Formula:** authenticity × (1 − bias, **testimony only**, fix B7) × opportunity × e^(−k × days) × (0.5 if impeached).
- `max(0.0, min(1.0, x))` clamps the result to the range 0 to 1.

**`consistency_factor(self, ev, pool)`**
- **What:** the corroboration and contradiction adjustment from the brief (fix A9). It applies to
  testimony only.
- **How:**
  - For each variable the item affects, compare it with every other item in the pool from a
    **different origin**, counting `agree` and `disagree`.
  - `physical_backing |= other.type != "Testimony"` uses `|=` ("or-equals"): it becomes True as
    soon as one agreeing item is not testimony.
  - `factor = 1 + 0.10 × min(agree, 3)`.
  - If there is disagreement and no record backs the witness, multiply by `1 − 0.20 × min(disagree, 2)`.

**`calculate_evidence_reliability(self, ev, pool=None)`**
`base_reliability × consistency_factor`, clamped. If no pool is given, the current `pool()` is used.

**`likelihood_ratio(reliability)`, a `@staticmethod`**
- **Formula:** LR = (0.5 + 0.3r) / (0.5 − 0.3r).
- At r = 1 this is 0.8 / 0.2 = 4. At r = 0 it is 1, which changes nothing. Unreliable evidence
  therefore moves belief smoothly less.

**`compute(self)`**
- **What:** the main inference. It returns `{fact: posterior}` **without changing** the facts.
- **How, for each variable:**
  1. Start with *weights* equal to the priors. A lone fact gets `{fact: p, "not": 1 − p}`; a group
     gets its normalised priors.
  2. For each item in the pool that affects this variable: compute its reliability r and LR, then
     multiply the favoured outcome's weight by LR, or divide the disfavoured outcome's weight by LR.
     Multiplying odds by a likelihood ratio is Bayes' rule in odds form.
  3. After each step, normalise (`z = sum(weights.values())`) and save a snapshot to `self.trace`.
  4. The final posterior of each outcome is its weight divided by the total. Because of that
     normalisation, outcomes in a group always sum to 1.

**`update_beliefs(self, verbose=True)`**
Calls `compute()`, writes `current_probability` onto each `Fact`, and prints the trace when asked.
Example line: `+ e_vpn (supports) | Reliability: 0.77 | f_present=26.8%, f_remote=73.2%`.

**`introduce_evidence(self, ev_id, verbose=True)`**
- **What:** adds one item to the record and reports what moved (fix A10, the "introduce new
  evidence" step from the brief).
- **How:** compute the beliefs before; append the id to `self.heard`; recompute; then
  `moved = {f: (before[f], after[f]) for f in after if abs(after[f] - before[f]) > 1e-9}`. The
  `1e-9` (0.000000001) ignores tiny rounding differences.
- **Returns:** `{fact: (before, after)}`. An excluded item returns `{}`, because it is not counted.

**`refresh(self)`**
Recomputes after something about the existing items changed, such as an impeachment or a concession.

### `class LegalUncertaintyEvaluator`

Legal uncertainty answers "does the rule apply?", which is a different question from "did it happen?".

- **Class attributes** (shared by every object of the class):
  - `AUTHORITY_WEIGHT = {"statute": 0.9, "case": 0.8}`
  - `MIN_RELEVANCE = 0.25`
  - `CAP = 0.95`

**`certainty_from_retrieval(self, arg)`**
- **What:** fix A11.
- **How:**
  - Keep only the authorities with relevance ≥ 0.25 and sort them, strongest first.
  - Apply a *noisy-OR*: `miss *= 1 − weight × relevance × (1 if first else 0.5)`, then `certainty = 1 − miss`.
  - Read it as "the probability that at least one authority establishes the rule". Extra weak hits
    count half, so piling up loosely related results cannot make a rule look settled.
- **Returns:** `(certainty, label)`, for example `(0.677, "Arguable rule (Moderate)")`.

**`certainty_from_count(arg)`, a `@staticmethod`**
The original rule (0, 1, 2 or 3+ precedents give 10%, 40%, 70% or 95%), kept as a fallback when
nothing has been retrieved.

**`evaluate_arguments(self, verbose=True)`**
Writes `legal_certainty_score` onto every argument, using retrieval when available and the count rule otherwise.

### `argument_factual_confidence(dispute, arg)`
- **What:** the probability that **all** the facts the argument needs are true. This is the product of
  their probabilities, because the claim is a conjunction (fix B8 replaces the old average).
- If two needed facts are rivals in one group, the result is 0, since both cannot be true.

### `playable_arguments(dispute)`
- **Returns:** `(ok, dropped)`. An argument stays in play only if at least one of its items is
  admissible (fix B4).

### `generate_confidence_report(dispute, verbose=True, all_evidence_probs=None)`
- **What:** one row per argument: legal certainty, factual confidence and their product, the total.
  Excluded arguments are listed separately.
- If `all_evidence_probs` is passed, each row also gets `factual_with_excluded`. That is the "what if
  excluded evidence counted" comparison column (fix B1).
- **Returns:** a list of dictionaries, which `main.py` turns into tables.

---

## Part H. `planner.py`: planning and re-planning (Module 2)

**Purpose.** It treats the investigation and the hearing as a planning problem: actions with
preconditions and effects, searched to reach a goal. It re-plans when events change the situation.

### Constants and `other_side(side)`
- `DEFAULT_THRESHOLD = 0.7` is the belief needed to count a fact as established.
- `IMPEACHMENT_BIAS = 0.5` and `IMPEACHMENT_OPPORTUNITY = 0.6` are the grounds for cross-examination.
- `other_side("Plaintiff")` returns `"Defendant"`, and the reverse.

### `class PlanState`, `@dataclass(frozen=True)`
- **What:** a snapshot of everything done so far.
- **Fields:** each is a `frozenset` (A.10): `interviewed_witnesses`, `collected_evidence`,
  `verified_evidence`, `presented_exhibits`, `established_facts`, `timestamps_verified`, `objected`,
  `cross_examined`, `clarified`, `precedents_checked`, `arguments_made`.
- **Why frozen:** search must remember visited states in a `set`, and only hashable (unchangeable)
  objects can go in one. Every action therefore returns a **new** state instead of editing the old one.
- **`add(self, field_name, item)`**
  - `replace(self, **{field_name: getattr(self, field_name) | {item}})`.
  - `getattr(obj, "name")` reads a field whose name is held in a string.
  - `| {item}` makes a new set with the item added.
  - `**{...}` passes the result as a named argument (A.9).
  - `replace` builds the new frozen state (A.4).

### `class CourtBelief`: the link from Module 2 to Module 3 (fix B3)

**`__init__`**
- `ruled_out` is the set of items the judge has excluded during execution (from events).
- `_cache` is a dictionary that memoises posteriors per state.

**`invalidate(self)`**
Clears the cache after an event, because the beliefs may have changed.

**`record(self, state)`**
What the court has heard in this state: our presented exhibits, plus **all** the other side's items
except those we objected to, minus anything ruled out.

**`_adjusted(self, ev, state)`**
- **What:** a copy of a testimony item as it would look after this state's cross-examinations and
  clarifications (impeached, plus any concession changes).
- **How:** it uses `replace(ev, **changes)`, so the real case objects are not modified. This matters
  because search explores many hypothetical states.

**`posteriors(self, state)`**
- The cache key is `(frozenset(record), cross_examined, clarified)`.
- On a cache miss it builds `view = replace(self.dispute, evidence=[adjusted items])`, a shallow copy
  of the dispute with the adjusted evidence, and runs
  `BayesianBeliefNetwork(view, admissible_only=False, evidence_ids=record).compute()`.
- `admissible_only=False` is used because the record already decides what counts: inadmissible
  opponent items stay until we object to them.

### `class Action`, the base class (A.5)
- `name` and `cost` are stored on the object.
- `check_preconditions` and `apply_effects` must be overridden by each action.
- `__repr__` returns the name, so a plan prints as `[InterviewWitness(w_it), ...]`.

### The action classes

Each has an `__init__` that stores its target and builds a readable name with
`super().__init__(f"...")`, a `check_preconditions` that returns True or False, and an
`apply_effects` that returns a new `PlanState`.

| Class | Precondition | Effect |
|---|---|---|
| `InterviewWitness(w)` | not yet interviewed | adds the witness, and collects all their items (`{ev.id for ev in ... if ev.source_witness_id == w}`) |
| `ObtainRecord(e)` | not collected | collects a custodian record |
| `VerifyEvidence(e)` | collected and not verified | verified |
| `VerifyTimestamp(e)` | verified | timestamp checked |
| `PresentExhibit(e, admissible, digital)` | verified, admissible, not ruled out, and timestamp checked if digital | presented |
| `RaiseObjection(e, grounds)` | not yet objected | removed from the record (only generated for items the CSP excludes) |
| `CrossExamine(w, ground)` | not yet done | impeaches the witness's testimony; "cross" concessions apply |
| `RequestClarification(w)` | not yet done | "clarify" concessions apply |
| `CheckPrecedent(a)` | not yet done | precedent checked |
| `MakeArgument(a, facts, counters)` | precedent checked and all facts established | argument made; its name becomes `Counterargument(...)` when it counters something |
| `EstablishFact(f)` | a presented exhibit supports f **and** `planner.belief.posteriors(state)[f] >= planner.threshold` | established |

The `EstablishFact` precondition is the fix for B3. One exhibit is no longer enough: the court's
belief, including the other side's contradicting evidence, must reach the threshold.

### `class Goal`, `@dataclass(frozen=True)`
- `kind` is `"establish"`, `"prevent"` or `"argue"`; `target` is a fact or argument id.
- `__str__` prints `Establish(f_access)`, `PreventProof(f_leak)` or `Argue(p1)`, using a dictionary
  lookup with `[self.kind]`.

### `class LegalPlanner`

**`__init__(self, dispute, side="Plaintiff", threshold=0.7, verbose=True)`**
Stores the settings, creates a `CourtBelief`, runs the CSP once and keeps `admissibility_map`.

**`_variable_facts`, `_goal_facts`, `_relevant_evidence`**
- These narrow the search to what matters: the goal's facts, their rival outcomes, and the evidence
  on those facts.
- **Why:** with every action for every item the state space grows exponentially. Focusing on the
  relevant ones keeps breadth-first search fast (well under a second here).

**`_generate_all_possible_actions(self, goal)`**
Builds the action list:
- interviews of the witnesses who hold our items;
- obtain, verify, verify-timestamp and present actions for our items;
- an objection for each opponent item **with CSP grounds** (`self.csp.failed_constraints(ev)`);
- cross-examination of opposing witnesses whose testimony is on the record and who have a ground;
- clarification requests where a "clarify" concession exists;
- `EstablishFact` for the goal's facts;
- `CheckPrecedent` and `MakeArgument` for `argue` goals.

**`goal_reached(self, state, goal)`**
- *establish*: the fact is in `established_facts`.
- *argue*: the argument is in `arguments_made`.
- *prevent*: the court's belief is below the threshold.

**`find_plan(self, target, start_state=None, max_states=200000)`**
- **What:** breadth-first search (the same pattern as F's `shortest_path`, but over states instead
  of graph nodes).
- **How:**
  1. `goal = target if isinstance(target, Goal) else Goal("establish", target)`, so callers may
     pass just a fact id.
  2. The queue holds `(state, plan)`, and a `visited` set prevents loops.
  3. For each dequeued state: record the best belief seen in `best_seen`, so we can report "best
     reachable 60.2%"; return the plan if the goal is reached; otherwise apply every action whose
     preconditions hold and enqueue each unseen new state with `plan + [action]`.
  4. `max_states` is a safety limit.
- **Returns:** a list of actions (possibly empty, if the goal already holds) or `None`.
- `start_state` lets re-planning start from where execution currently is (fix A5).

**`execute_with_replanning(self, goal, events, fallback_goals=None, max_steps=30)`**
- **What:** carries out a plan one step at a time and reacts to events.
- `events` is a dictionary `{step number: PlanEvent}`, e.g. `{3: WitnessChangesStory("w_guard", "clarify")}`.
- **Loop:**
  - No plan: report it as not achievable and move to the next fallback goal (`goals.pop(0)` takes
    the first one).
  - Empty plan: the goal is reached.
  - Otherwise take the next action (`plan.pop(0)`). If its preconditions no longer hold, re-plan.
    If they do, apply it and log the belief.
  - If an event is scheduled at this step: apply it, clear the cache (`invalidate()`), and re-plan
    from the current state.
- **Returns:** a list of log lines (shown in `results.md`).

### Events
- `PlanEvent` is the base class, with `describe` and `apply`.
- `EvidenceRuledInadmissible(e, reason).apply` marks the item inadmissible everywhere, including
  `ruled_out`, so it leaves the court record.
- `WitnessChangesStory(w, trigger).apply` writes the witness's matching concession changes into the
  real evidence with `setattr(ev, k, v)`. This is the opposite of `getattr`: it sets a field named by a string.

---

## Part I. `rl_agent.py`: the learning investigator (Module 4)

**Purpose.** It trains an agent that learns, by trial and error, which investigation steps are worth taking.

### Reward constants
`STEP_COST`, `INTERVIEW_COST`, `INSPECT_COST`, `CONTRADICTION_COST`, `LEGAL_COST`,
`REDUNDANT_PENALTY`, `INVALID_PENALTY`, `INADMISSIBLE_PENALTY`, `CONCLUDE_SCALE` and `LEGAL_BONUS`.
Values are in section 6.9 of `ARCHITECTURE.md`. Naming them makes the reward design readable and
easy to change.

### `class InvestigationEnv`: the environment

**`__init__(..., target_fact_id, objective="advocate", legal_lookup=None, side="Plaintiff", baseline=None)`**
- Runs the CSP and writes admissibility onto the items. This is needed for fix B2.
- `self._originals` saves each item's original `(opportunity, impeached)`, so `reset()` can undo
  what `InvestigateContradiction` changed.
- `self._variable` holds the target and its rivals.
- `self.relevant_args` holds the arguments that need the target.
- `self.actions` lists every action string: `"Interview_w_it"`, `"Inspect_e_logs"`,
  `"InvestigateContradiction_f_present"`, `"ExamineLegalIssue_p1"` and `"Conclude"`.
- `legal_lookup` is a *function passed in as a value* (`Callable[[str], float]`, A.2). It returns
  an argument's legal certainty, so the environment does not need to know about retrieval.
- `baseline` switches on court-investigator mode, where the record starts from everything already admitted.

**`reset(self)`**
Clears what has been done, restores the saved evidence values, resets the probabilities, computes
the starting belief, and returns the starting state. Every episode begins here.

**`_get_state(self)`**
The state as a string, e.g. `W:[w_it]_E:[e_logs]_C0L`. A string is used so it can be a dictionary
key in the Q-table.

**`_value(self, p)`**
*Advocate* values P itself; *neutral* values `abs(p - 0.5)`, the distance from a coin flip.

**`record(self)`**
- **What:** the evidence the court will see.
- In baseline mode: the baseline plus the inspected items. Otherwise: the inspected items plus
  **the other side's admissible evidence**.
- **Why:** if the agent were judged only on what it chose to look at, it could score highly by never
  inspecting the VPN log. This change removes that cherry-picking incentive.

**`_recompute(self)` and `_belief_reward(self)`**
- `_recompute` runs the Bayesian network on the record (admissible only).
- `_belief_reward` returns `(value(new) − value(old)) × 100`. This can be negative, so learning bad
  news counts honestly.

**`_conflicting_testimony(self)`**
- The testimony on the target's variable, but only if the record contains items pointing in at
  least two directions.
- **Syntax:** `leanings` is a set; `len(leanings) < 2` means "everything agrees".

**`valid_actions(self)`**
- The actions whose prerequisites hold right now. It is used only to focus exploration; invalid
  actions are still penalised if chosen.
- **Syntax:** `kind, _, target = a.partition("_")` (A.7).

**`step(self, action)`**
- **What:** performs one action. **Returns:** `(next_state, reward, done)`.
- **How:**
  - Start with `-STEP_COST` (fix B6: every action costs something).
  - `Conclude`: `done = True`, plus a smooth reward of `50 × (P − 0.5) / 0.5` (fix B6: no 75% cliff)
    plus `10 × legal certainty`.
  - `action.split("_", 1)` separates the kind from the target. Splitting only once matters because
    ids such as `w_it` contain `_`.
  - *Interview*: cost, or a redundancy penalty.
  - *Inspect*: penalties for repeats, for not having interviewed the source first, or for an item
    with no source. An inadmissible item gets `-INADMISSIBLE_PENALTY` and **no belief gain** (fix B2).
    Otherwise the reward is the belief gain.
  - *InvestigateContradiction*: if there is a conflict and it has not been checked yet, apply the
    conflicting witnesses' concessions and reward the belief change.
  - *ExamineLegalIssue*: records the legal certainty through `legal_lookup`.

### `class QLearningInvestigator`: the learner

**`__init__(self, actions, alpha, gamma, epsilon, epsilon_decay, epsilon_min)`**
- `q_table` is a dictionary of dictionaries: `q_table[state][action]` is the estimated value.
- `alpha` is the learning rate, `gamma` the discount on future reward, and `epsilon` the
  exploration rate, which shrinks over time.

**`get_q_value(self, state, action)`**
Creates a row of zeros the first time a state is seen (*lazy initialisation*).

**`choose_action(self, state, valid=None)`**
- *ε-greedy:* with probability ε, explore by taking a random valid action (`random.choice(valid or self.actions)`).
- Otherwise exploit: take the best known action.

**`best_action(self, state)`**
- `max(self.actions, key=lambda a: (q[a], -self.actions.index(a)))`.
- The tuple key means "highest Q value; on a tie, the action listed first", which makes the result deterministic.

**`learn(self, state, action, reward, next_state, done)`**
- The Q-learning (Bellman) update: Q ← Q + α × (reward + γ × max Q(next) − Q).
- At the end of an episode, `max_next_q = 0`.

**`decay_epsilon(self)`**
Multiplies ε by the decay factor, down to `epsilon_min`, so the agent explores less as it learns.

### `train(env, episodes=3000, max_steps=12, seed=0)`
`random.seed(seed)` makes runs repeatable. Each episode: reset, then choose, step and learn until
done or 12 steps, then decay ε.

### `greedy_rollout(env, agent, max_steps=12)`
Replays the learned policy with no exploration. **Returns:** `(actions taken, total reward, final P)`.
This produces the "learned policy" rows in `results.md`.

---

## Part J. `nlu.py`: statements to evidence (Module 4)

**Purpose.** It reads a witness's plain-English statement and produces the structured fields an
`Evidence` entry needs, so cases do not have to be hand-coded (fix A3).

### Regular expressions in two minutes

The `re` module matches text patterns. The pieces used here:

| Pattern | Meaning |
|---|---|
| `\b` | word boundary, so `\bten\b` matches "ten" but not "often" |
| `\d{1,2}` | one or two digits |
| `\w+` | one or more letters, digits or underscores |
| `\s+` | one or more spaces |
| `(…)` | a *group* you can read back |
| `(?:…)` | a group you do not need to read back |
| `a\|b` | a or b |
| `?` | the previous item is optional (`couldn'?t` matches "couldnt" and "couldn't") |
| `(?<=[.!?])` | *look-behind*: "just after a full stop, question mark or exclamation mark" |
| `(?! …)` | *negative look-ahead*: "not followed by …" |

| Function | Use |
|---|---|
| `re.search(p, s)` | finds the first match, or `None` |
| `re.findall(p, s)` | finds all matches (tuples when the pattern has several groups) |
| `re.split(p, s)` | cuts the text at matches |
| `re.sub(p, r, s)` | replaces matches |
| `re.escape(text)` | makes ordinary text safe to put inside a pattern |

### Constants (top of the file, before `class Claim`)

| Constant | Contents |
|---|---|
| `NUMBER_WORDS` | "one" to "twelve" mapped to 1 to 12 |
| `HEDGES` | a list of `(pattern, score)` pairs, from strongest doubt to weakest: "never saw his face" 0.3, "maybe" 0.4, "I think" 0.5, "fairly sure" 0.7 |
| `HEARSAY` | a pattern for second-hand cues ("someone told me", "apparently") |
| `RECORD_CUES` | a pattern for sentences describing a document or recording ("the log shows", "CCTV") |
| `LEXICON` | extra phrases per keyword, e.g. "office" → "walked in", "entrance". This is a **domain vocabulary** for this kind of case; a new kind of case would need new entries |

### `class Claim`, a dataclass
One analysed sentence: the matched `fact_id`, its `direction`, a match `score`, and the extracted
`persons`, `times`, `days_ago`, `opportunity` (hedge score), `first_hand` and `refers_to_record`.

### `_sentences(text)`
Splits text into sentences with `re.split(r"(?<=[.!?])\s+", text)`: cut at spaces that follow
sentence-ending punctuation, and drop empty pieces.

### `extract_times(sentence, night=True)`
Four passes, each with its own pattern:
1. Digital times such as `23:40` or `23.40`. `f"{int(h):02d}:{m}"` normalises them to `HH:MM`.
2. British "half eleven", meaning 11:30. Because `night=True` (the case happens at night), 12 is
   added, giving 23:30. `% 24` keeps the hour within the day.
3. "11 pm", "eleven o'clock".
4. "around ten" or "about ten". The look-ahead `(?! (?:days|weeks|…))` stops "about ten days" from
   being read as a time.

`list(dict.fromkeys(out))` removes duplicates while keeping order.

### `extract_days_ago(sentence)`
- Matches "two months ago": `m.group(1)` is "two" and `m.group(2)` is "month".
- Converts with a small dictionary of days per unit: `n * {"day": 1, "week": 7, …}[unit]`.

### `_fact_cues(description, names)`
- **What:** the keywords that signal a fact.
- **How:**
  - Take the words of the fact's description longer than three letters, **excluding people's
    names**. "Ravi" appears in every fact, so it cannot tell facts apart.
  - Add the `LEXICON` phrases for any keyword found in those words.

### `class StatementExtractor`

**`__init__(self, dispute, llm=None)`**
- `self.persons` holds the witnesses' first names (`w.name.split(" (")[0]` turns
  "Meena (night guard)" into "Meena") plus the parties' names. This is a set union with `|`.
- `self.accused` is the defendant's name, read from the case.
- `self.fact_cues` holds each fact's cue list.
- `self.rivals` holds each fact's rival outcomes in its exclusive group.

**`_match_fact(self, sentence)`**
- **What:** which fact a sentence is about, and in which direction.
- **How:**
  1. Score each fact: +1 for each multi-word cue found in the sentence, +0.5 for each single word.
     Phrases count more because they are more specific.
  2. `best = max(scores, key=scores.get)` is the fact with the highest score. If the score is 0,
     the sentence is about no fact.
  3. *Negation:* first remove the matched multi-word cues from the sentence. This way the "never"
     in the cue "never went out" (meaning at home) is not read as a denial. Then look for
     not / never / wasn't / didn't in what is left. If one is found, the direction is
     `contradicts`; otherwise `supports`.
- **Returns:** `(fact_id, direction, score)`.

**`extract_sentence(self, sentence)`**
Builds a `Claim`:
- the fact match from `_match_fact`;
- the lowest hedge score among the hedges found (`min(opportunity, value)`);
- the names present;
- times and days from the helpers above;
- `first_hand = not re.search(HEARSAY, low)`;
- `refers_to_record` from `RECORD_CUES`.

**`extract(self, witness)`**
- Runs `extract_sentence` on every sentence of the statement.
- Applies a **simple coreference rule**: a sentence with no fact that contains "it", "he" or "that"
  inherits the previous sentence's fact. So "I think it was Ravi" continues "a man walked in".
  `zip(claims, claims[1:])` walks neighbouring pairs (A.9).
- If an LLM is available, calls `_llm_refine`.

**`_llm_refine(self, witness, claims)`**
- Sends the facts and the sentences to the LLM and asks for a fixed JSON schema.
- A label is kept **only** if it names a real fact id and a valid direction.
- The `try/except (TypeError, KeyError, ValueError, IndexError)` treats any malformed answer as
  "no change", so a bad LLM reply cannot crash the program.

**`draft_testimony(self, witness, case_day_offset=30)`**
- **What:** the `Evidence` entry this statement implies.
- **How:**
  - Keep the claims that name a fact and are not about records, and pick the one with the highest score.
  - If it supports a fact that has exactly one rival, set `contradicts_fact` to the rival.
  - Opportunity is the minimum hedge score across all the claims; `first_hand` holds only if every
    claim is first-hand.
  - The event time is the first time found; the subject is the accused if named.
- **Syntax:** `(fact_id, None) if direction == "supports" else (None, fact_id)` picks one of two
  tuples, and unpacks it into `supports, contradicts`.

### `compare_with_case(dispute, extractor)`
- **What:** for each testimony in the case, compares the NLU draft with the hand-coded values.
- **Checks:**
  - same fact;
  - same contradiction, where "contradicts the only rival" counts as equal (the Bayesian model treats them the same);
  - same hearsay flag;
  - opportunity within 0.21;
  - the age in days, but only when the statement itself gives one.
- **Returns:** one row per item with `ok`, the individual checks and the extracted values.

### `class EvidenceLinker`

**Purpose:** decide which fact *each* evidence item supports or contradicts. This covers records
and documents as well as testimony. A small local LLM can do it, but only within the facts the case
author gave.

**`__init__(self, dispute, llm=None)`**
Keeps a `StatementExtractor` for the rule fallback, the fact list `{id: description}`, the exclusive
groups, and a counter of rejected LLM answers.

**`_complete(self, supports, contradicts)`**
- If a fact has exactly one rival, supporting one means contradicting the other, and the reverse.
- Applying this to both the case file's links and the proposals means equivalent answers compare as equal.

**`_ask_llm(self, ev)`**
- Sends the facts, the exclusive groups, the evidence type and its text (plus the witness's statement
  for testimony) and asks for `{"supports": …, "contradicts": …}` as JSON.
- **Validation:** both values must be `None` or an existing fact id, at least one must be given, and
  they must differ.
- Anything else counts as rejected and returns `None`, so the caller falls back to the rules.
- The `\"` inside the system prompt is an escaped quote: a quote character inside a string that is
  itself in quotes.

**`_ask_rules(self, ev)`**
- For testimony, it reuses `draft_testimony`.
- For other items, it runs `_match_fact` on the description.
- It returns `None` when no cue matches (the memo, for example).

**`propose(self)`**
- For each item: the LLM's answer if it is valid, otherwise the rules' answer, otherwise none.
- **Returns:** one row per item: `case` (the file's links), `proposed`, `source` (`llm`, `rules` or
  `none`) and `agree`.

**`apply(dispute, rows)`, a `@staticmethod`**
Writes the proposed links onto the evidence. Items with no proposal keep the case file's links.
`main.py` calls it only with `--link-evidence`.

---

## Part K. `legal_kb.py`: the knowledge base

**Purpose.** It finds the statutes and cases relevant to an argument (fixes A2, A11, C2, C3).

### Paths and `_STOP`
- `ROOT`, `SUPPLEMENTARY` and `DEFAULT_CHROMA_DIR` are built with `Path(__file__)` (Part C).
- `_STOP` is a set of common words to ignore. `"""…""".split()` splits a long string on whitespace,
  which is a quick way to write a word list.

### `_tokens(text)`
- Turns text into search terms: lower-case words of three letters or more, minus stop words, with
  **light stemming** (strip "ing", "ed", "es" or "s" if at least four letters remain, so
  "downloads" becomes "download").
- **Syntax:** `w[: -len(suffix)]` is a slice that drops the last few characters. The `for … break`
  stops after the first suffix that applies.

### `class LocalRetriever`
- **`__init__`:**
  - Loads `supplementary_authorities.json`.
  - Tokenises each document.
  - Counts in how many documents each word appears (`Counter`) and computes IDF:
    `log((1 + n) / (1 + df)) + 1`. Rare words get higher weight.
  - Pre-computes each document's vector.
- **`_vec(toks)`:**
  - The TF-IDF vector as a dictionary `{word: weight}`, where the term frequency is `1 + log(count)`.
  - The vector is normalised to length 1, so the dot product of two vectors is their cosine similarity.
  - `or 1.0` avoids dividing by zero for an empty vector.
- **`search(query, k=3)`:**
  - The cosine similarity is the sum over shared words of `w * vec.get(t, 0.0)`.
  - Results are sorted, best first (`key=lambda x: -x[0]`), and the top k become `Precedent`s.
  - Relevance is the cosine × `SCALE` (1.5), capped at 1, to sit near embedding scores.

### `class ChromaRetriever`
- **`__init__`:**
  - **Imports LangChain inside the function**. This is a *lazy import*: the simulator still runs
    when the packages are not installed, because this code only executes if `chroma_db` is used.
  - Opens the `legal_corpus` collection with the same embedding model used to build it.
- **`search`:**
  - Calls `similarity_search_with_relevance_scores` and turns each result's metadata into a `Precedent`.
  - Our supplementary summaries carry an `authority_id`, so they keep the same id as in the local
    file and are not duplicated.
  - A statute is recognised by `act_name`; anything else is a Supreme Court case paragraph.

### `class HybridRetriever`
Queries every retriever, merges the results by id (keeping the higher relevance), and returns the top k.

### `get_retriever(chroma_dir=None, verbose=True)`
- Uses the folder from the argument, then `LEGAL_CHROMA_DIR`, then `./chroma_db`.
- If the folder does not exist, or opening it fails for any reason (`except Exception`), it falls
  back to the local file and prints why.

### `retrieve_precedents(dispute, retriever, k=3, verbose=True)`
Writes each argument's `retrieved` list and `supported_by_precedents` citations, using `legal_issue`
as the query (or the claim, if there is no legal issue).

### `authorities_for(retriever, topic, k=2)`
A small helper the hearing uses to find the rule behind an objection, e.g. "privileged communication
advocate lawyer client".

---

## Part L. `llm.py`: local LLM and grounding checks

### `DEFAULT_HOST`, `DEFAULT_MODEL`
`os.environ.get("OLLAMA_HOST", "http://localhost:11434")` reads an environment variable, with a default.

### `class OllamaLLM`
- **`__init__`:** model name, host, timeout, plus the counters `calls` and `rejections`.
- **`name`** is a `@property` (A.6), so it is read as `llm.name`.
- **`available()`:**
  - `GET /api/tags` with `urllib.request.urlopen(..., timeout=3)` lists the installed models.
  - Returns False on a network error or when no models are installed.
  - If the requested model is missing, it switches to the first installed one.
- **`chat_json(system, user, temperature=0.2)`:**
  - Builds the JSON body: model, messages, `"format": "json"` (Ollama then only answers with JSON),
    `"stream": False`, and options with a fixed `seed` so runs repeat.
  - `json.dumps(...).encode()` makes bytes for the HTTP body.
  - Sends `POST /api/chat`, then parses the reply twice: once for the HTTP response, once for the
    model's JSON text.
  - Any failure returns `None` instead of raising an error.

### `get_llm(mode="auto", model=…, verbose=True)`

| Mode | Behaviour |
|---|---|
| `"rule"` | always `None` (templates) |
| `"auto"` | the Ollama client if it is reachable, else `None` |
| `"ollama"` | the client, or a `RuntimeError` with install instructions. `main.py` catches it and prints the message without a traceback |

### Grounding patterns
- `ID_PATTERN` matches anything that looks like a case id: `e_…`, `f_…`, `w_…`, `p_…`, `p1`, `d1`,
  `itact_s…`, `bsa_s…` and `sc_…`.
- `TIME_PATTERN` matches times such as `23:40`.
- `PERCENT_PATTERN` matches percentages such as `74.5%`.

### `ids_in_text(text)`
`set(ID_PATTERN.findall(text))`: every id-like token in a sentence.

### `check_grounding(text, cites, allowed_ids, knowledge=None, draft=None)`
- **What:** the safety gate for every LLM output.
- **Returns:** `(ok, problems)`.
- **Rejected when the output:**
  1. quotes a percentage that is not in the draft. The draft's numbers come from the models, so the
     LLM may not invent or change one;
  2. cites, or mentions in its text, an id that is not in `allowed_ids`;
  3. (witnesses, when `knowledge` is given) states a time that is in neither the witness's knowledge
     nor the draft;
  4. is empty.

---

## Part M. `hearing.py`: the multi-agent hearing (Module 5)

### `GROUND_QUERIES`
Maps each CSP constraint to a retrieval query, so an objection can cite the right rule (Hearsay →
"oral evidence must be direct …", which retrieves BSA s.55).

### `class Utterance`, a dataclass
One line of the transcript: `phase`, `speaker`, `role`, `text`, `cites`, `via_llm`, and `rejected`
(the reasons any LLM attempts were refused).

### `class Agent`

**`__init__(self, name, role, hearing, knowledge=None)`**
`knowledge` is set only for witnesses. It switches on the time check in grounding.

**`say(self, draft, cites, instruction, context, allowed=None)`**
- **What:** the single way any agent speaks.
- **How:**
  1. Start from the grounded `draft` and its `cites`.
  2. If there is an LLM: build a system prompt (role, rules, JSON format) and a user message (task,
     context, draft, allowed ids); allow up to **two attempts**; accept the first output that passes
     `check_grounding`, and otherwise record the problems.
  3. Fall back to the draft if no attempt passed.
  4. Append an `Utterance` to the transcript and print it, marked `(LLM)` or `(template)` when an
     LLM is in use.
- **Why:** the reasoning modules decide *what* is said; the LLM only changes *how* it is said.

### `class Hearing`

**`__init__(self, dispute, retriever, llm=None, threshold=0.7, rl_episodes=3000, verbose=True)`**
- Creates the agents: the judge, two counsel (in a dictionary keyed by side), one agent per witness,
  and the investigator.
- `known_ids` is every valid id (evidence, facts, witnesses, arguments, retrieved authorities). It
  is what grounding allows.
- `self.bayes = BayesianBeliefNetwork(dispute, evidence_ids=[])` starts with nothing heard, so every
  fact is at its prior.
- `_pre_admissible` is the CSP's view before the hearing. Lawyers know the rules of evidence, so
  they plan with it.

**Helpers**

| Method | Role |
|---|---|
| `_phase(name)` | starts a new phase (a heading in the transcript) |
| `_note(text)` | adds a court-record note (belief updates, re-plans) shown in italics |
| `_cite_authority(topic)` | retrieves an authority and adds its id to `known_ids` |
| `_probs()` | current belief per fact |
| `_belief_line(moved)` | formats "P(f) 50.0% -> 74.5%" |
| `_goals_for(side)` | the facts each side needs (plaintiff: its arguments' facts; defence: d1's) |
| `_plan_snapshot(side)` | for each goal, the plan length or "unreachable (best x%)", using a fresh planner |
| `_replan_after(event, side)` | compares the snapshots before and after an event and logs what changed. This is re-planning inside the hearing |

**`tender(self, side, ev, via)`**
1. Counsel tenders the exhibit.
2. If the CSP finds grounds: opposing counsel objects, citing the rule retrieved for the first
   ground; the judge rules (`rule_on_objection`) and sustains, excluding the item and citing the
   same rule. The ruling is recorded in `self.rulings`.
3. Otherwise the item is admitted.
4. In both cases, `bayes.introduce_evidence(ev.id)` is called. An excluded item changes nothing, and
   the note says so.

**`examine(self, side, witness, items)`**
Direct examination: counsel asks an open question about the witness's items; the witness answers
with their statement (only their own evidence ids are allowed as citations); each item is tendered.

**`cross_examine(self, side, witness)`**
- Only for witnesses whose testimony is admitted and on the record.
- **Grounds:** a "clarify" or "cross" concession, bias ≥ 0.5, or an opportunity to observe below 0.6.
  If there are none: "No questions for this witness."
- Counsel asks a question that fits the ground, citing the impeachment rule (BSA s.158).
- If there is a concession, the witness says it and its changes are written into the evidence
  (`setattr`). Otherwise the witness accepts the description but stands by the evidence.
- Bias or a cross concession marks the testimony `impeached`.
- `bayes.refresh()`, a note of what moved, then `_replan_after(...)` for the side that called the witness.

**`opening(self)`**
- The judge opens.
- On a **deep copy** of the case using the pre-hearing admissibility, minimax's principal variation
  (depth 3) gives the plaintiff's lead argument and its follow-up. `copy.deepcopy` makes an
  independent copy, so the minimax view does not change the real case.
- Plaintiff counsel opens with that line and the lead argument's top authority; defence counsel
  opens with d1.
- Each side's starting plans are recorded.

**`case_for(self, side)`**
- Groups the side's items by witness.
- Orders the witnesses by their most persuasive *admissible* item. Multiplying by
  `self._pre_admissible[...]` (True = 1, False = 0) gives inadmissible items no weight.
- Items with no witness (the memo) are tendered through their custodian. An absent witness (the
  tipster) has their statement offered without them.
- Each witness is examined, then cross-examined by the other side.

**`investigate(self)`**
- Finds the unresolved facts (belief between 0.3 and the threshold, with no rival already proven).
- The investigator reports `timeline_conflicts`.
- For each unresolved variable, it trains a *neutral* RL agent on a **sandbox** copy of the case
  (`copy.deepcopy`), starting from everything already admitted (`baseline`), and reports what the
  learned steps would achieve.

**`closing(self)`**
Each counsel names their strongest admitted item and the opposing item that hurt them most (from
`_strength_and_weakness`), plus the factual confidence of each of their arguments. Arguments left
with no admissible evidence are withdrawn.

**`_strength_and_weakness(self, side)`**
Walks `bayes.history`, the record of how each admitted item moved each fact, and finds the
side's own item with the biggest gain and the opponent's item with the biggest loss on the facts
the side needs.

**`judgment(self)`**
- Recomputes legal certainty and the confidence report, then lists the facts that are established
  (at or above the threshold) and unresolved.
- `claim_ok` is True if some plaintiff argument has every needed fact at or above the threshold and
  legal certainty of at least 0.5.
- The judge delivers the findings with citations. `dict.fromkeys` removes duplicate citations.
- **Returns:** a dictionary with the probabilities, arguments, established and unresolved facts,
  verdict, strengths, weaknesses, exclusions and text.

**`adjourned_session(self, items)`** (step 11's "later hearing")
- The judge resumes the hearing.
- The investigator produces each new item, and the CSP rules on it.
- `introduce_evidence` updates the beliefs, and both sides re-plan through `_replan_after`.

**`run(self)`**
- Runs `detect_counters`, then the opening, the plaintiff case, the defence case, the
  investigation, the closing and the judgment.
- If the investigation found `adjourn_items` and the claim is not established, it stores the first
  judgment in `first_result`, runs `adjourned_session`, then runs the closing and judgment again.
- `result["adjourned"]` records whether this happened.

`investigate()` collects the `adjourn_items`: the `Inspect_<e>` steps in the learned RL path that
reach evidence not yet heard and admissible, when the path's final belief settles the fact
(≥ threshold or ≤ 1 − threshold). Timeline conflicts are filtered to heard evidence only, so the
undiscovered item does not show up before it is found.

**`transcript_markdown(self)`**
Writes the transcript as Markdown: a heading per phase, notes as italic quotes, speakers in bold,
and citations in code font.

---

## Part N. `main.py`, the RAG scripts and the tests

### `main.py`

| Function | Role |
|---|---|
| `section(md, title)` | prints a console banner and adds a `##` heading to the results list |
| `fresh(case_path, retriever, from_text, extractor_llm)` | a new case with admissibility, authorities, legal certainty and counters filled in. Each planning and RL run starts from one, so runs cannot affect each other |
| `prepare(d, from_text, link, llm)` | applies the optional text-driven steps: evidence links (`--link-evidence`), then testimony from statements (`--from-text`) |
| `apply_nlu(d, llm)` | the `--from-text` mode: overwrites each testimony's fact links, hedge and hearsay flag with the NLU draft |
| `main(argv=None)` | the whole pipeline |

**`main(argv=None)`**, step by step:
1. `argparse` defines the options. `choices=[...]` rejects invalid values, and
   `action="store_true"` makes `--from-text` a switch. `argv=None` means "read the real command
   line"; tests can pass a list instead.
2. Picks the retriever and the LLM, wrapped in `try/except RuntimeError` for a clear error message.
3. Runs NLU, the CSP and categories, retrieval, minimax and graph search, Bayes (with the comparison
   column), the six planning goals and two re-planning scenarios, RL (3 targets × 3 seeds), and
   finally the hearing.
4. Collects Markdown lines in the list `md`, then writes `"\n".join(md)` to `outputs/results.md`
   and the transcript to `outputs/hearing_transcript.md`. `OUT.mkdir(exist_ok=True)` creates the
   folder if it is missing.
- **Syntax:** `lambda a, dd=dd: ...` inside the RL loop uses a *default argument* to freeze the
  current `dd`. Without it, every lambda would see the loop's last value.

### `src/utils/rag_loaders.py` (knowledge-base building)

| Item | Role |
|---|---|
| `_SECTION_HEADING` | a pattern for "Section 43", "Art. 21" or "43." at the start of a line |
| `_act_name(path)` | turns a file name into a readable act name |
| `_section_documents(...)` | a **generator** (it uses `yield`): it walks the lines and emits one LangChain `Document` per section with its metadata. A generator produces items one at a time instead of building a whole list in memory |
| `StatutoryCorpusLoader.lazy_load` | reads every `.pdf` (with `PyPDFLoader`) and `.txt` act and yields its sections (`yield from` passes on another generator's items) |
| `CaseLawCorpusLoader.lazy_load` | reads a manifest of cases and yields groups of paragraphs with case metadata |
| `CaseLawCorpusLoader._case_path` | builds the path and refuses any path that escapes the cases folder (a safety check) |
| `load_supplementary_documents(path)` | turns `supplementary_authorities.json` into Documents, with `authority_id` in the metadata |
| `load_statutory_documents`, `load_case_documents` | convenience wrappers |
| `__all__` | lists the public names, for `from … import *` |

### `build_vector_store.py`, `add_authorities_to_chroma.py`, `test_retrieval.py`
- `build_vector_store.py` embeds the statutes, the supplementary authorities and the case paragraphs
  into ChromaDB in batches.
- `add_authorities_to_chroma.py` adds only the 15 supplementary authorities to an existing database.
  The ids `supp::<authority_id>` mean that running it twice overwrites the entries instead of
  duplicating them.
- `test_retrieval.py` runs sample queries against ChromaDB.

### `tests/test_simulator.py`
- **Structure:** the tests use `unittest`. Each class (`Module1`, …, `Module5`) inherits from
  `unittest.TestCase`, and every method whose name starts with `test_` runs automatically under
  `python -m unittest discover tests`.
- **Assertions:**

  | Assertion | Checks |
  |---|---|
  | `assertTrue` / `assertFalse` | a condition holds / does not hold |
  | `assertEqual` | two values are equal |
  | `assertAlmostEqual(a, b, places=3)` | two values agree to 3 decimals |
  | `assertIn` | an item is in a collection |
  | `assertIsNone` | a value is `None` |
  | `with self.assertRaises(TypeError):` | the block must raise that error |

- `ruled_case()` is a helper: a fresh case with the judge's rulings applied.
- Each test is named after what it protects, with the issue ID in a comment. For example,
  `test_excluded_evidence_not_counted` (B1) checks that the leak is 56.7% on admissible evidence and
  above 85% if excluded items were counted.

---

## Part O. `pipeline.py`: the 11-step pipeline

**Purpose.** It runs the whole system in the agreed order and records what each step produced.
`main.py` calls it first.

### `class StepResult`, a dataclass
`number`, `title`, `lines` (Markdown for the report) and `data` (anything later steps need, e.g. the
goals from step 6).

### `class Pipeline`

**`__init__(self, case_path, retriever, llm, threshold, rl_episodes, use_proposed_links, from_text, verbose)`**
Stores the settings. `self.steps` collects the `StepResult`s, and `self.hearing` keeps the
`Hearing` object so `main.py` can write the transcript.

**`_log(self, step)`**
Appends the step and prints it as `[ n] title`. Table separator lines (`|---`) are skipped on the console.

**The steps**

| Method | Step | What it does |
|---|---|---|
| `step_input` | 1 | `load_case`; counts the facts, witnesses, evidence and arguments |
| `step_structure` | 2 | Builds the `DisputeGraph`; lists the exclusive groups. `// 2` is whole-number division, because every link is stored in both directions |
| `step_links` | 3 | `EvidenceLinker.propose()`; applies the links unless `--keep-case-links`; with `--from-text`, also `apply_statement_nlu`; lists the hedged and hearsay sentences |
| `step_admissibility` | 4 | `JudgeAgent.preside_over_admissibility` |
| `step_law` | 5 | `retrieve_precedents`, `evaluate_arguments`, `detect_counters` |
| `step_burden` | 6 | Calls `burden_of_proof()` and stores the goals in `data` |
| `step_planning` | 7 | Runs a `LegalPlanner` per side and goal. Reads the goals with `self.steps[-1].data["goals"]`, where `[-1]` means the last item: the step just before |
| `step_hearing` | 8–11 | Runs `Hearing.run()`, then builds four step records: the hearing (minimax line, rulings, every belief change), the investigation (clashes, RL paths, adjournment), the fact decisions (accepted, rejected or unresolved), and the outcome (with before/after beliefs when the court adjourned) |

**`burden_of_proof(self)`**
- The facts needed by the plaintiff's arguments become `Establish` goals for the plaintiff and
  `PreventProof` goals for the defence.
- The facts needed by the defence's arguments become `Establish` goals for the defence.

**`run(self)`**
Calls the steps in order and returns the final judgment.

**`report_markdown(self)`**
A heading per step followed by its lines. This becomes `outputs/pipeline_report.md`.

**Syntax notes**
- `n = lambda phase: …` defines a small helper inline.
- `"accepted" if p >= t else ("rejected" if p <= 1 - t else "unresolved")` is a chained
  conditional expression.

---

## Part P. Additions after the brief review

These are the functions added to close the gaps in `docs/BRIEF_REVIEW.md`.

### `judge_agent.py`: `_constraint_document_contents(self, ev, _seen=None)`
**What:** the binary constraint. An item with `proves_contents_of` (an oral account of a document)
passes only if the linked document passes all its own constraints.

**How:**
- `doc = next((e for e in self.dispute.evidence if e.id == ...), None)`. The `, None` makes `next`
  return `None` instead of raising an error when nothing matches.
- `unary_ok = all(check(doc) for name, check in self.constraints if name != "Contents of document")`
  runs every other constraint on the document.
- It then recurses on the document's own link. The `_seen` set stops a cycle of documents from
  looping forever.

### `legal_kb.py`

| Function | What it does |
|---|---|
| `case_retriever(dispute)` | Builds a `LocalRetriever` over `dispute.case_authorities` (the fictional rules and precedents). Uses the new `docs=` parameter, so no file is read |
| `with_case_authorities(dispute, retriever)` | Wraps the general retriever and the case retriever in a `HybridRetriever` |

`retrieve_precedents` now queries with `f"{arg.legal_issue} {arg.claim}"`. The legal issue finds
the rule; the claim's own words ("motive", "credentials") find precedents about the facts.

Each `Precedent` now carries `favours` and `elements`. `LegalUncertaintyEvaluator.certainty_from_retrieval`
splits the relevant authorities into supportive and `adverse` (those favouring the other side), and
multiplies certainty down for each adverse one.

### `nlu.py`

**`extract_counterarguments(dispute, extractor=None)`**
- `needs` maps each argument to `{variable: outcome it needs}`.
- It reads every witness's statement sentences *and* concession texts. Each piece of text is kept
  with a label saying where it came from: `[(s, "statement") ...] + [(c.text, "concession") ...]`.
- If the text matches `INABILITY` ("can't say", "fell asleep", "never saw"), the result is a
  **retraction** that attacks every argument relying on this witness.
- Otherwise, it works out the outcome the sentence pushes (the fact itself, its single rival, or
  `"not:"`). The result is a **contradiction** against every argument needing a different outcome
  on that variable.
- **Returns:** a list of dictionaries: `witness`, `text`, `origin`, `kind`, `fact`, `attacks`.

**`extract_rule_elements(text, dispute, extractor=None)`**
- `re.split(r"[.;:]|,|\bor\b|\band\b", text)` cuts a legal sentence into clauses at punctuation and
  at "or" or "and".
- Each clause goes through `_match_fact`; the facts found are collected.
- `RULE_CONDITIONS` patterns find elements that are not facts in the case, such as lack of
  permission, dishonest intent or breach of contract.
- **Returns:** `{"facts": [...], "conditions": [...]}`.
- Step 5 of the pipeline shows these next to each policy clause's declared `elements`, so you can see
  where the rule-based reading agrees and where it does not.

**`CUE_STOP` and inflections.** Common words ("from", "with", "used", …) are no longer cues. A cue
also matches "-s", "-es", "-ed" and "-ing" forms, through `(?:s|es|ed|ing)?` in the pattern.

### `rl_agent.py`

| Method / constant | What it does |
|---|---|
| `_supported()` | The set of needed facts (facts of arguments relevant to the target) with at least one admissible supporting item on the record |
| `_has_conflict()` | True when the record's items push the target's variable in at least two directions. A set comprehension builds the leanings; `len(...) >= 2` tests for disagreement |
| Rewards in `step` | After an admissible inspection: −`IRRELEVANT_PENALTY` if the item does not touch the target's variable; +`CONTRADICTION_BONUS` the first time `_has_conflict()` becomes true; +`PROGRESS_BONUS` × the number of newly supported facts (`now - self.supported_facts` is a set difference) |

### `adversarial_search.py`: `class EvidenceMinimax`

| Method | What it does |
|---|---|
| `__init__(dispute, budget=2)` | Collects each side's admissible items and the playable arguments. `_cache` memoises scores by the frozenset of presented items. The Bayesian class is imported **inside** the method to avoid a circular import, since `bayesian_model` does not depend on this module but `planner` and `hearing` import both |
| `evaluate(presented)` | Runs `compute()` on just the presented items, then gives each side its best argument confidence (product of fact probabilities × legal certainty). The score is the plaintiff's best minus the defence's |
| `_search(...)` | Recursive minimax with alpha-beta. A move is an unused item of the side to move (while it is under budget) or `None` (pass). `dict(used, **{side: …})` copies the usage counter with one entry changed |
| `best_order()` | Searches 2 × budget plies and returns `(score, [(side, item or None), ...])` |

### `hearing.py`

| Method | What it does |
|---|---|
| `_supportive(arg)` / `_favouring(side, args)` | Filter retrieved authorities by the `favours` field, so a lawyer never cites a precedent against themselves |
| `priority(w)` (inside `case_for`) | A sort key: the position of the witness's first item in the evidence-minimax order, then the persuasiveness of their items |
| `re_examine(side, witness, testimony)` | The calling side asks a clarifying question. The witness answers with the sentence of their `hidden_knowledge` that shares the most words with the testimony. A court note records that re-examination introduced no new matter |
| `_fact_line(arg)` | Formats "f_access 74.5%, f_present 55.0%" |
| `_weak_point(target, by_side)` | What `by_side` can say against an argument: its lowest-probability fact; whether the testimony behind it was impeached, or which `by_side` item pushed it down (found in `bayes.history`); and an authority favouring `by_side`. **Returns:** `(text, cites)` |
| `arguments_phase()` | Recomputes legal certainty and runs `LegalMinimax(scoring="belief")` on the current beliefs. Each move in the principal variation is either a *presentation* or, if it counters an argument already played, a *response* using `_weak_point`. Then each answered argument gets a *rebuttal* from its own side. The records go into `self.exchange` |
| `judgment()` (changed) | For each side, takes the row with the highest `total` from the confidence report and builds "strongest argument … Its major weakness: …" with `_weak_point`. Adds "Standard applied: …". `strongest_arguments` is added to the result |

`run()` calls `arguments_phase()` after the investigation, and again after an adjourned session.

### Final claim and dependent facts (`bayesian_model.py`, `hearing.py`)

**`Fact.depends_on`** (schema) is a list of `{"fact": lower fact id, "if_true": factor, "if_false": factor}`.
**`FictionalDispute.claim_id`** comes from the case file's `"claim"`.

**`compute()`** first computes each variable from its own evidence, as before, and keeps that as
`self.direct`. It then calls `_apply_dependencies(posts)`.

**`_apply_dependencies(self, posts)`**
- Contains a nested function **`resolve(fid, stack)`**, which works recursively, lower facts first:
  - `stack` detects circular dependencies.
  - `done` makes sure each fact is resolved only once.
  - For a fact with dependencies, it takes the fact's own-evidence odds `odds`. Then
    `itertools.product((True, False), repeat=n)` lists every true/false combination of the n lower
    facts.
  - For each combination: `weight` is the product of the lower facts' beliefs (q or 1 − q), and
    `lr` is the product of the matching `if_true` / `if_false` factors.
  - The fact's new belief is Σ `weight × o/(1+o)`, where `o = odds × lr`. This is **Jeffrey's rule**
    (averaging over the uncertain lower facts).
- `dependency_trace[fid]` records the own-evidence belief, the final belief and the lower facts' beliefs.

**`hearing.judgment()`**: when `claim_id` is set, the claim is established iff the claim's belief
≥ the threshold and some plaintiff argument relying on it has legal certainty ≥ 0.5. The text adds
"Final claim [...]: X%, from its own evidence Y%, adjusted by …".

**`planner._relevant_evidence`** follows `depends_on` with a work list (`todo`), so plans for the
claim can use evidence about its lower facts.

### Audit trail (`hearing.py`, `llm.py`, `main.py`)

- `Utterance.draft` keeps the pipeline's own text for each line, before any LLM rewording.
- **`Hearing.audit()`** returns every line with its draft, its final text, whether the LLM voiced it,
  and why any LLM attempts were rejected. `main.py` saves it to `outputs/run_audit.json`, together
  with the evidence-link table.
- In `transcript_markdown()`, lines where the model's rewording was rejected get a small note with
  the reasons.
- **`llm.content_words(text)`** is the set of words of 4+ letters, minus common words. The drift
  check compares it between the draft and the rewording.

### `legal_kb.py`: ChromaDB connected

| Item | What it does |
|---|---|
| `find_chroma_dir(path)` | Returns the folder holding `chroma.sqlite3`, looking in `path` and in `path/chroma_db` (copying a `chroma_db` folder into another is common) |
| `class ChromaKeywordRetriever` | Searches ChromaDB with the standard library only. ChromaDB keeps each chunk's text in SQLite with an FTS5 full-text index called `embedding_fulltext_search`. `__init__` opens the database **read-only** (`?mode=ro` in an SQLite URI). `search()` turns the query into quoted terms joined by `OR`, takes the 25 best BM25 matches (`order by bm25(...)`), reads each chunk's metadata from `embedding_metadata` (`_meta`), and scores it by the share of query terms it contains × `SCALE` (0.8). Results are cached in `_cache` by `(query, k)` |
| `_CASE_TITLE` / `_case_citation(meta, text)` | A regex looks for an upper-case "X v. Y" title in the paragraph, so a hit is cited as "*Title* (year), Supreme Court, paras a-b" instead of a file id |
| `get_retriever` (changed) | Tries `ChromaRetriever` (vector search) first; if the packages are missing, it falls back to `ChromaKeywordRetriever`, and the header says which mode is in use |
| `retrieve_precedents` (changed) | `found = retriever.search(query, k)` from the general knowledge base, plus up to `CASE_AUTHORITIES_PER_ARGUMENT` (2) of the case's own authorities with relevance ≥ 0.25, sorted by relevance |

### `main.py`
`--standard` (`serious` gives 0.7, `civil` gives 0.5) sets the threshold unless `--threshold` is
given, and passes a readable label through `Pipeline(standard_label=…)` to `Hearing`. The judge
quotes the label in the judgment.

---

## Index: where to find each issue fix in the code

| Issue | File and function |
|---|---|
| A1 hearing | `hearing.py`: `Hearing.run` and the phases |
| A2 retrieval | `legal_kb.py`: `retrieve_precedents` |
| A3 NLU | `nlu.py`: `StatementExtractor`, `EvidenceLinker` |
| A4 shared case and runner | `case_loader.py`, `pipeline.py`, `main.py` |
| A5 re-planning | `planner.py`: `find_plan(start_state)`, `execute_with_replanning`; `hearing.py`: `_replan_after` |
| A6 hearing actions | `planner.py`: `RaiseObjection` … `MakeArgument` |
| A7 graph search | `dispute_graph.py` |
| A8 CSP constraints | `judge_agent.py`: `_constraint_*` |
| A9 corroboration | `bayesian_model.py`: `consistency_factor` |
| A10 step-by-step update | `bayesian_model.py`: `introduce_evidence` |
| A11 legal certainty | `bayesian_model.py`: `certainty_from_retrieval` |
| A12 RL actions | `rl_agent.py`: `InvestigateContradiction`, `ExamineLegalIssue` in `step` |
| B1 | `bayesian_model.py`: `pool` (`admissible_only`) |
| B2 | `rl_agent.py`: `step` (`INADMISSIBLE_PENALTY`), `record` |
| B3 | `planner.py`: `CourtBelief`, `EstablishFact.check_preconditions` |
| B4 | `bayesian_model.py`: `playable_arguments` |
| B5 | `bayesian_model.py`: `variables`, `effects` |
| B6 | `rl_agent.py`: `step` (`Conclude`, `STEP_COST`) |
| B7 | `bayesian_model.py`: `base_reliability` |
| B8 | `dispute_schema.py`: `argument_facts`; `bayesian_model.py`: `argument_factual_confidence` |
| B9 | `adversarial_search.py`: `SCORE_DECIMALS`, `_tie_key` |
| B10 | `adversarial_search.py`: `detect_counters` |
| B11 | `judge_agent.py`: `bias_threshold` |
| Brief gaps (25 Oct) | Part P |
