"""Free/local LLM backend for Modules 4 and 5.

OllamaLLM talks to a local Ollama server (https://ollama.com, free, runs on a laptop)
through its HTTP API using only the standard library. Install Ollama, run
`ollama pull llama3.2` (or any model), and the simulator will use it automatically.

When no server is reachable, get_llm() returns None and every agent falls back to
deterministic templates, so the whole pipeline still runs offline and reproducibly.
"""

import json
import os
import re
import urllib.error
import urllib.request
from typing import Iterable, List, Optional, Set, Tuple

DEFAULT_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
DEFAULT_MODEL = os.environ.get("LEGAL_SIM_MODEL", "llama3.2")


class OllamaLLM:
    def __init__(self, model: str = DEFAULT_MODEL, host: str = DEFAULT_HOST, timeout: int = 120):
        self.model = model
        self.host = host.rstrip("/")
        self.timeout = timeout
        self.calls = 0
        self.rejections = 0
        self.log: List[dict] = []  # every call: purpose, prompt, raw answer, time, and (set by the caller) the verdict
        self.purpose = ""

    @property
    def name(self) -> str:
        return f"Ollama ({self.model})"

    def available(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.host}/api/tags", timeout=3) as resp:
                tags = json.load(resp)
        except (urllib.error.URLError, OSError, ValueError):
            return False
        names = [m.get("name", "") for m in tags.get("models", [])]
        if not names:
            return False
        if not any(n.split(":")[0] == self.model.split(":")[0] for n in names):
            self.model = names[0]  # use whatever model is installed
        return True

    def _post(self, system: str, user: str, temperature: float, json_mode: bool, num_predict: Optional[int] = None,
              timeout: Optional[int] = None):
        import time
        payload = {"model": self.model,
                   "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                   "stream": False, "think": False, "options": {"temperature": temperature, "seed": 7}}
        if json_mode:
            payload["format"] = "json"
        if json_mode and not num_predict:
            num_predict = 800
        if num_predict:
            payload["options"]["num_predict"] = num_predict
        req = urllib.request.Request(f"{self.host}/api/chat", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
        self.calls += 1
        entry = {"n": self.calls, "purpose": self.purpose, "system": system, "user": user, "raw": None,
                 "seconds": None, "verdict": None}
        self.log.append(entry)
        start = time.time()
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                entry["raw"] = json.load(resp)["message"]["content"]
        except (urllib.error.URLError, OSError, ValueError, KeyError) as exc:
            entry["raw"] = f"<error: {type(exc).__name__}>"
            return None
        finally:
            entry["seconds"] = round(time.time() - start, 1)
        return entry["raw"]

    def chat_json(self, system: str, user: str, temperature: float = 0.2) -> Optional[dict]:
        """One chat turn constrained to JSON output. Returns None on any failure."""
        raw = self._post(system, user, temperature, json_mode=True)
        if not raw or raw.startswith("<error"):
            return None
        try:
            return json.loads(raw)
        except ValueError:
            pass
        # Some models wrap the JSON in ```json fences or add text around it: keep the outermost {...}
        start, end = raw.find("{"), raw.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(raw[start:end + 1])
            except ValueError:
                return None
        return None

    def chat_text(self, system: str, user: str, temperature: float = 0.3, num_predict: int = 1500,
                  timeout: int = 1200) -> Optional[str]:
        """Free text (used for the model's own written judgment). A long answer on a CPU can take
        several minutes, so the timeout is much longer than for the short JSON calls."""
        return self._post(system, user, temperature, json_mode=False, num_predict=num_predict, timeout=timeout)

    def mark(self, verdict: str):
        """Record what the caller did with the last answer (accepted / rejected and why)."""
        if self.log:
            self.log[-1]["verdict"] = verdict


def get_llm(mode: str = "auto", model: str = DEFAULT_MODEL, verbose: bool = True) -> Optional[OllamaLLM]:
    """mode: "auto" (Ollama if running, else templates), "ollama" (require it) or "rule" (templates only)."""
    if mode == "rule":
        if verbose:
            print("[LLM] Rule-based templates (no LLM).")
        return None
    llm = OllamaLLM(model=model)
    if llm.available():
        if verbose:
            print(f"[LLM] Using {llm.name} at {llm.host}.")
        return llm
    if mode == "ollama":
        raise RuntimeError(f"Ollama is not reachable at {llm.host} or has no model pulled. "
                           f"Install it from https://ollama.com and run: ollama pull {model}")
    if verbose:
        print(f"[LLM] Ollama not reachable at {llm.host}; using rule-based templates.")
    return None


# ---------- grounding checks (Phase 3 step 3) ----------
ID_PATTERN = re.compile(r"\b(?:[efwp]_[a-z0-9_]+|[pd]\d+|itact_s\w+|bsa_s\w+|sc_[a-z0-9_]+|prec_[a-z0-9_]+|rule_[a-z0-9_]+)\b")
TIME_PATTERN = re.compile(r"\b\d{1,2}[:.]\d{2}\b")


def ids_in_text(text: str) -> Set[str]:
    return set(ID_PATTERN.findall(text))


PERCENT_PATTERN = re.compile(r"\b\d{1,3}(?:\.\d)?%")
_COMMON = set("""that this with from have been were will what which when where there their they them your
about into upon also only very more most such than then these those would could should shall must""".split())


def content_words(text: str) -> Set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in _COMMON}


def check_grounding(text: str, cites: Iterable[str], allowed_ids: Set[str],
                    knowledge: Optional[str] = None, draft: Optional[str] = None,
                    min_overlap: float = 0.0, keep_numbers: bool = False) -> Tuple[bool, List[str]]:
    """Reject outputs that cite ids outside `allowed_ids`, (for witnesses) state times not in their
    knowledge, quote a percentage the reasoning modules did not produce, drift away from the draft's
    meaning (fewer than `min_overlap` of its content words kept), or (with `keep_numbers`) drop any of
    the draft's percentages. Found necessary after a real llama3.2 run: ids that exist but are
    irrelevant, and fluent rewording that changed who was speaking."""
    problems = []
    if draft is not None:
        # A rewording that adds a "not"/"no"/"never" can flip the meaning (seen with llama3.2:
        # defence counsel arguing against its own case), so extra negations are rejected
        neg = r"\b(?:not|no|never|neither|nor|cannot|n't)\b|n't\b"
        if len(re.findall(neg, text.lower())) > len(re.findall(neg, draft.lower())):
            problems.append("adds a negation not in the draft")
    if draft is not None and min_overlap > 0:
        want = content_words(draft)
        if want:
            kept = len(want & content_words(text)) / len(want)
            if kept < min_overlap:
                problems.append(f"drifted from the draft (kept {kept:.0%} of its key words)")
    if draft is not None and keep_numbers:
        dropped = set(PERCENT_PATTERN.findall(draft)) - set(PERCENT_PATTERN.findall(text))
        if dropped:
            problems.append(f"dropped computed numbers {sorted(dropped)}")
    if draft is not None:
        invented_numbers = set(PERCENT_PATTERN.findall(text)) - set(PERCENT_PATTERN.findall(draft))
        if invented_numbers:
            problems.append(f"numbers not in the computed results {sorted(invented_numbers)}")
    unknown = (set(cites) | ids_in_text(text)) - allowed_ids
    if unknown:
        problems.append(f"unknown ids {sorted(unknown)}")
    if knowledge is not None:
        # Times the witness knows, or that the question/draft already put to them
        known_times = {t.replace(".", ":") for t in TIME_PATTERN.findall(knowledge + " " + (draft or ""))}
        invented = {t.replace(".", ":") for t in TIME_PATTERN.findall(text)} - known_times
        if invented:
            problems.append(f"times not in the witness's knowledge {sorted(invented)}")
    if not text.strip():
        problems.append("empty")
    return not problems, problems
