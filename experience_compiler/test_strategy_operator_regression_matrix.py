import json
import unittest
from pathlib import Path

from experience_atom_retrieval import retrieve_strategy_operators


MATRIX_PATH = Path(__file__).with_name("strategy_operator_regression_matrix_v1.json")
CATALOG_PATH = Path(__file__).with_name("experience_atom_catalog_v1.json")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def engine_context(case):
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


class StrategyOperatorRegressionMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = load_json(MATRIX_PATH)
        cls.catalog = load_json(CATALOG_PATH)

    def test_all_15_manual_cases_route_to_expected_operator_candidates(self):
        for case in self.matrix["cases"]:
            result = retrieve_strategy_operators(self.catalog, engine_context(case))
            self.assertEqual(result["status"], "retrieved", case["case_id"])
            actual = sorted(row["operator_id"] for row in result["candidates"])
            expected = sorted(case["expected_operator_ids"])
            self.assertEqual(actual, expected, f'{case["case_id"]}: {actual} != {expected}')
            if case["primary_operator_id"] is not None:
                self.assertIn(case["primary_operator_id"], actual, case["case_id"])

    def test_all_15_cases_exclude_explicitly_forbidden_operators(self):
        for case in self.matrix["cases"]:
            result = retrieve_strategy_operators(self.catalog, engine_context(case))
            actual = {row["operator_id"] for row in result["candidates"]}
            forbidden = set(case["must_not_retrieve"])
            self.assertTrue(actual.isdisjoint(forbidden), f'{case["case_id"]}: forbidden operator retrieved')

    def test_manual_cases_do_not_emit_prohibited_signals(self):
        for case in self.matrix["cases"]:
            emitted = set(case["signal_tags"])
            prohibited = set(case["must_not_emit_signal_tags"])
            self.assertTrue(emitted.isdisjoint(prohibited), f'{case["case_id"]}: prohibited signal emitted')

    def test_t13_explicitly_blocks_version_mismatched_good_board_comparison(self):
        case = next(row for row in self.matrix["cases"] if row["case_id"] == "T13")
        result = retrieve_strategy_operators(self.catalog, engine_context(case))
        self.assertEqual(result["candidate_count"], 0)
        k14 = next(row for row in result["audit"] if row["operator_id"] == "K14")
        self.assertEqual(k14["blocked_by_signal_tags"], ["good_board_version_mismatch"])

    def test_t15_does_not_force_common_point_for_independent_faults(self):
        case = next(row for row in self.matrix["cases"] if row["case_id"] == "T15")
        result = retrieve_strategy_operators(self.catalog, engine_context(case))
        actual = {row["operator_id"] for row in result["candidates"]}
        self.assertIn("K07", actual)
        self.assertIn("K09", actual)
        self.assertNotIn("K02", actual)


if __name__ == "__main__":
    unittest.main()
