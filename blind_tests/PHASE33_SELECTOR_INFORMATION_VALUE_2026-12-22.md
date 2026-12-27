# Phase 33 — Final selector information-value correction

Date: 2026-12-22  
Status: **implemented and CI-validated; not a model-accuracy result**

## Finding

The deterministic final selector previously scored the worst-case number of Engine candidate explanations still compatible with each action outcome. When two actions tied on that minimax count, it moved to measurement reliability, elapsed time and intrusion. The Knife reasoning kernel's strategy rank was only a late tie-break.

This left a real gap: two actions can leave the same worst-case number of candidates alive while separating different numbers of candidate pairs. A faster action could win even when its outcome pattern conveyed materially less information. The selector did not independently calculate that difference.

## Change

Updated \`experience_compiler/select_next_action.py\` to compute candidate-level information metrics directly from the Engine-owned candidate view and each action's declared result matrix:

1. \`worst_case_compatible_candidates\` — minimax remaining candidate explanations;
2. \`pairwise_separated_candidates\` — number of candidate pairs with different outcome-effect profiles;
3. \`distinct_outcome_signatures\` — number of distinct candidate-effect patterns across modeled outcomes;
4. \`discriminating_branches\` — number of outcomes that distinguish at least two candidate explanations;
5. measurement reliability;
6. estimated elapsed time;
7. intrusion level;
8. audited strategy rank, only as a final tie-break.

The same dimensions are now used in Pareto dominance. A faster action cannot dominate an action that has materially better candidate separation merely because it is faster. Conversely, when the directly computed diagnostic information and measurement reliability are identical, time and intrusion still decide the tie.

The selector does not assign probabilities or change Engine candidate state. Unresolved remains compatible; only Engine-grounded conflict interpretations separate candidates. Model-miss outcomes remain unresolved and receive no elimination credit.

## Regression tests

Added a counterexample where two actions have the same minimax worst-case survivor count, but one separates three candidate pairs and the other separates only two. The higher-information action wins even though it takes longer and appears later in the model's supplied strategy order.

Retained the complementary test: when discrimination and reliability are equal, the faster action wins. This prevents the fix from turning strategy rank into an unconditional override of field efficiency.

## Validation

- Latest push run on \`28c4e41decf21babf5420f554d849252f8801bef\`: **420 tests passed**.
- Latest PR run on the same commit: **success**.
- Selector documentation was clarified in the subsequent documentation-only commit \`72bd42ff5bc7c54a9a5c4dd8a583e36b529fa46c\`; the workflow for that final HEAD is being checked separately.

## Limits

This fixes a deterministic ranking gap; it does not prove the model generated physically correct outcome matrices. If the model's mechanism effects or branches are wrong, the selector can still rank a wrong action consistently. The next empirical gate remains independent target-runtime execution and blind case scoring. No claim of root-cause hit-rate improvement is made from unit tests.
