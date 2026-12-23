# Phase 53 — Engine Physical Model Traceability Gate
Date: 2026-12-23
Code/test HEAD: `4165f08d107ca4ffc83576685c88373314885c19`

## Objective

Prevent Engine from treating an ungrounded or internally inconsistent mechanism prediction as a valid causal test. This phase adds a structural traceability gate from a physical failure model to each machine-evaluable prediction.

## Implemented

### 1. Physical model validator

Added `engine_runtime/physical_model_validator.py`.

For every Engine mechanism, it requires explicit:
- initiating condition;
- physical process;
- failure mode;
- affected physical variable;
- predicted direction;
- necessary conditions.

For every prediction, it requires:
- a mechanism identity that resolves to a physical model;
- an explicit causal link and physical step;
- the linked variable to match the mechanism's affected variable;
- expected direction to match the model's predicted direction;
- an explicit distinction between a necessary condition and a supporting observation;
- an exact measurable observation selector;
- at least two testable outcome branches.

Missing or inconsistent links return `blocked`; the validator does not fill gaps or invent physical facts.

### 2. Integrated into mechanism state transitions

Updated `engine_runtime/mechanism_state_machine.py`.

- Engine falsification policies can only be applied when the physical model structure validates.
- A mechanism with missing or incoherent physical-model links cannot be falsified, even if prediction results say `contradicts`.
- Candidate compatibility explicitly reports `not_assessed_physical_model_validation_blocked` when policies exist but the physical model fails validation.
- When no falsification policy exists, it retains `not_assessed_no_falsification_policy`.
- Root cause remains `not_established`.

### 3. Regression coverage

Added `engine_runtime/test_physical_model_validator.py` with seven tests:
- complete model-to-prediction trace validates;
- missing model blocks;
- mismatched physical variable blocks;
- mismatched predicted direction blocks;
- missing measurable selector blocks;
- missing necessary conditions blocks;
- prediction without a corresponding mechanism model blocks.

Extended mechanism-state tests to ensure a missing physical model blocks falsification. Updated the concrete Engine transaction fixture to include explicit causal-model links.

## CI

Final code/test HEAD: `4165f08d107ca4ffc83576685c88373314885c19`

- Push run `51367084928`: 503 Experience Compiler + 76 Engine Runtime tests; success.
- PR run `51367101872`: 503 Experience Compiler + 76 Engine Runtime tests; success.
- **579/579 tests passed in each complete run.**

Earlier CI attempts exposed incomplete test fixtures (predictions lacked physical-model links/outcome branches) and a state-label assertion that needed to distinguish a missing policy from blocked physical validation. Those fixtures/assertions were corrected before the final complete push and PR runs.

## Limits — what this phase does not prove

- This is a structural traceability gate, not an automatic physical reasoning or mechanism-generation engine.
- It does not establish that a supplied physical process is scientifically or mechanically true.
- It does not derive thresholds from equipment specifications or field baselines.
- It does not create causal models from raw symptoms, rank mechanisms, choose the next diagnostic action, or prove a root cause.
- No case-library blind replay, target-model evaluation, field test, or root-cause hit-rate improvement is claimed.

The next engineering task remains the hard one: build and test a model-generation process that derives candidate physical failure chains from observed symptoms and equipment context, then emits falsifiable predictions without case-specific hardcoding. The present phase only ensures that an authored chain is explicit and internally traceable before evidence is used to eliminate a mechanism.

## Repository safety

PR #4 remains Draft/Open/unmerged. `main` remains unchanged at `e72a903e8d5ddf4d4991938558b95ef297fc6ae2`.
