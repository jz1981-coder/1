# Phase 49 — Engine Prediction Compiler / Ledger Evaluator Integration
Date: 2026-12-23
Code/test HEAD: `e76d0779505aa8d869f998f81469a485890123b3`

## Result

**Passed as a compiler-to-evaluator integration prototype. Production Engine acceptance remains blocked.**

Phase 48 introduced a read-only evaluator for Engine-authored machine-testable predictions. Phase 49 connects the existing Engine diagnostic-test action compiler to that evaluator's input schema, then tests the full path against a verified Knife ledger event.

## Implementation

Updated `experience_compiler/synthesize_engine_actions.py`:

- Existing Engine test specifications may now optionally include both `observation_selector` and `outcome_predicates`.
- Selector identity is explicit: `kind`, `source`, `unit`, `window_id`.
- Every outcome label must have exactly one explicit predicate. Supported operators: `eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `between`.
- Numeric thresholds and between bounds must be finite; malformed/incomplete schemas fail closed.
- Every mechanism participating in a shared test must provide the same selector and predicate set. Mixed adjudicable/non-adjudicable definitions or conflicting definitions are rejected.
- The compiler emits `adjudication_predictions` with the exact shape consumed by `evaluate_engine_predictions`.
- Existing interpretation vocabulary `conflicts` is normalized to the evaluator's canonical `contradicts`; `supports`, `contradicts`, and `unresolved` are retained.
- Legacy/free-text-only specifications remain compilable as action proposals, but emit no adjudication predictions. They are not silently promoted into machine-verifiable predictions.
- Caller-owned Engine prediction inputs are deep-copied before internal validation annotations; synthesis does not mutate the caller's objects.

Updated tests:
- `experience_compiler/test_synthesize_engine_actions.py`
- `engine_runtime/test_prediction_adjudicator.py`

The cross-component test now performs:
1. Engine prediction/test-spec input;
2. action compiler emits adjudication-ready prediction objects;
3. a real KnifeLedgerStore execution record is appended;
4. the event is read through `get_verified_event`;
5. the evaluator returns prediction-level results from the compiled Engine predictions.

## CI

Latest code/test HEAD: `e76d0779505aa8d869f998f81469a485890123b3`

- Push run `51285751745`: unit-tests completed; log confirms 497 Experience Compiler tests and 45 Engine Runtime tests.
- PR run `51285759770`: success; log confirms 497 Experience Compiler tests and 45 Engine Runtime tests.
- Total per complete run: **542 tests passed**.

## Scope and limitations

- This integration proves only the compiler output can be consumed by the prototype evaluator against a verified ledger event.
- It does not prove the Engine currently authors meaningful physical thresholds. Thresholds must be grounded in the actual physical model, operating conditions, tolerances, and safe test boundary; this compiler only validates structure.
- The action pool/runtime does not yet persist and bind the adjudication prediction revision to a real Engine-issued receipt consumed atomically by a production Engine.
- No production Engine authority, candidate compatibility state transition, fact registry acceptance, CAS-backed state packet writer, or multi-round root-cause proof was added.
- No blind case replay, root-cause hit-rate improvement, or field diagnostic performance improvement is claimed.

## Next required boundary

Bind the Engine-authored adjudication prediction revision to the Engine-owned action-plan receipt and candidate/state snapshot; on execution, verify that exact revision and receipt inside the production Engine atomic consumer. Then use the evaluator's prediction-level decisions as inputs to a separately specified Engine candidate-compatibility transition. Do not allow Knife to own or apply that transition.

## Repository safety

PR #4 remains Draft/Open/unmerged. Base remains `refactor/four-module-architecture`. `main` remains unchanged.
