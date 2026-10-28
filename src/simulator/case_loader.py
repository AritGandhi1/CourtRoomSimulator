"""Load the shared fictional case from JSON so every module runs on the same dispute (fixes A4)."""

import json
from pathlib import Path
from typing import Union

from src.simulator.dispute_schema import Argument, Concession, Evidence, Fact, FictionalDispute, Witness

DEFAULT_CASE = Path(__file__).resolve().parents[2] / "cases" / "novatech_leak.json"


def dispute_from_dict(data: dict) -> FictionalDispute:
    facts = [Fact(**f) for f in data.get("facts", [])]
    witnesses = []
    for w in data.get("witnesses", []):
        w = dict(w)
        w["concessions"] = [Concession(**c) for c in w.get("concessions", [])]
        witnesses.append(Witness(**w))
    evidence = [Evidence(is_admissible=True, **e) for e in data.get("evidence", [])]
    arguments = [Argument(supported_by_precedents=[], **a) for a in data.get("arguments", [])]
    return FictionalDispute(
        id=data["id"],
        title=data["title"],
        domain=data.get("domain", ""),
        background_facts=data.get("background_facts", ""),
        facts=facts,
        witnesses=witnesses,
        evidence=evidence,
        arguments=arguments,
        parties=data.get("parties", {}),
        case_authorities=list(data.get("setting_rules", [])) + list(data.get("precedents", [])),
        claim_id=data.get("claim"),
    )


def load_case(path: Union[str, Path] = DEFAULT_CASE) -> FictionalDispute:
    """Return a fresh dispute object. Call again whenever a module needs an untouched copy."""
    with Path(path).open(encoding="utf-8") as fh:
        return dispute_from_dict(json.load(fh))
