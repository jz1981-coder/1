# Phase40 — Durable Knife execution ledger and verified Engine hand-off
Date: 2026-12-22

## Objective
Replace the previous in-memory result dictionary hand-off with a durable append-only local ledger, and require the Engine hand-off builder to verify that the referenced event actually exists and matches the supplied result record.

## Implementation
- Added `experience_compiler/knife_ledger_store.py`.
  - SQLite-backed durable storage with an explicit database path (no implicit in-memory fallback).
  - Each event stores the complete immutable KnifeExecutionFactRecord, including raw observation payloads.
  - Unique event ID and unique (case_id, run_id, action_result_id) constraint prevent duplicate result ingestion.
  - Append-only UPDATE/DELETE triggers.
  - SHA-256 hash chain over canonical payload JSON, event ID, and prior event hash.
  - Read-back, event-to-record equality verification, and full-chain integrity verification.
  - WAL mode and synchronous=FULL for local durability settings.
- Added `record_and_persist_action_result` to `knife_result_protocol.py`: validates the execution result first, then appends it to the explicitly supplied ledger store. Rejected or non-executed actions are not written.
- Updated `engine_ingestion_contract.py`: a real `KnifeLedgerStore` is now required. The hand-off builder checks event existence, exact payload equality, and the complete ledger hash chain before creating the reference-only request. The request includes event hash and sequence but still excludes raw observation values.
- Added ledger persistence, reopen/read-back, duplicate, append-only, missing event, payload mismatch, chain verification, and result-protocol integration tests.

## Verification
- First CI attempt exposed a test defect (the immutability test updated a nonexistent SQL column); corrected the test to attempt changing the stored event hash.
- The corrected code/test state at commit `878c5f69324244e25910836315e6b28d83403ec7` passed PR workflow run **51089020399**.
- Final follow-up change at `cbc0d13ef7b981527c3d950aeac2e903c5f9c604` converts duplicate SQLite append failures into a structured rejection. Push workflow run **51089059409** passed; **473 tests passed**. The corresponding PR workflow run was still queued at the time of final inspection.

## Boundaries and remaining work
- This is a durable local SQLite ledger component and an integrated result-recording API. It is not yet deployed or wired to a running field-service UI/host process; production must supply a stable writable database path, backup/retention policy, access controls, and operational recovery.
- SQLite triggers and an unkeyed hash chain detect accidental or unauthorized edits only while the database schema/chain remain intact; they are not a cryptographic signature or protection against an administrator who can rewrite the database and recompute the chain.
- The Engine event consumer, Engine-side authoritative receipt store, evidence adjudication, state-event persistence, and newer state-packet producer remain absent from this repository. The hand-off is now locally gated against a real Knife ledger, but there is still no live Engine consumer to receive and process it.
- No root-cause hit-rate or diagnostic-accuracy claim is made. These tests validate storage and interface integrity, not Knife's diagnostic reasoning quality.
