# Phase119 — Outcome-gated Knife action sequencing

Date: 2026-12-27  
Branch: `redesign/knife-diagnostic-strategy-v2`  
Scope: final Knife action selector; no Engine candidate-state changes.

## Problem addressed

The selector could compare all actions in a generated pool, but it did not require a branch-contingent follow-up action to be unlocked by the actual observed result of its prerequisite test. A multi-round plan could therefore expose a downstream check even when the preceding test had not been performed or had produced the opposite result. The selector also had no generic protection against repeating an already completed observation under a new action ID.

## Implementation

Updated `experience_compiler/select_next_action.py`:

- Added `requires_observed_outcomes` to action sequencing. Each prerequisite names a prior `action_id` and exact `outcome_id`.
- A follow-up action is eligible only when the Engine-owned `engine_action_outcome_registry` contains that exact observed outcome and its `result_fact_id` resolves to an `epistemic_status=observed` fact in `engine_fact_registry`.
- When the Engine packet supplies case/run identity, the branch result must match both. Cross-run or cross-case results cannot unlock a step.
- Added `observation_key` / `completed_observation_keys` duplicate-observation protection.
- These checks are hard eligibility gates, not ranking bonuses. A branch-ineligible action is rejected before Pareto/minimax ranking.
- Existing method-execution, physical-backtrace, safety, feasibility, measurement-validity, reversibility and fault-window gates remain in force.
- No outcome is interpreted by Knife as support/refutation; the Engine remains sole evidence adjudicator.

## Regression scenarios added

1. Synthetic motor-cable-current split: first action is the current measurement; downstream control-chain inspection is blocked before a matching observed result exists.
2. After Engine registers `motor_current_present` against an observed fact in the same case/run, the downstream check becomes eligible and the repeated current measurement is rejected.
3. `motor_current_absent` does not unlock the follow-up that explicitly requires `motor_current_present`.
4. A result from another run cannot unlock a follow-up.
5. A completed observation key cannot be repeated under the same or a different action ID.

These are synthetic contract tests, not a claim that the selector has already replayed a real motor case or improved the case-library root-cause hit rate.

## Known integration boundary

The Engine packet must supply `engine_action_outcome_registry` entries after it interprets and registers the actual execution facts. Raw Knife execution records alone do not create branch outcomes. The current selector consumes this Engine-issued registry if a candidate action declares prerequisites. This avoids allowing Knife or the model to self-certify a prior result.

The current action pool / strategy must also include the branch-contingent action in its method-audited ranked action set. This change does not fabricate follow-up actions or infer their causal predictions.

## Validation

CI results to be appended after the full Knife + Engine regression and EC structural validator complete.
