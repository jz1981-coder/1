# Phase105 — Seven-case blind snapshot readiness and mechanism identity gate

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

## Scope

Audited all seven Phase95 blind inputs:
C1348, C1350, C1354, C1362, C1368, C1372 and C1383.

The audit used the committed `blind_tests/phase95_inputs/phase95_engine_snapshots_v1.json` and the actual Engine publication/runtime contracts. It did not open answer rows, regenerate prompts, fabricate missing state, or call a target model.

## Finding: these seven snapshots are not production Engine authority packets

All seven contain symptom facts, signal tags, a list-like functional path, unresolved boundaries, and four descriptive candidate hypotheses. They do not contain the state and identity fields needed by the real publication/Knife runtime.

Across all seven, the candidate view rows are missing:
- `row_no`
- `row_status`
- `explanation_claim`
- `confidence_value`
- `score_owner`
- `score_basis_refs`
- `score_inherited`
- `composition_type`
- `member_registrations`

The candidate view object also lacks `candidate_count` and `sigma`.

All seven are missing:
- Engine `owner`, `run_id`, `state_version`, `state_sequence`;
- `mechanism_identity_snapshots` with Engine-issued `registration_id` and `revision_id`;
- `experiences`, `actions`, `mechanism_predictions`, `mechanism_physical_models`, and falsification policies;
- `knife_prediction_contracts` required to project predictions into field-observable Knife diagnostic axes;
- structured `equipment_context` and structured functional-path nodes/boundaries in the production packet schema.

The descriptive M01-M04 hypothesis labels in the snapshots are not Engine registration receipts. Treating them as registered identities, assigning arbitrary registration/revision IDs, or inventing confidence values and field measurement contracts would fabricate Engine authority data.

## Identity hardening

Updated `engine_runtime/causal_model_compiler.py`:
- causal hypothesis compilation now requires explicit `registration_id` and `revision_id`;
- it no longer defaults missing identities to `proposal` / `1`;
- missing identity/physical fields are reported by exact field name.

Added a regression test that removes each identity field in turn and verifies compilation blocks instead of silently creating a registration identity.

This does not create a mechanism registry or issue registrations. It ensures the compiler cannot pretend that an unregistered proposal already has one.

## Verification

GitHub Actions passed on commit `e532aa39d2b941287cef407d8a38215a4d06054b`:
- Experience Compiler / Knife: **631/631**
- Engine Runtime: **136/136**
- Total: **767/767**

Runs:
- `51963520598` — Experience Compiler / Knife and Engine Runtime both succeeded.
- `51963520488` and `51963525054` — unit-test workflows succeeded.

## Decision

**The seven Phase95 snapshots are blocked from production EngineAuthorityStore publication and real Knife action selection.**

This is a data/authority-production blocker, not a Knife assembler failure. The next required implementation is a real Engine mechanism registration and state-preparation path that issues immutable registration/revision identities and produces complete candidate rows from Engine-owned evidence. It must then produce the causal predictions and fact-/site-backed diagnostic contracts. Only after that can these seven cases be replayed through the full method execution, physical backtrace, and real Knife action-selection gates.

No candidate identity, confidence, threshold, instrument location, safety permission, or physical mechanism was invented to make the seven cases pass.

## Limits and repository safety

- 767/767 are deterministic code tests; no live target-model run or seven-case root-cause accuracy result is claimed.
- The successful Phase103 integration remains a synthetic deterministic fixture, not a case-library replay.
- No Yuanbao call or upload package was made.
- PR #4 remains Draft/Open and unmerged. `main` remains unchanged.
