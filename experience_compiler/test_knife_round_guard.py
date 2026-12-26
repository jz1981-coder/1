import copy
import unittest

from knife_round_guard import validate_round_freshness


def make_pool():
    rows = [
        {"view_row_id": "ROW-A"},
        {"view_row_id": "ROW-B"},
    ]
    return {
        "status": "assembled",
        "plan": {
            "case_id": "CASE-1",
            "run_id": "RUN-1",
            "engine_state_version": 4,
            "engine_state_sequence": 7,
            "candidate_views": {
                "snapshot_id": "SNAP-7",
                "candidate_count": 2,
                "rows": copy.deepcopy(rows),
            },
            "actions": [
                {"action_id": "ACT-1", "request_id": "REQ-1"},
                {"action_id": "ACT-2", "request_id": "REQ-2"},
            ],
        },
    }


def make_current():
    return {
        "owner": "Engine",
        "case_id": "CASE-1",
        "run_id": "RUN-1",
        "state_version": 4,
        "state_sequence": 7,
        "candidate_views": {
            "snapshot_id": "SNAP-7",
            "candidate_count": 2,
            "rows": [{"view_row_id": "ROW-A"}, {"view_row_id": "ROW-B"}],
        },
    }


def make_ledger(**overrides):
    value = {
        "case_id": "CASE-1",
        "run_id": "RUN-1",
        "attempted_action_ids": [],
        "attempted_request_ids": [],
        "completed_request_ids": [],
    }
    value.update(overrides)
    return value


class KnifeRoundGuardTests(unittest.TestCase):
    def test_accepts_pool_when_engine_snapshot_and_run_are_identical(self):
        result = validate_round_freshness(make_pool(), make_current(), make_ledger())
        self.assertEqual(result["status"], "ready")
        self.assertEqual([a["action_id"] for a in result["eligible_action_pool"]["plan"]["actions"]],
                         ["ACT-1", "ACT-2"])

    def test_rejects_stale_engine_state_version(self):
        current = make_current()
        current["state_version"] += 1
        result = validate_round_freshness(make_pool(), current, make_ledger())
        self.assertEqual(result["status"], "stale")
        self.assertIn("regenerate strategy", result["reason"])

    def test_rejects_stale_engine_state_sequence_even_if_version_matches(self):
        current = make_current()
        current["state_sequence"] += 1
        result = validate_round_freshness(make_pool(), current, make_ledger())
        self.assertEqual(result["status"], "stale")

    def test_rejects_changed_candidate_snapshot(self):
        current = make_current()
        current["candidate_views"]["snapshot_id"] = "SNAP-8"
        result = validate_round_freshness(make_pool(), current, make_ledger())
        self.assertEqual(result["status"], "stale")

    def test_rejects_candidate_payload_mutation_under_reused_snapshot_id(self):
        current = make_current()
        current["candidate_views"]["rows"][0]["explanation_claim"] = "silently changed under same snapshot"
        result = validate_round_freshness(make_pool(), current, make_ledger())
        self.assertEqual(result["status"], "stale")
        self.assertIn("content changed", result["reason"])

    def test_rejects_changed_candidate_row_order_or_identity(self):
        current = make_current()
        current["candidate_views"]["rows"].reverse()
        result = validate_round_freshness(make_pool(), current, make_ledger())
        self.assertEqual(result["status"], "stale")

    def test_rejects_case_or_run_cross_contamination(self):
        current = make_current()
        current["run_id"] = "OTHER-RUN"
        result = validate_round_freshness(make_pool(), current, make_ledger())
        self.assertEqual(result["status"], "stale")

    def test_excludes_already_attempted_action_but_keeps_other_action(self):
        result = validate_round_freshness(
            make_pool(), make_current(),
            make_ledger(attempted_action_ids=["ACT-1"]),
        )
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["excluded_consumed_action_ids"], ["ACT-1"])
        self.assertEqual([a["action_id"] for a in result["eligible_action_pool"]["plan"]["actions"]],
                         ["ACT-2"])

    def test_excludes_regenerated_action_for_already_attempted_request(self):
        p = make_pool()
        p["plan"]["actions"][0]["action_id"] = "NEW-ACTION-ID"
        result = validate_round_freshness(
            p, make_current(), make_ledger(attempted_request_ids=["REQ-1"])
        )
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["excluded_consumed_action_ids"], ["NEW-ACTION-ID"])
        self.assertEqual([a["action_id"] for a in result["eligible_action_pool"]["plan"]["actions"]],
                         ["ACT-2"])

    def test_excludes_action_whose_request_was_already_completed(self):
        result = validate_round_freshness(
            make_pool(), make_current(),
            make_ledger(completed_request_ids=["REQ-2"]),
        )
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["excluded_consumed_action_ids"], ["ACT-2"])

    def test_blocks_when_all_actions_were_already_attempted(self):
        result = validate_round_freshness(
            make_pool(), make_current(),
            make_ledger(attempted_action_ids=["ACT-1", "ACT-2"]),
        )
        self.assertEqual(result["status"], "no_action")
        self.assertIn("regenerate", result["reason"])

    def test_rejects_duplicate_or_malformed_execution_ledger(self):
        result = validate_round_freshness(
            make_pool(), make_current(),
            make_ledger(attempted_action_ids=["ACT-1", "ACT-1"]),
        )
        self.assertEqual(result["status"], "error")

    def test_does_not_mutate_original_pool_when_filtering_consumed_actions(self):
        original = make_pool()
        before = copy.deepcopy(original)
        validate_round_freshness(
            original, make_current(), make_ledger(attempted_action_ids=["ACT-1"])
        )
        self.assertEqual(original, before)


if __name__ == "__main__":
    unittest.main()
