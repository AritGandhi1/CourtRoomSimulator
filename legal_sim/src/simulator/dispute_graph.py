"""Module 1: graph search over the dispute (fixes A7).

The case becomes a typed graph (witness, evidence, fact, argument and authority nodes).
Breadth-first search retrieves the evidence behind a fact and the chain connecting any
two nodes; a timeline search finds events that cannot both be true (same person, two
places, too little time between them).
"""

from collections import deque
from typing import Dict, List, Optional, Set, Tuple

from src.simulator.dispute_schema import Evidence, FictionalDispute

TRAVEL_MINUTES = 30  # Minimum plausible time to move between two different locations


class DisputeGraph:
    def __init__(self, dispute: FictionalDispute):
        self.dispute = dispute
        self.nodes: Dict[str, str] = {}  # node id -> kind
        self.edges: Dict[str, List[Tuple[str, str]]] = {}  # node -> [(neighbour, relation)]
        self._build()

    def _add_edge(self, a: str, b: str, rel: str):
        self.edges.setdefault(a, []).append((b, rel))
        self.edges.setdefault(b, []).append((a, "inverse:" + rel))

    def _build(self):
        d = self.dispute
        for w in d.witnesses:
            self.nodes[w.id] = "witness"
        for f in d.facts:
            self.nodes[f.id] = "fact"
        for e in d.evidence:
            self.nodes[e.id] = "evidence"
            if e.source_witness_id:
                self._add_edge(e.source_witness_id, e.id, "provides")
            if e.supports_fact:
                self._add_edge(e.id, e.supports_fact, "supports")
            if e.contradicts_fact:
                self._add_edge(e.id, e.contradicts_fact, "contradicts")
        groups: Dict[str, List[str]] = {}
        for f in d.facts:
            if f.exclusive_group:
                groups.setdefault(f.exclusive_group, []).append(f.id)
        for members in groups.values():
            for i, a in enumerate(members):
                for b in members[i + 1:]:
                    self._add_edge(a, b, "excludes")
        for a in d.arguments:
            self.nodes[a.id] = "argument"
            for e_id in a.supported_by_evidence_ids:
                self._add_edge(e_id, a.id, "used_by")
            for f_id in d.argument_facts(a, admissible_only=False):
                self._add_edge(a.id, f_id, "needs")
            for target in a.counters_detected:
                self._add_edge(a.id, target, "counters")
            for p in a.retrieved:
                self.nodes.setdefault(p.id, "authority")
                self._add_edge(a.id, p.id, "cites")

    def neighbours(self, node: str) -> List[Tuple[str, str]]:
        return self.edges.get(node, [])

    def shortest_path(self, start: str, goal: str, skip_inadmissible: bool = False) -> Optional[List[Tuple[str, str]]]:
        """BFS. Returns [(node, relation used to reach it), ...] or None."""
        inadmissible = {e.id for e in self.dispute.evidence if not e.is_admissible} if skip_inadmissible else set()
        queue = deque([(start, [(start, "start")])])
        seen: Set[str] = {start}
        while queue:
            node, path = queue.popleft()
            if node == goal:
                return path
            for nxt, rel in self.neighbours(node):
                if nxt in seen or nxt in inadmissible:
                    continue
                seen.add(nxt)
                queue.append((nxt, path + [(nxt, rel)]))
        return None

    def evidence_for_fact(self, fact_id: str, admissible_only: bool = True) -> Dict[str, List[str]]:
        """Retrieve the evidence bearing on a fact, including evidence about mutually exclusive outcomes."""
        out = {"supports": [], "contradicts": []}
        rivals = [n for n, rel in self.neighbours(fact_id) if rel in ("excludes", "inverse:excludes")]
        for node, rel in self.neighbours(fact_id):
            if self.nodes.get(node) != "evidence":
                continue
            if admissible_only and not self.dispute.evidence_by_id(node).is_admissible:
                continue
            out["supports" if rel == "inverse:supports" else "contradicts"].append(node)
        for rival in rivals:
            for node, rel in self.neighbours(rival):
                if self.nodes.get(node) == "evidence" and rel == "inverse:supports":
                    if admissible_only and not self.dispute.evidence_by_id(node).is_admissible:
                        continue
                    if node not in out["contradicts"]:
                        out["contradicts"].append(node)
        return out

    def reachable(self, start: str, kinds: Tuple[str, ...], max_hops: int = 3) -> List[str]:
        """Everything of the given kinds within `max_hops` of a node (e.g. what a witness can affect)."""
        seen, frontier, found = {start}, [start], []
        for _ in range(max_hops):
            nxt_frontier = []
            for node in frontier:
                for nxt, _ in self.neighbours(node):
                    if nxt in seen:
                        continue
                    seen.add(nxt)
                    nxt_frontier.append(nxt)
                    if self.nodes.get(nxt) in kinds:
                        found.append(nxt)
            frontier = nxt_frontier
        return found


def _minutes(hhmm: str) -> int:
    h, m = hhmm.strip().split(":")
    return int(h) * 60 + int(m)


def _window(ev: Evidence) -> Optional[Tuple[int, int]]:
    if not ev.event_time:
        return None
    parts = ev.event_time.split("-")
    start = _minutes(parts[0])
    end = _minutes(parts[-1])
    if end < start:  # crosses midnight
        end += 24 * 60
    return start, end


def _gap(a: Tuple[int, int], b: Tuple[int, int]) -> int:
    """Minutes between two windows (0 if they overlap)."""
    if a[1] < b[0]:
        return b[0] - a[1]
    if b[1] < a[0]:
        return a[0] - b[1]
    return 0


def timeline_conflicts(dispute: FictionalDispute, admissible_only: bool = True) -> List[Dict]:
    """Pairs of items placing the same person in different places with too little time between."""
    items = [e for e in dispute.evidence if e.event_time and e.location and e.subject
             and (e.is_admissible or not admissible_only)]
    conflicts = []
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if a.subject.lower() != b.subject.lower() or a.location == b.location:
                continue
            gap = _gap(_window(a), _window(b))
            if gap < TRAVEL_MINUTES:
                conflicts.append({"a": a.id, "b": b.id, "subject": a.subject, "gap_minutes": gap,
                                  "where": (a.location, b.location)})
    return conflicts


def events_near(dispute: FictionalDispute, hhmm: str, minutes: int = 15) -> List[str]:
    """Events within `minutes` of a time, ordered by time (connects events across witnesses)."""
    t = _minutes(hhmm)
    found = []
    for e in dispute.evidence:
        w = _window(e)
        if w and _gap(w, (t, t)) <= minutes:
            found.append((w[0], e.id))
    return [e_id for _, e_id in sorted(found)]
