# Phase95 — Full Runtime Handoff Contract for Knife Executor Responses

Date: 2026-12-26
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2
Implementation commit: 19f7e92354666250199cd34497593da18bf5ef4d
CI run: 51812476803

## 1. Starting state and audit finding

The actual repository state had advanced through Phase94. Phase94 contains:
- seven Engine-owned symptom-only snapshots (C1346, C1353, C1364, C1366, C1378, C1386, C1391);
- rendered full executor prompts with host atom/operator retrieval and the 48-protocol catalog;
- a frozen model-result summary containing actions, K IDs, source atom IDs, candidate predictions, protocol reviews, verbatim check evidence and first-action priority.

However, the frozen JSON is explicitly scoped as a first-action/evidence-coverage record. It does not contain a complete `strategy_reasoning` object directly consumable by `assemble_action_pool`. In particular, it does not freeze the full method-execution trace and complete physical-backtrace scan required by `evaluate_strategy`.

The existing Phase94 regression test `test_phase94_frozen_outputs_pass_host_protocol_coverage_gate` calls only `_validate_physical_backtrace_scan`. It builds a base test packet, remaps F01-F04 to fixture fact IDs and uses fixture mechanism IDs M1/M2. It therefore verifies the protocol-coverage portion against the frozen request text, but it is not a full Engine→Knife runtime execution and does not validate the actual model's method trace.

This limitation was recorded rather than silently upgrading a partial coverage test into a full runtime pass. Phase94 answer rows remain unopened in this phase.

## 2. Change implemented

Updated `experience_compiler/knife_executor_contract.py` so every future model response must contain a top-level `strategy_reasoning` object that can be passed unchanged as `packet["strategy_reasoning"]` to `assemble_action_pool`.

The prompt now explicitly requires:

### Required strategy handoff fields
- `strategy_protocol_version=method_execution_v2`
- `functional_path`
- `information_requests`
- `method_execution_trace`
- `physical_backtrace_scan`

### Required method execution trace
- `schema_version=method_execution_v2`
- `retrieved_operators`
- `applications`
- `evaluated_operator_ids`

### Required physical-backtrace scan fields
- `dimension_assessments`
- `failure_boundary`
- `first_divergent_boundary_assessment`
- `selected_action_mapping`
- `state_transition_assessment`
- `dynamic_dependency_assessment`
- `load_path_assessment`
- `energy_medium_assessment`
- `co_activated_branch_assessment`
- `protocol_applicability_assessment`
- `concurrent_fault_assessment`
- `coupled_motion_assessment`
- `feedback_signal_integrity_assessment`
- `shared_resource_assessment`
- `partition_test_assessment`
- `first_action_priority`

Conditional fields are also explicit:
- `branch_chain_assessment` for relevant/unknown co-activated branches;
- `medium_components` for multiple media or source/takeoff paths;
- `no_specialized_protocol_reason` when all 48 specialist protocols are not_indicated.

The response contract also states that Engine-owned facts, candidate identities/predictions, host retrieval audits, protocol check catalogs, base actions and state versions must not be invented or rewritten by the model.

A summary-only result, scorecard or abbreviated first-action report is now explicitly defined as an incomplete executor response, not a successful runtime output.

## 3. Regression test

Updated `experience_compiler/test_knife_prompt_harness.py` to assert that the rendered response requirements contain:
- the directly consumable `strategy_reasoning` handoff;
- mandatory method trace and physical scan fields;
- feedback-integrity and shared-resource assessments;
- conditional branch-chain requirements;
- explicit rejection of summary-only responses.

The existing Phase94 host protocol-coverage regression remains in place and passes. The frozen Phase94 prompts and frozen model output were not rewritten or regenerated, preserving their original prompt hashes and blind-run integrity.

## 4. Automated verification

GitHub Actions:
- Workflow: EC structural validator
- Run ID: 51812476803
- Commit: 19f7e92354666250199cd34497593da18bf5ef4d
- Result: SUCCESS

| Test suite | Result |
|---|---:|
| Experience Compiler tests | 607 passed |
| Engine runtime inbox tests | 123 passed |
| Total | **730 passed** |

The CI log also confirms:
- `test_prompt_contains_full_contract_protocols_engine_snapshot_and_separate_method_layers`: passed;
- `test_rendered_prompt_includes_full_method_protocol_and_response_contract`: passed;
- `test_phase94_frozen_outputs_pass_host_protocol_coverage_gate`: passed.

## 5. Acceptance

**Phase95 prompt/runtime-handoff contract repair: PASS.**

**Phase94 complete runtime validation: NOT RUN / NOT PASSED.** Its frozen summary is not a complete runtime response, and this phase did not fabricate missing method applications, physical scan dimensions, Engine identity snapshots or action-pool data.

**Knife overall: NOT ACCEPTED.** No root-cause accuracy claim is made. Phase94 answers remain unopened. No Yuanbao test, technician execution, production acceptance, merge or auto-merge was performed.

## 6. Next phase

Phase96 must use a fresh answer-hidden case set and the updated prompt contract. For each case, freeze the complete `strategy_reasoning` object—not a summary—then combine it with the actual host Engine packet and run:
1. `assemble_action_pool`;
2. `evaluate_strategy`;
3. host method-execution audit;
4. full physical-backtrace and protocol-coverage validation;
5. first-action ranking and result-branch checks.

Only a packet that passes those gates may proceed to answer reveal. Score exact-root compatibility separately from first-action quality, operator selection, method contribution and field realism. Preserve the 3-independent-session/45-output gate; one session must never be described as 45 runs.
