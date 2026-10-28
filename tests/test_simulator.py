"""Regression tests for the issues in issues_and_plan.md. Run: python -m unittest discover tests"""

import copy
import unittest

from src.simulator.adversarial_search import LegalMinimax, detect_counters
from src.simulator.bayesian_model import (BayesianBeliefNetwork, LegalUncertaintyEvaluator, argument_factual_confidence,
                                          generate_confidence_report)
from pathlib import Path

from src.simulator.case_loader import DEFAULT_CASE, load_case
from src.simulator.pipeline import Pipeline
from src.simulator.dispute_graph import DisputeGraph, timeline_conflicts
from src.simulator.dispute_schema import Witness
from src.simulator.hearing import Hearing
from src.simulator.judge_agent import AdmissibilityCSP, JudgeAgent
from src.simulator.legal_kb import LocalRetriever, retrieve_precedents
from src.simulator.llm import check_grounding
from src.simulator.adversarial_search import EvidenceMinimax
from src.simulator.nlu import (EvidenceLinker, StatementExtractor, compare_with_case, extract_counterarguments,
                               extract_rule_elements)
from src.simulator.planner import EvidenceRuledInadmissible, Goal, LegalPlanner, WitnessChangesStory
from src.simulator.rl_agent import InvestigationEnv, greedy_rollout, train


def ruled_case():
    d = load_case()
    JudgeAgent("T").preside_over_admissibility(d, verbose=False)
    return d


class Module1(unittest.TestCase):
    def test_csp_rulings_and_new_constraints(self):  # A8, B11
        verdicts = AdmissibilityCSP(load_case()).evaluate_evidence()
        self.assertFalse(verdicts["e_email"][0])
        self.assertIn("Electronic-record certificate", verdicts["e_email"][1])
        self.assertIn("Hearsay", verdicts["e_tip"][1])
        self.assertIn("Privilege", verdicts["e_memo"][1])
        self.assertTrue(verdicts["e_arjun"][0])  # bias is weighed in Module 3, not excluded

    def test_source_constraint(self):
        d = load_case()
        d.evidence[0].source_witness_id = None
        self.assertIn("Source", AdmissibilityCSP(d).failed_constraints(d.evidence[0]))

    def test_counters_detected_not_typed(self):  # B10
        d = ruled_case()
        detect_counters(d)
        self.assertIn("p1", d.arguments[3].counters_detected)

    def test_minimax_deterministic(self):  # B9
        d = ruled_case()
        LegalUncertaintyEvaluator(d).evaluate_arguments(verbose=False)
        lines = {tuple(a.id for a in LegalMinimax(copy.deepcopy(d)).principal_variation(2)[1]) for _ in range(5)}
        self.assertEqual(len(lines), 1)

    def test_graph_search(self):  # A7
        d = ruled_case()
        g = DisputeGraph(d)
        self.assertEqual(set(g.evidence_for_fact("f_present")["contradicts"]), {"e_vpn", "e_alibi"})
        self.assertIsNotNone(g.shortest_path("w_karan", "p1"))
        pairs = {(c["a"], c["b"]) for c in timeline_conflicts(d)}
        self.assertIn(("e_vpn", "e_guard"), pairs)


class Module3(unittest.TestCase):
    def test_excluded_evidence_not_counted(self):  # B1
        d = ruled_case()
        net = BayesianBeliefNetwork(d)
        admissible = net.compute()["f_leak"]
        self.assertAlmostEqual(net.direct["f_leak"], 0.567, places=3)  # its own (admissible) evidence only
        everything = BayesianBeliefNetwork(d, admissible_only=False).compute()["f_leak"]
        self.assertGreater(everything, admissible + 0.2)

    def test_exclusive_facts_sum_to_one(self):  # B5
        p = BayesianBeliefNetwork(ruled_case()).compute()
        self.assertAlmostEqual(p["f_present"] + p["f_remote"], 1.0, places=9)

    def test_bias_only_on_testimony(self):  # B7
        d = ruled_case()
        net = BayesianBeliefNetwork(d)
        cctv = d.evidence_by_id("e_cctv")
        d.witness_by_id("w_guard").bias_score = 0.9
        self.assertAlmostEqual(net.base_reliability(cctv), 0.85 * 2.718281828 ** (-0.15), places=3)

    def test_corroboration_and_contradiction(self):  # A9
        d = ruled_case()
        net = BayesianBeliefNetwork(d)
        pool = net.pool()
        self.assertGreater(net.consistency_factor(d.evidence_by_id("e_guard"), pool), 1.0)  # backed by CCTV
        alone = [e for e in pool if e.id in ("e_alibi", "e_cctv", "e_guard")]
        self.assertLess(net.consistency_factor(d.evidence_by_id("e_alibi"), alone), 1.0)  # contradicted, no record backs it

    def test_incremental_update(self):  # A10
        d = ruled_case()
        net = BayesianBeliefNetwork(d, evidence_ids=[])
        moved = net.introduce_evidence("e_logs", verbose=False)
        self.assertAlmostEqual(moved["f_access"][1], 0.745, places=3)
        self.assertEqual(net.introduce_evidence("e_memo", verbose=False), {})

    def test_report_drops_excluded_argument_and_dedupes_facts(self):  # B4, B8
        d = ruled_case()
        BayesianBeliefNetwork(d).update_beliefs(verbose=False)
        rows = {r["id"]: r for r in generate_confidence_report(d, verbose=False)}
        self.assertTrue(rows["p2"].get("excluded"))
        self.assertEqual(rows["p1"]["facts"], ["f_access", "f_present"])

    def test_legal_certainty_from_retrieval(self):  # A2, A11
        d = ruled_case()
        retrieve_precedents(d, LocalRetriever(), verbose=False)
        LegalUncertaintyEvaluator(d).evaluate_arguments(verbose=False)
        self.assertTrue(d.arguments[0].retrieved[0].citation.startswith("Section 43,"))
        self.assertTrue(0.1 < d.arguments[0].legal_certainty_score < 0.95)


class FinalClaim(unittest.TestCase):
    def test_claim_depends_on_lower_facts(self):
        d = ruled_case()
        net = BayesianBeliefNetwork(d)
        base = net.compute()["f_leak"]
        self.assertEqual(d.claim_id, "f_leak")
        self.assertGreater(base, net.direct["f_leak"])  # access and presence lean towards Ravi, so they lift it
        d.evidence_by_id("e_logs").is_admissible = False  # remove the proof of access...
        self.assertLess(BayesianBeliefNetwork(d).compute()["f_leak"], base)  # ...and the claim falls with it

    def test_jeffrey_rule_by_hand(self):
        d = ruled_case()
        net = BayesianBeliefNetwork(d)
        post = net.compute()
        o = net.direct["f_leak"] / (1 - net.direct["f_leak"])
        a, pr = post["f_access"], post["f_present"]
        expected = 0.0
        for qa, la in ((a, 2.5), (1 - a, 0.2)):
            for qp, lp in ((pr, 1.8), (1 - pr, 0.8)):
                x = o * la * lp
                expected += qa * qp * x / (1 + x)
        self.assertAlmostEqual(post["f_leak"], expected, places=9)


class Module2(unittest.TestCase):
    def test_demo_witness_has_no_bias_kwarg(self):  # C1
        with self.assertRaises(TypeError):
            Witness(id="w", name="x", reliability_score=0.2, hidden_knowledge="", bias="")

    def test_contested_fact_not_established(self):  # B3
        d = ruled_case()
        self.assertIsNotNone(LegalPlanner(d, "Plaintiff", verbose=False).find_plan("f_access"))
        self.assertIsNone(LegalPlanner(d, "Plaintiff", verbose=False).find_plan("f_present"))

    def test_hearing_actions_used(self):  # A6
        d = ruled_case()
        plan = LegalPlanner(d, "Defendant", verbose=False).find_plan(Goal("prevent", "f_leak"))
        self.assertTrue(any("RaiseObjection" in str(a) for a in plan))
        plan = LegalPlanner(d, "Plaintiff", 0.6, verbose=False).find_plan(Goal("establish", "f_present"))
        self.assertTrue(any("CrossExamine(w_karan" in str(a) for a in plan))

    def test_replanning(self):  # A5
        d = ruled_case()
        log = LegalPlanner(d, "Plaintiff", 0.6, verbose=False).execute_with_replanning(
            Goal("establish", "f_present"), {3: WitnessChangesStory("w_guard", "clarify")}, [Goal("establish", "f_access")])
        text = "\n".join(log)
        self.assertIn("EVENT", text)
        self.assertIn("Goal Establish(f_access) reached", text)
        d = ruled_case()
        log = LegalPlanner(d, "Defendant", 0.55, verbose=False).execute_with_replanning(
            Goal("establish", "f_remote"), {4: EvidenceRuledInadmissible("e_vpn", "test")})
        self.assertIn("not achievable", "\n".join(log))


class Module4(unittest.TestCase):
    def test_rl_does_not_read_privileged_memo(self):  # B2
        env = InvestigationEnv(load_case(), "f_leak")
        path, _, _ = greedy_rollout(env, train(env, episodes=2000))
        self.assertNotIn("Inspect_e_memo", path)

    def test_rl_concludes_just_under_old_threshold(self):  # B6
        env = InvestigationEnv(load_case(), "f_access")
        path, reward, prob = greedy_rollout(env, train(env, episodes=2000))
        self.assertEqual(path[-1], "Conclude")
        self.assertIn("Inspect_e_logs", path)
        self.assertGreater(reward, 0)

    def test_new_actions_exist(self):  # A12
        env = InvestigationEnv(load_case(), "f_present")
        self.assertIn("InvestigateContradiction_f_present", env.actions)
        self.assertIn("ExamineLegalIssue_p1", env.actions)

    def test_nlu_matches_hand_coded_testimony(self):  # A3
        d = load_case()
        rows = compare_with_case(d, StatementExtractor(d))
        self.assertTrue(all(r["ok"] for r in rows), rows)

    def test_nlu_on_unseen_wording(self):
        d = load_case()
        x = StatementExtractor(d)
        c = x.extract_sentence("Apparently somebody saw him come in through the entrance at 11 pm.")
        self.assertEqual(c.fact_id, "f_present")
        self.assertFalse(c.first_hand)
        self.assertEqual(c.times, ["23:00"])


class EvidenceLinking(unittest.TestCase):
    class StubLLM:
        """Answers like a model would; the memo gets an invented fact id that must be rejected."""
        def chat_json(self, system, user):
            text = user.lower()
            if "memo" in text:
                return {"supports": "f_guilt", "contradicts": None}
            if "vpn" in text:
                return {"supports": "f_remote", "contradicts": "f_present"}
            if "cctv" in text:  # the mistake a real llama3.2 made
                return {"supports": "f_remote", "contradicts": None}
            return {"supports": "f_leak", "contradicts": None}

    def test_rules_link_most_items(self):
        rows = EvidenceLinker(load_case()).propose()
        self.assertEqual(sum(r["agree"] for r in rows), len(rows) - 1)  # only the memo gets no proposal
        self.assertEqual(next(r for r in rows if r["evidence"] == "e_vpn")["proposed"], ("f_remote", "f_present"))

    def test_llm_answers_validated(self):
        linker = EvidenceLinker(load_case(), self.StubLLM())
        rows = {r["evidence"]: r for r in linker.propose()}
        self.assertTrue(rows["e_vpn"]["source"].startswith("llm"))
        self.assertEqual(rows["e_cctv"]["proposed"], ("f_present", "f_remote"))  # wrong LLM link not applied
        self.assertIn("check by hand", rows["e_cctv"]["flag"])
        self.assertNotEqual(rows["e_memo"]["source"], "llm")  # unknown fact id thrown away
        self.assertEqual(linker.llm_rejected, 1)

    def test_apply_keeps_case_links_without_proposal(self):
        d = load_case()
        EvidenceLinker.apply(d, EvidenceLinker(d).propose())
        self.assertEqual(d.evidence_by_id("e_memo").supports_fact, "f_leak")


class FullPipeline(unittest.TestCase):
    def run_case(self, path):
        pipe = Pipeline(path, LocalRetriever(), llm=None, rl_episodes=800, verbose=False)
        return pipe, pipe.run()

    def test_eleven_steps_in_order_and_verdict(self):
        pipe, result = self.run_case(DEFAULT_CASE)
        self.assertEqual([s.number for s in pipe.steps], list(range(1, 12)))
        self.assertFalse(result["claim_established"])
        self.assertFalse(result["adjourned"])

    def test_burden_of_proof(self):
        pipe = Pipeline(DEFAULT_CASE, LocalRetriever(), verbose=False)
        pipe.step_input()
        goals = {s: [str(g) for g in gs] for s, gs in pipe.burden_of_proof().items()}
        self.assertIn("Establish(f_present)", goals["Plaintiff"])
        self.assertIn("PreventProof(f_present)", goals["Defendant"])
        self.assertIn("Establish(f_remote)", goals["Defendant"])

    def test_adjournment_and_later_hearing(self):  # step 11
        pipe, result = self.run_case(Path(DEFAULT_CASE).parent / "novatech_leak_badge.json")
        self.assertTrue(result["adjourned"])
        self.assertEqual(pipe.hearing.adjournment["items"], ["e_badge"])
        self.assertFalse(pipe.hearing.first_result["claim_established"])
        self.assertGreaterEqual(result["probabilities"]["f_present"], 0.7)
        # Presence is proven after the adjournment, which raises the final claim (the leak),
        # but not to 70%: proving he was there does not prove he sent the list
        self.assertGreater(result["probabilities"]["f_leak"], pipe.hearing.first_result["probabilities"]["f_leak"])
        self.assertFalse(result["claim_established"])

    def test_minimax_belief_scoring(self):
        d = ruled_case()
        retrieve_precedents(d, LocalRetriever(), verbose=False)
        LegalUncertaintyEvaluator(d).evaluate_arguments(verbose=False)
        BayesianBeliefNetwork(d).update_beliefs(verbose=False)
        mm = LegalMinimax(d, scoring="belief")
        score, line = mm.principal_variation(2)
        self.assertEqual(len(line), 2)
        p, dfn = line
        expected = mm._arg_strength(p) - mm._arg_strength(dfn) * (2.0 if p.id in dfn.counters_detected else 1.0)
        self.assertAlmostEqual(score, expected, places=5)


class BriefGaps(unittest.TestCase):
    """The gaps found when checking against the brief (docs/BRIEF_REVIEW.md)."""

    def law_case(self):
        d = ruled_case()
        retrieve_precedents(d, LocalRetriever(), verbose=False)
        LegalUncertaintyEvaluator(d).evaluate_arguments(verbose=False)
        return d

    def test_fictional_precedents_and_adverse_authority(self):
        d = self.law_case()
        p1 = d.arguments[0]
        self.assertIn("prec_apex_2019", [p.id for p in p1.retrieved])
        certainty, label = LegalUncertaintyEvaluator(d).certainty_from_retrieval(p1)
        self.assertIn("contested by Apex Data", label)
        for p in p1.retrieved:  # without the adverse precedent certainty would be higher
            if p.favours == "Defendant":
                p.favours = None
        self.assertGreater(LegalUncertaintyEvaluator(d).certainty_from_retrieval(p1)[0], certainty)

    def test_binary_csp_constraint(self):
        d = load_case()
        csp = AdmissibilityCSP(d)
        self.assertEqual(csp.failed_constraints(d.evidence_by_id("e_arjun_email")), ["Contents of document"])
        email = d.evidence_by_id("e_email")
        email.authenticity_score, email.has_certificate = 0.9, True  # once the document is proved...
        self.assertEqual(csp.failed_constraints(d.evidence_by_id("e_arjun_email")), [])  # ...the oral account stands

    def test_counterarguments_from_testimony(self):
        found = extract_counterarguments(load_case())
        karan = [(c["kind"], tuple(c["attacks"])) for c in found if c["witness"] == "w_karan"]
        self.assertIn(("contradiction", ("p1",)), karan)
        self.assertIn(("retraction", ("d1",)), karan)

    def test_rule_elements_from_legal_text(self):
        d = load_case()
        rule = next(a for a in d.case_authorities if a["id"] == "rule_policy_7b")
        found = extract_rule_elements(rule["text"], d)
        self.assertIn("f_leak", found["facts"])
        self.assertIn("breach of contract", found["conditions"])

    def test_rl_reward_terms(self):
        env = InvestigationEnv(load_case(), "f_present", side="Plaintiff")
        self.assertFalse(env.contradiction_found)  # only the defence's items are on the record
        env.step("Interview_w_guard")
        _, reward, _ = env.step("Inspect_e_cctv")
        self.assertTrue(env.contradiction_found)  # CCTV now disagrees with the VPN log
        self.assertIn("f_present", env.supported_facts)

    def test_evidence_minimax(self):
        d = self.law_case()
        score, line = EvidenceMinimax(d, budget=2).best_order()
        self.assertEqual([s for s, _ in line], ["Plaintiff", "Defendant", "Plaintiff", "Defendant"])
        for side, e in line:
            if e:
                self.assertEqual(d.evidence_by_id(e).offered_by, side)

    def test_rebuttal_reexamination_and_judge_on_arguments(self):
        d = load_case()
        r = LocalRetriever()
        retrieve_precedents(d, r, verbose=False)
        LegalUncertaintyEvaluator(d).evaluate_arguments(verbose=False)
        h = Hearing(d, r, llm=None, rl_episodes=300, verbose=False)
        result = h.run()
        kinds = [x["kind"] for x in h.exchange]
        self.assertIn("response", kinds)
        self.assertIn("rebuttal", kinds)
        self.assertTrue(any("Re-examination" in n for _, n in h.notes))
        self.assertEqual(set(result["strongest_arguments"]), {"Plaintiff", "Defendant"})
        self.assertIn("strongest argument is", result["text"])

    def test_civil_standard_changes_verdict(self):
        pipe = Pipeline(DEFAULT_CASE, LocalRetriever(), threshold=0.5, rl_episodes=300, verbose=False)
        self.assertTrue(pipe.run()["claim_established"])


class ChromaDB(unittest.TestCase):
    """Runs only when the team's chroma_db folder is present."""

    def setUp(self):
        from src.simulator.legal_kb import DEFAULT_CHROMA_DIR, find_chroma_dir
        self.path = find_chroma_dir(DEFAULT_CHROMA_DIR)
        if self.path is None:
            self.skipTest("no chroma_db in the project folder")

    def test_keyword_search_returns_supreme_court_paragraphs(self):
        from src.simulator.legal_kb import ChromaKeywordRetriever
        hits = ChromaKeywordRetriever(self.path).search("certificate electronic record secondary evidence admissibility", 3)
        self.assertTrue(hits)
        self.assertTrue(all(h.source == "chroma" and 0 < h.relevance <= 1 for h in hits))

    def test_case_authorities_kept_beside_chroma(self):
        from src.simulator.legal_kb import get_retriever
        d = load_case()
        retrieve_precedents(d, get_retriever(verbose=False), verbose=False)
        p3 = next(a for a in d.arguments if a.id == "p3")
        self.assertIn("prec_orion_2016", [p.id for p in p3.retrieved])
        self.assertTrue(any(p.source == "chroma" for a in d.arguments for p in a.retrieved))


class Module5(unittest.TestCase):
    def test_grounding_rejects_unknown_ids_numbers_and_times(self):
        ok, _ = check_grounding("Logs show access [e_logs].", ["e_logs"], {"e_logs"})
        self.assertTrue(ok)
        self.assertFalse(check_grounding("He confessed [e_x].", ["e_x"], {"e_logs"})[0])
        self.assertFalse(check_grounding("I am 99% sure.", [], set(), draft="I am fairly sure.")[0])
        self.assertFalse(check_grounding("It was 01:15.", [], set(), knowledge="around 23:30")[0])
        draft = "The server log shows the download at 23:40, so f_access stands at 74.5%."
        self.assertFalse(check_grounding("Arjun, your bias towards me is evident.", [], set(), draft=draft, min_overlap=0.5)[0])
        self.assertFalse(check_grounding("The server log shows the download.", [], set(), draft=draft, keep_numbers=True)[0])
        self.assertTrue(check_grounding("The server log shows the download at 23:40; f_access stands at 74.5%.", [],
                                        {"f_access"}, draft=draft, min_overlap=0.5, keep_numbers=True)[0])

    def test_hearing_end_to_end(self):  # A1, A4
        d = load_case()
        r = LocalRetriever()
        retrieve_precedents(d, r, verbose=False)
        LegalUncertaintyEvaluator(d).evaluate_arguments(verbose=False)
        h = Hearing(d, r, llm=None, rl_episodes=300, verbose=False)
        result = h.run()
        self.assertEqual(set(result["excluded"]), {"e_email", "e_arjun_email", "e_tip", "e_memo"})
        self.assertFalse(result["claim_established"])
        self.assertAlmostEqual(result["probabilities"]["f_access"], 0.745, places=3)
        self.assertTrue(h.replans)
        known = h.known_ids
        for u in h.transcript:
            self.assertTrue(set(u.cites) <= known, u)


if __name__ == "__main__":
    unittest.main()
