# Phase101 — Engine Authority to Knife Runtime Integration

Date: 2026-12-26
Repository: jz1981-coder/1
Branch: redesign/knife-diagnostic-strategy-v2

## Findings

Phase100's caller-supplied packet bridge did not establish a production Engine-to-Knife path. The Phase95 prompt source contains seven symptom-only snapshots. Their candidate_views are intentionally abbreviated and do not contain the full Engine-owned candidate rows, registration/revision identities, state version/sequence, or persisted action-plan receipts required by the Knife runtime.

The repository does contain an authoritative persistence boundary: EngineAuthorityStore.get_state_packet(case_id, run_id). It verifies the persisted packet hash and restores Engine-issued receipts for the exact current state.

## Changes

1. Added execute_knife_strategy_from_engine_authority(). It loads the current state directly from the supplied Engine authority store, verifies case/run ownership, and then uses the existing prompt-snapshot binding and Knife invocation path. It does not accept a caller-substituted Engine packet.
2. Added execute_configured_knife_strategy_from_engine_authority() for the explicitly configured target-model provider.
3. Strengthened pre-model-call validation:
   - Engine mechanism IDs must be unique and non-empty.
   - Mechanism identity snapshots must exactly cover the Engine mechanism set.
   - Engine predictions must be present.
   - The actual Knife candidate-view validator is invoked before the target-model call. Abbreviated symptom-only candidate snapshots are rejected before model invocation.
4. Added integration tests using EngineAuthorityStore with a persisted Engine state and the real assemble_action_pool entry (not a patched assembler). The test expects an assembled but unselected/blocked plan when the supplied strategy response lacks the mandatory method-execution and physical-backtrace audits. This is intentional: successful assembly is not action-selection authorization.
5. Added tests for missing authoritative state, stale prompt snapshot, incomplete candidate packet, and abbreviated candidate views.

## Verification status

Implementation commits:
- Engine-authority bridge: 72438f605e0dbb81747e053533bf53dfa3a231c9
- Integration tests: 314424cd14227c852682afa3f8125beb75539eef
- Corrected integration assertions: c4796fc971427f719c82224f564bb84888ed0cb9
- Candidate-view preflight: 910882d0e8b691b2b9c64f6289338d7a6a39f11f
- Final preflight regression test: e6e46eb864b9ef76609d8a3272804776fa94f390

GitHub Actions lookup for the final commit returned no push or pull_request workflow runs. Therefore these new tests are authored but **not yet CI-verified**. No local test execution is claimed.

## Acceptance boundary

Phase101 implementation: COMPLETE.
Phase101 automated verification: PENDING.
Phase95 seven-case runtime integration: BLOCKED until each case has a genuine persisted Engine authority packet matching its prompt snapshot. The symptom-only JSON snapshots cannot be promoted into full Engine packets by guessing missing identities, predictions, action data, or state history.
Live target-model invocation: NOT RUN; no configured target-model credentials were available.
Method execution, first-action quality, field feasibility, root-cause accuracy, and Knife acceptance: NOT ESTABLISHED.
No Yuanbao call, merge, or main-branch change was performed.
