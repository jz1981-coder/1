# Phase 54 — Engine Physical Causal Graph Compiler
Date: 2026-12-23
Final code/test HEAD: `f010f2aa9473df312803ccb45c655474441e0edf`

## Objective

Move beyond validating a prewritten mechanism description by compiling a structured causal graph proposal into Engine-owned physical models and machine-evaluable predictions. The compiler must reject unsupported or internally inconsistent causal paths rather than inventing missing physics.

## Implemented

### 1. Signed directed causal graph compiler

Added `engine_runtime/causal_model_compiler.py`.

Input is an Engine-owned physical causal hypothesis proposal containing:
- initiating condition, variable and perturbation direction;
- causal graph nodes and directed edges;
- positive/negative edge polarity;
- Engine fact IDs grounding every edge;
- a target physical variable and exact observation selector;
- machine-evaluable outcome predicates and interpretations;
- explicit necessary conditions.

The compiler:
- requires every edge to cite facts whose Engine epistemic status is `observed` or `inferred`;
- requires one and only one directed path from the initiating variable to the prediction target;
- rejects zero-length paths, missing paths and ambiguous parallel paths;
- propagates increase/decrease direction through positive/negative causal edges;
- rejects a model-proposed direction that disagrees with signed path propagation;
- validates the prediction against the existing executable predicate schema;
- compiles the graph into `mechanism_physical_models`, `mechanism_predictions` and explicit falsification policies;
- preserves causal path edge IDs and grounding fact IDs for traceability.

It does not create thresholds, invent causal edges, or upgrade unknown facts into evidence.

### 2. Engine bootstrap integration

Updated `EngineAuthorityStore.install_initial_state`.

When an Engine bootstrap packet contains `physical_causal_hypotheses`, the Engine:
1. compiles the hypotheses before persistence;
2. rejects bootstrap if compilation is blocked;
3. rejects conflicts between caller-supplied compiled predictions/policies and compiler output;
4. persists the compiled Engine-owned models/predictions/policies and compiler provenance;
5. does not persist the raw proposal payload as an alternate mutable source.

Legacy packets without causal proposals retain the existing bootstrap path.

### 3. Tests

Added:
- `engine_runtime/test_causal_model_compiler.py` — 9 tests for grounded paths, signed propagation, incorrect direction, unknown fact rejection, ambiguous paths, zero-length paths, executable predicates, source immutability and authority.
- `engine_runtime/test_engine_causal_compilation_integration.py` — 2 tests for real SQLite Engine bootstrap compilation/persistence and fail-closed behavior.

Coverage also confirms the compiled packet passes the existing physical-model traceability validator.

## CI

Final code/test HEAD: `f010f2aa9473df312803ccb45c655474441e0edf`

- Push run `51367875447`: 503 Experience Compiler + 87 Engine Runtime tests; success.
- PR run `51367887115`: 503 Experience Compiler + 87 Engine Runtime tests; success.
- **590/590 tests passed in each complete run.**

Earlier CI runs exposed two test issues, both corrected before the final complete runs:
- a zero-length source-to-target path was initially accepted; the compiler now rejects it;
- the integration test expected the raw proposal payload not to persist; Engine bootstrap now persists only the compiled model plus provenance.

## Limits — not a root-cause capability claim

- The causal hypothesis itself is still proposed upstream; this repository does not yet invoke a target LLM to generate hypotheses from raw symptoms/equipment context.
- Positive/negative edge polarity is supplied in the proposal. The compiler verifies path consistency, not the scientific truth of the asserted physical law.
- Fact references ground the graph structurally, but do not independently prove that each fact supports the causal relation asserted by the edge.
- Numeric thresholds are supplied by the proposal and schema-checked; they are not calibrated from manufacturer data or field baselines.
- No candidate ranking/probability model, multi-hypothesis convergence, case-library blind replay, target-model test, field trial, or root-cause hit-rate improvement is demonstrated.

Next required work is to connect a real target-model reasoning call to this proposal contract, feed it only Engine facts/equipment context, and evaluate generated causal graphs against blind case-library replays. The current phase supplies the compiler and Engine persistence boundary, not the missing model-generation capability itself.

## Repository safety

PR #4 remains Draft/Open/unmerged. `main` remains unchanged at `e72a903e8d5ddf4d4991938558b95ef297fc6ae2`.
