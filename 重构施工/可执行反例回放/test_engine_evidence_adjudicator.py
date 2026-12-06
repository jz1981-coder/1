import unittest

from engine_evidence_adjudicator import adjudicate_reading, adjudicate_batch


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

    def test_batch_never_infers_missing_mechanism(self):
        results = adjudicate_batch(
            mechanisms={},
            o_matrix_rows=[dict(ROW, mechanism_ref="UNKNOWN")],
            ledger_observations=[OBS],
        )
        self.assertEqual("待核", results[0]["judgement"])
        self.assertEqual("mechanism_definition_not_loaded", results[0]["reason_code"])


if __SERVER__ == "__main__":
    unittest.main()
