from __future__ import annotations

import unittest

from knowledge_hook_receipts import validate_knowledge_hook_receipts


def hook_event(*, fired: str = "not_triggered", returned: str | None = None,
               verified: str = "not_applicable") -> dict:
    if returned is None:
        returned = "not_applicable" if fired == "not_triggered" else "confirmed"

    fired_evidence = ["target:no-match-observation"] if fired == "not_triggered" else ["target:matched-input"]
    lifecycle = {
        "declared": {
            "status": "confirmed",
            "evidence_refs": ["source:hook-definition"],
            "limitation": "",
        },
        "loaded": {
            "status": "confirmed",
            "evidence_refs": ["target:load-receipt"],
            "limitation": "",
        },
        "fired": {
            "status": fired,
            "evidence_refs": fired_evidence,
            "limitation": "Target input was observed; no matching trigger occurred."
            if fired == "not_triggered" else "",
        },
        "returned": {
            "status": returned,
            "evidence_refs": ["target:hook-output"] if returned == "confirmed" else [],
            "limitation": "No hook output exists because the trigger did not fire."
            if returned == "not_applicable" else "",
        },
        "verified": {
            "status": verified,
            "evidence_refs": ["independent:output-check"] if verified == "verified" else [],
            "limitation": "No returned output exists to verify."
            if verified == "not_applicable" else (
                "The stage was not independently observable." if verified == "unverified" else ""
            ),
        },
    }
    payload = {
        "hook_receipt_id": "hook-r-001",
        "hook_id": "sample-hook",
        "hook_version": "v1",
        "source_file": "03_L1_example.txt",
        "asset_locator": "§1.2",
        "trigger_type": "symptom-pattern",
        "triggering_fact_refs": [],
        "source_provenance": "target-platform evidence supplied for this test",
        "runtime_environment": "target chat runtime",
        "observed_input_ref": "target:input-001",
        "matched_pattern": "sample-pattern",
        "matched_location": "§1.2",
        "output_ref": "target:hook-output" if returned == "confirmed" else None,
        "verification_method": "Compare returned excerpt with the referenced source"
        if returned == "confirmed" and verified in {"verified", "not_verified"} else None,
        "verification_rationale": "Independent source comparison"
        if returned == "confirmed" and verified in {"verified", "not_verified"} else None,
        "lifecycle": lifecycle,
    }
    if fired == "confirmed":
        payload["triggering_fact_refs"] = ["fact:001"]
    return {
        "event_id": "event-001",
        "sequence": 1,
        "occurred_at": "2026-12-06T08:00:00-08:00",
        "actor_module": "engine",
        "event_type": "hook_receipt_recorded",
        "payload": payload,
    }


class HookNotTriggeredRegressionTests(unittest.TestCase):
    def test_not_triggered_requires_both_downstream_stages_not_applicable(self) -> None:
        self.assertEqual([], validate_knowledge_hook_receipts([hook_event()]))

    def test_not_triggered_rejects_unverified_as_verified_stage_status(self) -> None:
        errors = validate_knowledge_hook_receipts([
            hook_event(verified="unverified")
        ])
        self.assertTrue(
            any("not-triggered hook must mark verified not_applicable" in error
                for error in errors),
            errors,
        )

    def test_not_triggered_rejects_a_claimed_verified_result(self) -> None:
        errors = validate_knowledge_hook_receipts([
            hook_event(verified="verified")
        ])
        self.assertTrue(
            any("not-triggered hook must mark verified not_applicable" in error
                for error in errors),
            errors,
        )

    def test_normal_fired_returned_verified_lifecycle_remains_valid(self) -> None:
        self.assertEqual(
            [],
            validate_knowledge_hook_receipts([
                hook_event(fired="confirmed", returned="confirmed", verified="verified")
            ]),
        )


if __name__ == "__main__":
    unittest.main()
