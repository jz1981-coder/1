# Phase 34 — Multi-round freshness and duplicate-action gate

## Finding

The experimental runtime freezes `engine_state_version` and `engine_state_sequence` into an assembled action pool, but the low-level selector does not receive the current Engine state. The adaptive observation planner can suggest a second request, but it is not a cross-turn execution ledger and cannot prove that the pool is still current after a field result has been entered. Consequently, a stale pool or a previously attempted action could be reused by an external caller unless that caller independently guards it.

## Change

Added `knife_round_guard.py` as the freshness-checked multi-round selection entry point. It requires:
- exact case/run identity match;
- exact Engine state version and sequence match;
- exact candidate snapshot ID, count, row identity and row order match;
- execution ledger scoped to the same case/run;
- exclusion of already-attempted action IDs, already-attempted request IDs (even if a regenerated action has a new ID), and already-completed request IDs.

A stale pool is rejected with a regenerate-strategy result. If all actions have already been consumed, the guard refuses to select again. Filtering is performed on a deep copy. The guard does not interpret field observations, alter Engine candidate/evidence state, or authorize field work.

## Regression coverage

12 tests cover fresh-state acceptance, version/sequence staleness, changed snapshot, changed candidate row identity/order, cross-run contamination, repeated action suppression across regenerated action IDs, completed-request suppression, exhausted pools, malformed ledgers and non-mutation.

## Validation boundary

This is a fail-closed integration entry point, not proof that every external caller uses it. The existing low-level selector remains available for same-turn/internal tests. The repository still lacks a production field-execution runtime that authenticates the ledger and submits actual observations back to Engine. No claim is made that a target model has executed these multi-round flows or that root-cause hit rate improved.
