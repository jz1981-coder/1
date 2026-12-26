# Phase 50 — Engine Prediction Revision Binding Across Plan, Execution and Handoff
Date: 2026-12-23
Code/test HEAD: `002950aa894f9d78286c8ea766c21c55cf155508`

## Result

**Passed the repository's complete CI suites as a versioned provenance-binding contract. Not a production Engine implementation.**

Phase 49 connected Engine test-spec compilation to a prototype evaluator. Phase 50 closes a provenance gap: the Engine action-plan receipt previously bound case/run/state/candidate snapshot, but did not bind the complete prediction revision set. A plan could therefore remain superficially current while one prediction revision changed.

## Implemented

### 1. Canonical prediction identity digest
Added `experience_compiler/prediction_identity.py`.

- Canonical identity fields: `prediction_id`, `mechanism_id`, `registration_id`, `revision_id`.
- Duplicate prediction IDs and incomplete identities are rejected.
- Digest is SHA-256 over canonical JSON after sorting by prediction ID; input order does not affect the digest.
- Any prediction revision identity change changes the digest.

### 2. Runtime plan binding
Updated `experience_compiler/knife_runtime_entry.py`.

- Computes the digest over the complete Engine prediction set.
- An Engine receipt matching case/run/state/candidate snapshot must also carry the exact `prediction_identity_digest`.
- Missing/wrong digest on a matching receipt fails closed.
- The assembled plan freezes the digest. Knife does not mint or repair Engine receipts.

### 3. Execution and handoff continuity
Updated:
- `experience_compiler/knife_result_protocol.py`
- `experience_compiler/engine_ingestion_contract.py`
- `experience_compiler/engine_event_consumer.py`

The execution record carries the complete prediction-set digest, while its selected-action prediction refs remain the action-specific subset. The result recorder checks selected refs against the current Engine packet. Handoff verifies selected revisions against Engine's current prediction set and requires the Engine receipt, Engine packet, plan and execution record to agree on the complete-set digest. The consumer verifies the immutable ledger payload carries the same digest before delegating to the Engine atomic transaction.

### 4. Versioned inbox and evidence provenance
The strict Engine ingestion envelope is now contract version **0.2**. Updated:
- `engine_runtime/event_inbox_store.py`
- `engine_runtime/evidence_registry.py`

The inbox requires a well-formed prediction identity digest; the pending evidence registry compares it against the authoritative Knife ledger and preserves it in the immutable evidence reference. Existing raw observations remain ledger-only.

### 5. Regression coverage
Added canonical digest tests and regressions for:
- digest order invariance and revision sensitivity;
- duplicate/incomplete prediction identity rejection;
- runtime rejection of a receipt with the wrong digest;
- execution rejection when the receipt digest is stale;
- handoff rejection when the Engine receipt digest differs;
- consumer rejection before Engine transaction when ledger/request digest differs;
- strict inbox digest validation;
- evidence-registry linkage to the authoritative ledger.

## CI

Latest code/test HEAD: `002950aa894f9d78286c8ea766c21c55cf155508`

- Push run `51288073585`: success — 503 Experience Compiler tests + 46 Engine Runtime tests.
- PR run `51288086226`: success — same 549 tests.
- **549/549 tests passed in both complete runs.**

An earlier intermediate run exposed fixture and ordering errors; those were corrected, and both complete suites passed on the final code/test HEAD.

## Explicit limitations

- The repository still has no production Engine receipt issuer that persists and signs this digest. Tests supply Engine-owned receipt fixtures; they validate the contract, not a real Engine implementation.
- The `EngineAuthorityPort` production implementation/database is still absent. The atomic consumer remains an adapter contract, not a live transaction.
- The digest is a consistency fingerprint, not a signature or proof of Engine authorship. Production must verify the persisted receipt through authenticated Engine authority inside the same transaction that performs CAS and evidence adjudication.
- This phase does not update candidate compatibility, settle physical evidence, prove a root cause, or demonstrate improved diagnostic accuracy.
- No case-library blind replay or target-model run was performed.

## Next boundary

Implement the production Engine-owned receipt issuer and persisted receipt registry, then make the atomic consumer validate the receipt's complete prediction digest, exact action ID and candidate/state snapshot within one transaction. Only after that should Engine-owned evidence adjudication and candidate-compatibility transitions be implemented.

## Repository safety

PR #4 remains Draft/Open/unmerged. Base remains `refactor/four-module-architecture`. `main` is unchanged.
