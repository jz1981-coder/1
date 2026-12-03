"""Independent contract oracle for four-module counterexample traces.

This validates recorded engine/knife/ledger traces. It does NOT implement or
claim to test the production diagnostic engine itself.
"""
from __future__ import annotations

import unittest
from typing import Any

from runtime_trace import validate_runtime_events
from semantic_contract import validate_trace

def valid_direction_trace() -> dict[str, Any]:
    return {"events": [
        {"type": "direction_excluded", "direction_id": "D-A", "evidence_scope": ["axis-1"]},
        {"type": "mechanism_transition", "mechanism_id": "M-2", "registration_id": "G-2",
         "from_state": "pending", "to_state": "pending", "cause": "direction_review",
         "own_axis_evidence": False, "covered_axes": []},
    ]}


def valid_reregistration_trace() -> dict[str, Any]:
    return {"events": [
        {"type": "registration_created", "mechanism_id": "M-1", "registration_id": "G-1",
         "revision_id": "R-1", "state": "dead"},
        {"type": "registration_created", "mechanism_id": "M-1", "registration_id": "G-2",
         "revision_id": "R-2", "state": "pending", "inherited_state": False,
         "inherited_score": False, "reopen_reason": "new_evidence"},
    ]}


def valid_temp_recall_trace() -> dict[str, Any]:
    zero = {"death_rows": 0, "sigma": 0, "candidate_count": 0, "s6_changed": False}
    return {"events": [
        {"type": "registration_created", "mechanism_id": "M-3", "registration_id": "G-3",
         "revision_id": "R-3a", "state": "pending"},
        {"type": "temp_exclusion", "mechanism_id": "M-3", "registration_id": "G-3",
         "old_revision_id": "R-3a", "new_revision_id": "R-3b",
         "validity": {"instrument": True, "point": True, "timing": True},
         "axis_overlap": True, "arithmetic_delta": zero,
         "ledger_target": "engine_diagnostic_ledger"},
        {"type": "recall", "mechanism_id": "M-3", "registration_id": "G-3",
         "old_revision_id": "R-3b", "new_revision_id": "R-3c",
         "reason": "symptom_residual", "to_state": "pending", "arithmetic_delta": zero},
    ]}


class ContractReplayTests(unittest.TestCase):
    def assert_valid(self, trace: dict[str, Any]) -> None:
        self.assertEqual([], validate_trace(trace))

    def test_direction_exclusion_does_not_kill_uncovered_mechanism(self) -> None:
        self.assert_valid(valid_direction_trace())

    def test_direction_exclusion_kill_is_rejected(self) -> None:
        trace = valid_direction_trace()
        trace["events"][1].update(to_state="dead", cause="direction_exclusion")
        self.assertTrue(any("directly killed" in e for e in validate_trace(trace)))


    def test_mechanism_death_requires_explicit_axis_evidence_and_coverage(self) -> None:
        trace = valid_direction_trace()
        trace["events"][1].update(to_state="dead", cause="mechanism_evidence",
                                  own_axis_evidence=True, evidence_refs=["EV-1"],
                                  covered_axes=["pressure_decay"])
        self.assert_valid(trace)
        del trace["events"][1]["evidence_refs"]
        self.assertTrue(any("lacks explicit evidence_refs" in e for e in validate_trace(trace)))

    def test_dead_registration_can_only_reenter_as_new_pending_instance(self) -> None:
        self.assert_valid(valid_reregistration_trace())

    def test_old_registration_cannot_be_revived_or_score_inherited(self) -> None:
        trace = valid_reregistration_trace()
        trace["events"][1].update(registration_id="G-2", state="pending", inherited_score=True)
        errors = validate_trace(trace)
        self.assertTrue(any("inherited old state/score" in e for e in errors))

    def test_registration_id_cannot_be_reused(self) -> None:
        trace = valid_reregistration_trace()
        trace["events"][1]["registration_id"] = "G-1"
        self.assertTrue(any("registration_id reused" in e for e in validate_trace(trace)))

    def test_temp_exclusion_requires_all_three_validity_checks(self) -> None:
        self.assert_valid(valid_temp_recall_trace())
        trace = valid_temp_recall_trace()
        trace["events"][1]["validity"]["timing"] = False
        self.assertTrue(any("without valid timing" in e for e in validate_trace(trace)))

    def test_temp_exclusion_cannot_change_death_or_candidate_arithmetic(self) -> None:
        trace = valid_temp_recall_trace()
        trace["events"][1]["arithmetic_delta"]["death_rows"] = 1
        self.assertTrue(any("contaminated death/candidate arithmetic" in e for e in validate_trace(trace)))

    def test_temp_exclusion_error_belongs_to_engine_diagnostic_ledger(self) -> None:
        trace = valid_temp_recall_trace()
        trace["events"][1]["ledger_target"] = "knife_ledger"
        self.assertTrue(any("outside engine diagnostic ledger" in e for e in validate_trace(trace)))


    def test_missing_arithmetic_subfields_fail_closed(self) -> None:
        trace = valid_temp_recall_trace()
        del trace["events"][1]["arithmetic_delta"]["sigma"]
        self.assertTrue(any("arithmetic missing or non-zero" in e for e in validate_trace(trace)))

    def test_recall_requires_trigger_and_new_revision(self) -> None:
        self.assert_valid(valid_temp_recall_trace())
        trace = valid_temp_recall_trace()
        trace["events"][2]["new_revision_id"] = trace["events"][2]["old_revision_id"]
        self.assertTrue(any("must create a new revision" in e for e in validate_trace(trace)))

    def test_knife_cannot_issue_diagnostic_verdict_or_write_diagnostic_ledger(self) -> None:
        trace = {"events": [{"type": "knife_verdict"}, {"type": "ledger_diagnostic_write"}]}
        errors = validate_trace(trace)
        self.assertEqual(2, len(errors))


def runtime_event(event_id: str, sequence: int, event_type: str, actor: str,
                  payload: dict[str, Any], identity: dict[str, str] | None = None) -> dict[str, Any]:
    event = {
        "event_id": event_id,
        "sequence": sequence,
        "occurred_at": f"2026-12-02T02:00:{sequence:02d}+08:00",
        "actor_module": actor,
        "event_type": event_type,
        "payload": payload,
    }
    if identity is not None:
        event["identity_snapshot"] = identity
    return event


def valid_runtime_trace() -> list[dict[str, Any]]:
    identity = {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-9"}
    return [
        runtime_event("E-1", 1, "registration_created", "engine",
                      {"mechanism_id": "M-9", "registration_id": "G-9",
                       "revision_id": "R-9", "state": "pending"}, dict(identity)),
        runtime_event("E-2", 2, "direction_excluded", "engine",
                      {"direction_id": "D-9", "evidence_scope": ["axis-1"]}),
        runtime_event("E-3", 3, "mechanism_transition", "engine",
                      {"mechanism_id": "M-9", "to_state": "pending",
                       "cause": "direction_review", "own_axis_evidence": False}, dict(identity)),
        runtime_event("E-4", 4, "knife_plan", "knife",
                      {"action_id": "A-9", "target_identity_snapshot": dict(identity),
                       "unknown_to_distinguish": "pressure_decay"}),
        runtime_event("E-5", 5, "knife_execution_report", "knife",
                      {"action_id": "A-9", "target_identity_snapshot": identity,
                       "raw_observations": [{"pressure": 2.1}], "execution_status": "executed"}),
        runtime_event("E-6", 6, "ledger_append", "knife_ledger",
                      {"action_id": "A-9", "target_identity_snapshot": identity,
                       "raw_observations": [{"pressure": 2.1}]}),
    ]


def valid_mechanism_split_trace() -> dict[str, Any]:
    return {"events": [
        {"type": "registration_created", "mechanism_id": "M-P", "registration_id": "G-P",
         "revision_id": "R-P", "state": "pending"},
        {"type": "mechanism_split", "parent_mechanism_id": "M-P", "parent_registration_id": "G-P",
         "parent_child_mapping_recorded": True, "parent_marked_split_or_superseded": True,
         "parent_history_preserved": True,
         "automatic_evidence_copy": False,
         "children": [
             {"mechanism_id": "M-P1", "registration_id": "G-P1", "revision_id": "R-P1",
              "state": "pending", "inherited_score": False, "automatic_evidence_copy": False},
             {"mechanism_id": "M-P2", "registration_id": "G-P2", "revision_id": "R-P2",
              "state": "pending", "inherited_score": False, "automatic_evidence_copy": False},
         ]},
    ]}


def valid_mechanism_merge_trace() -> dict[str, Any]:
    return {"events": [
        {"type": "registration_created", "mechanism_id": "M-C", "registration_id": "G-C",
         "revision_id": "R-C", "state": "pending"},
        {"type": "registration_created", "mechanism_id": "M-D", "registration_id": "G-D",
         "revision_id": "R-D", "state": "pending"},
        {"type": "mechanism_merge", "canonical_mechanism_id": "M-C",
         "alias_mechanism_ids": ["M-D"], "source_registration_ids": ["G-C", "G-D"],
         "physical_causal_equivalence": True, "premise_equivalence": True,
         "axis_equivalence": True, "evidence_applicability_rechecked": True,
         "history_preserved": True},
    ]}


class MechanismLifecycleContractTests(unittest.TestCase):
    def test_valid_mechanism_split_creates_new_child_identities(self) -> None:
        self.assert_valid(valid_mechanism_split_trace())

    def assert_valid(self, trace: dict[str, Any]) -> None:
        self.assertEqual([], validate_trace(trace))

    def test_split_cannot_reuse_parent_mechanism_identity(self) -> None:
        trace = valid_mechanism_split_trace()
        trace["events"][1]["children"][0]["mechanism_id"] = "M-P"
        self.assertTrue(any("reused parent mechanism_id" in e for e in validate_trace(trace)))

    def test_split_cannot_inherit_parent_score_or_evidence(self) -> None:
        trace = valid_mechanism_split_trace()
        trace["events"][1]["children"][0]["inherited_score"] = True
        self.assertTrue(any("inherited parent score" in e for e in validate_trace(trace)))
        trace = valid_mechanism_split_trace()
        trace["events"][1]["automatic_evidence_copy"] = True
        self.assertTrue(any("automatically copied" in e for e in validate_trace(trace)))

    def test_split_requires_parent_child_mapping_and_parent_history(self) -> None:
        trace = valid_mechanism_split_trace()
        trace["events"][1]["parent_child_mapping_recorded"] = False
        self.assertTrue(any("parent/child identity mapping" in e for e in validate_trace(trace)))
        trace = valid_mechanism_split_trace()
        trace["events"][1]["parent_history_preserved"] = False
        self.assertTrue(any("preserve parent history" in e for e in validate_trace(trace)))
        trace = valid_mechanism_split_trace()
        trace["events"][1]["parent_marked_split_or_superseded"] = False
        self.assertTrue(any("not marked split/superseded" in e for e in validate_trace(trace)))

    def test_valid_mechanism_merge_retains_canonical_alias_and_history(self) -> None:
        self.assert_valid(valid_mechanism_merge_trace())

    def test_merge_requires_physical_equivalence_and_evidence_recheck(self) -> None:
        trace = valid_mechanism_merge_trace()
        trace["events"][2]["axis_equivalence"] = False
        self.assertTrue(any("判读轴 equivalence" in e for e in validate_trace(trace)))
        trace = valid_mechanism_merge_trace()
        trace["events"][2]["evidence_applicability_rechecked"] = False
        self.assertTrue(any("did not recheck evidence applicability" in e for e in validate_trace(trace)))

    def test_merge_cannot_discard_alias_history(self) -> None:
        trace = valid_mechanism_merge_trace()
        trace["events"][2]["history_preserved"] = False
        self.assertTrue(any("rewrote or discarded source history" in e for e in validate_trace(trace)))


class RuntimeEnvelopeTests(unittest.TestCase):
    def test_valid_runtime_envelope_passes(self) -> None:
        self.assertEqual([], validate_runtime_events(valid_runtime_trace()))

    def test_duplicate_event_id_is_rejected(self) -> None:
        events = valid_runtime_trace()
        events[1]["event_id"] = events[0]["event_id"]
        self.assertTrue(any("duplicate event_id" in e for e in validate_runtime_events(events)))

    def test_non_monotonic_sequence_is_rejected(self) -> None:
        events = valid_runtime_trace()
        events[2]["sequence"] = 2
        self.assertTrue(any("strictly increasing" in e for e in validate_runtime_events(events)))

    def test_timestamp_without_timezone_is_rejected(self) -> None:
        events = valid_runtime_trace()
        events[0]["occurred_at"] = "2026-12-02T02:00:01"
        self.assertTrue(any("with timezone" in e for e in validate_runtime_events(events)))

    def test_knife_cannot_emit_engine_state_transition(self) -> None:
        events = valid_runtime_trace()
        events[1]["actor_module"] = "knife"
        self.assertTrue(any("must be emitted by engine" in e for e in validate_runtime_events(events)))

    def test_engine_event_requires_complete_identity_snapshot(self) -> None:
        events = valid_runtime_trace()
        events[2]["identity_snapshot"] = {"mechanism_id": "M-9", "registration_id": "G-9"}
        self.assertTrue(any("identity_snapshot missing one or more identity keys" in e for e in validate_runtime_events(events)))

    def test_execution_report_preserves_target_snapshot(self) -> None:
        events = valid_runtime_trace()
        events[4]["payload"]["target_identity_snapshot"]["revision_id"] = "R-10"
        self.assertTrue(any("identity snapshot differs from plan" in e for e in validate_runtime_events(events)))
        events = valid_runtime_trace()
        events[4]["payload"]["target_identity_snapshot"].pop("registration_id")
        self.assertTrue(any("missing/incomplete target_identity_snapshot" in e for e in validate_runtime_events(events)))


    def test_late_execution_report_keeps_plan_time_snapshot_after_revision_change(self) -> None:
        events = valid_runtime_trace()
        identity_new = {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-10"}
        transition = runtime_event("E-7", 5, "registration_transition", "engine",
                                   {"registration_id": "G-9", "to_state": "pending",
                                    "cause": "evidence_update", "revision_id": "R-10"},
                                   identity_new)
        report = events[4]
        ledger = events[5]
        report["sequence"] = 6
        ledger["sequence"] = 7
        report["occurred_at"] = "2026-12-02T02:00:06+08:00"
        ledger["occurred_at"] = "2026-12-02T02:00:07+08:00"
        events.insert(4, transition)
        self.assertEqual([], validate_runtime_events(events))

    def test_transition_snapshot_must_match_new_revision(self) -> None:
        events = valid_runtime_trace()
        identity_old = {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-9"}
        events.insert(3, runtime_event("E-7", 4, "registration_transition", "engine",
                                       {"registration_id": "G-9", "to_state": "pending",
                                        "cause": "evidence_update", "revision_id": "R-10"},
                                       identity_old))
        for i, event in enumerate(events[4:], 5):
            event["sequence"] = i + 1
        self.assertTrue(any("must identify its new revision" in e
                            for e in validate_runtime_events(events)))

    def test_unknown_runtime_event_fails_closed(self) -> None:
        events = valid_runtime_trace()
        events[0]["event_type"] = "engine_decided_candidate"
        self.assertTrue(any("unknown event_type" in e for e in validate_runtime_events(events)))

    def test_plan_report_and_ledger_must_share_exact_target_snapshot(self) -> None:
        events = valid_runtime_trace()
        events[5]["payload"]["target_identity_snapshot"]["revision_id"] = "R-10"
        self.assertTrue(any("ledger identity snapshot differs from plan" in e
                            for e in validate_runtime_events(events)))


    def test_ledger_raw_observations_must_match_execution_report(self) -> None:
        events = valid_runtime_trace()
        events[5]["payload"]["raw_observations"] = [{"pressure": 2.2}]
        self.assertTrue(any("ledger raw observations differ" in e
                            for e in validate_runtime_events(events)))

    def test_action_cannot_target_unknown_registration_or_revision(self) -> None:
        events = valid_runtime_trace()
        events[3]["payload"]["target_identity_snapshot"]["revision_id"] = "R-404"
        self.assertTrue(any("revision not current at planning time" in e
                            for e in validate_runtime_events(events)))

    def test_runtime_trace_accepts_valid_mechanism_split_event(self) -> None:
        events = valid_runtime_trace()
        events.append(runtime_event("E-7", 7, "mechanism_split", "engine",
                                    {"parent_mechanism_id": "M-9", "parent_registration_id": "G-9",
                                     "parent_child_mapping_recorded": True,
                                     "parent_marked_split_or_superseded": True,
                                     "parent_history_preserved": True, "automatic_evidence_copy": False,
                                     "children": [
                                         {"mechanism_id": "M-10", "registration_id": "G-10",
                                          "revision_id": "R-10", "state": "pending",
                                          "inherited_score": False, "automatic_evidence_copy": False},
                                         {"mechanism_id": "M-11", "registration_id": "G-11",
                                          "revision_id": "R-11", "state": "pending",
                                          "inherited_score": False, "automatic_evidence_copy": False},
                                     ]}))
        self.assertEqual([], validate_runtime_events(events))

    def test_runtime_trace_rejects_split_that_inherits_parent_score(self) -> None:
        events = valid_runtime_trace()
        events.append(runtime_event("E-7", 7, "mechanism_split", "engine",
                                    {"parent_mechanism_id": "M-9", "parent_registration_id": "G-9",
                                     "parent_child_mapping_recorded": True,
                                     "parent_marked_split_or_superseded": True,
                                     "parent_history_preserved": True, "automatic_evidence_copy": False,
                                     "children": [
                                         {"mechanism_id": "M-10", "registration_id": "G-10",
                                          "revision_id": "R-10", "state": "pending",
                                          "inherited_score": True, "automatic_evidence_copy": False},
                                         {"mechanism_id": "M-11", "registration_id": "G-11",
                                          "revision_id": "R-11", "state": "pending",
                                          "inherited_score": False, "automatic_evidence_copy": False},
                                     ]}))
        self.assertTrue(any("inherited parent score" in e for e in validate_runtime_events(events)))

    def test_runtime_trace_accepts_valid_mechanism_merge_event(self) -> None:
        identity_c = {"mechanism_id": "M-C", "registration_id": "G-C", "revision_id": "R-C"}
        identity_d = {"mechanism_id": "M-D", "registration_id": "G-D", "revision_id": "R-D"}
        events = [
            runtime_event("M-1", 1, "registration_created", "engine",
                          {"mechanism_id": "M-C", "registration_id": "G-C",
                           "revision_id": "R-C", "state": "pending"}, identity_c),
            runtime_event("M-2", 2, "registration_created", "engine",
                          {"mechanism_id": "M-D", "registration_id": "G-D",
                           "revision_id": "R-D", "state": "pending"}, identity_d),
            runtime_event("M-3", 3, "mechanism_merge", "engine",
                          {"canonical_mechanism_id": "M-C", "alias_mechanism_ids": ["M-D"],
                           "source_registration_ids": ["G-C", "G-D"],
                           "physical_causal_equivalence": True, "premise_equivalence": True,
                           "axis_equivalence": True, "evidence_applicability_rechecked": True,
                           "history_preserved": True}),
        ]
        self.assertEqual([], validate_runtime_events(events))

    @staticmethod
    def candidate_view_payload(snapshot_id: str = "CV-1",
                               previous_snapshot_id: str | None = None,
                               members: list[dict[str, str]] | None = None) -> dict[str, Any]:
        return {
            "snapshot_id": snapshot_id,
            "previous_snapshot_id": previous_snapshot_id,
            "rebuild_reason": "initial_build" if previous_snapshot_id is None else "mechanism_state_change",
            "source_state_ref": "STATE-1",
            "rows": [{
                "view_row_id": f"{snapshot_id}-ROW-1",
                "row_no": 1,
                "row_status": "active",
                "member_registrations": members or [{
                    "mechanism_id": "M-9", "registration_id": "G-9",
                    "revision_id": "R-9", "registration_state": "pending",
                }],
                "canonical_mechanism_id": "M-9",
                "alias_mechanism_ids": [],
                "display_payload": {"label": "example aggregate row"},
            }],
        }

    def test_candidate_view_initial_snapshot_and_rebuild_are_traceable(self) -> None:
        events = valid_runtime_trace()
        events.append(runtime_event("E-7", 7, "candidate_view_snapshot_created", "engine",
                                    self.candidate_view_payload()))
        events.append(runtime_event("E-8", 8, "candidate_view_rebuilt", "engine",
                                    self.candidate_view_payload("CV-2", "CV-1")))
        self.assertEqual([], validate_runtime_events(events))

    def test_candidate_view_rebuild_requires_preceding_snapshot(self) -> None:
        events = valid_runtime_trace()
        events.append(runtime_event("E-7", 7, "candidate_view_rebuilt", "engine",
                                    self.candidate_view_payload("CV-2", "CV-MISSING")))
        self.assertTrue(any("preceding snapshot" in e for e in validate_runtime_events(events)))

    def test_candidate_view_history_must_be_linear_and_have_one_root(self) -> None:
        events = valid_runtime_trace()
        events.append(runtime_event("E-7", 7, "candidate_view_snapshot_created", "engine",
                                    self.candidate_view_payload()))
        events.append(runtime_event("E-8", 8, "candidate_view_rebuilt", "engine",
                                    self.candidate_view_payload("CV-2", "CV-1")))
        events.append(runtime_event("E-9", 9, "candidate_view_rebuilt", "engine",
                                    self.candidate_view_payload("CV-3", "CV-1")))
        self.assertTrue(any("extend the latest snapshot" in e
                            for e in validate_runtime_events(events)))

        events = valid_runtime_trace()
        events.append(runtime_event("E-7", 7, "candidate_view_snapshot_created", "engine",
                                    self.candidate_view_payload()))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine",
                                    self.candidate_view_payload("CV-OTHER")))
        self.assertTrue(any("may only occur once" in e for e in validate_runtime_events(events)))

    def test_terminal_registration_cannot_be_in_active_candidate_row(self) -> None:
        events = valid_runtime_trace()
        identity = {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-10"}
        events.append(runtime_event("E-7", 7, "registration_transition", "engine",
                                    {"registration_id": "G-9", "to_state": "dead",
                                     "cause": "own_axis_evidence", "revision_id": "R-10"}, identity))
        payload = self.candidate_view_payload()
        payload["rows"][0]["member_registrations"][0]["revision_id"] = "R-10"
        payload["rows"][0]["member_registrations"][0]["registration_state"] = "dead"
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", payload))
        self.assertTrue(any("terminal registration cannot be an active view member" in e
                            for e in validate_runtime_events(events)))

    def test_candidate_view_member_must_match_current_revision_and_state(self) -> None:
        events = valid_runtime_trace()
        payload = self.candidate_view_payload()
        payload["rows"][0]["member_registrations"][0]["revision_id"] = "R-OLD"
        events.append(runtime_event("E-7", 7, "candidate_view_snapshot_created", "engine", payload))
        self.assertTrue(any("revision_id is not current" in e for e in validate_runtime_events(events)))
        events = valid_runtime_trace()
        payload = self.candidate_view_payload()
        payload["rows"][0]["member_registrations"][0]["registration_state"] = "dead"
        events.append(runtime_event("E-7", 7, "candidate_view_snapshot_created", "engine", payload))
        self.assertTrue(any("registration_state mismatches" in e for e in validate_runtime_events(events)))

    def test_candidate_view_cannot_duplicate_registration_across_rows(self) -> None:
        events = valid_runtime_trace()
        payload = self.candidate_view_payload()
        second = dict(payload["rows"][0])
        second["view_row_id"] = "CV-1-ROW-2"
        second["row_no"] = 2
        payload["rows"].append(second)
        events.append(runtime_event("E-7", 7, "candidate_view_snapshot_created", "engine", payload))
        self.assertTrue(any("registration_id duplicated within snapshot" in e
                            for e in validate_runtime_events(events)))

    def test_candidate_view_cannot_count_alias_as_active_member(self) -> None:
        events = valid_runtime_trace()
        identity = {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10"}
        events.append(runtime_event("E-7", 7, "registration_created", "engine",
                                    {"mechanism_id": "M-10", "registration_id": "G-10",
                                     "revision_id": "R-10", "state": "pending"}, identity))
        events.append(runtime_event("E-8", 8, "mechanism_merge", "engine",
                                    {"canonical_mechanism_id": "M-9", "alias_mechanism_ids": ["M-10"],
                                     "source_registration_ids": ["G-9", "G-10"],
                                     "physical_causal_equivalence": True, "premise_equivalence": True,
                                     "axis_equivalence": True, "evidence_applicability_rechecked": True,
                                     "history_preserved": True}))
        payload = self.candidate_view_payload()
        payload["rows"][0]["alias_mechanism_ids"] = ["M-10"]
        payload["rows"][0]["member_registrations"].append({
            "mechanism_id": "M-10", "registration_id": "G-10",
            "revision_id": "R-10", "registration_state": "pending",
        })
        events.append(runtime_event("E-9", 9, "candidate_view_snapshot_created", "engine", payload))
        self.assertTrue(any("alias mechanism_id cannot be an active view member" in e
                            for e in validate_runtime_events(events)))

    def test_l1_has_explicit_recall_event_permission(self) -> None:
        events = valid_runtime_trace()
        events.append(runtime_event("E-7", 7, "kb_recall_completed", "l1",
                                    {"query_id": "Q-1", "kb_version": "KB-1",
                                     "hits": [], "normalization_map": {}}))
        self.assertTrue(any("recall has no preceding query" in e
                            for e in validate_runtime_events(events)))

    def test_runtime_adapter_has_explicit_source_capture_permission(self) -> None:
        events = valid_runtime_trace()
        events.append(runtime_event("E-7", 7, "source_snapshot_captured", "runtime_adapter",
                                    {"source_id": "S-1", "content_hash": "sha256:abc",
                                     "capture_method": "export"}))
        self.assertEqual([], validate_runtime_events(events))

    def test_unknown_actor_event_combination_is_rejected(self) -> None:
        events = valid_runtime_trace()
        events[0]["actor_module"] = "l1"
        self.assertTrue(any("must be emitted by engine" in e
                            for e in validate_runtime_events(events)))

    def test_missing_arithmetic_evidence_fails_closed(self) -> None:
        events = valid_runtime_trace()
        events.append(runtime_event("E-7", 7, "recall", "engine",
                                    {"mechanism_id": "M-9", "registration_id": "G-9",
                                     "old_revision_id": "R-9", "new_revision_id": "R-10",
                                     "reason": "symptom_residual", "to_state": "pending"},
                                    {"mechanism_id": "M-9", "registration_id": "G-9",
                                     "revision_id": "R-9"}))
        self.assertTrue(any("missing payload fields" in e for e in validate_runtime_events(events)))



def valid_migration_events() -> list[dict[str, Any]]:
    return [
        runtime_event("K-1", 1, "kb_query_started", "engine",
                      {"query_id": "Q-1", "query": "pump pressure decay",
                       "raw_symptoms": ["pressure decays after stop"],
                       "device_model": "P-200",
                       "device_structure": {"components": ["pump", "check valve"]},
                       "kb_version": "KB-2026-12", "input_snapshot_id": "IN-1"}),
        runtime_event("K-2", 2, "kb_recall_completed", "l1",
                      {"query_id": "Q-1", "kb_version": "KB-2026-12",
                       "hits": [{"case_id": "CASE-7", "rank": 1, "score": 0.91}],
                       "normalization_map": {"pressure_drop": "pressure_decay"}}),
        runtime_event("K-3", 3, "migration_assessed", "engine",
                      {"migration_id": "MIG-1", "query_id": "Q-1", "mechanism_id": "MECH-1",
                       "structural_correspondence": [{"source": "CASE-7", "target": "P-2"}],
                       "applicability_checks": [{"condition": "same topology", "result": "met"}],
                       "condition_differences": [{"condition": "ambient temperature", "impact": "reviewed"}],
                       "causal_basis": [{"link": "seal leak -> pressure decay", "source": "physics"}],
                       "migration_level": "full",
                       "registration_basis": [{"evidence_ref": "EV-1", "axis": "pressure_decay"}]}),
        runtime_event("K-4", 4, "counterexample_checked", "engine",
                      {"migration_id": "MIG-1", "counterexamples_considered": ["CASE-9"],
                       "result": "passed", "rationale": "counterexample conditions do not match"}),
        runtime_event("K-5", 5, "migration_decision", "engine",
                      {"migration_id": "MIG-1", "outcome": "accepted_full",
                       "formal_registration": True, "evidence_refs": ["CASE-7", "EV-1"]}),
    ]


class KBMigrationContractTests(unittest.TestCase):
    def test_complete_full_migration_chain_passes(self) -> None:
        self.assertEqual([], validate_runtime_events(valid_migration_events()))

    def test_migration_without_counterexample_is_rejected(self) -> None:
        events = valid_migration_events()
        events.pop(3)
        events.pop(3)
        errors = validate_runtime_events(events)
        self.assertTrue(any("mandatory counterexample check" in e for e in errors))

    def test_migration_cannot_skip_applicability_or_causal_basis(self) -> None:
        events = valid_migration_events()
        events[2]["payload"]["applicability_checks"] = []
        self.assertTrue(any("applicability_checks missing or empty" in e
                            for e in validate_runtime_events(events)))

    def test_failed_counterexample_cannot_be_promoted_to_full(self) -> None:
        events = valid_migration_events()
        events[3]["payload"]["result"] = "failed"
        self.assertTrue(any("full migration requires passed counterexample check" in e
                            for e in validate_runtime_events(events)))

    def test_degraded_migration_is_a_hint_not_formal_registration(self) -> None:
        events = valid_migration_events()
        events[2]["payload"]["migration_level"] = "degraded"
        events[4]["payload"]["outcome"] = "accepted_degraded"
        events[4]["payload"]["formal_registration"] = False
        self.assertEqual([], validate_runtime_events(events))

    def test_degraded_migration_cannot_formally_register(self) -> None:
        events = valid_migration_events()
        events[2]["payload"]["migration_level"] = "degraded"
        events[4]["payload"]["outcome"] = "accepted_degraded"
        self.assertTrue(any("formal_registration allowed only" in e
                            for e in validate_runtime_events(events)))

    def test_rejected_migration_is_recorded_explicitly(self) -> None:
        events = valid_migration_events()
        events[2]["payload"]["migration_level"] = "rejected"
        events[3]["payload"]["result"] = "failed"
        events[4]["payload"]["outcome"] = "rejected"
        events[4]["payload"]["formal_registration"] = False
        self.assertEqual([], validate_runtime_events(events))



if __name__ == "__main__":
    unittest.main(verbosity=2)
