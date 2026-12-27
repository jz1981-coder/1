import unittest

from knife_reasoning_kernel import _evaluate_strategy_core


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
                    {"outcome": "external constraint active", "operator_branch_id": "A", "next_path": "resolve external constraint",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "conflicts"},
                                           {"mechanism_id": "M2", "interpretation": "supports"},
                                           {"mechanism_id": "M3", "interpretation": "unresolved"}]},
                    {"outcome": "external constraint inactive", "operator_branch_id": "B", "next_path": "trace internal transfer",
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


def k04_candidate():
    return {
        "operator_id": "K04",
        "source_atom_ids": ["D4"],
        "disable_conditions": ["path roles known", "same state window", "one target boundary"],
        "result_branches": [{"branch_id": "A"}, {"branch_id": "B"}],
    }


def k04_operator_application():
    return {
        "operator_id": "K04",
        "action_realization": "Compare input and output at one unresolved boundary in the same active fault window.",
        "matched_trigger_fact_ids": ["F-IN", "F-OUT-ABSENT"],
        "disable_condition_checks": [
            {"condition_index": 0, "status": "not_triggered", "basis_fact_ids": ["F-IN"]},
            {"condition_index": 1, "status": "not_triggered", "basis_fact_ids": [], "application_constraint": "same fault-state window"},
            {"condition_index": 2, "status": "not_triggered", "basis_fact_ids": [], "application_constraint": "one named boundary only"},
        ],
        "branch_mapping": [
            {"operator_branch_id": "A", "case_outcome_id": "external constraint active"},
            {"operator_branch_id": "B", "case_outcome_id": "external constraint inactive"},
        ],
    }


class KnifeReasoningKernelTests(unittest.TestCase):
    def test_strategy_operators_select_best_request(self):
        result = _evaluate_strategy_core(base_packet())
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_request_id"], "R2")

    def test_distinct_outcome_signatures_break_equal_information_ties(self):
        packet = base_packet()
        # R1 and R2 have identical worst-case survivors, total survivors and cost.
        # R1's two outcomes leave the same mechanisms alive; R2's outcomes differ.
        packet["information_requests"][0]["burden_level"] = 1
        packet["information_requests"][0]["intrusion_level"] = 0
        packet["information_requests"][2]["availability"] = "unavailable"
        packet["information_requests"][2]["access_status"] = "blocked"
        packet["information_requests"][2]["safety_status"] = "blocked"

        def effects(survivors):
            return [
                {"mechanism_id": mid,
                 "interpretation": "supports" if mid in survivors else "conflicts"}
                for mid in ("M1", "M2", "M3")
            ]

        r1 = packet["information_requests"][0]
        r1["expected_outcomes"][0]["mechanism_effects"] = effects({"M1", "M2"})
        r1["expected_outcomes"][1]["mechanism_effects"] = effects({"M1", "M2"})

        r2 = packet["information_requests"][1]
        r2["burden_level"] = 1
        r2["intrusion_level"] = 0
        r2["expected_outcomes"][0]["mechanism_effects"] = effects({"M1", "M2"})
        r2["expected_outcomes"][1]["mechanism_effects"] = effects({"M1", "M3"})

        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_request_id"], "R2")
        self.assertEqual(result["ranked_request_ids"][:2], ["R2", "R1"])
        self.assertEqual(result["selection_basis"]["negative_distinct_outcome_signature_count"], -2)
        self.assertEqual(result["selection_basis"]["negative_pairwise_separable_mechanism_pairs"], -3)

    def test_support_and_unresolved_are_not_collapsed(self):
        packet = base_packet()
        # Make R3 inadmissible so the comparison is only between R1 and R2.
        packet["information_requests"][2]["availability"] = "unavailable"
        packet["information_requests"][2]["access_status"] = "blocked"
        packet["information_requests"][2]["safety_status"] = "blocked"

        def tri_state(m1, m2="unresolved", m3="unresolved"):
            return [
                {"mechanism_id": "M1", "interpretation": m1},
                {"mechanism_id": "M2", "interpretation": m2},
                {"mechanism_id": "M3", "interpretation": m3},
            ]

        r1 = packet["information_requests"][0]
        r1["expected_outcomes"][0]["mechanism_effects"] = tri_state("supports")
        r1["expected_outcomes"][1]["mechanism_effects"] = tri_state("unresolved")
        r2 = packet["information_requests"][1]
        r2["expected_outcomes"][0]["mechanism_effects"] = tri_state("unresolved")
        r2["expected_outcomes"][1]["mechanism_effects"] = tri_state("unresolved")

        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_request_id"], "R1")
        self.assertEqual(result["selection_basis"]["negative_distinct_outcome_signature_count"], -2)
        self.assertEqual(result["selection_basis"]["negative_pairwise_separable_mechanism_pairs"], -2)
        self.assertEqual(result["selection_basis"]["negative_discriminating_branch_count"], -1)

    def test_experience_action_requires_retrieved_operator_and_snapshot(self):
        packet = base_packet()
        packet["information_requests"][1]["experience_atom_id"] = "D4"
        packet["information_requests"][1]["strategy_operator_id"] = "K04"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("requires retrieved strategy operators" in e for e in result["errors"]))

    def test_experience_action_rejects_unretrieved_operator(self):
        packet = base_packet()
        packet["information_requests"][1]["experience_atom_id"] = "D4"
        packet["information_requests"][1]["strategy_operator_id"] = "K04"
        packet["experience_atom_operator_retrieval"] = [
            {"operator_id": "K05", "source_atom_ids": ["B3"]}
        ]
        packet["engine_snapshot_id"] = "SNAP-1"
        packet["experience_atom_snapshot_id"] = "SNAP-1"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("operator not retrieved" in e for e in result["errors"]))

    def test_experience_action_rejects_atom_not_linked_to_operator(self):
        packet = base_packet()
        packet["information_requests"][1]["experience_atom_id"] = "B3"
        packet["information_requests"][1]["strategy_operator_id"] = "K04"
        packet["information_requests"][1]["operator_application"] = k04_operator_application()
        packet["experience_atom_operator_retrieval"] = [k04_candidate()]
        packet["engine_snapshot_id"] = "SNAP-1"
        packet["experience_atom_snapshot_id"] = "SNAP-1"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("not linked to retrieved operator" in e for e in result["errors"]))

    def test_experience_action_rejects_stale_retrieval_snapshot(self):
        packet = base_packet()
        packet["information_requests"][1]["experience_atom_id"] = "D4"
        packet["information_requests"][1]["strategy_operator_id"] = "K04"
        packet["information_requests"][1]["operator_application"] = k04_operator_application()
        packet["experience_atom_operator_retrieval"] = [k04_candidate()]
        packet["engine_snapshot_id"] = "SNAP-2"
        packet["experience_atom_snapshot_id"] = "SNAP-1"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("snapshot is stale" in e for e in result["errors"]))

    def test_experience_operator_cannot_map_branches_to_invented_case_outcomes(self):
        packet = base_packet()
        packet["information_requests"][1]["experience_atom_id"] = "D4"
        packet["information_requests"][1]["strategy_operator_id"] = "K04"
        application = k04_operator_application()
        application["branch_mapping"][0]["case_outcome_id"] = "OUTCOME-A"
        packet["information_requests"][1]["operator_application"] = application
        packet["experience_atom_operator_retrieval"] = [k04_candidate()]
        packet["engine_snapshot_id"] = "SNAP-1"
        packet["experience_atom_snapshot_id"] = "SNAP-1"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("same operator_branch_id" in e for e in result["errors"]))

    def test_experience_operator_rejects_swapped_semantic_branch_binding(self):
        packet = base_packet()
        packet["information_requests"][1]["experience_atom_id"] = "D4"
        packet["information_requests"][1]["strategy_operator_id"] = "K04"
        application = k04_operator_application()
        application["branch_mapping"] = [
            {"operator_branch_id": "A", "case_outcome_id": "external constraint inactive"},
            {"operator_branch_id": "B", "case_outcome_id": "external constraint active"},
        ]
        packet["information_requests"][1]["operator_application"] = application
        packet["experience_atom_operator_retrieval"] = [k04_candidate()]
        packet["engine_snapshot_id"] = "SNAP-1"
        packet["experience_atom_snapshot_id"] = "SNAP-1"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("same operator_branch_id" in e for e in result["errors"]))

    def test_retrieved_experience_operator_can_be_selected_and_preserved(self):
        packet = base_packet()
        packet["information_requests"][1]["experience_atom_id"] = "D4"
        packet["information_requests"][1]["strategy_operator_id"] = "K04"
        packet["information_requests"][1]["operator_application"] = k04_operator_application()
        packet["experience_atom_operator_retrieval"] = [k04_candidate()]
        packet["engine_snapshot_id"] = "SNAP-1"
        packet["experience_atom_snapshot_id"] = "SNAP-1"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_request_id"], "R2")
        self.assertEqual(result["selected_strategy_operator_id"], "K04")
        self.assertEqual(result["selected_experience_atom_id"], "D4")

    def test_three_methods_must_change_strategy_not_just_be_quoted(self):
        packet = base_packet()
        packet["mentor_operations"][0]["generated_request_ids"] = []
        result = _evaluate_strategy_core(packet)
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
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "selected")
        self.assertNotEqual(result["selected_request_id"], "R4")

    def test_path_trace_operator_must_target_a_real_unresolved_boundary(self):
        packet = base_packet()
        packet["mentor_operations"][0]["target_boundary"] = "invented internal gearbox"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("target_boundary must exist" in e for e in result["errors"]))

    def test_outside_in_operator_cannot_generate_only_an_internal_measurement(self):
        packet = base_packet()
        packet["information_requests"][1]["source_type"] = "approved_measurement"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("outside-in operation must create" in e for e in result["errors"]))

    def test_field_reconstruction_operator_cannot_be_satisfied_by_oem_drawing_only(self):
        packet = base_packet()
        packet["information_requests"][2]["source_type"] = "OEM_document"
        packet["information_requests"][2]["availability"] = "confirmed"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("field reconstruction must yield" in e for e in result["errors"]))

    def test_no_safe_access_fails_closed(self):
        packet = base_packet()
        for req in packet["information_requests"]:
            req["safety_status"] = "unknown"
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "no_action")

    def test_methodology_generalizes_across_domains(self):
        for domain in ("mechanical", "electrical", "hydraulic", "control_software"):
            result = _evaluate_strategy_core(base_packet(domain))
            self.assertEqual(result["status"], "selected", domain)


    def test_c955_development_replay_prefers_field_accessible_external_constraint_question(self):
        packet = {
            "case_id": "C955-DEV-REPLAY-NOT-BLIND",
            "engine_mechanism_ids": ["M1", "M2", "M3", "M4", "M5"],
            "functional_path": {
                "nodes": [
                    {"role": "input", "description": "handwheel operator input", "epistemic_status": "observed"},
                    {"role": "transfer", "description": "unknown path from handwheel to adjustment output", "epistemic_status": "unknown"},
                    {"role": "constraint", "description": "possible external restraint or load", "epistemic_status": "unknown"},
                    {"role": "output", "description": "roller-gap adjustment output", "epistemic_status": "observed"},
                ],
                "coverage_limit": "no internal topology, lock design, or support structure is assumed",
                "unresolved_boundaries": [
                    "handwheel-to-adjustment boundary", "external constraint boundary", "visible field interface"
                ],
            },
            "mentor_operations": [
                {"mentor": "道电份子", "operation": "trace_path", "status": "applied",
                 "grounding": "handwheel input is reported immovable while roller gap cannot be adjusted",
                 "causal_invariant": "locate the boundary where input fails to produce output",
                 "target_analogue": "handwheel-to-adjustment functional path",
                 "nontransferable_boundary": "do not assume screw, gear, hydraulic, or electric topology",
                 "counterfactual_without_method": "request would remain a vague visual inspection",
                 "decision_delta": "turns two symptoms into a boundary-specific information request",
                 "would_change_request_set": True, "target_boundary": "handwheel-to-adjustment boundary",
                 "changed_unknown": "transmission boundary", "strategy_effect": "trace input to gap output",
                 "generated_request_ids": ["R1"]},
                {"mentor": "布衣说电气", "operation": "outside_in", "status": "applied",
                 "grounding": "an external restraint could prevent adjustment without internal transmission failure",
                 "causal_invariant": "test accessible external constraints before invasive internal inspection",
                 "target_analogue": "external lock/retaining/constraint state",
                 "nontransferable_boundary": "do not infer a lock exists from the symptom",
                 "counterfactual_without_method": "the external-constraint question would be omitted",
                 "decision_delta": "adds a low-burden external-constraint question before internal inspection",
                 "would_change_request_set": True, "target_boundary": "external constraint boundary",
                 "changed_unknown": "external lock/constraint state", "strategy_effect": "separate visible external restraint from internal binding",
                 "generated_request_ids": ["R2"]},
                {"mentor": "钱佬说实操", "operation": "reconstruct_from_field", "status": "applied",
                 "grounding": "complete drawings and OEM procedures are not assumed available",
                 "causal_invariant": "reconstruct functional interfaces from what can be safely observed on the actual machine",
                 "target_analogue": "visible handwheel-to-adjustment interface",
                 "nontransferable_boundary": "external appearance cannot prove hidden internal construction",
                 "counterfactual_without_method": "Knife would request drawings instead of field evidence",
                 "decision_delta": "creates a guarded external-observation alternative to drawings",
                 "would_change_request_set": True, "target_boundary": "visible field interface",
                 "changed_unknown": "visible handwheel-to-adjustment linkage", "strategy_effect": "reconstruct only the minimum visible functional path",
                 "generated_request_ids": ["R3"]},
            ],
            "information_requests": [
                {"request_id": "R1", "action_id": "ACT-R1", "target_unknown": "transmission boundary",
                 "target_boundary": "handwheel-to-adjustment boundary",
                 "question": "From the operator's existing recollection, what changed immediately before the handwheel first became immovable?",
                 "source_type": "operator_question", "availability": "confirmed", "access_status": "pass",
                 "safety_status": "pass", "burden_level": 2, "intrusion_level": 0,
                 "expected_outcomes": [
                    {"outcome": "failure followed adjustment/maintenance", "next_path": "check the changed interface and work history",
                     "mechanism_effects": [{"mechanism_id": mid, "interpretation": "unresolved"} for mid in ["M1","M2","M3","M4","M5"]]},
                    {"outcome": "no preceding intervention recalled", "next_path": "trace the static input/output path",
                     "mechanism_effects": [{"mechanism_id": mid, "interpretation": "unresolved"} for mid in ["M1","M2","M3","M4","M5"]]},
                ]},
                {"request_id": "R2", "action_id": "ACT-R2", "target_unknown": "external lock/constraint state",
                 "target_boundary": "external constraint boundary",
                 "question": "Without trying the handwheel again, can the operator identify whether the adjustment assembly has an externally visible locking/retaining control, and what its state was when the handwheel first jammed?",
                 "source_type": "operator_question", "availability": "confirmed", "access_status": "pass",
                 "safety_status": "pass", "burden_level": 1, "intrusion_level": 0,
                 "expected_outcomes": [
                    {"outcome": "visible external restraint was engaged", "next_path": "verify that restraint's function/state before considering internal seizure",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "unresolved"}, {"mechanism_id": "M2", "interpretation": "supports"}, {"mechanism_id": "M3", "interpretation": "unresolved"}, {"mechanism_id": "M4", "interpretation": "unresolved"}, {"mechanism_id": "M5", "interpretation": "unresolved"}]},
                    {"outcome": "visible external restraint was released", "next_path": "trace the handwheel-to-adjustment transmission boundary",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "unresolved"}, {"mechanism_id": "M2", "interpretation": "conflicts"}, {"mechanism_id": "M3", "interpretation": "unresolved"}, {"mechanism_id": "M4", "interpretation": "unresolved"}, {"mechanism_id": "M5", "interpretation": "unresolved"}]},
                    {"outcome": "no external restraint can be confirmed", "next_path": "reconstruct visible interfaces; do not exclude hidden constraints",
                     "mechanism_effects": [{"mechanism_id": mid, "interpretation": "unresolved"} for mid in ["M1","M2","M3","M4","M5"]]},
                ]},
                {"request_id": "R3", "action_id": "ACT-R3", "target_unknown": "visible handwheel-to-adjustment linkage",
                 "target_boundary": "visible field interface",
                 "question": "With the machine in its prescribed safe state, can the external connection path from handwheel to adjustment assembly be seen without removing guards or touching parts?",
                 "source_type": "external_visual", "availability": "unknown", "access_status": "unknown",
                 "safety_status": "unknown", "burden_level": 2, "intrusion_level": 0,
                 "expected_outcomes": [
                    {"outcome": "visible discontinuity at handwheel interface", "next_path": "verify the input coupling/interface",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "unresolved"}, {"mechanism_id": "M2", "interpretation": "unresolved"}, {"mechanism_id": "M3", "interpretation": "unresolved"}, {"mechanism_id": "M4", "interpretation": "supports"}, {"mechanism_id": "M5", "interpretation": "unresolved"}]},
                    {"outcome": "visible path appears continuous", "next_path": "continue tracing downstream constraint and output support",
                     "mechanism_effects": [{"mechanism_id": "M1", "interpretation": "unresolved"}, {"mechanism_id": "M2", "interpretation": "unresolved"}, {"mechanism_id": "M3", "interpretation": "unresolved"}, {"mechanism_id": "M4", "interpretation": "conflicts"}, {"mechanism_id": "M5", "interpretation": "unresolved"}]},
                ]},
            ],
        }
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "selected")
        self.assertEqual(result["selected_request_id"], "R2")
        self.assertNotIn("OEM_document", [
            request["source_type"] for request in packet["information_requests"]
            if request["request_id"] == result["selected_request_id"]
        ])

    def _adaptive_requests(self):
        packet = base_packet()
        for index, request in enumerate(packet["information_requests"][:2]):
            operator_id = f"K0{index+1}"
            request["strategy_operator_id"] = operator_id
            request["experience_atom_id"] = f"D{index+1}"
            request["operator_application"] = {
                "operator_id": operator_id,
                "action_realization": "Apply the retrieved method to this case boundary.",
                "matched_trigger_fact_ids": [f"F{index+1}"],
            }
            request["state_window"] = "fault_active"
            request["trigger_window"] = "startup_transition"
            request["work_state"] = "normal_production"
            request["measure"] = f"measure_{index+1}"
            request["instrument_or_source"] = "existing approved source"
        return packet["information_requests"][:2]

    def test_method_driven_adaptive_plan_routes_second_request_by_first_result(self):
        from knife_reasoning_kernel import _adaptive_observation_plans
        requests = self._adaptive_requests()
        plans = _adaptive_observation_plans(requests, ["M1", "M2", "M3"])
        self.assertTrue(plans)
        plan = next(row for row in plans if row["first_request_id"] == "R1")
        self.assertTrue(plan["branch_routes"])
        self.assertTrue(all(row["next_request_id"] == "R2" for row in plan["branch_routes"]))
        self.assertIn("no joint outcome", plan["notice"])

    def test_adaptive_plan_rejects_mismatched_state_or_trigger_windows(self):
        from knife_reasoning_kernel import _adaptive_observation_plans
        requests = self._adaptive_requests()
        requests[1]["trigger_window"] = "steady_state"
        self.assertEqual(_adaptive_observation_plans(requests, ["M1", "M2", "M3"]), [])

    def test_adaptive_plan_does_not_route_to_duplicate_action_id(self):
        from knife_reasoning_kernel import _adaptive_observation_plans
        requests = self._adaptive_requests()
        requests[1]["action_id"] = requests[0]["action_id"]
        self.assertEqual(_adaptive_observation_plans(requests, ["M1", "M2", "M3"]), [])

    def test_adaptive_plan_rejects_same_measurement_with_different_ids(self):
        from knife_reasoning_kernel import _adaptive_observation_plans
        requests = self._adaptive_requests()
        for request in requests:
            request["target_unknown"] = "same unknown"
            request["target_boundary"] = "same boundary"
            request["measure"] = "same physical measurement"
            request["instrument_or_source"] = "same existing source"
            request["source_type"] = "approved_measurement"
        requests[1]["request_id"] = "DIFFERENT-ID"
        requests[1]["action_id"] = "DIFFERENT-ACTION"
        self.assertEqual(_adaptive_observation_plans(requests, ["M1", "M2", "M3"]), [])

    def test_adaptive_plan_requires_bound_method_application_not_a_provenance_label(self):
        from knife_reasoning_kernel import _adaptive_observation_plans
        requests = self._adaptive_requests()
        requests[0].pop("operator_application")
        self.assertEqual(_adaptive_observation_plans(requests, ["M1", "M2", "M3"]), [])

    def test_all_engine_mechanisms_must_be_interpreted(self):
        packet = base_packet()
        packet["information_requests"][0]["expected_outcomes"][0]["mechanism_effects"].pop()
        result = _evaluate_strategy_core(packet)
        self.assertEqual(result["status"], "rejected")
        self.assertTrue(any("every Engine mechanism" in e for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
