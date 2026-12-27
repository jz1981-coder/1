# Phase 38 — Action-plan receipt identity continuity

Date: 2026-12-22  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Status: implementation and CI validation; no production Engine consumer.

## Defect found
The Phase37 hand-off request accepted an `action_plan_receipt_id` argument independently of the execution record. That allowed a caller to pair an execution result with a different plan receipt unless the receiving Engine independently caught the mismatch. The result record also did not preserve the plan receipt identity from the assembled plan.

## Changes
- `knife_result_protocol.record_action_result` now copies `action_plan_receipt_id` from the frozen action-pool plan into the immutable `KnifeExecutionFactRecord`.
- The ingestion request builder requires the supplied receipt ID to exactly match the receipt ID frozen into that result record, and emits the record-bound value.
- Action-pool test fixtures now carry a plan receipt ID.
- Tests assert receipt identity survives result capture and reject a mismatched receipt at the Engine hand-off boundary.

## Validation scope
CI is required to establish repository test status. These tests validate reference continuity across the Knife result-record and hand-off contract. They do not establish that the receipt exists in a persistent authoritative Engine store.

## Remaining production blockers
- No persistent Knife ledger implementation or immutable event lookup API is connected.
- No Engine-side consumer resolves `ledger_event_id` and `action_plan_receipt_id` against authoritative stores.
- No Engine fact/event append, evidence applicability review, mechanism reassessment, candidate recomputation, or versioned state persistence is implemented by this phase.
- No real multi-round case replay or root-cause accuracy gain is claimed.

## Next integration requirement
The Engine owner must atomically resolve both references, verify case/run/action/identity/version bindings, append a `reading_injected` event referencing `ledger_event_id/reading_ref`, perform L0 evidence-effectiveness review, and return a rebuilt Engine-owned state packet. The Knife adapter must remain reference-only.
