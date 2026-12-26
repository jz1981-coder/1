# Phase103 — Engine-to-Knife projection and real assembler integration

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

## Delivered

- Added `engine_runtime/knife_prediction_projection.py`.
- The projection requires one Engine diagnostic contract per Engine mechanism and binds each contract to an existing compiled Engine prediction.
- Every required prediction field and every observable field must cite non-empty source fact IDs that resolve to facts marked `observed`.
- The projection verifies prediction/mechanism ownership, compiled causal target variable, trigger window, support/contradiction outcome IDs, observable axis binding, measurand, unit, operating window, measurement source, numeric range and uncertainty.
- Only Knife-supported collection modes are accepted.
- The projection preserves the original compiled Engine prediction fields (causal link, observation selector, outcome predicates and provenance); it adds the Knife axis/observable contract rather than replacing the causal model.
- `publish_generated_engine_state` now invokes this projection. When no complete contract is supplied, Engine state may still be persisted, but Knife readiness is explicitly blocked. When projection succeeds, the state is marked `prediction_contract_projected_pending_action_pool_audit`.

## Real Engine-to-Knife integration test

Added an integration test that:
1. Starts with an Engine-owned candidate snapshot, registered mechanisms and observed facts.
2. Uses a deterministic test adapter to generate two competing physical causal hypotheses.
3. Supplies Engine-owned diagnostic contracts for one shared measurable variable, with non-overlapping uncertainty-expanded ranges and distinct mechanism predictions.
4. Publishes and reads back the state through the real `EngineAuthorityStore`.
5. Calls the real, unmocked `assemble_action_pool`.
6. Verifies that the assembler creates an action pool and at least one action, but does not select or authorize a field action.

The expected selection state remains `BLOCKED_PENDING_METHOD_AND_PHYSICAL_AUDIT`. This is the correct fail-closed result: the pipeline can now produce a real unselected Knife action pool from a fully contracted Engine state, but the required method-execution and physical-backtrace audits are not yet satisfied.

## Verification

GitHub Actions passed on commit `d5090f47f3d8d2fb2bb1885a1c831991a85a76cd`:
- Knife / Experience Compiler: **630/630**
- Engine Runtime: **135/135**
- Total: **765/765**

Runs: `51962696998`, `51962697005`.

## Important limitations

- The successful integration uses a deterministic fixture adapter and synthetic competing hypotheses. It is not a live target-model run.
- The current seven blind case snapshots do not contain complete `knife_prediction_contracts`; they cannot be honestly promoted to this integrated path without Engine-produced, fact-backed field contracts.
- The code checks provenance references and structural correspondence. It cannot prove that free-text preconditions, safe constraints, measurement-source descriptions, work states or survival/death statements are semantically true merely because they cite an observed fact. That requires an independent physical and site-context audit.
- The assembled action pool is unselected. No field authorization, diagnostic accuracy, root-cause hit rate or real-world safety claim is made.
- No Yuanbao call or upload package was made.

## Repository safety

PR #4 remains Draft/Open and unmerged. `main` remains unchanged.
