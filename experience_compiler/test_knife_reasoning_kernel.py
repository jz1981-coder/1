import unittest

from knife_reasoning_kernel import evaluate_strategy


def base_packet(domain="mechanical"):
    return {
        "case_id": "SYNTH-" + domain,
        "engine_mechanism_ids": ["M1", "M2", "M3"],
        "functional_path": {
            "domain": domain,
            "nodes": [
                {"role": "input", "description": "operator/control/energy input", "epistemic_status": "observed"},
                {"role": "transfer", "description": "transmission or signal path", "epistemic_status": "unknown"},
                {"role": "constraint", "description": "external constraint/load/enable condition", "epistemic_status": "unknown"},
                {"role": "output", "description": "expected output", "epistemic_status": "observed"},
            ],
            "coverage_limit": "internal construction and state-dependent load are not yet known",
            "unresolved_boundaries": ["transfer-to-output boundary", "external constraint boundary", "visible functional interfaces"],
        },
        "mentor_operations": [
            {"mentor": "道电份子", "operation": "trace_path", "status": "applied",
             "grounding": "input exists but output is absent/intermittent", "causal_invariant": "preserve causal boundary relation", "target_analogue": "corresponding target-system boundary", "nontransferable_boundary": "source-specific parts and values are not transferred", "counterfactual_without_method": "the associated request would be absent or broader", "decision_delta": "narrows one unresolved boundary into a testable request", "would_change_request_set": True,
             "target_boundary": "transfer-to-output boundary", "changed_unknown": "transfer boundary",
             "strategy_effect": "request compares input/output boundary states",
             "generated_request_ids": ["R1"]},
            {"mentor": "布衣说电气", "operation": "outside_in", "status": "applied",
             "grounding": "external enable/load/constraint can mimic internal failure", "causal_invariant": "preserve causal boundary relation", "target_analogue": "corresponding target-system boundary", "nontransferable_boundary": "source-specific parts and values are not transferred", "counterfactual_without_method": "the associated request would be absent or broader", "decision_delta": "narrows one unresolved boundary into a testable request", "would_change_request_set": True,
             "target_boundary": "external constraint boundary", "changed_unknown": "external constraint state",
             "strategy_effect": "adds a low-intrusion external-condition request before internal inspection",
             "generated_request_ids": ["R2"]},
            {"mentor": "钱佬说实操", "operation": "reconstruct_from_field", "status": "applied",
             "grounding": "complete drawings are not assumed available", "causal_invariant": "preserve causal boundary relation", "target_analogue": "corresponding target-system boundary", "nontransferable_boundary": "source-specific parts and values are not transferred", "counterfactual_without_method": "the associated request would be absent or broader", "decision_delta": "narrows one unresolved boundary into a testable request", "would_change_request_set": True,
             "target_boundary": "visible functional interfaces", "changed_unknown": "field connection topology",
             "strategy_effect": "replaces drawing demand with a field-reconstructable interface question",
             "generated_request_ids": ["R3"]},
        ],
        "information_requests": [
            {
                "request_id": "R1", "action_id": "ACT-R1", "target_unknown": "transfer boundary", "target_boundary": "transfer-to-output boundary",
                "question": "At which accessible boundary does the expected input cease to appear?",
                "source_type": "approved_measurement", "availability": "confirmed",
                "access_status": "pass", "safety_status": "pass",
                "burden_level": 2, "intrusion_level": 1,
                "expected_outcomes": [
                    {"outcome": "input present output absent", "next_path": "inspect transfer boundary",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports"},
                                           {"mechanism_id": "M2", "interpretation": "conflicts"},
                                           {"mechanism_id": "M3", "interpretation": "unresolved"}]},
                    {"outcome": "input and output both absent", "next_path": "inspect upstream source/enable",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts"},
                                           {"mechanism_id": "M2", "interpretation": "supports"},
                                           {"mechanism_id": "M3", "interpretation": "unresolved"}]},
                ],
            },
            {
                "request_id": "R2", "action_id": "ACT-R2", "target_unknown": "external constraint state", "target_boundary": "external constraint boundary",
                "question": "Can the external enable/load/constraint state be confirmed from the normal indicator or existing status?",
                "source_type": "operator_question", "availability": "confirmed",
                "access_status": "pass", "safety_status": "pass",
                "burden_level": 1, "intrusion_level": 0,
                "expected_outcomes": [
                    {"outcome": "external constraint active", "next_path": "resolve external constraint",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts"},
                                           {"mechanism_id": "M2", "interpretation": "supports"},
                                           {"mechanism_id": "M3", "interpretation": "unresolved"}]},
                    {"outcome": "external constraint inactive", "next_path": "trace internal transfer",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports"},
                                           {"mechanism_id": "M2", "interpretation": "conflicts"},
                                           {"mechanism_id": "M3", "interpretation": "unresolved"}]},
                ],
            },
            {
                "request_id": "R3", "action_id": "ACT-R3", "target_unknown": "field connection topology", "target_boundary": "visible functional interfaces",
                "question": "Without removing guards or touching the equipment, what visible interface connects the input side to the output side?",
                "source_type": "external_visual", "availability": "confirmed",
                "access_status": "pass", "safety_status": "pass",
                "burden_level": 1, "intrusion_level": 0,
                "expected_outcomes": [
                    {"outcome": "visible direct coupling", "next_path": "test direct coupling",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "supports"},
                                           {"mechanism_id": "M2", "interpretation": "conflicts"},
                                           {"mechanism_id": "M3", "interpretation": "unresolved"}]},
                    {"outcome": "visible external lock/constraint", "next_path": "verify constraint state",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts"},
                                           {"mechanism_id": "M2", "interpretation": "supports"},
                                           {"mechanism_id": "M3", "interpretation": "unresolved"}]},
                ],
            },
        ],
    }


class KnifeReasoningKernelTests(unittest.TestCase):
    def test_strategy_operators_select_best_request(self):
        result = evaluate_strategy(base_packet())
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_request_id"], "R2")

    def test_three_methods_must_change_strategy_not_just_be_quoted(self):
        packet = base_packet()
        packet["mentor_operations"][0]["generated_request_ids"] = []
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("must generate/reshape" in e for e in result["errors"]))

    def test_unavailable_oem_drawing_is_not_selected(self):
        packet = base_packet()
        packet["information_requests"].append({
            "request_id": "R4", "action_id": "ACT-R4", "target_unknown": "OEM internal design",
            "target_boundary": "internal topology", "question": "Is an OEM drawing available?",
            "source_type": "OEM_document", "availability": "unknown", "access_status": "unknown",
            "safety_status": "pass", "burden_level": 4, "intrusion_level": 0,
            "expected_outcomes": [
                {"outcome": "drawing available", "next_path": "compare drawing to field", "mechanism_effects": [
                    {"mechanism_id": "M1", "interpretation": "unresolved"}, {"mechanism_id": "M2", "interpretation": "unresolved"}, {"mechanism_id": "M3", "interpretation": "unresolved"}]},
                {"outcome": "drawing unavailable", "next_path": "reconstruct from field", "mechanism_effects": [
                    {"mechanism_id": "M1", "interpretation": "unresolved"}, {"mechanism_id": "M2", "interpretation": "unresolved"}, {"mechanism_id": "M3", "interpretation": "unresolved"}]}
            ]
        })
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "selected")
        self.assertNotEqual(result["selected_request_id"], "R4")

    def test_no_safe_access_fails_closed(self):
        packet = base_packet()
        for req in packet["information_requests"]:
            req["safety_status"] = "unknown"
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "no_action")

    def test_methodology_generalizes_across_domains(self):
        for domain in ("mechanical", "electrical", "hydraulic", "control_software"):
            result = evaluate_strategy(base_packet(domain))
            self.assertEqual(result["status"], "selected", domain)

    def test_all_engine_mechanisms_must_be_interpreted(self):
        packet = base_packet()
        packet["information_requests"][0]["expected_outcomes"][0]["mechanism_effects"].pop()
        result = evaluate_strategy(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("every Engine mechanism" in e for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
