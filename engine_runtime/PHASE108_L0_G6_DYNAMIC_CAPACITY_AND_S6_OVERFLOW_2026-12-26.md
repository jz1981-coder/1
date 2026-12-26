# Phase108 — L0 G6 dynamic candidate capacity and S6 overflow semantics

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

## Finding

A code audit against the actual L0 §12.1 G6 text found that Phase106's candidate-view compiler imposed `MAX_MAIN_CANDIDATES = 5` and returned `candidate_capacity_conflict` whenever more than five candidate hypotheses were supplied.

That was not faithful to the source contract:
- G6 requires the main-area capacity to be declared during generation;
- `|C|` counts the actual legal credential-bearing rows;
- capacity is not pre-set to five or six;
- exceeding the declared capacity must be reported honestly, with no silent demotion, candidate truncation or post-hoc deletion;
- the S6 branch for `|C|>1`, cumulative score at least 0.90 and `|C|<=5` does not define the corresponding `|C|>5` case. G6 explicitly requires that undefined combination to be recorded as `原文未定义格`, not resolved by the implementation.

## Changes

Updated `engine_runtime/candidate_view_compiler.py`:
1. Removed the hard-coded five-row compiler limit.
2. Requires an Engine-owned, case-bound per-run `capacity_declaration` with positive `main_area_capacity`, `decision_id` and `review_ref`.
3. If the actual compiled candidate count exceeds the declared capacity, returns `capacity_declaration_exceeded` with actual and declared counts. It does not compile a truncated subset and does not demote rows.
4. For a fully compiled candidate view, records the declared capacity, decision reference, actual candidate count and sigma.
5. Records a non-authorizing S6 capacity classification:
   - one candidate: `single_candidate_requires_evidence_chain`;
   - multiple candidates, sigma >= 0.90 and count <= 5: `candidate_set_branch_capacity_eligible`;
   - multiple candidates, sigma >= 0.90 and count > 5: `original_rule_undefined_for_this_combination`;
   - otherwise: `not_yet_at_s6_capacity_gate`.

This is a capacity classification only. It does not conclude root cause, certify the evidence chain, or authorize Knife action selection.

Updated the Engine publication integration fixture and compiler tests to provide explicit per-run capacity declarations.

## Regression tests

- Six legal candidate rows are no longer rejected by a hidden five-row compiler limit.
- Six rows with sigma >= 0.90 are preserved and explicitly classified as the original-rule undefined combination.
- A per-run declared capacity smaller than the actual candidate count blocks without dropping any row.
- Missing or cross-case capacity declarations block.
- The missing-observed-symptom test and the real registry-to-publication-to-assembler integration test provide explicit Engine capacity declarations.

## Verification

GitHub Actions on code/test commit `03c912ce799a8cc4d540fd76b6ff021431ab7978` passed:
- Experience Compiler / Knife: **631/631**
- Engine Runtime: **179/179**
- Total: **810/810**

Successful runs:
- `51965742045` — Experience Compiler / Knife and Engine Runtime.
- `51965742062` — unit-test workflow.

Earlier intermediate commits in this correction sequence failed because several direct test call sites had not yet been updated to provide the newly required capacity declaration. Those failures were corrected; the complete suite was rerun successfully on the commit above.

## Remaining blockers

- The complete L0 candidate-generation process is still not implemented: G1 three-state mechanism coverage, G2 mutually exclusive dynamic layers, G3 permanent structural slots, G4 normal scoring/reserve-seat semantics, G5 full downgrade proof, G7 state-0 audit linkage and G8 row-level credentials still need a producer-side generation ledger and enforcement.
- This phase does not infer missing capacity values or candidate hypotheses from blind-case answers.
- Candidate confidence allocation remains a separately reviewed Engine decision; no numeric formula is invented.
- Seven Phase95 blind snapshots remain incomplete production Engine packets and are not promoted.
- No live target-model invocation, seven-case replay, method-execution audit, physical-backtrace audit, root-cause hit-rate or field accuracy is claimed.

## Repository safety

PR #4 remains Draft/Open and unmerged. Base remains `refactor/four-module-architecture`; `main` remains unchanged. No Yuanbao test and no upload ZIP.
