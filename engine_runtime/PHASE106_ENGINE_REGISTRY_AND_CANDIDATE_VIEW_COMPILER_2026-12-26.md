# Phase106 — Engine mechanism registry and candidate-view compiler

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

## Scope

This phase implements the first durable Engine-side authority path for mechanism identities and the first strict compiler for Engine-reviewed candidate-view rows. It closes part of the Phase105 gap without inventing candidate mechanisms, field facts, scores, or thresholds.

## 1. Engine mechanism identity lifecycle

Added `engine_runtime/mechanism_registry.py` and lifecycle tests.

The registry:
- issues `mechanism_id`, `registration_id` and `revision_id` internally after an explicit Engine-owned, approved review decision;
- requires a physical proposition, necessary conditions, falsification axes and observed/inferred Engine fact references;
- rejects unknown or missing provenance;
- appends revisions without overwriting prior versions;
- prevents a physical proposition change from being disguised as a revision under the same mechanism identity;
- allows re-registration of the same mechanism only after all prior registrations for that case/run are terminal, and issues new registration/revision IDs;
- prevents terminal registrations from being revived;
- builds identity snapshots only when exactly one active registration exists for each requested mechanism;
- stores immutable lifecycle events and revision payload hashes.

The registry API is an Engine service component. The review fields are structural authorization checks, not cryptographic signatures; the registry must remain behind the Engine-only service boundary and must never be exposed as a model-callable or Knife write API.

## 2. Candidate-view compiler

Added `engine_runtime/candidate_view_compiler.py` and regression tests.

The compiler:
- accepts only Engine-reviewed candidate hypotheses and case-bound approved score decisions;
- binds every candidate member to the active registry-issued identity triple;
- requires every candidate row to cover all Engine-observed symptom facts declared for the case;
- enforces G8 provenance for newly created candidate rows: a replayable structure coordinate or a complete retrieval credential; a field-fact credential cannot create a new row;
- requires the score decision to identify the current case and separately state morphology-hook, mechanism-similarity and prior-strength rationale/source references;
- verifies each score source resolves to an observed/inferred Engine fact or the row's G8 source credential;
- enforces the L0 untested ceiling of 0.5, score range [0,1], unique score-decision IDs, no inherited score, fresh snapshot-local row IDs and descending absolute-score order;
- enforces the D1 distinction between single-mechanism and jointly-required AND rows, including complete symptom coverage, connected causal basis, member necessity and independent falsification-axis references;
- returns `candidate_capacity_conflict` for more than five main candidates without dropping or silently moving any row;
- calculates `candidate_count` and the single `sigma` value from the compiled rows.

## 3. Important boundary: c0 is not automatically calculated

L0 requires case-specific c0 allocation by morphology hook, mechanism similarity and prior strength, but the current L0 text does not provide a deterministic numeric mapping from those dimensions to a confidence value. This phase therefore does **not** invent a formula, restore retired W/chain-weight equations, or estimate a score. It requires a separate approved Engine score decision with explicit basis and compiles that decision into the candidate view.

Likewise, this compiler validates the candidate rows it receives; it does not yet execute the complete L0 G1-G8 candidate-discovery procedure (nine-position coverage, five-chain/four-segment traversal, forced enumerations, branch enumeration and every applicable signature hook). A structurally valid view is not proof that the candidate set is complete.

## 4. Registry → candidate compiler → authority publication → real Knife assembler

Updated `publish_registered_engine_state` so it:
- checks the packet's mechanism set against the complete active registry set for the case/run;
- rejects caller-supplied identity snapshots that differ from the registry;
- binds candidate-row membership to registry-issued identity triples;
- preserves D1 member metadata while replacing/validating identity fields;
- passes the resulting packet through the existing physical-model publication and persistence gates.

Extended the Engine Runtime integration test to exercise:
1. real SQLite mechanism registration and activation;
2. candidate-view compilation from reviewed case-bound hypotheses and score decisions;
3. registry identity binding;
4. target-model adapter fixture and physical prediction compilation;
5. EngineAuthorityStore persistence/readback;
6. real, unmocked Knife action-pool assembly.

The assembler returns `assembled` but its selection state remains `BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT`. This is an action-pool integration pass, not permission to select or execute a field action.

## 5. Verification

GitHub Actions passed on code commit `91ed038704c3dcfe7e7c51c97afaf988b7402527`:
- Experience Compiler / Knife: **631/631**
- Engine Runtime: **164/164**
- Total: **795/795**

Successful runs:
- `51964820960` — Experience Compiler / Knife and Engine Runtime.
- `51964825327` — unit-test workflow.
- `51964820934` — unit-test workflow.

## 6. Remaining blockers

- The seven Phase95 blind snapshots still do not contain the full Engine-owned fact, mechanism registration, physical model, candidate explanation, case-specific score decision and diagnostic-contract inputs needed to pass this pipeline.
- The actual Engine producer that discovers the complete candidate mechanism space and executes every applicable L0 G1-G8 generation rule is not yet implemented.
- No deterministic c0 scoring formula is specified in the current L0 text; the compiler therefore requires reviewed score decisions and does not calculate them.
- The live target model has not been called. The deterministic adapter in the integration test is a fixture.
- No seven-case replay, first-action efficiency result, root-cause hit rate or real-world diagnostic accuracy is claimed.
- Method execution and physical backtrace audits remain blocking gates for Knife selection.

## Repository safety

No Yuanbao consumer-app test was run. No upload ZIP was produced. PR #4 remains Draft/Open and unmerged; `main` remains unchanged.
