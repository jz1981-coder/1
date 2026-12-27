# K01-K19 action-policy coverage audit — 2026-12-20

## Finding before change

The experience catalogue declared K01-K19, and the executor contract told the model to enumerate K01-K19. However, `action_policy_checker.py` declared only K01-K05 as supported. Its regression suite explicitly expected K06 to be rejected as an unknown operator.

At runtime, `knife_runtime_entry.py` calls `check_operator_action` for operator-bound experience actions. Therefore K06-K19 could be retrieved and reasoned about, but their operator-bound actions had no accepted action-policy path. This was a real integration gap between retrieval, model execution instructions and deterministic policy validation.

## Change

- `action_policy_checker.py` now supports K01-K19.
- K06-K19 each have required structured fields and operator-specific fail-closed checks.
- Every K06-K19 action must cite at least one Engine-registered observed fact in `basis_fact_ids`.
- The checker distinguishes information requests from physical interventions where that distinction matters (notably K17/K18).
- K07 load isolation requires residual/parallel/shared-path verification and a recovery plan.
- K08 prohibits reset/reclose loops, protection bypass and setting changes.
- K10 enforces suitable leakage/insulation methods and qualified isolated conditions for insulation testing.
- K11 requires the action to include instrument/range/leads/reference validation; repeating one meter is not independent evidence.
- K12 binds board current signatures to the board/supply and prohibits blind repeated power cycling or cross-board thresholds.
- K13 prevents downstream chip replacement before upstream power/clock/reset stages are established.
- K14 limits good-board comparison to same model/revision/state/points/reference.
- K15 requires preservation of first-fault and repair/rework baseline before disassembly.
- K16 applies only to confirmed repeat failures and requires upstream-cause investigation; replacement alone cannot close the case.
- K17 blocks live rewiring reconstruction and requires isolation, verified de-energization, marking and restoration planning for physical work.
- K18 blocks generic/unsafe tapping and requires a localized contact-sensitive clue and safe access for physical perturbation.
- K19 supports either a safe reversible reverse test with restoration plan or independent validation; hazardous fault reintroduction is prohibited.
- `knife_executor_contract.py` now exposes the K01-K19 field schema and K06-K19 value/safety rules to the reasoning model, so the model is not expected to infer the checker schema from source code.

## CI verification

- First full GitHub Actions run: 368/369 tests passed; one K19 test expected the previous generic failure code after the checker had been refined to distinguish a missing independent-validation route. The checker behavior was correct; the assertion was stale.
- The test assertion was corrected to expect `K19_no_independent_validation`.
- Corrected commit `f6718f51ccf53de0ddcdf76bfe2fc5d404c9e43f`: GitHub Actions push run #1109 and pull-request run #1110 both completed successfully. The full repository suite ran **369 tests, all passed**.
- Subsequent method-v2 physical-backtrace/runtime-gate changes were validated by GitHub Actions run #1156: **380 tests, all passed**.

## Tests added

- `test_action_policy_extended.py`: positive K06-K19 contract coverage and negative tests for unsafe/invalid paths.
- `test_knife_executor_policy_contract.py`: verifies all 19 operators are exposed and K06-K19 rules are included in the model-side contract.
- The previous unknown-operator test now uses K20; K06 is no longer treated as unsupported.

## Scope and limitations

This closes the software interface gap; it does **not** prove that the model chooses the right operator, correctly understands the physical system, or produces the highest-information field action. The checker validates declared intent and required evidence references, not physical truth. The four-case answer-revealed batch still shows a mechanical-motion failure (C1180), so the physical causal model and action ranking remain open problems.

No case-specific rule was added. No Engine candidate is changed by the policy checker. No root cause is established by passing a policy check. Knife remains experimental until cross-domain blind multi-round tests and independent method-contribution experiments pass.
