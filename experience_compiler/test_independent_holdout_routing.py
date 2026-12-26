import json
import unittest
from pathlib import Path

from experience_atom_retrieval import retrieve_strategy_operators


HERE = Path(__file__).parent
CATALOG = json.loads((HERE / "experience_atom_catalog_v1.json").read_text(encoding="utf-8"))
MATRIX = json.loads((HERE.parent / "blind_tests" / "INDEPENDENT_HOLDOUT_15_ROUTING_MATRIX_v1.json").read_text(encoding="utf-8"))


def make_context(case):
    facts = []
    signals = []
    for index, tag in enumerate(case["signal_tags"]):
        fact_id = f'{case["case_id"]}-F{index + 1:02d}'
        facts.append({
            "fact_id": fact_id,
            "epistemic_status": "observed",
            "source_ref": f'{case["case_id"]}-source-{index + 1:02d}',
        })
        signals.append({
            "signal_tag": tag,
            "epistemic_status": "observed",
            "fact_ids": [fact_id],
        })
    return {
        "owner": "Engine",
        "snapshot_id": f'SNAPSHOT-{case["case_id"]}',
        "experience_catalog_id": "three-master-experience-atoms-v1",
        "signal_vocabulary_version": "1.1.0",
        "engine_fact_registry": facts,
        "engine_signal_registry": signals,
    }


class IndependentHoldoutRoutingTests(unittest.TestCase):
    def test_all_15_holdout_cases_route_to_expected_operator_candidates(self):
        # H04 is both a motor-path and an insulation/cable-path case; both K09 and K10 are expected.
        for case in MATRIX["cases"]:
            result = retrieve_strategy_operators(CATALOG, make_context(case))
            self.assertEqual(result["status"], "retrieved", case["case_id"])
            actual = sorted(row["operator_id"] for row in result["candidates"])
            expected = sorted(case["expected_operator_ids"])
            self.assertEqual(actual, expected, f'{case["case_id"]}: {actual} != {expected}')
            if case["primary_operator_id"] is not None:
                self.assertIn(case["primary_operator_id"], actual, case["case_id"])

    def test_holdout_negative_operator_constraints_are_respected(self):
        for case in MATRIX["cases"]:
            result = retrieve_strategy_operators(CATALOG, make_context(case))
            actual = {row["operator_id"] for row in result["candidates"]}
            self.assertTrue(actual.isdisjoint(set(case["must_not_retrieve"])), case["case_id"])

    def test_no_operator_is_forced_on_configuration_or_mechanical_gap_cases(self):
        for case_id in ("H03", "H11", "H12"):
            case = next(row for row in MATRIX["cases"] if row["case_id"] == case_id)
            result = retrieve_strategy_operators(CATALOG, make_context(case))
            self.assertEqual(result["candidate_count"], 0, case_id)

    def test_hydraulic_lubrication_case_uses_general_flow_path_not_electrical_leakage(self):
        case = next(row for row in MATRIX["cases"] if row["case_id"] == "H09")
        result = retrieve_strategy_operators(CATALOG, make_context(case))
        self.assertEqual([row["operator_id"] for row in result["candidates"]], ["K04"])

    def test_upstream_breaker_trip_does_not_become_rCD_leakage_signal(self):
        case = next(row for row in MATRIX["cases"] if row["case_id"] == "H13")
        self.assertNotIn("residual_current_protection_trip", case["signal_tags"])
        self.assertNotIn("insulation_leakage_suspected", case["signal_tags"])
        result = retrieve_strategy_operators(CATALOG, make_context(case))
        self.assertEqual([row["operator_id"] for row in result["candidates"]], ["K08"])


if __name__ == "__main__":
    unittest.main()
