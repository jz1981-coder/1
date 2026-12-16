"""Positive and adversarial tests for knowledge/hook receipt event contracts."""

from __future__ import annotations

import copy
import hashlib
import unittest

from runtime_trace import validate_runtime_events
from test_contract_replay import runtime_event, valid_runtime_trace


def knowledge_payload(**overrides):
    excerpt = "§11.11：测温元件安装深度不足，热端未到保护套管有效测温位置，额外热阻使热耦合变差并导致响应迟缓。"
    payload = {
        "receipt_id": "KR-1",
        "source_type": "l1",
        "source_file": "3-L1_v2.44_AF同步注.txt",
        "declared_version": "v2.44_L1",
        "asset_section": "§11.11",
        "asset_locator": "症状指纹表第5行",
        "trigger_type": "knowledge_hint_condition",
        "triggering_fact_refs": ["F-1"],
        "retrieval_status": "retrieved",
        "retrieval_reason": "症状与条目指纹匹配后按需读取",
        "retrieval_query": "指示偏低且响应迟缓",
        "retrieval_method": "direct_read",
        "retrieval_result_refs": [],
        "read_scope": ["§11.11 第1至8行"],
        "asset_excerpt": excerpt,
        "asset_excerpt_digest": "sha256:" + hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
        "source_provenance": "本轮上传的 L1 文件正文",
        "applicability": "applicable",
        "applicability_reason": "型号和安装结构尚待现场核对，当前仅作为待核路径",
        "knowledge_claims": ["测温元件安装深度可能影响响应速度"],
        "supporting_conditions": ["指示偏低且响应迟钝"],
        "contradicting_conditions": [],
        "blind_to": ["尚未核实热电偶插入深度"],
        "safety_or_measurement_constraints": ["不得据此直接拆卸测温组件"],
        "verification_status": "R×2",
        "verification_timepoint": "T1",
        "verification_note": "两条独立实证支持该知识条目",
        "sidecar_adjudication_ref": None,
        "engine_disposition": "hint_retained",
        "disposition_reason": "只保留为待核知识路径，不自动建候选",
        "candidate_or_mechanism_change_ref": "none",
        "hook_receipt_id": None,
    }
    payload.update(overrides)
    return payload


def hook_payload(**overrides):
    lifecycle = {
        "declared": {"status": "confirmed", "evidence_refs": ["SRC-L0-1"], "limitation": None},
        "loaded": {"status": "confirmed", "evidence_refs": ["TARGET-LOAD-1"], "limitation": None},
        "fired": {"status": "confirmed", "evidence_refs": ["TARGET-TRIGGER-1"], "limitation": None},
        "returned": {"status": "confirmed", "evidence_refs": ["TARGET-RETURN-1"], "limitation": None},
        "verified": {"status": "verified", "evidence_refs": ["VERIFY-1"], "limitation": None},
    }
    payload = {
        "hook_receipt_id": "HR-1",
        "hook_id": "S-G14",
        "hook_version": "L0-v2.45AF",
        "source_file": "2-L0_v2.45AF_固有分岔与结算对账.txt",
        "asset_locator": "§0.7.6 S-G14",
        "trigger_type": "symptom_side_mandatory_enumeration",
        "triggering_fact_refs": ["F-1"],
        "observed_input_ref": "F-1",
        "matched_pattern": "intermittent failure after maintenance",
        "matched_location": "L0 §0.7.6 S-G14",
        "runtime_environment": "Yuanbao web conversation; target environment evidence retained",
        "output_ref": "TARGET-RETURN-1",
        "lifecycle": lifecycle,
        "verification_method": "Compare returned hook output against declared pattern and target evidence",
        "verification_rationale": "The target output matches the declared hook definition and trigger input",
        "source_provenance": "Target-side receipt exported to this conversation",
    }
    payload.update(overrides)
    return payload


def receipt_events():
    events = valid_runtime_trace()
    events.append(runtime_event("R-7", 7, "hook_receipt_recorded", "engine", hook_payload()))
    events.append(runtime_event(
        "R-8", 8, "knowledge_receipt_recorded", "engine",
        knowledge_payload(
            receipt_id="KR-1",
            hook_receipt_id="HR-1",
            engine_disposition="absorbed_as_mechanism_knowledge",
            disposition_reason="Returned hook content was read and independently checked",
            candidate_or_mechanism_change_ref="none",
            retrieval_method="hook_output",
        ),
    ))
    return events


class KnowledgeReceiptContractTests(unittest.TestCase):
    def test_direct_l1_knowledge_read_passes_without_claiming_hook_execution(self) -> None:
        events = valid_runtime_trace()
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", knowledge_payload()))
        self.assertEqual([], validate_runtime_events(events))

    def test_retrieved_knowledge_requires_read_scope_digest_and_claim(self) -> None:
        for field, value in (
            ("read_scope", []),
            ("asset_excerpt_digest", None),
            ("knowledge_claims", []),
        ):
            with self.subTest(field=field):
                events = valid_runtime_trace()
                payload = knowledge_payload()
                payload[field] = value
                events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
                self.assertTrue(validate_runtime_events(events))

    
    def test_retrieved_excerpt_digest_must_match_exact_excerpt(self) -> None:
        events = valid_runtime_trace()
        payload = knowledge_payload()
        payload["asset_excerpt"] += " 被篡改"
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
        self.assertTrue(any("does not match asset_excerpt" in e for e in validate_runtime_events(events)))

    def test_semantic_search_requires_a_retrieval_result_reference(self) -> None:
        events = valid_runtime_trace()
        payload = knowledge_payload(retrieval_method="semantic_search", retrieval_result_refs=[])
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
        self.assertTrue(any("semantic_search requires retrieval_result_refs" in e
                            for e in validate_runtime_events(events)))

    def test_hook_output_retrieval_requires_a_hook_receipt_link(self) -> None:
        events = valid_runtime_trace()
        payload = knowledge_payload(retrieval_method="hook_output", hook_receipt_id=None)
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
        self.assertTrue(any("hook_output requires hook_receipt_id" in e
                            for e in validate_runtime_events(events)))

    def test_retrieval_query_and_method_are_mandatory(self) -> None:
        events = valid_runtime_trace()
        payload = knowledge_payload(retrieval_query="", retrieval_method="guess")
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
        errors = validate_runtime_events(events)
        self.assertTrue(any("retrieval_query missing" in e for e in errors))
        self.assertTrue(any("invalid retrieval_method" in e for e in errors))

    def test_r1_requires_explicit_unverified_note(self) -> None:
        events = valid_runtime_trace()
        payload = knowledge_payload(verification_status="R×1", verification_note="仅一个来源")
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
        self.assertTrue(any("R×1" in e and "未验证" in e for e in validate_runtime_events(events)))

    def test_pending_reference_requires_sidecar_adjudication(self) -> None:
        events = valid_runtime_trace()
        payload = knowledge_payload(verification_status="⏳PENDING", sidecar_adjudication_ref=None)
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
        self.assertTrue(any("sidecar_adjudication_ref" in e for e in validate_runtime_events(events)))

    def test_unmarked_knowledge_reference_fails_closed(self) -> None:
        events = valid_runtime_trace()
        payload = knowledge_payload(verification_status="unmarked")
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
        self.assertTrue(any("unmarked is invalid" in e for e in validate_runtime_events(events)))

    def test_unread_or_inapplicable_knowledge_cannot_be_absorbed(self) -> None:
        for changes in (
            {"retrieval_status": "not_found", "read_scope": [], "asset_excerpt": None,
             "asset_excerpt_digest": None, "retrieval_result_refs": []},
            {"applicability": "unknown"},
            {"applicability": "not_applicable"},
        ):
            with self.subTest(changes=changes):
                events = valid_runtime_trace()
                payload = knowledge_payload(
                    **changes,
                    engine_disposition="absorbed_as_mechanism_knowledge",
                )
                events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
                self.assertTrue(any("absorption" in e for e in validate_runtime_events(events)))

    def test_full_hook_lifecycle_and_linked_knowledge_pass(self) -> None:
        self.assertEqual([], validate_runtime_events(receipt_events()))

    def test_loaded_claim_requires_target_runtime_evidence(self) -> None:
        events = receipt_events()
        events[6]["payload"]["lifecycle"]["loaded"]["evidence_refs"] = []
        self.assertTrue(any("loaded requires evidence_refs" in e for e in validate_runtime_events(events)))

    def test_loaded_confirmation_requires_declared_confirmation(self) -> None:
        events = receipt_events()
        events[6]["payload"]["lifecycle"]["declared"]["status"] = "unverified"
        events[6]["payload"]["lifecycle"]["declared"]["limitation"] = "Declaration source not available"
        self.assertTrue(any("loaded cannot be confirmed" in e for e in validate_runtime_events(events)))

    def test_fired_confirmation_requires_loaded_and_matching_input(self) -> None:
        events = receipt_events()
        events[6]["payload"]["lifecycle"]["loaded"]["status"] = "unverified"
        events[6]["payload"]["lifecycle"]["loaded"]["limitation"] = "Target load state not observable"
        self.assertTrue(any("fired status requires confirmed loaded" in e
                            for e in validate_runtime_events(events)))
        events = receipt_events()
        events[6]["payload"]["matched_pattern"] = None
        self.assertTrue(any("matched_pattern" in e for e in validate_runtime_events(events)))

    def test_returned_output_requires_a_confirmed_fired_event(self) -> None:
        events = receipt_events()
        events[6]["payload"]["lifecycle"]["fired"]["status"] = "not_triggered"
        events[6]["payload"]["lifecycle"]["fired"]["limitation"] = "No matching trigger in this input"
        events[6]["payload"]["lifecycle"]["returned"]["status"] = "confirmed"
        self.assertTrue(any("not-triggered hook" in e or "without confirmed fired" in e
                            for e in validate_runtime_events(events)))

    def test_verified_status_requires_returned_output_and_independent_evidence(self) -> None:
        events = receipt_events()
        events[6]["payload"]["lifecycle"]["returned"]["status"] = "unavailable"
        events[6]["payload"]["lifecycle"]["returned"]["limitation"] = "No returned content was captured"
        self.assertTrue(any("verification requires confirmed returned output" in e
                            for e in validate_runtime_events(events)))
        events = receipt_events()
        events[6]["payload"]["lifecycle"]["verified"]["evidence_refs"] = []
        self.assertTrue(any("verified status requires independent evidence_refs" in e
                            for e in validate_runtime_events(events)))

    def test_unverified_runtime_stage_cannot_be_followed_by_claimed_success(self) -> None:
        events = receipt_events()
        life = events[6]["payload"]["lifecycle"]
        life["loaded"] = {"status": "unverified", "evidence_refs": [], "limitation": "No target runtime evidence"}
        life["fired"] = {"status": "unverified", "evidence_refs": [], "limitation": "Cannot inspect hook execution"}
        life["returned"] = {"status": "confirmed", "evidence_refs": ["OUTPUT"], "limitation": None}
        self.assertTrue(any("after an unverified/unavailable prior stage" in e
                            for e in validate_runtime_events(events)))

    def test_not_triggered_is_distinct_from_fired_and_returned(self) -> None:
        events = valid_runtime_trace()
        payload = hook_payload()
        payload["lifecycle"]["fired"] = {
            "status": "not_triggered", "evidence_refs": ["TARGET-NO-MATCH-1"],
            "limitation": "The target input did not match this hook",
        }
        payload["lifecycle"]["returned"] = {
            "status": "not_applicable", "evidence_refs": [], "limitation": None,
        }
        payload["lifecycle"]["verified"] = {
            "status": "not_applicable", "evidence_refs": [], "limitation": None,
        }
        payload["observed_input_ref"] = None
        payload["matched_pattern"] = None
        payload["matched_location"] = None
        payload["output_ref"] = None
        payload["verification_method"] = None
        payload["verification_rationale"] = "No output exists to verify"
        events.append(runtime_event("R-7", 7, "hook_receipt_recorded", "engine", payload))
        self.assertEqual([], validate_runtime_events(events))

    def test_hook_linked_knowledge_requires_returned_output(self) -> None:
        events = receipt_events()
        events[6]["payload"]["lifecycle"]["returned"]["status"] = "unavailable"
        events[6]["payload"]["lifecycle"]["returned"]["limitation"] = "No output captured"
        events[7]["payload"]["retrieval_status"] = "retrieved"
        self.assertTrue(any("without returned hook output" in e for e in validate_runtime_events(events)))

    def test_hook_linked_absorption_requires_verified_hook_output(self) -> None:
        events = receipt_events()
        events[6]["payload"]["lifecycle"]["verified"]["status"] = "not_verified"
        events[7]["payload"]["engine_disposition"] = "absorbed_as_mechanism_knowledge"
        self.assertTrue(any("requires verified hook output" in e for e in validate_runtime_events(events)))

    def test_duplicate_knowledge_or_hook_receipt_id_is_rejected(self) -> None:
        events = receipt_events()
        duplicate = copy.deepcopy(events[6])
        duplicate["event_id"] = "R-9"
        duplicate["sequence"] = 9
        duplicate["occurred_at"] = "2026-12-02T02:00:09+08:00"
        events.append(duplicate)
        self.assertTrue(any("duplicate hook_receipt_id" in e for e in validate_runtime_events(events)))
        events = valid_runtime_trace()
        payload = knowledge_payload()
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
        payload2 = knowledge_payload(receipt_id="KR-1")
        events.append(runtime_event("R-8", 8, "knowledge_receipt_recorded", "engine", payload2))
        self.assertTrue(any("duplicate knowledge receipt_id" in e for e in validate_runtime_events(events)))

    def test_non_retrieved_knowledge_cannot_claim_read_content(self) -> None:
        events = valid_runtime_trace()
        payload = knowledge_payload(
            retrieval_status="not_found",
            read_scope=[],
            asset_excerpt=None,
            asset_excerpt_digest=None,
            retrieval_result_refs=[],
            knowledge_claims=["伪造的知识内容"],
            engine_disposition="pending",
        )
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
        self.assertTrue(any("cannot claim read knowledge" in e for e in validate_runtime_events(events)))

    def test_target_runtime_unobservable_is_recorded_without_faking_execution(self) -> None:
        events = valid_runtime_trace()
        payload = hook_payload()
        payload["runtime_environment"] = "Yuanbao web conversation; no target runtime telemetry available"
        payload["observed_input_ref"] = None
        payload["matched_pattern"] = None
        payload["matched_location"] = None
        payload["output_ref"] = None
        payload["verification_method"] = None
        payload["verification_rationale"] = None
        payload["lifecycle"] = {
            "declared": {"status": "confirmed", "evidence_refs": ["SRC-L0-1"], "limitation": None},
            "loaded": {"status": "unverified", "evidence_refs": [], "limitation": "No target-side load receipt is available"},
            "fired": {"status": "unverified", "evidence_refs": [], "limitation": "No target-side trigger log is available"},
            "returned": {"status": "unverified", "evidence_refs": [], "limitation": "No target-side output receipt is available"},
            "verified": {"status": "unverified", "evidence_refs": [], "limitation": "No returned output exists to compare"},
        }
        events.append(runtime_event("R-7", 7, "hook_receipt_recorded", "engine", payload))
        self.assertEqual([], validate_runtime_events(events))

    def test_not_triggered_requires_evidence_of_observed_non_match(self) -> None:
        events = valid_runtime_trace()
        payload = hook_payload()
        payload["lifecycle"]["fired"] = {
            "status": "not_triggered", "evidence_refs": [],
            "limitation": "No matching trigger in this input",
        }
        payload["lifecycle"]["returned"] = {
            "status": "not_applicable", "evidence_refs": [], "limitation": None,
        }
        payload["lifecycle"]["verified"] = {
            "status": "not_applicable", "evidence_refs": [], "limitation": None,
        }
        payload["observed_input_ref"] = None
        payload["matched_pattern"] = None
        payload["matched_location"] = None
        payload["output_ref"] = None
        payload["verification_method"] = None
        payload["verification_rationale"] = "No output exists to verify"
        events.append(runtime_event("R-7", 7, "hook_receipt_recorded", "engine", payload))
        self.assertTrue(any("no-match observation" in e for e in validate_runtime_events(events)))

    def test_malformed_knowledge_field_types_are_rejected_without_crashing(self) -> None:
        events = valid_runtime_trace()
        payload = knowledge_payload(
            source_type=[],
            retrieval_status=[],
            applicability={},
            engine_disposition=[],
            verification_status={},
            verification_timepoint=[],
            hook_receipt_id={"not": "an id"},
        )
        events.append(runtime_event("R-7", 7, "knowledge_receipt_recorded", "engine", payload))
        self.assertTrue(validate_runtime_events(events))

    def test_malformed_hook_lifecycle_types_are_rejected_without_crashing(self) -> None:
        events = valid_runtime_trace()
        payload = hook_payload()
        payload["lifecycle"]["declared"]["status"] = []
        payload["lifecycle"]["returned"] = ["not", "an object"]
        events.append(runtime_event("R-7", 7, "hook_receipt_recorded", "engine", payload))
        self.assertTrue(validate_runtime_events(events))

    def test_hook_receipt_event_cannot_be_emitted_by_knife_or_l1(self) -> None:
        events = receipt_events()
        events[6]["actor_module"] = "knife"
        self.assertTrue(any("must be emitted by engine" in e for e in validate_runtime_events(events)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
