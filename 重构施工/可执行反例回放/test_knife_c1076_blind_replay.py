import unittest

from knife_prediction_derivation import build_knife_prediction_context, validate_knife_predictions
from knife_discrimination_analysis import analyze_knife_discrimination

CASE_ID = "C1076"
AXIS = "chain_traverse_resistance_profile"
PRECONDITIONS = ["machine_stopped", "energy_isolated", "manual_traverse_authorized"]
KNOWLEDGE = ["L1-v2.44-§10.7"]

CANDIDATES = [
    ("ROW-A", "M-C1076-A", "R-C1076-A", "V1",
     "A fixed foreign object or local deformation intrudes into the chain path at station 3.",
     "A physical obstruction creates a localized resistance peak at a fixed path coordinate."),
    ("ROW-B", "M-C1076-B", "R-C1076-B", "V1",
     "The station-3 stopper or positioning element remains inside the chain travel envelope.",
     "A non-retracted stopper creates resistance at its engagement coordinate."),
    ("ROW-C", "M-C1076-C", "R-C1076-C", "V1",
     "A local chain roller, idler, or bearing is seized or rough.",
     "A rolling-element defect creates resistance recurring with roller rotation phase."),
    ("ROW-D", "M-C1076-D", "R-C1076-D", "V1",
     "The chain guide alignment or tension is outside its specified range.",
     "Misalignment or excessive tension creates distributed side friction across a guide section."),
]

SIGNATURES = [
    {"profile": "localized_spike", "coordinate": "fixed_station3_point", "contact": "obstruction_witness"},
    {"profile": "localized_spike", "coordinate": "stopper_engagement_point", "contact": "stopper_surface"},
    {"profile": "periodic", "coordinate": "roller_rotation_phase", "contact": "rolling_roughness"},
    {"profile": "distributed", "coordinate": "guide_section", "contact": "continuous_side_rub"},
]

def make_handoff():
    rows, definitions = [], {}
    for row_ref, mid, rid, rev, claim, process in CANDIDATES:
        identity = {"mechanism_id": mid, "registration_id": rid, "revision_id": rev}
        rows.append({
            "view_row_id": row_ref, "composition_type": "single_mechanism",
            "member_registrations": [dict(identity)],
        })
        definitions[rid] = {
            "identity_snapshot": dict(identity),
            "definition_source_ref": "SYNTHETIC-ENGINE-DEFINITION-" + rid,
            "axis_sources": {AXIS: "SYNTHETIC-ENGINE-AXIS-" + rid},
            "knowledge_refs": KNOWLEDGE,
            "definition_projection": {
                "causal_subject": "chain conveyor at station 3",
                "causal_process": process,
                "operating_preconditions": PRECONDITIONS,
                "result_boundary": claim,
                "falsifiable_axis": [AXIS],
                "counterfactual_prediction": "A valid, fully covered traverse without the predicted resistance pattern contradicts this mechanism.",
            },
        }
    return {
        "case_id": CASE_ID,
        "state_packet_ref": "STATE-C1076-SIM-01",
        "symptom_facts": [
            {"fact_id": "S1", "description": "chain stalls at station 3", "source_ref": "C1076-SYMPTOM-ROW", "materiality": "critical"},
            {"fact_id": "S2", "description": "overload protection trips", "source_ref": "C1076-SYMPTOM-ROW", "materiality": "critical"},
            {"fact_id": "S3", "description": "manual push resistance is high", "source_ref": "C1076-SYMPTOM-ROW", "materiality": "critical"},
        ],
        "candidate_snapshot": {
            "snapshot_id": "CV-C1076-SIM-01", "case_id": CASE_ID, "rows": rows,
        },
        "mechanism_definitions": definitions,
    }

def make_predictions():
    rows = []
    for i, (row_ref, mid, rid, rev, claim, process) in enumerate(CANDIDATES):
        rows.append({
            "knife_prediction_id": "KP-C1076-" + str(i + 1),
            "candidate_ref": row_ref,
            "identity_snapshot": {"mechanism_id": mid, "registration_id": rid, "revision_id": rev},
            "source_engine_axis_ref": "SYNTHETIC-ENGINE-AXIS-" + rid,
            "axis_semantics_key": AXIS,
            "knowledge_basis_refs": KNOWLEDGE,
            "operating_preconditions": PRECONDITIONS,
            "observation_target": "chain and station-3 travel path",
            "physical_quantity": "manual traverse resistance profile",
            "measurement_point_or_node": "chain travel path from station-3 entry through exit",
            "trigger_window": "full path traverse, if separately authorized",
            "machine_state": "stopped_and_verified_isolated",
            "expected_if_mechanism_true": process,
            "expected_outcome_signature": SIGNATURES[i],
            "falsifying_result": "A valid, fully covered traverse shows none of this candidate's predicted resistance pattern.",
            "falsifying_outcome_signature": {"profile": "uniform_baseline", "coordinate": "entire_covered_path", "contact": "none"},
            "coverage_requirement": "full relevant traverse with verified safe procedure and calibrated force measurement",
            "measurement_method_constraints": "Only manufacturer-approved manual traverse after verified isolation; never force a jam, defeat guards, or improvise a release.",
            "observability_status": "unknown",
            "prediction_status": "partial",
            "derivation_basis": "The proposed physical process predicts a distinct spatial or rotational resistance signature; exact equipment geometry and OEM limits are not present in the symptom-only case row.",
            "limitations": [
                "synthetic Engine identities and source references for contract replay only",
                "L1 §10.7 is generic mechanical knowledge, not equipment-specific validation",
                "no field movement or measurement is authorized by this replay",
            ],
        })
    return rows

class C1076KnifePredictionReplayTests(unittest.TestCase):
    def test_symptom_only_replay_yields_structured_predictions_but_no_field_action(self):
        handoff = make_handoff()
        context = build_knife_prediction_context(handoff)
        prediction_set = validate_knife_predictions(context, make_predictions())
        matrix = analyze_knife_discrimination(prediction_set)
        self.assertEqual("structurally_valid", prediction_set["contract_status"])
        self.assertEqual([], prediction_set["uncovered_candidate_members"])
        self.assertEqual(6, len(matrix["pairwise_comparisons"]))
        self.assertTrue(all(p["status"] == "discriminating" for p in matrix["pairwise_comparisons"]))
        self.assertTrue(all(p["observability_status"] == "unknown" for p in prediction_set["knife_predictions"]))
        self.assertEqual("not_assessed_by_structural_comparison", matrix["physical_validity_status"])
        # No plan is emitted: unknown isolation/authorization/measurement feasibility
        # must not be converted into a claimed safe field action.
        self.assertFalse(any(p["prediction_status"] == "derived" for p in prediction_set["knife_predictions"]))

if __name__ == "__main__":
    unittest.main()
