# Phase102 — Engine-generated state publication boundary

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

## Implemented

- Added `engine_runtime/engine_state_publication.py` with a fail-closed generation/publication entry point.
- The publication boundary requires an Engine-owned packet containing the case/run/state identity, a candidate snapshot, candidate rows, mechanism registration snapshots, experiences/actions, equipment context and Engine facts.
- Candidate row count, confidence sum, candidate IDs and member registration identities are checked before spending a model call.
- The hypothesis-generation request now carries the allowlisted Engine mechanism identity tuples. The model is instructed to select only those identities; invented or stale registration/revision identities are rejected before persistence.
- Generated causal graphs are compiled through the existing Engine compiler, then checked by `validate_engine_physical_models`.
- Only after all checks does the publisher install the state through `EngineAuthorityStore`, read it back, and validate the persisted physical model again.
- Insufficient evidence, unknown causal fact references, identity mismatch, incomplete candidate state and caller-preinjected outputs do not create an authority state.

## Critical integration finding

This is **Engine state persistence**, not proof of Knife runtime readiness.

The generated causal compiler prediction schema currently contains `causal_link`, `observation_selector` and `outcomes`. The Knife assembler independently requires a prediction-axis contract including `prediction_axis_id`, `mechanism_preconditions`, `physical_variable`, `trigger_window`, `work_state`, survival/death predictions and structured observables. The generated compiler output does not yet supply that complete Knife contract.

The publisher therefore returns `knife_runtime_status=not_verified_prediction_schema_and_action_rebuild_required`. It does not claim a complete Engine-to-Knife handoff. The next engineering task is a provenance-preserving projection/rebuild contract that maps Engine-compiled causal predictions into Knife's falsifiable prediction/action schema without inventing work states, safe measurement sources, target boundaries, ranges, uncertainty, or field feasibility.

## Test and CI status

- Added publication tests for successful identity-bound persistence, invented registration identity rejection, incomplete Engine packet rejection, unknown-fact rejection, insufficient-evidence abstention and caller-preinjected output rejection.
- Initial CI run detected five failures in the Phase101 Knife invocation tests. Root cause: the old fixture included `strategy_reasoning` inside the Engine-owned packet, but Phase101 correctly rejects pre-injected model output; several other tests also used empty mechanism/prediction lists or stale candidate snapshot IDs that no longer satisfy strict preflight.
- Updated those tests to use Engine-only packets (removing model-generated `strategy_reasoning`) and valid candidate snapshots. A fresh full-suite result is still pending; do not treat the earlier failing run as a pass.
- No live target-model call, no Yuanbao call, and no root-cause accuracy claim.

## Repository safety

- PR #4 remains Draft/Open and unmerged.
- `main` remains unchanged.
- No Yuanbao upload package was produced.
