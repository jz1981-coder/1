# Phase 46 — Verify Engine evidence registration against the authoritative Knife ledger (2026-12-23)

## Finding from Phase 45 audit

Phase 45 verified the inbox envelope's own digest and indexed identity, but its registry accepted a caller-provided hash that was only compared with the hash copied into that inbox. It did not independently read the authoritative Knife ledger. A corrupted or fabricated inbox could therefore present internally consistent but ungrounded evidence references. This was a real provenance gap.

## Implemented

Updated `engine_runtime/evidence_registry.py`:
- `register_from_inbox` now requires an authoritative ledger object exposing `get_verified_event`;
- reads the event using expected event hash and sequence, invoking the ledger's one-snapshot full-chain verification;
- verifies event identity (event ID/hash/sequence/action result/case/run);
- compares inbox case/run, prior Engine state version/sequence, action-plan receipt, action ID, candidate snapshot, mechanism refs, prediction refs, execution status, quality flags and observation IDs against the authoritative ledger payload;
- rejects missing ledger source, wrong event, chain corruption, stale identity, or altered references;
- still stores references only; raw readings are not copied to the Engine registry.

Updated tests:
- `engine_runtime/test_evidence_registry.py` now creates a real KnifeLedgerStore event for each test rather than trusting a fabricated event hash;
- added explicit tampered-inbox-reference and tampered-ledger-chain rejection tests;
- `experience_compiler/test_engine_inbox_integration.py` now exercises the full real-ledger → verified hand-off → durable Engine inbox → Engine pending registry chain and retry idempotency.

## Verification status

The repository workflow automatically discovers the new Engine runtime tests and the updated Experience Compiler integration tests. The first CI attempts exposed a test import-path defect (the runtime test could not import the ledger module); the test path was corrected to include `experience_compiler/`, and the complete rerun passed. Push run `51283397597` and PR run `51283407667` both succeeded. The logs report 493 Experience Compiler tests and 25 Engine runtime tests (518 total).

## Boundary / not delivered

This phase strengthens provenance, not adjudication. There is still no production Engine authority port, authenticated adjudicator, candidate updater, or Engine state-packet producer. Registry records remain `pending_review`; no fact is promoted to `accepted`/ `observed`, no candidate is eliminated, and no root-cause accuracy claim is made.

PR #4 remains Draft/Open and unmerged. `main` remains unchanged.
