# Phase 37 — Engine ingestion hand-off contract v0.1

Date: 2026-12-22  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Status: experimental boundary contract; not production integration.

## Correction to Phase 36
The repository already contains `experience_compiler/knife_result_protocol.py`. It validates and records executed observations, preserves execution-time candidate/mechanism/prediction identity, and accepts a newer Engine-owned packet only when it is linked to the action result. Therefore, the statement that no result protocol exists was incorrect.

The actual gap is narrower: the result protocol's record carries raw observations inline, while `重构施工/引擎状态包与事件接口_v0.1.md` states that the Knife ledger is the sole authoritative source for raw execution readings and the Engine state package must reference `ledger_event_id`/reading references rather than create a second editable copy. The repository does not yet expose a production Engine consumer/persistence endpoint for that ledger event.

## Delivered
Added `experience_compiler/engine_ingestion_contract.py` and focused tests.

The adapter:
- requires Engine ownership and exact case/run/state version/state sequence alignment;
- requires candidate snapshot alignment and execution-time mechanism/prediction identity references;
- requires a completed/partial execution record, an explicit ledger event ID and an action-plan receipt ID;
- emits a reference-only `EngineKnifeExecutionIngestionRequest`;
- explicitly excludes raw observation payloads from the request, carrying observation IDs and the authoritative ledger event reference only;
- preserves Engine-only evidence adjudication and asks the receiving Engine to return a new state packet with facts reference, evidence applicability assessment, mechanism/candidate reassessment, and appended state events;
- does not mutate the Engine packet, result record, or ledger.

## Tests
10 focused contract tests added for reference-only payloads, ownership, case/run isolation, stale state, candidate snapshot mismatch, missing references, unexecuted records, authority boundary, input immutability, and required consumer-side verification.

CI is the execution authority for these tests. Until the workflow reports success, do not claim the tests passed.

## Explicit non-deliverables / remaining blockers
- No Engine persistence or event-consumer endpoint was found in this branch.
- No authoritative Knife ledger storage implementation was connected to this adapter.
- The adapter cannot verify that a supplied ledger event or plan receipt exists; the production consumer must resolve both IDs against their authoritative stores.
- No real Engine evidence adjudication, candidate update, mechanism reassessment, or target-model multi-round run was performed.
- No root-cause hit-rate improvement is claimed.

## Next required integration
Implement the consumer inside the actual Engine state owner (not inside Knife): resolve the ledger event and action-plan receipt, validate execution-time identity and measurement applicability, append a facts reference and state event, recompute mechanism/candidate state under L0, persist a new versioned snapshot, and return it with `triggering_action_result_id`, `processed_action_result_ids`, and `supersedes_state_version`.
