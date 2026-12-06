import unittest

from engine_evidence_adjudicator import adjudicate_reading, adjudicate_batch, adjudicate_cycle_evidence
from runtime_trace import _validate_evidence_judgements


IDENTITY = {
    "mechanism_id": "M-1",
    "registration_id": "R-1",
    "revision_id": "V-1",
}
MECHANISM = {
    "identity_snapshot": IDENTITY,
    "survival_predicate": {
        "field": "pressure",
        "operator": "between",
        "value": [8, 10],
        "unit": "bar",
    },
    "death_predicate": {
        "field": "pressure",
        "operator": "lt",
        "value": 6,
        "unit": "bar",
    },
}
ROW = {
    "reading_ref": "READ-1",
    "effectiveness_grade": "effective",
    "instrument_verified": True,
    "measurement_point_verified": True,
    "timing_match": True,
    "device_state_match": True,
    "trigger_window_match": True,
    "comparability": True,
    "topology_verified": True,
    "arithmetic_consistent": True,
}
OBS = {
    "reading_ref": "READ-1",
    "values": {"pressure": 9.0},
    "units": {"pressure": "bar"},
}


class EngineEvidenceAdjudicatorTests(unittest.TestCase):
    def test_survival_prediction_match_is_established(self):
        result = adjudicate_reading(
            mechanism=MECHANISM, o_matrix_row=ROW, ledger_observation=OBS
        )
        self.assertEqual("成立", result.judgement)
        self.assertEqual("survival_prediction_matched", result.reason_code)

    def test_death_prediction_match_is_falsified(self):
        observation = {
            "reading_ref": "READ-1",
            "values": {"pressure": 5.0},
            "units": {"pressure": "bar"},
        }
        result = adjudicate_reading(
            mechanism=MECHANISM, o_matrix_row=ROW, ledger_observation=observation
        )
        self.assertEqual("证伪", result.judgement)
        self.assertEqual("death_prediction_matched", result.reason_code)

    def test_neither_prediction_is_pending_not_implicitly_dead(self):
        observation = {
            "reading_ref": "READ-1",
            "values": {"pressure": 7.0},
            "units": {"pressure": "bar"},
        }
        result = adjudicate_reading(
            mechanism=MECHANISM, o_matrix_row=ROW, ledger_observation=observation
        )
        self.assertEqual("待核", result.judgement)
        self.assertEqual("neither_prediction_matched", result.reason_code)

    def test_limited_effectiveness_never_produces_mechanism_judgement(self):
        row = dict(ROW, effectiveness_grade="limited")
        result = adjudicate_reading(
            mechanism=MECHANISM, o_matrix_row=row, ledger_observation=OBS
        )
        self.assertEqual("待核", result.judgement)
        self.assertEqual("measurement_or_applicability_gate_not_passed", result.reason_code)

    def test_one_missing_gate_keeps_result_pending(self):
        row = dict(ROW, topology_verified=False)
        result = adjudicate_reading(
            mechanism=MECHANISM, o_matrix_row=row, ledger_observation=OBS
        )
        self.assertEqual("待核", result.judgement)
        self.assertIn("topology_verified is not explicitly true", result.limitations)

    def test_wrong_unit_is_pending(self):
        observation = {
            "reading_ref": "READ-1",
            "values": {"pressure": 9.0},
            "units": {"pressure": "kPa"},
        }
        result = adjudicate_reading(
            mechanism=MECHANISM, o_matrix_row=ROW, ledger_observation=observation
        )
        self.assertEqual("待核", result.judgement)
        self.assertEqual("measurement_unit_mismatch", result.reason_code)

    def test_wrong_reading_reference_is_pending(self):
        observation = dict(OBS, reading_ref="OTHER")
        result = adjudicate_reading(
            mechanism=MECHANISM, o_matrix_row=ROW, ledger_observation=observation
        )
        self.assertEqual("待核", result.judgement)
        self.assertEqual("ledger_reading_ref_mismatch", result.reason_code)

    def test_overlapping_predictions_are_pending(self):
        mechanism = dict(MECHANISM)
        mechanism["death_predicate"] = {
            "field": "pressure", "operator": "gte", "value": 8, "unit": "bar"
        }
        result = adjudicate_reading(
            mechanism=mechanism, o_matrix_row=ROW, ledger_observation=OBS
        )
        self.assertEqual("待核", result.judgement)
        self.assertEqual("survival_and_death_predicates_overlap", result.reason_code)

    def test_unexecutable_free_text_prediction_is_pending(self):
        mechanism = dict(MECHANISM)
        mechanism["survival_predicate"] = {
            "field": "pressure", "operator": "physical_feel", "value": "normal", "unit": "bar"
        }
        result = adjudicate_reading(
            mechanism=mechanism, o_matrix_row=ROW, ledger_observation=OBS
        )
        self.assertEqual("待核", result.judgement)
        self.assertEqual("registered_predicate_not_executable", result.reason_code)


    def test_judgement_serializes_as_engine_event_without_state_mutation(self):
        judgement = adjudicate_reading(
            mechanism=MECHANISM, o_matrix_row=ROW, ledger_observation=OBS
        )
        event = judgement.to_engine_event(
            judgement_id="J-1",
            cycle_id="CYCLE-1",
            ledger_event_id="LEDGER-1",
            o_matrix_review_event_id="O-1",
        )
        self.assertEqual("engine", event["actor_module"])
        self.assertEqual("mechanism_evidence_judged", event["event_type"])
        self.assertIs(event["payload"]["formal_state_changed"], False)
        self.assertEqual("成立", event["payload"]["judgement"])

    def test_judgement_event_requires_matching_ledger_and_o_matrix_refs(self):
        events = [
            {
                "event_id": "LEDGER-1",
                "event_type": "ledger_append",
                "payload": {"raw_observations": [{"reading_ref": "READ-1"}]},
            },
            {
                "event_id": "O-1",
                "event_type": "reading_effectiveness_reviewed",
                "payload": {
                    "cycle_id": "CYCLE-1",
                    "reading_ref": "READ-1",
                    "o_matrix_rows": [{"reading_ref": "READ-1", "mechanism_ref": "R-1"}],
                },
            },
            {
                "event_id": "J-1",
                "event_type": "mechanism_evidence_judged",
                "payload": {
                    "judgement_id": "J-1", "cycle_id": "CYCLE-1",
                    "mechanism_id": "M-1", "registration_id": "R-1",
                    "revision_id": "V-1", "reading_ref": "READ-1",
                    "ledger_event_id": "LEDGER-1", "o_matrix_review_event_id": "O-1",
                    "judgement": "成立", "reason_code": "survival_prediction_matched",
                    "matched_prediction": "survival", "formal_state_changed": False,
                    "limitations": [],
                },
            },
        ]
        self.assertEqual([], _validate_evidence_judgements(events))
        events[2]["payload"]["formal_state_changed"] = True
        errors = _validate_evidence_judgements(events)
        self.assertTrue(any("cannot directly mutate formal registration state" in e for e in errors))

    def test_batch_never_infers_missing_mechanism(self):
        results = adjudicate_batch(
            mechanisms={},
            o_matrix_rows=[dict(ROW, mechanism_ref="UNKNOWN")],
            ledger_observations=[OBS],
        )
        self.assertEqual("待核", results[0]["judgement"])
        self.assertEqual("mechanism_definition_not_loaded", results[0]["reason_code"])


    def test_cycle_adjudicator_binds_sealed_identity_and_exact_ledger_provenance(self):
        events = [
            {
                "event_id": "LEDGER-1", "event_type": "ledger_append",
                "payload": {
                    "action_id": "ACTION-1", "action_plan_receipt_id": "PLAN-1",
                    "target_identity_snapshot": IDENTITY,
                    "raw_observations": [OBS],
                },
            },
            {
                "event_id": "READING-EVENT-1", "event_type": "reading_injected",
                "payload": {
                    "cycle_id": "CYCLE-1", "reading_event_id": "READING-EVENT-1",
                    "reading_ref": "READ-1", "source_type": "knife_ledger",
                    "ledger_event_id": "LEDGER-1", "action_id": "ACTION-1",
                    "action_plan_receipt_id": "PLAN-1",
                    "target_identity_snapshot": IDENTITY,
                },
            },
            {
                "event_id": "REVIEW-1", "event_type": "reading_effectiveness_reviewed",
                "payload": {
                    "cycle_id": "CYCLE-1", "reading_event_id": "READING-EVENT-1",
                    "reading_ref": "READ-1",
                    "o_matrix_rows": [dict(ROW, mechanism_ref="R-1")],
                },
            },
        ]
        result = adjudicate_cycle_evidence(
            events=events, cycle_id="CYCLE-1", mechanisms={"R-1": MECHANISM}
        )
        self.assertEqual(1, len(result))
        self.assertEqual("mechanism_evidence_judged", result[0]["event_type"])
        self.assertEqual("成立", result[0]["payload"]["judgement"])
        self.assertEqual("LEDGER-1", result[0]["payload"]["ledger_event_id"])
        self.assertEqual("REVIEW-1", result[0]["payload"]["o_matrix_review_event_id"])
        self.assertIs(result[0]["payload"]["formal_state_changed"], False)

    def test_cycle_adjudicator_rejects_target_identity_mismatch(self):
        events = [
            {
                "event_id": "LEDGER-1", "event_type": "ledger_append",
                "payload": {
                    "action_id": "ACTION-1", "action_plan_receipt_id": "PLAN-1",
                    "target_identity_snapshot": dict(IDENTITY, revision_id="OLD-REV"),
                    "raw_observations": [OBS],
                },
            },
            {
                "event_id": "READING-EVENT-1", "event_type": "reading_injected",
                "payload": {
                    "cycle_id": "CYCLE-1", "reading_event_id": "READING-EVENT-1",
                    "reading_ref": "READ-1", "source_type": "knife_ledger",
                    "ledger_event_id": "LEDGER-1", "action_id": "ACTION-1",
                    "action_plan_receipt_id": "PLAN-1",
                    "target_identity_snapshot": dict(IDENTITY, revision_id="OLD-REV"),
                },
            },
            {
                "event_id": "REVIEW-1", "event_type": "reading_effectiveness_reviewed",
                "payload": {
                    "cycle_id": "CYCLE-1", "reading_event_id": "READING-EVENT-1",
                    "reading_ref": "READ-1",
                    "o_matrix_rows": [dict(ROW, mechanism_ref="R-1")],
                },
            },
        ]
        with self.assertRaisesRegex(ValueError, "target identity"):
            adjudicate_cycle_evidence(
                events=events, cycle_id="CYCLE-1", mechanisms={"R-1": MECHANISM}
            )

    def test_cycle_adjudicator_rejects_ambiguous_duplicate_reading_ref(self):
        events = [
            {
                "event_id": "LEDGER-1", "event_type": "ledger_append",
                "payload": {
                    "action_id": "ACTION-1", "action_plan_receipt_id": "PLAN-1",
                    "target_identity_snapshot": IDENTITY,
                    "raw_observations": [OBS, OBS],
                },
            },
            {
                "event_id": "READING-EVENT-1", "event_type": "reading_injected",
                "payload": {
                    "cycle_id": "CYCLE-1", "reading_event_id": "READING-EVENT-1",
                    "reading_ref": "READ-1", "source_type": "knife_ledger",
                    "ledger_event_id": "LEDGER-1", "action_id": "ACTION-1",
                    "action_plan_receipt_id": "PLAN-1",
                    "target_identity_snapshot": IDENTITY,
                },
            },
            {
                "event_id": "REVIEW-1", "event_type": "reading_effectiveness_reviewed",
                "payload": {
                    "cycle_id": "CYCLE-1", "reading_event_id": "READING-EVENT-1",
                    "reading_ref": "READ-1",
                    "o_matrix_rows": [dict(ROW, mechanism_ref="R-1")],
                },
            },
        ]
        with self.assertRaisesRegex(ValueError, "exactly one"):
            adjudicate_cycle_evidence(
                events=events, cycle_id="CYCLE-1", mechanisms={"R-1": MECHANISM}
            )


if __name__ == "__main__":
    unittest.main()
