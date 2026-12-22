# Phase 35 — Evidence-backed replan transition gate

## Finding

Phase 34 prevented stale action-pool reuse and repeated requests, but it did not validate the hand-off from a completed field request to the next Engine snapshot. A caller could claim a request was completed without supplying raw observations, or present an updated snapshot whose alleged result facts were not registered as Engine-observed. That would allow a syntactically fresh round without a verified evidence transition.

## Changes

- Added `knife_replan_transition.py`.
- The validator ties the execution receipt to exactly one action/request in the previous frozen pool and the same case/run.
- Requires actual raw observations, keeping observations separate from interpretations.
- Requires the referenced result facts to exist in the updated Engine fact registry with epistemic status exactly `observed`; inferred facts cannot be passed off as readings.
- Requires Engine state version and sequence to advance, a new candidate snapshot, and current predictions covering every current Engine mechanism.
- Returns an explicit replan instruction to discard prior rankings and predictions as selection inputs. It does not interpret readings, settle evidence or mutate candidates.

Also strengthened Phase 34's freshness gate: reusing a snapshot ID while silently changing candidate row payload or aggregate now fails closed; identity-only comparison was insufficient.

## Regression coverage

13 new transition tests cover valid hand-off, missing raw observations, interpretation masquerading as observation, foreign action/request, case/run mismatch, unregistered/inferred evidence, stale state, reused snapshot, missing mechanism predictions, duplicate observation IDs and non-mutation.

## Validation boundary

This is a deterministic contract/guardrail, not a live Engine evidence writer. The repository does not currently expose a production Engine endpoint that accepts technician measurements and commits them into the fact registry. The caller must submit real execution facts to Engine, obtain the resulting Engine-owned snapshot, pass this transition gate, and only then invoke the Knife reasoning/runtime again. No target-model execution or root-cause hit-rate improvement is claimed.
