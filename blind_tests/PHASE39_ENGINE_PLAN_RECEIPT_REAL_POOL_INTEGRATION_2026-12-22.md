# Phase39 — Engine-issued action-plan receipt continuity and real-pool integration
Date: 2026-12-22

## Finding
Phase38 copied `plan.action_plan_receipt_id` into the execution fact record, but the production Knife pool assembler did not create or bind that field. The Phase38 tests supplied `PLAN-1` directly in a hand-built pool fixture. Therefore those tests proved field continuity only, not end-to-end provenance from an Engine-owned state packet.

## Changes
- `knife_runtime_entry.assemble_action_pool` now reads `action_plan_receipts` from the Engine-owned packet. It binds a receipt only when exactly one Engine-owned receipt matches case, run, state version, state sequence, and candidate-view snapshot. Knife does not mint receipt IDs. Ambiguous receipts and malformed/non-Engine receipts fail closed.
- `knife_result_protocol.record_action_result` now refuses execution recording unless the frozen plan receipt is non-empty and exactly verifiable against the same Engine packet and state identity.
- `engine_ingestion_contract.build_engine_ingestion_request` now verifies that the supplied receipt exists exactly once in the Engine packet and matches the current case/run/state/candidate snapshot, rather than merely checking that the receipt list is a list.
- Tests now exercise receipt binding through the actual `assemble_action_pool` function and cover ambiguous, absent, stale, and mismatched receipts.

## Verification
- GitHub Actions EC structural validator: run 51087788973 — success.
- Unit tests: 461 passed.
- PR #4 remains Draft/Open and unmerged; base remains `refactor/four-module-architecture`; head remains `redesign/knife-diagnostic-strategy-v2`.

## Remaining production blockers
- The repository still has no authoritative Engine-side producer/persistence implementation for `action_plan_receipts`; the new code consumes and verifies a receipt only if the Engine packet supplies it. This phase defines and enforces the expected receipt shape, but does not fabricate Engine authority.
- The repository tree contains no persistent Knife ledger store or Engine event consumer. `record_action_result` returns a Python result object; it does not durably append a ledger event. The ingestion contract remains an envelope, not a live Engine integration.
- Consequently, the actual field execution → durable ledger event → Engine consumer → newer Engine state packet path is not yet end-to-end operational.
- No root-cause hit-rate or diagnostic accuracy claim is made. Passing unit tests validates these interface guards only.
