# Phase107 — Blind-safe Engine mechanism drafting and review-gated identity issuance

Date: 2026-12-26
Branch: redesign/knife-diagnostic-strategy-v2

## Objective

Close the identity bootstrap gap between physical mechanism discovery and the Engine mechanism registry. The previous physical-hypothesis request required already-issued mechanism identities, while the registry correctly refused to issue identities from raw model output. This phase adds a separate proposal stage before registry issuance.

## Changes

Added:
- `engine_runtime/mechanism_draft_pipeline.py`
- `engine_runtime/test_mechanism_draft_pipeline.py`

### 1. Answer-blind draft request

`build_mechanism_draft_request` sends only:
- Engine case/run identity;
- allowlisted structured equipment context;
- Engine fact registry entries with fact IDs and epistemic status.

It does not require pre-issued mechanism IDs. It rejects answer-bearing packet fields and does not expose answer/repair context to the model.

The draft response is limited to 2–6 distinct mechanism proposals with:
- semantic claim;
- failure mode;
- physical process;
- necessary conditions;
- falsification axes;
- observed/inferred Engine source fact IDs.

Unknown facts cannot ground a draft. Model output cannot provide mechanism/registration/revision IDs, scores, approval status, or review decisions. Numeric thresholds, measurements, instrument locations, safety permissions and manufacturer limits are explicitly not to be invented.

### 2. Proposal is not registration

`validate_mechanism_draft_response` returns `review_required` and a review queue only. It creates no durable identity, candidate row, confidence score, or approval.

`register_reviewed_mechanism_drafts` requires exactly one approved Engine registration decision and one approved activation decision per draft, with the required review scope and reference. It preflights the complete batch before writes and then uses the existing append-only `EngineMechanismRegistry`. Missing or unapproved review decisions block the entire batch before registration.

If a storage/runtime error occurs after a write begins, the function reports `partial_registration_failure` and explicitly instructs reconciliation of the append-only registry rather than blind retry.

### 3. Registry-to-physical-model bridge

`bind_registered_mechanisms_for_physical_generation` re-reads the active mechanism set and identity triples from the registry, verifies exact case/run binding and full active-set coverage, and returns a packet containing authoritative `engine_mechanism_ids` and `mechanism_identity_snapshots`.

That packet can now be supplied to the existing physical hypothesis generation contract. The bridge does not generate causal graphs or assert their physical truth.

## Verification

GitHub Actions on code commit `d7534955931cb0d7046f3f22ab37fd9597adf0d0` passed:
- Experience Compiler / Knife: **631/631**
- Engine Runtime: **177/177**
- Total: **808/808**

Runs:
- `51965466873` — Engine Runtime and Experience Compiler / Knife both succeeded.
- `51965448094`, `51965448057`, `51965455371` — unit-test workflows succeeded.

New regression coverage includes:
- model request works before any mechanism identities exist;
- model output produces a review queue but no registry writes;
- unknown facts, answer keys and model-supplied identity/score/review fields are rejected;
- unapproved/missing Engine review decisions block before writes;
- approved review decisions issue active identities;
- cross-case and forged identity snapshots are rejected at the physical-generation handoff;
- insufficient evidence is preserved as abstention.

## Remaining blockers — explicitly not solved by this phase

1. The complete L0 G1–G8 and structural candidate-generation procedure is not yet implemented as a production producer. This phase drafts mechanism proposals; it does not claim complete candidate-space coverage, nine-position enumeration, five-chain/four-segment traversal, applicable forced-enumeration hooks, or all branch coverage.
2. Candidate c0/confidence allocation remains a separate Engine-reviewed decision. No deterministic formula is specified in the L0 source, so no numeric formula is invented.
3. The seven Phase95 blind snapshots still lack the full production Engine facts, structured equipment context, active mechanism registrations, reviewed candidate rows/scores, physical graph proposals and field-observable diagnostic contracts. They remain blocked; this phase does not backfill them from case answers.
4. No target model was invoked in CI. Adapter tests are deterministic fixtures.
5. No real Knife method-execution or physical-backtrace audit was completed; action selection remains blocked pending those audits.
6. No seven-case replay, first-action efficiency, root-cause hit rate, or field diagnostic accuracy is claimed.

## Repository safety

- PR #4 remains Draft/Open and unmerged.
- Base remains `refactor/four-module-architecture`.
- `main` remains unchanged.
- No Yuanbao consumer-app test was run.
- No upload ZIP was produced.
