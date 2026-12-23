# Phase 48 — Explicit Prediction-to-Observation Evaluation Prototype
Date: 2026-12-23
Branch: `redesign/knife-diagnostic-strategy-v2`
Code/test HEAD: `33e9dea873cd6907cfa7d788c5e7114683fde8ca`

## Result

**Prototype delivered; production Engine integration remains blocked.**

Phase 47 established that the repository has no production Engine domain adjudicator. Phase 48 implements a narrowly scoped, explicitly non-production evaluator for the existing gap between raw Knife ledger observations and Engine-authored test predictions.

It does not claim to be the missing full Engine, does not update candidates, and does not declare root causes.

## The concrete gap addressed

Existing Engine action synthesis stores branch labels and free-text interpretations, while Knife records raw values and an execution-time prediction matrix. There was no deterministic contract in the runtime to establish which branch a measured value satisfies. Therefore, the presence of a valid reading could not safely become support or contradiction for a particular prediction.

## Implementation

Added `engine_runtime/prediction_adjudicator.py` and tests in `engine_runtime/test_prediction_adjudicator.py`.

The prototype requires Engine-authored prediction records to specify:

- stable prediction and mechanism identities;
- an exact observation selector: kind, source, unit, and window ID;
- at least two uniquely named outcome branches;
- an explicit value predicate for each branch (`eq`, `ne`, `gt`, `gte`, `lt`, `lte`, or inclusive `between`);
- one tri-state interpretation per branch: `supports`, `contradicts`, or `unresolved`.

Evaluation rules:

1. Exactly one observation must match the selector. Missing or ambiguous matches remain unresolved.
2. Execution must be fully completed, the fault window preserved, no execution quality flags present, and measurement status valid.
3. Numeric observations additionally require valid calibration metadata, unit, instrument identity, and range.
4. Exactly one Engine-authored predicate must match. Zero matches or overlapping predicates remain unresolved; the evaluator never guesses.
5. Measurement validity and prediction result are returned separately. A technically valid reading can still be causally unresolved.
6. Results remain prediction-level. Candidate compatibility and root-cause status are explicitly `not_assessed`; no Engine state is mutated.

The evaluator accepts the verified ledger event shape produced by `KnifeLedgerStore.get_verified_event`. It does not itself authenticate an event hash; its caller must use the authoritative verified-read boundary. The existing atomic Engine consumer still needs a real production Engine authority implementation before this evaluator can be wired into the same Engine transaction.

## Tests and CI

The first CI attempt exposed one fixture error: the test attempted to append an empty-observation record, which the Knife ledger correctly rejects. The fixture was corrected to use a valid ledger record whose observation does not match the Engine selector.

Final CI on code/test HEAD `33e9dea873cd6907cfa7d788c5e7114683fde8ca`:

- Push run `51285239023`: success.
- PR run `51285246045`: success.
- Experience Compiler: **493 tests passed**.
- Engine Runtime: **44 tests passed**.
- Total: **537 tests passed**.

The added evaluator tests cover exact support/contradiction branches, valid-but-unresolved readings, invalid measurement quality, incomplete execution, missing/ambiguous observations, unit/window mismatch, overlapping and non-exhaustive predicates, malformed interpretations, invalid thresholds, duplicate prediction identities, immutability, and no candidate/root-cause promotion.

## Limitations — not accepted as production Engine

- This is a prototype evaluation function, not a production Engine-owned transaction or persisted adjudication authority.
- Current Engine prediction producers do not yet emit this complete machine-evaluable schema. Existing free-text prediction descriptions cannot be safely converted into numeric thresholds automatically.
- No production Engine candidate/mechanism state model, fact registry transition, CAS persistence, state-event writer, or state-packet producer was implemented.
- The evaluator does not aggregate multiple predictions into candidate compatibility and does not prove an initiating root cause.
- No blind case replay, root-cause hit-rate improvement, or field diagnostic performance improvement is claimed.
- No live Engine endpoint currently invokes this evaluator atomically with evidence persistence.

## Next required boundary

Implement or integrate the actual Engine-owned prediction authoring and persistence model, then invoke this evaluator inside the single atomic Engine event-consumption transaction. That transaction must independently verify the persisted prediction revision and receipt, adjudicate measurement validity and prediction result, persist fact references and evidence decisions, update candidate compatibility under L0, and emit the next Engine state packet with CAS and idempotency.

## Repository safety

PR #4 remains Draft/Open/unmerged. Base remains `refactor/four-module-architecture`. `main` was not modified.
