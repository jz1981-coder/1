# Phase 51 — Persistent Engine Authority, Receipt Registry and Atomic Evidence Intake
Date: 2026-12-23
Code/test HEAD: `7ce5681eb3a046f6307e8bdf293481cf313662bc`

## Result

**Implemented a concrete SQLite-backed Engine authority core and passed both complete CI suites.** This replaces the previous test-double-only authority boundary with a callable persistent implementation. It is still a repository implementation awaiting deployment behind a private Engine service boundary.

## Implemented

### 1. Engine-owned persistent state
Added `engine_runtime/engine_authority_store.py`.

- Requires an explicit on-disk SQLite database path; no in-memory fallback.
- Persists the current Engine state packet with a canonical SHA-256 integrity fingerprint.
- Provides a one-time privileged bootstrap operation; it rejects imported action-plan receipts.
- Reads back persisted state and checks packet integrity.

### 2. Persisted Engine action-plan receipt issuer
The Engine authority issues receipts only from the current persisted state.

Each receipt binds:
- case/run;
- exact Engine state version and sequence;
- candidate-view snapshot ID;
- canonical digest of the complete prediction identity revision set.

Receipt rows are immutable, uniquely constrained for a given state/snapshot/prediction set, read-back checked against indexed identity columns, and returned in the Engine state packet. Repeated issuance for the same exact state returns the same persisted receipt.

Important scope: this is a state-bound authorization receipt for assembling a Knife plan from that Engine snapshot. It is not a cryptographic signature and does not claim to hash the final Knife-generated action list.

### 3. Concrete atomic Engine transaction
Implemented `consume_knife_execution_event_atomically` in the authority store.

Inside one `BEGIN IMMEDIATE` SQLite transaction it:
1. Rechecks the verified Knife event identity and payload references.
2. Checks event/action-result idempotency keys.
3. Reads and verifies the persisted current Engine state.
4. Performs compare-and-swap against both state version and sequence.
5. Verifies the persisted Engine receipt, receipt hash and exact state/prediction digest binding.
6. Evaluates the Engine-authored machine-testable predictions against the verified ledger event.
7. Persists the new Engine state packet, prediction-level evaluation, immutable consumed-event result and state-event row in the same commit.

Same-event/same-request replay returns the original committed result. Reuse of either idempotency key with a different event/request is rejected. A second distinct event cannot consume the same prior Engine state.

### 4. Evidence semantics remain conservative
The new state packet records prediction-level support/contradiction/unresolved results. It explicitly keeps:
- `candidate_compatibility = not_assessed`
- `root_cause_status = not_assessed`

The current transaction does not eliminate candidates, calculate new candidate probabilities, or declare a root cause. The evaluator still only evaluates Engine-authored explicit predicates; it does not invent physical models.

### 5. Shared prediction identity contract
The canonical prediction digest implementation now lives in `engine_runtime/prediction_identity.py`. The prior Experience Compiler module is a compatibility re-export. This removes the Engine Runtime's production import dependency on the compiler's directory being placed on `sys.path`.

### 6. Regression and integration tests
Added `engine_runtime/test_engine_authority_store.py`, covering:
- Engine bootstrap and persisted receipt issuance;
- complete ledger → ingestion contract → Engine transaction flow;
- prediction support evaluation and Engine state advancement;
- identical replay idempotency;
- caller-invented/unregistered receipt rejection by the authoritative registry;
- stale-state CAS rejection and prevention of two distinct events consuming one state;
- prediction digest mismatch rejection;
- invalid measurement remaining unresolved;
- receipt tampering detection;
- database reopen and integrity verification.

## CI

Final code/test HEAD: `7ce5681eb3a046f6307e8bdf293481cf313662bc`

- Push run `51289277831`: 503 Experience Compiler + 59 Engine Runtime tests, success.
- PR run `51289288294`: same 562 tests, success.
- **562/562 tests passed in both complete runs.**

Intermediate CI failures exposed an incorrect test expectation and a misplaced shared-module commit; both were corrected before the final passing runs. The final Engine Runtime import now resolves from the repository root without relying on Experience Compiler's import path.

## Limitations and deployment boundary

- The SQLite authority is implemented and exercised in CI, but is not yet hosted by a production Engine service. Its bootstrap and receipt-issuance methods must remain private to the Engine process; Knife or an untrusted client must not be able to call them.
- SHA-256 hashes provide consistency/tamper detection against ordinary changes, not authenticated authorship or protection against an administrator rewriting the database and recomputing hashes. Production needs authenticated service identity, access controls, backups, recovery and operational monitoring.
- The state transition currently persists prediction-level evidence evaluation but deliberately does not implement the Engine candidate-compatibility updater, multi-round causal state machine, or root-cause convergence logic.
- The prediction evaluator remains constrained to explicit Engine-authored predicates and valid measurement metadata. Free-text predictions cannot be adjudicated.
- No case-library blind replay, target-model test, field deployment, or root-cause hit-rate improvement was demonstrated.

## Next boundary

Implement the Engine-owned candidate/mechanism state transition: turn prediction-level evidence results into supports/contradicts/unresolved mechanism assessments, update candidate compatibility only under explicit Engine rules, preserve unresolved alternatives, and emit a new state packet. Then validate the transition on multi-round case-library replays without case-specific rules.

## Repository safety

PR #4 remains Draft/Open/unmerged, base `refactor/four-module-architecture`. `main` remains at `e72a903e8d5ddf4d4991938558b95ef297fc6ae2`.
