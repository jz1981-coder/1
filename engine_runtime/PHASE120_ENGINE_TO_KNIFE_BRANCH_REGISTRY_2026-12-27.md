# Phase120 — Engine adjudication to Knife branch-registry integration

Date: 2026-12-27  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Code/test head validated: `da660acd27a76cf004bc22e48f95e8fa96a21676`

## Objective

Complete the missing link between Engine's adjudication of a Knife execution and Phase119's hard gate for branch-contingent follow-up actions.

## Implementation

### 1. Engine now publishes a fact reference and action outcome branch

Updated `engine_runtime/mechanism_state_machine.py`.

After the authoritative Engine prediction evaluator processes a verified Knife ledger event, the state transition now builds two cumulative Engine-owned registries:

- `engine_fact_registry`: an observation fact reference with deterministic fact ID, observed status, case/run/action identity, ledger event identity, observation ID, prediction ID and Engine adjudicator provenance.
- `engine_action_outcome_registry`: an exact action/outcome row linked to that fact, including case/run/action ID, Engine-authored `matched_outcome_id`, prediction/mechanism IDs, support/contradict assessment, ledger event identity and Engine adjudicator provenance.

A fact reference is created only when the Engine evaluator reports `measurement_validity=valid` and the matched observation is present in the verified event payload. A branch-unlock row additionally requires one exact Engine-authored `matched_outcome_id` and a `supports` or `contradicts` result. Unmatched, ambiguous, invalid, poor-quality or unresolved results do not unlock a branch.

The fact ID is deterministic from the ledger event, observation and prediction identity. Replayed ledger events remain rejected by the existing Engine transaction/idempotency boundary.

### 2. Knife now verifies the complete fact binding

Updated `experience_compiler/select_next_action.py`.

For every declared `requires_observed_outcomes` prerequisite, the selector now requires:

- an Engine action outcome row for the exact prior action and outcome;
- an observed Engine fact with the referenced fact ID;
- fact and outcome case/run identity to agree;
- fact and outcome action identity to agree;
- case/run to match the current Engine state.

A row from another run/case, or an outcome linked to a fact from another case/run, cannot unlock the action. Duplicate completed observation protection remains active.

### 3. Regression coverage

Added Engine authority integration tests proving:
- the Engine emits the exact `low` branch for a valid 8 V observation;
- the Engine emits the exact `normal` contradiction branch for a valid 12 V observation;
- each branch row links to an observed fact and the originating action/case/run;
- an invalid measurement remains unresolved and creates neither an observed fact nor a branch-unlock row.

Extended Knife selector tests proving:
- the prior motor-current action unlocks the follow-up only for the matching observed branch;
- the opposite branch does not unlock it;
- cross-run outcomes and cross-case fact references do not unlock it;
- repeated observations remain blocked.

These motor-current examples are synthetic test fixtures. They validate the interface and gating semantics, not a real field diagnosis.

## CI

Validated code/test head: `da660acd27a76cf004bc22e48f95e8fa96a21676`.

- Experience Compiler / Knife: **636 passed**.
- Engine Runtime: **261 passed**.
- Combined deterministic regression: **897 passed**.
- EC structural validator: **897 passed**.
- Knife + Engine run `52115448780`: success.
- EC structural validator run `52115448742`: success.

Intermediate CI failures were caused by test-fixture defects introduced during integration (duplicate action-result IDs in tests and fixtures missing the originating action binding), plus a selector assertion that expected the older error wording. The fixtures and assertion were corrected; no production evidence or safety gate was relaxed. The final code/test head above passed both full suites and the structural validator.

## Acceptance boundary

This phase proves that the existing Engine adjudication transaction can publish exact observed fact/outcome references and that Knife will consume them as hard branch prerequisites. It does not prove that:
- target-model generated physical predictions are correct or sufficiently discriminating;
- the action's outcome IDs are always designed with the right diagnostic granularity;
- the selector chooses the highest-efficiency field action across real cases;
- the Phase94 case library has been blindly replayed end-to-end with multiple real rounds;
- field safety, real-world execution or root-cause hit rate has improved.

No Yuanbao test was run. No upload ZIP was refreshed. `main` was not changed and PR #4 remains draft/open/unmerged.
