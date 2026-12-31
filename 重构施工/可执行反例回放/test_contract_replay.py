"""Independent contract oracle for four-module counterexample traces.

This validates recorded engine/knife/ledger traces. It does NOT implement or
claim to test the production diagnostic engine itself.
"""
from __future__ import annotations

import unittest
from typing import Any

from runtime_trace import validate_runtime_events
from candidate_view_contract import build_semantic_view_projection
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
         "parent_old_revision_id": "R-P", "parent_new_revision_id": "R-P-SPLIT",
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
         "canonical_registration_id": "G-C", "canonical_registration_strategy": "reuse_unique_active_canonical",
         "canonical_registration_reason": "unique_active_canonical",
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
                                     "parent_old_revision_id": "R-9", "parent_new_revision_id": "R-12",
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
                                     "parent_old_revision_id": "R-9", "parent_new_revision_id": "R-12",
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
                           "history_preserved": True,
                           "canonical_registration_id": "G-C",
                           "canonical_registration_strategy": "reuse_unique_active_canonical",
                           "canonical_registration_reason": "unique_active_canonical"}),
        ]
        self.assertEqual([], validate_runtime_events(events))

    @staticmethod
    def candidate_view_payload(snapshot_id: str = "CV-1",
                               previous_snapshot_id: str | None = None,
                               members: list[dict[str, Any]] | None = None,
                               label: str = "single mechanism explains the pressure decay") -> dict[str, Any]:
        return {
            "snapshot_id": snapshot_id,
            "previous_snapshot_id": previous_snapshot_id,
            "re_evaluation_id": "RE-1" if previous_snapshot_id is None else "RE-2",
            "rebuild_reason": "initial_build" if previous_snapshot_id is None else "mechanism_state_change",
            "source_state_ref": "STATE-1",
            "candidate_count": 1,
            "sigma": 0.42,
            "rows": [{
                "view_row_id": f"{snapshot_id}-ROW-1",
                "row_no": 1,
                "row_status": "active",
                "explanation_claim": label,
                "composition_type": "single_mechanism",
                "member_registrations": members or [{
                    "mechanism_id": "M-9", "registration_id": "G-9",
                    "revision_id": "R-9", "registration_state": "pending",
                }],
                "confidence_value": 0.42,
                "score_owner": "candidate_hypothesis",
                "score_basis_refs": ["BASIS-9"],
                "score_inherited": False,
                "canonical_mechanism_id": "M-9",
                "alias_mechanism_ids": [],
                "display_payload": {"label": label},
            }],
        }

    @staticmethod
    def state_re_evaluated(event_id: str, sequence: int, reeval_id: str,
                           cycle_id: str, base_snapshot_id: str | None,
                           payload: dict[str, Any], result: str) -> dict[str, Any]:
        return runtime_event(
            event_id, sequence, "state_re_evaluated", "engine",
            {
                "re_evaluation_id": reeval_id,
                "cycle_id": cycle_id,
                "diagnostic_state_ref": f"STATE-{cycle_id}",
                "base_snapshot_id": base_snapshot_id,
                "evaluation_reason": "cycle_re_evaluation",
                "semantic_view_projection": build_semantic_view_projection(payload),
                "evaluation_result": result,
            },
        )

    def test_candidate_view_initial_snapshot_and_rebuild_are_traceable(self) -> None:
        events = valid_runtime_trace()
        first = self.candidate_view_payload()
        events.append(self.state_re_evaluated("E-7", 7, "RE-1", "CYCLE-1", None, first, "changed"))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", first))
        second = self.candidate_view_payload("CV-2", "CV-1", label="updated explanation")
        events.append(self.state_re_evaluated("E-9", 9, "RE-2", "CYCLE-2", "CV-1", second, "changed"))
        events.append(runtime_event("E-10", 10, "candidate_view_rebuilt", "engine", second))
        self.assertEqual([], validate_runtime_events(events))

    def test_candidate_view_rebuild_requires_preceding_snapshot(self) -> None:
        events = valid_runtime_trace()
        payload = self.candidate_view_payload("CV-2", "CV-MISSING")
        events.append(runtime_event("E-7", 7, "candidate_view_rebuilt", "engine", payload))
        self.assertTrue(any("preceding snapshot" in e for e in validate_runtime_events(events)))

    def test_candidate_view_history_must_be_linear_and_have_one_root(self) -> None:
        events = valid_runtime_trace()
        first = self.candidate_view_payload()
        events.append(self.state_re_evaluated("E-7", 7, "RE-1", "CYCLE-1", None, first, "changed"))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", first))
        second = self.candidate_view_payload("CV-2", "CV-1", label="second explanation")
        events.append(self.state_re_evaluated("E-9", 9, "RE-2", "CYCLE-2", "CV-1", second, "changed"))
        events.append(runtime_event("E-10", 10, "candidate_view_rebuilt", "engine", second))
        third = self.candidate_view_payload("CV-3", "CV-1", label="third explanation")
        events.append(self.state_re_evaluated("E-11", 11, "RE-3", "CYCLE-3", "CV-1", third, "changed"))
        events.append(runtime_event("E-12", 12, "candidate_view_rebuilt", "engine", third))
        self.assertTrue(any("extend the latest snapshot" in e or "base_snapshot_id" in e
                            for e in validate_runtime_events(events)))

        events = valid_runtime_trace()
        first = self.candidate_view_payload()
        events.append(self.state_re_evaluated("E-7", 7, "RE-1", "CYCLE-1", None, first, "changed"))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", first))
        other = self.candidate_view_payload("CV-OTHER", None, label="second root")
        events.append(self.state_re_evaluated("E-9", 9, "RE-2", "CYCLE-2", "CV-1", other, "changed"))
        events.append(runtime_event("E-10", 10, "candidate_view_snapshot_created", "engine", other))
        self.assertTrue(any("snapshot event type" in e or "previous_snapshot_id" in e or "may only occur once" in e
                            for e in validate_runtime_events(events)))

    def test_terminal_registration_cannot_be_in_active_candidate_row(self) -> None:
        events = valid_runtime_trace()
        identity = {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-10"}
        events.append(runtime_event("E-7", 7, "registration_transition", "engine",
                                    {"registration_id": "G-9", "to_state": "dead",
                                     "cause": "own_axis_evidence", "revision_id": "R-10",
                                     "own_axis_evidence": True,
                                     "evidence_refs": ["OBS-DEATH-1"],
                                     "covered_axes": ["pressure decay under startup load"]}, identity))
        payload = self.candidate_view_payload()
        payload["rows"][0]["member_registrations"][0]["revision_id"] = "R-10"
        payload["rows"][0]["member_registrations"][0]["registration_state"] = "dead"
        events.append(self.state_re_evaluated("E-8", 8, "RE-1", "CYCLE-1", None, payload, "changed"))
        events.append(runtime_event("E-9", 9, "candidate_view_snapshot_created", "engine", payload))
        self.assertTrue(any("terminal registration cannot be an active view member" in e
                            for e in validate_runtime_events(events)))

    def test_candidate_view_member_must_match_current_revision_and_state(self) -> None:
        events = valid_runtime_trace()
        payload = self.candidate_view_payload()
        payload["rows"][0]["member_registrations"][0]["revision_id"] = "R-OLD"
        events.append(self.state_re_evaluated("E-7", 7, "RE-1", "CYCLE-1", None, payload, "changed"))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", payload))
        self.assertTrue(any("revision_id is not current" in e for e in validate_runtime_events(events)))
        events = valid_runtime_trace()
        payload = self.candidate_view_payload()
        payload["rows"][0]["member_registrations"][0]["registration_state"] = "dead"
        events.append(self.state_re_evaluated("E-7", 7, "RE-1", "CYCLE-1", None, payload, "changed"))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", payload))
        self.assertTrue(any("registration_state mismatches" in e for e in validate_runtime_events(events)))

    def test_candidate_view_cannot_duplicate_registration_across_rows(self) -> None:
        events = valid_runtime_trace()
        payload = self.candidate_view_payload()
        second = dict(payload["rows"][0])
        second["view_row_id"] = "CV-1-ROW-2"
        second["row_no"] = 2
        second["explanation_claim"] = "another displayed explanation"
        second["display_payload"] = {"label": "another displayed explanation"}
        payload["rows"].append(second)
        payload["candidate_count"] = 2
        payload["sigma"] = 0.84
        events.append(self.state_re_evaluated("E-7", 7, "RE-1", "CYCLE-1", None, payload, "changed"))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", payload))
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
                                     "canonical_registration_id": "G-9",
                                     "canonical_registration_strategy": "reuse_unique_active_canonical",
                                     "canonical_registration_reason": "unique_active_canonical",
                                     "physical_causal_equivalence": True, "premise_equivalence": True,
                                     "axis_equivalence": True, "evidence_applicability_rechecked": True,
                                     "history_preserved": True}))
        payload = self.candidate_view_payload(members=[
            {"mechanism_id": "M-9", "registration_id": "G-9",
             "revision_id": "R-9", "registration_state": "pending"},
            {"mechanism_id": "M-10", "registration_id": "G-10",
             "revision_id": "R-10", "registration_state": "pending"},
        ])
        payload["rows"][0]["alias_mechanism_ids"] = ["M-10"]
        events.append(self.state_re_evaluated("E-9", 9, "RE-1", "CYCLE-1", None, payload, "changed"))
        events.append(runtime_event("E-10", 10, "candidate_view_snapshot_created", "engine", payload))
        self.assertTrue(any("alias mechanism_id cannot be an active view member"
                            in e for e in validate_runtime_events(events)))

    def test_jointly_required_candidate_requires_and_and_independent_members(self) -> None:
        events = valid_runtime_trace()
        identity = {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10"}
        events.append(runtime_event("E-7", 7, "registration_created", "engine",
                                    {"mechanism_id": "M-10", "registration_id": "G-10",
                                     "revision_id": "R-10", "state": "pending"}, identity))
        payload = self.candidate_view_payload(members=[
            {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-9",
             "registration_state": "pending", "causal_role": "upstream pressure source",
             "causal_role_type": "excitation_source", "role_basis_ref": "ROLE-9", "role_status": "hypothesis",
             "necessity_basis_ref": "NEC-9", "falsification_axis_ref": "AXIS-9"},
            {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10",
             "registration_state": "pending", "causal_role": "downstream retention path",
             "causal_role_type": "response_amplifier", "role_basis_ref": "ROLE-10", "role_status": "hypothesis",
             "necessity_basis_ref": "NEC-10", "falsification_axis_ref": "AXIS-10"},
        ])
        row = payload["rows"][0]
        row["composition_type"] = "jointly_required"
        row["joint_explanation"] = {
            "joint_relation": "AND",
            "full_symptom_coverage": True,
            "every_member_necessary": True,
            "independently_falsifiable": True,
            "alternatives_separated": True,
            "not_multisite_same_mechanism": True,
            "causal_links": [{
                "from_mechanism_id": "M-9", "to_mechanism_id": "M-10",
                "link_type": "amplifies",
                "causal_link_statement": "The upstream source drives the downstream response",
                "causal_basis_ref": "CAUSE-LINK-1", "evidence_status": "hypothesis",
            }],
            "interaction_sequence": ["The source provides the input", "The receiving mechanism amplifies its effect"],
            "joint_expected_outcome_signature": {"pattern": "combined response"},
            "joint_falsifying_conditions": ["No source or response effect under valid coverage"],
            "single_member_insufficiency": {
                "G-9": "The source alone cannot explain the downstream retention response",
                "G-10": "The retention path alone cannot explain the upstream pressure source",
            },
            "evidence_boundary": {
                "direct_support_refs": ["CAUSE-LINK-1"], "counterevidence_refs": [],
                "unknowns": ["Exact operating condition remains unknown"],
                "not_established": ["The combined physical root cause is not established"],
            },
        }
        events.append(self.state_re_evaluated("E-8", 8, "RE-1", "CYCLE-1", None, payload, "changed"))
        events.append(runtime_event("E-9", 9, "candidate_view_snapshot_created", "engine", payload))
        self.assertEqual([], validate_runtime_events(events))

        invalid = self.candidate_view_payload(members=[
            {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-9",
             "registration_state": "pending", "causal_role": "branch A observation",
             "causal_role_type": "excitation_source", "role_basis_ref": "ROLE-9", "role_status": "hypothesis",
             "necessity_basis_ref": "NEC-9", "falsification_axis_ref": "AXIS-9"},
            {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10",
             "registration_state": "pending", "causal_role": "branch B observation",
             "causal_role_type": "response_amplifier", "role_basis_ref": "ROLE-10", "role_status": "hypothesis",
             "necessity_basis_ref": "NEC-10", "falsification_axis_ref": "AXIS-10"},
        ])
        invalid["rows"][0]["composition_type"] = "jointly_required"
        invalid["rows"][0]["joint_explanation"] = dict(row["joint_explanation"])
        invalid["rows"][0]["joint_explanation"]["not_multisite_same_mechanism"] = False
        errors = validate_runtime_events(valid_runtime_trace() + [
            runtime_event("E-7", 7, "registration_created", "engine",
                          {"mechanism_id": "M-10", "registration_id": "G-10",
                           "revision_id": "R-10", "state": "pending"}, identity),
            self.state_re_evaluated("E-8", 8, "RE-1", "CYCLE-1", None, invalid, "changed"),
            runtime_event("E-9", 9, "candidate_view_snapshot_created", "engine", invalid),
        ])
        self.assertTrue(any("not_multisite_same_mechanism" in e for e in errors))

    def test_c113_unbalance_excitation_and_bearing_seat_resonance_remain_distinct_joint_members(self) -> None:
        # Structural fixture based on C113 after the answer key was revealed.
        # It tests the view contract, not the physical truth of the diagnosis.
        events = valid_runtime_trace()
        second_identity = {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10"}
        events.append(runtime_event("E-7", 7, "registration_created", "engine",
                                    {"mechanism_id": "M-10", "registration_id": "G-10",
                                     "revision_id": "R-10", "state": "pending"}, second_identity))
        members = [
            {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-9",
             "registration_state": "pending", "causal_role": "rotor mass-distribution error creates 1x forcing",
             "causal_role_type": "excitation_source", "role_basis_ref": "C113-ROLE-UNBALANCE",
             "role_status": "hypothesis", "necessity_basis_ref": "C113-NECESSITY-UNBALANCE",
             "falsification_axis_ref": "C113-AXIS-UNBALANCE"},
            {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10",
             "registration_state": "pending", "causal_role": "bearing-seat structural response amplifies forcing near a critical speed",
             "causal_role_type": "response_amplifier", "role_basis_ref": "C113-ROLE-BEARING-SEAT",
             "role_status": "hypothesis", "necessity_basis_ref": "C113-NECESSITY-RESONANCE",
             "falsification_axis_ref": "C113-AXIS-RESONANCE"},
        ]
        payload = self.candidate_view_payload(members=members)
        row = payload["rows"][0]
        row["composition_type"] = "jointly_required"
        row["explanation_claim"] = (
            "Rotor unbalance supplies the 1x excitation and bearing-seat resonance "
            "amplifies the response in a speed-dependent critical range."
        )
        row["joint_explanation"] = {
            "joint_relation": "AND",
            "full_symptom_coverage": True,
            "every_member_necessary": True,
            "independently_falsifiable": True,
            "alternatives_separated": True,
            "not_multisite_same_mechanism": True,
            "causal_links": [{
                "from_mechanism_id": "M-9", "to_mechanism_id": "M-10",
                "link_type": "amplifies",
                "causal_link_statement": "Rotor 1x excitation is amplified by bearing-seat resonance",
                "causal_basis_ref": "C113-CAUSAL-INTERACTION", "evidence_status": "hypothesis",
            }],
            "interaction_sequence": ["Rotor unbalance supplies 1x forcing", "Bearing-seat response amplifies vibration near its peak"],
            "joint_expected_outcome_signature": {"pattern": "1x dominant with speed-dependent amplitude peak"},
            "joint_falsifying_conditions": ["No 1x excitation or no repeatable speed-dependent response under valid coverage"],
            "single_member_insufficiency": {
                "G-9": "Unbalance alone does not explain the narrow speed-dependent amplitude peak",
                "G-10": "Resonance alone does not provide the primary excitation source",
            },
            "evidence_boundary": {
                "direct_support_refs": ["C113-R1-ONE-X", "C113-R2-SPEED-PEAK"],
                "counterevidence_refs": [],
                "unknowns": ["Exact peak speed, phase, measurement point and original curves are missing"],
                "not_established": ["Bearing-seat topology mapping and physical modal verification are not established"],
            },
        }
        self.assertEqual(2, len({m["mechanism_id"] for m in row["member_registrations"]}))
        self.assertEqual({"M-9", "M-10"}, {m["mechanism_id"] for m in row["member_registrations"]})
        events.append(self.state_re_evaluated("E-8", 8, "RE-1", "CYCLE-C113", None, payload, "changed"))
        events.append(runtime_event("E-9", 9, "candidate_view_snapshot_created", "engine", payload))
        self.assertEqual([], validate_runtime_events(events))

    def test_or_alternative_cannot_be_encoded_as_jointly_required(self) -> None:
        events = valid_runtime_trace()
        identity = {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10"}
        events.append(runtime_event("E-7", 7, "registration_created", "engine",
                                    {"mechanism_id": "M-10", "registration_id": "G-10",
                                     "revision_id": "R-10", "state": "pending"}, identity))
        payload = self.candidate_view_payload(members=[
            {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-9",
             "registration_state": "pending", "causal_role": "alternative A",
             "necessity_basis_ref": "NEC-9", "falsification_axis_ref": "AXIS-9"},
            {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10",
             "registration_state": "pending", "causal_role": "alternative B",
             "necessity_basis_ref": "NEC-10", "falsification_axis_ref": "AXIS-10"},
        ])
        payload["rows"][0]["composition_type"] = "jointly_required"
        payload["rows"][0]["joint_explanation"] = {
            "joint_relation": "OR", "full_symptom_coverage": True,
            "every_member_necessary": False, "independently_falsifiable": True,
            "alternatives_separated": False, "not_multisite_same_mechanism": True,
            "causal_links": [{"from_mechanism_id": "M-9", "to_mechanism_id": "M-10",
                              "causal_basis_ref": "CAUSE-LINK-1"}],
        }
        events.append(self.state_re_evaluated("E-8", 8, "RE-1", "CYCLE-1", None, payload, "changed"))
        events.append(runtime_event("E-9", 9, "candidate_view_snapshot_created", "engine", payload))
        errors = validate_runtime_events(events)
        self.assertTrue(any("must be AND" in e for e in errors))

    def test_d4_new_canonical_registration_is_pending_and_separate_from_alias(self) -> None:
        events = valid_runtime_trace()
        alias_identity = {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-12"}
        dead_identity = {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-10"}
        new_canonical_identity = {"mechanism_id": "M-9", "registration_id": "G-11", "revision_id": "R-11"}
        events.extend([
            runtime_event("E-7", 7, "registration_transition", "engine",
                          {"registration_id": "G-9", "to_state": "dead",
                           "cause": "own_axis_evidence", "revision_id": "R-10",
                                     "own_axis_evidence": True,
                                     "evidence_refs": ["OBS-DEATH-1"],
                                     "covered_axes": ["pressure decay under startup load"]}, dead_identity),
            runtime_event("E-8", 8, "registration_created", "engine",
                          {"mechanism_id": "M-10", "registration_id": "G-10",
                           "revision_id": "R-12", "state": "pending"}, alias_identity),
            runtime_event("E-9", 9, "registration_created", "engine",
                          {"mechanism_id": "M-9", "registration_id": "G-11",
                           "revision_id": "R-11", "state": "pending"}, new_canonical_identity),
            runtime_event("E-10", 10, "mechanism_merge", "engine",
                          {"canonical_mechanism_id": "M-9", "alias_mechanism_ids": ["M-10"],
                           "source_registration_ids": ["G-9", "G-10"],
                           "canonical_registration_id": "G-11",
                           "canonical_registration_strategy": "new_pending_canonical",
                           "canonical_registration_reason": "prior_canonical_instance_terminal",
                           "physical_causal_equivalence": True, "premise_equivalence": True,
                           "axis_equivalence": True, "evidence_applicability_rechecked": True,
                           "history_preserved": True}),
        ])
        self.assertEqual([], validate_runtime_events(events))

    def test_d4_multiple_active_canonical_registrations_block_merge(self) -> None:
        events = valid_runtime_trace()
        identity = {"mechanism_id": "M-9", "registration_id": "G-11", "revision_id": "R-11"}
        alias_identity = {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10"}
        events.extend([
            runtime_event("E-7", 7, "registration_created", "engine",
                          {"mechanism_id": "M-9", "registration_id": "G-11",
                           "revision_id": "R-11", "state": "pending"}, identity),
            runtime_event("E-8", 8, "registration_created", "engine",
                          {"mechanism_id": "M-10", "registration_id": "G-10",
                           "revision_id": "R-10", "state": "pending"}, alias_identity),
            runtime_event("E-9", 9, "mechanism_merge", "engine",
                          {"canonical_mechanism_id": "M-9", "alias_mechanism_ids": ["M-10"],
                           "source_registration_ids": ["G-9", "G-10"],
                           "canonical_registration_id": "G-9",
                           "canonical_registration_strategy": "reuse_unique_active_canonical",
                           "canonical_registration_reason": "unique_active_canonical",
                           "physical_causal_equivalence": True, "premise_equivalence": True,
                           "axis_equivalence": True, "evidence_applicability_rechecked": True,
                           "history_preserved": True}),
        ])
        self.assertTrue(any("multiple active canonical registrations" in e
                            for e in validate_runtime_events(events)))

    def test_candidate_sigma_is_sum_of_row_scores_once(self) -> None:
        events = valid_runtime_trace()
        payload = self.candidate_view_payload()
        payload["sigma"] = 0.84
        events.append(self.state_re_evaluated("E-7", 7, "RE-1", "CYCLE-1", None, payload, "changed"))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", payload))
        self.assertTrue(any("sigma does not equal" in e for e in validate_runtime_events(events)))

    def test_d7_id_only_change_does_not_create_snapshot(self) -> None:
        events = valid_runtime_trace()
        first = self.candidate_view_payload()
        events.append(self.state_re_evaluated("E-7", 7, "RE-1", "CYCLE-1", None, first, "changed"))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", first))
        second = self.candidate_view_payload("unused-new-id", "CV-1")
        second["rows"][0]["view_row_id"] = "brand-new-row-id"
        events.append(self.state_re_evaluated("E-9", 9, "RE-2", "CYCLE-2", "CV-1",
                                              second, "unchanged"))
        self.assertEqual([], validate_runtime_events(events))

    def test_d7_changed_projection_requires_snapshot(self) -> None:
        events = valid_runtime_trace()
        first = self.candidate_view_payload()
        events.append(self.state_re_evaluated("E-7", 7, "RE-1", "CYCLE-1", None, first, "changed"))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", first))
        changed = self.candidate_view_payload("CV-2", "CV-1", label="changed visible hypothesis")
        events.append(self.state_re_evaluated("E-9", 9, "RE-2", "CYCLE-2", "CV-1",
                                              changed, "changed"))
        errors = validate_runtime_events(events)
        self.assertTrue(any("must be followed immediately" in e for e in errors))

    def joint_candidate_payload(self, members: list[dict[str, Any]],
                                 snapshot_id: str = "CV-1",
                                 previous_snapshot_id: str | None = None,
                                 label: str = "M-9 and M-10 are jointly necessary") -> dict[str, Any]:
        payload = self.candidate_view_payload(
            snapshot_id, previous_snapshot_id, members, label
        )
        row = payload["rows"][0]
        row["composition_type"] = "jointly_required"
        row["canonical_mechanism_id"] = members[0]["mechanism_id"]
        for index, member in enumerate(members):
            member.setdefault("causal_role_type", "excitation_source" if index == 0 else "response_amplifier")
            member.setdefault("role_basis_ref", "ROLE-" + member["registration_id"])
            member.setdefault("role_status", "hypothesis")
        row["joint_explanation"] = {
            "joint_relation": "AND",
            "full_symptom_coverage": True,
            "every_member_necessary": True,
            "independently_falsifiable": True,
            "alternatives_separated": True,
            "not_multisite_same_mechanism": True,
            "causal_links": [{
                "from_mechanism_id": members[0]["mechanism_id"],
                "to_mechanism_id": members[1]["mechanism_id"],
                "link_type": "amplifies",
                "causal_link_statement": "The first mechanism feeds the second mechanism's response",
                "causal_basis_ref": "CAUSE-LINK-1",
                "evidence_status": "hypothesis",
            }],
            "interaction_sequence": ["First mechanism provides an input", "Second mechanism changes the response"],
            "joint_expected_outcome_signature": {"pattern": "combined mechanism signature"},
            "joint_falsifying_conditions": ["Neither predicted member contribution is observed under valid coverage"],
            "single_member_insufficiency": {
                member["registration_id"]: "This member alone does not explain the full joint outcome"
                for member in members
            },
            "evidence_boundary": {
                "direct_support_refs": ["CAUSE-LINK-1"], "counterevidence_refs": [],
                "unknowns": ["Operating conditions and original measurements remain incomplete"],
                "not_established": ["Physical root cause is not established by this structural fixture"],
            },
        }
        return payload

    def test_d2_split_children_are_registered_and_parent_is_superseded(self) -> None:
        events = valid_runtime_trace()
        split = {
            "parent_mechanism_id": "M-9", "parent_registration_id": "G-9",
            "parent_old_revision_id": "R-9", "parent_new_revision_id": "R-12",
            "parent_child_mapping_recorded": True, "parent_marked_split_or_superseded": True,
            "parent_history_preserved": True, "automatic_evidence_copy": False,
            "children": [
                {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10",
                 "state": "pending", "inherited_score": False, "automatic_evidence_copy": False},
                {"mechanism_id": "M-11", "registration_id": "G-11", "revision_id": "R-11",
                 "state": "pending", "inherited_score": False, "automatic_evidence_copy": False},
            ],
        }
        events.append(runtime_event("E-7", 7, "mechanism_split", "engine", split))
        child_view = self.candidate_view_payload(
            members=[{"mechanism_id": "M-10", "registration_id": "G-10",
                      "revision_id": "R-10", "registration_state": "pending"}],
            label="split child M-10 independently explains the case",
        )
        child_view["rows"][0]["canonical_mechanism_id"] = "M-10"
        events.append(self.state_re_evaluated("E-8", 8, "RE-1", "CYCLE-1", None,
                                              child_view, "changed"))
        events.append(runtime_event("E-9", 9, "candidate_view_snapshot_created", "engine", child_view))
        self.assertEqual([], validate_runtime_events(events))

        invalid = valid_runtime_trace()
        invalid.append(runtime_event("E-7", 7, "mechanism_split", "engine", split))
        parent_view = self.candidate_view_payload(
            members=[{"mechanism_id": "M-9", "registration_id": "G-9",
                      "revision_id": "R-12", "registration_state": "superseded"}],
            label="old parent remains active",
        )
        parent_view["rows"][0]["canonical_mechanism_id"] = "M-9"
        invalid.append(self.state_re_evaluated("E-8", 8, "RE-1", "CYCLE-1", None,
                                               parent_view, "changed"))
        invalid.append(runtime_event("E-9", 9, "candidate_view_snapshot_created", "engine", parent_view))
        self.assertTrue(any("terminal registration cannot be an active view member"
                            in e for e in validate_runtime_events(invalid)))

    def test_d3_dead_joint_member_exits_row_without_killing_survivor(self) -> None:
        events = valid_runtime_trace()
        survivor = {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10",
                    "registration_state": "pending", "causal_role": "downstream retention",
                    "causal_role_type": "response_amplifier", "role_basis_ref": "ROLE-10", "role_status": "hypothesis",
                    "necessity_basis_ref": "NEC-10", "falsification_axis_ref": "AXIS-10"}
        events.append(runtime_event("E-7", 7, "registration_created", "engine",
                                    {"mechanism_id": "M-10", "registration_id": "G-10",
                                     "revision_id": "R-10", "state": "pending"},
                                    {"mechanism_id": "M-10", "registration_id": "G-10",
                                     "revision_id": "R-10"}))
        joint = self.joint_candidate_payload([
            {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-9",
             "registration_state": "pending", "causal_role": "upstream pressure source",
             "necessity_basis_ref": "NEC-9", "falsification_axis_ref": "AXIS-9"},
            survivor,
        ])
        events.append(self.state_re_evaluated("E-8", 8, "RE-1", "CYCLE-1", None, joint, "changed"))
        events.append(runtime_event("E-9", 9, "candidate_view_snapshot_created", "engine", joint))
        dead_identity = {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-12"}
        events.append(runtime_event("E-10", 10, "registration_transition", "engine",
                                    {"registration_id": "G-9", "to_state": "dead",
                                     "cause": "own_axis_evidence", "revision_id": "R-12",
                                     "own_axis_evidence": True,
                                     "evidence_refs": ["OBS-DEATH-2"],
                                     "covered_axes": ["pressure decay under startup load"]},
                                    dead_identity))
        rebuilt = self.candidate_view_payload(
            "CV-2", "CV-1",
            members=[{"mechanism_id": "M-10", "registration_id": "G-10",
                      "revision_id": "R-10", "registration_state": "pending"}],
            label="M-10 alone independently explains the complete symptom set",
        )
        rebuilt["rows"][0]["canonical_mechanism_id"] = "M-10"
        rebuilt["rows"][0]["score_basis_refs"] = ["BASIS-10"]
        events.append(self.state_re_evaluated("E-11", 11, "RE-2", "CYCLE-2", "CV-1",
                                              rebuilt, "changed"))
        events.append(runtime_event("E-12", 12, "candidate_view_rebuilt", "engine", rebuilt))
        self.assertEqual([], validate_runtime_events(events))

    def test_d3_survivor_cannot_keep_old_joint_explanation_after_member_death(self) -> None:
        events = valid_runtime_trace()
        survivor = {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10",
                    "registration_state": "pending", "causal_role": "downstream retention",
                    "necessity_basis_ref": "NEC-10", "falsification_axis_ref": "AXIS-10"}
        events.append(runtime_event("E-7", 7, "registration_created", "engine",
                                    {"mechanism_id": "M-10", "registration_id": "G-10",
                                     "revision_id": "R-10", "state": "pending"},
                                    {"mechanism_id": "M-10", "registration_id": "G-10",
                                     "revision_id": "R-10"}))
        joint = self.joint_candidate_payload([
            {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-9",
             "registration_state": "pending", "causal_role": "upstream pressure source",
             "necessity_basis_ref": "NEC-9", "falsification_axis_ref": "AXIS-9"},
            survivor,
        ])
        events.append(self.state_re_evaluated("E-8", 8, "RE-1", "CYCLE-1", None, joint, "changed"))
        events.append(runtime_event("E-9", 9, "candidate_view_snapshot_created", "engine", joint))
        dead_identity = {"mechanism_id": "M-9", "registration_id": "G-9", "revision_id": "R-12"}
        events.append(runtime_event("E-10", 10, "registration_transition", "engine",
                                    {"registration_id": "G-9", "to_state": "dead",
                                     "cause": "own_axis_evidence", "revision_id": "R-12",
                                     "own_axis_evidence": True,
                                     "evidence_refs": ["OBS-DEATH-2"],
                                     "covered_axes": ["pressure decay under startup load"]},
                                    dead_identity))
        invalid = self.candidate_view_payload(
            "CV-2", "CV-1",
            members=[{"mechanism_id": "M-10", "registration_id": "G-10",
                      "revision_id": "R-10", "registration_state": "pending"}],
            label="M-9 and M-10 are jointly necessary",
        )
        invalid["rows"][0]["canonical_mechanism_id"] = "M-10"
        events.append(self.state_re_evaluated("E-11", 11, "RE-2", "CYCLE-2", "CV-1",
                                              invalid, "changed"))
        events.append(runtime_event("E-12", 12, "candidate_view_rebuilt", "engine", invalid))
        self.assertTrue(any("cannot survive unchanged after a necessary member becomes terminal"
                            in e for e in validate_runtime_events(events)))

    def test_d5_view_row_id_cannot_be_reused_across_snapshots(self) -> None:
        events = valid_runtime_trace()
        first = self.candidate_view_payload()
        events.append(self.state_re_evaluated("E-7", 7, "RE-1", "CYCLE-1", None, first, "changed"))
        events.append(runtime_event("E-8", 8, "candidate_view_snapshot_created", "engine", first))
        second = self.candidate_view_payload("CV-2", "CV-1", label="changed visible claim")
        second["rows"][0]["view_row_id"] = "CV-1-ROW-1"
        events.append(self.state_re_evaluated("E-9", 9, "RE-2", "CYCLE-2", "CV-1", second, "changed"))
        events.append(runtime_event("E-10", 10, "candidate_view_rebuilt", "engine", second))
        self.assertTrue(any("view_row_id must be new in every snapshot"
                            in e for e in validate_runtime_events(events)))

    def test_d4_cannot_borrow_alias_registration_as_canonical(self) -> None:
        events = valid_runtime_trace()
        identity = {"mechanism_id": "M-10", "registration_id": "G-10", "revision_id": "R-10"}
        events.append(runtime_event("E-7", 7, "registration_created", "engine",
                                    {"mechanism_id": "M-10", "registration_id": "G-10",
                                     "revision_id": "R-10", "state": "pending"}, identity))
        events.append(runtime_event("E-8", 8, "mechanism_merge", "engine",
                                    {"canonical_mechanism_id": "M-9", "alias_mechanism_ids": ["M-10"],
                                     "source_registration_ids": ["G-9", "G-10"],
                                     "canonical_registration_id": "G-10",
                                     "canonical_registration_strategy": "reuse_unique_active_canonical",
                                     "canonical_registration_reason": "unique_active_canonical",
                                     "physical_causal_equivalence": True, "premise_equivalence": True,
                                     "axis_equivalence": True, "evidence_applicability_rechecked": True,
                                     "history_preserved": True}))
        self.assertTrue(any("canonical_registration_id mechanism_id mismatch" in e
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
