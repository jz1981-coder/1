# Phase 52 — Engine-owned Multi-round Mechanism Evidence State Machine
Date: 2026-12-23
Final code/test HEAD: `e9bb5197722d17624084bab1e245ab6083f70450`

## Result

Implemented and integrated a conservative, cumulative mechanism-evidence transition into the concrete SQLite Engine transaction. The Engine now changes mechanism assessments across evidence rounds instead of resetting candidate compatibility to a placeholder after every consumed event.

This is a domain-state transition prototype, not a validated root-cause solver.

## Implemented

### 1. New mechanism state machine

Added `engine_runtime/mechanism_state_machine.py`.

- Aggregates prediction-level outcomes by Engine mechanism identity across multiple committed ledger events.
- Counts `supports`, `contradicts`, and `unresolved` separately for every prediction.
- Retains ledger event IDs/sequences and observation IDs as evidence references.
- Treats invalid/unverified measurements and all unresolved evaluator outcomes as unresolved; they cannot support or falsify a mechanism.
- Detects conflicting evidence and does not silently choose one side.
- Rejects duplicate event application, unknown prediction IDs, and mechanism/prediction identity mismatches.
- Does not mutate the input packet.

### 2. Explicit falsification policy

A mechanism can be marked `falsified_under_engine_policy` only if the Engine state packet explicitly declares:
- rule: `all_required_predictions_contradicted`;
- a non-empty set of required prediction IDs belonging to that mechanism;
- valid contradiction evidence for every required prediction;
- no supporting evidence for any required prediction.

A single contradiction cannot eliminate a mechanism that has multiple required predictions. If support and contradiction coexist, the status is `conflicting_evidence`. If no explicit policy exists, the mechanism cannot be falsified by this state machine.

### 3. Candidate assessment boundary

Candidate-to-mechanism mapping must be explicit in the Engine candidate row via `mechanism_ids`.

- A candidate is marked `incompatible_under_engine_policy` only when all mapped mechanisms are falsified under their explicit Engine policies.
- Candidates with missing or incomplete mechanism mappings remain unassessed.
- Supporting evidence is recorded as `has_evidence_consistent_mechanism`, not as proof of root cause.
- `root_cause_status` remains `not_established`; this phase does not declare a root cause.

### 4. Atomic transaction integration

Updated `engine_runtime/engine_authority_store.py` so the mechanism transition runs after Engine prediction evaluation and before the same SQLite transaction commits the new state packet, consumed-event record and state-event row. A failed transition rolls back the whole transaction.

## Tests

Added eight focused mechanism-state-machine tests and one end-to-end transaction test.

Coverage includes:
- two-round falsification of a mechanism requiring two distinct necessary predictions;
- one contradiction not being enough;
- supporting evidence preventing falsification;
- invalid measurements remaining unresolved;
- no falsification without an explicit policy;
- duplicate event protection;
- prediction/mechanism identity checks;
- immutable input behavior;
- persistence of the policy-based mechanism transition through the real Engine authority transaction.

## CI

Final code/test HEAD: `e9bb5197722d17624084bab1e245ab6083f70450`

- Push run `51365516485`: 503 Experience Compiler + 68 Engine Runtime tests; success.
- PR run `51365537393`: 503 Experience Compiler + 68 Engine Runtime tests; success.
- **571/571 tests passed in each complete run.**

Two earlier CI attempts exposed stale assertions in the existing Engine authority test (candidate compatibility and root-cause state labels). Both assertions were corrected to the new explicit state semantics, then the complete push and PR suites passed.

## Limitations — not accepted as diagnostic accuracy

- This phase aggregates Engine-authored prediction results; it does not generate physical mechanisms or machine-testable predictions from raw symptoms.
- Falsification policies and candidate-to-mechanism mappings must already be supplied by the Engine. The system must not invent them.
- The current status model does not calculate calibrated probabilities, rank remaining mechanisms, model dependency/cascade relations, or establish causal closure.
- A candidate being inconsistent with configured necessary conditions is not equivalent to identifying the true root cause.
- No case-library blind replay, target-model test, multi-session reproducibility test, field deployment, or root-cause hit-rate improvement was demonstrated.

## Repository safety

PR #4 remains Draft/Open/unmerged, base `refactor/four-module-architecture`. `main` remains at `e72a903e8d5ddf4d4991938558b95ef297fc6ae2`.
