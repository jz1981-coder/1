# Phase41 — Engine event-consumer adapter and state-transition contract
Date: 2026-12-22

## Objective
Advance beyond the Phase40 reference-only hand-off by adding a consumer-side orchestration boundary that independently re-verifies Knife ledger provenance and delegates all authoritative state changes to an Engine-owned port.

## Implemented
- Added `experience_compiler/engine_event_consumer.py`.
- Consumer verifies:
  - request contract/status and Engine-only authority declarations;
  - ledger event existence, full hash-chain validity, event hash and sequence;
  - exact identity match for case, run, action result, action, plan receipt, candidate snapshot, and execution status;
  - Engine-side plan receipt verification through an explicit EngineAuthorityPort.
- Only after those checks does it delegate the event to `EngineAuthorityPort.apply_knife_execution_event`.
- It accepts the result only if the Engine returns an Engine-owned packet for the same case/run, with strictly advanced state version and sequence, linked to the exact action_result_id.
- Seven tests cover success delegation and fail-closed behavior for bad hash, unverified receipt, payload mismatch, absent Engine port, stale state, and wrong action-result linkage.

## Critical boundary
This repository still does **not** contain a production EngineAuthorityPort implementation. The test double is explicitly only a contract test double. Therefore Phase41 does not claim a live Engine consumer, Engine evidence adjudication, durable Engine state events, or a production state-packet producer. The adapter is ready for the real Engine owner to implement the port; until then, it correctly refuses to proceed without one.

The Engine port implementation must perform receipt verification and event application atomically, enforce idempotency by ledger_event_id/action_result_id, compare-and-swap the expected Engine state version/sequence, persist evidence/fact references and state events, and return the new authoritative packet. These are requirements, not capabilities delivered by this phase.

## Verification
CI status is pending until the current branch-head workflows complete. Do not treat a local or mock-port pass as proof of live Engine integration.

## Accuracy boundary
No root-cause hit-rate, diagnostic accuracy, or multi-round field-loop improvement is claimed. This phase validates the adapter contract only.
